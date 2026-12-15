"""Slim JSON feeds for the iPhone home/lock-screen widgets (Scriptable, ios/*.js).

Two widgets, both served by the always-on briefing server (port 8800):

* ``/api/widget/desk`` — LP Desk Vital: Morning Card + Catalyst & Signal + IHSG Watch in
  one ~3-4 KB payload, cut from the warm briefing snapshot (no extra network calls).
* ``/api/widget/agy``  — AGY Office: agent sessions / context pressure / blocked tools, read
  **read-only** from ``widget.json`` that the agy-office hook writes into its plugin-data dir.

Everything here is pure + fail-open: a missing section becomes ``None`` instead of an error,
so the widget always renders something and shows how old the data is.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

WIDGET_VERSION = 1
_COINS = ("BTC", "HYPE", "SOL")
_TONES = {"green", "amber", "red", "blue", "neutral"}


def _num(v: Any, nd: int = 2) -> float | None:
    try:
        if v is None:
            return None
        f = float(v)
        if f != f:  # NaN
            return None
        return round(f, nd)
    except (TypeError, ValueError):
        return None


def _tone(v: Any, default: str = "neutral") -> str:
    t = str(v or "").lower()
    return t if t in _TONES else default


def _short(text: Any, n: int = 80) -> str:
    s = " ".join(str(text or "").split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def _data(snapshot: dict, name: str) -> dict:
    sec = (snapshot.get("sections") or {}).get(name) or {}
    d = sec.get("data")
    return d if isinstance(d, dict) else {}


# ── Morning Card ────────────────────────────────────────────────────────────


def _zone(z: Any) -> dict | None:
    if not isinstance(z, dict) or z.get("low") is None:
        return None
    return {"lo": _num(z.get("low"), 2), "hi": _num(z.get("high"), 2), "dist": _num(z.get("dist_pct"), 1)}


def _coin(sym: str, h: dict, core_asset: dict, priced_in: dict | None = None, bottom: dict | None = None) -> dict:
    pi = priced_in if isinstance(priced_in, dict) else {}
    bo = bottom if isinstance(bottom, dict) else {}
    ev = pi.get("ev") if isinstance(pi.get("ev"), dict) else {}
    out = {
        "sym": sym,
        "px": _num(h.get("price"), 4 if (h.get("price") or 0) < 1 else 2),
        "chg24": _num(h.get("change_24h"), 1),
        "chg7": _num(h.get("change_7d"), 1),
        "dd": _num(h.get("drawdown_pct"), 1),
        "zone": h.get("cycle_zone") or core_asset.get("cycle_zone"),
        "rev": h.get("rev_label") or core_asset.get("rev_label"),
        "mult": _num(h.get("v2_mult") if h.get("v2_mult") is not None else core_asset.get("v2_mult"), 2),
        "lp": h.get("lp_stance"),
        "lp_tone": _tone(h.get("lp_tone")),
        "dca1": _zone(h.get("dca_zone_1")),
    }
    if pi.get("score") is not None:
        out["pi_score"] = int(pi["score"])
        out["pi_tone"] = _tone(pi.get("tone"))
    if ev.get("expected_return_pct") is not None:
        out["ev"] = _num(ev.get("expected_return_pct"), 1)
    if bo.get("score") is not None:
        out["bo_score"] = int(bo["score"])
        out["bo_hit"] = bool(bo.get("is_outlier_bottom"))
        out["knife"] = bool(bo.get("knife_warning"))
    if sym == "HYPE":
        out["guard"] = _num(h.get("guard_usd"), 2)
        out["guard_dist"] = _num(h.get("guard_dist_pct"), 1)
        out["invalid"] = bool(h.get("invalidated"))
    if core_asset.get("tranche_idr") is not None:
        out["tranche_idr"] = _num(core_asset.get("tranche_idr"), 0)
    return out


def _morning(snapshot: dict) -> dict:
    holdings = snapshot.get("holdings") or {}
    core = snapshot.get("core") or {}
    core_assets = core.get("assets") or {}
    priced_in = snapshot.get("priced_in") or {}
    bottoms = snapshot.get("bottom_outliers") or {}
    regime = _data(snapshot, "regime")
    macro = _data(snapshot, "macro")
    fng = regime.get("fear_greed") or {}
    shield = macro.get("shield") or {}
    nxt = macro.get("next_red") or {}
    ex = (snapshot.get("conclusions") or {}).get("executive") or {}
    bond = snapshot.get("bond_regime") or {}
    tri = [t for t in (snapshot.get("volatility_triage") or []) if isinstance(t, dict)]
    nvda = snapshot.get("nvda") or {}
    return {
        "posture": ex.get("posture"),
        "posture_tone": _tone(ex.get("tone")),
        "headline": _short(ex.get("headline"), 110),
        "coins": [
            _coin(s, holdings.get(s) or {}, core_assets.get(s) or {}, priced_in.get(s), bottoms.get(s))
            for s in _COINS if holdings.get(s) or core_assets.get(s)
        ],
        "nvda": {"px": _num(nvda.get("price"), 2), "chg24": _num(nvda.get("change_24h"), 1)} if nvda.get("price") else None,
        "fng": {"v": fng.get("value"), "label": fng.get("label"), "d7": fng.get("delta_7d")} if fng else None,
        "dca": {
            "next": core.get("next_dca_date"),
            "days": core.get("next_dca_days_away"),
            "guard": _num(core.get("hype_guard_usd"), 2),
        },
        "macro": {
            "level": shield.get("level"),
            "badge": shield.get("badge"),
            "advice": _short(shield.get("advice"), 90),
            "next": _short(nxt.get("title"), 40) if nxt else None,
            "when": nxt.get("when_local") if nxt else None,
            "hours": _num(nxt.get("hours_away"), 1) if nxt else None,
        },
        "bond": {
            "label": bond.get("label"),
            "tone": _tone(bond.get("tone")),
            "us10y": _num(bond.get("us10y"), 2),
            "bps5d": _num(bond.get("us10y_5d_bps"), 0),
            "dxy": _num(bond.get("dxy"), 1),
            "vix": _num(bond.get("vix"), 1),
            "stress": bool(bond.get("stress")),
            "lp_advice": _short(bond.get("lp_range_advice"), 36) if bond.get("lp_range_advice") else None,
        } if bond else None,
        "triage": [{"sym": t.get("symbol"), "move": _num(t.get("move_pct"), 1)} for t in tri[:3]],
    }


# ── Catalyst & Signal ───────────────────────────────────────────────────────


def _catalysts(snapshot: dict, limit: int = 5) -> list[dict]:
    out: list[dict] = []
    macro = _data(snapshot, "macro")
    for ev in macro.get("red") or []:
        if ev.get("passed"):
            continue
        out.append({
            "when": ev.get("when_local") or ev.get("day_short"),
            "title": _short(ev.get("title"), 44),
            "tag": "USD RED",
            "tone": "red",
            "h": _num(ev.get("hours_away"), 1),
        })
    earn = _data(snapshot, "earnings")
    for er in (earn.get("this_week") or [])[:2]:
        out.append({
            "when": er.get("when_label"),
            "title": f"{er.get('symbol', '?')} earnings",
            "tag": "EARN",
            "tone": "blue",
            "h": None,
        })
    out.sort(key=lambda x: x["h"] if x["h"] is not None else 9e9)
    for c in snapshot.get("catalysts") or []:
        out.append({
            "when": c.get("when_label"),
            "title": _short(c.get("title"), 44),
            "tag": (c.get("tag") or "CATALYST")[:10],
            "tone": _tone(c.get("color"), "amber"),
            "h": None,
        })
    return out[:limit]


def _signals(snapshot: dict) -> dict:
    bo = snapshot.get("bottom_outliers") or {}
    bottoms = []
    for sym in _COINS:
        b = bo.get(sym) or {}
        if not b:
            continue
        bottoms.append({
            "sym": sym,
            "score": b.get("score"),
            "verdict": _short(b.get("verdict"), 30),
            "tone": _tone(b.get("tone")),
            "hit": bool(b.get("is_outlier_bottom")),
            "knife": bool(b.get("knife_warning")),
            "rsi": _num(b.get("rsi_14"), 0),
        })
    bottoms.sort(key=lambda x: (not x["hit"], -(x["score"] or 0)))

    radar = snapshot.get("airdrop_radar") or {}
    air = [
        {"name": _short(a.get("name"), 22), "tier": a.get("tier"), "score": a.get("score"), "tone": _tone(a.get("tone"))}
        for a in (radar.get("items") or [])[:2]
    ]

    etf = _data(snapshot, "etf")
    alerts = [
        {"sev": a.get("severity"), "title": _short(a.get("title"), 60)}
        for a in (snapshot.get("alerts") or [])[:3]
    ]
    return {
        "bottom": bottoms,
        "airdrop": air,
        "etf_week_m": _num(etf.get("week_total_m"), 1),
        "alerts": alerts,
    }


# ── IHSG Watch ──────────────────────────────────────────────────────────────


def _ihsg(snapshot: dict, banks: tuple[str, ...] = ("BBCA", "BMRI", "BBRI", "BBNI")) -> dict | None:
    d = snapshot.get("ihsg") or {}
    idx = d.get("ihsg") or {}
    if not idx.get("price"):
        return None
    rd = d.get("readiness") or {}
    fx = d.get("usdidr") or {}
    ff = d.get("foreign_flow") or {}
    msci = d.get("msci_next_review") or {}
    caps = {c.get("symbol"): c for c in (d.get("bigcaps") or []) if isinstance(c, dict)}
    return {
        "px": _num(idx.get("price"), 0),
        "chg1d": _num(idx.get("change_1d"), 2),
        "dd52": _num(idx.get("drawdown_52w_pct"), 1),
        "pa": idx.get("pa_status"),
        "score": rd.get("score"),
        "max": rd.get("max_score", 5),
        "verdict": _short(rd.get("verdict"), 40),
        "tone": _tone(rd.get("tone")),
        "usdidr": _num(fx.get("price"), 0),
        "fx_state": fx.get("stress_state"),
        "foreign": _short(ff.get("label"), 26),
        "foreign_tone": _tone(ff.get("tone")),
        "msci": msci.get("label"),
        "msci_days": msci.get("days_away"),
        "banks": [
            {"sym": s, "px": _num(caps[s].get("price"), 0), "chg1d": _num(caps[s].get("change_1d"), 2), "pa": caps[s].get("pa_status")}
            for s in banks if s in caps
        ],
    }


# ── LP Desk footer (alpha + expectancy + IPS guardrail + 3-chain pulse) ─────


def _lp(snapshot: dict) -> dict:
    terms = snapshot.get("terminals") or {}
    alpha = terms.get("lp_alpha") or {}
    exp = alpha.get("expectancy") or (terms.get("lp_terminal") or {}).get("expectancy") or {}
    fund = terms.get("fund") or {}
    lpt = terms.get("lp_terminal") or {}
    chains_raw = ((snapshot.get("sections") or {}).get("chains") or {}).get("data") or []
    chains: list[dict] = []
    for ch in chains_raw:
        if not isinstance(ch, dict):
            continue
        key = ch.get("key")
        if key == "rh" and ch.get("vol_tvl") is not None:
            chains.append({"k": "RH", "vtvl": _num(ch.get("vol_tvl"), 2)})
        elif key == "elysium" and ch.get("vol_tvl") is not None:
            chains.append({"k": "ELY", "vtvl": _num(ch.get("vol_tvl"), 2)})
        elif key == "solana" and ch.get("vol_chg_7d") is not None:
            chains.append({"k": "SOL", "chg7d": _num(ch.get("vol_chg_7d"), 0)})
    return {
        "connected": terms.get("connected_count"),
        "alpha_usd": _num(alpha.get("net_alpha_usd"), 0) if alpha.get("available") else None,
        "alpha_verdict": alpha.get("verdict"),
        "pnl_30d": _num(lpt.get("pnl_30d_usd"), 0),
        "win_30d": _num(lpt.get("win_rate_30d"), 0),
        "trades_30d": lpt.get("n_30d"),
        "payoff": _num(exp.get("payoff_ratio"), 2) if exp else None,
        "exp_usd": _num(exp.get("expectancy_usd"), 1) if exp and exp.get("trades_n") else None,
        "trap": bool(exp.get("investor_a_trap")) if exp else False,
        "recov_pct": _num(exp.get("recovery_needed_pct"), 0) if exp and exp.get("recovery_needed_pct") else None,
        "ips_lp_pct": _num(fund.get("active_lp_pct"), 1),
        "ips_status": fund.get("ips_lp_status"),
        "ips_over": bool(fund.get("ips_over_cap")),
        "chains": chains,
    }


# ── Venue Safety & Bank-Run Guard ───────────────────────────────────────────


def _venue_safety(snapshot: dict) -> dict | None:
    vs = snapshot.get("venue_safety") or {}
    venues = vs.get("venues") or []
    if not venues and vs.get("usdc_price") is None:
        return None
    short_names = {
        "hyperlend_usdc": "HyperLend",
        "kamino_rockaway": "Kamino",
        "bybit": "Bybit",
    }
    items = []
    for v in venues:
        if not isinstance(v, dict):
            continue
        tv = v.get("tvl") or {}
        flags = (v.get("red_flags") or []) + (v.get("warnings") or [])
        tvl_usd = tv.get("tvl_usd")
        items.append({
            "id": v.get("id"),
            "name": short_names.get(str(v.get("id") or ""), _short(v.get("name"), 14)),
            "status": v.get("status"),
            "sev": v.get("severity") or "OK",
            "tone": _tone(v.get("tone"), "green"),
            "tvl_m": _num(float(tvl_usd) / 1e6, 1) if tvl_usd is not None else None,
            "chg1d": _num(tv.get("chg_1d_pct"), 1),
            "chg7d": _num(tv.get("chg_7d_pct"), 1),
            "z1d": _num(tv.get("zscore_1d"), 1),
            "flag": _short(flags[0], 56) if flags else None,
        })
    return {
        "status": vs.get("overall_status") or "ALL SAFE",
        "tone": _tone(vs.get("overall_tone"), "green"),
        "usdc": _num(vs.get("usdc_price"), 4),
        "venues": items,
    }


# ── Priority Action Synthesis ───────────────────────────────────────────────


def _action(morning: dict, signals: dict, safety: dict | None, lp: dict) -> dict:
    """Single highest-priority actionable takeaway for the widget hero strip."""
    if safety and safety.get("tone") == "red":
        bad = next((v for v in (safety.get("venues") or []) if v.get("sev") == "CRITICAL"), None)
        who = bad["name"] if bad else "Venue"
        reason = bad.get("flag") if bad and bad.get("flag") else "Cek bank-run / depeg segera"
        return {"level": "critical", "tone": "red", "tag": "EXIT VENUE", "line": _short(f"{who}: {reason}", 78)}

    hype = next((c for c in (morning.get("coins") or []) if c.get("sym") == "HYPE"), None)
    if hype and hype.get("invalid"):
        return {"level": "critical", "tone": "red", "tag": "HYPE GUARD", "line": "HYPE di bawah guard — stop DCA & cek LP"}

    if lp.get("trap"):
        rec = f" · butuh +{int(lp['recov_pct'])}% balik modal" if lp.get("recov_pct") else ""
        return {"level": "critical", "tone": "red", "tag": "LP TRAP", "line": _short(f"Investor-A Trap aktif (payoff {lp.get('payoff') or '?'}x){rec}", 78)}

    if safety and safety.get("tone") == "amber":
        warn = next((v for v in (safety.get("venues") or []) if v.get("sev") == "WARNING"), None)
        who = warn["name"] if warn else "Venue"
        reason = warn.get("flag") if warn and warn.get("flag") else "Outflow / red flag terdeteksi"
        return {"level": "caution", "tone": "amber", "tag": "WATCH VENUE", "line": _short(f"{who}: {reason}", 78)}

    if lp.get("ips_over"):
        return {"level": "caution", "tone": "amber", "tag": "IPS OVER", "line": f"LP {lp.get('ips_lp_pct')}% > cap 10% — trim posisi dulu"}

    hit = next((b for b in (signals.get("bottom") or []) if b.get("hit") and not b.get("knife")), None)
    if hit:
        return {"level": "opportunity", "tone": "green", "tag": "DCA BOTTOM", "line": f"{hit['sym']} Outlier Bottom (skor {hit.get('score')}, RSI {int(hit['rsi']) if hit.get('rsi') is not None else '?'})"}

    bond = morning.get("bond") or {}
    if bond.get("stress"):
        return {"level": "caution", "tone": "amber", "tag": "BOND STRESS", "line": _short(f"US10Y {bond.get('us10y')}% · {bond.get('lp_advice') or 'Lebarkan range LP'}", 78)}

    hl = morning.get("headline") or (morning.get("macro") or {}).get("advice") or "Kondisi normal — ikuti rencana DCA & range"
    tone = morning.get("posture_tone") or "blue"
    tag = morning.get("posture") or "DESK OK"
    return {"level": "normal", "tone": tone if tone != "neutral" else "blue", "tag": _short(tag, 14), "line": _short(hl, 78)}


def build_desk_widget(snapshot: dict, *, now: float | None = None) -> dict:
    """LP Desk Vital: Morning Card + Catalyst & Signal + IHSG Watch + Venue Safety, one payload."""
    now = time.time() if now is None else now
    gen = int(snapshot.get("generated_at") or 0)
    morning = _morning(snapshot)
    signals = _signals(snapshot)
    safety = _venue_safety(snapshot)
    lp = _lp(snapshot)
    return {
        "v": WIDGET_VERSION,
        "kind": "desk",
        "generated_at": gen,
        "generated_local": snapshot.get("generated_local"),
        "age_min": max(0, int((now - gen) / 60)) if gen else None,
        "tz": snapshot.get("tz_label"),
        "action": _action(morning, signals, safety, lp),
        "morning": morning,
        "catalysts": _catalysts(snapshot),
        "signals": signals,
        "ihsg": _ihsg(snapshot),
        "safety": safety,
        "lp": lp,
        "digest": _short(snapshot.get("footer_digest"), 220),
    }


# ── AGY Office (read-only bridge to the agy-office plugin-data dir) ─────────


def agy_widget_path(settings: dict | None = None) -> Path:
    raw = (settings or {}).get("agy_widget_json") or os.environ.get("AGY_WIDGET_JSON")
    if raw:
        p = Path(str(raw)).expanduser()
        return p / "widget.json" if p.is_dir() else p
    base = os.environ.get("AGY_OFFICE_PLUGIN_DATA") or os.environ.get("PLUGIN_DATA")
    root = Path(base).expanduser() if base else Path.home() / ".gemini" / "config" / "plugin-data" / "agy-office"
    return root / "widget.json"


def read_agy_widget(settings: dict | None = None, *, now: float | None = None) -> dict:
    """Return the snapshot written by agy-office (dist/hook.mjs / dist/widget.mjs), fail-open."""
    now = time.time() if now is None else now
    path = agy_widget_path(settings)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("widget.json bukan object")
    except FileNotFoundError:
        return {
            "v": WIDGET_VERSION, "kind": "agy", "available": False,
            "reason": "widget.json belum ada — jalankan `node dist/widget.mjs` di agy-office atau tunggu hook berikutnya.",
        }
    except Exception as exc:  # corrupt / partial write
        return {"v": WIDGET_VERSION, "kind": "agy", "available": False, "reason": _short(f"widget.json tidak terbaca: {exc}", 120)}
    gen_ms = data.get("generatedAt") or 0
    data["kind"] = "agy"
    data["available"] = True
    data["age_min"] = max(0, int((now * 1000 - float(gen_ms)) / 60000)) if gen_ms else None
    return data
