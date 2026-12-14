"""5-Factor 'Next Meteora S1' Airdrop Alpha Radar (stdlib only, 0 API keys).

Scores pre-TGE and active-season protocols on 5 quantitative factors:
1. Organic Fee Density (0-30 pts): Annualized 30D Fees / TVL (real demand vs empty TVL).
2. Low-Crowding / Dilution Sweet Spot (0-25 pts): Mid-size TVL ($15M-$350M) beats bloated $5B farms.
3. Tokenless / Pre-TGE & Implied Airdrop APR (0-20 pts): (Est. FDV * Airdrop %) / TVL.
4. Zero-Opportunity-Cost LP Synergy (0-15 pts): Earn real LP/Perp yield while farming points.
5. Active-Skill Anti-Sybil Moat (0-10 pts): Fee/volume/active-LP weighted rewards.
"""
from __future__ import annotations

import json
import ssl
import urllib.request
from typing import Any

# Curated seed watchlist of high-synergy LP/Perp/DeFi ecosystems (enriched live via DeFiLlama)
SEED_PROTOCOLS: list[dict[str, Any]] = [
    {
        "slug": "hyperliquid",
        "name": "HyperEVM / Hyperliquid Ecosystem",
        "chain": "HyperEVM",
        "category": "DEX / Perps / LP",
        "tokenless": False,
        "active_season": True,
        "lp_synergy": True,
        "skill_moat": True,
        "est_fdv_m": 2000.0,
        "airdrop_pool_pct": 10.0,
        "fallback_tvl_m": 250.0,
        "fallback_fees_30d_m": 18.0,
        "note": "Ekosistem HyperEVM / HYPE S2+ & native DEX LP — fee organik tinggi, cocok untuk LP aktif.",
    },
    {
        "slug": "lighter",
        "name": "Lighter (Perp DEX)",
        "chain": "Arbitrum / ZK",
        "category": "Perps",
        "tokenless": True,
        "active_season": True,
        "lp_synergy": True,
        "skill_moat": True,
        "est_fdv_m": 1200.0,
        "airdrop_pool_pct": 15.0,
        "fallback_tvl_m": 180.0,
        "fallback_fees_30d_m": 9.0,
        "note": "Orderbook Perp + LLP vault — points berbasis volume & liquidity aktif.",
    },
    {
        "slug": "extended",
        "name": "Extended / Starknet & New Perp DEXs",
        "chain": "Multi-chain",
        "category": "Perps / Vault LP",
        "tokenless": True,
        "active_season": True,
        "lp_synergy": True,
        "skill_moat": True,
        "est_fdv_m": 600.0,
        "airdrop_pool_pct": 15.0,
        "fallback_tvl_m": 85.0,
        "fallback_fees_30d_m": 4.5,
        "note": "TVL masih mid-size (dilusi rendah) dengan vault LP yield nyata.",
    },
    {
        "slug": "meteora",
        "name": "Meteora (Post-S1 / DLMM Campaigns)",
        "chain": "Solana",
        "category": "DLMM LP",
        "tokenless": False,
        "active_season": True,
        "lp_synergy": True,
        "skill_moat": True,
        "est_fdv_m": 1000.0,
        "airdrop_pool_pct": 5.0,
        "fallback_tvl_m": 420.0,
        "fallback_fees_30d_m": 32.0,
        "note": "Benchmark fee-weighted LP — zero opportunity cost karena yield DLMM sudah tinggi.",
    },
]


def score_airdrop_candidate(proto: dict[str, Any]) -> dict[str, Any]:
    """Compute the 5-Factor Airdrop Alpha Score (0-100) and implied Airdrop APR%."""
    tvl_m = max(0.01, float(proto.get("tvl_m") if proto.get("tvl_m") is not None else (proto.get("fallback_tvl_m") or 100.0)))
    fees_30d_m = max(0.0, float(proto.get("fees_30d_m") if proto.get("fees_30d_m") is not None else (proto.get("fallback_fees_30d_m") or 0.0)))
    ann_fee_tvl_pct = round((fees_30d_m * 12.0 / tvl_m) * 100.0, 1)

    # 1. Organic Fee Density (0-30 pts)
    if ann_fee_tvl_pct >= 60.0:
        f_fee = 30
    elif ann_fee_tvl_pct >= 30.0:
        f_fee = 24
    elif ann_fee_tvl_pct >= 12.0:
        f_fee = 16
    elif ann_fee_tvl_pct >= 5.0:
        f_fee = 8
    else:
        f_fee = 2

    # 2. Low-Crowding / Dilution Sweet Spot (0-25 pts)
    if 15.0 <= tvl_m <= 300.0:
        f_dil = 25
    elif 5.0 <= tvl_m < 15.0 or 300.0 < tvl_m <= 750.0:
        f_dil = 18
    elif 750.0 < tvl_m <= 2000.0:
        f_dil = 10
    else:
        f_dil = 4  # either too tiny/risky or over-crowded whale farm

    # 3. Tokenless / Pre-TGE & Implied Airdrop APR (0-20 pts)
    est_fdv_m = float(proto.get("est_fdv_m") or 500.0)
    pool_pct = float(proto.get("airdrop_pool_pct") or 10.0)
    implied_apr = round(((est_fdv_m * (pool_pct / 100.0)) / tvl_m) * 100.0, 1)
    tokenless = bool(proto.get("tokenless"))
    active_season = bool(proto.get("active_season"))
    f_tge = 0
    if tokenless:
        f_tge += 12
    elif active_season:
        f_tge += 7
    if implied_apr >= 40.0:
        f_tge += 8
    elif implied_apr >= 20.0:
        f_tge += 5
    elif implied_apr >= 10.0:
        f_tge += 3

    # 4. Zero-Opportunity-Cost LP Synergy (0-15 pts)
    f_syn = 15 if proto.get("lp_synergy") else 4

    # 5. Active-Skill Anti-Sybil Moat (0-10 pts)
    f_moat = 10 if proto.get("skill_moat") else 3

    total = min(100, f_fee + f_dil + f_tge + f_syn + f_moat)
    if total >= 80:
        tier = "S-TIER · METEORA-LIKE"
        tone = "green"
    elif total >= 65:
        tier = "A-TIER · STRONG FARM"
        tone = "blue"
    elif total >= 50:
        tier = "B-TIER · WATCHLIST"
        tone = "amber"
    else:
        tier = "C-TIER · DILUTED / SKIP"
        tone = "neutral"

    return {
        "slug": proto.get("slug") or "",
        "name": proto.get("name") or proto.get("slug") or "?",
        "chain": proto.get("chain") or "Multi-chain",
        "category": proto.get("category") or "DeFi",
        "tokenless": tokenless,
        "tvl_m": round(tvl_m, 1),
        "fees_30d_m": round(fees_30d_m, 2),
        "ann_fee_tvl_pct": ann_fee_tvl_pct,
        "implied_airdrop_apr_pct": implied_apr,
        "score": total,
        "tier": tier,
        "tone": tone,
        "breakdown": {
            "fee_density": f_fee,
            "low_dilution": f_dil,
            "tge_implied_apr": f_tge,
            "lp_synergy": f_syn,
            "skill_moat": f_moat,
        },
        "note": proto.get("note") or "",
    }


def _fetch_json(url: str, timeout: float = 8.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "bojjifomo-desk/1.0", "Accept": "application/json"})
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_airdrop_radar(timeout: float = 8.0) -> dict[str, Any]:
    """Enrich seed protocols + discover top tokenless high-fee protocols via DeFiLlama (fail-open)."""
    live_tvl: dict[str, dict[str, Any]] = {}
    live_fees: dict[str, float] = {}
    live_ok = False

    try:
        protos = _fetch_json("https://api.llama.fi/protocols", timeout=timeout)
        if isinstance(protos, list):
            live_ok = True
            for p in protos:
                slug = str(p.get("slug") or "").lower()
                if slug:
                    live_tvl[slug] = p
    except Exception:
        pass

    try:
        fees_resp = _fetch_json(
            "https://api.llama.fi/overview/fees?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true",
            timeout=timeout,
        )
        for p in (fees_resp.get("protocols") or []):
            slug = str(p.get("slug") or "").lower()
            f30 = p.get("total30d")
            if slug and f30 is not None:
                try:
                    live_fees[slug] = float(f30) / 1e6
                except (TypeError, ValueError):
                    pass
    except Exception:
        pass

    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()

    # 1. Enrich curated watchlist
    for base in SEED_PROTOCOLS:
        slug = base["slug"].lower()
        seen.add(slug)
        item = dict(base)
        lp = live_tvl.get(slug)
        if lp and lp.get("tvl"):
            try:
                item["tvl_m"] = float(lp["tvl"]) / 1e6
            except (TypeError, ValueError):
                pass
        if slug in live_fees:
            item["fees_30d_m"] = live_fees[slug]
        candidates.append(score_airdrop_candidate(item))

    # 2. Auto-discover tokenless DeFiLlama protocols with real fees & mid-size TVL
    if live_tvl and live_fees:
        discovered = []
        for slug, p in live_tvl.items():
            if slug in seen:
                continue
            if p.get("symbol") not in (None, "", "-"):
                continue  # already has a token
            cat = str(p.get("category") or "")
            if not any(k in cat.lower() for k in ("dex", "derivative", "perp", "liquidity", "yield", "lending")):
                continue
            try:
                tvl_m = float(p.get("tvl") or 0.0) / 1e6
            except (TypeError, ValueError):
                continue
            f30_m = live_fees.get(slug, 0.0)
            if tvl_m < 10.0 or tvl_m > 1000.0 or f30_m < 0.5:
                continue
            is_lp = any(k in cat.lower() for k in ("dex", "liquidity", "derivative", "perp"))
            discovered.append(score_airdrop_candidate({
                "slug": slug,
                "name": p.get("name") or slug,
                "chain": p.get("chain") or "Multi-chain",
                "category": cat,
                "tokenless": True,
                "active_season": True,
                "lp_synergy": is_lp,
                "skill_moat": is_lp,
                "est_fdv_m": max(200.0, f30_m * 12.0 * 15.0),  # conservative 15x annualized fee FDV
                "airdrop_pool_pct": 10.0,
                "tvl_m": tvl_m,
                "fees_30d_m": f30_m,
                "note": "Auto-discovered Pre-TGE protocol via DeFiLlama (real 30D fees + mid-size TVL).",
            }))
        discovered.sort(key=lambda x: -x["score"])
        candidates.extend(discovered[:6])

    candidates.sort(key=lambda x: (-x["score"], -x["ann_fee_tvl_pct"]))
    return {
        "live_enriched": live_ok,
        "count": len(candidates),
        "items": candidates[:10],
    }
