"""Venue Safety & Bank-Run Early Warning Monitor (stdlib only, 0 API keys).

Monitors user's stablecoin & custody venues:
1. HyperLend / Hyperliquid Earn USDC
2. Kamino Overall + SOL/BTC Market (lend/borrow reserves)
3. Bybit (CEX Custody)
Plus cross-venue USDC Peg Health.

Detects 6 red-flag signals (all fail-open):
- Abnormal TVL drop (1D %, 7D %, and 30D daily-return Z-score)
- Lending vault APY / utilization crunch (withdrawal freeze risk)
- Active exploit/hack match in DeFiLlama Hacks feed (14D window)
- Targeted incident / bad-news RSS hits (hack, drain, halt, bad debt, default, etc.)
- USDC peg deviation (< $0.995 WARNING, < $0.990 CRITICAL)
- Composite verdict: SAFE / NORMAL | WATCH / REDUCE | EXIT / WITHDRAW NOW
"""
from __future__ import annotations

import email.utils
import json
import math
import re
import ssl
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any

CRITICAL_NEWS_KW = (
    "hack", "hacked", "exploit", "exploited", "drained", "drain",
    "insolvent", "insolvency", "bankrupt", "bank run", "bad debt",
    "withdrawal suspended", "withdrawals suspended", "withdrawals halted",
    "withdrawals paused", "withdrawal freeze", "funds frozen", "depeg",
    "rug pull", "security breach",
)
WARNING_NEWS_KW = (
    "outflow", "vulnerability", "redemption delay", "curator", "default",
    "outage", "halted", "paused", "lawsuit", "sec ", "regulator",
    "liquidation cascade", "oracle", "panic", "warning",
)
RETROSPECTIVE_NEWS_KW = (
    "2025", "2024", "anniversary", "lessons from", "post-mortem", "postmortem",
    "aftermath", "suspect", "arrest", "arrested", "launder", "laundered",
    "recovered", "trial", "sentenced", "indicted", "recap", "look back",
)

# Serangan yang digagalkan bukan insiden. Pola sengaja sempit: kata kerjanya harus kena ke serangannya,
# supaya "blocks withdrawals after exploit" tetap kritis.
_ATTACK = r"(?:exploit|hack|hacking|attack)"
_FOILED = r"(?:block|thwart|foil|prevent|repel|stop)(?:s|ed|ing|led|ling|ped|ping)?"
DEFENDED_NEWS_RE = re.compile(
    rf"\b{_FOILED}\s+(?:(?!after\b|amid\b|following\b|withdraw|redemption|deposit|user|fund)\S+\s+){{0,3}}{_ATTACK}s?\b"
    rf"|\b{_ATTACK}\s+attempts?\s+(?:(?:is|was|were|been)\s+)?{_FOILED}\b"
    rf"|\d[\d,.]*k?\s+{_ATTACK}\s+(?:probes|attempts)\b"
)
# Kalau judulnya juga menyebut kerugian atau pertahanan yang gagal, jangan diredam.
DEFENDED_VETO_RE = re.compile(
    r"\b(?:fail\w*|unable|could not|couldn't|cannot|did not|didn't|not|stolen|steals?|stole|lost|loss|losses|loses?"
    r"|succe\w+|breach\w*|suspend\w*|paus\w+|halt\w*|fr[eo]ez\w*|frozen|compromis\w+)\b"
)
# Antrean penarikan: risiko likuiditas nyata walau TVL protokol masih terlihat stabil.
_EXIT_REQ = r"(?:redemptions?|withdrawals?)"
_STUCK = r"(?:backlog|queue[sd]?|queuing|delay(?:s|ed)?|exceed(?:s|ed)?|tops?|topped|gated?|limit(?:s|ed)?)"
LIQUIDITY_NEWS_RE = re.compile(
    rf"\b{_EXIT_REQ}\b(?:\W+\w+){{0,3}}?\W+{_STUCK}\b|\b{_STUCK}\b(?:\W+\w+){{0,2}}?\W+{_EXIT_REQ}\b"
)

VENUES: list[dict[str, Any]] = [
    {
        "id": "hyperlend_usdc",
        "name": "HyperLend / Hyperliquid Earn USDC",
        "kind": "DeFi Lending",
        "asset": "USDC",
        "llama_slugs": ["hyperlend-pooled", "hyperlend", "hyperliquid-bridge", "hyperliquid"],
        "yield_projects": ["hyperlend-pooled", "hyperlend", "hyperliquid"],
        "yield_kw": ["usdc"],
        "hack_kw": ["hyperlend", "hyperliquid"],
        "news_query": "(HyperLend OR \"Hyperliquid Earn\" OR Hyperliquid) (hack OR exploit OR \"bad debt\" OR pause OR outflow OR withdraw)",
        "red_flag_guide": [
            "Utilization USDC > 90% (antrian withdraw / tidak bisa tarik instan)",
            "Penurunan TVL 1H <= -8% atau Z-score <= -2.2 (bank run dini)",
            "Bad debt akibat crash kolateral HYPE/BTC atau oracle macet",
            "Pause smart contract / insiden bridge HyperEVM",
        ],
    },
    {
        "id": "kamino_rockaway",
        "name": "Kamino Overall + SOL/BTC Market",
        "kind": "DeFi Lending",
        "asset": "USDC",
        "llama_slugs": ["kamino-lend", "kamino"],
        "yield_projects": ["kamino-lend", "kamino-liquidity", "kamino"],
        "yield_kw": ["usdc", "sol/btc market"],
        "vault_prefer": ["sol/btc market"],
        "kamino_market": "7u3HeHxYDLhnCoErrtycNokbQYbWGzLs6JSDqGAv5PfF",
        "market_assets": ["SOL", "USDC", "cbBTC"],
        "hack_kw": ["kamino", "rockaway"],
        "news_query": "(Kamino OR RockawayX) (hack OR exploit OR \"bad debt\" OR default OR freeze OR redemption OR outflow)",
        "red_flag_guide": [
            "TVL Kamino overall turun mendadak (1H <= -8% atau Z-score <= -2.2)",
            "Utilisasi SOL/USDC di SOL/BTC Market >= 97% (susah tarik instan)",
            "Bunga pinjam SOL/USDC >= 15% (posisi borrow mendadak mahal)",
            "Bad debt dari volatilitas kolateral Solana atau oracle stale",
        ],
    },
    {
        "id": "bybit",
        "name": "Bybit (CEX Custody)",
        "kind": "CEX",
        "asset": "USDC / Spot",
        "llama_slugs": ["bybit"],
        "yield_projects": [],
        "yield_kw": [],
        "hack_kw": ["bybit"],
        "news_query": "Bybit (hack OR exploit OR withdrawal OR halted OR insolvent OR outflow OR freeze OR \"bank run\")",
        "red_flag_guide": [
            "Net outflow CEX/Proof-of-Reserves mendadak (1H <= -8% atau Z-score <= -2.2)",
            "Insiden hot/cold wallet hack atau perpanjangan maintenance withdraw",
            "Pembekuan regulator / rumor insolvensi atau bank run",
            "Depeg stablecoin cadangan (USDC/USDT < $0.995)",
        ],
    },
]


# Batas khusus SOL/BTC Market, dari data per jam 25 Sep - 25 Des 2026: utilisasi USDC median 90%, p95 95,7%,
# p99 98,8%; bunga pinjam USDC p95 12%, p99 34%. Batas umum 85/92% bakal bunyi hampir tiap hari di sini.
MARKET_UTIL_WARN = 97.0
MARKET_BORROW_APY_WARN = 15.0


def _fetch_bytes(url: str, timeout: float = 8.0) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "*/*",
        },
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return resp.read()


def _fetch_json(url: str, timeout: float = 8.0) -> Any:
    return json.loads(_fetch_bytes(url, timeout=timeout).decode("utf-8"))


def evaluate_tvl_series(tvls: list[float]) -> dict[str, Any]:
    """Analyze a daily TVL series for abnormal 1D/7D drops and 30D Z-score anomalies."""
    vals = [float(x) for x in (tvls or []) if x is not None and math.isfinite(float(x)) and float(x) > 0]
    if not vals:
        return {
            "available": False,
            "tvl_usd": None,
            "chg_1d_pct": None,
            "chg_7d_pct": None,
            "zscore_1d": None,
            "tvl_critical": False,
            "tvl_warning": False,
        }

    latest = vals[-1]
    chg_1d = round(((latest - vals[-2]) / vals[-2]) * 100.0, 2) if len(vals) >= 2 else None
    chg_7d = round(((latest - vals[-8]) / vals[-8]) * 100.0, 2) if len(vals) >= 8 else (
        round(((latest - vals[0]) / vals[0]) * 100.0, 2) if len(vals) >= 2 else None
    )

    z_1d = None
    if len(vals) >= 10 and chg_1d is not None:
        win = vals[-31:]
        rets = [((win[i] - win[i - 1]) / win[i - 1]) * 100.0 for i in range(1, len(win))]
        hist = rets[:-1]
        if len(hist) >= 6:
            sd = statistics.pstdev(hist)
            mu = statistics.fmean(hist)
            z_1d = round((rets[-1] - mu) / sd, 2) if sd > 1e-6 else 0.0

    tvl_critical = bool(
        (chg_1d is not None and chg_1d <= -15.0)
        or (chg_7d is not None and chg_7d <= -30.0)
        or (z_1d is not None and z_1d <= -3.0 and chg_1d is not None and chg_1d <= -5.0)
    )
    tvl_warning = bool(
        not tvl_critical
        and (
            (chg_1d is not None and chg_1d <= -8.0)
            or (chg_7d is not None and chg_7d <= -18.0)
            or (z_1d is not None and z_1d <= -2.2 and chg_1d is not None and chg_1d <= -3.5)
        )
    )

    return {
        "available": True,
        "tvl_usd": round(latest, 2),
        "chg_1d_pct": chg_1d,
        "chg_7d_pct": chg_7d,
        "zscore_1d": z_1d,
        "tvl_critical": tvl_critical,
        "tvl_warning": tvl_warning,
    }


def classify_news_headlines(headlines: list[dict[str, Any]], venue_kw: list[str]) -> dict[str, Any]:
    """Scan recent headlines for venue-linked critical/warning red-flag incidents.

    Foiled attacks are kept as INFO and never raise an alarm. Withdrawal queues are WARNING and listed first.
    """
    liq_hits: list[dict[str, Any]] = []
    info_hits: list[dict[str, Any]] = []
    crit_hits: list[dict[str, Any]] = []
    warn_hits: list[dict[str, Any]] = []
    v_kws = [k.lower() for k in venue_kw if k]

    for item in headlines or []:
        title = str(item.get("title") or "").strip()
        low = title.lower()
        if not title:
            continue
        if v_kws and not any(k in low for k in v_kws):
            continue
        matched_crit = [k for k in CRITICAL_NEWS_KW if k in low]
        matched_warn = [k for k in WARNING_NEWS_KW if k in low]
        is_retro = any(k in low for k in RETROSPECTIVE_NEWS_KW)
        defended = (
            matched_crit
            and set(matched_crit) <= {"hack", "exploit"}
            and DEFENDED_NEWS_RE.search(low)
            and not DEFENDED_VETO_RE.search(low)
        )
        liquidity = LIQUIDITY_NEWS_RE.search(low)
        if defended and not liquidity:
            info_hits.append({**item, "severity": "INFO", "matched": matched_crit[:3]})
        elif matched_crit and not is_retro and not defended:
            crit_hits.append({**item, "severity": "CRITICAL", "matched": matched_crit[:3]})
        elif liquidity and not is_retro:
            liq_hits.append({**item, "severity": "WARNING", "matched": [liquidity.group(0)]})
        elif matched_crit or matched_warn:
            warn_hits.append({**item, "severity": "WARNING", "matched": (matched_crit or matched_warn)[:3]})

    return {
        "critical_count": len(crit_hits),
        "warning_count": len(liq_hits) + len(warn_hits),
        "liquidity_count": len(liq_hits),
        "defended_count": len(info_hits),
        "items": (crit_hits + liq_hits + warn_hits + info_hits)[:5],
    }


def evaluate_venue_safety(
    venue_meta: dict[str, Any],
    *,
    tvl_series: list[float] | None = None,
    vault_info: dict[str, Any] | None = None,
    recent_hacks: list[dict[str, Any]] | None = None,
    news_items: list[dict[str, Any]] | None = None,
    usdc_price: float | None = None,
    market: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Combine TVL anomaly, vault crunch, hacks, bad news, and USDC peg into a clear action verdict."""
    tvl_eval = evaluate_tvl_series(tvl_series or [])
    news_eval = classify_news_headlines(news_items or [], venue_meta.get("hack_kw") or [])
    hacks = list(recent_hacks or [])
    vault = vault_info if isinstance(vault_info, dict) else {}

    red_flags: list[str] = []
    warnings: list[str] = []

    if hacks:
        red_flags.append(f"ACTIVE HACK/EXPLOIT ({len(hacks)}): {hacks[0].get('name', '?')}")
    if tvl_eval["tvl_critical"]:
        red_flags.append(
            f"TVL DROP EKSTREM: 1H {tvl_eval['chg_1d_pct']}% · 7H {tvl_eval['chg_7d_pct']}% · Z={tvl_eval['zscore_1d']}"
        )
    elif tvl_eval["tvl_warning"]:
        warnings.append(
            f"TVL Outflow Abnormal: 1H {tvl_eval['chg_1d_pct']}% · 7H {tvl_eval['chg_7d_pct']}% · Z={tvl_eval['zscore_1d']}"
        )

    if news_eval["critical_count"] > 0:
        top_t = news_eval["items"][0]["title"][:110]
        if tvl_eval["tvl_warning"] or tvl_eval["tvl_critical"] or news_eval["critical_count"] >= 2:
            red_flags.append(f"BAD NEWS KRITIS ({news_eval['critical_count']}): {top_t}")
        else:
            warnings.append(f"Headline Kritis (verifikasi): {top_t}")
    if news_eval["liquidity_count"] > 0:
        liq_t = next((i["title"] for i in news_eval["items"] if LIQUIDITY_NEWS_RE.search(i["title"].lower())), "")
        warnings.append(f"Antrean penarikan ({news_eval['liquidity_count']}), cek vault lo kena atau nggak: {liq_t[:100]}")
    elif news_eval["critical_count"] == 0 and news_eval["warning_count"] > 0:
        warnings.append(f"Berita Risiko ({news_eval['warning_count']}): {news_eval['items'][0]['title'][:100]}")

    v_apy = vault.get("apy")
    v_util = vault.get("utilization_pct")
    if v_util is not None and float(v_util) >= 92.0:
        red_flags.append(f"Utilization {float(v_util):.1f}% >= 92% (risiko antrian withdraw!)")
    elif v_util is not None and float(v_util) >= 85.0:
        warnings.append(f"Utilization tinggi {float(v_util):.1f}%")
    if v_apy is not None and float(v_apy) >= 35.0:
        warnings.append(f"APY USDC spike abnormal ({float(v_apy):.1f}%) — cek likuiditas penarikan")

    for r in market or []:
        if r["utilization_pct"] >= MARKET_UTIL_WARN:
            warnings.append(
                f"{r['asset']} kepakai {r['utilization_pct']:.1f}%, sisa likuiditas ${r['available_usd'] / 1e6:,.1f}M: tarik dana bisa ketahan"
            )
        if r["borrow_apy"] >= MARKET_BORROW_APY_WARN:
            warnings.append(f"Bunga pinjam {r['asset']} naik ke {r['borrow_apy']:.1f}%")

    if usdc_price is not None and usdc_price < 0.990:
        red_flags.append(f"USDC DEPEG KRITIS: ${usdc_price:.4f}")
    elif usdc_price is not None and usdc_price < 0.995:
        warnings.append(f"USDC peg melemah: ${usdc_price:.4f}")

    if red_flags:
        status = "EXIT / WITHDRAW NOW"
        tone = "red"
        severity = "CRITICAL"
        action = "Segera tarik dana ke cold wallet / aset aman sampai insiden & arus keluar terkonfirmasi selesai."
    elif warnings:
        status = "WATCH / REDUCE"
        tone = "amber"
        severity = "WARNING"
        action = "Cek sumber berita & likuiditas withdraw; pertimbangkan kurangi eksposur 30–50% jika outflow berlanjut."
    else:
        status = "SAFE / NORMAL"
        tone = "green"
        severity = "OK"
        action = "TVL stabil, peg USDC aman, tidak ada insiden kritis terdeteksi."

    return {
        "id": venue_meta["id"],
        "name": venue_meta["name"],
        "kind": venue_meta["kind"],
        "asset": venue_meta["asset"],
        "status": status,
        "tone": tone,
        "severity": severity,
        "action": action,
        "tvl": tvl_eval,
        "vault": vault,
        "market": list(market or []),
        "hacks": hacks,
        "news": news_eval,
        "red_flags": red_flags,
        "warnings": warnings,
        "red_flag_guide": venue_meta.get("red_flag_guide") or [],
    }


def _extract_tvl_series(data: dict[str, Any]) -> list[float]:
    tvl_arr = data.get("tvl") or []
    if isinstance(tvl_arr, list) and tvl_arr:
        vals = [
            float(p["totalLiquidityUSD"])
            for p in tvl_arr
            if isinstance(p, dict) and p.get("totalLiquidityUSD") is not None
        ]
        if vals:
            return vals
    # Fallback: aggregate chainTvls daily series (skipping borrowed/staking/pool2)
    chain_tvls = data.get("chainTvls") or {}
    if isinstance(chain_tvls, dict):
        by_date: dict[int, float] = {}
        for cname, cdata in chain_tvls.items():
            low = str(cname).lower()
            if any(skip in low for skip in ("borrowed", "staking", "pool2", "vesting", "offers")):
                continue
            arr = (cdata or {}).get("tvl") if isinstance(cdata, dict) else None
            if not isinstance(arr, list):
                continue
            for p in arr:
                if isinstance(p, dict) and p.get("date") is not None and p.get("totalLiquidityUSD") is not None:
                    d = int(p["date"])
                    by_date[d] = by_date.get(d, 0.0) + float(p["totalLiquidityUSD"])
        if by_date:
            return [by_date[d] for d in sorted(by_date)]
    return []


def _fetch_protocol_tvl_series(slugs: list[str], timeout: float = 12.0) -> tuple[str | None, list[float]]:
    for slug in slugs:
        try:
            data = _fetch_json(f"https://api.llama.fi/protocol/{urllib.parse.quote(slug)}", timeout=timeout)
            if isinstance(data, dict):
                vals = _extract_tvl_series(data)
                if vals:
                    return slug, vals
        except Exception:
            continue
    # Lightweight fallback: /tvl/<slug> returns a single current TVL float (~12 bytes)
    light_to = min(timeout, 6.0)
    for slug in slugs:
        try:
            raw = _fetch_bytes(f"https://api.llama.fi/tvl/{urllib.parse.quote(slug)}", timeout=light_to).decode("utf-8").strip()
            val = float(raw)
            if math.isfinite(val) and val > 0:
                return slug, [val]
        except Exception:
            continue
    return None, []


def _fetch_usdc_peg(timeout: float = 8.0) -> float | None:
    try:
        data = _fetch_json("https://coins.llama.fi/prices/current/coingecko:usd-coin", timeout=timeout)
        px = ((data.get("coins") or {}).get("coingecko:usd-coin") or {}).get("price")
        if px is not None:
            return round(float(px), 5)
    except Exception:
        pass
    try:
        data = _fetch_json("https://api.coinbase.com/v2/prices/USDC-USD/spot", timeout=min(timeout, 6.0))
        amt = (data.get("data") or {}).get("amount")
        if amt is not None:
            return round(float(amt), 5)
    except Exception:
        pass
    try:
        data = _fetch_json("https://api.kraken.com/0/public/Ticker?pair=USDCUSD", timeout=min(timeout, 6.0))
        res = data.get("result") or {}
        if res:
            first = next(iter(res.values()))
            c = (first.get("c") or [None])[0]
            if c is not None:
                return round(float(c), 5)
    except Exception:
        pass
    return None


def _fetch_recent_hacks(days: int = 14, timeout: float = 8.0) -> list[dict[str, Any]]:
    cutoff = time.time() - days * 86400
    try:
        rows = _fetch_json("https://api.llama.fi/hacks", timeout=timeout)
        if not isinstance(rows, list):
            return []
        recent = []
        for h in rows:
            ts = h.get("date")
            if ts is not None and float(ts) >= cutoff:
                recent.append({
                    "name": str(h.get("name") or ""),
                    "amount_usd": h.get("amount"),
                    "technique": h.get("technique") or "",
                    "date": int(float(ts)),
                })
        return recent
    except Exception:
        return []


def _fetch_google_news_rss(query: str, days: int = 7, timeout: float = 7.0) -> list[dict[str, Any]]:
    url = (
        "https://news.google.com/rss/search?"
        + urllib.parse.urlencode({"q": f"{query} when:{days}d", "hl": "en-US", "gl": "US", "ceid": "US:en"})
    )
    cutoff = time.time() - days * 86400
    try:
        raw = _fetch_bytes(url, timeout=timeout)
        root = ET.fromstring(raw)
        out: list[dict[str, Any]] = []
        for item in root.findall(".//item")[:12]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub = (item.findtext("pubDate") or "").strip()
            ts = None
            if pub:
                try:
                    ts = email.utils.parsedate_to_datetime(pub).timestamp()
                except Exception:
                    ts = None
            if ts is not None and ts < cutoff:
                continue
            if title:
                out.append({"title": title, "link": link, "published": pub})
        return out
    except Exception:
        return []


def _fetch_yield_vaults(timeout: float = 10.0) -> list[dict[str, Any]]:
    try:
        data = _fetch_json("https://yields.llama.fi/pools", timeout=timeout)
        pools = data.get("data") or []
        keep_proj = {"hyperlend-pooled", "hyperlend", "hyperliquid", "kamino-lend", "kamino-liquidity", "kamino"}
        return [p for p in pools if str(p.get("project") or "").lower() in keep_proj]
    except Exception:
        return []


def _fetch_kamino_market(meta: dict[str, Any], timeout: float = 8.0) -> list[dict[str, Any]]:
    """Read-only reserve metrics for the user's Kamino market. Empty list on any failure."""
    if not meta.get("kamino_market"):
        return []
    try:
        rows = _fetch_json(
            f"https://api.kamino.finance/kamino-market/{meta['kamino_market']}/reserves/metrics", timeout=timeout
        )
        best: dict[str, dict[str, Any]] = {}
        for r in rows:
            asset = r.get("liquidityToken")
            if asset not in meta["market_assets"]:
                continue
            nums = [float(r[k]) for k in ("totalSupplyUsd", "totalBorrowUsd", "supplyApy", "borrowApy")]
            supply, borrow, s_apy, b_apy = nums
            if not all(math.isfinite(n) for n in nums) or supply <= 0:
                continue
            if asset in best and best[asset]["supply_usd"] >= supply:
                continue
            best[asset] = {
                "asset": asset,
                "supply_usd": round(supply, 2),
                "borrow_usd": round(borrow, 2),
                "available_usd": round(max(0.0, supply - borrow), 2),
                "utilization_pct": round(borrow / supply * 100.0, 2),
                "supply_apy": round(s_apy * 100.0, 2),
                "borrow_apy": round(b_apy * 100.0, 2),
            }
        return [best[a] for a in meta["market_assets"] if a in best]
    except Exception:
        return []


def _match_vault(pools: list[dict[str, Any]], meta: dict[str, Any]) -> dict[str, Any]:
    projs = {p.lower() for p in (meta.get("yield_projects") or [])}
    if not projs or not pools:
        return {}
    cands = []
    for p in pools:
        if str(p.get("project") or "").lower() not in projs:
            continue
        blob = f"{p.get('symbol', '')} {p.get('poolMeta', '')}".lower()
        if "usdc" not in blob:
            continue
        score = 2 if any(k in blob for k in meta.get("vault_prefer") or []) else 1
        cands.append((score, float(p.get("tvlUsd") or 0.0), p))
    if not cands:
        return {}
    cands.sort(key=lambda x: (-x[0], -x[1]))
    best = cands[0][2]
    return {
        "project": best.get("project"),
        "symbol": best.get("symbol"),
        "pool_meta": best.get("poolMeta") or "",
        "tvl_usd": round(float(best.get("tvlUsd") or 0.0), 2),
        "apy": round(float(best.get("apy") or 0.0), 2),
    }


def fetch_venue_safety(timeout: float = 12.0) -> dict[str, Any]:
    """Fetch live TVL, vaults, hacks, USDC peg, and incident news for all monitored venues in parallel."""
    from concurrent.futures import ThreadPoolExecutor

    fast_to = min(timeout, 8.0)
    with ThreadPoolExecutor(max_workers=8) as ex:
        f_usdc = ex.submit(_fetch_usdc_peg, fast_to)
        f_hacks = ex.submit(_fetch_recent_hacks, 14, fast_to)
        f_yields = ex.submit(_fetch_yield_vaults, timeout)
        f_tvls = {m["id"]: ex.submit(_fetch_protocol_tvl_series, m["llama_slugs"], timeout) for m in VENUES}
        f_news = {m["id"]: ex.submit(_fetch_google_news_rss, m["news_query"], 7, fast_to) for m in VENUES}

        f_market = {m["id"]: ex.submit(_fetch_kamino_market, m, fast_to) for m in VENUES}

        usdc_px = f_usdc.result()
        all_hacks = f_hacks.result()
        yield_pools = f_yields.result()

        venues_out: list[dict[str, Any]] = []
        for meta in VENUES:
            vid = meta["id"]
            slug_used, tvl_series = f_tvls[vid].result()
            h_kws = [k.lower() for k in (meta.get("hack_kw") or [])]
            matched_hacks = [h for h in all_hacks if any(k in h["name"].lower() for k in h_kws)]
            news = f_news[vid].result()
            vault = _match_vault(yield_pools, meta)
            ev = evaluate_venue_safety(
                meta,
                tvl_series=tvl_series,
                vault_info=vault,
                recent_hacks=matched_hacks,
                news_items=news,
                usdc_price=usdc_px,
                market=f_market[vid].result(),
            )
            ev["llama_slug"] = slug_used
            venues_out.append(ev)

    any_crit = any(v["severity"] == "CRITICAL" for v in venues_out)
    any_warn = any(v["severity"] == "WARNING" for v in venues_out)
    overall = "EXIT / WITHDRAW NOW" if any_crit else ("WATCH / REDUCE" if any_warn else "ALL SAFE")
    overall_tone = "red" if any_crit else ("amber" if any_warn else "green")

    return {
        "updated_at": int(time.time()),
        "usdc_price": usdc_px,
        "overall_status": overall,
        "overall_tone": overall_tone,
        "venues": venues_out,
    }
