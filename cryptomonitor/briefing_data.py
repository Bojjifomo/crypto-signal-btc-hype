"""Engine data live & analitik untuk Always-On Briefing & 3-Chain LP Desk.

Semua sumber publik tanpa API key dan tanpa RPC berbayar (0 Helius/Alchemy quota).
Satu sumber gagal tidak pernah mematahkan kartu lain: setiap blok punya cache SQLite
dan degradasi yang jujur.
"""

from __future__ import annotations

import json
import math
import os
import re
import sqlite3
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from cryptomonitor.lib import (
    connect,
    load_etf,
    load_prices,
    today_utc,
)
from cryptomonitor.parse import parse_etf_csv, parse_farside_html

SOL_MINT = "So11111111111111111111111111111111111111112"
SYNODIC_MONTH_DAYS = 29.530588853
# Known New Moon epoch: 2000-01-06 18:14:00 UTC
NEW_MOON_EPOCH_UTC = datetime(2000, 1, 6, 18, 14, 0, tzinfo=timezone.utc)

# StateView.getSlot0(bytes32) selector = keccak256("getSlot0(bytes32)")[:4]
SEL_GET_SLOT0 = "0xc815641c"
DYNAMIC_FEE_FLAG = 0x800000

BRIEFING_SCHEMA = """
CREATE TABLE IF NOT EXISTS briefing_catalysts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL DEFAULT 'catalyst',
    when_label TEXT NOT NULL,
    title TEXT NOT NULL,
    detail TEXT DEFAULT '',
    tag TEXT DEFAULT 'CUSTOM',
    color TEXT DEFAULT 'amber',
    sort_order INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS briefing_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS briefing_cache (
    section TEXT PRIMARY KEY,
    updated_at INTEGER NOT NULL,
    ok INTEGER NOT NULL,
    error TEXT DEFAULT '',
    payload TEXT NOT NULL
);
"""

CRYPTO_RH_PROXIES = {
    "HOOD", "COIN", "MSTR", "NVDA", "TSLA", "AAPL", "MSFT", "META", "AMZN", "GOOGL", "AVGO", "PLTR",
}

DEX_LABELS = {
    "uniswap-v4-robinhood": "Uni v4",
    "uniswap-v3-robinhood": "Uni v3",
    "aero-slipstream-robinhood": "Aero",
    "ramses-v3-robinhood": "Ramses v3",
    "sushiswap-v3-robinhood": "Sushi v3",
    "uniswap-v4-elysium": "Uni v4",
    "uniswap-v3-elysium": "Uni v3",
    "aero-slipstream-elysium": "Aero",
    "ramses-v3-elysium": "Ramses v3",
    "elysiumswap-v3": "ElysiumSwap",
    "elysiumswap-v3-elysium": "ElysiumSwap",
    "montra": "Montra",
}


def _ssl_context() -> ssl.SSLContext:
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


SSL_CONTEXT = _ssl_context()


def _http_get_bytes(url: str, *, headers: dict | None = None, timeout: int = 12, retries: int = 2) -> bytes:
    hdrs = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
    }
    if headers:
        hdrs.update(headers)
    last: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=hdrs, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code in (400, 401, 403, 404, 451):
                raise
            time.sleep(0.5 * (attempt + 1))
        except Exception as exc:
            last = exc
            time.sleep(0.4 * (attempt + 1))
    assert last is not None
    raise last


def _http_get_json(url: str, **kwargs):
    return json.loads(_http_get_bytes(url, **kwargs).decode("utf-8"))


def _http_post_json(url: str, payload: dict, *, headers: dict | None = None, timeout: int = 12):
    body = json.dumps(payload).encode("utf-8")
    hdrs = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def init_briefing_db(conn: sqlite3.Connection) -> None:
    conn.executescript(BRIEFING_SCHEMA)
    conn.commit()


def _bcfg(cfg: dict) -> dict:
    return cfg.get("briefing", {})


def get_settings(conn: sqlite3.Connection, cfg: dict) -> dict:
    init_briefing_db(conn)
    bcfg = _bcfg(cfg)
    defaults = {
        "tz_offset_hours": str(bcfg.get("tz_offset_hours", 7)),
        "tz_label": str(bcfg.get("tz_label", "WIB")),
        "dlmm_wallet": os.environ.get("DLMM_WALLET", ""),
        "evm_lp_wallet": os.environ.get("EVM_LP_WALLET", ""),
        "lp_terminal_dir": os.environ.get("LP_TERMINAL_DATA", ""),
        "lp_monthly_infra_usd": os.environ.get("LP_MONTHLY_INFRA_USD", "0"),
        "rh_wallet_db": os.environ.get("RHWF_DB", ""),
        "rh_terminal_dir": os.environ.get("RH_TERMINAL_DATA", ""),
        "elysium_wallet_db": os.environ.get("ELYWF_DB", ""),
        "elysium_terminal_dir": os.environ.get("ELYSIUM_TERMINAL_DATA", ""),
        "dlmm_data_dir": os.environ.get("DLMM_DATA_DIR", ""),
        "fund_db": os.environ.get("FUND_DB", ""),
        "agy_widget_json": os.environ.get("AGY_WIDGET_JSON", ""),
        "fault_lp_url": os.environ.get("FAULT_LP_URL", str(bcfg.get("fault_lp_url", "http://localhost:8505"))),
        "tg_bot_token": os.environ.get("TG_BOT_TOKEN", ""),
        "tg_chat_id": os.environ.get("TG_CHAT_ID", ""),
        "helius_rpc_url": os.environ.get("HELIUS_RPC_URL", os.environ.get("SOLANA_RPC_URL", "")),
        "solana_fleet_wallets": os.environ.get("SOLANA_FLEET_WALLETS", ""),
        "dune_api_key": os.environ.get("DUNE_API_KEY", ""),
        "dune_query_id": os.environ.get("DUNE_QUERY_ID", ""),
        "stress_defaults": "",
        "earnings_tickers": ",".join(bcfg.get("earnings_tickers", [])),
        "desk_title": "Week ahead · Holdings & LP Desk",
        "desk_brand": "BOJJIFOMO",
    }
    rows = conn.execute("SELECT key, value FROM briefing_settings").fetchall()
    for row in rows:
        defaults[row["key"]] = row["value"]
    return defaults


def save_settings(conn: sqlite3.Connection, updates: dict) -> dict:
    init_briefing_db(conn)
    allowed = {
        "tz_offset_hours", "tz_label", "dlmm_wallet", "evm_lp_wallet",
        "lp_terminal_dir", "lp_monthly_infra_usd",
        "rh_wallet_db", "rh_terminal_dir", "elysium_wallet_db", "elysium_terminal_dir",
        "dlmm_data_dir", "fund_db", "agy_widget_json", "fault_lp_url", "tg_bot_token", "tg_chat_id",
        "helius_rpc_url", "solana_fleet_wallets", "dune_api_key", "dune_query_id",
        "stress_defaults", "earnings_tickers", "desk_title", "desk_brand",
    }
    for key, val in updates.items():
        if key not in allowed:
            continue
        conn.execute(
            "INSERT INTO briefing_settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(val).strip()),
        )
    conn.commit()
    return {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM briefing_settings").fetchall()}


def list_catalysts(conn: sqlite3.Connection) -> list[dict]:
    init_briefing_db(conn)
    rows = conn.execute(
        "SELECT id, kind, when_label, title, detail, tag, color, sort_order, created_at "
        "FROM briefing_catalysts ORDER BY sort_order ASC, id ASC"
    ).fetchall()
    return [dict(r) for r in rows]


def add_catalyst(
    conn: sqlite3.Connection,
    *,
    when_label: str,
    title: str,
    detail: str = "",
    kind: str = "catalyst",
    tag: str = "CATALYST",
    color: str = "amber",
) -> dict:
    init_briefing_db(conn)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cur = conn.execute(
        "INSERT INTO briefing_catalysts(kind, when_label, title, detail, tag, color, created_at) "
        "VALUES(?, ?, ?, ?, ?, ?, ?)",
        (kind.strip() or "catalyst", when_label.strip(), title.strip(), detail.strip(), tag.strip() or "CATALYST", color.strip() or "amber", now),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM briefing_catalysts WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(row)


def delete_catalyst(conn: sqlite3.Connection, catalyst_id: int) -> bool:
    init_briefing_db(conn)
    cur = conn.execute("DELETE FROM briefing_catalysts WHERE id=?", (catalyst_id,))
    conn.commit()
    return cur.rowcount > 0


def _cache_get(conn: sqlite3.Connection, section: str) -> dict | None:
    init_briefing_db(conn)
    row = conn.execute(
        "SELECT updated_at, ok, error, payload FROM briefing_cache WHERE section=?",
        (section,),
    ).fetchone()
    if not row:
        return None
    try:
        data = json.loads(row["payload"])
    except Exception:
        return None
    return {
        "updated_at": int(row["updated_at"]),
        "ok": bool(row["ok"]),
        "error": row["error"] or "",
        "data": data,
    }


def _cache_set(conn: sqlite3.Connection, section: str, data: dict | list, ok: bool = True, error: str = "") -> None:
    init_briefing_db(conn)
    now = int(time.time())
    conn.execute(
        "INSERT INTO briefing_cache(section, updated_at, ok, error, payload) VALUES(?, ?, ?, ?, ?) "
        "ON CONFLICT(section) DO UPDATE SET updated_at=excluded.updated_at, ok=excluded.ok, "
        "error=excluded.error, payload=excluded.payload",
        (section, now, 1 if ok else 0, error[:400], json.dumps(data)),
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Pure Math & Calendar Helpers (0 API, 100% deterministic)
# ---------------------------------------------------------------------------

def _tz(offset_hours: int) -> timezone:
    return timezone(timedelta(hours=offset_hours))


def week_range_label(now_local: datetime) -> str:
    """Format week-ahead range like '7 – 11 Dec' (upcoming Mon–Fri if weekend, else current Mon–Fri)."""
    wd = now_local.weekday()  # Mon=0 .. Sun=6
    if wd >= 5:  # Sat/Sun -> next week's Mon-Fri
        monday = now_local.date() + timedelta(days=(7 - wd))
    else:
        monday = now_local.date() - timedelta(days=wd)
    friday = monday + timedelta(days=4)
    if monday.month == friday.month:
        return f"{monday.day} – {friday.day} {friday.strftime('%b')}"
    return f"{monday.day} {monday.strftime('%b')} – {friday.day} {friday.strftime('%b')}"


def next_moon_events(now_utc: datetime, tz_offset_hours: int = 7, tz_label: str = "WIB") -> list[dict]:
    """Calculate upcoming New Moon and Full Moon within the next 16 days."""
    elapsed_days = (now_utc - NEW_MOON_EPOCH_UTC).total_seconds() / 86400.0
    cycles = math.floor(elapsed_days / SYNODIC_MONTH_DAYS)
    tz = _tz(tz_offset_hours)
    events: list[dict] = []
    for k in (cycles, cycles + 1, cycles + 2):
        for frac, label in ((0.0, "New moon"), (0.5, "Full moon")):
            dt_utc = NEW_MOON_EPOCH_UTC + timedelta(days=(k + frac) * SYNODIC_MONTH_DAYS)
            delta_h = (dt_utc - now_utc).total_seconds() / 3600.0
            if -6 <= delta_h <= 15 * 24:
                dt_loc = dt_utc.astimezone(tz)
                events.append({
                    "label": label,
                    "ts_utc": int(dt_utc.timestamp()),
                    "when_local": f"{dt_loc.strftime('%a')} {dt_loc.day} · {dt_loc.strftime('%H:%M')} {tz_label}",
                    "when_short": f"{dt_loc.strftime('%a')} {dt_loc.day} · {dt_loc.strftime('%H:%M')}",
                    "hours_away": round(delta_h, 1),
                    "in_week": -6 <= delta_h <= 7 * 24,
                })
    events.sort(key=lambda x: x["ts_utc"])
    return events[:2]


def us_market_session(now_utc: datetime, tz_offset_hours: int = 7, tz_label: str = "WIB") -> dict:
    """US Equity Market session clock + RH Chain stock-token LP gap risk indicator."""
    ny = now_utc.astimezone(ZoneInfo("America/New_York"))
    local_tz = _tz(tz_offset_hours)
    wd = ny.weekday()
    hm = ny.hour * 60 + ny.minute

    if wd >= 5:
        # Next Monday 09:30 ET
        days_to_mon = 7 - wd
        nxt_open_ny = (ny + timedelta(days=days_to_mon)).replace(hour=9, minute=30, second=0, microsecond=0)
        nxt_open_loc = nxt_open_ny.astimezone(local_tz)
        hrs = round((nxt_open_ny - ny).total_seconds() / 3600.0, 1)
        return {
            "state": "WEEKEND",
            "label": "US Market Closed (Weekend)",
            "rh_note": "Weekend stock-token LP: pantau deviasi harga vs Friday close & spread MM",
            "risk": "caution",
            "next_transition": f"NYSE open {nxt_open_loc.strftime('%a %H:%M')} {tz_label} ({hrs}h)",
            "ny_time": ny.strftime("%a %H:%M ET"),
        }

    if 9 * 60 + 30 <= hm < 16 * 60:
        close_ny = ny.replace(hour=16, minute=0, second=0, microsecond=0)
        close_loc = close_ny.astimezone(local_tz)
        hrs = round((close_ny - ny).total_seconds() / 3600.0, 1)
        return {
            "state": "OPEN",
            "label": "NYSE / NASDAQ Open",
            "rh_note": "Likuiditas stock-token RH Chain paling dalam & ketat ke harga spot",
            "risk": "ok",
            "next_transition": f"Close {close_loc.strftime('%H:%M')} {tz_label} ({hrs}h)",
            "ny_time": ny.strftime("%a %H:%M ET"),
        }

    if 4 * 60 <= hm < 9 * 60 + 30:
        open_ny = ny.replace(hour=9, minute=30, second=0, microsecond=0)
        open_loc = open_ny.astimezone(local_tz)
        hrs = round((open_ny - ny).total_seconds() / 3600.0, 1)
        return {
            "state": "PRE",
            "label": "US Pre-Market",
            "rh_note": "Menjelang NYSE open — waspadai lonjakan volume NVDA/TSLA/HOOD di RH Chain",
            "risk": "caution",
            "next_transition": f"NYSE open {open_loc.strftime('%H:%M')} {tz_label} ({hrs}h)",
            "ny_time": ny.strftime("%a %H:%M ET"),
        }

    if 16 * 60 <= hm < 20 * 60:
        return {
            "state": "AFTER",
            "label": "US After-Hours",
            "rh_note": "Sesi rilis earnings AMC — stock-token RH rawan gap mendadak",
            "risk": "caution",
            "next_transition": "Overnight mulai 20:00 ET",
            "ny_time": ny.strftime("%a %H:%M ET"),
        }

    # Overnight (20:00–04:00 ET)
    if hm >= 20 * 60:
        nxt_day = ny + timedelta(days=1)
    else:
        nxt_day = ny
    if nxt_day.weekday() >= 5:
        nxt_open_ny = (nxt_day + timedelta(days=(7 - nxt_day.weekday()))).replace(hour=9, minute=30, second=0, microsecond=0)
    else:
        nxt_open_ny = nxt_day.replace(hour=9, minute=30, second=0, microsecond=0)
    nxt_open_loc = nxt_open_ny.astimezone(local_tz)
    hrs = round((nxt_open_ny - ny).total_seconds() / 3600.0, 1)
    return {
        "state": "OVERNIGHT",
        "label": "US Overnight",
        "rh_note": "NYSE tutup — stock-token RH cenderung tenang, pair WETH/USDG tetap aktif",
        "risk": "neutral",
        "next_transition": f"NYSE open {nxt_open_loc.strftime('%a %H:%M')} {tz_label} ({hrs}h)",
        "ny_time": ny.strftime("%a %H:%M ET"),
    }


def il_breakeven_move_pct(fee_yield_24h_frac: float) -> float:
    """Price move (%) where standard AMM Impermanent Loss equals 24h fee yield.

    Solves 1 - 2*sqrt(k)/(1+k) = f -> exact quadratic in sqrt(k):
    (1 - f)(1 + k) = 2*sqrt(k). Returns percentage move (k - 1)*100.
    For concentrated ranges, IL scales up by ~concentration factor, so this represents
    the full-range breakeven move (and we show it honestly as full-range BE move).
    """
    f = max(0.0, min(0.5, float(fee_yield_24h_frac)))
    if f <= 0:
        return 0.0
    a = 1.0 - f
    disc = max(0.0, 1.0 - a * a)
    sqrt_k = (1.0 + math.sqrt(disc)) / a
    k = sqrt_k * sqrt_k
    return round((k - 1.0) * 100.0, 1)


def realized_vol_ann(closes: list[float], window: int) -> float | None:
    if len(closes) < window + 1:
        return None
    tail = closes[-(window + 1):]
    rets = [math.log(tail[i] / tail[i - 1]) for i in range(1, len(tail)) if tail[i] > 0 and tail[i - 1] > 0]
    if len(rets) < max(3, window - 2):
        return None
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / max(1, len(rets) - 1)
    return round(math.sqrt(var * 365.0) * 100.0, 1)


def parse_fee_pct_from_name(name: str) -> float | None:
    """Parse explicit fee tier percentage from GeckoTerminal pool name like 'WETH / USDG 0.098%'."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", name or "")
    if not m:
        return None
    val = float(m.group(1))
    if 0.0 < val <= 15.0:
        return val
    return None


def _eth_call_v4_fee_pct(rpc_url: str, state_view: str, pool_id_hex: str) -> tuple[float | None, bool]:
    """Read Uniswap v4 StateView.getSlot0(bytes32) -> (lp_fee_pct, is_dynamic).

    Returns (None, False) on error. Zero paid RPC: uses public endpoint with 2.5s timeout.
    """
    pid = pool_id_hex.lower().removeprefix("0x")
    if len(pid) != 64:
        return None, False
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "eth_call",
        "params": [{"to": state_view, "data": SEL_GET_SLOT0 + pid}, "latest"],
    }
    try:
        res = _http_post_json(rpc_url, payload, timeout=3)
        raw = (res.get("result") or "").removeprefix("0x")
        if len(raw) < 256:
            return None, False
        # getSlot0 returns (uint160 sqrtPriceX96, int24 tick, uint24 protocolFee, uint24 lpFee)
        lp_fee_raw = int(raw[192:256], 16)
        if lp_fee_raw == DYNAMIC_FEE_FLAG or (lp_fee_raw & DYNAMIC_FEE_FLAG):
            return None, True
        if lp_fee_raw == 0:
            return 0.0, False
        # Uniswap v4 fee is in pips (1_000_000 = 100%, 3000 = 0.30%, 500 = 0.05%)
        return round(lp_fee_raw / 10000.0, 4), False
    except Exception:
        return None, False


# ---------------------------------------------------------------------------
# Live Section Fetchers
# ---------------------------------------------------------------------------

def fetch_macro_calendar(cfg: dict, tz_offset_hours: int = 7, tz_label: str = "WIB") -> dict:
    bcfg = _bcfg(cfg)
    now_utc = datetime.now(timezone.utc)
    tz = _tz(tz_offset_hours)
    raw_events: list[dict] = []

    for key in ("forexfactory_thisweek", "forexfactory_nextweek"):
        url = bcfg.get(key)
        if not url:
            continue
        try:
            items = _http_get_json(url, timeout=10, retries=2)
            if isinstance(items, list):
                raw_events.extend(items)
        except Exception:
            if key == "forexfactory_thisweek":
                raise

    # Deduplicate by (date, title, country)
    seen: set[tuple] = set()
    red_events: list[dict] = []
    med_events: list[dict] = []

    # Show events from start of current/upcoming Mon–Sun window
    now_loc = now_utc.astimezone(tz)
    wd = now_loc.weekday()
    if wd >= 5:
        win_start = (now_loc + timedelta(days=(7 - wd))).replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        win_start = (now_loc - timedelta(days=wd)).replace(hour=0, minute=0, second=0, microsecond=0)
    win_end = win_start + timedelta(days=7)

    for ev in raw_events:
        if ev.get("country") != "USD":
            continue
        impact = ev.get("impact") or ""
        if impact not in ("High", "Medium"):
            continue
        dt_str = ev.get("date") or ""
        try:
            dt = datetime.fromisoformat(dt_str)
            dt_utc = dt.astimezone(timezone.utc)
            dt_loc = dt_utc.astimezone(tz)
        except Exception:
            continue
        sig = (int(dt_utc.timestamp()), ev.get("title", ""))
        if sig in seen:
            continue
        seen.add(sig)
        if not (win_start - timedelta(hours=12) <= dt_loc <= win_end + timedelta(hours=12)):
            continue
        from cryptomonitor.briefing_macro import macro_crypto_scenario
        delta_h = (dt_utc - now_utc).total_seconds() / 3600.0
        title = ev.get("title", "")
        entry = {
            "title": title,
            "impact": impact,
            "ts_utc": int(dt_utc.timestamp()),
            "when_local": f"{dt_loc.strftime('%a')} {dt_loc.day} · {dt_loc.strftime('%H:%M')}",
            "day_short": f"{dt_loc.strftime('%a')} {dt_loc.day}",
            "time_local": dt_loc.strftime("%H:%M"),
            "forecast": (ev.get("forecast") or "").strip() or "–",
            "previous": (ev.get("previous") or "").strip() or "–",
            "hours_away": round(delta_h, 1),
            "passed": delta_h < -0.5,
            "scenario": macro_crypto_scenario(title),
        }
        if impact == "High":
            red_events.append(entry)
        else:
            med_events.append(entry)

    red_events.sort(key=lambda x: x["ts_utc"])
    med_events.sort(key=lambda x: x["ts_utc"])

    upcoming_red = [e for e in red_events if e["hours_away"] >= -0.5]
    next_red = upcoming_red[0] if upcoming_red else None
    if next_red and next_red["hours_away"] <= 6:
        shield = {
            "level": "defensive",
            "badge": "DEFENSIVE · MACRO < 6J",
            "headline": f"{next_red['title']} dalam {max(0.0, next_red['hours_away']):.1f} jam ({next_red['when_local']} {tz_label})",
            "advice": "Lebarkan range LP (RH/Elysium) & hindari buka DLMM bin ketat sebelum rilis.",
        }
    elif next_red and next_red["hours_away"] <= 24:
        shield = {
            "level": "caution",
            "badge": "CAUTION · MACRO < 24J",
            "headline": f"{next_red['title']} dalam {next_red['hours_away']:.0f} jam ({next_red['when_local']} {tz_label})",
            "advice": "Waspadai spike volatilitas — siapkan buffer range & cek hedge/IL.",
        }
    elif next_red:
        days_away = next_red["hours_away"] / 24.0
        shield = {
            "level": "clear",
            "badge": "CLEAR · LP RANGE AMAN",
            "headline": f"Event USD Red berikutnya: {next_red['title']} ({next_red['when_local']} {tz_label}, ~{days_away:.1f}h lagi)",
            "advice": "Tidak ada rilis makro besar dalam 24 jam — tight CLMM & DLMM flip kondusif.",
        }
    else:
        shield = {
            "level": "clear",
            "badge": "CLEAR · NO USD RED",
            "headline": "Tidak ada event USD High-Impact tersisa minggu ini",
            "advice": "Fokus ke rotasi likuiditas & volume organik tiap chain.",
        }

    return {
        "tz_label": tz_label,
        "red": red_events,
        "medium": med_events[:8],
        "next_red": next_red,
        "shield": shield,
    }


def fetch_earnings(cfg: dict, tickers_override: list[str] | None = None, tz_offset_hours: int = 7) -> dict:
    bcfg = _bcfg(cfg)
    url = bcfg.get("tradingview_scanner", "https://scanner.tradingview.com/america/scan")
    tickers = tickers_override or bcfg.get("earnings_tickers") or [
        "NASDAQ:AVGO", "NYSE:ORCL", "NASDAQ:NVDA", "NASDAQ:HOOD", "NASDAQ:COIN", "NASDAQ:MSTR"
    ]
    tickers = [t.strip().upper() for t in tickers if t.strip()]
    payload = {
        "symbols": {"tickers": tickers},
        "columns": [
            "name", "description", "close", "change",
            "earnings_release_next_date",
            "earnings_per_share_forecast_next_fq",
            "market_cap_basic",
        ],
    }
    res = _http_post_json(url, payload, timeout=10)
    now_utc = datetime.now(timezone.utc)
    tz = _tz(tz_offset_hours)
    ny_tz = ZoneInfo("America/New_York")

    this_week: list[dict] = []
    upcoming: list[dict] = []
    proxies_snapshot: list[dict] = []

    for item in res.get("data", []):
        cols = item.get("d") or []
        if len(cols) < 7:
            continue
        sym, desc, close, chg, next_ts, eps_fcst, mcap = cols[:7]
        if sym in ("HOOD", "COIN", "MSTR", "NVDA", "TSLA", "AVGO"):
            proxies_snapshot.append({
                "symbol": sym,
                "name": (desc or sym).replace(" Inc.", "").replace(" Corporation", "").replace(", Inc.", ""),
                "close": round(float(close), 2) if close is not None else None,
                "change_pct": round(float(chg), 2) if chg is not None else None,
                "mcap": float(mcap) if mcap is not None else None,
            })
        if not next_ts:
            continue
        dt_utc = datetime.fromtimestamp(float(next_ts), tz=timezone.utc)
        delta_days = (dt_utc - now_utc).total_seconds() / 86400.0
        if delta_days < -0.5 or delta_days > 28:
            continue
        dt_ny = dt_utc.astimezone(ny_tz)
        dt_loc = dt_utc.astimezone(tz)
        session = "BMO" if dt_ny.hour < 12 else "AMC"
        clean_name = (desc or sym).replace(" Inc.", "").replace(" Corporation", "").replace(", Inc.", "").replace(" Markets", "")
        row = {
            "symbol": sym,
            "name": clean_name,
            "when_label": f"{dt_ny.strftime('%a')} {dt_ny.day} · {session}",
            "when_local": f"{dt_loc.strftime('%a')} {dt_loc.day} · {dt_loc.strftime('%H:%M')}",
            "ts_utc": int(dt_utc.timestamp()),
            "eps_fcst": f"${float(eps_fcst):.2f}" if eps_fcst is not None else "–",
            "close": round(float(close), 2) if close is not None else None,
            "change_pct": round(float(chg), 2) if chg is not None else None,
            "mcap": float(mcap) if mcap is not None else None,
            "rh_relevant": sym in CRYPTO_RH_PROXIES,
            "days_away": round(delta_days, 1),
        }
        if delta_days <= 7.5:
            this_week.append(row)
        else:
            upcoming.append(row)

    this_week.sort(key=lambda x: x["ts_utc"])
    upcoming.sort(key=lambda x: x["ts_utc"])
    return {
        "this_week": this_week,
        "upcoming": upcoming[:6],
        "proxies": proxies_snapshot,
    }


def fetch_btc_etf_flows(conn: sqlite3.Connection, cfg: dict) -> dict:
    """Get last completed trading week of BTC Spot ETF flows (Farside -> Firsthand fallback -> DB)."""
    db_flows = load_etf(conn)
    source_used = "db"
    need_live = True
    if db_flows:
        latest_day = max(db_flows.keys())
        if (today_utc() - latest_day).days <= 2:
            need_live = False

    if need_live:
        sources = cfg.get("sources", {})
        parsed: list[tuple[date, float]] = []
        for fkey in ("farside_btc", "farside_all"):
            furl = sources.get(fkey)
            if not furl:
                continue
            try:
                html = _http_get_bytes(furl, timeout=12, retries=2).decode("utf-8", errors="replace")
                parsed = parse_farside_html(html)
                if parsed:
                    source_used = "farside"
                    break
            except Exception:
                parsed = []
        if not parsed:
            try:
                csv_text = _http_get_bytes(sources["etf_fallback_csv"], timeout=12, retries=2).decode("utf-8", errors="replace")
                parsed = parse_etf_csv(csv_text)
                if parsed:
                    source_used = "firsthand"
            except Exception:
                parsed = []
        if parsed:
            conn.executemany(
                "INSERT INTO etf_flows(date, flow_usd, source) VALUES(?, ?, ?) "
                "ON CONFLICT(date) DO UPDATE SET flow_usd=excluded.flow_usd, source=excluded.source",
                [(d.isoformat(), val, source_used) for d, val in parsed],
            )
            conn.commit()
            db_flows = load_etf(conn)

    if not db_flows:
        return {"days": [], "week_total_m": None, "source": "unavailable", "latest_date": None, "trailing_5d_m": None}

    sorted_days = sorted(db_flows.keys())
    latest = sorted_days[-1]

    # Pick the Mon–Fri trading week containing `latest`
    mon = latest - timedelta(days=latest.weekday())
    week_days: list[dict] = []
    week_sum_m = 0.0
    for offset in range(5):
        d = mon + timedelta(days=offset)
        val_usd = db_flows.get(d)
        val_m = round(val_usd / 1_000_000.0, 1) if val_usd is not None else None
        if val_m is not None:
            week_sum_m += val_m
        week_days.append({
            "date": d.isoformat(),
            "label": f"{d.strftime('%a').upper()} {d.day}",
            "flow_m": val_m,
        })

    trailing_5 = sorted_days[-5:]
    trailing_10 = sorted_days[-10:]
    trailing_30 = sorted_days[-22:]  # ~1 trading month (22 trading days)
    trailing_5_m = round(sum(db_flows[d] for d in trailing_5) / 1_000_000.0, 1)
    trailing_10_m = round(sum(db_flows[d] for d in trailing_10) / 1_000_000.0, 1)
    trailing_30_m = round(sum(db_flows[d] for d in trailing_30) / 1_000_000.0, 1)
    cum_total_m = round(sum(db_flows.values()) / 1_000_000.0, 1)

    # Current inflow/outflow streak
    streak_days = 0
    streak_dir = "neutral"
    for d in reversed(sorted_days):
        v = db_flows[d]
        if v == 0:
            break
        cur_dir = "inflow" if v > 0 else "outflow"
        if streak_days == 0:
            streak_dir = cur_dir
            streak_days = 1
        elif cur_dir == streak_dir:
            streak_days += 1
        else:
            break

    vals_30_m = [round(db_flows[d] / 1_000_000.0, 1) for d in trailing_30]
    green_30 = sum(1 for v in vals_30_m if v > 0)
    avg_30_m = round(sum(vals_30_m) / max(1, len(vals_30_m)), 1)
    max_in_30 = max(vals_30_m) if vals_30_m else 0.0
    max_out_30 = min(vals_30_m) if vals_30_m else 0.0
    history_30d = [
        {"date": d.isoformat(), "label": d.strftime("%d %b"), "flow_m": round(db_flows[d] / 1_000_000.0, 1)}
        for d in trailing_30
    ]

    if trailing_5_m <= -1000:
        regime, regime_tone = "CAPITULATION OUTFLOW", "red"
    elif trailing_5_m <= -350 and trailing_30_m < 0:
        regime, regime_tone = "HEAVY DISTRIBUTION", "red"
    elif trailing_5_m >= 1000:
        regime, regime_tone = "STRONG INSTITUTIONAL INFLOW", "green"
    elif trailing_5_m >= 250 and trailing_30_m > 0:
        regime, regime_tone = "STEADY ACCUMULATION", "green"
    else:
        regime, regime_tone = "CHOP / MIXED FLOWS", "amber"

    # On Sat/Sun, the briefing shows next week ahead, so the just-ended Mon-Fri is LAST WEEK
    now_d = today_utc()
    ref_mon = now_d + timedelta(days=(7 - now_d.weekday())) if now_d.weekday() >= 5 else now_d - timedelta(days=now_d.weekday())
    period_label = "THIS WEEK" if mon == ref_mon else "LAST WEEK"

    return {
        "period_label": period_label,
        "days": week_days,
        "week_total_m": round(week_sum_m, 1),
        "trailing_5d_m": trailing_5_m,
        "trailing_10d_m": trailing_10_m,
        "trailing_30d_m": trailing_30_m,
        "cum_total_m": cum_total_m,
        "streak_days": streak_days,
        "streak_dir": streak_dir,
        "green_days_30d": green_30,
        "total_days_30d": len(vals_30_m),
        "avg_daily_30d_m": avg_30_m,
        "max_inflow_30d_m": max_in_30,
        "max_outflow_30d_m": max_out_30,
        "regime": regime,
        "regime_tone": regime_tone,
        "history_30d": history_30d,
        "latest_date": latest.isoformat(),
        "source": source_used.upper(),
    }


def fetch_market_regime(cfg: dict) -> dict:
    """Live spot, 24h/7d change, realized volatility (7d/20d/60d), HL funding/OI, F&G, USD/IDR, Stables."""
    bcfg = _bcfg(cfg)
    sources = cfg.get("sources", {})
    klines_url = sources.get("binance_vision_klines", "https://data-api.binance.vision/api/v3/klines")
    hl_url = sources.get("hyperliquid", "https://api.hyperliquid.xyz/info")

    assets: dict[str, dict] = {}
    hl_perps: dict[str, dict] = {}

    def _get_hl_meta():
        data = _http_post_json(hl_url, {"type": "metaAndAssetCtxs"}, timeout=10)
        if not isinstance(data, list) or len(data) < 2:
            return
        universe = data[0].get("universe", [])
        ctxs = data[1]
        for meta, ctx in zip(universe, ctxs):
            name = meta.get("name")
            if name not in ("BTC", "ETH", "SOL", "HYPE"):
                continue
            mark = float(ctx.get("markPx") or 0)
            prev = float(ctx.get("prevDayPx") or 0)
            funding_hr = float(ctx.get("funding") or 0)
            oi_coins = float(ctx.get("openInterest") or 0)
            day_vol = float(ctx.get("dayNtlVlm") or 0)
            chg_24h = ((mark / prev - 1.0) * 100.0) if (mark > 0 and prev > 0) else 0.0
            hl_perps[name] = {
                "price": mark,
                "change_24h": round(chg_24h, 2),
                "funding_apr": round(funding_hr * 24.0 * 365.0 * 100.0, 1),
                "oi_usd": round(oi_coins * mark, 0),
                "vol_24h": round(day_vol, 0),
            }

    def _get_binance_asset(sym: str, pair: str):
        klines = _http_get_json(f"{klines_url}?symbol={pair}&interval=1d&limit=65", timeout=10)
        closes = [float(k[4]) for k in klines if len(k) > 4]
        price = closes[-1] if closes else 0.0
        chg_24h = ((closes[-1] / closes[-2] - 1.0) * 100.0) if len(closes) >= 2 else 0.0
        chg_7d = ((closes[-1] / closes[-8] - 1.0) * 100.0) if len(closes) >= 8 else 0.0
        vol_7d = realized_vol_ann(closes, 7)
        vol_20d = realized_vol_ann(closes, 20)
        vol_60d = realized_vol_ann(closes, 60)
        comp = round(vol_20d / vol_60d, 2) if (vol_20d and vol_60d and vol_60d > 0) else None
        return sym, {
            "symbol": sym,
            "price": price,
            "change_24h": round(chg_24h, 2),
            "change_7d": round(chg_7d, 2),
            "vol_7d": vol_7d,
            "vol_20d": vol_20d,
            "vol_60d": vol_60d,
            "vol_compression": comp,
        }

    def _get_hype_candles():
        now_ms = int(time.time() * 1000)
        start_ms = now_ms - 65 * 86400 * 1000
        candles = _http_post_json(
            hl_url,
            {"type": "candleSnapshot", "req": {"coin": "HYPE", "interval": "1d", "startTime": start_ms, "endTime": now_ms}},
            timeout=10,
        )
        closes = [float(c["c"]) for c in candles if "c" in c]
        price = closes[-1] if closes else 0.0
        chg_24h = ((closes[-1] / closes[-2] - 1.0) * 100.0) if len(closes) >= 2 else 0.0
        chg_7d = ((closes[-1] / closes[-8] - 1.0) * 100.0) if len(closes) >= 8 else 0.0
        vol_7d = realized_vol_ann(closes, 7)
        vol_20d = realized_vol_ann(closes, 20)
        vol_60d = realized_vol_ann(closes, 60)
        comp = round(vol_20d / vol_60d, 2) if (vol_20d and vol_60d and vol_60d > 0) else None
        return "HYPE", {
            "symbol": "HYPE",
            "price": price,
            "change_24h": round(chg_24h, 2),
            "change_7d": round(chg_7d, 2),
            "vol_7d": vol_7d,
            "vol_20d": vol_20d,
            "vol_60d": vol_60d,
            "vol_compression": comp,
        }

    def _get_fng():
        data = _http_get_json("https://api.alternative.me/fng/?limit=8&format=json", timeout=8)
        rows = data.get("data", [])
        if not rows:
            return None
        cur = int(rows[0]["value"])
        cls = rows[0].get("value_classification", "")
        prev_7 = int(rows[min(7, len(rows) - 1)]["value"])
        return {"value": cur, "label": cls, "delta_7d": cur - prev_7}

    def _get_fx():
        from cryptomonitor.briefing_ihsg import fetch_usdidr_tv

        tv_fx = fetch_usdidr_tv(timeout=8)
        if tv_fx and tv_fx.get("price"):
            return round(float(tv_fx["price"]), 0)
        url = sources.get("yahoo_usdidr", "https://query1.finance.yahoo.com/v8/finance/chart/USDIDR=X")
        data = _http_get_json(url, timeout=8)
        meta = data["chart"]["result"][0]["meta"]
        return round(float(meta["regularMarketPrice"]), 0)

    def _get_stables():
        url = sources.get("defillama_stables", "https://stablecoins.llama.fi/stablecoincharts/all")
        rows = _http_get_json(url, timeout=12)
        if not isinstance(rows, list) or len(rows) < 31:
            return None
        cur = float(rows[-1]["totalCirculatingUSD"]["peggedUSD"])
        d7 = float(rows[-8]["totalCirculatingUSD"]["peggedUSD"])
        d30 = float(rows[-31]["totalCirculatingUSD"]["peggedUSD"])
        return {
            "total_usd": cur,
            "delta_7d_pct": round((cur / d7 - 1.0) * 100.0, 2) if d7 > 0 else 0.0,
            "delta_30d_pct": round((cur / d30 - 1.0) * 100.0, 2) if d30 > 0 else 0.0,
            "delta_7d_usd": cur - d7,
        }

    fng = None
    usdidr = None
    stables = None

    with ThreadPoolExecutor(max_workers=7) as ex:
        f_hl = ex.submit(_get_hl_meta)
        f_btc = ex.submit(_get_binance_asset, "BTC", "BTCUSDT")
        f_eth = ex.submit(_get_binance_asset, "ETH", "ETHUSDT")
        f_sol = ex.submit(_get_binance_asset, "SOL", "SOLUSDT")
        f_hype = ex.submit(_get_hype_candles)
        f_fng = ex.submit(_get_fng)
        f_fx = ex.submit(_get_fx)
        f_st = ex.submit(_get_stables)

        try:
            f_hl.result()
        except Exception:
            pass
        for fut in (f_btc, f_eth, f_sol, f_hype):
            try:
                sym, info = fut.result()
                assets[sym] = info
            except Exception:
                pass
        try:
            fng = f_fng.result()
        except Exception:
            pass
        try:
            usdidr = f_fx.result()
        except Exception:
            pass
        try:
            stables = f_st.result()
        except Exception:
            pass

    # Merge HL funding / OI & compute LP quote-asset stance + RS vs BTC
    btc_7d = (assets.get("BTC") or {}).get("change_7d") or 0.0
    role_map = {
        "BTC": "Core DCA & Macro",
        "ETH": "RH Chain Gas/Quote",
        "HYPE": "Elysium Gas/Quote & DCA",
        "SOL": "Solana DLMM Quote",
    }
    ordered_assets: list[dict] = []
    for sym in ("BTC", "ETH", "HYPE", "SOL"):
        a = assets.get(sym, {"symbol": sym, "price": 0.0, "change_24h": 0.0, "change_7d": 0.0})
        hl = hl_perps.get(sym, {})
        if hl.get("price") and (a.get("price") or 0) <= 0:
            a["price"] = hl["price"]
            a["change_24h"] = hl["change_24h"]
        a["funding_apr"] = hl.get("funding_apr")
        a["oi_usd"] = hl.get("oi_usd")
        a["perp_vol_24h"] = hl.get("vol_24h")
        a["role"] = role_map[sym]
        a["rs_btc_7d"] = round((a.get("change_7d") or 0.0) - btc_7d, 1) if sym != "BTC" else 0.0

        # LP Quote-Asset Stance (based on 24h move + 7d realized vol)
        abs24 = abs(a.get("change_24h") or 0.0)
        v7 = a.get("vol_7d") or 50.0
        if abs24 >= 7.0 or v7 >= 95.0:
            a["lp_stance"] = "TRENDING · WIDEN"
            a["lp_tone"] = "red"
        elif abs24 >= 4.0 or v7 >= 65.0:
            a["lp_stance"] = "ACTIVE · NORMAL"
            a["lp_tone"] = "amber"
        else:
            a["lp_stance"] = "CALM · TIGHT OK"
            a["lp_tone"] = "green"
        ordered_assets.append(a)

    return {
        "assets": ordered_assets,
        "fear_greed": fng,
        "usdidr": usdidr,
        "stables": stables,
    }


def fetch_chain_pulse(cfg: dict) -> list[dict]:
    """DefiLlama live multi-chain LP comparison: Robinhood Chain, Elysium, Solana."""
    bcfg = _bcfg(cfg)
    chains_url = bcfg.get("defillama_chains", "https://api.llama.fi/v2/chains")
    dex_tpl = bcfg.get("defillama_dex", "https://api.llama.fi/overview/dexs/{slug}?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true")
    fees_tpl = bcfg.get("defillama_fees", "https://api.llama.fi/overview/fees/{slug}?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true")
    stables_url = bcfg.get("defillama_stables_chains", "https://stablecoins.llama.fi/stablecoinchains")

    specs = [
        {"key": "rh", "name": "Robinhood Chain", "short": "RH Chain", "chain_id": "4663", "gas": "ETH", "stable": "USDG", "slug": "robinhood-chain"},
        {"key": "elysium", "name": "Elysium", "short": "Elysium", "chain_id": "99901", "gas": "HYPE", "stable": "USDC", "slug": "elysium"},
        {"key": "solana", "name": "Solana", "short": "Solana", "chain_id": "SOL", "gas": "SOL", "stable": "USDC", "slug": "solana"},
    ]

    tvl_map: dict[str, float] = {}
    stables_map: dict[str, float] = {}
    dex_map: dict[str, dict] = {}
    fees_map: dict[str, dict] = {}

    def _load_tvl():
        for c in _http_get_json(chains_url, timeout=12):
            nm = c.get("name")
            if nm in ("Robinhood Chain", "Elysium", "Solana"):
                tvl_map[nm] = float(c.get("tvl") or 0.0)

    def _load_stables():
        for c in _http_get_json(stables_url, timeout=12):
            nm = c.get("name")
            if nm in ("Robinhood Chain", "Elysium", "Solana"):
                stables_map[nm] = float((c.get("totalCirculatingUSD") or {}).get("peggedUSD") or 0.0)

    def _load_dex(slug: str):
        d = _http_get_json(dex_tpl.format(slug=slug), timeout=12)
        dex_map[slug] = {
            "vol_24h": float(d.get("total24h") or 0.0),
            "vol_7d": float(d.get("total7d") or 0.0),
            "change_1d": float(d["change_1d"]) if d.get("change_1d") is not None else None,
            "change_7d": float(d["change_7d"]) if d.get("change_7d") is not None else None,
        }

    def _load_fees(slug: str):
        d = _http_get_json(fees_tpl.format(slug=slug), timeout=12)
        fees_map[slug] = {
            "fees_24h": float(d.get("total24h") or 0.0),
            "fees_7d": float(d.get("total7d") or 0.0),
            "change_1d": float(d["change_1d"]) if d.get("change_1d") is not None else None,
        }

    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(_load_tvl), ex.submit(_load_stables)]
        for sp in specs:
            futs.append(ex.submit(_load_dex, sp["slug"]))
            futs.append(ex.submit(_load_fees, sp["slug"]))
        for f in futs:
            try:
                f.result()
            except Exception:
                pass

    out: list[dict] = []
    for sp in specs:
        tvl = tvl_map.get(sp["name"], 0.0)
        st = stables_map.get(sp["name"], 0.0)
        dx = dex_map.get(sp["slug"], {})
        fe = fees_map.get(sp["slug"], {})
        vol_24h = dx.get("vol_24h", 0.0)
        vol_7d = dx.get("vol_7d", 0.0)
        fees_24h = fe.get("fees_24h", 0.0)
        vol_tvl = round(vol_24h / tvl, 2) if tvl > 0 else 0.0
        fee_tvl_ann = round((fees_24h / tvl) * 365.0 * 100.0, 1) if tvl > 0 else 0.0
        chg_7d = dx.get("change_7d")

        if vol_tvl >= 1.5 or (chg_7d is not None and chg_7d >= 50):
            verdict, tone = "HOT ROTATION", "green"
        elif vol_tvl >= 0.4 or (chg_7d is not None and chg_7d >= 0):
            verdict, tone = "ACTIVE", "blue"
        else:
            verdict, tone = "COOLING", "amber"

        out.append({
            **sp,
            "tvl": tvl,
            "stables": st,
            "vol_24h": vol_24h,
            "vol_7d": vol_7d,
            "vol_chg_1d": dx.get("change_1d"),
            "vol_chg_7d": chg_7d,
            "fees_24h": fees_24h,
            "fees_7d": fe.get("fees_7d", 0.0),
            "vol_tvl": vol_tvl,
            "fee_tvl_ann": fee_tvl_ann,
            "verdict": verdict,
            "tone": tone,
        })
    return out


def fetch_evm_pools(cfg: dict, *, network: str, chain_key: str) -> dict:
    """Fetch top active LP pools on Robinhood Chain or Elysium from GeckoTerminal (+ optional V4 slot0 fee check)."""
    bcfg = _bcfg(cfg)
    tpl = bcfg.get("geckoterminal_pools", "https://api.geckoterminal.com/api/v2/networks/{network}/pools?page={page}")
    min_tvl = float(bcfg.get("evm_min_tvl_usd", 5000))
    min_vol = float(bcfg.get("evm_min_vol24h_usd", 10000))

    rpc_url = bcfg.get("rh_public_rpc") if chain_key == "rh" else bcfg.get("elysium_public_rpc")
    state_view = bcfg.get("rh_state_view") if chain_key == "rh" else bcfg.get("elysium_state_view")

    raw_pools: list[dict] = []
    for page in (1, 2):
        try:
            data = _http_get_json(tpl.format(network=network, page=page), timeout=10, retries=2)
            raw_pools.extend(data.get("data", []))
        except Exception:
            if page == 1:
                raise
            break

    # Identify top V4 pools missing explicit '%' in name to verify on-chain fee quickly
    v4_need_fee: list[str] = []
    for item in raw_pools:
        attrs = item.get("attributes") or {}
        dex_id = ((item.get("relationships") or {}).get("dex") or {}).get("data", {}).get("id", "")
        addr = attrs.get("address", "")
        if "v4" in dex_id and parse_fee_pct_from_name(attrs.get("name", "")) is None and len(addr.removeprefix("0x")) == 64:
            if float(attrs.get("reserve_in_usd") or 0) >= min_tvl:
                v4_need_fee.append(addr)

    v4_fee_map: dict[str, tuple[float | None, bool]] = {}
    if v4_need_fee and rpc_url and state_view:
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {addr: ex.submit(_eth_call_v4_fee_pct, rpc_url, state_view, addr) for addr in v4_need_fee[:6]}
            for addr, fut in futs.items():
                try:
                    v4_fee_map[addr] = fut.result()
                except Exception:
                    v4_fee_map[addr] = (None, False)

    seen_addrs: set[str] = set()
    pools: list[dict] = []
    for item in raw_pools:
        attrs = item.get("attributes") or {}
        addr = (attrs.get("address") or "").strip()
        if not addr or addr in seen_addrs:
            continue
        seen_addrs.add(addr)

        tvl = float(attrs.get("reserve_in_usd") or 0.0)
        vol = attrs.get("volume_usd") or {}
        vol_1h = float(vol.get("h1") or 0.0)
        vol_24h = float(vol.get("h24") or 0.0)
        if tvl < min_tvl or vol_24h < min_vol:
            continue

        name = attrs.get("name") or addr[:10]
        dex_id = ((item.get("relationships") or {}).get("dex") or {}).get("data", {}).get("id", "")
        dex_label = DEX_LABELS.get(dex_id, dex_id.replace(f"-{network}", "").replace("-", " ").title() or "DEX")
        chg = attrs.get("price_change_percentage") or {}
        chg_1h = float(chg.get("h1") or 0.0)
        chg_24h = float(chg.get("h24") or 0.0)
        fdv = float(attrs.get("fdv_usd") or attrs.get("market_cap_usd") or 0.0)

        fee_pct = parse_fee_pct_from_name(name)
        fee_source = "name"
        is_dynamic = False
        if fee_pct is None and addr in v4_fee_map:
            fee_pct, is_dynamic = v4_fee_map[addr]
            fee_source = "v4-dyn" if is_dynamic else ("v4-rpc" if fee_pct is not None else "unknown")
        elif fee_pct is None:
            fee_source = "unknown"

        # Drop verified 0% V4 fee pools (per Andreas's pools.py insight!)
        if fee_pct is not None and fee_pct <= 0.0001 and fee_source == "v4-rpc":
            continue

        pace = round(vol_1h / (vol_24h / 24.0), 2) if vol_24h > 0 else 0.0
        vol_tvl = round(vol_24h / tvl, 2) if tvl > 0 else 0.0

        if fee_pct is not None and fee_pct > 0:
            fee_frac = fee_pct / 100.0
            fee_1k_1h = round((vol_1h * fee_frac / tvl) * 1000.0, 2)
            fee_1k_24h = round((vol_24h * fee_frac / tvl) * 1000.0, 2)
            apr_1h = round((vol_1h * fee_frac / tvl) * 24.0 * 365.0 * 100.0, 1)
            apr_24h = round((vol_24h * fee_frac / tvl) * 365.0 * 100.0, 1)
            blend = round(math.sqrt(max(0.0, apr_1h) * max(0.0, apr_24h)), 1)
            il_be = il_breakeven_move_pct((vol_24h * fee_frac) / tvl)
        else:
            fee_1k_1h = None
            fee_1k_24h = None
            apr_1h = None
            apr_24h = None
            blend = None
            il_be = None

        flags: list[str] = []
        if abs(chg_1h) >= 5.0:
            flags.append(f"1h {chg_1h:+.1f}%")
        if pace >= 2.0:
            flags.append(f"HOT {pace:.1f}x")
        if fee_pct is not None and fee_pct >= 5.0:
            flags.append(f"High fee {fee_pct:g}%")
        if is_dynamic:
            flags.append("V4 dyn fee")
        elif fee_pct is None:
            flags.append("Fee ?")

        # Harness #3: Fault-LP Pre-Flight Safety Heuristic (before opening overnight LP)
        risk_pts = 0
        if fee_pct is not None and fee_pct >= 5.0:
            risk_pts += 2
        if abs(chg_1h) >= 15.0:
            risk_pts += 2
        elif abs(chg_1h) >= 5.0:
            risk_pts += 1
        if tvl < 25_000:
            risk_pts += 1
        if is_dynamic or fee_pct is None:
            risk_pts += 1
        if risk_pts >= 3:
            preflight, preflight_tone = "HIGH RISK", "red"
        elif risk_pts >= 1:
            preflight, preflight_tone = "CAUTION", "amber"
        else:
            preflight, preflight_tone = "OK", "green"

        # Extract base token address from GeckoTerminal relationships for Fault-LP CA lookup
        rel_base = (((item.get("relationships") or {}).get("base_token") or {}).get("data") or {}).get("id", "")
        base_ca = rel_base.split("_", 1)[1] if "_" in rel_base else addr
        fault_base = str(bcfg.get("fault_lp_url", "http://localhost:8505")).rstrip("/")

        pools.append({
            "name": name,
            "address": addr,
            "base_ca": base_ca,
            "dex": dex_label,
            "tvl": round(tvl, 0),
            "vol_1h": round(vol_1h, 0),
            "vol_24h": round(vol_24h, 0),
            "vol_tvl": vol_tvl,
            "fdv": round(fdv, 0) if fdv > 0 else None,
            "chg_1h": round(chg_1h, 2),
            "chg_24h": round(chg_24h, 2),
            "fee_pct": fee_pct,
            "fee_source": fee_source,
            "fee_1k_1h": fee_1k_1h,
            "fee_1k_24h": fee_1k_24h,
            "apr_1h": apr_1h,
            "apr_24h": apr_24h,
            "blend": blend,
            "pace": pace,
            "il_be_pct": il_be,
            "flags": flags,
            "preflight": preflight,
            "preflight_tone": preflight_tone,
            "fault_lp_url": f"{fault_base}/?ca={base_ca}&chain={chain_key}",
            "gt_url": f"https://www.geckoterminal.com/{network}/pools/{addr}",
            "ds_url": f"https://dexscreener.com/{network}/{addr}",
        })

    # Sort primarily by blend (known fees first), then by vol_tvl
    pools.sort(key=lambda p: (p["blend"] is not None, p["blend"] or 0.0, p["vol_tvl"]), reverse=True)
    return {
        "network": network,
        "count": len(pools),
        "pools": pools[:15],
    }


def evaluate_dlmm_pool(p: dict, bcfg: dict, now_ts: float | None = None) -> dict | None:
    """Apply Andreas's Nov 2026 dlmm-flip-terminal screening rules to one Meteora pool dict."""
    now_ts = now_ts or time.time()
    pc = p.get("pool_config") or {}
    bin_step = int(pc.get("bin_step") or 0)
    tvl = float(p.get("tvl") or 0.0)
    vol = p.get("volume") or {}
    fees = p.get("fees") or {}
    ftr = p.get("fee_tvl_ratio") or {}

    vol_1h = float(vol.get("1h") or 0.0)
    vol_24h = float(vol.get("24h") or 0.0)
    fee_1h = float(fees.get("1h") or 0.0)
    fee_24h = float(fees.get("24h") or 0.0)
    ftr_24h = float(ftr.get("24h") or 0.0)  # already in percentage (e.g. 9.9 = 9.9%)

    min_tvl = float(bcfg.get("dlmm_min_tvl_usd", 5000))
    min_vol = float(bcfg.get("dlmm_min_vol24h_usd", 50000))
    bs_min = int(bcfg.get("dlmm_bin_step_min", 20))
    bs_max = int(bcfg.get("dlmm_bin_step_max", 250))

    if tvl < min_tvl or vol_24h < min_vol:
        return None
    if bin_step < bs_min or bin_step > bs_max:
        return None

    tx = p.get("token_x") or {}
    ty = p.get("token_y") or {}
    other = ty if tx.get("address") == SOL_MINT else tx
    mcap = float(other.get("market_cap") or other.get("fdv") or 0.0)
    chg_1h = None
    for k in ("price_change_1h", "price_change_percentage_1h"):
        if other.get(k) is not None:
            chg_1h = float(other[k])
            break

    created_at = p.get("created_at")
    age_hours = None
    if isinstance(created_at, (int, float)) and created_at > 1_000_000_000:
        ts_s = created_at / 1000.0 if created_at > 10_000_000_000 else float(created_at)
        age_hours = round(max(0.0, (now_ts - ts_s) / 3600.0), 1)
    elif isinstance(created_at, str) and created_at:
        try:
            dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            age_hours = round(max(0.0, (now_ts - dt.timestamp()) / 3600.0), 1)
        except Exception:
            pass

    fee_1k_1h = round((fee_1h / tvl) * 1000.0, 2) if tvl > 0 else 0.0
    fee_1k_24h = round((fee_24h / tvl) * 1000.0, 2) if tvl > 0 else 0.0
    pace = round(fee_1h / (fee_24h / 24.0), 2) if fee_24h > 0 else 0.0
    vol_mcap = round(vol_24h / mcap, 2) if mcap > 0 else None
    il_be = il_breakeven_move_pct(fee_24h / tvl) if tvl > 0 else 0.0

    # Apply Nov 28, 2026 LOTO-proven dlmm-flip-terminal rules (139 ladders):
    # - Promoted gate: pool age >= 6h (32/33 LOTO)
    # - Proven gate  : 1h price change <= +5% (33/33 LOTO)
    # - Removed flag : vol/mcap 0.3-3x (failed LOTO 6/33 -> info only)
    # - Flag         : bin step > 100
    # - PICK         : passes all gates + bin_step <= 100 + fee APR 24h >= 1000%
    flags: list[str] = []
    status = "PASS"
    pump_wait = float(bcfg.get("dlmm_pump_1h_wait_pct", 5.0))
    bs_flag = int(bcfg.get("dlmm_bin_step_flag", 100))
    age_gate = float(bcfg.get("dlmm_pool_age_flag_hours", 6.0))

    if chg_1h is not None and chg_1h > pump_wait:
        status = "WAIT"
        flags.append(f"Pump 1h +{chg_1h:.1f}%")
    if age_hours is not None and age_hours < age_gate:
        status = "WAIT"
        flags.append(f"Age {age_hours:.1f}h < {age_gate:g}h")
    if bin_step > bs_flag:
        flags.append(f"bs {bin_step} > {bs_flag}")
    if status == "PASS" and flags:
        status = "FLAG"

    apr_24h_pct = round(ftr_24h * 365.0, 1)
    is_pick = (status == "PASS" and bin_step <= bs_flag and apr_24h_pct >= 1000.0)
    flip_ready = (is_pick and pace >= 0.8 and fee_1k_24h >= 20.0)

    addr = p.get("address", "")
    return {
        "name": p.get("name") or addr[:10],
        "address": addr,
        "bin_step": bin_step,
        "base_fee_pct": round(float(pc.get("base_fee_pct") or 0.0), 2),
        "tvl": round(tvl, 0),
        "vol_1h": round(vol_1h, 0),
        "vol_24h": round(vol_24h, 0),
        "fee_1h": round(fee_1h, 0),
        "fee_24h": round(fee_24h, 0),
        "fee_1k_1h": fee_1k_1h,
        "fee_1k_24h": fee_1k_24h,
        "fee_tvl_24h_pct": round(ftr_24h, 1),
        "apr_24h_pct": apr_24h_pct,
        "pace": pace,
        "mcap": round(mcap, 0) if mcap > 0 else None,
        "vol_mcap": vol_mcap,
        "chg_1h": round(chg_1h, 1) if chg_1h is not None else None,
        "age_hours": age_hours,
        "il_be_pct": il_be,
        "status": status,
        "is_pick": is_pick,
        "flip_ready": flip_ready,
        "flags": flags,
        "meteora_url": f"https://app.meteora.ag/dlmm/{addr}",
        "ds_url": f"https://dexscreener.com/solana/{addr}",
    }


def fetch_solana_dlmm(cfg: dict, wallet: str = "") -> dict:
    """Fetch top SOL-paired Meteora DLMM pools + optional open positions (0 Helius RPC)."""
    bcfg = _bcfg(cfg)
    base_url = bcfg.get("meteora_pools", "https://dlmm.datapi.meteora.ag/pools")
    min_tvl = int(bcfg.get("dlmm_min_tvl_usd", 5000))
    min_vol = int(bcfg.get("dlmm_min_vol24h_usd", 50000))

    q = urllib.parse.urlencode({
        "page": 1,
        "page_size": 50,
        "sort_by": "fee_tvl_ratio_24h:desc",
        "filter_by": f"tvl>={min_tvl} && volume_24h>={min_vol} && (token_x={SOL_MINT} || token_y={SOL_MINT})",
    })
    res = _http_get_json(f"{base_url}?{q}", timeout=12, retries=2)
    now_ts = time.time()
    pools: list[dict] = []
    for raw in res.get("data", []):
        if raw.get("is_blacklisted"):
            continue
        ev = evaluate_dlmm_pool(raw, bcfg, now_ts=now_ts)
        if ev:
            pools.append(ev)

    # Sort: PICK first, then PASS, then FLAG, then WAIT; within each by blended 1h/24h fee yield
    rank_order = {"PASS": 0, "FLAG": 1, "WAIT": 2}
    pools.sort(
        key=lambda x: (
            0 if x.get("is_pick") else 1,
            rank_order.get(x["status"], 3),
            -math.sqrt(max(0.0, x["fee_1k_1h"] * 24.0) * max(0.0, x["fee_1k_24h"])),
        ),
    )

    open_positions: list[dict] = []
    wallet = (wallet or "").strip()
    if wallet:
        try:
            port_url = bcfg.get("meteora_portfolio_open", "https://dlmm.datapi.meteora.ag/portfolio/open")
            pq = urllib.parse.urlencode({"user": wallet, "page": 1, "page_size": 30})
            pdata = _http_get_json(f"{port_url}?{pq}", timeout=10, retries=2)
            for pos in pdata.get("pools", []):
                open_positions.append({
                    "pool_name": pos.get("poolName") or pos.get("name") or (pos.get("poolAddress") or "")[:8],
                    "pool_address": pos.get("poolAddress") or pos.get("address") or "",
                    "pnl_usd": pos.get("pnlUsd") or pos.get("totalPnlUsd"),
                    "fees_usd": pos.get("unclaimedFeeUsd") or pos.get("totalFeeUsd"),
                    "value_usd": pos.get("totalValueUsd") or pos.get("liquidityUsd"),
                    "in_range": pos.get("inRange"),
                })
        except Exception:
            pass

    return {
        "count": len(pools),
        "pick_count": sum(1 for p in pools if p.get("is_pick")),
        "pass_count": sum(1 for p in pools if p["status"] == "PASS"),
        "flip_ready_count": sum(1 for p in pools if p["flip_ready"]),
        "pools": pools[:15],
        "wallet_configured": bool(wallet),
        "open_positions": open_positions,
    }


def _daily_rsi(closes: list[float], period: int = 14) -> float | None:
    if len(closes) < period + 2:
        return None
    gains, losses = [], []
    for i in range(-period, 0):
        diff = closes[i] - closes[i - 1]
        gains.append(max(0.0, diff))
        losses.append(max(0.0, -diff))
    avg_g = sum(gains) / period
    avg_l = sum(losses) / period
    if avg_l == 0:
        return 100.0
    rs = avg_g / avg_l
    return round(100.0 - (100.0 / (1.0 + rs)), 1)


def _volume_support_shelf(closes: list[float], volumes: list[float] | None, ref_px: float) -> float | None:
    """Find strongest High-Volume Node (HVN) below current price from last 180d OHLCV."""
    if not closes or not volumes or len(closes) != len(volumes) or len(closes) < 30:
        return None
    tail_c = closes[-180:]
    tail_v = volumes[-180:]
    lo, hi = min(tail_c), max(tail_c)
    if hi <= lo:
        return None
    bins = 24
    step = (hi - lo) / bins
    buckets = [0.0] * bins
    for c, v in zip(tail_c, tail_v):
        idx = min(bins - 1, max(0, int((c - lo) / step)))
        buckets[idx] += float(v) * float(c)
    best_idx = None
    best_val = -1.0
    for i, val in enumerate(buckets):
        mid = lo + (i + 0.5) * step
        if mid <= ref_px * 0.99 and val > best_val:
            best_val = val
            best_idx = i
    if best_idx is None:
        return None
    return round(lo + (best_idx + 0.5) * step, 2 if ref_px >= 1 else 4)


def _compute_dca_price_zones(
    px: float,
    *,
    sma20: float | None,
    sma50: float | None,
    sma200: float | None,
    swing_90d: float,
    swing_180d: float,
    hvn_below: float | None,
    guard_usd: float | None = None,
) -> dict:
    """Compute actionable Chart-First DCA Price Zones (Zone #1 Pullback, Zone #2 Deep Value, Reclaim, Risk)."""
    dec = 2 if px >= 1 else 4

    def _r(v: float) -> float:
        return round(v, dec)

    def _dist(v: float) -> float:
        return round(((v / px) - 1.0) * 100.0, 1) if px > 0 else 0.0

    # Collect structural support candidates below or near current price
    candidates: list[tuple[float, str]] = []
    if hvn_below and hvn_below < px * 0.99:
        candidates.append((hvn_below, "High-Volume Node 180H"))
    if sma20 and sma20 < px * 0.99:
        candidates.append((sma20, "20DMA Support"))
    if sma50 and sma50 < px * 0.99:
        candidates.append((sma50, "50DMA Support"))
    if sma200 and sma200 < px * 0.99:
        candidates.append((sma200, "200DMA Support"))
    if sma200 and sma200 * 0.80 < px * 0.99:
        candidates.append((sma200 * 0.80, "Mayer 0.80 Value"))
    if swing_90d < px * 0.995:
        candidates.append((swing_90d, "90d Swing Low"))
    if swing_180d < swing_90d * 0.97:
        candidates.append((swing_180d, "180d Structural Low"))

    # Zone #1: Ideal Pullback / Entry (-3% to -10% below current, anchored to closest shelf)
    z1_candidates = [c for c in candidates if px * 0.86 <= c[0] <= px * 0.98]
    if z1_candidates:
        z1_candidates.sort(key=lambda x: abs(x[0] - px * 0.94))
        mid1, lbl1 = z1_candidates[0]
        z1_lo, z1_hi = _r(mid1 * 0.975), _r(min(px * 0.99, mid1 * 1.025))
    else:
        z1_lo, z1_hi = _r(px * 0.91), _r(px * 0.96)
        lbl1 = "Pullback -4% s/d -9%"

    # Zone #2: Deep Value / Limit Ladder Floor (deeper structural floor)
    z2_candidates = [c for c in candidates if c[0] < z1_lo * 0.97]
    if z2_candidates:
        z2_candidates.sort(key=lambda x: x[0], reverse=True)
        mid2, lbl2 = z2_candidates[0]
        z2_lo, z2_hi = _r(mid2 * 0.96), _r(min(z1_lo * 0.985, mid2 * 1.03))
    else:
        z2_lo, z2_hi = _r(min(swing_90d, px * 0.80)), _r(min(z1_lo * 0.97, px * 0.87))
        lbl2 = "Deep Value Floor"

    reclaim = _r(sma20) if (sma20 and sma20 > px) else (_r(sma50) if (sma50 and sma50 > px) else _r(px * 1.08))
    reclaim_lbl = "Reclaim 20DMA" if (sma20 and sma20 > px) else ("Reclaim 50DMA" if (sma50 and sma50 > px) else "Breakout +8%")

    risk_val = _r(guard_usd) if guard_usd else _r(swing_90d)
    risk_lbl = f"Hard Guard ${guard_usd:g}" if guard_usd else "90d Swing Low"

    return {
        "dca_zone_1": {"low": z1_lo, "high": z1_hi, "dist_pct": _dist((z1_lo + z1_hi) / 2.0), "label": lbl1},
        "dca_zone_2": {"low": z2_lo, "high": z2_hi, "dist_pct": _dist((z2_lo + z2_hi) / 2.0), "label": lbl2},
        "reclaim_level": {"price": reclaim, "dist_pct": _dist(reclaim), "label": reclaim_lbl},
        "risk_line": {"price": risk_val, "dist_pct": _dist(risk_val), "label": risk_lbl},
    }


def _analyze_series_deep(
    closes: list[float],
    lows: list[float] | None = None,
    volumes: list[float] | None = None,
    dates: list[str] | None = None,
    *,
    guard_usd: float | None = None,
) -> dict:
    """Compute chart-ready 90d series + structural cycle + DCA price zones."""
    if not closes:
        return {}
    px = closes[-1]
    ath = max(closes)
    dd_pct = round(max(0.0, (1.0 - px / ath) * 100.0), 1) if ath > 0 else 0.0
    sma20 = sum(closes[-20:]) / 20.0 if len(closes) >= 20 else None
    sma50 = sum(closes[-50:]) / 50.0 if len(closes) >= 50 else None
    sma200 = sum(closes[-200:]) / 200.0 if len(closes) >= 200 else None
    wma200 = sum(closes[-1400:]) / 1400.0 if len(closes) >= 1400 else (sum(closes) / len(closes) if len(closes) >= 365 else None)
    mayer = round(px / sma200, 2) if (sma200 and sma200 > 0) else None
    vol20 = realized_vol_ann(closes, 20)
    vol60 = realized_vol_ann(closes, 60)
    vol_comp = round(vol20 / vol60, 2) if (vol20 and vol60 and vol60 > 0) else None
    rsi14 = _daily_rsi(closes, 14)
    chg_7d = round(((px / closes[-8]) - 1.0) * 100.0, 1) if len(closes) >= 8 and closes[-8] > 0 else None
    chg_30d = round(((px / closes[-31]) - 1.0) * 100.0, 1) if len(closes) >= 31 and closes[-31] > 0 else None

    low_src = lows if (lows and len(lows) >= 90) else closes
    swing_90d = min(low_src[-90:]) if len(low_src) >= 30 else min(low_src)
    swing_180d = min(low_src[-180:]) if len(low_src) >= 90 else swing_90d
    high_90d = max(closes[-90:]) if len(closes) >= 30 else max(closes)
    range_90d_pos = round(((px - swing_90d) / max(1e-9, high_90d - swing_90d)) * 100.0, 1)
    dist_20dma = round(((px / sma20) - 1.0) * 100.0, 1) if (sma20 and sma20 > 0) else None

    hvn = _volume_support_shelf(closes, volumes, px)
    zones = _compute_dca_price_zones(
        px,
        sma20=sma20,
        sma50=sma50,
        sma200=sma200,
        swing_90d=swing_90d,
        swing_180d=swing_180d,
        hvn_below=hvn,
        guard_usd=guard_usd,
    )

    chart_90d = [round(v, 2 if px >= 1 else 4) for v in closes[-90:]]
    chart_90d_dates = list(dates[-90:]) if (dates and len(dates) >= len(chart_90d)) else []

    return {
        "price": round(px, 2 if px >= 1 else 4),
        "ath": round(ath, 2 if ath >= 1 else 4),
        "drawdown_pct": dd_pct,
        "sma20": round(sma20, 2) if sma20 else None,
        "sma50": round(sma50, 2) if sma50 else None,
        "above_20dma": (px >= sma20) if sma20 else None,
        "dist_20dma_pct": dist_20dma,
        "sma200": round(sma200, 2) if sma200 else None,
        "wma200": round(wma200, 2) if wma200 else None,
        "mayer": mayer,
        "vol_20d": vol20,
        "vol_60d": vol60,
        "vol_compression": vol_comp,
        "rsi14": rsi14,
        "change_7d": chg_7d,
        "change_30d": chg_30d,
        "swing_low_90d": round(swing_90d, 2),
        "high_90d": round(high_90d, 2),
        "range_90d_pos_pct": max(0.0, min(100.0, range_90d_pos)),
        "hvn_below": hvn,
        "chart_90d": chart_90d,
        "chart_90d_dates": chart_90d_dates,
        **zones,
    }


def _realized_beta(asset_closes: list[float], btc_closes: list[float], window: int = 60) -> float | None:
    """Compute trailing realized Beta of asset daily log returns vs BTC."""
    n = min(len(asset_closes), len(btc_closes), window + 1)
    if n < 20:
        return None
    a = asset_closes[-n:]
    b = btc_closes[-n:]
    ra = [math.log(a[i] / a[i - 1]) for i in range(1, n) if a[i] > 0 and a[i - 1] > 0]
    rb = [math.log(b[i] / b[i - 1]) for i in range(1, n) if b[i] > 0 and b[i - 1] > 0]
    m = min(len(ra), len(rb))
    if m < 15:
        return None
    ra, rb = ra[-m:], rb[-m:]
    ma, mb = sum(ra) / m, sum(rb) / m
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    var_b = sum((y - mb) ** 2 for y in rb)
    if var_b <= 1e-12:
        return None
    return round(max(0.1, min(3.0, cov / var_b)), 2)


def fetch_three_coin_deep(cfg: dict) -> dict:
    """Fetch long daily OHLCV for BTC, HYPE, SOL, ETH (for beta) + HL Holders Revenue."""
    sources = cfg.get("sources", {})
    klines_url = sources.get("binance_vision_klines", "https://data-api.binance.vision/api/v3/klines")
    hl_url = sources.get("hyperliquid", "https://api.hyperliquid.xyz/info")
    hl_rev_url = sources.get("defillama_hl_revenue", "https://api.llama.fi/summary/fees/hyperliquid?dataType=dailyHoldersRevenue")
    hype_guard = float(cfg["dca"]["hype_invalidation_close"])

    def _binance_long(pair: str) -> tuple[dict, list[float]]:
        rows = _http_get_json(f"{klines_url}?symbol={pair}&interval=1d&limit=1000", timeout=12)
        closes = [float(r[4]) for r in rows if len(r) > 5]
        lows = [float(r[3]) for r in rows if len(r) > 5]
        vols = [float(r[5]) for r in rows if len(r) > 5]
        dts = [datetime.fromtimestamp(int(r[0]) / 1000, tz=timezone.utc).strftime("%d %b") for r in rows if len(r) > 5]
        return _analyze_series_deep(closes, lows, vols, dts), closes

    def _hype_long() -> tuple[dict, list[float]]:
        now_ms = int(time.time() * 1000)
        start_ms = now_ms - 800 * 86400 * 1000
        candles = _http_post_json(
            hl_url,
            {"type": "candleSnapshot", "req": {"coin": "HYPE", "interval": "1d", "startTime": start_ms, "endTime": now_ms}},
            timeout=12,
        )
        closes = [float(c["c"]) for c in candles if "c" in c]
        lows = [float(c["l"]) for c in candles if "l" in c]
        vols = [float(c.get("v") or 0.0) for c in candles if "c" in c]
        dts = [datetime.fromtimestamp(int(c["t"]) / 1000, tz=timezone.utc).strftime("%d %b") for c in candles if "c" in c]
        return _analyze_series_deep(closes, lows, vols, dts, guard_usd=hype_guard), closes

    def _hl_holders_rev() -> float | None:
        d = _http_get_json(hl_rev_url, timeout=10)
        t30 = d.get("total30d")
        if t30 is not None:
            return round(float(t30) * 12.0, 0)
        chart = d.get("totalDataChart") or []
        if len(chart) >= 30:
            s30 = sum(float(x[1]) for x in chart[-30:])
            return round(s30 * 12.0, 0)
        return None

    out: dict[str, dict] = {}
    closes_map: dict[str, list[float]] = {}
    hl_rev_ann = None
    with ThreadPoolExecutor(max_workers=5) as ex:
        f_btc = ex.submit(_binance_long, "BTCUSDT")
        f_eth = ex.submit(_binance_long, "ETHUSDT")
        f_sol = ex.submit(_binance_long, "SOLUSDT")
        f_hype = ex.submit(_hype_long)
        f_rev = ex.submit(_hl_holders_rev)
        for sym, fut in (("BTC", f_btc), ("ETH", f_eth), ("SOL", f_sol), ("HYPE", f_hype)):
            try:
                info, cls_series = fut.result()
                out[sym] = info
                closes_map[sym] = cls_series
            except Exception:
                out[sym] = {}
        try:
            hl_rev_ann = f_rev.result()
        except Exception:
            hl_rev_ann = None

    if "HYPE" in out and hl_rev_ann:
        out["HYPE"]["holders_rev_ann_usd"] = hl_rev_ann

    # Attach 60d realized betas vs BTC
    btc_cls = closes_map.get("BTC") or []
    betas = {"BTC": 1.0}
    for sym, fallback in (("ETH", 1.15), ("HYPE", 1.10), ("SOL", 1.35)):
        b = _realized_beta(closes_map.get(sym) or [], btc_cls, 60)
        betas[sym] = b if b is not None else fallback
    out["_betas"] = betas
    return out


def fetch_nvda_deep(cfg: dict) -> dict:
    """Fetch dedicated NVDA equity analysis (TradingView guaranteed primary + optional Yahoo 1y OHLCV)."""
    bcfg = _bcfg(cfg)
    yahoo_url = bcfg.get("yahoo_nvda", "https://query1.finance.yahoo.com/v8/finance/chart/NVDA?range=1y&interval=1d")
    tv_url = bcfg.get("tradingview_scanner", "https://scanner.tradingview.com/america/scan")

    # 1. Optional Yahoo 1y daily OHLCV (query2 then query1) for 90d SVG chart & volume profile
    deep: dict = {}
    for yurl in (yahoo_url.replace("query1.", "query2."), yahoo_url):
        try:
            ydata = _http_get_json(yurl, timeout=8, retries=1)
            res0 = ydata["chart"]["result"][0]
            ts_list = res0.get("timestamp") or []
            q0 = res0["indicators"]["quote"][0]
            closes, lows, vols, dts = [], [], [], []
            for t, c, lo, v in zip(ts_list, q0.get("close") or [], q0.get("low") or [], q0.get("volume") or []):
                if c is None:
                    continue
                closes.append(float(c))
                lows.append(float(lo) if lo is not None else float(c))
                vols.append(float(v) if v is not None else 0.0)
                dts.append(datetime.fromtimestamp(int(t), tz=timezone.utc).strftime("%d %b"))
            if len(closes) >= 20:
                deep = _analyze_series_deep(closes, lows, vols, dts)
                deep["date"] = datetime.fromtimestamp(int(ts_list[-1]), tz=timezone.utc).strftime("%Y-%m-%d")
                deep["change_24h"] = round(((closes[-1] / closes[-2]) - 1.0) * 100.0, 2)
                deep["vol_7d"] = realized_vol_ann(closes, 7)
                break
        except Exception:
            continue

    # 2. Guaranteed primary fundamentals + MAs + earnings from TradingView Scanner (0 rate limits)
    tv = _http_post_json(tv_url, {
        "symbols": {"tickers": ["NASDAQ:NVDA"]},
        "columns": [
            "close", "change", "Perf.W", "Perf.1M", "SMA20", "SMA50", "SMA200",
            "price_earnings_ttm", "price_52_week_high", "price_52_week_low",
            "market_cap_basic", "earnings_release_next_date",
            "earnings_per_share_forecast_next_fq", "RSI",
        ],
    }, timeout=10)
    cols = ((tv.get("data") or [{}])[0].get("d")) or []
    if len(cols) >= 14:
        tv_close, tv_chg, pw, p1m, s20, s50, s200, pe, h52, l52, mcap, earn_ts, eps_f, tv_rsi = cols[:14]
        px = round(float(tv_close), 2) if tv_close else deep.get("price")
        deep["symbol"] = "NVDA"
        deep["name"] = "NVIDIA Corp."
        deep.setdefault("date", today_utc().isoformat())
        deep["price"] = px
        if tv_chg is not None:
            deep["change_24h"] = round(float(tv_chg), 2)
        if pw is not None:
            deep["change_7d"] = round(float(pw), 2)
        if p1m is not None:
            deep["change_30d"] = round(float(p1m), 2)
        if s20 and not deep.get("sma20"):
            deep["sma20"] = round(float(s20), 2)
        if s50 and not deep.get("sma50"):
            deep["sma50"] = round(float(s50), 2)
        if s200 and not deep.get("sma200"):
            deep["sma200"] = round(float(s200), 2)
        deep["pe_ttm"] = round(float(pe), 1) if pe else None
        deep["high_52w"] = round(float(h52), 2) if h52 else None
        deep["low_52w"] = round(float(l52), 2) if l52 else None
        if h52 and px:
            deep["drawdown_52w_pct"] = round(max(0.0, (1.0 - px / float(h52)) * 100.0), 1)
            deep.setdefault("drawdown_pct", deep["drawdown_52w_pct"])
        deep["market_cap"] = float(mcap) if mcap else None
        deep["eps_fcst"] = f"${float(eps_f):.2f}" if eps_f is not None else "–"
        if tv_rsi is not None:
            deep["rsi14"] = round(float(tv_rsi), 1)
        if earn_ts:
            dt_e = datetime.fromtimestamp(float(earn_ts), tz=timezone.utc)
            ny = dt_e.astimezone(ZoneInfo("America/New_York"))
            deep["next_earnings_label"] = f"{ny.strftime('%d %b %Y')} · {'BMO' if ny.hour < 12 else 'AMC'}"
            deep["earnings_days_away"] = round((dt_e - datetime.now(timezone.utc)).total_seconds() / 86400.0, 1)

        # If Yahoo OHLCV was rate-limited, still compute exact DCA Price Zones from TV MAs & 52W low
        if px and not deep.get("dca_zone_1"):
            sw90 = float(l52) if (l52 and float(l52) < px) else px * 0.85
            zones = _compute_dca_price_zones(
                px,
                sma20=deep.get("sma20"),
                sma50=deep.get("sma50"),
                sma200=deep.get("sma200"),
                swing_90d=sw90,
                swing_180d=sw90,
                hvn_below=None,
            )
            deep.update(zones)
            deep.setdefault("swing_low_90d", round(sw90, 2))
            deep.setdefault("high_90d", deep.get("high_52w") or round(px * 1.15, 2))
            deep.setdefault("chart_90d", [])
    return deep


def fetch_all_news(cfg: dict) -> dict:
    """Fetch live Google News RSS headlines + sentiment for BTC, HYPE, SOL, and NVDA."""
    from cryptomonitor.briefing_macro import fetch_asset_news
    out: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {sym: ex.submit(fetch_asset_news, sym, cfg, 3) for sym in ("BTC", "HYPE", "SOL", "NVDA")}
        for sym, fut in futs.items():
            try:
                out[sym] = fut.result()
            except Exception as exc:
                out[sym] = {"symbol": sym, "sentiment_label": "UNAVAILABLE", "sentiment_tone": "neutral", "items": [], "error": str(exc)}
    return out


def read_core_btc_hype(conn: sqlite3.Connection, cfg: dict) -> dict:
    """Read locked v2/v3/v4 BTC & HYPE DCA/Cycle/Reversal signals directly from monitor.db."""
    btc_prices = load_prices(conn, "BTC")
    anchor = date.fromisoformat(cfg["window"]["backtest_start"])
    today_d = today_utc()
    days_since = (today_d - anchor).days
    rem = (14 - (days_since % 14)) % 14
    next_dca_day = today_d + timedelta(days=rem)

    if len(btc_prices) < 40:
        return {
            "available": False,
            "reason": "monitor.db belum terisi — estimasi sinyal & zona chart dihitung live dari Binance/Hyperliquid.",
            "next_dca_date": next_dca_day.isoformat(),
            "next_dca_days_away": rem,
            "hype_guard_usd": cfg["dca"]["hype_invalidation_close"],
        }

    from cryptomonitor.backtest import _fx_rate
    from cryptomonitor.engine import build_cycle_bundle, build_reversal_bundle
    from cryptomonitor.lib import load_fx, load_etf, load_fear_greed, load_funding_daily
    from cryptomonitor.signals import build_features, score_v2, tranche_idr

    fx = load_fx(conn)
    fx_stamps = sorted(fx)
    fear = load_fear_greed(conn)
    etf = load_etf(conn)

    live: dict[str, dict] = {}
    for asset in ("BTC", "HYPE"):
        prices = load_prices(conn, asset)
        if not prices:
            continue
        feats = build_features(asset, prices, load_funding_daily(conn, asset), fear, etf, cfg)
        if not feats:
            continue
        feat = feats[-1]
        v2 = score_v2(feat, cfg)
        live[asset] = {
            "feat": feat,
            "v2": v2,
            "tranche_idr": tranche_idr(asset, v2, cfg),
        }

    cycle = build_cycle_bundle(conn, cfg)
    reversal = build_reversal_bundle(conn, cfg, cycle, live, fx, fx_stamps)

    summary: dict[str, dict] = {}
    for asset in ("BTC", "HYPE"):
        if asset not in live:
            continue
        lv = live[asset]
        feat = lv["feat"]
        v2 = lv["v2"]
        cyc = cycle.get(asset, {})
        rev = reversal.get(asset, {})
        plan = rev.get("plan")
        zones = rev.get("zones") or []
        top_zone = zones[0] if zones else None
        rp = rev.get("point")
        summary[asset] = {
            "date": feat.day.isoformat(),
            "close": round(feat.close, 2),
            "ath": round(feat.ath, 2),
            "drawdown_pct": round(feat.drawdown * 100.0, 1),
            "v2_score": v2.score,
            "v2_mult": v2.mult,
            "v2_reasons": list(v2.reasons),
            "invalidated": bool(v2.invalidated),
            "etf_capitulation": bool(v2.etf_capitulation),
            "cycle_zone": cyc.get("zone", "–"),
            "heat_score": cyc["heat"].score if cyc.get("heat") else None,
            "value_score": cyc["value"].score if cyc.get("value") else None,
            "mvrv": round(cyc["point"].mvrv, 2) if cyc.get("point") and cyc["point"].mvrv else None,
            "mayer": round(cyc["point"].mayer, 2) if cyc.get("point") and cyc["point"].mayer else None,
            "rev_phase": rev["score"].phase if rev.get("score") else "–",
            "rev_label": rev["score"].label if rev.get("score") else "–",
            "vol_ratio": round(rp.vol_ratio, 2) if rp and rp.vol_ratio else None,
            "top_zone": {
                "low": round(top_zone.low, 2),
                "high": round(top_zone.high, 2),
                "strength": top_zone.strength,
                "labels": list(top_zone.labels)[:3],
            } if top_zone else None,
            "market_pct": round(plan.market_pct * 100) if plan else None,
        }

    return {
        "available": True,
        "assets": summary,
        "fx_rate": _fx_rate(today_d, fx, fx_stamps) if fx_stamps else None,
        "next_dca_date": next_dca_day.isoformat(),
        "next_dca_days_away": rem,
        "hype_guard_usd": cfg["dca"]["hype_invalidation_close"],
    }


def _merge_holdings(
    core: dict,
    deep: dict,
    regime: dict | None,
    chains: list[dict] | None,
    etf: dict | None,
    news: dict | None,
    cfg: dict,
) -> dict:
    """Combine locked monitor.db v2/v3/v4 + live 90d chart/DCA zones + news sentiment for BTC, HYPE, SOL."""
    reg_map = {a["symbol"]: a for a in ((regime or {}).get("assets") or [])}
    chain_map = {c["key"]: c for c in (chains or [])}
    core_assets = (core.get("assets") or {}) if core.get("available") else {}
    hype_guard = float(cfg["dca"]["hype_invalidation_close"])

    sol_dex_7d = (chain_map.get("solana") or {}).get("dex_change_7d")
    sol_dex_txt = (
        f"Aktivitas DEX Solana ({sol_dex_7d:+.1f}% 7H) menjadi pendorong fee Meteora DLMM"
        if isinstance(sol_dex_7d, (int, float))
        else "Pantau volume DEX Solana sebagai pendorong fee Meteora DLMM"
    )
    coin_catalysts_default = {
        "BTC": [
            "Event USD Red (Forex Factory) minggu ini = driver utama arah yield & arus ETF",
            "Pantau reclaim 20DMA & kompresi vol 20/60H < 0.75× sebagai sinyal lantai",
        ],
        "HYPE": [
            "Elysium L2 (chain 99901, gas HYPE) aktif mendorong utilitas & volume DEX",
            f"Revenue holder Hyperliquid >$1B/thn (buyback Assistance Fund) vs batas guard ${hype_guard:,.0f}",
        ],
        "SOL": [
            sol_dex_txt,
            "Perhatikan funding negatif & 90d swing low sebagai area limit ladder spot",
        ],
    }

    holdings: dict[str, dict] = {}
    for sym in ("BTC", "HYPE", "SOL"):
        d = dict(deep.get(sym) or {})
        r = reg_map.get(sym) or {}
        c = core_assets.get(sym) or {}

        px = r.get("price") or d.get("price") or c.get("close") or 0.0
        ath = c.get("ath") or d.get("ath") or px
        dd = c.get("drawdown_pct") if c.get("drawdown_pct") is not None else d.get("drawdown_pct")
        if dd is None and ath and px:
            dd = round(max(0.0, (1.0 - px / ath) * 100.0), 1)

        item = {
            "symbol": sym,
            "source": "LOCKED DB (v2/v3/v4)" if sym in core_assets else "LIVE CHART",
            "price": round(px, 2 if px >= 1 else 4),
            "ath": round(ath, 2 if ath >= 1 else 4) if ath else None,
            "drawdown_pct": dd,
            "change_24h": r.get("change_24h"),
            "change_7d": r.get("change_7d") if r.get("change_7d") is not None else d.get("change_7d"),
            "change_30d": d.get("change_30d"),
            "vol_7d": r.get("vol_7d"),
            "vol_20d": d.get("vol_20d") or r.get("vol_20d"),
            "vol_60d": d.get("vol_60d") or r.get("vol_60d"),
            "vol_compression": c.get("vol_ratio") or d.get("vol_compression") or r.get("vol_compression"),
            "funding_apr": r.get("funding_apr"),
            "oi_usd": r.get("oi_usd"),
            "rs_btc_7d": r.get("rs_btc_7d"),
            "sma20": d.get("sma20"),
            "sma50": d.get("sma50"),
            "above_20dma": d.get("above_20dma"),
            "dist_20dma_pct": d.get("dist_20dma_pct"),
            "sma200": d.get("sma200"),
            "wma200": d.get("wma200"),
            "mayer": c.get("mayer") if c.get("mayer") is not None else d.get("mayer"),
            "rsi14": d.get("rsi14"),
            "swing_low_90d": d.get("swing_low_90d"),
            "high_90d": d.get("high_90d"),
            "range_90d_pos_pct": d.get("range_90d_pos_pct"),
            "hvn_below": d.get("hvn_below"),
            "chart_90d": d.get("chart_90d") or [],
            "chart_90d_dates": d.get("chart_90d_dates") or [],
            "dca_zone_1": d.get("dca_zone_1"),
            "dca_zone_2": d.get("dca_zone_2"),
            "reclaim_level": d.get("reclaim_level"),
            "risk_line": d.get("risk_line"),
            "lp_stance": r.get("lp_stance"),
            "lp_tone": r.get("lp_tone"),
            "news": (news or {}).get(sym) or {"sentiment_label": "–", "sentiment_tone": "neutral", "items": []},
            "catalysts": coin_catalysts_default.get(sym, []),
        }

        if sym in ("BTC", "HYPE"):
            if sym in core_assets:
                item.update({
                    "v2_score": c["v2_score"],
                    "v2_mult": c["v2_mult"],
                    "invalidated": c["invalidated"],
                    "etf_capitulation": c.get("etf_capitulation", False),
                    "cycle_zone": c["cycle_zone"],
                    "heat_score": c["heat_score"],
                    "value_score": c["value_score"],
                    "mvrv": c["mvrv"],
                    "rev_label": c["rev_label"],
                    "top_zone": c["top_zone"],
                    "market_pct": c["market_pct"],
                })
            else:
                dd_frac = (dd or 0.0) / 100.0
                pts = 3 if dd_frac >= 0.50 else (2 if dd_frac >= 0.25 else 0)
                if pts >= 2 and (r.get("funding_apr") or 0) < 0:
                    pts += 1
                inv = (sym == "HYPE" and px > 0 and px < hype_guard)
                mult = 0.0 if inv else (2.0 if pts >= 3 else (1.5 if pts >= 2 else 1.0))
                etf_t5 = (etf or {}).get("trailing_5d_m")
                item.update({
                    "v2_score": pts,
                    "v2_mult": mult,
                    "invalidated": inv,
                    "etf_capitulation": bool(sym == "BTC" and etf_t5 is not None and etf_t5 <= -1000),
                    "cycle_zone": "AKUMULASI DALAM" if dd_frac >= 0.50 else ("AKUMULASI" if dd_frac >= 0.25 else "NETRAL"),
                    "heat_score": 0 if dd_frac >= 0.25 else None,
                    "value_score": None,
                    "mvrv": None,
                    "rev_label": "VALUE DALAM — GEJOLAK" if (dd_frac >= 0.50 and (item["vol_compression"] or 1.0) >= 0.75) else ("BASE-BUILDING" if (dd_frac >= 0.25 and (item["vol_compression"] or 1.0) < 0.75) else "KOREKSI / NETRAL"),
                    "market_pct": 40 if dd_frac >= 0.50 else 50,
                })
            if sym == "HYPE":
                item["guard_usd"] = hype_guard
                item["guard_dist_pct"] = round(((px / hype_guard) - 1.0) * 100.0, 1) if px > 0 else None
                item["holders_rev_ann_usd"] = d.get("holders_rev_ann_usd")
                item["elysium_vol_tvl"] = (chain_map.get("elysium") or {}).get("vol_tvl")
        else:
            sol_c = chain_map.get("solana") or {}
            item["solana_tvl"] = sol_c.get("tvl")
            item["solana_dex_7d_chg"] = sol_c.get("vol_chg_7d")
            item["solana_fees_24h"] = sol_c.get("fees_24h")
            dd_frac = (dd or 0.0) / 100.0
            item["cycle_zone"] = "AKUMULASI DALAM" if dd_frac >= 0.50 else ("AKUMULASI" if dd_frac >= 0.25 else "NETRAL")
            item["rev_label"] = (
                "BASE-BUILDING" if (dd_frac >= 0.25 and (item["vol_compression"] or 1.0) < 0.75)
                else ("REVERSAL AWAL" if (dd_frac >= 0.25 and item["above_20dma"]) else "KOREKSI — GEJOLAK")
            )

        holdings[sym] = item
    return holdings


def read_local_mac_bridges(settings: dict) -> dict:
    """Backward-compatible wrapper around terminal_bridge.read_all_terminals."""
    from cryptomonitor.terminal_bridge import read_all_terminals
    return read_all_terminals(settings)


# ---------------------------------------------------------------------------
# Aggregator & Cache Orchestration (6-Hour Default Cadence)
# ---------------------------------------------------------------------------

def _run_cached(
    conn: sqlite3.Connection,
    section: str,
    ttl_sec: int,
    force: bool,
    fn,
) -> dict:
    cached = _cache_get(conn, section)
    now = int(time.time())
    if cached and not force and (now - cached["updated_at"]) < ttl_sec:
        return cached
    try:
        data = fn()
        _cache_set(conn, section, data, ok=True, error="")
        return {"updated_at": now, "ok": True, "error": "", "data": data}
    except Exception as exc:
        err = f"{type(exc).__name__}: {exc}"
        if cached:
            return {**cached, "stale": True, "error": err}
        return {"updated_at": 0, "ok": False, "error": err, "data": None}


_CACHE_WRITE = threading.Lock()
_LAST_TERMINALS: dict[str, dict] = {}


def _gaps(name: str, data) -> list[str]:
    """Bagian yang ditarik tapi ada isinya yang bolong, misalnya satu koin gagal dari empat."""
    if name == "holdings_deep":
        return [k for k in ("BTC", "ETH", "SOL", "HYPE") if not (data.get(k) or {}).get("dca_zone_1")]
    if name == "news":
        return [k for k, v in data.items() if v.get("error")]
    if name == "nvda":
        return [] if data.get("price") else ["harga"]
    if name == "ihsg":
        return [] if (data.get("ihsg") or {}).get("price") else ["harga"]
    return []


def _with_db(db_path: Path, fn):
    conn = connect(db_path)
    try:
        return fn(conn)
    finally:
        conn.close()


def build_briefing_snapshot(
    db_path: Path,
    cfg: dict,
    *,
    force_fast: bool = False,
    force_slow: bool = False,
    budget: float = 25.0,
    cached_only: bool = False,
) -> dict:
    """Assemble the complete live JSON snapshot (6-hour refresh cadence by default).

    Nggak pernah nunggu lebih lama dari `budget` detik. Bagian yang belum selesai pakai cache lama kalau ada,
    namanya masuk `pending`, dan hasilnya tetap masuk cache begitu selesai. `cached_only` nggak narik apa pun.
    """
    from cryptomonitor import desk_jobs
    from cryptomonitor.briefing_alerts import evaluate_alert_triggers
    from cryptomonitor.briefing_conclusions import synthesize_conclusions
    from cryptomonitor.terminal_bridge import read_all_terminals

    problems: dict[str, str] = {}

    def guard(name, fn, default):
        """Satu perhitungan yang error nggak boleh ngosongin seluruh halaman."""
        try:
            return fn()
        except Exception as exc:
            problems[name] = f"{type(exc).__name__}: {exc}"
            print(f"[briefing] {name}: {problems[name]}", file=sys.stderr, flush=True)
            return default

    conn = connect(db_path)
    try:
        init_briefing_db(conn)
        settings = get_settings(conn, cfg)
        bcfg = _bcfg(cfg)
        fast_ttl = int(bcfg.get("fast_refresh_sec", 21600))
        slow_ttl = int(bcfg.get("slow_refresh_sec", 21600))
        tz_offset = int(settings.get("tz_offset_hours", 7) or 7)
        tz_label = settings.get("tz_label", "WIB") or "WIB"
        dlmm_wallet = settings.get("dlmm_wallet", "")
        custom_tickers = [t.strip() for t in (settings.get("earnings_tickers") or "").split(",") if t.strip()]

        now_utc = datetime.now(timezone.utc)
        now_local = now_utc.astimezone(_tz(tz_offset))

        from cryptomonitor.airdrop_radar import fetch_airdrop_radar
        from cryptomonitor.bottom_outlier import evaluate_bottom_outlier
        from cryptomonitor.briefing_ihsg import fetch_ihsg_desk
        from cryptomonitor.desk_framework import (
            compute_priced_in_meter,
            evaluate_volatility_triage,
            fetch_bond_regime,
        )
        from cryptomonitor.venue_safety import fetch_venue_safety

        jobs = {
            "macro": (slow_ttl, force_slow, lambda: fetch_macro_calendar(cfg, tz_offset, tz_label)),
            "earnings": (slow_ttl, force_slow, lambda: fetch_earnings(cfg, custom_tickers or None, tz_offset)),
            "etf": (slow_ttl, force_slow, lambda: _with_db(db_path, lambda c: fetch_btc_etf_flows(c, cfg))),
            "regime": (fast_ttl, force_fast, lambda: fetch_market_regime(cfg)),
            "bond_regime": (fast_ttl, force_fast, fetch_bond_regime),
            "venue_safety": (fast_ttl, force_fast, fetch_venue_safety),
            "airdrop_radar": (slow_ttl, force_slow, fetch_airdrop_radar),
            "holdings_deep": (slow_ttl, force_slow, lambda: fetch_three_coin_deep(cfg)),
            "nvda": (slow_ttl, force_slow, lambda: fetch_nvda_deep(cfg)),
            "ihsg": (slow_ttl, force_slow, fetch_ihsg_desk),
            "news": (slow_ttl, force_slow, lambda: fetch_all_news(cfg)),
            "chains": (slow_ttl, force_slow, lambda: fetch_chain_pulse(cfg)),
            "pools_rh": (fast_ttl, force_fast, lambda: fetch_evm_pools(cfg, network="robinhood", chain_key="rh")),
            "pools_elysium": (fast_ttl, force_fast, lambda: fetch_evm_pools(cfg, network="elysium", chain_key="elysium")),
            "pools_solana": (fast_ttl, force_fast, lambda: fetch_solana_dlmm(cfg, wallet=dlmm_wallet)),
        }

        sections: dict[str, dict] = {}
        waiting: dict[str, tuple] = {}
        now_s = int(time.time())

        def fetch_and_store(name, fn):
            data = fn()
            gaps = _gaps(name, data)
            old = (waiting.get(name) or (None,))[0]
            if gaps and old:
                # Yang bolong ditambal dari tarikan sebelumnya, yang baru tetap dipakai.
                if gaps == ["harga"]:
                    data = old["data"] or data
                else:
                    data = {**data, **{k: old["data"][k] for k in gaps if (old["data"] or {}).get(k)}}
            err = f"Belum lengkap: {', '.join(gaps)}" if gaps else ""
            # Tulis dari sini juga supaya hasil yang telat tetap kepakai di putaran berikutnya.
            with _CACHE_WRITE:
                _with_db(db_path, lambda c: _cache_set(c, name, data, ok=not gaps, error=err))
            return data, err

        for name, (ttl, force, fn) in jobs.items():
            cached = _cache_get(conn, name)
            if cached and cached["ok"] and not force and (now_s - cached["updated_at"]) < ttl:
                sections[name] = cached
            elif cached_only:
                sections[name] = {**cached, "stale": True} if cached else {"updated_at": 0, "ok": False, "error": "", "data": None}
                problems[name] = "belum ditarik"
            else:
                waiting[name] = (cached, None)
                waiting[name] = (cached, desk_jobs.start(("desk", str(db_path), name), lambda name=name, fn=fn: fetch_and_store(name, fn)))

        def local_terminals():
            data = read_all_terminals(settings)
            _LAST_TERMINALS[str(db_path)] = data
            return data

        t_job = desk_jobs.start(("terminals", str(db_path)), local_terminals)
        deadline = time.monotonic() + budget
        for name, (cached, job) in waiting.items():
            try:
                data, err = desk_jobs.result(job, deadline - time.monotonic())
                sections[name] = {"updated_at": now_s, "ok": not err, "error": err, "data": data}
                if err:
                    problems[name] = err
            except Exception as exc:
                err = problems[name] = f"{type(exc).__name__}: {exc}"
                sections[name] = {**cached, "stale": True, "error": err} if cached else {"updated_at": 0, "ok": False, "error": err, "data": None}

        moons = next_moon_events(now_utc, tz_offset, tz_label)
        us_session = us_market_session(now_utc, tz_offset, tz_label)
        catalysts = list_catalysts(conn)
        core = guard("core", lambda: read_core_btc_hype(conn, cfg), {"available": False})
        try:
            terminals = desk_jobs.result(t_job, 1.0 if cached_only else 3.0)
        except Exception as exc:
            problems["terminals"] = f"{type(exc).__name__}: {exc}"
            terminals = {**(_LAST_TERMINALS.get(str(db_path)) or {"connected_count": 0}), "error": problems["terminals"]}
        news_data = sections["news"].get("data") or {}
        deep_data = sections["holdings_deep"].get("data") or {}
        ihsg_data = sections["ihsg"].get("data") or {}
        bond_regime = sections["bond_regime"].get("data") or {}
        venue_safety = sections["venue_safety"].get("data") or {}
        airdrop_radar = sections["airdrop_radar"].get("data") or {}

        # Backfill regime usdidr from TradingView FX_IDC if cached regime lacked it
        reg_d = sections["regime"].get("data")
        if isinstance(reg_d, dict) and not reg_d.get("usdidr"):
            idr_px = ((ihsg_data.get("usdidr") or {}).get("price"))
            if idr_px:
                reg_d["usdidr"] = round(float(idr_px), 0)

        holdings = guard("holdings", lambda: _merge_holdings(
            core,
            deep_data,
            sections["regime"].get("data"),
            sections["chains"].get("data"),
            sections["etf"].get("data"),
            news_data,
            cfg,
        ), {})

        # Enrich NVDA with news & RH Chain stock-token pool cross-check
        nvda = dict(sections["nvda"].get("data") or {})
        nvda["news"] = news_data.get("NVDA") or {"sentiment_label": "–", "sentiment_tone": "neutral", "items": []}
        rh_pools = (sections["pools_rh"].get("data") or {}).get("pools") or []
        nvda_rh = [p for p in rh_pools if "NVDA" in (p.get("name") or "").upper()]
        nvda["rh_pools"] = nvda_rh[:2]

        # Realized 60d betas vs BTC for Double-Beta Stress Test
        betas = dict(deep_data.get("_betas") or {"BTC": 1.0, "ETH": 1.15, "HYPE": 1.10, "SOL": 1.35})
        betas["NVDA"] = 0.65
        betas["IHSG"] = 0.35

        # Override fault_lp_url dynamically if changed in settings
        fault_base = (settings.get("fault_lp_url") or "http://localhost:8505").rstrip("/")
        for pk in ("pools_rh", "pools_elysium"):
            ck = "rh" if pk == "pools_rh" else "elysium"
            for pool in ((sections[pk].get("data") or {}).get("pools") or []):
                pool["fault_lp_url"] = f"{fault_base}/?ca={pool.get('base_ca') or pool.get('address')}&chain={ck}"

        def digest() -> str:
            # Build concise RunnerXBT-style one-line footer digest
            digest_parts: list[str] = []
            if moons and moons[0].get("in_week"):
                digest_parts.append(moons[0]["label"])
            macro_d = sections["macro"].get("data") or {}
            red_days: list[str] = []
            for ev in (macro_d.get("red") or []):
                t = ev["title"]
                short_t = "FOMC" if ("Federal Funds" in t or "FOMC" in t) else ("CPI" if "CPI" in t else ("NFP" if "Non-Farm" in t else ("PCE" if "PCE" in t else t.split()[0])))
                tok = f"{short_t} {ev['day_short'].split()[0]}"
                if tok not in red_days:
                    red_days.append(tok)
            digest_parts.extend(red_days[:3])

            earn_d = sections["earnings"].get("data") or {}
            for er in (earn_d.get("this_week") or [])[:2]:
                digest_parts.append(f"{er['symbol']} {er['when_label'].split()[0]}")

            if nvda.get("price"):
                digest_parts.append(f"NVDA ${nvda['price']:.0f} ({nvda.get('change_24h', 0):+.1f}%)")

            ihsg_idx = ihsg_data.get("ihsg") or {}
            if ihsg_idx.get("price"):
                rd = ihsg_data.get("readiness") or {}
                digest_parts.append(f"IHSG {ihsg_idx['price']:,.0f} ({rd.get('score', 0)}/5)")

            if bond_regime.get("us10y") is not None:
                digest_parts.append(f"US10Y {float(bond_regime['us10y']):.2f}%")

            etf_d = sections["etf"].get("data") or {}
            if etf_d.get("week_total_m") is not None:
                v = etf_d["week_total_m"]
                sign = "+" if v > 0 else ""
                digest_parts.append(f"ETF {sign}{v:,.1f}M")

            chains_d = sections["chains"].get("data") or []
            for ch in chains_d:
                if ch["key"] == "rh":
                    digest_parts.append(f"RH {ch['vol_tvl']:.2f}x")
                elif ch["key"] == "elysium":
                    digest_parts.append(f"ELY {ch['vol_tvl']:.2f}x")
                elif ch["key"] == "solana" and ch.get("vol_chg_7d") is not None:
                    digest_parts.append(f"SOL {ch['vol_chg_7d']:+.0f}% 7d")
            return " · ".join(digest_parts)

        priced_in = {
            sym: guard(f"priced_in {sym}", lambda sym=sym, d=d: compute_priced_in_meter(sym, d), {})
            for sym, d in (*((k, holdings.get(k)) for k in ("BTC", "HYPE", "SOL")), ("NVDA", nvda), ("IHSG", ihsg_data.get("ihsg") or {}))
        }

        bottom_outliers = {
            sym: guard(f"outlier {sym}", lambda sym=sym: evaluate_bottom_outlier(sym, holdings.get(sym)), {})
            for sym in ("BTC", "HYPE", "SOL")
        }

        snapshot = {
            # Umur data, bukan umur halaman: cache yang dibaca ulang nggak jadi baru.
            "generated_at": max((x["updated_at"] for x in sections.values()), default=0) or now_s,
            "built_at": now_s,
            "generated_local": now_local.strftime(f"%a %d %b %Y · %H:%M {tz_label}"),
            "next_refresh_at": now_s + fast_ttl,
            "refresh_hours": round(fast_ttl / 3600.0, 1),
            "week_label": week_range_label(now_local),
            "tz_offset_hours": tz_offset,
            "tz_label": tz_label,
            "ui_poll_sec": int(bcfg.get("ui_poll_sec", 300)),
            "settings": {
                "desk_title": settings.get("desk_title", "Week ahead · Holdings & LP Desk"),
                "desk_brand": settings.get("desk_brand", "BOJJIFOMO"),
                "tz_offset_hours": tz_offset,
                "tz_label": tz_label,
                "dlmm_wallet": dlmm_wallet,
                "evm_lp_wallet": settings.get("evm_lp_wallet", ""),
                "earnings_tickers": settings.get("earnings_tickers", ""),
                "lp_terminal_dir": settings.get("lp_terminal_dir", ""),
                "lp_monthly_infra_usd": settings.get("lp_monthly_infra_usd", "0"),
                "rh_wallet_db": settings.get("rh_wallet_db", ""),
                "rh_terminal_dir": settings.get("rh_terminal_dir", ""),
                "elysium_wallet_db": settings.get("elysium_wallet_db", ""),
                "elysium_terminal_dir": settings.get("elysium_terminal_dir", ""),
                "dlmm_data_dir": settings.get("dlmm_data_dir", ""),
                "fund_db": settings.get("fund_db", ""),
                "fault_lp_url": fault_base,
                "tg_configured": bool(settings.get("tg_bot_token") and settings.get("tg_chat_id")),
                "tg_chat_id": settings.get("tg_chat_id", ""),
                "stress_defaults": settings.get("stress_defaults", ""),
            },
            "moons": moons,
            "us_session": us_session,
            "catalysts": catalysts,
            "core": core,
            "holdings": holdings,
            "nvda": nvda,
            "ihsg": ihsg_data,
            "bond_regime": bond_regime,
            "venue_safety": venue_safety,
            "priced_in": priced_in,
            "bottom_outliers": bottom_outliers,
            "airdrop_radar": airdrop_radar,
            "betas": betas,
            "terminals": terminals,
            "bridges": terminals,
            "sections": sections,
            "footer_digest": guard("digest", digest, ""),
        }
        snapshot["volatility_triage"] = guard("triage", lambda: evaluate_volatility_triage(snapshot), {})
        snapshot["alerts"] = guard("alerts", lambda: evaluate_alert_triggers(snapshot), [])
        snapshot["conclusions"] = guard("conclusions", lambda: synthesize_conclusions(snapshot), {})
        snapshot["problems"] = problems
        snapshot["pending"] = sorted(k for k in problems if k in sections or k == "terminals")
        return snapshot
    finally:
        conn.close()

