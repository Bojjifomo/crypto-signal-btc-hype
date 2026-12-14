"""Unit & integration tests for bottom_outlier.py and airdrop_radar.py."""
from __future__ import annotations

from unittest.mock import patch

from cryptomonitor.airdrop_radar import fetch_airdrop_radar, score_airdrop_candidate
from cryptomonitor.bottom_outlier import (
    compute_rsi,
    compute_zscore,
    detect_bullish_divergence,
    evaluate_bottom_outlier,
    simulate_average_down,
)
from cryptomonitor.briefing_alerts import evaluate_alert_triggers


def test_rsi_divergence_and_zscore():
    # Steady drop -> low RSI
    closes = [100 - i * 2.0 for i in range(25)]
    rsis = compute_rsi(closes)
    assert rsis and rsis[-1] < 20.0

    # Bullish divergence: price lower low, RSI higher low
    div_closes = [100, 95, 90, 85, 80, 86, 90, 88, 84, 79, 82, 85]
    div_rsis = [50, 40, 32, 26, 22, 34, 42, 38, 35, 30, 36, 40]
    assert detect_bullish_divergence(div_closes, div_rsis, lookback=12) is True

    # Negative funding outlier z-score
    f_hist = [8.0, 9.0, 7.5, 8.5, 10.0, 9.5, 8.0, 7.0, 8.5, -35.0]
    z = compute_zscore(f_hist)
    assert z is not None and z <= -2.5


def test_bottom_outlier_vs_falling_knife():
    # Falling knife: -8% drop with positive funding, normal volume, no divergence -> WAIT
    knife = evaluate_bottom_outlier(
        "HYPE",
        {"change_24h": -8.5, "funding_apr": 12.0, "drawdown_pct": 18.0},
        volumes=[100] * 20 + [110],
        funding_history=[10.0] * 10 + [12.0],
    )
    assert knife["knife_warning"] is True
    assert knife["is_outlier_bottom"] is False
    assert knife["verdict"] == "FALLING KNIFE · WAIT"

    # Extreme bottom outlier: extreme negative funding z-score + 3.5x selling volume climax + oversold RSI + deep discount
    closes = [100 - i * 1.8 for i in range(22)] + [62.0]
    vols = [100.0] * 20 + [380.0]
    f_hist = [8.0, 9.0, 7.0, 8.5, 9.5, 8.0, 7.5, 9.0, 8.0, -32.0]
    bottom = evaluate_bottom_outlier(
        "BTC",
        {"change_24h": -6.5, "funding_apr": -32.0, "drawdown_pct": 42.0, "range_90d_pos_pct": 6.0},
        closes=closes,
        volumes=vols,
        funding_history=f_hist,
    )
    assert bottom["knife_warning"] is False
    assert bottom["is_outlier_bottom"] is True
    assert bottom["verdict"] == "EXTREME BOTTOM OUTLIER"
    assert bottom["score"] >= 65

    # Alert #11 fires on extreme bottom outlier
    alerts = evaluate_alert_triggers({"bottom_outliers": {"BTC": bottom}})
    assert any(a["key"].startswith("bottom_outlier_btc_") and a["severity"] == "CRITICAL" for a in alerts)


def test_simulate_average_down():
    # Underwater: 100 HYPE @ $40 avg, current price $20 (needs +100% to breakeven)
    sim = simulate_average_down(100.0, 40.0, 20.0, [{"price": 20.0, "usd": 2000.0}])
    assert sim["old_breakeven_gain_pct"] == 100.0
    assert sim["new_qty"] == 200.0
    assert sim["new_avg"] == 30.0
    assert sim["avg_reduction_pct"] == 25.0
    assert sim["new_breakeven_gain_pct"] == 50.0


def test_airdrop_radar_scoring_and_discovery():
    meteora_like = score_airdrop_candidate({
        "slug": "next-dlmm",
        "name": "Next DLMM",
        "tokenless": True,
        "active_season": True,
        "lp_synergy": True,
        "skill_moat": True,
        "tvl_m": 120.0,
        "fees_30d_m": 8.0,
        "est_fdv_m": 800.0,
        "airdrop_pool_pct": 12.0,
    })
    assert meteora_like["score"] >= 85
    assert meteora_like["tier"] == "S-TIER · METEORA-LIKE"

    crowded_farm = score_airdrop_candidate({
        "slug": "bloated-restake",
        "name": "Bloated Restake",
        "tokenless": False,
        "active_season": False,
        "lp_synergy": False,
        "skill_moat": False,
        "tvl_m": 5000.0,
        "fees_30d_m": 1.0,
        "est_fdv_m": 500.0,
        "airdrop_pool_pct": 5.0,
    })
    assert crowded_farm["score"] < 40
    assert crowded_farm["tier"] == "C-TIER · DILUTED / SKIP"

    # Fail-open when DeFiLlama is offline
    with patch("cryptomonitor.airdrop_radar._fetch_json", side_effect=OSError("offline")):
        res = fetch_airdrop_radar()
    assert res["live_enriched"] is False
    assert res["count"] >= 4
    assert res["items"][0]["score"] >= res["items"][-1]["score"]
