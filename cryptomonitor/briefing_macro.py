"""Macro Scenario Playbook (Forex Factory -> Dampak ke Crypto) & Live News Sentiment Engine.

Zero API key. Mengubah event Forex Factory menjadi skenario jelas (> Estimasi vs < Estimasi)
untuk Crypto & LP, serta menarik berita & sentimen terbaru per aset (BTC, HYPE, SOL, NVDA)
lewat Google News RSS.
"""

from __future__ import annotations

import email.utils
import re
import ssl
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

# Pola event USD -> (above_tone, above_text, below_tone, below_text)
# tone: "bear" (merah), "bull" (hijau), "mixed" (amber)
MACRO_SCENARIOS: list[tuple[str, dict]] = [
    ("federal funds rate", {
        "above_tone": "bear",
        "above": "Hawkish / Bearish Crypto — yield & DXY lonjak, BTC/SOL/HYPE rawan dump, wajib lebarkan range LP.",
        "below_tone": "bull",
        "below": "Dovish / Bullish Crypto — likuiditas longgar, risk-on ke BTC/altcoin & volume DEX naik.",
    }),
    ("fomc economic projections", {
        "above_tone": "bear",
        "above": "Dot-plot lebih tinggi (fewer cuts) → Bearish Crypto & NVDA; tekanan jangka pendek.",
        "below_tone": "bull",
        "below": "Dot-plot lebih dovish (lebih banyak cut) → Bullish kuat untuk risk assets.",
    }),
    ("fomc statement", {
        "above_tone": "bear",
        "above": "Nada Hawkish ('higher for longer') → Bearish Crypto, spike volatilitas 15–30 menit.",
        "below_tone": "bull",
        "below": "Nada Dovish (buka ruang cut / perlambatan QT) → Bullish relief rally.",
    }),
    ("fomc press conference", {
        "above_tone": "bear",
        "above": "Powell tegas lawan inflasi → Whipsaw / Bearish; hindari tight DLMM bin selama Q&A.",
        "below_tone": "bull",
        "below": "Powell nyaman dengan disinflasi → Bullish risk-on setelah volatilitas awal mereda.",
    }),
    ("core cpi", {
        "above_tone": "bear",
        "above": "Inflasi inti panas → Fed tertahan hawkish → Bearish kuat Crypto & NVDA.",
        "below_tone": "bull",
        "below": "Inflasi inti melandai → ekspektasi cut naik → Bullish Crypto & tech.",
    }),
    ("cpi", {
        "above_tone": "bear",
        "above": "Inflasi di atas estimasi → Bearish Crypto (DXY naik, tekanan jual spot & ETF).",
        "below_tone": "bull",
        "below": "Inflasi di bawah estimasi → Bullish Crypto (risk-on cepat, perhatikan breakout range LP).",
    }),
    ("core pce", {
        "above_tone": "bear",
        "above": "Indikator inflasi favorit Fed panas → Bearish Crypto & yields naik.",
        "below_tone": "bull",
        "below": "Disinflasi PCE sesuai/lebih rendah → Bullish makro & inflow ETF.",
    }),
    ("ppi", {
        "above_tone": "bear",
        "above": "Tekanan harga produsen tinggi (sinyal CPI panas) → Bearish moderat Crypto.",
        "below_tone": "bull",
        "below": "Biaya produsen turun → Bullish moderat untuk risk assets.",
    }),
    ("non-farm", {
        "above_tone": "mixed",
        "above": "Tenaga kerja terlalu kuat → Mixed/Bearish (Fed tunda cut, DXY naik).",
        "below_tone": "bull",
        "below": "Tenaga kerja melandai (soft landing) → Bullish (rate cut lebih cepat); waspada jika jauh di bawah (recession fear).",
    }),
    ("unemployment rate", {
        "above_tone": "mixed",
        "above": "Pengangguran naik → Dovish (peluang cut naik), tapi lonjakan tajam picu takut resesi.",
        "below_tone": "bear",
        "below": "Pasar kerja ketat → Hawkish / Bearish moderat untuk Crypto.",
    }),
    ("unemployment claims", {
        "above_tone": "bull",
        "above": "Klaim pengangguran naik → pasar kerja mendingin → Dovish / Bullish ringan Crypto.",
        "below_tone": "bear",
        "below": "Klaim rendah → labor ketat → Hawkish ringan (USD menguat).",
    }),
    ("retail sales", {
        "above_tone": "mixed",
        "above": "Konsumsi kuat → Mixed/Hawkish (ekonomi tahan banting, cut tertunda).",
        "below_tone": "bull",
        "below": "Konsumsi melemah → Dovish / Bullish ringan bila tidak ekstrem.",
    }),
    ("gdp", {
        "above_tone": "mixed",
        "above": "Pertumbuhan kuat → Positif untuk NVDA/ekuitas, Mixed untuk Crypto (yields naik).",
        "below_tone": "mixed",
        "below": "Pertumbuhan lambat → Dovish bagi Fed tapi rawan sentimen growth scare.",
    }),
    ("ism", {
        "above_tone": "mixed",
        "above": "Ekspansi kuat (>50) → Risk-on ekuitas/NVDA; waspada jika komponen Prices Paid panas.",
        "below_tone": "mixed",
        "below": "Kontraksi (<50) → Dovish Fed, tapi rawan risk-off jangka pendek.",
    }),
    ("speaks", {
        "above_tone": "bear",
        "above": "Komentar pejabat Fed bernada Hawkish → Tekanan jangka pendek ke BTC/altcoin.",
        "below_tone": "bull",
        "below": "Komentar bernada Dovish → Sentimen positif ringan ke Crypto.",
    }),
]

DEFAULT_SCENARIO = {
    "above_tone": "mixed",
    "above": "Di atas estimasi → USD cenderung menguat; cek reaksi yields 10Y sebelum adjust range LP.",
    "below_tone": "mixed",
    "below": "Di bawah estimasi → USD cenderung melemah; umumnya suportif bagi Crypto bila bukan sinyal resesi.",
}

BULL_WORDS = {
    "rebound", "rebounds", "rally", "rallies", "surge", "surges", "soar", "soars",
    "buy", "upgrade", "bullish", "record", "ath", "inflow", "inflows", "launch",
    "launches", "partnership", "approval", "approved", "adoption", "beats", "beat",
    "strong", "growth", "breakout", "accumulating", "accumulation", "calm", "long",
    "outperform", "expands", "expansion", "revenue", "profit", "gains", "jumps",
}
BEAR_WORDS = {
    "crash", "crashes", "plunge", "plunges", "dump", "dumps", "drop", "drops",
    "fall", "falls", "slump", "threat", "panic", "hack", "exploit", "lawsuit",
    "regulatory", "probe", "ban", "outflow", "outflows", "bearish", "selloff",
    "sell-off", "warning", "downgrade", "miss", "misses", "lowest", "fear",
    "risk", "liquidation", "liquidations", "tariff", "tariffs", "delay", "delays",
    "slips", "tumbles", "bleeds", "recession", "restriction", "restrictions",
}

NEWS_QUERIES = {
    "BTC": '("Bitcoin" OR "BTC ETF") market when:3d',
    "HYPE": '("Hyperliquid" OR "HYPE token" OR "Elysium") crypto when:7d',
    "SOL": '("Solana" OR "Meteora" OR "Firedancer") crypto when:4d',
    "NVDA": '("Nvidia" OR "NVDA") stock AI when:3d',
}

RELEVANCE_TERMS = {
    "BTC": ("bitcoin", "btc", "ibit", "fbtc", "satoshi", "microstrategy", "strategy"),
    "HYPE": ("hyperliquid", "hype", "elysium", "kinetiq"),
    "SOL": ("solana", "meteora", "firedancer", "jito", "jupiter", "sol "),
    "NVDA": ("nvidia", "nvda", "blackwell", "rubin", "jensen", "cuda"),
}

JUNK_TITLE_SUBSTRS = (
    "META_TITLE_QUOTE",
    "Live Price, News, Chart",
    "Price Today",
    "What Could $1,000",
    "If You Invested $1,000",
    "Should You Buy",
    "Price Prediction 2030",
    "Price Prediction 2040",
    "xStock",
)


def macro_crypto_scenario(title: str) -> dict:
    low = (title or "").lower()
    for needle, scen in MACRO_SCENARIOS:
        if needle in low:
            return dict(scen)
    return dict(DEFAULT_SCENARIO)


def score_headline_sentiment(title: str) -> tuple[str, int]:
    tokens = re.findall(r"[a-zA-Z]+", (title or "").lower())
    score = 0
    for tok in tokens:
        if tok in BULL_WORDS:
            score += 1
        elif tok in BEAR_WORDS:
            score -= 1
    if score >= 1:
        return "bullish", score
    if score <= -1:
        return "bearish", score
    return "neutral", 0


def _ssl_context() -> ssl.SSLContext:
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _age_label(pub_date: str, now_ts: float) -> tuple[str, float]:
    if not pub_date:
        return "", 999.0
    try:
        dt = email.utils.parsedate_to_datetime(pub_date)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        hrs = max(0.0, (now_ts - dt.timestamp()) / 3600.0)
        if hrs < 1.0:
            return f"{max(1, int(hrs * 60))}m ago", hrs
        if hrs < 24.0:
            return f"{int(hrs)}h ago", hrs
        return f"{int(hrs / 24)}d ago", hrs
    except Exception:
        return "", 999.0


def fetch_asset_news(symbol: str, cfg: dict, max_items: int = 4) -> dict:
    """Fetch recent headlines via Google News RSS (0 API key) and classify sentiment."""
    bcfg = cfg.get("briefing", {})
    tpl = bcfg.get("gnews_rss", "https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en")
    query = NEWS_QUERIES.get(symbol, f"{symbol} crypto when:3d")
    url = tpl.format(query=urllib.parse.quote_plus(query))

    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "application/rss+xml, application/xml, text/xml, */*",
    })
    with urllib.request.urlopen(req, timeout=10, context=_ssl_context()) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    now_ts = time.time()
    seen_titles: set[str] = set()
    items: list[dict] = []

    rel_terms = RELEVANCE_TERMS.get(symbol)
    for node in root.findall(".//item"):
        raw_title = (node.findtext("title") or "").strip()
        if not raw_title or any(bad.lower() in raw_title.lower() for bad in JUNK_TITLE_SUBSTRS):
            continue
        # Google News appends " - Source Name" at the end of title
        source = (node.findtext("source") or "").strip()
        clean_title = raw_title
        if " - " in raw_title:
            head, tail = raw_title.rsplit(" - ", 1)
            if len(tail) <= 45:
                clean_title = head.strip()
                if not source:
                    source = tail.strip()
        if rel_terms and not any(t in clean_title.lower() for t in rel_terms):
            continue
        norm = re.sub(r"[^a-z0-9]+", "", clean_title.lower())[:48]
        if norm in seen_titles:
            continue
        seen_titles.add(norm)

        pub = node.findtext("pubDate") or ""
        age_str, age_h = _age_label(pub, now_ts)
        sent_label, sent_score = score_headline_sentiment(clean_title)
        items.append({
            "title": clean_title,
            "source": source or "News",
            "url": (node.findtext("link") or "").strip(),
            "age": age_str,
            "age_hours": round(age_h, 1),
            "sentiment": sent_label,
            "score": sent_score,
        })
        if len(items) >= 12:
            break

    items.sort(key=lambda x: x["age_hours"])
    top = items[:max_items]
    total_score = sum(x["score"] for x in items[:8])
    bull_n = sum(1 for x in items[:8] if x["sentiment"] == "bullish")
    bear_n = sum(1 for x in items[:8] if x["sentiment"] == "bearish")

    if total_score >= 2:
        overall, tone = "BULLISH NEWS", "green"
    elif total_score <= -2:
        overall, tone = "BEARISH NEWS", "red"
    else:
        overall, tone = "MIXED / NEUTRAL", "amber"

    return {
        "symbol": symbol,
        "sentiment_label": overall,
        "sentiment_tone": tone,
        "bull_count": bull_n,
        "bear_count": bear_n,
        "net_score": total_score,
        "items": top,
    }
