"""Top 1% Investor Desk Guardrails (stdlib only, 0 API keys).

Provides four analytical guardrails for the Morning & LP Desk:
1. Bond Market Regime Guard (US10Y, DXY, VIX via Yahoo Finance chart API, fail-open).
2. LP Expectancy, Payoff Asymmetry, Recovery Math & Investor-A Trap detector.
3. Priced-In Meter (0-100) & 3-Scenario Expected Value (Bull / Base / Bear).
4. Volatility Triage ("What Actually Changed?") with 3 mandatory decision questions.
"""
from __future__ import annotations

import json
import ssl
import urllib.parse
import urllib.request
from typing import Any

TRIAGE_QUESTIONS = [
    "Apa yang benar-benar berubah? Apakah kemampuan earnings/revenue 1–5 tahun rusak atau murni panic/spekulasi?",
    "Apakah hard invalidation / IPS guardrail tertembus (mis. HYPE guard, LP cap <= 10%)?",
    "Untuk LP: apakah lonjakan volatilitas ini menaikkan fee/TVR (peluang re-center range lebar) atau likuiditas mati?",
]

_VOL_THRESHOLDS: dict[str, float] = {
    "BTC": 5.0,
    "HYPE": 10.0,
    "SOL": 10.0,
    "NVDA": 5.0,
    "IHSG": 3.0,
}


def _to_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        v = float(val)
        return v if v == v else None  # reject NaN
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# 1. Bond Market Regime Guard
# ---------------------------------------------------------------------------

def _fetch_yahoo_closes(symbol: str, *, range_: str = "1mo", interval: str = "1d", timeout: float = 8.0) -> list[float]:
    """Fetch daily closes from Yahoo Finance chart API (fail-open, returns [] on error)."""
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol, safe='')}"
        f"?range={urllib.parse.quote(range_)}&interval={urllib.parse.quote(interval)}"
    )
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "application/json",
        },
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        result = ((payload.get("chart") or {}).get("result") or [None])[0] or {}
        closes = (((result.get("indicators") or {}).get("quote") or [{}])[0] or {}).get("close") or []
        return [float(c) for c in closes if c is not None]
    except Exception:
        return []


def evaluate_bond_regime(
    us10y: float | None,
    us10y_5d_bps: float | None,
    dxy: float | None,
    dxy_5d_pct: float | None,
    vix: float | None,
) -> dict[str, Any]:
    """Classify macro bond/vol regime and return actionable LP range guidance."""
    u10 = _to_float(us10y)
    bps = _to_float(us10y_5d_bps)
    dxy_v = _to_float(dxy)
    dxy_chg = _to_float(dxy_5d_pct)
    vix_v = _to_float(vix)

    available = any(x is not None for x in (u10, bps, dxy_v, vix_v))
    reasons: list[str] = []

    is_stress = (
        (u10 is not None and u10 >= 4.50)
        or (bps is not None and bps >= 20.0)
        or (vix_v is not None and vix_v >= 25.0)
    )
    if u10 is not None and u10 >= 4.50:
        reasons.append(f"US10Y {u10:.2f}% >= 4.50%")
    if bps is not None and bps >= 20.0:
        reasons.append(f"US10Y 5D {bps:+.0f} bps >= +20 bps")
    if vix_v is not None and vix_v >= 25.0:
        reasons.append(f"VIX {vix_v:.1f} >= 25")

    if is_stress:
        label = "BOND STRESS (RISK-OFF)"
        tone = "red"
        stress = True
        lp_range_advice = "WIDEN RANGE · NO TIGHT DLMM"
    elif (
        (bps is not None and bps <= -15.0)
        or (u10 is not None and bps is not None and u10 <= 4.10 and bps <= -5.0)
    ):
        label = "LIQUIDITY RELIEF"
        tone = "green"
        stress = False
        lp_range_advice = "NORMAL · RE-RISK OK"
        if bps is not None:
            reasons.append(f"US10Y 5D {bps:+.0f} bps")
    elif (u10 is not None and u10 >= 4.25) or (vix_v is not None and vix_v >= 20.0):
        label = "ELEVATED YIELDS"
        tone = "amber"
        stress = False
        lp_range_advice = "MODERATE RANGE"
        if u10 is not None and u10 >= 4.25:
            reasons.append(f"US10Y {u10:.2f}% >= 4.25%")
        if vix_v is not None and vix_v >= 20.0:
            reasons.append(f"VIX {vix_v:.1f} >= 20")
    else:
        label = "CALM / NEUTRAL"
        tone = "blue"
        stress = False
        lp_range_advice = "TIGHT OK"

    return {
        "available": available,
        "label": label,
        "tone": tone,
        "stress": stress,
        "lp_range_advice": lp_range_advice,
        "us10y": round(u10, 3) if u10 is not None else None,
        "us10y_5d_bps": round(bps, 1) if bps is not None else None,
        "dxy": round(dxy_v, 2) if dxy_v is not None else None,
        "dxy_5d_pct": round(dxy_chg, 2) if dxy_chg is not None else None,
        "vix": round(vix_v, 2) if vix_v is not None else None,
        "reasons": reasons,
    }


def fetch_bond_regime() -> dict[str, Any]:
    """Fetch 1mo daily closes for ^TNX, DX-Y.NYB, and ^VIX and classify bond regime."""
    tnx = _fetch_yahoo_closes("^TNX")
    dxy_c = _fetch_yahoo_closes("DX-Y.NYB")
    vix_c = _fetch_yahoo_closes("^VIX")

    us10y = None
    us10y_5d_bps = None
    if tnx:
        # Yahoo ^TNX is normally in % (e.g. 4.35), normalize if quoted as 43.5
        norm_tnx = [x / 10.0 if x > 20.0 else x for x in tnx]
        us10y = norm_tnx[-1]
        if len(norm_tnx) >= 6:
            us10y_5d_bps = (norm_tnx[-1] - norm_tnx[-6]) * 100.0
        elif len(norm_tnx) >= 2:
            us10y_5d_bps = (norm_tnx[-1] - norm_tnx[0]) * 100.0

    dxy = None
    dxy_5d_pct = None
    if dxy_c:
        dxy = dxy_c[-1]
        ref = dxy_c[-6] if len(dxy_c) >= 6 else (dxy_c[0] if len(dxy_c) >= 2 else None)
        if ref and ref > 0:
            dxy_5d_pct = ((dxy - ref) / ref) * 100.0

    vix = vix_c[-1] if vix_c else None
    return evaluate_bond_regime(us10y, us10y_5d_bps, dxy, dxy_5d_pct, vix)


# ---------------------------------------------------------------------------
# 2. LP Expectancy, Payoff Asymmetry & Recovery Math
# ---------------------------------------------------------------------------

def recovery_math(loss_pct: float | None) -> float:
    """Return % gain required to recover from a drawdown of `loss_pct`."""
    v = _to_float(loss_pct)
    if v is None:
        return 0.0
    loss = abs(v)
    if loss <= 0.0:
        return 0.0
    if loss >= 100.0:
        return 9999.0
    return round((loss / (100.0 - loss)) * 100.0, 1)


def compute_lp_expectancy(trades: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute LP expectancy, payoff asymmetry, recovery math, and Investor-A trap flag."""
    valid: list[tuple[float | None, float | None]] = []
    for r in trades or []:
        if not isinstance(r, dict):
            continue
        usd = _to_float(r.get("pnlUsd") if "pnlUsd" in r else r.get("pnl_usd"))
        pct = _to_float(r.get("pnlPct") if "pnlPct" in r else r.get("pnl_pct"))
        if usd is None and pct is None:
            continue
        valid.append((usd, pct))

    n = len(valid)
    if n == 0:
        return {
            "trades_n": 0,
            "wins": 0,
            "losses": 0,
            "win_rate_pct": None,
            "avg_win_usd": 0.0,
            "avg_loss_usd": 0.0,
            "payoff_ratio": None,
            "expectancy_usd": 0.0,
            "profit_factor": None,
            "worst_loss_pct": 0.0,
            "recovery_needed_pct": 0.0,
            "investor_a_trap": False,
            "verdict": "NO DATA",
        }

    win_usds: list[float] = []
    loss_usds: list[float] = []
    wins = 0
    losses = 0
    neg_pcts: list[float] = []

    for usd, pct in valid:
        metric = usd if usd is not None else (pct or 0.0)
        if metric > 0:
            wins += 1
            if usd is not None:
                win_usds.append(usd)
        elif metric < 0:
            losses += 1
            if usd is not None:
                loss_usds.append(abs(usd))
        if pct is not None and pct < 0:
            neg_pcts.append(pct)

    win_rate = wins / n
    loss_rate = losses / n
    win_rate_pct = round(win_rate * 100.0, 1)
    avg_win_usd = round(sum(win_usds) / len(win_usds), 2) if win_usds else 0.0
    avg_loss_usd = round(sum(loss_usds) / len(loss_usds), 2) if loss_usds else 0.0
    payoff_ratio = round(avg_win_usd / avg_loss_usd, 2) if avg_loss_usd > 0 else None
    expectancy_usd = round((win_rate * avg_win_usd) - (loss_rate * avg_loss_usd), 2)
    gross_win = sum(win_usds)
    gross_loss = sum(loss_usds)
    profit_factor = round(gross_win / gross_loss, 2) if gross_loss > 0 else None
    worst_loss_pct = round(min(neg_pcts), 2) if neg_pcts else 0.0
    recovery_needed_pct = recovery_math(worst_loss_pct)

    investor_a_trap = bool(
        (win_rate_pct >= 65.0 and expectancy_usd < 0.0)
        or (payoff_ratio is not None and payoff_ratio < 0.5 and losses >= 2)
    )

    if investor_a_trap:
        verdict = "INVESTOR-A TRAP (TAIL LOSS)"
    elif expectancy_usd > 0.0 and (payoff_ratio is None or payoff_ratio >= 1.0):
        verdict = "ASYMMETRIC EDGE"
    elif expectancy_usd > 0.0:
        verdict = "POSITIVE · WATCH TAIL LOSS"
    else:
        verdict = "NEGATIVE EXPECTANCY"

    return {
        "trades_n": n,
        "wins": wins,
        "losses": losses,
        "win_rate_pct": win_rate_pct,
        "avg_win_usd": avg_win_usd,
        "avg_loss_usd": avg_loss_usd,
        "payoff_ratio": payoff_ratio,
        "expectancy_usd": expectancy_usd,
        "profit_factor": profit_factor,
        "worst_loss_pct": worst_loss_pct,
        "recovery_needed_pct": recovery_needed_pct,
        "investor_a_trap": investor_a_trap,
        "verdict": verdict,
    }


# ---------------------------------------------------------------------------
# 3. Priced-In Meter & 3-Scenario Expected Value
# ---------------------------------------------------------------------------

def compute_expected_value(scenarios: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Compute probability-weighted 3-scenario expected return and priced-in flag."""
    keys = ("bull", "base", "bear")
    raw: dict[str, tuple[float, float]] = {}
    for k in keys:
        sc = (scenarios or {}).get(k) or {}
        p = max(0.0, _to_float(sc.get("prob")) or 0.0)
        ret = _to_float(sc.get("return_pct")) or 0.0
        raw[k] = (p, ret)

    total_p = sum(p for p, _ in raw.values())
    if total_p <= 0.0:
        norm = {k: (1.0 / 3.0, raw[k][1]) for k in keys}
    else:
        norm = {k: (raw[k][0] / total_p, raw[k][1]) for k in keys}

    ev = round(sum(p * ret for p, ret in norm.values()), 2)
    priced_in = ev <= 0.0

    if ev >= 10.0:
        verdict = "POSITIVE EV · ATTRACTIVE"
    elif ev > 0.0:
        verdict = "SLIGHT POSITIVE EV"
    elif ev >= -5.0:
        verdict = "NEUTRAL · PRICED-IN"
    else:
        verdict = "NEGATIVE EV · TRIM / WAIT"

    return {
        "expected_return_pct": ev,
        "priced_in": priced_in,
        "verdict": verdict,
        "scenarios": {
            k: {"prob": round(p, 4), "return_pct": round(ret, 2)}
            for k, (p, ret) in norm.items()
        },
    }


def compute_priced_in_meter(symbol: str, asset: dict[str, Any] | None) -> dict[str, Any]:
    """Combine range position, drawdown, funding APR, and 7d momentum into a 0-100 Priced-In score + 3-scenario EV."""
    a = asset if isinstance(asset, dict) else {}
    parts: list[tuple[float, float]] = []  # (component_score_0_100, weight)

    pos_90d = _to_float(a.get("range_90d_pos_pct"))
    if pos_90d is not None:
        parts.append((max(0.0, min(100.0, pos_90d)), 0.35))

    dd = _to_float(a.get("drawdown_pct"))
    if dd is None:
        dd = _to_float(a.get("drawdown_52w_pct"))
    if dd is not None:
        # 0% drawdown -> 100 (extended), >=50% drawdown -> 0 (deeply discounted)
        dd_abs = abs(dd)
        dd_score = max(0.0, min(100.0, 100.0 - dd_abs * 2.0))
        parts.append((dd_score, 0.35))

    funding = _to_float(a.get("funding_apr"))
    if funding is not None:
        # -20% APR -> 0, +10% APR -> 50, +60% APR -> 100
        f_score = max(0.0, min(100.0, ((funding + 20.0) / 80.0) * 100.0))
        parts.append((f_score, 0.15))

    chg_7d = _to_float(a.get("change_7d"))
    if chg_7d is not None:
        # -25% -> 0, 0% -> 50, +25% -> 100
        c_score = max(0.0, min(100.0, 50.0 + chg_7d * 2.0))
        parts.append((c_score, 0.15))

    if parts:
        w_sum = sum(w for _, w in parts)
        score = round(sum(s * w for s, w in parts) / w_sum, 1)
    else:
        score = 50.0

    if score <= 30.0:
        label = "DISCOUNTED · FEAR"
        tone = "green"
        scenarios = {
            "bull": {"prob": 0.35, "return_pct": 35.0},
            "base": {"prob": 0.45, "return_pct": 12.0},
            "bear": {"prob": 0.20, "return_pct": -18.0},
        }
    elif score >= 75.0:
        label = "PRICED-IN · EXTENDED"
        tone = "red"
        scenarios = {
            "bull": {"prob": 0.20, "return_pct": 15.0},
            "base": {"prob": 0.40, "return_pct": 0.0},
            "bear": {"prob": 0.40, "return_pct": -22.0},
        }
    else:
        label = "BALANCED"
        tone = "amber"
        scenarios = {
            "bull": {"prob": 0.30, "return_pct": 25.0},
            "base": {"prob": 0.45, "return_pct": 6.0},
            "bear": {"prob": 0.25, "return_pct": -16.0},
        }

    ev = compute_expected_value(scenarios)
    return {
        "symbol": str(symbol).upper(),
        "score": score,
        "label": label,
        "tone": tone,
        "ev": ev,
    }


# ---------------------------------------------------------------------------
# 4. Volatility Triage ("What Actually Changed?")
# ---------------------------------------------------------------------------

def evaluate_volatility_triage(snapshot: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Flag abnormal daily moves and attach the 3 mandatory Volatility Triage questions."""
    snap = snapshot if isinstance(snapshot, dict) else {}
    holdings = snap.get("holdings") or {}
    nvda = snap.get("nvda") or {}
    ihsg_idx = (snap.get("ihsg") or {}).get("ihsg") or {}

    candidates: list[tuple[str, dict[str, Any], str]] = [
        ("BTC", holdings.get("BTC") or {}, "change_24h"),
        ("HYPE", holdings.get("HYPE") or {}, "change_24h"),
        ("SOL", holdings.get("SOL") or {}, "change_24h"),
        ("NVDA", nvda, "change_24h"),
        ("IHSG", ihsg_idx, "change_1d"),
    ]

    triggered: list[dict[str, Any]] = []
    for sym, obj, field in candidates:
        move = _to_float(obj.get(field))
        thr = _VOL_THRESHOLDS[sym]
        if move is None or abs(move) < thr:
            continue
        triggered.append({
            "symbol": sym,
            "move_pct": round(move, 2),
            "threshold_pct": thr,
            "direction": "UP" if move > 0 else "DOWN",
            "price": _to_float(obj.get("price")),
            "questions": list(TRIAGE_QUESTIONS),
        })
    return triggered
