"""Harness #1: Telegram Morning / 6-Hour Digest & Smart Deduplicated Alert Engine.

Mengecek trigger penting setiap 6 jam (atau manual) tanpa spam berkat log deduplikasi
di SQLite (`briefing_alert_log`):
  - HYPE mendekati / menembus guard invalidation $60
  - Event Forex Factory USD Red tinggal < 2.5 jam
  - BTC Spot ETF 5-day capitulation (<= -$1B) atau surge (>= +$1B)
  - NVDA gerak harian >= 4% atau earnings < 48 jam
  - Alchemy RPC RH / Elysium >= 85% kuota harian
  - Fund IPS Active LP melewati hard cap > 10%
"""

from __future__ import annotations

import json
import os
import sqlite3
import ssl
import time
import urllib.parse
import urllib.request
from pathlib import Path

from cryptomonitor.lib import connect

ALERT_SCHEMA = """
CREATE TABLE IF NOT EXISTS briefing_alert_log (
    alert_key TEXT PRIMARY KEY,
    last_sent_ts INTEGER NOT NULL,
    message TEXT NOT NULL
);
"""


def init_alert_db(conn: sqlite3.Connection) -> None:
    conn.executescript(ALERT_SCHEMA)
    conn.commit()


def evaluate_alert_triggers(snapshot: dict) -> list[dict]:
    """Return list of currently active high-signal guardrail alerts."""
    alerts: list[dict] = []
    holdings = snapshot.get("holdings") or {}
    nvda = snapshot.get("nvda") or {}
    secs = snapshot.get("sections") or {}
    macro = (secs.get("macro") or {}).get("data") or {}
    etf = (secs.get("etf") or {}).get("data") or {}
    terms = snapshot.get("terminals") or {}

    # 1. HYPE $60 Guard Watch
    hype = holdings.get("HYPE") or {}
    hpx = hype.get("price") or 0.0
    guard = float(hype.get("guard_usd") or 60.0)
    if hpx > 0 and hpx <= guard * 1.015:
        sev = "CRITICAL" if hpx < guard else "WARNING"
        alerts.append({
            "key": f"hype_guard_{sev.lower()}",
            "severity": sev,
            "title": f"HYPE ${hpx:.2f} vs Guard ${guard:g}",
            "body": (
                f"HYPE sudah di bawah batas invalidation ${guard:g} — hentikan DCA HYPE hari ini & cek LP Elysium!"
                if hpx < guard else
                f"HYPE hanya +{((hpx/guard)-1)*100:.1f}% di atas guard ${guard:g} — pantau daily close ketat."
            ),
        })

    # 2. Macro USD Red Imminent (< 2.5h)
    nxt = macro.get("next_red")
    if nxt and 0.0 <= float(nxt.get("hours_away") or 99) <= 2.5:
        alerts.append({
            "key": f"macro_red_{nxt.get('ts_utc')}",
            "severity": "WARNING",
            "title": f"USD Red < 2.5j: {nxt.get('title')}",
            "body": f"Rilis {nxt.get('when_local')} WIB (Fcst {nxt.get('forecast')} vs Prior {nxt.get('previous')}). Lebarkan range LP / tahan tight DLMM.",
        })

    # 3. BTC Spot ETF Extreme 5D Flow
    t5 = etf.get("trailing_5d_m")
    if t5 is not None and abs(float(t5)) >= 1000.0:
        direction = "OUTFLOW CAPITULATION" if t5 < 0 else "INFLOW SURGE"
        alerts.append({
            "key": f"btc_etf_{'out' if t5 < 0 else 'in'}_{etf.get('latest_date')}",
            "severity": "WARNING" if t5 < 0 else "INFO",
            "title": f"BTC ETF 5D {direction}: {t5:+,.1f}M",
            "body": "Arus institusi 5 hari menembus $1B — perhatikan dampak ke spot BTC & rotasi altcoin.",
        })

    # 4. NVDA Big Move or Upcoming Earnings
    n_chg = nvda.get("change_24h")
    if n_chg is not None and abs(float(n_chg)) >= 4.0:
        alerts.append({
            "key": f"nvda_move_{nvda.get('date') or time.strftime('%Y-%m-%d')}",
            "severity": "INFO",
            "title": f"NVDA Gerak Besar: ${nvda.get('price')} ({n_chg:+.1f}%)",
            "body": "Cek zona tambah/trim NVDA & cek juga spread stock-token NVDA/WETH di RH Chain.",
        })
    if nvda.get("earnings_days_away") is not None and 0 <= float(nvda["earnings_days_away"]) <= 2.0:
        alerts.append({
            "key": f"nvda_earnings_{nvda.get('next_earnings_label')}",
            "severity": "WARNING",
            "title": f"NVDA Earnings dalam {nvda['earnings_days_away']:.1f} hari",
            "body": f"Jadwal {nvda.get('next_earnings_label')} (EPS Fcst {nvda.get('eps_fcst')}). Waspadai gap besar di NVDA & stock-token RH.",
        })

    # 5. Alchemy RPC Quota >= 85%
    for key, label in (("rh", "RH Terminal"), ("elysium", "Elysium Terminal")):
        t = (terms.get(key) or {}).get("terminal") or {}
        if t.get("rpc_pct") is not None and float(t["rpc_pct"]) >= 85.0:
            alerts.append({
                "key": f"rpc_{key}_{time.strftime('%Y-%m-%d')}",
                "severity": "WARNING",
                "title": f"{label} Alchemy RPC {t['rpc_pct']:.0f}%",
                "body": f"Pemakaian {t.get('rpc_used')}/{t.get('rpc_cap')} hari ini — biarkan fallback ke RPC publik.",
            })

    # 6. Fund IPS Hard Cap > 10%
    fund = terms.get("fund") or {}
    if fund.get("connected") and fund.get("ips_over_cap"):
        alerts.append({
            "key": f"ips_lp_cap_{time.strftime('%Y-%m-%d')}",
            "severity": "CRITICAL",
            "title": f"IPS Breach: LP Aktif {fund.get('active_lp_pct')}% > 10%",
            "body": "Alokasi LP aktif melebihi hard cap 10% di FUND_MANAGER.md — tarik profit ke Core/Safety.",
        })

    # 7. IHSG Exit & Re-Entry Watch (Re-Entry Ready >=4/5 OR Rupiah/IHSG Stress)
    ihsg_d = snapshot.get("ihsg") or {}
    ihsg_rd = ihsg_d.get("readiness") or {}
    ihsg_idx = ihsg_d.get("ihsg") or {}
    ihsg_fx = ihsg_d.get("usdidr") or {}
    if ihsg_rd.get("score") is not None and int(ihsg_rd["score"]) >= 4:
        alerts.append({
            "key": f"ihsg_reentry_{time.strftime('%Y-%m-%d')}",
            "severity": "INFO",
            "title": f"IHSG Siap Re-Entry ({ihsg_rd['score']}/5): {ihsg_idx.get('price', 0):,.0f}",
            "body": ihsg_rd.get("action") or "Struktur IHSG, Big-4 Bank & arus asing selaras — siap cicil bertahap.",
        })
    elif (
        (ihsg_fx.get("dist_52w_hi_pct") is not None and float(ihsg_fx["dist_52w_hi_pct"]) >= -1.2)
        or (ihsg_idx.get("change_1d") is not None and float(ihsg_idx["change_1d"]) <= -2.5)
    ):
        idr_px = ihsg_fx.get("price")
        alerts.append({
            "key": f"ihsg_idr_stress_{time.strftime('%Y-%m-%d')}",
            "severity": "WARNING",
            "title": f"IHSG / Rupiah Stress: USD/IDR Rp {idr_px:,.0f}" if idr_px else f"IHSG Turun Tajam ({ihsg_idx.get('change_1d', 0):+.1f}%)",
            "body": f"IHSG {ihsg_idx.get('price', 0):,.0f} ({ihsg_idx.get('change_1d', 0):+.1f}% 1H) · Skor Re-Entry {ihsg_rd.get('score', 0)}/5. Pertahankan kas IHSG sampai tekanan Rupiah & MSCI mereda.",
        })

    today = time.strftime("%Y-%m-%d")

    # 8. Bond Market Stress Guard
    bond = snapshot.get("bond_regime") or {}
    if bond.get("stress"):
        u10 = bond.get("us10y")
        bps = bond.get("us10y_5d_bps")
        vix = bond.get("vix")
        details = []
        if u10 is not None:
            details.append(f"US10Y {float(u10):.2f}%")
        if bps is not None:
            details.append(f"5D {float(bps):+.0f} bps")
        if vix is not None:
            details.append(f"VIX {float(vix):.1f}")
        alerts.append({
            "key": f"bond_stress_{today}",
            "severity": "WARNING",
            "title": f"Bond Market Stress: {' · '.join(details) or bond.get('label', 'RISK-OFF')}",
            "body": f"{bond.get('lp_range_advice', 'WIDEN RANGE · NO TIGHT DLMM')} — lebarin range LP dan hindari bin sempit saat yield/VIX melonjak.",
        })

    # 9. LP Investor-A Trap (High Win Rate + Negative Expectancy / Tail Loss)
    lp_exp = (((snapshot.get("terminals") or {}).get("lp_alpha") or {}).get("expectancy")) or {}
    if lp_exp.get("investor_a_trap"):
        recov = lp_exp.get("recovery_needed_pct", 0.0)
        alerts.append({
            "key": f"lp_investor_a_trap_{today}",
            "severity": "CRITICAL",
            "title": f"LP Investor-A Trap: Win {lp_exp.get('win_rate_pct')}% tapi Payoff {lp_exp.get('payoff_ratio')}x",
            "body": (
                f"Expectancy ${lp_exp.get('expectancy_usd', 0):+.2f}/tx · Worst loss {lp_exp.get('worst_loss_pct', 0):.1f}% "
                f"(butuh +{recov:.1f}% recovery_needed_pct untuk balik modal). Kencangkan stop-loss & kurangi size."
            ),
        })

    # 10. Volatility Triage ("What Actually Changed?")
    for vt in (snapshot.get("volatility_triage") or []):
        sym = str(vt.get("symbol") or "").upper()
        if not sym:
            continue
        move = float(vt.get("move_pct") or 0.0)
        q_list = vt.get("questions") or []
        alerts.append({
            "key": f"vol_triage_{sym.lower()}_{today}",
            "severity": "WARNING",
            "title": f"Volatility Triage {sym}: {move:+.1f}% (threshold ±{vt.get('threshold_pct', 0):.0f}%)",
            "body": " | ".join(q_list[:3]) if q_list else "Evaluasi apakah fundamental 1–5 tahun berubah atau murni panic.",
        })

    # 11. Extreme Bottom Outlier (Anti-Knife-Catch DCA Confluence)
    for sym, bo in (snapshot.get("bottom_outliers") or {}).items():
        if isinstance(bo, dict) and bo.get("is_outlier_bottom"):
            outs = ", ".join(bo.get("outliers") or [])
            alerts.append({
                "key": f"bottom_outlier_{str(sym).lower()}_{today}",
                "severity": "CRITICAL",
                "title": f"Extreme Bottom Outlier {str(sym).upper()} (Skor {bo.get('score')}/100)",
                "body": f"Outlier confluence: {outs}. {bo.get('action', '')}",
            })

    # 12. Venue Safety & Bank-Run Early Warning (HyperLend USDC, Kamino/RockawayX, Bybit)
    vs = snapshot.get("venue_safety") or {}
    for v in (vs.get("venues") or []):
        sev = v.get("severity")
        if sev not in ("CRITICAL", "WARNING"):
            continue
        reasons = (v.get("red_flags") or []) + (v.get("warnings") or [])
        alerts.append({
            "key": f"venue_safety_{v.get('id', 'x')}_{sev.lower()}_{today}",
            "severity": sev,
            "title": f"Venue Safety [{v.get('status')}]: {v.get('name')}",
            "body": f"{' | '.join(reasons[:2])} — {v.get('action', '')}",
        })

    return alerts


def send_telegram_message(token: str, chat_id: str, text: str) -> tuple[bool, str]:
    token = (token or "").strip()
    chat_id = (chat_id or "").strip()
    if not token or not chat_id:
        return False, "TG_BOT_TOKEN / TG_CHAT_ID belum diisi (dry-run)."
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text[:4000],
        "disable_web_page_preview": "true",
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=12, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return bool(data.get("ok")), "sent" if data.get("ok") else str(data)
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


def _tg_creds(settings: dict) -> tuple[str, str]:
    tok = settings.get("tg_bot_token") or os.environ.get("TG_BOT_TOKEN") or os.environ.get("DLMM_TG_BOT_TOKEN") or ""
    cid = settings.get("tg_chat_id") or os.environ.get("TG_CHAT_ID") or os.environ.get("DLMM_TG_CHAT_ID") or ""
    return tok.strip(), cid.strip()


def run_alert_check(
    db_path: Path,
    snapshot: dict,
    *,
    send_tg: bool = False,
    cooldown_sec: int = 21600,
) -> dict:
    """Evaluate alerts, deduplicate against 6h cooldown, and optionally send to Telegram."""
    conn = connect(db_path)
    try:
        init_alert_db(conn)
        now = int(time.time())
        active = evaluate_alert_triggers(snapshot)
        fresh: list[dict] = []

        for a in active:
            row = conn.execute(
                "SELECT last_sent_ts FROM briefing_alert_log WHERE alert_key=?",
                (a["key"],),
            ).fetchone()
            if row and (now - int(row["last_sent_ts"])) < cooldown_sec:
                continue
            fresh.append(a)

        tg_status = "skipped"
        if fresh and send_tg:
            tok, cid = _tg_creds(snapshot.get("settings") or {})
            lines = [f"🚨 LP & Macro Desk Alert ({snapshot.get('generated_local', '')})", ""]
            for a in fresh:
                icon = "🔴" if a["severity"] == "CRITICAL" else ("⚠️" if a["severity"] == "WARNING" else "ℹ️")
                lines.append(f"{icon} {a['title']}\n   {a['body']}")
            ok, detail = send_telegram_message(tok, cid, "\n".join(lines))
            tg_status = detail
            if ok:
                for a in fresh:
                    conn.execute(
                        "INSERT INTO briefing_alert_log(alert_key, last_sent_ts, message) VALUES(?, ?, ?) "
                        "ON CONFLICT(alert_key) DO UPDATE SET last_sent_ts=excluded.last_sent_ts, message=excluded.message",
                        (a["key"], now, a["title"]),
                    )
                conn.commit()

        return {
            "active_count": len(active),
            "fresh_count": len(fresh),
            "active": active,
            "fresh": fresh,
            "telegram": tg_status,
        }
    finally:
        conn.close()
