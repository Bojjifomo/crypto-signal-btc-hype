"""Unit & integration tests for cryptomonitor.desk_framework and Morning Desk integrations."""
from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from cryptomonitor.briefing_alerts import evaluate_alert_triggers
from cryptomonitor.briefing_conclusions import format_cli_digest
from cryptomonitor.desk_framework import (
    compute_expected_value,
    compute_lp_expectancy,
    compute_priced_in_meter,
    evaluate_bond_regime,
    evaluate_volatility_triage,
    fetch_bond_regime,
    recovery_math,
)
from cryptomonitor.terminal_bridge import _compute_lp_alpha, _read_lp_terminal_dir


def test_bond_regime_classifications():
    # Stress via US10Y >= 4.50
    s1 = evaluate_bond_regime(4.55, 8.0, 105.0, 0.5, 17.0)
    assert s1["label"] == "BOND STRESS (RISK-OFF)"
    assert s1["tone"] == "red" and s1["stress"] is True
    assert s1["lp_range_advice"] == "WIDEN RANGE · NO TIGHT DLMM"

    # Stress via 5d bps >= 20
    s2 = evaluate_bond_regime(4.20, 22.5, 104.0, 0.2, 16.0)
    assert s2["stress"] is True and s2["tone"] == "red"

    # Stress via VIX >= 25
    s3 = evaluate_bond_regime(4.10, 0.0, 103.0, 0.0, 26.2)
    assert s3["stress"] is True

    # Liquidity relief
    r1 = evaluate_bond_regime(4.05, -18.0, 101.5, -1.2, 14.5)
    assert r1["label"] == "LIQUIDITY RELIEF"
    assert r1["tone"] == "green" and r1["stress"] is False
    assert r1["lp_range_advice"] == "NORMAL · RE-RISK OK"

    # Elevated yields
    e1 = evaluate_bond_regime(4.30, 5.0, 104.0, 0.1, 18.0)
    assert e1["label"] == "ELEVATED YIELDS"
    assert e1["tone"] == "amber" and e1["lp_range_advice"] == "MODERATE RANGE"

    # Calm / neutral
    c1 = evaluate_bond_regime(4.05, 2.0, 102.0, 0.0, 14.0)
    assert c1["label"] == "CALM / NEUTRAL"
    assert c1["tone"] == "blue" and c1["lp_range_advice"] == "TIGHT OK"


def test_fetch_bond_regime_fail_open_and_normalizes():
    with patch("cryptomonitor.desk_framework._fetch_yahoo_closes", side_effect=[
        [4.20, 4.22, 4.25, 4.30, 4.40, 4.52],  # ^TNX (+32 bps)
        [103.0, 103.2, 103.5, 104.0, 104.5, 105.0],  # DXY
        [18.0, 19.0, 21.0, 23.0, 24.0, 26.0],  # VIX
    ]):
        res = fetch_bond_regime()
    assert res["available"] is True
    assert res["stress"] is True
    assert res["us10y"] == 4.52
    assert res["us10y_5d_bps"] == 32.0
    assert res["vix"] == 26.0

    # Fail-open when Yahoo fails
    with patch("cryptomonitor.desk_framework._fetch_yahoo_closes", return_value=[]):
        res_empty = fetch_bond_regime()
    assert res_empty["available"] is False
    assert res_empty["stress"] is False


def test_recovery_math_and_lp_expectancy():
    assert recovery_math(-20) == 25.0
    assert recovery_math(-50) == 100.0
    assert recovery_math(-90) == 900.0
    assert recovery_math(0) == 0.0

    # Investor-A trap: 80% win rate, small wins, 1 huge tail loss -> negative expectancy
    trap_trades = [
        {"pnlUsd": 25.0, "pnlPct": 2.5},
        {"pnlUsd": 20.0, "pnlPct": 2.0},
        {"pnlUsd": 30.0, "pnlPct": 3.0},
        {"pnlUsd": 25.0, "pnlPct": 2.5},
        {"pnlUsd": -200.0, "pnlPct": -20.0},
    ]
    exp = compute_lp_expectancy(trap_trades)
    assert exp["trades_n"] == 5
    assert exp["win_rate_pct"] == 80.0
    assert exp["expectancy_usd"] < 0
    assert exp["investor_a_trap"] is True
    assert exp["verdict"] == "INVESTOR-A TRAP (TAIL LOSS)"
    assert exp["worst_loss_pct"] == -20.0
    assert exp["recovery_needed_pct"] == 25.0

    # Asymmetric edge: modest win rate, large wins vs small stops
    edge_trades = [
        {"pnlUsd": 120.0, "pnlPct": 12.0},
        {"pnlUsd": 90.0, "pnlPct": 9.0},
        {"pnlUsd": -30.0, "pnlPct": -3.0},
        {"pnlUsd": -30.0, "pnlPct": -3.0},
    ]
    exp2 = compute_lp_expectancy(edge_trades)
    assert exp2["investor_a_trap"] is False
    assert exp2["payoff_ratio"] == 3.5
    assert exp2["expectancy_usd"] == 37.5
    assert exp2["verdict"] == "ASYMMETRIC EDGE"


def test_priced_in_meter_and_expected_value():
    ev_pos = compute_expected_value({
        "bull": {"prob": 0.4, "return_pct": 40.0},
        "base": {"prob": 0.4, "return_pct": 10.0},
        "bear": {"prob": 0.2, "return_pct": -15.0},
    })
    assert ev_pos["expected_return_pct"] == 17.0
    assert ev_pos["priced_in"] is False
    assert ev_pos["verdict"] == "POSITIVE EV · ATTRACTIVE"

    ev_neg = compute_expected_value({
        "bull": {"prob": 0.2, "return_pct": 10.0},
        "base": {"prob": 0.3, "return_pct": 0.0},
        "bear": {"prob": 0.5, "return_pct": -20.0},
    })
    assert ev_neg["expected_return_pct"] == -8.0
    assert ev_neg["priced_in"] is True
    assert ev_neg["verdict"] == "NEGATIVE EV · TRIM / WAIT"

    fear = compute_priced_in_meter("BTC", {"range_90d_pos_pct": 12, "drawdown_pct": 45, "funding_apr": -5, "change_7d": -18})
    assert fear["score"] <= 30
    assert fear["label"] == "DISCOUNTED · FEAR"
    assert fear["ev"]["expected_return_pct"] > 0

    ext = compute_priced_in_meter("HYPE", {"range_90d_pos_pct": 95, "drawdown_pct": 2, "funding_apr": 50, "change_7d": 22})
    assert ext["score"] >= 75
    assert ext["label"] == "PRICED-IN · EXTENDED"


def test_volatility_triage_triggers_and_questions():
    snap = {
        "holdings": {
            "BTC": {"price": 82000, "change_24h": -6.2},
            "HYPE": {"price": 22.0, "change_24h": 4.0},
            "SOL": {"price": 140.0, "change_24h": -11.5},
        },
        "nvda": {"price": 125.0, "change_24h": 5.8},
        "ihsg": {"ihsg": {"price": 6200, "change_1d": -3.4}},
    }
    res = evaluate_volatility_triage(snap)
    syms = [r["symbol"] for r in res]
    assert syms == ["BTC", "SOL", "NVDA", "IHSG"]
    for item in res:
        assert len(item["questions"]) == 3


def test_integrations_terminal_bridge_alerts_and_cli_digest():
    now = time.time()
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        rows = [
            {"ts": now - 100, "chain": "solana", "symbol": "PUNCH", "pnlUsd": 20.0, "pnlPct": 2.0},
            {"ts": now - 90, "chain": "solana", "symbol": "WIF", "pnlUsd": 20.0, "pnlPct": 2.0},
            {"ts": now - 80, "chain": "elysium", "symbol": "HYPE", "pnlUsd": 20.0, "pnlPct": 2.0},
            {"ts": now - 70, "chain": "rh", "symbol": "MRV", "pnlUsd": 20.0, "pnlPct": 2.0},
            {"ts": now - 60, "chain": "solana", "symbol": "RUG", "pnlUsd": -250.0, "pnlPct": -25.0},
        ]
        (d / "journal.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        lp_info = _read_lp_terminal_dir(d)
        assert lp_info["connected"] is True
        assert lp_info["expectancy"]["investor_a_trap"] is True
        alpha = _compute_lp_alpha(lp_info, {}, {}, {}, {"lp_monthly_infra_usd": 10})
        assert alpha["expectancy"]["investor_a_trap"] is True
        assert alpha["expectancy"]["recovery_needed_pct"] == 33.3

    snap = {
        "settings": {"desk_title": "Test Desk"},
        "week_label": "Mon–Sun",
        "generated_local": "Mon 07:00 WIB",
        "refresh_hours": 6,
        "holdings": {"BTC": {"price": 80000, "change_24h": -6.0, "drawdown_pct": 25.0}},
        "nvda": {},
        "ihsg": {},
        "bond_regime": evaluate_bond_regime(4.60, 24.0, 106.0, 1.1, 27.5),
        "terminals": {"lp_alpha": alpha},
        "footer_digest": "US10Y 4.60%",
        "conclusions": {"executive": {"posture": "DEFENSIVE", "headline": "Risk-Off", "playbook": []}},
    }
    snap["volatility_triage"] = evaluate_volatility_triage(snap)
    alerts = evaluate_alert_triggers(snap)
    keys = [a["key"] for a in alerts]
    assert any(k.startswith("bond_stress_") for k in keys)
    assert any(k.startswith("lp_investor_a_trap_") for k in keys)
    assert any(k.startswith("vol_triage_btc_") for k in keys)

    trap_alert = next(a for a in alerts if a["key"].startswith("lp_investor_a_trap_"))
    assert trap_alert["severity"] == "CRITICAL"
    assert "33.3%" in trap_alert["body"]

    snap["alerts"] = alerts
    digest = format_cli_digest(snap)
    assert "BOND MARKET REGIME:" in digest
    assert "LP EXPECTANCY:" in digest
    assert "VOLATILITY TRIAGE" in digest
