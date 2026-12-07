"""IHSG (IDX Composite) Exit & Re-Entry Watch Desk — 0 API key, stdlib only.

Designed for an investor currently exiting / sitting in cash on Indonesian equities
and waiting for an optimal re-entry window amid MSCI rebalancing overhang,
foreign capital outflow, USD/IDR pressure, and domestic political/fiscal risk.

Live sources (0 API key):
- TradingView Indonesia Scanner (`scanner.tradingview.com/indonesia/scan`):
    IDX:COMPOSITE (IHSG), IDX:LQ45, and Big-Caps (BBCA, BBRI, BMRI, BBNI, TLKM, ASII, AMMN, BREN)
    with price, 1D/1W/1M/YTD %, 52W H/L, SMA20/50/200, RSI(14), P/E, P/BV, Market Cap, Value Traded.
- TradingView America Scanner (`AMEX:EIDO`):
    iShares MSCI Indonesia ETF — exact foreign institutional flow & sentiment proxy.
- TradingView Forex Scanner (`FX_IDC:USDIDR`):
    Live USD/IDR spot, 1D/1W/1M %, 52W H/L, SMA20/50/200, RSI(14) — rupiah stress barometer.
- Google News RSS Indonesia (`hl=id&gl=ID&ceid=ID:id`):
    Live headlines split across 3 catalyst tracks:
      1) Arus Asing (Net Buy / Net Sell Asing)
      2) MSCI Indonesia Overhang (weight cut / rebalancing / standalone risk)
      3) Politik, Fiskal & Bank Indonesia / Rupiah
"""

from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any

DEFAULT_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

IDX_CORE_TICKERS = [
    "IDX:COMPOSITE",
    "IDX:LQ45",
    "IDX:BBCA",
    "IDX:BBRI",
    "IDX:BMRI",
    "IDX:BBNI",
    "IDX:TLKM",
    "IDX:ASII",
    "IDX:AMMN",
    "IDX:BREN",
]

BIG4_BANKS = ("BBCA", "BBRI", "BMRI", "BBNI")

TV_IDX_COLS = [
    "name",
    "description",
    "close",
    "change",
    "Perf.W",
    "Perf.1M",
    "Perf.YTD",
    "price_52_week_high",
    "price_52_week_low",
    "SMA20",
    "SMA50",
    "SMA200",
    "RSI",
    "price_earnings_ttm",
    "price_book_fq",
    "market_cap_basic",
    "volume",
    "Value.Traded",
]

TV_EIDO_COLS = [
    "name",
    "close",
    "change",
    "Perf.W",
    "Perf.1M",
    "Perf.YTD",
    "price_52_week_high",
    "price_52_week_low",
    "SMA20",
    "SMA50",
    "SMA200",
    "RSI",
    "volume",
    "average_volume_10d_calc",
]

TV_FX_COLS = [
    "name",
    "close",
    "change",
    "Perf.W",
    "Perf.1M",
    "SMA20",
    "SMA50",
    "SMA200",
    "RSI",
    "price_52_week_high",
    "price_52_week_low",
]

_FOREIGN_BUY_RE = re.compile(
    r"\b(net\s*buy|borong|diborong|akumulasi|masuk|inflow|beli\s*bersih|tampung|serok)\b",
    re.IGNORECASE,
)
_FOREIGN_SELL_RE = re.compile(
    r"\b(net\s*sell|kabur|keluar|outflow|lepas|dilepas|jual\s*bersih|buang|obral|hengkang|cabut)\b",
    re.IGNORECASE,
)
_MSCI_RISK_RE = re.compile(
    r"\b(depak|keluar\s*msci|downgrade|standalone|pangkas|potong|cut|bobot\s*turun|rebalancing\s*keluar)\b",
    re.IGNORECASE,
)
_POL_RISK_RE = re.compile(
    r"\b(tertekan|anjlok|terancam|defisit|demo|gejolak|krisis|downgrade|peringkat|badai|lesu|melemah|ambles)\b",
    re.IGNORECASE,
)
_RP_AMOUNT_RE = re.compile(
    r"(Rp\s?\d[\d.,]*\s?(?:Triliun|T|Miliar|M|juta))",
    re.IGNORECASE,
)


def _post_tv(market: str, tickers: list[str], cols: list[str], timeout: float = 12.0) -> list[dict]:
    url = f"https://scanner.tradingview.com/{market}/scan"
    body = json.dumps({"symbols": {"tickers": tickers}, "columns": cols}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"User-Agent": DEFAULT_UA, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("data") or []


def _num(val: Any, digits: int = 2) -> float | None:
    if val is None:
        return None
    try:
        return round(float(val), digits)
    except (TypeError, ValueError):
        return None


def fetch_usdidr_tv(timeout: float = 10.0) -> dict[str, Any] | None:
    """Fetch live USD/IDR from TradingView Forex (FX_IDC:USDIDR) — reliable 0-API-key source."""
    try:
        rows = _post_tv("forex", ["FX_IDC:USDIDR"], TV_FX_COLS, timeout=timeout)
    except Exception:
        return None
    if not rows:
        return None
    d = rows[0].get("d") or []
    px = _num(d[1], 1)
    if not px:
        return None
    hi52 = _num(d[9], 1)
    lo52 = _num(d[10], 1)
    sma20 = _num(d[5], 1)
    sma50 = _num(d[6], 1)
    sma200 = _num(d[7], 1)
    dist_52w_hi_pct = round(((px / hi52) - 1.0) * 100.0, 2) if hi52 else None

    # Rupiah stress: high USD/IDR = weak IDR = capital outflow pressure
    if (dist_52w_hi_pct is not None and dist_52w_hi_pct >= -1.2) or (sma20 and px > sma20 * 1.005):
        stress_state = "STRESSED (RUPIAH TERTEKAN)"
        stress_tone = "red"
    elif sma20 and px > sma20:
        stress_state = "WASPADA (DI ATAS 20DMA)"
        stress_tone = "amber"
    else:
        stress_state = "STABIL (DI BAWAH 20DMA)"
        stress_tone = "green"

    return {
        "price": px,
        "change_1d": _num(d[2], 2),
        "change_1w": _num(d[3], 2),
        "change_1m": _num(d[4], 2),
        "sma20": sma20,
        "sma50": sma50,
        "sma200": sma200,
        "rsi14": _num(d[8], 1),
        "high_52w": hi52,
        "low_52w": lo52,
        "dist_52w_hi_pct": dist_52w_hi_pct,
        "stress_state": stress_state,
        "stress_tone": stress_tone,
        "source": "TradingView FX_IDC",
    }


def _compute_idx_zones(
    price: float,
    low_52w: float | None,
    sma20: float | None,
    sma50: float | None,
    sma200: float | None,
) -> dict[str, Any]:
    """Compute Re-Entry Zone #1 (Pullback/Support), Zone #2 (Deep Value), and Reclaim Level."""
    # Zone #1: nearest structural support below price (SMA20 or 52W low cushion)
    if sma20 and sma20 < price:
        z1_mid = sma20
        z1_lbl = "Retest 20DMA"
    elif low_52w and low_52w < price:
        z1_mid = low_52w + (price - low_52w) * 0.25
        z1_lbl = "Near 52W Support"
    else:
        z1_mid = price * 0.94
        z1_lbl = "Pullback -6%"

    z1_low = round(z1_mid * 0.975, 1 if price < 1000 else 0)
    z1_high = round(z1_mid * 1.015, 1 if price < 1000 else 0)
    if z1_high >= price * 0.995:
        z1_high = round(price * 0.985, 1 if price < 1000 else 0)
        z1_low = round(z1_high * 0.96, 1 if price < 1000 else 0)

    # Zone #2: 52W Low / Deep Value shelf
    z2_anchor = low_52w if (low_52w and low_52w < z1_low) else z1_low * 0.92
    z2_low = round(z2_anchor * 0.97, 1 if price < 1000 else 0)
    z2_high = round(z2_anchor * 1.025, 1 if price < 1000 else 0)

    # Reclaim level: next major MA above price (SMA20 -> SMA50 -> SMA200)
    rec_px, rec_lbl = None, "Reclaim 20DMA"
    for ma_val, lbl in ((sma20, "Reclaim 20DMA"), (sma50, "Reclaim 50DMA"), (sma200, "Reclaim 200DMA")):
        if ma_val and ma_val > price * 1.005:
            rec_px, rec_lbl = round(ma_val, 1 if price < 1000 else 0), lbl
            break
    if rec_px is None:
        rec_px = round((sma50 or sma20 or price) * 1.05, 1 if price < 1000 else 0)
        rec_lbl = "Breakout +5%"

    return {
        "zone_1": {
            "low": z1_low,
            "high": z1_high,
            "dist_pct": round((((z1_low + z1_high) / 2.0) / price - 1.0) * 100.0, 1),
            "label": z1_lbl,
        },
        "zone_2": {
            "low": z2_low,
            "high": z2_high,
            "dist_pct": round((((z2_low + z2_high) / 2.0) / price - 1.0) * 100.0, 1),
            "label": "52W Low Support",
        },
        "reclaim": {
            "price": rec_px,
            "dist_pct": round((rec_px / price - 1.0) * 100.0, 1),
            "label": rec_lbl,
        },
    }


def _fetch_id_rss(query: str, limit: int = 5, timeout: float = 10.0) -> list[dict[str, Any]]:
    """Fetch Indonesian Google News RSS headlines."""
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=id&gl=ID&ceid=ID:id"
    req = urllib.request.Request(url, headers={"User-Agent": DEFAULT_UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
    except Exception:
        return []

    now_ts = time.time()
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in root.findall(".//item"):
        raw_title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        if not raw_title or not link:
            continue
        source = ""
        title = raw_title
        if " - " in raw_title:
            title, source = raw_title.rsplit(" - ", 1)
            title, source = title.strip(), source.strip()
        key = title.lower()[:55]
        if key in seen:
            continue
        seen.add(key)

        age_str = ""
        pub_ts = 0.0
        if pub:
            try:
                dt = parsedate_to_datetime(pub)
                pub_ts = dt.timestamp()
                hrs = max(0.0, (now_ts - pub_ts) / 3600.0)
                if hrs < 1.0:
                    age_str = f"{int(hrs * 60)}m lalu"
                elif hrs < 48.0:
                    age_str = f"{int(hrs)}j lalu"
                else:
                    age_str = f"{int(hrs / 24)}hr lalu"
            except Exception:
                pass

        amt_m = _RP_AMOUNT_RE.search(title)
        out.append(
            {
                "title": title,
                "source": source or "News ID",
                "url": link,
                "age": age_str,
                "ts": int(pub_ts),
                "amount_hint": amt_m.group(1) if amt_m else "",
            }
        )
        if len(out) >= limit:
            break
    return out


def classify_foreign_flow_news(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Classify Indonesian foreign-flow headlines into Net Buy vs Net Sell pulse."""
    buy_n = 0
    sell_n = 0
    tagged: list[dict[str, Any]] = []
    for it in items:
        t = it.get("title", "")
        is_buy = bool(_FOREIGN_BUY_RE.search(t))
        is_sell = bool(_FOREIGN_SELL_RE.search(t))
        if is_buy and not is_sell:
            sig = "inflow"
            buy_n += 1
        elif is_sell and not is_buy:
            sig = "outflow"
            sell_n += 1
        elif is_buy and is_sell:
            # Look which came first or net buy/sell phrase
            sig = "outflow" if re.search(r"net\s*sell", t, re.IGNORECASE) else "inflow"
            if sig == "inflow":
                buy_n += 1
            else:
                sell_n += 1
        else:
            sig = "neutral"
        row = dict(it)
        row["signal"] = sig
        tagged.append(row)

    if buy_n >= sell_n + 2:
        label, tone = "ASING MULAI NET BUY", "green"
    elif sell_n >= buy_n + 2:
        label, tone = "ASING NET SELL / OUTFLOW", "red"
    elif buy_n > sell_n:
        label, tone = "MIXED · CENDERUNG NET BUY", "amber"
    elif sell_n > buy_n:
        label, tone = "MIXED · MASIH NET SELL", "red"
    else:
        label, tone = "NETRAL / CAMPURAN", "amber"

    return {
        "label": label,
        "tone": tone,
        "buy_hits": buy_n,
        "sell_hits": sell_n,
        "items": tagged,
    }


def next_msci_review_window(now_ts: float | None = None) -> dict[str, str]:
    """Return the next MSCI Quarterly Index Review announcement & effective window."""
    dt = datetime.fromtimestamp(now_ts or time.time(), tz=timezone(timedelta(hours=7)))
    # MSCI quarterly reviews: Feb, May, Aug, Nov (announcement ~10-14th, effective ~1st of next month)
    schedule = [
        (2, 12, "Feb", "1 Mar"),
        (5, 13, "May", "1 Jun"),
        (8, 12, "Aug", "1 Sep"),
        (11, 12, "Nov", "1 Dec"),
    ]
    for yr in (dt.year, dt.year + 1):
        for mo, day, m_lbl, eff_lbl in schedule:
            cand = datetime(yr, mo, day, tzinfo=timezone(timedelta(hours=7)))
            if cand >= dt - timedelta(days=2):
                days_away = max(0, (cand.date() - dt.date()).days)
                return {
                    "label": f"MSCI {m_lbl} {yr} Review",
                    "effective": f"Efektif ~{eff_lbl} {yr}",
                    "days_away": str(days_away),
                }
    return {"label": "MSCI Quarterly Review", "effective": "–", "days_away": "–"}


def evaluate_ihsg_reentry(
    ihsg: dict[str, Any],
    bigcaps: list[dict[str, Any]],
    eido: dict[str, Any] | None,
    usdidr: dict[str, Any] | None,
    foreign_news: dict[str, Any],
    msci_news: list[dict[str, Any]],
    pol_news: list[dict[str, Any]],
) -> dict[str, Any]:
    """Deterministic 5-point IHSG Re-Entry Readiness Score for an investor sitting in cash."""
    checks: list[dict[str, Any]] = []
    score = 0

    # 1. Struktur IHSG vs 20DMA & 50DMA
    ihsg_px = ihsg.get("price") or 0.0
    ihsg_sma20 = ihsg.get("sma20")
    ihsg_sma50 = ihsg.get("sma50")
    if ihsg_sma20 and ihsg_px > ihsg_sma20:
        if ihsg_sma50 and ihsg_px > ihsg_sma50:
            c1_pass, c1_tone, c1_txt = True, "green", f"IHSG ({ihsg_px:,.0f}) di atas 20DMA & 50DMA — struktur pulih"
        else:
            c1_pass, c1_tone, c1_txt = True, "amber", f"IHSG ({ihsg_px:,.0f}) reclaim 20DMA ({ihsg_sma20:,.0f}), masih di bawah 50DMA"
    else:
        c1_pass, c1_tone, c1_txt = False, "red", f"IHSG ({ihsg_px:,.0f}) masih di bawah 20DMA ({ihsg_sma20 or 0:,.0f}) — tren turun aktif"
    if c1_pass:
        score += 1
    checks.append({"key": "structure", "label": "Struktur IHSG (20/50DMA)", "pass": c1_pass, "tone": c1_tone, "detail": c1_txt})

    # 2. Breadth Big-4 Bank (BBCA, BBRI, BMRI, BBNI) — kendaraan utama asing
    banks = [b for b in bigcaps if b["symbol"] in BIG4_BANKS]
    banks_above_20 = [b for b in banks if b.get("sma20") and b["price"] > b["sma20"]]
    b_cnt = len(banks_above_20)
    b_tot = len(banks) or 4
    c2_pass = b_cnt >= 3
    c2_tone = "green" if b_cnt == b_tot else ("amber" if b_cnt >= 2 else "red")
    c2_txt = f"{b_cnt}/{b_tot} Big-4 Bank (BBCA/BBRI/BMRI/BBNI) di atas 20DMA"
    if c2_pass:
        score += 1
    checks.append({"key": "big4_banks", "label": "Breadth Big-4 Bank", "pass": c2_pass, "tone": c2_tone, "detail": c2_txt})

    # 3. Arus Asing & Proxy MSCI Indonesia ETF (EIDO)
    eido_ok = bool(eido and eido.get("sma20") and (eido.get("price") or 0) > eido["sma20"])
    news_buy = (foreign_news.get("buy_hits") or 0) > (foreign_news.get("sell_hits") or 0)
    c3_pass = eido_ok and news_buy
    c3_tone = "green" if c3_pass else ("amber" if (eido_ok or news_buy) else "red")
    eido_txt = f"EIDO ${eido['price']:.2f} ({eido['change_1m']:+.1f}% 1B)" if eido and eido.get("price") else "EIDO –"
    c3_txt = f"{eido_txt} · Headline: {foreign_news.get('label', '–')}"
    if c3_pass:
        score += 1
    checks.append({"key": "foreign_flow", "label": "Arus Asing & Proxy EIDO", "pass": c3_pass, "tone": c3_tone, "detail": c3_txt})

    # 4. Stabilitas USD/IDR (Rupiah barometer political & capital outflow risk)
    idr_px = (usdidr or {}).get("price")
    idr_sma20 = (usdidr or {}).get("sma20")
    idr_dist_hi = (usdidr or {}).get("dist_52w_hi_pct")
    c4_pass = bool(idr_px and idr_sma20 and idr_px <= idr_sma20 and (idr_dist_hi is None or idr_dist_hi < -1.2))
    c4_tone = "green" if c4_pass else ("red" if (idr_dist_hi is not None and idr_dist_hi >= -1.2) else "amber")
    c4_txt = (
        f"USD/IDR Rp {idr_px:,.0f} (vs 20DMA {idr_sma20:,.0f}, {idr_dist_hi:+.1f}% dari 52W High)"
        if idr_px and idr_sma20 and idr_dist_hi is not None
        else "Data USD/IDR belum tersedia"
    )
    if c4_pass:
        score += 1
    checks.append({"key": "usdidr", "label": "Stabilitas Rupiah (USD/IDR)", "pass": c4_pass, "tone": c4_tone, "detail": c4_txt})

    # 5. Overhang MSCI & Politik / Fiskal
    msci_risk_hits = sum(1 for x in msci_news if _MSCI_RISK_RE.search(x.get("title", "")))
    pol_risk_hits = sum(1 for x in pol_news if _POL_RISK_RE.search(x.get("title", "")))
    c5_pass = msci_risk_hits == 0 and pol_risk_hits <= 1
    c5_tone = "green" if c5_pass else ("red" if msci_risk_hits >= 2 or pol_risk_hits >= 3 else "amber")
    c5_txt = (
        f"{msci_risk_hits} headline risiko MSCI (cut/standalone) · {pol_risk_hits} headline tekanan politik/rupiah"
    )
    if c5_pass:
        score += 1
    checks.append({"key": "msci_political", "label": "Overhang MSCI & Politik", "pass": c5_pass, "tone": c5_tone, "detail": c5_txt})

    # Overall verdict & Indonesian execution playbook
    dd = ihsg.get("drawdown_52w_pct") or 0.0
    if score >= 4:
        verdict = "SIAP CICIL RE-ENTRY (BIG-4 FIRST)"
        tone = "green"
        action = (
            f"Skor kesiapan {score}/5 terpenuhi: struktur IHSG, Big-4 Bank, dan arus asing selaras. "
            "Mulai cicil bertahap dari Big-4 Bank (BBCA/BMRI/BBRI) di retest 20DMA — tetap simpan kas cadangan."
        )
    elif score >= 2:
        verdict = "HOLD CASH · RELIEF RALLY / TUNGGU KONFIRMASI"
        tone = "amber"
        blockers = [c["label"] for c in checks if not c["pass"]]
        action = (
            f"IHSG (-{dd:.1f}% dari 52W High) & Big-4 Bank mulai memantul, TAPI syarat re-entry baru {score}/5 "
            f"(ganjalan utama: {', '.join(blockers)}). Jangan FOMO kejar rebound — pertahankan kas sampai USD/IDR "
            "turun di bawah 20DMA & overhang MSCI mereda, atau pasang bid super selektif hanya di Zona Support #1/#2."
        )
    else:
        verdict = "STAY IN CASH · JANGAN TANGKAP PISAU"
        tone = "red"
        action = (
            f"Skor kesiapan baru {score}/5 — tekanan jual asing, Rupiah, dan overhang MSCI/politik masih dominan. "
            "Tetap di kas (atau parkir ke instrumen likuid/USD); tunggu minimal 3/5 lampu hijau menyala sebelum mulai cicil."
        )

    return {
        "score": score,
        "max_score": 5,
        "verdict": verdict,
        "tone": tone,
        "action": action,
        "checks": checks,
    }


def fetch_ihsg_desk(timeout: float = 12.0) -> dict[str, Any]:
    """Fetch complete live IHSG Exit & Re-Entry Watch snapshot (0 API key)."""
    idx_rows = _post_tv("indonesia", IDX_CORE_TICKERS, TV_IDX_COLS, timeout=timeout)
    if not idx_rows:
        raise RuntimeError("TradingView Indonesia scanner mengembalikan data kosong")

    ihsg: dict[str, Any] = {}
    lq45: dict[str, Any] = {}
    bigcaps: list[dict[str, Any]] = []

    for row in idx_rows:
        sym_full = str(row.get("s") or "")
        sym = sym_full.split(":", 1)[-1]
        d = row.get("d") or []
        px = _num(d[2], 2 if sym in ("COMPOSITE", "LQ45") else 0)
        if not px:
            continue
        hi52 = _num(d[7], 2 if sym in ("COMPOSITE", "LQ45") else 0)
        lo52 = _num(d[8], 2 if sym in ("COMPOSITE", "LQ45") else 0)
        sma20 = _num(d[9], 1)
        sma50 = _num(d[10], 1)
        sma200 = _num(d[11], 1)
        dd_52w = round(max(0.0, (1.0 - px / hi52) * 100.0), 1) if hi52 else None
        zones = _compute_idx_zones(px, lo52, sma20, sma50, sma200)

        # Price action status tag
        if sma20 and sma50 and px > sma20 and px > sma50:
            pa_status, pa_tone = "UPTREND >20/50D", "green"
        elif sma20 and px > sma20:
            pa_status, pa_tone = "REBOUND >20D", "amber"
        elif dd_52w is not None and dd_52w >= 30:
            pa_status, pa_tone = "DEEP VALUE <20D", "blue"
        else:
            pa_status, pa_tone = "WEAK <20D", "red"

        item = {
            "symbol": sym,
            "name": str(d[1] or sym),
            "price": px,
            "change_1d": _num(d[3], 2),
            "change_1w": _num(d[4], 2),
            "change_1m": _num(d[5], 2),
            "change_ytd": _num(d[6], 2),
            "high_52w": hi52,
            "low_52w": lo52,
            "drawdown_52w_pct": dd_52w,
            "sma20": sma20,
            "sma50": sma50,
            "sma200": sma200,
            "rsi14": _num(d[12], 1),
            "pe_ttm": _num(d[13], 1),
            "pbv": _num(d[14], 2),
            "market_cap_idr": _num(d[15], 0),
            "value_traded_idr": _num(d[17], 0),
            "pa_status": pa_status,
            "pa_tone": pa_tone,
            "dca_zone_1": zones["zone_1"],
            "dca_zone_2": zones["zone_2"],
            "reclaim_level": zones["reclaim"],
            "is_bank4": sym in BIG4_BANKS,
        }
        if sym == "COMPOSITE":
            ihsg = item
        elif sym == "LQ45":
            lq45 = item
        else:
            bigcaps.append(item)

    # Sort Big-Caps: Big-4 Banks first, then by Market Cap
    bigcaps.sort(key=lambda x: (0 if x["is_bank4"] else 1, -(x.get("market_cap_idr") or 0)))

    # Fetch EIDO (MSCI Indonesia ETF proxy)
    eido: dict[str, Any] | None = None
    try:
        erows = _post_tv("america", ["AMEX:EIDO"], TV_EIDO_COLS, timeout=timeout)
        if erows:
            ed = erows[0].get("d") or []
            epx = _num(ed[1], 2)
            ehi = _num(ed[6], 2)
            vol = _num(ed[12], 0) or 0
            avg_v = _num(ed[13], 0) or 0
            eido = {
                "symbol": "EIDO",
                "price": epx,
                "change_1d": _num(ed[2], 2),
                "change_1w": _num(ed[3], 2),
                "change_1m": _num(ed[4], 2),
                "change_ytd": _num(ed[5], 2),
                "high_52w": ehi,
                "low_52w": _num(ed[7], 2),
                "drawdown_52w_pct": round(max(0.0, (1.0 - epx / ehi) * 100.0), 1) if (epx and ehi) else None,
                "sma20": _num(ed[8], 2),
                "sma50": _num(ed[9], 2),
                "sma200": _num(ed[10], 2),
                "rsi14": _num(ed[11], 1),
                "vol_ratio": round(vol / avg_v, 2) if avg_v > 0 else None,
            }
    except Exception:
        eido = None

    usdidr = fetch_usdidr_tv(timeout=timeout)

    # 3 Catalyst News Tracks (Google News Indonesia RSS)
    raw_foreign = _fetch_id_rss("IHSG net sell OR net buy asing when:7d", limit=5, timeout=timeout)
    foreign_news = classify_foreign_flow_news(raw_foreign)
    msci_news = _fetch_id_rss("MSCI Indonesia IHSG rebalancing OR standalone when:30d", limit=4, timeout=timeout)
    pol_news = _fetch_id_rss("IHSG rupiah politik OR fiskal OR Bank Indonesia when:7d", limit=4, timeout=timeout)

    readiness = evaluate_ihsg_reentry(ihsg, bigcaps, eido, usdidr, foreign_news, msci_news, pol_news)
    msci_next = next_msci_review_window()

    return {
        "ihsg": ihsg,
        "lq45": lq45,
        "bigcaps": bigcaps,
        "eido": eido,
        "usdidr": usdidr,
        "foreign_flow": foreign_news,
        "msci_news": msci_news,
        "political_news": pol_news,
        "msci_next_review": msci_next,
        "readiness": readiness,
        "catalysts": [
            f"MSCI Overhang: {msci_next['label']} ({msci_next['effective']}, ~{msci_next['days_away']} hari lagi) + risiko status/bobot RI",
            f"Barometer Asing: {foreign_news['label']} · EIDO ${eido['price']:.2f} ({eido['change_ytd']:+.1f}% YTD)" if eido and eido.get("price") else f"Barometer Asing: {foreign_news['label']}",
            f"Rupiah & Politik: USD/IDR Rp {usdidr['price']:,.0f} ({usdidr['stress_state']})" if usdidr else "Pantau USD/IDR & kebijakan fiskal/BI Rate",
        ],
    }
