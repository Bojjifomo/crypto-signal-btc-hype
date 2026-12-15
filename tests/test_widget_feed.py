"""iPhone widget feeds: /api/widget/desk (LP Desk Vital) & /api/widget/agy (AGY Office)."""

from __future__ import annotations

import json
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from cryptomonitor.briefing_server import BriefingState, make_handler
from cryptomonitor.lib import load_config
from cryptomonitor.widget_feed import agy_widget_path, build_desk_widget, read_agy_widget

NOW = 1_800_000_000


def _snapshot() -> dict:
    return {
        "generated_at": NOW - 600,
        "generated_local": "Tue 15 Dec 2026 · 07:00 WIB",
        "tz_label": "WIB",
        "core": {"available": True, "next_dca_date": "2026-12-22", "next_dca_days_away": 7, "hype_guard_usd": 60.0,
                 "assets": {"BTC": {"cycle_zone": "AKUMULASI", "v2_mult": 1.5}}},
        "holdings": {
            "BTC": {"price": 84250.5, "change_24h": -2.31, "change_7d": 4.2, "drawdown_pct": 33.1, "cycle_zone": "AKUMULASI",
                    "v2_mult": 1.5, "lp_stance": "ACTIVE · NORMAL", "lp_tone": "amber",
                    "dca_zone_1": {"low": 78000, "high": 80000, "dist_pct": -6.1, "label": "Z1"}},
            "HYPE": {"price": 61.2, "change_24h": -4.8, "drawdown_pct": 41.0, "guard_usd": 60.0, "guard_dist_pct": 2.0,
                     "invalidated": False, "lp_tone": "red"},
            "SOL": {"price": 142.0, "change_24h": 1.1},
        },
        "nvda": {"price": 182.4, "change_24h": 0.7},
        "ihsg": {
            "ihsg": {"price": 6912.3, "change_1d": -0.42, "drawdown_52w_pct": 12.5, "pa_status": "REBOUND >20D"},
            "readiness": {"score": 3, "max_score": 5, "verdict": "HOLD CASH · RELIEF RALLY / TUNGGU KONFIRMASI", "tone": "amber"},
            "usdidr": {"price": 16420, "stress_state": "ELEVATED"},
            "foreign_flow": {"label": "MIXED · MASIH NET SELL", "tone": "red"},
            "msci_next_review": {"label": "MSCI Feb 2027 Review", "days_away": "58"},
            "bigcaps": [{"symbol": "BBCA", "price": 9150, "change_1d": 0.5, "pa_status": "UPTREND >20/50D"},
                        {"symbol": "ASII", "price": 5000, "change_1d": 0.1}],
        },
        "bond_regime": {"label": "ELEVATED YIELDS", "tone": "amber", "us10y": 4.32, "us10y_5d_bps": 12.0, "dxy": 106.4, "vix": 21.5, "stress": False, "lp_range_advice": "MODERATE RANGE"},
        "priced_in": {
            "BTC": {"score": 32, "label": "BALANCED", "tone": "green", "ev": {"expected_return_pct": 14.5}},
            "HYPE": {"score": 22, "label": "DISCOUNTED · FEAR", "tone": "green", "ev": {"expected_return_pct": 21.0}},
        },
        "venue_safety": {
            "usdc_price": 0.9999,
            "overall_status": "WATCH / REDUCE",
            "overall_tone": "amber",
            "venues": [
                {"id": "hyperlend_usdc", "name": "HyperLend / Hyperliquid Earn USDC", "status": "SAFE / NORMAL", "severity": "OK", "tone": "green", "tvl": {"tvl_usd": 420_000_000, "chg_1d_pct": 1.2, "chg_7d_pct": 3.5, "zscore_1d": 0.4}, "red_flags": [], "warnings": []},
                {"id": "kamino_rockaway", "name": "Kamino Overall + RockawayX RWA USDC", "status": "WATCH / REDUCE", "severity": "WARNING", "tone": "amber", "tvl": {"tvl_usd": 2_100_000_000, "chg_1d_pct": -9.4, "chg_7d_pct": -12.1, "zscore_1d": -2.6}, "red_flags": [], "warnings": ["TVL Outflow Abnormal: 1H -9.4%"]},
                {"id": "bybit", "name": "Bybit (CEX Custody)", "status": "SAFE / NORMAL", "severity": "OK", "tone": "green", "tvl": {"tvl_usd": 14_500_000_000, "chg_1d_pct": 0.3, "chg_7d_pct": 1.0, "zscore_1d": 0.1}, "red_flags": [], "warnings": []},
            ],
        },
        "bottom_outliers": {
            "BTC": {"score": 40, "verdict": "NORMAL", "tone": "neutral", "is_outlier_bottom": False},
            "HYPE": {"score": 72, "verdict": "OUTLIER BOTTOM", "tone": "green", "is_outlier_bottom": True, "rsi_14": 27.4},
        },
        "airdrop_radar": {"items": [{"name": "Proto X", "tier": "S", "score": 88, "tone": "green"}]},
        "catalysts": [{"when_label": "Fri 18", "title": "HYPE unlock", "tag": "UNLOCK", "color": "amber"}],
        "terminals": {
            "connected_count": 4,
            "lp_alpha": {
                "available": True, "net_alpha_usd": 312.4, "verdict": "POSITIVE ALPHA",
                "expectancy": {"trades_n": 18, "payoff_ratio": 1.45, "expectancy_usd": 23.3, "investor_a_trap": False, "recovery_needed_pct": 18.0},
            },
            "fund": {"active_lp_pct": 11.2, "ips_lp_status": "OVER CAP (>10%)", "ips_over_cap": True},
            "lp_terminal": {"pnl_30d_usd": 420.0, "win_rate_30d": 61.0, "n_30d": 18},
        },
        "alerts": [{"severity": "WARNING", "title": "HYPE $61.20 vs Guard $60"}],
        "volatility_triage": [{"symbol": "HYPE", "move_pct": -4.8}],
        "conclusions": {"executive": {"posture": "DEFENSIVE", "tone": "amber", "headline": "CPI besok — lebarkan range"}},
        "sections": {
            "regime": {"data": {"fear_greed": {"value": 28, "label": "Fear", "delta_7d": -9}}},
            "macro": {"data": {
                "shield": {"level": "caution", "badge": "CAUTION · MACRO < 24J", "advice": "Siapkan buffer range"},
                "next_red": {"title": "CPI m/m", "when_local": "Wed 16 · 20:30", "hours_away": 13.5},
                "red": [{"title": "Old NFP", "passed": True, "hours_away": -30},
                        {"title": "FOMC Rate", "when_local": "Thu 17 · 02:00", "hours_away": 19.0},
                        {"title": "CPI m/m", "when_local": "Wed 16 · 20:30", "hours_away": 13.5}],
            }},
            "earnings": {"data": {"this_week": [{"symbol": "MU", "when_label": "Wed 16 AMC"}]}},
            "etf": {"data": {"week_total_m": -412.5}},
            "chains": {"data": [{"key": "rh", "vol_tvl": 1.42}, {"key": "elysium", "vol_tvl": 0.88}, {"key": "solana", "vol_chg_7d": 14.0}]},
        },
        "footer_digest": "CPI Wed · FOMC Thu · IHSG 6,912 (3/5)",
    }


def test_build_desk_widget_core_fields():
    w = build_desk_widget(_snapshot(), now=NOW)
    assert w["kind"] == "desk" and w["age_min"] == 10
    assert w["action"]["tag"] == "WATCH VENUE" and w["action"]["tone"] == "amber"
    m = w["morning"]
    assert [c["sym"] for c in m["coins"]] == ["BTC", "HYPE", "SOL"]
    btc, hype = m["coins"][0], m["coins"][1]
    assert btc["dca1"] == {"lo": 78000.0, "hi": 80000.0, "dist": -6.1}
    assert btc["ev"] == 14.5 and btc["pi_score"] == 32
    assert hype["guard_dist"] == 2.0 and hype["invalid"] is False and hype["bo_hit"] is True
    assert m["fng"]["v"] == 28 and m["dca"]["days"] == 7
    assert m["macro"]["next"] == "CPI m/m" and m["macro"]["hours"] == 13.5
    assert m["bond"]["vix"] == 21.5 and m["bond"]["dxy"] == 106.4 and m["bond"]["lp_advice"] == "MODERATE RANGE"
    assert m["triage"] == [{"sym": "HYPE", "move": -4.8}]

    # Catalysts: passed events dropped, nearest USD red first, then earnings, then manual catalysts
    titles = [c["title"] for c in w["catalysts"]]
    assert titles[:2] == ["CPI m/m", "FOMC Rate"]
    assert "Old NFP" not in titles and "HYPE unlock" in titles

    sig = w["signals"]
    assert sig["bottom"][0]["sym"] == "HYPE" and sig["bottom"][0]["hit"] is True
    assert sig["airdrop"][0]["name"] == "Proto X" and sig["etf_week_m"] == -412.5

    ih = w["ihsg"]
    assert ih["score"] == 3 and ih["tone"] == "amber" and ih["usdidr"] == 16420
    assert [b["sym"] for b in ih["banks"]] == ["BBCA"]

    sf = w["safety"]
    assert sf["status"] == "WATCH / REDUCE" and sf["tone"] == "amber" and sf["usdc"] == 0.9999
    assert [v["name"] for v in sf["venues"]] == ["HyperLend", "Kamino", "Bybit"]
    assert sf["venues"][1]["tvl_m"] == 2100.0 and sf["venues"][1]["chg7d"] == -12.1
    assert sf["venues"][1]["chg1d"] == -9.4 and sf["venues"][1]["z1d"] == -2.6 and "TVL Outflow" in sf["venues"][1]["flag"]

    assert w["lp"]["alpha_usd"] == 312.0 and w["lp"]["ips_over"] is True
    assert w["lp"]["payoff"] == 1.45 and w["lp"]["exp_usd"] == 23.3 and w["lp"]["trap"] is False
    assert [c["k"] for c in w["lp"]["chains"]] == ["RH", "ELY", "SOL"]
    assert len(json.dumps(w)) < 6000  # stays small for the widget


def test_build_desk_widget_empty_snapshot_is_fail_open():
    w = build_desk_widget({}, now=NOW)
    assert w["age_min"] is None and w["ihsg"] is None and w["safety"] is None
    assert w["morning"]["coins"] == [] and w["catalysts"] == []
    assert w["action"]["level"] == "normal"


def test_read_agy_widget(tmp_path: Path):
    missing = read_agy_widget({"agy_widget_json": str(tmp_path / "nope.json")})
    assert missing["available"] is False

    (tmp_path / "widget.json").write_text(json.dumps({"generatedAt": (NOW - 120) * 1000, "counts": {"running": 2}}))
    assert agy_widget_path({"agy_widget_json": str(tmp_path)}) == tmp_path / "widget.json"
    got = read_agy_widget({"agy_widget_json": str(tmp_path)}, now=NOW)
    assert got["available"] is True and got["age_min"] == 2 and got["counts"]["running"] == 2

    (tmp_path / "widget.json").write_text("{broken")
    assert read_agy_widget({"agy_widget_json": str(tmp_path)})["available"] is False


def test_widget_http_routes(tmp_path: Path, monkeypatch):
    agy = tmp_path / "agy" / "widget.json"
    agy.parent.mkdir()
    agy.write_text(json.dumps({"generatedAt": int(time.time() * 1000), "counts": {"running": 1}}))
    monkeypatch.setenv("AGY_WIDGET_JSON", str(agy))

    state = BriefingState(tmp_path / "w.db", load_config())
    state._snapshot = _snapshot()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        with urllib.request.urlopen(f"{base}/api/widget/desk", timeout=5) as r:
            desk = json.load(r)
            assert desk["kind"] == "desk" and desk["ihsg"]["score"] == 3
        with urllib.request.urlopen(f"{base}/api/widget/agy", timeout=5) as r:
            got = json.load(r)
            assert got["available"] is True and got["counts"]["running"] == 1
        with urllib.request.urlopen(f"{base}/api/widget", timeout=5) as r:
            both = json.load(r)
            assert set(both) == {"desk", "agy"}
    finally:
        httpd.shutdown()
        httpd.server_close()
