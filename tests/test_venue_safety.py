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



def _kamino(titles, **kw):
    meta = next(v for v in VENUES if v["id"] == "kamino_rockaway")
    return evaluate_venue_safety(meta, tvl_series=kw.pop("tvl", [869_000_000.0] * 25),
                                 news_items=[{"title": t} for t in titles], usdc_price=0.9998, **kw)


PROBES = [
    "Kamino co-founder says protocol blocked 49,605 exploit probes in seven days - Crypto Briefing",
    "Founder of Kamino Responds to 49k Exploit Probes, Calls - Cryptonews.net",
    "Kamino Reports Blocking 49,605 Exploit Probes in Seven Days - Crypto Economy",
]


def test_blocked_attacks_do_not_raise_an_alarm():
    v = _kamino(PROBES)
    assert v["severity"] == "OK" and v["news"]["defended_count"] == 3
    assert evaluate_alert_triggers({"venue_safety": {"venues": [v]}}) == []
    # Berita tetap kelihatan, dan sinyal keras tetap menang.
    assert [i["severity"] for i in v["news"]["items"]] == ["INFO"] * 3
    assert _kamino(PROBES, tvl=[869e6] * 24 + [600e6])["severity"] == "CRITICAL"


def test_real_incidents_stay_critical_despite_defensive_words():
    for t in (
        "Kamino blocks withdrawals after exploit",
        "Kamino blocked user withdrawals amid hack",
        "Kamino fails to prevent exploit",
        "Kamino exploit drained $5M before attacker was blocked",
        "Kamino stops hack but $3M stolen",
        "Kamino hacked, team blocks second exploit",
        "Kamino pauses markets, blocked exploit under review",
        "Kamino exploit probe widens",
    ):
        res = classify_news_headlines([{"title": t}], ["kamino"])
        assert res["critical_count"] == 1, t


def test_withdrawal_queue_headlines_raise_a_warning():
    queue = [
        "Kamino Commodity Yield Vault Faces Redemption Backlog, Users May Have to Wait Until February Next Year - WEEX",
        "Kamino recalls $19 million in commodity trading loans after redemptions top USDC buffer - Crypto Briefing",
        "Kamino Recalls $19 Million in Loans as Redemptions Exceed Buffer - TOKENPOST",
        "Kamino Vault Queues Redemptions After Demand Exceeds Cash Buffer - TOKENPOST",
        "Kamino Seeks $19 Million Repayment as Vault Redemptions Queue - TOKENPOST",
    ]
    for t in queue:
        assert classify_news_headlines([{"title": t}], ["kamino"])["liquidity_count"] == 1, t
    v = _kamino(PROBES + queue)
    assert v["severity"] == "WARNING" and v["red_flags"] == []
    assert "Antrean penarikan (5)" in v["warnings"][0] and "Redemption Backlog" in v["warnings"][0]
    both = _kamino(["Kamino hacked, funds stolen", "Kamino exploited for $9M"] + queue)
    assert both["severity"] == "CRITICAL" and any("Antrean" in w for w in both["warnings"])


def test_kamino_market_reserves_and_thresholds():
    import json

    from cryptomonitor import wire_desk
    from cryptomonitor.venue_safety import _fetch_kamino_market, _match_vault

    meta = next(v for v in VENUES if v["id"] == "kamino_rockaway")

    def row(asset, supply, borrow, b_apy="0.0566"):
        return {"liquidityToken": asset, "totalSupplyUsd": str(supply), "totalBorrowUsd": str(borrow),
                "supplyApy": "0.0397", "borrowApy": b_apy}

    def fetch(rows):
        with patch("cryptomonitor.venue_safety._fetch_bytes", return_value=json.dumps(rows).encode()):
            return _fetch_kamino_market(meta)

    got = fetch([row("USDC", 73.6e6, 63.6e6), row("USDC", 10, 10), row("SOL", 157e6, 139e6), row("JUP", 1, 1)])
    assert [r["asset"] for r in got] == ["SOL", "USDC"]
    assert got[1]["utilization_pct"] == 86.41 and got[1]["available_usd"] == 10e6 and got[1]["borrow_apy"] == 5.66
    assert fetch({"error": "x"}) == [] and fetch([{"liquidityToken": "USDC"}]) == []
    assert _fetch_kamino_market(next(v for v in VENUES if v["id"] == "bybit")) == []

    # Utilisasi 86-95% itu normal di market ini.
    for used in (86.4e6, 95e6):
        assert _kamino([], market=fetch([row("USDC", 100e6, used)]))["severity"] == "OK"
    tight = _kamino([], market=fetch([row("USDC", 100e6, 98e6, "0.34")]))
    assert tight["severity"] == "WARNING" and len(tight["warnings"]) == 2 and "$2.0M" in tight["warnings"][0]
    tight["news"]["items"] = [{"title": "x"}]
    view = wire_desk.venues_view({"venue_safety": {"usdc_price": 0.9998, "venues": [tight]}})[0]
    assert not view["headline_only"] and view["market"][0]["asset"] == "USDC"

    pools = [{"project": "kamino-lend", "symbol": "USDC", "poolMeta": m, "tvlUsd": t, "apy": 1}
             for m, t in (("RockawayX RWA USDC", 17e6), ("SOL/BTC Market", 10e6))]
    assert _match_vault(pools, meta)["pool_meta"] == "SOL/BTC Market"
