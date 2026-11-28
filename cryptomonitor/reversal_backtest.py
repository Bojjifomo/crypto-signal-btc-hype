"""Backtest lapisan reversal: probabilitas pantulan (MFE >= target), sisa risiko turun (MAE),
rasio asimetri (MFE / |MAE|), pisah IS vs OOS, dan uji acak (shuffle) untuk return & MAE.

Menggunakan dedupe cooldown 14 hari yang sama dengan v2/siklus, dan menggunakan high/low candle
untuk mengukur MAE/MFE yang realistis (bukan cuma close-to-close).
"""

from __future__ import annotations

import random
import statistics
from datetime import date, timedelta

from cryptomonitor.backtest import _forward_cached, cooldown_events, make_grid
from cryptomonitor.reversal import ReversalPoint, reversal_score

REVERSAL_LABELS = {
    "baseline": "Baseline, beli tiap 14 hari",
    "dd_core": "Drawdown ≥ 25% (inti v2)",
    "dd_deep": "Drawdown ≥ 50%",
    "near_200wma": "Dekat/di bawah 200WMA (≤ 1,05x)",
    "mvrv_cheap": "MVRV ≤ persentil 15 (4 thn) atau < 1",
    "mvrv_below_1": "MVRV < 1,0 (di bawah Realized Price)",
    "hype_val_cheap": "Mayer < 0,85 atau P/E ≤ persentil 25",
    "vol_compress_core": "DD ≥ 25% + Kompresi Volatilitas (< 0,75x)",
    "reclaim20_core": "DD ≥ 25% + Reclaim 20DMA",
    "value_and_compress": "Value struktural ≥ 2 + Kompresi Vol / Reclaim 20DMA",
    "rev_2": "Skor Reversal ≥ 2",
    "rev_3": "Skor Reversal ≥ 3",
    "rev_4": "Skor Reversal ≥ 4 (zona kuat)",
    "rev_5": "Skor Reversal ≥ 5 (konfluensi ekstrem)",
    # Jebakan TA klasik — diuji transparan biar kelihatan mana yang gagal di OOS
    "trap_rsi30": "Jebakan TA: Daily RSI(14) < 30",
    "trap_bull_div": "Jebakan TA: Bullish RSI Divergence (di DD ≥ 25%)",
    "trap_mayer15": "Jebakan TA: Mayer ≤ persentil 15 (4 thn)",
}

TRAP_KEYS = {"trap_rsi30", "trap_bull_div", "trap_mayer15"}


def reversal_predicates(asset: str, cfg: dict) -> list[tuple[str, callable]]:
    rev = cfg["reversal"]
    v2 = cfg["v2"]
    dd_core = float(v2["drawdown_core"])
    dd_deep = float(v2["drawdown_deep"])
    vol_thr = float(rev["vol_compress_ratio"])

    def rev_at(level: int):
        return lambda p: reversal_score(p, cfg).score >= level

    preds: list[tuple[str, callable]] = [
        ("baseline", lambda p: True),
        ("dd_core", lambda p: p.drawdown >= dd_core),
        ("dd_deep", lambda p: p.drawdown >= dd_deep),
    ]
    if asset.upper() == "BTC":
        wma_buf = float(rev["btc_wma_buffer"])
        mvrv_cut = float(rev["btc_mvrv_pct_cheap"])
        preds += [
            ("near_200wma", lambda p: p.sma1400 is not None and p.close <= p.sma1400 * wma_buf),
            (
                "mvrv_cheap",
                lambda p: (p.mvrv_pct is not None and p.mvrv_pct <= mvrv_cut)
                or (p.mvrv is not None and p.mvrv < 1.0),
            ),
            ("mvrv_below_1", lambda p: p.mvrv is not None and p.mvrv < 1.0),
        ]
    else:
        mayer_cut = float(rev["hype_mayer_cheap"])
        pe_cut = float(rev["hype_pe_pct_cheap"])
        preds += [
            (
                "hype_val_cheap",
                lambda p: (p.mayer is not None and p.mayer < mayer_cut)
                or (p.pe_pct is not None and p.pe_pct <= pe_cut),
            ),
        ]

    preds += [
        (
            "vol_compress_core",
            lambda p: p.drawdown >= dd_core and p.vol_ratio is not None and p.vol_ratio < vol_thr,
        ),
        ("reclaim20_core", lambda p: p.drawdown >= dd_core and p.reclaim_20dma),
        (
            "value_and_compress",
            lambda p: reversal_score(p, cfg).value_score >= 2
            and ((p.vol_ratio is not None and p.vol_ratio < vol_thr) or p.reclaim_20dma),
        ),
    ]

    if asset.upper() == "BTC":
        preds += [
            ("rev_2", rev_at(2)),
            ("rev_3", rev_at(3)),
            ("rev_4", rev_at(4)),
            ("rev_5", rev_at(5)),
            ("trap_rsi30", lambda p: p.rsi14 is not None and p.rsi14 < 30.0),
            ("trap_bull_div", lambda p: p.drawdown >= dd_core and p.bull_rsi_div),
            ("trap_mayer15", lambda p: p.mayer_pct is not None and p.mayer_pct <= 0.15),
        ]
    else:
        preds += [
            ("rev_2", rev_at(2)),
            ("rev_3", rev_at(3)),
            ("trap_rsi30", lambda p: p.rsi14 is not None and p.rsi14 < 30.0),
            ("trap_bull_div", lambda p: p.drawdown >= dd_core and p.bull_rsi_div),
        ]
    return preds


def _excursions(
    days: list[date],
    closes: list[float],
    lows: list[float],
    highs: list[float],
    pos: dict[date, int],
    origin: date,
    horizon: int,
) -> tuple[float, float, float] | None:
    """Return (forward_return, mae, mfe) untuk satu kejadian."""
    idx = pos.get(origin)
    if idx is None:
        return None
    ret = _forward_cached(days, closes, pos, origin, horizon)
    if ret is None:
        return None
    limit = origin + timedelta(days=horizon)
    if days[-1] < limit:
        return None
    base = closes[idx]
    if base <= 0:
        return None
    lo = base
    hi = base
    j = idx + 1
    while j < len(days) and days[j] <= limit:
        lo = min(lo, lows[j])
        hi = max(hi, highs[j])
        j += 1
    return ret, lo / base - 1.0, hi / base - 1.0


def summarize_reversal(samples: list[tuple[float, float, float]], bounce_target: float) -> dict:
    """Ringkas (ret, mae, mfe) menjadi metrik reversal & risiko/imbalan."""
    if not samples:
        return {
            "n": 0,
            "win": None,
            "rev_prob": None,
            "median": None,
            "mae": None,
            "p90_mae": None,
            "mfe": None,
            "asymmetry": None,
        }
    rets = [s[0] for s in samples]
    maes = [s[1] for s in samples]
    mfes = [s[2] for s in samples]
    med_ret = statistics.median(rets)
    med_mae = statistics.median(maes)
    med_mfe = statistics.median(mfes)
    sorted_maes = sorted(maes)
    p90_mae = sorted_maes[max(0, int(0.10 * len(sorted_maes)))]
    asym = med_mfe / max(abs(med_mae), 0.005)
    return {
        "n": len(samples),
        "win": sum(1 for r in rets if r > 0) / len(rets),
        "rev_prob": sum(1 for m in mfes if m >= bounce_target) / len(mfes),
        "median": med_ret,
        "mae": med_mae,
        "p90_mae": p90_mae,
        "mfe": med_mfe,
        "asymmetry": asym,
    }


def reversal_shuffle_test(
    points: list[ReversalPoint],
    pred,
    days: list[date],
    closes: list[float],
    lows: list[float],
    highs: list[float],
    pos: dict[date, int],
    *,
    horizon: int,
    step: int,
    start: date,
    iters: int,
    seed: int,
    day_pred=None,
) -> dict:
    """Uji acak terhadap jadwal beli 14 hari: cek p-value untuk median return DAN pengurangan MAE."""
    pop: list[tuple[float, float]] = []
    for p in make_grid(points, start, step):
        if day_pred is not None and not day_pred(p.day):
            continue
        ex = _excursions(days, closes, lows, highs, pos, p.day, horizon)
        if ex is not None:
            pop.append((ex[0], ex[1]))

    hits: list[tuple[float, float]] = []
    for p in cooldown_events(points, start, step, pred):
        if day_pred is not None and not day_pred(p.day):
            continue
        ex = _excursions(days, closes, lows, highs, pos, p.day, horizon)
        if ex is not None:
            hits.append((ex[0], ex[1]))

    out = {
        "k": len(hits),
        "n_pop": len(pop),
        "obs_ret": statistics.median([h[0] for h in hits]) if hits else None,
        "obs_mae": statistics.median([h[1] for h in hits]) if hits else None,
        "p_ret": None,
        "p_mae": None,
        "iters": iters,
    }
    if not hits or not pop or len(hits) >= len(pop):
        return out
    rng = random.Random(seed)
    k = len(hits)
    beat_ret = 0
    beat_mae = 0
    for _ in range(iters):
        sample = [pop[i] for i in rng.sample(range(len(pop)), k)]
        if statistics.median([s[0] for s in sample]) >= out["obs_ret"]:
            beat_ret += 1
        # MAE lebih kecil (kurang negatif, yaitu lebih besar secara aljabar) = lebih baik
        if statistics.median([s[1] for s in sample]) >= out["obs_mae"]:
            beat_mae += 1
    out["p_ret"] = beat_ret / iters
    out["p_mae"] = beat_mae / iters
    return out


def analyze_reversal(points: list[ReversalPoint], cfg: dict) -> dict:
    """Jalankan event study reversal lengkap untuk satu aset."""
    if not points:
        return {
            "asset": "",
            "primary": 180,
            "bounce_target": 0.20,
            "rows": [],
            "shuffles": [],
        }
    asset = points[-1].asset.upper()
    rev = cfg["reversal"]
    step = int(cfg["window"]["dedupe_days"])
    start = date.fromisoformat(rev["start"]) if asset == "BTC" else points[0].day
    is_end = date.fromisoformat(cfg["window"]["in_sample_end"])
    horizons = [int(h) for h in rev["forward_days"]]
    primary = int(rev["btc_primary_horizon"] if asset == "BTC" else rev["hype_primary_horizon"])
    bounce = float(rev["btc_bounce_target"] if asset == "BTC" else rev["hype_bounce_target"])

    days = [p.day for p in points]
    closes = [p.close for p in points]
    lows = [p.low for p in points]
    highs = [p.high for p in points]
    pos = {d: i for i, d in enumerate(days)}

    preds = reversal_predicates(asset, cfg)
    rows = []
    for key, pred in preds:
        events = cooldown_events(points, start, step, pred)
        by_h: dict[int, list[tuple[float, float, float]]] = {h: [] for h in horizons}
        is_samples: list[tuple[float, float, float]] = []
        oos_samples: list[tuple[float, float, float]] = []
        for ev in events:
            for h in horizons:
                ex = _excursions(days, closes, lows, highs, pos, ev.day, h)
                if ex is None:
                    continue
                by_h[h].append(ex)
                if h == primary:
                    if ev.day <= is_end:
                        is_samples.append(ex)
                    else:
                        oos_samples.append(ex)
        rows.append(
            {
                "key": key,
                "label": REVERSAL_LABELS.get(key, key),
                "trap": key in TRAP_KEYS,
                "events": len(events),
                "stats": {h: summarize_reversal(by_h[h], bounce) for h in horizons},
                "is": summarize_reversal(is_samples, bounce),
                "oos": summarize_reversal(oos_samples, bounce),
            }
        )

    pred_map = dict(preds)
    iters = int(cfg["window"]["shuffle_iters"])
    seed = int(cfg["window"]["shuffle_seed"])
    shuffle_keys = ("rev_4", "rev_5", "value_and_compress", "near_200wma") if asset == "BTC" else ("rev_3", "value_and_compress")
    shuffles = []
    for key in shuffle_keys:
        if key not in pred_map:
            continue
        splits = (("all", None), ("oos", lambda d, end=is_end: d > end)) if asset == "BTC" else (("all", None),)
        for split_name, day_pred in splits:
            shuffles.append(
                {
                    "key": key,
                    "label": REVERSAL_LABELS.get(key, key),
                    "split": split_name,
                    **reversal_shuffle_test(
                        points,
                        pred_map[key],
                        days,
                        closes,
                        lows,
                        highs,
                        pos,
                        horizon=primary,
                        step=step,
                        start=start,
                        iters=iters,
                        seed=seed,
                        day_pred=day_pred,
                    ),
                }
            )

    return {
        "asset": asset,
        "primary": primary,
        "bounce_target": bounce,
        "horizons": horizons,
        "rows": rows,
        "shuffles": shuffles,
    }
