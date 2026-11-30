"""Lapisan reversal & zona beli terbaik (v4): analisa kesiapan reversal dan peta konfluensi support.

Skor v2 menjawab "berapa besar pengali tranche". Lapisan siklus menjawab "kapan mulai jual".
Lapisan ini menjawab pertanyaan yang tersisa untuk DCA:
1. DI HARGA MANA kemungkinan reversal secara historis paling tinggi dengan sisa penurunan (MAE) kecil?
2. KAPAN tekanan jual sudah mulai reda (kompresi volatilitas / base-building / reclaim 20DMA)
   dibanding masih dalam fase pisau jatuh?

Semua fungsi di sini murni (tanpa jaringan/DB) dan tidak melihat masa depan.
Lapisan ini TIDAK mengubah pengali tranche v2 yang sudah dikunci.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field
from datetime import date, timedelta

from cryptomonitor.cycle import CyclePoint, heat_score, rolling_mean

PHASES = {
    "confirmed_turn": "REVERSAL AWAL",
    "base_building": "BASE-BUILDING (REDA)",
    "capitulation": "VALUE DALAM — MASIH GEJOLAK",
    "falling_knife": "KOREKSI — PISAU JATUH",
    "overheated": "ZONA PANAS (HINDARI KEJAR)",
    "neutral": "NETRAL",
}

PHASE_NOTES = {
    "confirmed_turn": (
        "Harga sudah di area value DAN mulai merebut kembali 20DMA. "
        "Secara historis ini fase dengan probabilitas reversal tertinggi dan sisa penurunan (MAE) paling kecil."
    ),
    "base_building": (
        "Harga di area value DAN volatilitas jangka pendek mulai mereda (vol 20H < 0,75x vol 60H). "
        "Secara historis kompresi volatilitas di zona murah memangkas MAE hampir setengahnya."
    ),
    "capitulation": (
        "Area valuasi sudah sangat murah, tapi volatilitas masih tinggi (tekanan jual belum benar-benar reda). "
        "Eksekusi terbaik: cicil sebagian di harga sekarang, sisanya pasang limit bertahap di zona konfluensi bawah."
    ),
    "falling_knife": (
        "Drawdown sudah masuk, tapi struktur value belum dalam dan volatilitas masih tinggi. "
        "Jalankan DCA rutin tanpa buru-buru all-in; tunggu kompresi volatilitas atau area konfluensi lebih dalam."
    ),
    "overheated": (
        "Skor panas siklus sedang nyala. Bukan lokasi yang bagus untuk mencari reversal naik."
    ),
    "neutral": (
        "Tidak sedang di zona reversal dalam maupun panas. DCA 1x terjadwal tetap jalan."
    ),
}


@dataclass(frozen=True)
class ReversalPoint:
    asset: str
    day: date
    close: float
    high: float
    low: float
    volume: float | None
    ath: float
    drawdown: float
    sma20: float | None
    sma200: float | None
    sma1400: float | None
    mayer: float | None
    mayer_pct: float | None
    mvrv: float | None
    mvrv_pct: float | None
    pe: float | None
    pe_pct: float | None
    buyback_yield: float | None  # 1 / pe untuk HYPE (pendapatan holder disetahunkan / mcap)
    vol20: float | None
    vol60: float | None
    vol_ratio: float | None  # vol20 / vol60; < 0.75 = kompresi volatilitas
    reclaim_20dma: bool
    funding_7d: float | None
    oi_dd30: float | None  # penurunan OI dari puncak 30H (deleveraging)
    stables_chg30: float | None  # perubahan suplai stablecoin 30H (lag 1H)
    rsi14: float | None
    wrsi14: float | None
    bull_rsi_div: bool  # dilacak transparan untuk bukti backtest (jebakan TA)
    heat_score: int


@dataclass(frozen=True)
class ReversalScore:
    score: int
    max_score: int
    value_score: int
    exhaustion_score: int
    phase: str
    parts: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Anchor:
    label: str
    price: float
    weight: int
    kind: str  # "cycle", "valuation", "volume", "swing", "risk"


@dataclass(frozen=True)
class EntryZone:
    rank: int
    low: float
    high: float
    mid: float
    distance_pct: float
    strength: int
    status: str  # "in_zone", "below", "above"
    anchors: list[Anchor]
    invalidation_warning: bool = False


@dataclass(frozen=True)
class DcaLeg:
    label: str
    order_type: str  # "market" | "limit"
    price: float
    distance_pct: float
    share: float
    idr: float
    usd: float | None
    coins: float | None
    note: str = ""


@dataclass(frozen=True)
class DcaPlan:
    asset: str
    phase: str
    total_idr: float
    fx_rate: float | None
    invalidated: bool
    summary: str
    legs: list[DcaLeg]
    warnings: list[str] = field(default_factory=list)


def compute_rsi(closes: list[float], period: int = 14) -> list[float | None]:
    """Wilder RSI tanpa melihat masa depan."""
    out: list[float | None] = [None] * len(closes)
    if len(closes) <= period:
        return out
    gains, losses = [], []
    for i in range(1, period + 1):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0.0))
        losses.append(max(-diff, 0.0))
    avg_g = sum(gains) / period
    avg_l = sum(losses) / period
    out[period] = 100.0 if avg_l == 0 else 100.0 - 100.0 / (1.0 + avg_g / avg_l)
    for i in range(period + 1, len(closes)):
        diff = closes[i] - closes[i - 1]
        avg_g = (avg_g * (period - 1) + max(diff, 0.0)) / period
        avg_l = (avg_l * (period - 1) + max(-diff, 0.0)) / period
        out[i] = 100.0 if avg_l == 0 else 100.0 - 100.0 / (1.0 + avg_g / avg_l)
    return out


def compute_weekly_rsi(days: list[date], closes: list[float], period: int = 14) -> list[float | None]:
    """Weekly RSI harian menggunakan penutupan minggu ISO sebelumnya + close hari ini (zero look-ahead)."""
    out: list[float | None] = [None] * len(closes)
    week_closes: list[float] = []
    cur_week: tuple[int, int] | None = None
    last_close: float | None = None
    for i, (day, close) in enumerate(zip(days, closes)):
        wk = day.isocalendar()[:2]
        if cur_week is not None and wk != cur_week and last_close is not None:
            week_closes.append(last_close)
        cur_week = wk
        last_close = close
        series = week_closes + [close]
        if len(series) > period:
            tail = series[-(period * 4 + 1) :]
            gains, losses = [], []
            for j in range(1, period + 1):
                diff = tail[j] - tail[j - 1]
                gains.append(max(diff, 0.0))
                losses.append(max(-diff, 0.0))
            ag = sum(gains) / period
            al = sum(losses) / period
            for j in range(period + 1, len(tail)):
                diff = tail[j] - tail[j - 1]
                ag = (ag * (period - 1) + max(diff, 0.0)) / period
                al = (al * (period - 1) + max(-diff, 0.0)) / period
            out[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out


def realized_vol(closes: list[float], window: int) -> list[float | None]:
    """Volatilitas tahunan dari log-return harian dalam jendela `window` hari terakhir."""
    n = len(closes)
    out: list[float | None] = [None] * n
    if n <= window:
        return out
    rets = [0.0] + [
        math.log(closes[i] / closes[i - 1]) if closes[i] > 0 and closes[i - 1] > 0 else 0.0
        for i in range(1, n)
    ]
    for i in range(window, n):
        seg = rets[i - window + 1 : i + 1]
        out[i] = statistics.pstdev(seg) * math.sqrt(365.0)
    return out


def _trailing_funding(funding: dict[date, float], day: date, lookback: int = 7, min_obs: int = 4) -> float | None:
    vals = []
    for offset in range(lookback):
        value = funding.get(day - timedelta(days=offset))
        if value is not None:
            vals.append(value)
    if len(vals) < min_obs:
        return None
    return sum(vals) / len(vals)


def _oi_flush(oi_map: dict[date, float], day: date, lookback: int = 30) -> float | None:
    cur = None
    ref_day = day
    for offset in range(3):
        d = day - timedelta(days=offset)
        if d in oi_map:
            cur = oi_map[d]
            ref_day = d
            break
    if cur is None:
        return None
    hist = [
        oi_map[ref_day - timedelta(days=k)]
        for k in range(1, lookback + 1)
        if (ref_day - timedelta(days=k)) in oi_map
    ]
    if len(hist) < max(lookback // 2, 5):
        return None
    peak = max(hist)
    if peak <= 0:
        return None
    return (peak - cur) / peak


def _stables_change(stables: dict[date, float], day: date, lookback: int = 30, lag: int = 1) -> float | None:
    # Cari data terbaru <= day - lag (maks stale 5 hari)
    def pick(target: date) -> float | None:
        for offset in range(6):
            val = stables.get(target - timedelta(days=offset))
            if val is not None and val > 0:
                return val
        return None

    now = pick(day - timedelta(days=lag))
    prev = pick(day - timedelta(days=lag + lookback))
    if now is None or prev is None or prev <= 0:
        return None
    return now / prev - 1.0


def build_reversal(
    cycle_points: list[CyclePoint],
    cfg: dict,
    *,
    ohlcv: dict[date, tuple[float, float, float, float, float]] | None = None,
    funding_daily: dict[date, float] | None = None,
    open_interest: dict[date, float] | None = None,
    stables: dict[date, float] | None = None,
) -> list[ReversalPoint]:
    """Bangun deret harian fitur reversal tanpa look-ahead."""
    if not cycle_points:
        return []
    rev_cfg = cfg["reversal"]
    v2 = cfg["v2"]
    ohlcv = ohlcv or {}
    funding_daily = funding_daily or {}
    open_interest = open_interest or {}
    stables = stables or {}

    days = [p.day for p in cycle_points]
    closes = [p.close for p in cycle_points]
    vol_s = int(rev_cfg["vol_short_days"])
    vol_l = int(rev_cfg["vol_long_days"])
    sma_n = int(rev_cfg["reclaim_sma_days"])
    rec_lb = int(rev_cfg["reclaim_lookback_days"])
    rec_min = int(rev_cfg["reclaim_min_below_days"])
    rsi_n = int(rev_cfg["rsi_days"])
    oi_days = int(rev_cfg["oi_flush_days"])
    f_lb = int(v2["funding_lookback_days"])
    f_min = int(v2["funding_min_obs"])

    sma20 = rolling_mean(closes, sma_n)
    vol20 = realized_vol(closes, vol_s)
    vol60 = realized_vol(closes, vol_l)
    rsi14 = compute_rsi(closes, rsi_n)
    wrsi14 = compute_weekly_rsi(days, closes, rsi_n)

    out: list[ReversalPoint] = []
    for i, point in enumerate(cycle_points):
        candle = ohlcv.get(point.day)
        hi = candle[1] if candle is not None else point.close
        lo = candle[2] if candle is not None else point.close
        vol = candle[4] if candle is not None else None

        v20, v60 = vol20[i], vol60[i]
        vratio = None if (v20 is None or v60 is None or v60 <= 0) else v20 / v60

        reclaim = False
        if i >= rec_lb and sma20[i] is not None and point.close > sma20[i]:
            below_cnt = sum(
                1 for k in range(i - rec_lb, i) if sma20[k] is not None and closes[k] < sma20[k]
            )
            if below_cnt >= rec_min:
                reclaim = True

        # Bullish RSI divergence dilacak transparan buat dibuktikan (di backtest justru sering jebakan)
        bull_div = False
        if i >= 45 and rsi14[i] is not None and rsi14[i] <= 42:
            prev_idx = min(range(i - 45, i - 7), key=lambda k: closes[k])
            if (
                rsi14[prev_idx] is not None
                and closes[i] <= closes[prev_idx] * 1.02
                and rsi14[i] >= rsi14[prev_idx] + 4.0
                and rsi14[prev_idx] < 35
            ):
                bull_div = True

        buyback = (1.0 / point.pe) if (point.pe is not None and point.pe > 0) else None
        heat = heat_score(point, cfg).score

        out.append(
            ReversalPoint(
                asset=point.asset,
                day=point.day,
                close=point.close,
                high=hi,
                low=lo,
                volume=vol,
                ath=point.ath,
                drawdown=point.drawdown,
                sma20=sma20[i],
                sma200=point.sma200,
                sma1400=point.sma1400,
                mayer=point.mayer,
                mayer_pct=point.mayer_pct,
                mvrv=point.mvrv,
                mvrv_pct=point.mvrv_pct,
                pe=point.pe,
                pe_pct=point.pe_pct,
                buyback_yield=buyback,
                vol20=v20,
                vol60=v60,
                vol_ratio=vratio,
                reclaim_20dma=reclaim,
                funding_7d=_trailing_funding(funding_daily, point.day, f_lb, f_min),
                oi_dd30=_oi_flush(open_interest, point.day, oi_days),
                stables_chg30=_stables_change(stables, point.day, 30, 1),
                rsi14=rsi14[i],
                wrsi14=wrsi14[i],
                bull_rsi_div=bull_div,
                heat_score=heat,
            )
        )
    return out


def reversal_score(point: ReversalPoint, cfg: dict) -> ReversalScore:
    """Skor kesiapan reversal: gabungan lokasi value struktural + tanda kelelahan jual."""
    rev = cfg["reversal"]
    v2 = cfg["v2"]
    dd_core = float(v2["drawdown_core"])
    dd_deep = float(v2["drawdown_deep"])
    vol_thr = float(rev["vol_compress_ratio"])

    parts: dict[str, int] = {}
    parts["dd_core"] = 1 if point.drawdown >= dd_core else 0
    parts["dd_deep"] = 1 if point.drawdown >= dd_deep else 0

    if point.asset.upper() == "BTC":
        wma_buf = float(rev["btc_wma_buffer"])
        mvrv_cut = float(rev["btc_mvrv_pct_cheap"])
        parts["near_200wma"] = 1 if (point.sma1400 is not None and point.close <= point.sma1400 * wma_buf) else 0
        mvrv_cheap = (
            (point.mvrv_pct is not None and point.mvrv_pct <= mvrv_cut)
            or (point.mvrv is not None and point.mvrv < float(cfg["cycle"]["value_mvrv_below"]))
        )
        parts["mvrv_cheap"] = 1 if mvrv_cheap else 0
        val_score = parts["dd_core"] + parts["dd_deep"] + parts["near_200wma"] + parts["mvrv_cheap"]
        max_score = 6
    else:
        mayer_cut = float(rev["hype_mayer_cheap"])
        pe_cut = float(rev["hype_pe_pct_cheap"])
        val_cheap = (
            (point.mayer is not None and point.mayer < mayer_cut)
            or (point.pe_pct is not None and point.pe_pct <= pe_cut)
        )
        parts["val_cheap"] = 1 if val_cheap else 0
        val_score = parts["dd_core"] + parts["dd_deep"] + parts["val_cheap"]
        max_score = 5

    # Pilar kelelahan / infleksi hanya aktif jika drawdown sudah masuk inti (>= 25%).
    in_core = point.drawdown >= dd_core
    vol_comp = in_core and point.vol_ratio is not None and point.vol_ratio < vol_thr
    inflection = in_core and (point.reclaim_20dma or (point.funding_7d is not None and point.funding_7d < 0))
    parts["vol_compress"] = 1 if vol_comp else 0
    parts["inflection"] = 1 if inflection else 0
    exh_score = parts["vol_compress"] + parts["inflection"]

    phase = phase_key(point, val_score, vol_comp, cfg)
    return ReversalScore(
        score=val_score + exh_score,
        max_score=max_score,
        value_score=val_score,
        exhaustion_score=exh_score,
        phase=phase,
        parts=parts,
    )


def phase_key(point: ReversalPoint, val_score: int, vol_comp: bool, cfg: dict) -> str:
    dd_core = float(cfg["v2"]["drawdown_core"])
    sell_min = min(int(b["min_heat"]) for b in cfg["cycle"]["sell_bands"])
    if point.heat_score >= sell_min:
        return "overheated"
    if point.drawdown < dd_core and val_score < 2:
        return "neutral"
    is_btc = point.asset.upper() == "BTC"
    deep_val = val_score >= (3 if is_btc else 2)
    meaningful_val = val_score >= 2
    if meaningful_val and point.reclaim_20dma:
        return "confirmed_turn"
    if meaningful_val and vol_comp:
        return "base_building"
    if deep_val:
        return "capitulation"
    if point.drawdown >= dd_core:
        return "falling_knife"
    return "neutral"


def volume_support_nodes(
    points: list[ReversalPoint],
    *,
    lookback_days: int = 365,
    bins: int = 28,
    max_nodes: int = 3,
) -> list[tuple[float, float]]:
    """Cari area harga ber-volume tinggi (High-Volume Nodes) di bawah/sekitar harga sekarang.

    Menggunakan jendela `lookback_days` terakhir dari data yang sudah terjadi (zero look-ahead).
    Return list (price_mid, volume_share).
    """
    if not points:
        return []
    tail = points[-lookback_days:]
    valid = [p for p in tail if p.volume is not None and p.volume > 0 and p.low > 0 and p.high >= p.low]
    if len(valid) < 30:
        return []
    lo = min(p.low for p in valid)
    hi = max(p.high for p in valid)
    if hi <= lo * 1.05:
        return []
    log_lo = math.log(lo)
    log_hi = math.log(hi)
    step = (log_hi - log_lo) / bins
    hist = [0.0] * bins
    for p in valid:
        usd_vol = p.volume * p.close
        b0 = max(0, min(bins - 1, int((math.log(p.low) - log_lo) / step)))
        b1 = max(0, min(bins - 1, int((math.log(p.high) - log_lo) / step)))
        span = b1 - b0 + 1
        share = usd_vol / span
        for b in range(b0, b1 + 1):
            hist[b] += share
    total = sum(hist)
    if total <= 0:
        return []

    current = points[-1].close
    candidates: list[tuple[float, float]] = []
    for b in range(bins):
        left = hist[b - 1] if b > 0 else 0.0
        right = hist[b + 1] if b + 1 < bins else 0.0
        if hist[b] >= left and hist[b] >= right and hist[b] > 0:
            mid = math.exp(log_lo + (b + 0.5) * step)
            # Fokus pada rak volume support (dari -45% sampai +5% harga sekarang)
            if current * 0.55 <= mid <= current * 1.05:
                candidates.append((mid, hist[b] / total))
    candidates.sort(key=lambda item: item[1], reverse=True)
    picked: list[tuple[float, float]] = []
    for price, share in candidates:
        if all(abs(price / other - 1.0) >= 0.07 for other, _ in picked):
            picked.append((price, share))
        if len(picked) >= max_nodes:
            break
    return sorted(picked, key=lambda item: item[0], reverse=True)


def swing_lows(points: list[ReversalPoint], lookback_days: int = 365, order: int = 10, max_levels: int = 2) -> list[tuple[date, float]]:
    """Cari swing low historis yang terkonfirmasi (sudah lewat minimal `order` hari) di bawah/dekat harga sekarang."""
    if len(points) < order * 2 + 1:
        return []
    tail = points[-lookback_days:]
    current = points[-1].close
    found: list[tuple[date, float]] = []
    for i in range(order, len(tail) - order):
        val = tail[i].low
        if val <= current * 1.03 and val >= current * 0.50:
            left = min(tail[k].low for k in range(i - order, i))
            right = min(tail[k].low for k in range(i + 1, i + order + 1))
            if val <= left and val <= right:
                found.append((tail[i].day, val))
    # Ambil swing low paling dalam & paling baru yang saling terpisah >= 6%
    found.sort(key=lambda item: item[1])
    picked: list[tuple[date, float]] = []
    for day, px in found:
        if all(abs(px / other - 1.0) >= 0.06 for _, other in picked):
            picked.append((day, px))
        if len(picked) >= max_levels:
            break
    return picked


def _collect_buy_anchors(points: list[ReversalPoint], cfg: dict) -> list[Anchor]:
    if not points:
        return []
    point = points[-1]
    cyc = cfg["cycle"]
    v2 = cfg["v2"]
    rev = cfg["reversal"]
    anchors: list[Anchor] = []

    dd_core = float(v2["drawdown_core"])
    dd_deep = float(v2["drawdown_deep"])
    anchors.append(Anchor(f"Drawdown {dd_core*100:.0f}% dari ATH (v2 1,5x)", point.ath * (1 - dd_core), 1, "cycle"))
    anchors.append(Anchor(f"Drawdown {dd_deep*100:.0f}% dari ATH (v2 2x)", point.ath * (1 - dd_deep), 2, "cycle"))
    anchors.append(Anchor("Drawdown 60% dari ATH (zona bear dalam)", point.ath * 0.40, 2, "cycle"))

    if point.asset.upper() == "BTC":
        if point.sma1400:
            anchors.append(Anchor("200WMA (historis win 90%–100%)", point.sma1400, 3, "valuation"))
        if point.sma200:
            anchors.append(
                Anchor(
                    f"Mayer {float(cyc['value_mayer_below']):.1f} (value +1)".replace(".", ","),
                    point.sma200 * float(cyc["value_mayer_below"]),
                    2,
                    "valuation",
                )
            )
        if point.mvrv and point.mvrv > 0:
            realized = point.close / point.mvrv
            anchors.append(Anchor("Realized Price / MVRV 1,0 (win 88%–96%)", realized, 3, "valuation"))
            # Estimasi harga MVRV persentil 15 (4 tahun)
            cutoff = point.day - timedelta(days=int(cyc["pct_window_days"]))
            mvrv_hist = sorted(p.mvrv for p in points[:-1] if p.day >= cutoff and p.mvrv is not None)
            if mvrv_hist:
                idx = max(0, min(len(mvrv_hist) - 1, int(float(rev["btc_mvrv_pct_cheap"]) * len(mvrv_hist))))
                mvrv_p15 = mvrv_hist[idx]
                anchors.append(
                    Anchor(
                        f"MVRV persentil 15 ({mvrv_p15:.2f})".replace(".", ","),
                        realized * mvrv_p15,
                        2,
                        "valuation",
                    )
                )
    else:
        if point.sma200:
            anchors.append(
                Anchor(
                    f"Mayer {float(rev['hype_mayer_cheap']):.2f} (value murah HYPE)".replace(".", ","),
                    point.sma200 * float(rev["hype_mayer_cheap"]),
                    2,
                    "valuation",
                )
            )
            anchors.append(
                Anchor(
                    f"Mayer {float(cyc['value_mayer_below']):.1f} (value +1)".replace(".", ","),
                    point.sma200 * float(cyc["value_mayer_below"]),
                    2,
                    "valuation",
                )
            )
        if point.pe and point.pe > 0:
            pe_hist = sorted(p.pe for p in points[:-1] if p.pe is not None)
            if len(pe_hist) >= 60:
                idx = max(0, min(len(pe_hist) - 1, int(float(rev["hype_pe_pct_cheap"]) * len(pe_hist))))
                pe_p25 = pe_hist[idx]
                # Harga estimasi di mana P/E turun ke persentil 25 (dengan asumsi revenue 30H tetap)
                implied_px = point.close * (pe_p25 / point.pe)
                anchors.append(
                    Anchor(
                        f"P/E persentil 25 (~{pe_p25:.1f}x)".replace(".", ","),
                        implied_px,
                        2,
                        "valuation",
                    )
                )
        inv = cfg["dca"].get("hype_invalidation_close")
        if inv:
            anchors.append(Anchor(f"Batas invalidation HYPE (${float(inv):.0f})", float(inv), 2, "risk"))

    # Tambahkan rak volume historis (High-Volume Nodes) & Swing Lows dari OHLCV
    vp_days = int(rev["volume_profile_days"])
    vp_bins = int(rev["volume_profile_bins"])
    for px, share in volume_support_nodes(points, lookback_days=vp_days, bins=vp_bins):
        anchors.append(Anchor(f"Rak volume tinggi 1 thn ({share*100:.1f}% vol)".replace(".", ","), px, 2, "volume"))
    for sday, px in swing_lows(points, lookback_days=vp_days):
        anchors.append(Anchor(f"Swing low ({sday.isoformat()})", px, 1, "swing"))

    # Buang anchor yang terlalu jauh di atas (> +25% dari harga sekarang) atau <= 0
    return [a for a in anchors if 0 < a.price <= point.close * 1.25]


def entry_zones(points: list[ReversalPoint], cfg: dict) -> list[EntryZone]:
    """Kelompokkan level support yang berdekatan (<= zone_cluster_pct) menjadi zona beli konfluensi."""
    if not points:
        return []
    point = points[-1]
    close = point.close
    cluster_pct = float(cfg["reversal"]["zone_cluster_pct"])
    inv_level = float(cfg["dca"]["hype_invalidation_close"]) if point.asset.upper() == "HYPE" else None

    anchors = sorted(_collect_buy_anchors(points, cfg), key=lambda a: a.price, reverse=True)
    if not anchors:
        return []

    clusters: list[list[Anchor]] = [[anchors[0]]]
    for anchor in anchors[1:]:
        top_px = clusters[-1][0].price
        if top_px > 0 and (top_px - anchor.price) / top_px <= cluster_pct:
            clusters[-1].append(anchor)
        else:
            clusters.append([anchor])

    raw_zones: list[EntryZone] = []
    for group in clusters:
        lo = min(a.price for a in group)
        hi = max(a.price for a in group)
        # Kalau cuma 1 anchor, beri pita tipis ±1,5% agar terbaca sebagai area harga
        if len(group) == 1:
            lo = lo * 0.985
            hi = hi * 1.015
        mid = (lo + hi) / 2.0
        strength = sum(a.weight for a in group) + (len(group) - 1)
        if lo <= close <= hi:
            status = "in_zone"
        elif hi < close:
            status = "below"
        else:
            status = "above"
        warn = inv_level is not None and mid < inv_level
        raw_zones.append(
            EntryZone(
                rank=0,
                low=lo,
                high=hi,
                mid=mid,
                distance_pct=mid / close - 1.0,
                strength=strength,
                status=status,
                anchors=group,
                invalidation_warning=warn,
            )
        )

    # Ranking: prioritaskan zona yang saat ini dimasuki / di bawah harga dengan konfluensi tertinggi
    ordered = sorted(
        raw_zones,
        key=lambda z: (
            0 if z.status == "in_zone" else (1 if z.status == "below" else 2),
            -z.strength,
            abs(z.distance_pct),
        ),
    )
    ranked = [
        EntryZone(
            rank=idx + 1,
            low=z.low,
            high=z.high,
            mid=z.mid,
            distance_pct=z.distance_pct,
            strength=z.strength,
            status=z.status,
            anchors=z.anchors,
            invalidation_warning=z.invalidation_warning,
        )
        for idx, z in enumerate(ordered)
    ]
    # Untuk tampilan tabel & chart, urutkan dari harga tertinggi ke terendah
    return sorted(ranked, key=lambda z: z.mid, reverse=True)


def build_dca_plan(
    point: ReversalPoint,
    rev: ReversalScore,
    zones: list[EntryZone],
    *,
    tranche_idr: float,
    fx_rate: float | None,
    invalidated: bool,
    cfg: dict,
) -> DcaPlan:
    """Terjemahkan tranche v2 + fase bottoming menjadi rencana eksekusi market vs limit ladder."""
    warnings: list[str] = []
    is_hype = point.asset.upper() == "HYPE"
    inv_level = float(cfg["dca"]["hype_invalidation_close"]) if is_hype else None

    if is_hype and inv_level is not None:
        dist_inv = point.close / inv_level - 1.0
        if invalidated:
            warnings.append(
                f"Invalidation HYPE NYALA (close < ${inv_level:.0f}): tranche v2 hari ini Rp 0."
            )
        elif dist_inv <= 0.10:
            pct_s = f"{dist_inv*100:.1f}".replace(".", ",")
            warnings.append(
                f"HYPE hanya {pct_s}% di atas batas invalidation ${inv_level:.0f}. "
                "Perhatikan: zona value dalam HYPE (Mayer < 0,85 / DD 50%) berada di sekitar atau di bawah $60."
            )

    if point.oi_dd30 is not None and point.oi_dd30 >= float(cfg["reversal"]["oi_flush_threshold"]):
        oi_s = f"{point.oi_dd30*100:.1f}".replace(".", ",")
        warnings.append(
            f"OI futures turun {oi_s}% dari puncak 30H — leverage spekulatif sudah banyak tersapu."
        )

    if invalidated or tranche_idr <= 0:
        return DcaPlan(
            asset=point.asset,
            phase=rev.phase,
            total_idr=0.0,
            fx_rate=fx_rate,
            invalidated=True,
            summary="Tranche hari ini Rp 0 karena bendera invalidation menyala.",
            legs=[],
            warnings=warnings,
        )

    # Pilih maksimal 2 target limit valid di bawah harga sekarang
    below = [z for z in zones if z.status == "below" and not z.invalidation_warning]
    # Urutkan berdasarkan kekuatan konfluensi lalu kedekatan harga
    below.sort(key=lambda z: (-z.strength, -z.mid))
    targets = sorted(below[:2], key=lambda z: z.mid, reverse=True)

    # Tentukan rasio market vs limit sesuai fase reversal
    if rev.phase in ("confirmed_turn", "base_building"):
        splits = [0.70, 0.30] if len(targets) >= 1 else [1.0]
        targets = targets[:1]
        summary = (
            "Fase reversal awal / base-building: eksekusi mayoritas (70%) di harga sekarang "
            "biar nggak ketinggalan pantulan, sisanya (30%) jaring wick di zona support terdekat."
            if targets
            else "Fase reversal awal / base-building: eksekusi 100% tranche di harga sekarang."
        )
    elif rev.phase == "capitulation":
        if len(targets) >= 2:
            splits = [0.40, 0.35, 0.25]
        elif len(targets) == 1:
            splits = [0.55, 0.45]
        else:
            splits = [1.0]
        summary = (
            "Zona valuasi sudah dalam tapi volatilitas masih tinggi: pecah tranche — "
            "sebagian beli sekarang untuk kunci posisi di area murah, sisanya pasang limit di zona konfluensi bawah."
        )
    elif rev.phase == "falling_knife":
        if len(targets) >= 2:
            splits = [0.50, 0.30, 0.20]
        elif len(targets) == 1:
            splits = [0.60, 0.40]
        else:
            splits = [1.0]
        summary = (
            "Koreksi belum menunjukkan kompresi volatilitas: setengah beli terjadwal sekarang, "
            "setengahnya pasang limit di zona support di bawah."
        )
    else:
        splits = [1.0]
        targets = []
        summary = "Kondisi netral / panas: jalankan DCA 1x terjadwal biasa tanpa mengejar."

    def make_leg(label: str, order_type: str, px: float, share: float, note: str) -> DcaLeg:
        idr = tranche_idr * share
        usd = (idr / fx_rate) if (fx_rate and fx_rate > 0) else None
        coins = (usd / px) if (usd is not None and px > 0) else None
        return DcaLeg(
            label=label,
            order_type=order_type,
            price=px,
            distance_pct=px / point.close - 1.0,
            share=share,
            idr=idr,
            usd=usd,
            coins=coins,
            note=note,
        )

    legs = [make_leg("Eksekusi sekarang (Market / DCA)", "market", point.close, splits[0], "Kunci alokasi jadwal 14 hari")]
    for idx, (zone, share) in enumerate(zip(targets, splits[1:]), start=1):
        top_anchors = " + ".join(a.label for a in zone.anchors[:2])
        legs.append(
            make_leg(
                f"Limit Zona #{idx} (konfluensi {zone.strength})",
                "limit",
                zone.mid,
                share,
                top_anchors,
            )
        )

    return DcaPlan(
        asset=point.asset,
        phase=rev.phase,
        total_idr=tranche_idr,
        fx_rate=fx_rate,
        invalidated=False,
        summary=summary,
        legs=legs,
        warnings=warnings,
    )
