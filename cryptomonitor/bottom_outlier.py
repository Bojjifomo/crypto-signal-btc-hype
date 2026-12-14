"""Potential Bottom & Statistical Outlier DCA Engine (stdlib only, 0 API keys).

Separates genuine statistical exhaustion bottoms (extreme negative funding z-score,
massive selling volume climax, RSI oversold + bullish divergence) from falling knives,
and simulates average-down breakeven math without modifying locked v2 DCA rules.
"""
from __future__ import annotations

import math
import statistics
from typing import Any


def _to_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        v = float(val)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def compute_rsi(closes: list[float], period: int = 14) -> list[float]:
    """Compute Wilder's RSI series from daily closes."""
    vals = [float(c) for c in (closes or []) if _to_float(c) is not None]
    if len(vals) < period + 1:
        return []
    gains = [max(0.0, vals[i] - vals[i - 1]) for i in range(1, len(vals))]
    losses = [max(0.0, vals[i - 1] - vals[i]) for i in range(1, len(vals))]
    avg_g = sum(gains[:period]) / period
    avg_l = sum(losses[:period]) / period

    def _rsi(g: float, l: float) -> float:
        if l <= 1e-12:
            return 100.0 if g > 0 else 50.0
        rs = g / l
        return round(100.0 - (100.0 / (1.0 + rs)), 2)

    out = [_rsi(avg_g, avg_l)]
    for i in range(period, len(gains)):
        avg_g = (avg_g * (period - 1) + gains[i]) / period
        avg_l = (avg_l * (period - 1) + losses[i]) / period
        out.append(_rsi(avg_g, avg_l))
    return out


def detect_bullish_divergence(closes: list[float], rsis: list[float], lookback: int = 14) -> bool:
    """True when recent price makes a lower low while RSI makes a higher low."""
    if not closes or not rsis:
        return False
    n = min(len(closes), len(rsis), max(6, int(lookback)))
    if n < 6:
        return False
    c_win = closes[-n:]
    r_win = rsis[-n:]
    mid = n // 2
    p1_idx = min(range(mid), key=lambda i: c_win[i])
    p2_idx = min(range(mid, n), key=lambda i: c_win[i])
    price_lower_low = c_win[p2_idx] < c_win[p1_idx] * 0.995
    rsi_higher_low = r_win[p2_idx] > r_win[p1_idx] + 2.0 and r_win[p1_idx] <= 38.0
    return bool(price_lower_low and rsi_higher_low)


def compute_zscore(series: list[float]) -> float | None:
    """Compute z-score of the latest value against the prior window."""
    vals = [float(x) for x in (series or []) if _to_float(x) is not None]
    if len(vals) < 6:
        return None
    hist = vals[:-1]
    sd = statistics.pstdev(hist)
    if sd <= 1e-12:
        return 0.0
    mu = statistics.fmean(hist)
    return round((vals[-1] - mu) / sd, 2)


def evaluate_bottom_outlier(
    symbol: str,
    asset: dict[str, Any] | None,
    *,
    closes: list[float] | None = None,
    volumes: list[float] | None = None,
    funding_history: list[float] | None = None,
) -> dict[str, Any]:
    """Score statistical bottom/exhaustion confluence (0-100) with a Falling-Knife Guard."""
    a = asset if isinstance(asset, dict) else {}
    sym = str(symbol).upper()
    score = 0
    outliers: list[str] = []
    reasons: list[str] = []

    # 1. Extreme Negative Funding Outlier (0-25 pts)
    funding_apr = _to_float(a.get("funding_apr"))
    funding_z = compute_zscore(funding_history) if funding_history else None
    if (funding_z is not None and funding_z <= -2.0) or (funding_apr is not None and funding_apr <= -15.0):
        score += 25
        tag = f"Funding Outlier (z={funding_z:+.1f})" if funding_z is not None else f"Funding Ekstrem ({funding_apr:+.1f}% APR)"
        outliers.append(tag)
        reasons.append(tag)
    elif (funding_z is not None and funding_z <= -1.3) or (funding_apr is not None and funding_apr <= -5.0):
        score += 12
        reasons.append(f"Funding negatif ({funding_apr:+.1f}% APR)" if funding_apr is not None else f"Funding z={funding_z:+.1f}")

    # 2. Massive Selling Volume Climax (0-25 pts)
    vol_z = compute_zscore(volumes) if volumes else None
    vol_ratio = None
    if volumes and len(volumes) >= 6:
        base_v = statistics.fmean(volumes[:-1][-20:])
        if base_v > 0:
            vol_ratio = round(volumes[-1] / base_v, 2)
    chg_24h = _to_float(a.get("change_24h"))
    is_selling_bar = (chg_24h is not None and chg_24h < 0) or (closes is not None and len(closes) >= 2 and closes[-1] < closes[-2])
    if is_selling_bar and ((vol_z is not None and vol_z >= 2.5) or (vol_ratio is not None and vol_ratio >= 2.5)):
        score += 25
        tag = f"Selling Volume Climax ({vol_ratio:.1f}x avg)" if vol_ratio is not None else f"Selling Volume Outlier (z={vol_z:+.1f})"
        outliers.append(tag)
        reasons.append(tag)
    elif is_selling_bar and ((vol_z is not None and vol_z >= 1.6) or (vol_ratio is not None and vol_ratio >= 1.8)):
        score += 12
        reasons.append(f"Volume jual tinggi ({vol_ratio:.1f}x avg)" if vol_ratio is not None else f"Volume z={vol_z:+.1f}")

    # 3. Technical Oversold + Bullish RSI Divergence (0-25 pts)
    rsis = compute_rsi(closes) if closes else []
    rsi_now = rsis[-1] if rsis else _to_float(a.get("rsi_14"))
    bull_div = detect_bullish_divergence(closes or [], rsis) if (closes and rsis) else False
    if rsi_now is not None and rsi_now <= 25.0:
        score += 15
        outliers.append(f"RSI Ekstrem ({rsi_now:.1f})")
        reasons.append(f"Daily RSI {rsi_now:.1f} <= 25")
    elif rsi_now is not None and rsi_now <= 32.0:
        score += 10
        reasons.append(f"Daily RSI oversold ({rsi_now:.1f})")
    if bull_div:
        score += 10
        outliers.append("Bullish RSI Divergence")
        reasons.append("Bullish RSI divergence (price LL, RSI HL)")

    # 4. Structural Discount (0-15 pts)
    dd = _to_float(a.get("drawdown_pct"))
    pos_90 = _to_float(a.get("range_90d_pos_pct"))
    if (dd is not None and abs(dd) >= 40.0) or (pos_90 is not None and pos_90 <= 10.0):
        score += 15
        reasons.append(f"Diskon dalam (-{abs(dd):.1f}% ATH)" if dd is not None else f"Bottom 10% range 90H")
    elif (dd is not None and abs(dd) >= 25.0) or (pos_90 is not None and pos_90 <= 20.0):
        score += 9
        reasons.append(f"Zona diskon (-{abs(dd):.1f}% ATH)" if dd is not None else f"Bottom 20% range 90H")

    # 5. Stabilization / Absorption (0-10 pts)
    stabilized = False
    if closes and len(closes) >= 3:
        # Either green bounce candle after red flush, or holding above prior bar's close
        if closes[-1] >= closes[-2] and closes[-2] < closes[-3]:
            stabilized = True
            score += 10
            reasons.append("Stabilisasi / rebound candle setelah flush")
    elif bull_div:
        stabilized = True
        score += 6

    score = min(100, score)

    # Falling-Knife Guard: sharp drop without statistical outlier / divergence / stabilization
    knife_warning = bool(
        (chg_24h is not None and chg_24h <= -6.0)
        and len(outliers) == 0
        and not bull_div
        and not stabilized
    )

    if knife_warning:
        verdict = "FALLING KNIFE · WAIT"
        tone = "red"
        action = "JANGAN tangkap pisau jatuh — belum ada funding outlier, volume climax, atau RSI divergence."
    elif score >= 65 and len(outliers) >= 2:
        verdict = "EXTREME BOTTOM OUTLIER"
        tone = "green"
        action = "Confluence outlier bottom tercapai — layak eksekusi tranche DCA untuk potong average."
    elif score >= 45:
        verdict = "ACCUMULATION WATCH"
        tone = "amber"
        action = "Mulai masuk zona oversold — siapkan limit order bertahap, tunggu konfirmasi flush/reclaim."
    else:
        verdict = "NO BOTTOM SIGNAL"
        tone = "neutral"
        action = "Belum ada sinyal outlier bottom — simpan peluru (dry powder)."

    return {
        "symbol": sym,
        "score": score,
        "verdict": verdict,
        "tone": tone,
        "is_outlier_bottom": bool(not knife_warning and score >= 65 and len(outliers) >= 2),
        "knife_warning": knife_warning,
        "rsi_14": rsi_now,
        "bullish_divergence": bull_div,
        "funding_z": funding_z,
        "vol_ratio": vol_ratio,
        "vol_z": vol_z,
        "outliers": outliers,
        "reasons": reasons,
        "action": action,
    }


def simulate_average_down(
    current_qty: float,
    current_avg: float,
    current_price: float,
    tranches: list[dict[str, float]],
) -> dict[str, Any]:
    """Simulate how planned DCA tranches lower average entry price and breakeven gain needed."""
    qty = max(0.0, float(current_qty or 0.0))
    avg = max(0.0, float(current_avg or 0.0))
    px = max(0.0, float(current_price or 0.0))
    old_cost = qty * avg
    old_be_pct = round(((avg / px) - 1.0) * 100.0, 2) if (px > 0 and avg > px) else 0.0

    added_usd = 0.0
    added_qty = 0.0
    for tr in tranches or []:
        t_px = float(tr.get("price") or 0.0)
        t_usd = max(0.0, float(tr.get("usd") or 0.0))
        if t_px > 0 and t_usd > 0:
            added_usd += t_usd
            added_qty += t_usd / t_px

    new_qty = qty + added_qty
    new_cost = old_cost + added_usd
    new_avg = round(new_cost / new_qty, 4) if new_qty > 0 else avg
    avg_drop_pct = round(((avg - new_avg) / avg) * 100.0, 2) if avg > 0 else 0.0
    new_be_pct = round(((new_avg / px) - 1.0) * 100.0, 2) if (px > 0 and new_avg > px) else 0.0

    return {
        "old_qty": round(qty, 6),
        "old_avg": round(avg, 4),
        "old_breakeven_gain_pct": old_be_pct,
        "added_usd": round(added_usd, 2),
        "added_qty": round(added_qty, 6),
        "new_qty": round(new_qty, 6),
        "new_avg": new_avg,
        "avg_reduction_pct": avg_drop_pct,
        "new_breakeven_gain_pct": new_be_pct,
    }
