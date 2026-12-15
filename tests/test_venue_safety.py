"""Unit & integration tests for cryptomonitor.venue_safety (HyperLend, Kamino/RockawayX, Bybit, USDC peg)."""
from __future__ import annotations

from unittest.mock import patch

from cryptomonitor.briefing_alerts import evaluate_alert_triggers
from cryptomonitor.briefing_conclusions import format_cli_digest
from cryptomonitor.venue_safety import (
    VENUES,
    classify_news_headlines,
    evaluate_tvl_series,
    evaluate_venue_safety,
    fetch_venue_safety,
)


def test_evaluate_tvl_series_normal_vs_abnormal_bankrun():
    # Stable 30D TVL with tiny +-1% noise -> normal
    stable = [100_000_000 * (1.0 + (0.005 if i % 2 == 0 else -0.005)) for i in range(30)]
    ok = evaluate_tvl_series(stable)
    assert ok["available"] is True
    assert ok["tvl_critical"] is False
    assert ok["tvl_warning"] is False

    # Sudden -18% single-day TVL drop -> CRITICAL
    crash = stable + [82_000_000.0]
    crit = evaluate_tvl_series(crash)
    assert crit["tvl_critical"] is True
    assert crit["chg_1d_pct"] <= -15.0
    assert crit["zscore_1d"] is not None and crit["zscore_1d"] <= -3.0

    # Moderate -9% drop on previously calm protocol -> WARNING or CRITICAL via Z-score
    dip = [100_000_000 * (1.0 + (0.02 if i % 2 == 0 else -0.02)) for i in range(29)] + [90_000_000.0]
    w = evaluate_tvl_series(dip)
    assert w["tvl_warning"] or w["tvl_critical"]


def test_classify_news_and_venue_safety_verdicts():
    kamino_meta = next(v for v in VENUES if v["id"] == "kamino_rockaway")
    hl_meta = next(v for v in VENUES if v["id"] == "hyperlend_usdc")
    bybit_meta = next(v for v in VENUES if v["id"] == "bybit")

    # 1. All calm -> SAFE / NORMAL
    calm_tvl = [500_000_000.0] * 25
    safe = evaluate_venue_safety(kamino_meta, tvl_series=calm_tvl, vault_info={"apy": 6.5, "tvl_usd": 25_000_000}, usdc_price=1.0)
    assert safe["status"] == "SAFE / NORMAL"
    assert safe["severity"] == "OK"
    assert safe["red_flags"] == []

    # 2. HyperLend USDC utilization >= 92% -> EXIT / WITHDRAW NOW
    crunch = evaluate_venue_safety(hl_meta, tvl_series=calm_tvl, vault_info={"apy": 42.0, "utilization_pct": 94.5}, usdc_price=1.0)
    assert crunch["status"] == "EXIT / WITHDRAW NOW"
    assert crunch["severity"] == "CRITICAL"

    # 3. Bybit bad news (hack + withdrawal halted) + TVL dip -> EXIT / WITHDRAW NOW
    bad_news = [
        {"title": "Bybit cold wallet exploited, withdrawals suspended temporarily", "link": "https://example.com/1"},
        {"title": "Bybit sees massive bank run outflow after security breach", "link": "https://example.com/2"},
    ]
    news_res = classify_news_headlines(bad_news, bybit_meta["hack_kw"])
    assert news_res["critical_count"] == 2
    bybit_exit = evaluate_venue_safety(bybit_meta, tvl_series=calm_tvl, news_items=bad_news, usdc_price=1.0)
    assert bybit_exit["status"] == "EXIT / WITHDRAW NOW"
    assert bybit_exit["severity"] == "CRITICAL"

    # 4. USDC depeg < $0.990 -> EXIT / WITHDRAW NOW
    depeg = evaluate_venue_safety(kamino_meta, tvl_series=calm_tvl, usdc_price=0.984)
    assert depeg["status"] == "EXIT / WITHDRAW NOW"
    assert any("USDC DEPEG" in rf for rf in depeg["red_flags"])

    # 5. Integration with Alert #12 & CLI Digest
    snap = {
        "settings": {"desk_title": "Test Desk"},
        "week_label": "Mon–Sun",
        "generated_local": "Mon 18:00 WIB",
        "refresh_hours": 6,
        "holdings": {},
        "nvda": {},
        "ihsg": {},
        "venue_safety": {
            "usdc_price": 0.9998,
            "overall_status": "EXIT / WITHDRAW NOW",
            "overall_tone": "red",
            "venues": [safe, crunch, bybit_exit],
        },
        "footer_digest": "ok",
        "conclusions": {"executive": {"posture": "DEFENSIVE", "headline": "Guard", "playbook": []}},
    }
    alerts = evaluate_alert_triggers(snap)
    vs_alerts = [a for a in alerts if a["key"].startswith("venue_safety_")]
    assert len(vs_alerts) == 2  # crunch + bybit_exit (safe produces no alert)
    assert all(a["severity"] == "CRITICAL" for a in vs_alerts)

    digest = format_cli_digest(snap)
    assert "VENUE SAFETY & BANK-RUN GUARD" in digest
    assert "HyperLend" in digest and "Bybit" in digest


def test_fetch_venue_safety_fail_open():
    with patch("cryptomonitor.venue_safety._fetch_bytes", side_effect=OSError("offline")):
        res = fetch_venue_safety()
    assert len(res["venues"]) == 3
    assert res["overall_status"] == "ALL SAFE"


def test_tvl_and_usdc_fallbacks_and_retrospective_news():
    from cryptomonitor.venue_safety import _extract_tvl_series, _fetch_protocol_tvl_series, _fetch_usdc_peg

    # 1. chainTvls fallback when top-level tvl is empty
    series = _extract_tvl_series({
        "tvl": [],
        "chainTvls": {
            "Solana": {"tvl": [{"date": 1, "totalLiquidityUSD": 100.0}, {"date": 2, "totalLiquidityUSD": 120.0}]},
            "Solana-borrowed": {"tvl": [{"date": 1, "totalLiquidityUSD": 999.0}]},
        },
    })
    assert series == [100.0, 120.0]

    # 2. Lightweight /tvl/<slug> fallback when /protocol/ times out
    def fake_bytes(url: str, timeout: float = 8.0) -> bytes:
        if "/protocol/" in url:
            raise TimeoutError("slow protocol json")
        if url.endswith("/tvl/kamino"):
            return b"2150000000.5"
        raise OSError("404")

    with patch("cryptomonitor.venue_safety._fetch_bytes", side_effect=fake_bytes):
        slug, vals = _fetch_protocol_tvl_series(["kamino-lend", "kamino"])
    assert slug == "kamino" and vals == [2150000000.5]

    # 3. USDC peg falls back to Coinbase when DeFiLlama fails
    def fake_usdc(url: str, timeout: float = 8.0) -> bytes:
        if "coins.llama.fi" in url:
            raise TimeoutError("llama timeout")
        return b'{"data":{"amount":"0.9999"}}'

    with patch("cryptomonitor.venue_safety._fetch_bytes", side_effect=fake_usdc):
        assert _fetch_usdc_peg() == 0.9999

    # 4. Retrospective 2025 Bybit hack articles downgrade to WARNING, not CRITICAL
    retro = [
        {"title": "Bybit 2025 hack aftermath: suspects arrested after laundered funds traced"},
        {"title": "Lessons from the 2025 Bybit exploit one year later"},
    ]
    res = classify_news_headlines(retro, ["bybit"])
    assert res["critical_count"] == 0
    assert res["warning_count"] == 2

