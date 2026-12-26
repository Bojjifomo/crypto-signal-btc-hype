"""Offline unit tests untuk Always-On Briefing & 3-Chain LP Desk."""

from __future__ import annotations

import json
import threading
import urllib.request
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

from cryptomonitor.briefing_data import (
    SOL_MINT,
    add_catalyst,
    delete_catalyst,
    evaluate_dlmm_pool,
    get_settings,
    il_breakeven_move_pct,
    init_briefing_db,
    list_catalysts,
    next_moon_events,
    parse_fee_pct_from_name,
    realized_vol_ann,
    save_settings,
    us_market_session,
    week_range_label,
)
from cryptomonitor.briefing_server import BriefingState, make_handler
from cryptomonitor.briefing_ui import render_briefing_html
from cryptomonitor.lib import connect, load_config


def test_moon_and_week_label():
    # Sun Dec 6, 2026 -> upcoming Mon-Fri is 7 - 11 Dec
    dt_loc = datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc)
    assert week_range_label(dt_loc) == "7 – 11 Dec"

    moons = next_moon_events(dt_loc, tz_offset_hours=7, tz_label="WIB")
    assert len(moons) >= 1
    # Dec 9, 2026 has a New Moon!
    assert moons[0]["label"] == "New moon"
    assert "WIB" in moons[0]["when_local"]


def test_us_market_session_states():
    # Sunday -> WEEKEND
    sun = datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc)
    s_sun = us_market_session(sun)
    assert s_sun["state"] == "WEEKEND"
    assert s_sun["risk"] == "caution"

    # Wednesday 15:30 UTC = 10:30 EST -> OPEN
    wed = datetime(2026, 12, 9, 15, 30, tzinfo=timezone.utc)
    s_wed = us_market_session(wed)
    assert s_wed["state"] == "OPEN"
    assert s_wed["risk"] == "ok"


def test_fee_parsing_and_il_breakeven():
    assert parse_fee_pct_from_name("WETH / USDG 0.098%") == 0.098
    assert parse_fee_pct_from_name("HYPE / USDC 0.3%") == 0.3
    assert parse_fee_pct_from_name("WETH / USDG") is None
    assert parse_fee_pct_from_name("FAKE 99%") is None

    # 1% daily fee yield covers a meaningful spot move before IL catches up
    be = il_breakeven_move_pct(0.01)
    assert 20.0 < be < 45.0
    assert il_breakeven_move_pct(0.0) == 0.0


def test_realized_vol_ann():
    flat = [100.0] * 30
    assert realized_vol_ann(flat, 7) == 0.0
    osc = [100.0 if i % 2 == 0 else 104.0 for i in range(30)]
    v = realized_vol_ann(osc, 20)
    assert v is not None and v > 40.0


def test_dlmm_nov2026_rules():
    cfg = load_config()["briefing"]
    now = 1_800_000_000.0
    base_pool = {
        "name": "TEST-SOL",
        "address": "PoolAddr111",
        "tvl": 50_000.0,
        "created_at": now - 24 * 3600,
        "volume": {"1h": 5_000.0, "24h": 100_000.0},
        "fees": {"1h": 100.0, "24h": 1_800.0},
        "fee_tvl_ratio": {"24h": 3.6},  # 3.6% * 365 = 1314% APR >= 1000%
        "pool_config": {"bin_step": 80, "base_fee_pct": 1.0},
        "token_x": {"address": "TokenAAA", "market_cap": 150_000.0, "price_change_1h": 1.5},
        "token_y": {"address": SOL_MINT},
    }
    res = evaluate_dlmm_pool(base_pool, cfg, now_ts=now)
    assert res is not None
    assert res["status"] == "PASS"
    assert res["is_pick"] is True
    assert res["flip_ready"] is True

    # 1h pump > +5% -> WAIT (33/33 LOTO gate)
    pumping = {**base_pool, "token_x": {**base_pool["token_x"], "price_change_1h": 7.2}}
    res_wait = evaluate_dlmm_pool(pumping, cfg, now_ts=now)
    assert res_wait is not None
    assert res_wait["status"] == "WAIT"
    assert res_wait["is_pick"] is False

    # Pool age < 6h -> WAIT (32/33 LOTO promoted gate)
    young = {**base_pool, "created_at": now - 2.5 * 3600}
    res_young = evaluate_dlmm_pool(young, cfg, now_ts=now)
    assert res_young is not None
    assert res_young["status"] == "WAIT"
    assert res_young["is_pick"] is False

    # Wide bin step > 100 -> FLAG (not PICK)
    wide = {**base_pool, "pool_config": {"bin_step": 200, "base_fee_pct": 2.0}}
    res_flag = evaluate_dlmm_pool(wide, cfg, now_ts=now)
    assert res_flag is not None
    assert res_flag["status"] == "FLAG"
    assert res_flag["is_pick"] is False


def test_catalysts_and_settings_crud(tmp_path: Path):
    db = tmp_path / "test.db"
    cfg = load_config()
    conn = connect(db)
    init_briefing_db(conn)

    item = add_catalyst(conn, when_label="Fri 11 · 22:00", title="HYPE Unlock", detail="Watch spread", kind="catalyst")
    assert item["id"] > 0
    assert len(list_catalysts(conn)) == 1

    save_settings(conn, {"dlmm_wallet": "So1WalletTest", "evm_lp_wallet": "0xabc123", "desk_brand": "ANDREAS"})
    st = get_settings(conn, cfg)
    assert st["dlmm_wallet"] == "So1WalletTest"
    assert st["evm_lp_wallet"] == "0xabc123"
    assert st["desk_brand"] == "ANDREAS"

    assert delete_catalyst(conn, item["id"]) is True
    assert len(list_catalysts(conn)) == 0
    conn.close()


def test_terminal_bridge_and_conclusions(tmp_path: Path):
    import sqlite3
    from cryptomonitor.briefing_conclusions import format_cli_digest, synthesize_conclusions
    from cryptomonitor.terminal_bridge import read_all_terminals

    # Mock wallets.db (RH)
    rh_db = tmp_path / "rh_wallets.db"
    c = sqlite3.connect(rh_db)
    c.executescript("""
        CREATE TABLE wallets (addr TEXT PRIMARY KEY);
        INSERT INTO wallets VALUES ('0x1111111111111111111111111111111111111111');
        CREATE TABLE positions (owner TEXT, open_ts INT, close_ts INT, now_usd REAL, fee_usd REAL, pnl_usd REAL, valued INT);
        INSERT INTO positions VALUES ('0x1111111111111111111111111111111111111111', 1796500000, 0, 2500.0, 42.0, 35.0, 1);
    """)
    c.commit()
    c.close()

    # Mock rh_terminal/data/rpc_budget.json
    rh_dir = tmp_path / "rh_term"
    rh_dir.mkdir()
    (rh_dir / "rpc_budget.json").write_text(json.dumps({"used": 1300, "cap": 1500}))

    # Mock dlmm_terminal/data/review.json
    dlmm_dir = tmp_path / "dlmm_data"
    dlmm_dir.mkdir()
    (dlmm_dir / "review.json").write_text(json.dumps({
        "days": 30,
        "entries": [{"pnlSol": 2.1, "feeSol": 2.5}, {"pnlSol": -0.4, "feeSol": 0.3}],
    }))

    # Mock fund.db (Active LP = 12% -> over 10% IPS cap!)
    fund_db = tmp_path / "fund.db"
    fc = sqlite3.connect(fund_db)
    fc.executescript("""
        CREATE TABLE fx (day TEXT PRIMARY KEY, usd_idr REAL);
        INSERT INTO fx VALUES ('2026-12-06', 16500.0);
        CREATE TABLE accounts (id INT PRIMARY KEY, name TEXT, kind TEXT, currency TEXT, sleeve INT, archived INT);
        CREATE TABLE balances (account_id INT, day TEXT, amount REAL);
        INSERT INTO accounts VALUES (1, 'BTC Core', 'crypto', 'IDR', 2, 0), (2, 'Active LP', 'lp', 'IDR', 4, 0);
        INSERT INTO balances VALUES (1, '2026-12-06', 880000000), (2, '2026-12-06', 120000000);
    """)
    fc.commit()
    fc.close()

    terms = read_all_terminals({
        "evm_lp_wallet": "0x1111111111111111111111111111111111111111",
        "rh_wallet_db": str(rh_db),
        "rh_terminal_dir": str(rh_dir),
        "dlmm_data_dir": str(dlmm_dir),
        "fund_db": str(fund_db),
    })
    assert terms["rh"]["open_count"] == 1
    assert terms["rh"]["open_value_usd"] == 2500.0
    assert terms["rh"]["terminal"]["rpc_pct"] > 80.0
    assert terms["dlmm"]["pnl_sol"] == 1.7
    assert terms["fund"]["ips_over_cap"] is True
    assert terms["fund"]["active_lp_pct"] == 12.0

    snap = {
        "generated_local": "Mon 07 Dec 2026 · 01:30 WIB",
        "week_label": "7 – 11 Dec",
        "settings": {"desk_title": "Test Desk"},
        "us_session": {"state": "WEEKEND"},
        "holdings": {
            "BTC": {"price": 46000, "drawdown_pct": 63.0, "v2_score": 3, "v2_mult": 2.0, "tranche_idr": 60000000, "vol_compression": 1.17},
            "HYPE": {"price": 62.0, "guard_usd": 60.0, "drawdown_pct": 30.0, "rs_btc_7d": 17.4},
            "SOL": {"price": 61.5, "drawdown_pct": 78.0, "change_24h": 8.8, "vol_7d": 150.0, "mayer": 0.55},
        },
        "terminals": terms,
        "sections": {
            "macro": {"data": {"shield": {"level": "clear"}, "next_red": {"title": "FOMC", "when_local": "Thu 10 · 02:00", "hours_away": 72.0}}},
            "etf": {"data": {"week_total_m": -1263.3, "trailing_5d_m": -1652.3}},
            "regime": {"data": {"fear_greed": {"value": 8, "label": "Extreme Fear"}, "assets": [{"symbol": "SOL", "lp_tone": "red"}]}},
            "chains": {"data": [{"key": "elysium", "short": "Elysium", "tvl": 12e6, "vol_24h": 42e6, "vol_tvl": 3.5, "verdict": "HOT ROTATION"}]},
            "pools_solana": {"data": {"pick_count": 2, "pass_count": 4}},
        },
        "footer_digest": "FOMC Thu · ETF -1,263.3M",
    }
    conc = synthesize_conclusions(snap)
    assert conc["executive"]["posture"] == "DEFENSIVE ACCUMULATION"
    assert "IPS GUARDRAIL" in conc["sections"]["terminals"]
    assert "SIAGA GUARD" in conc["coins"]["HYPE"]["badge"]
    snap["conclusions"] = conc
    digest = format_cli_digest(snap)
    assert "PLAYBOOK HARI INI" in digest and "HYPE" in digest and "SOL" in digest


def test_v3_macro_scenarios_news_zones_and_alerts(tmp_path: Path):
    from cryptomonitor.briefing_alerts import evaluate_alert_triggers, run_alert_check
    from cryptomonitor.briefing_data import _analyze_series_deep
    from cryptomonitor.briefing_macro import macro_crypto_scenario, score_headline_sentiment

    sc_cpi = macro_crypto_scenario("Core CPI m/m")
    assert sc_cpi["above_tone"] == "bear"
    assert sc_cpi["below_tone"] == "bull"

    sc_fomc = macro_crypto_scenario("Federal Funds Rate")
    assert sc_fomc["above_tone"] == "bear"
    assert sc_fomc["below_tone"] == "bull"

    sent_b, score_b = score_headline_sentiment("Bitcoin rebounds past $46,000 as rally gains momentum")
    assert sent_b == "bullish" and score_b > 0
    sent_r, score_r = score_headline_sentiment("Crypto crash fears grow amid regulatory probe and panic")
    assert sent_r == "bearish" and score_r < 0

    closes = [100.0 - (i * 0.2) + (2.0 if i % 3 == 0 else 0.0) for i in range(220)]
    deep = _analyze_series_deep(closes, guard_usd=60.0)
    assert len(deep["chart_90d"]) == 90
    assert deep["dca_zone_1"]["low"] < deep["price"]
    assert deep["dca_zone_2"]["low"] <= deep["dca_zone_1"]["low"]
    assert deep["risk_line"]["price"] == 60.0

    snap = {
        "generated_local": "Mon 07 Dec 2026",
        "settings": {},
        "holdings": {"HYPE": {"price": 59.5, "guard_usd": 60.0}},
        "nvda": {"price": 138.8, "change_24h": -7.8, "date": "2026-12-06"},
        "sections": {
            "macro": {"data": {"next_red": {"title": "CPI", "when_local": "Thu 20:30", "hours_away": 1.5, "ts_utc": 1796909400, "forecast": "0.2%", "previous": "0.3%"}}},
            "etf": {"data": {"trailing_5d_m": -1450.0, "latest_date": "2026-12-04"}},
        },
        "terminals": {"fund": {"connected": True, "ips_over_cap": True, "active_lp_pct": 12.5}},
    }
    alerts = evaluate_alert_triggers(snap)
    keys = {a["key"] for a in alerts}
    assert any("hype_guard" in k for k in keys)
    assert any("macro_red" in k for k in keys)
    assert any("btc_etf" in k for k in keys)
    assert any("nvda_move" in k for k in keys)
    assert any("ips_lp_cap" in k for k in keys)

    res = run_alert_check(tmp_path / "al.db", snap, send_tg=False)
    assert res["active_count"] >= 5


def test_http_server_routes_offline(tmp_path: Path):
    db = tmp_path / "srv.db"
    cfg = load_config()
    state = BriefingState(db, cfg, dashboard_path=tmp_path / "missing_dash.html")
    # Inject deterministic offline snapshot so server test never touches network
    state._snapshot = {
        "generated_at": 1_800_000_000,
        "generated_local": "Sun 06 Dec 2026 · 18:00 WIB",
        "week_label": "7 – 11 Dec",
        "tz_offset_hours": 7,
        "tz_label": "WIB",
        "ui_poll_sec": 300,
        "settings": {"desk_title": "Test Desk", "desk_brand": "BOJJIFOMO"},
        "moons": [],
        "us_session": {"state": "WEEKEND", "label": "Closed", "rh_note": "Weekend", "risk": "caution", "next_transition": "Mon", "ny_time": "Sun ET"},
        "catalysts": [],
        "core": {"available": False},
        "holdings": {},
        "nvda": {},
        "betas": {"BTC": 1.0, "ETH": 1.15, "HYPE": 1.1, "SOL": 1.35, "NVDA": 0.65},
        "alerts": [],
        "terminals": {"connected_count": 0},
        "bridges": {},
        "conclusions": {"executive": {"posture": "TEST", "tone": "green", "headline": "OK", "playbook": []}, "coins": {}, "sections": {}},
        "sections": {},
        "footer_digest": "Test digest",
    }

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state))
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        with urllib.request.urlopen(f"{base}/api/health", timeout=5) as r:
            assert json.load(r)["ok"] is True

        with urllib.request.urlopen(f"{base}/desk", timeout=5) as r:
            html = r.read().decode("utf-8")
            assert "FOREX FACTORY" in html
            assert "NVDA HOLDING SPOTLIGHT" in html
            assert "DOUBLE-BETA STRESS TEST" in html

        req = urllib.request.Request(
            f"{base}/api/catalysts",
            data=json.dumps({"when_label": "Wed 9", "title": "FOMC Watch", "kind": "pill"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        state.invalidate_memory = lambda: state._snapshot  # type: ignore[method-assign]
        with urllib.request.urlopen(req, timeout=5) as r:
            created = json.load(r)
            assert created["title"] == "FOMC Watch"

        with urllib.request.urlopen(f"{base}/api/catalysts", timeout=5) as r:
            items = json.load(r)["items"]
            assert len(items) == 1
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_static_html_render():
    html = render_briefing_html({"week_label": "7 – 11 Dec"}, static_mode=True)
    assert "STATIC_MODE = true" in html
    assert "7 – 11 Dec" in html
    assert "LP-Terminal (3-Chain)" in html


def test_lp_terminal_unified_bridge_and_alpha(tmp_path: Path):
    import time
    from cryptomonitor.briefing_conclusions import synthesize_conclusions
    from cryptomonitor.terminal_bridge import read_all_terminals

    now = time.time()
    lp_data = tmp_path / "LP-Terminal" / "data"
    lp_data.mkdir(parents=True)

    # Unified multi-chain journal.jsonl (2 recent wins, 1 recent loss, 1 old trade outside 30d window)
    journal_rows = [
        {"ts": now - 3600, "chain": "elysium", "symbol": "HYPE", "depositUsd": 1000, "pnlUsd": 180.0, "pnlPct": 18.0},
        {"ts": now - 7200, "chain": "solana", "symbol": "BONK", "depositUsd": 800, "pnlUsd": 95.0, "pnlPct": 11.8},
        {"ts": now - 86400, "chain": "rh", "symbol": "NVDA", "depositUsd": 500, "pnlUsd": -45.0, "pnlPct": -9.0},
        {"ts": now - 45 * 86400, "chain": "elysium", "symbol": "OLD", "depositUsd": 500, "pnlUsd": 500.0, "pnlPct": 100.0},
    ]
    (lp_data / "journal.jsonl").write_text("\n".join(json.dumps(r) for r in journal_rows) + "\n")

    # Unified activity_log.jsonl (2 ok, 1 failed in last 24h)
    acts = [
        {"id": 1, "chain": "elysium", "kind": "claim", "status": "ok", "startedAt": now - 1800, "endedAt": now - 1790},
        {"id": 2, "chain": "solana", "kind": "open", "status": "done", "startedAt": now - 900, "endedAt": now - 890},
        {"id": 3, "chain": "rh", "kind": "swap", "status": "failed", "startedAt": now - 300, "endedAt": now - 295},
    ]
    (lp_data / "activity_log.jsonl").write_text("\n".join(json.dumps(a) for a in acts) + "\n")

    # Per-chain RPC budget overlay inside LP-Terminal/data/rh/
    (lp_data / "rh").mkdir()
    (lp_data / "rh" / "rpc_budget.json").write_text(json.dumps({"used": 120, "cap": 1500}))

    terms = read_all_terminals({
        "lp_terminal_dir": str(tmp_path / "LP-Terminal"),  # test parent repo auto-resolution to /data
        "lp_monthly_infra_usd": "60",
    })
    lpt = terms["lp_terminal"]
    assert lpt["connected"] is True
    assert lpt["n_30d"] == 3
    assert lpt["all_time_n"] == 4
    assert lpt["pnl_30d_usd"] == 230.0
    assert lpt["win_rate_30d"] == 66.7
    assert lpt["chains"]["elysium"]["pnl_usd"] == 180.0
    assert lpt["chains"]["solana"]["pnl_usd"] == 95.0
    assert lpt["chains"]["rh"]["pnl_usd"] == -45.0
    assert lpt["tx_24h"] == 3
    assert lpt["tx_ok_24h"] == 2
    assert lpt["tx_fail_24h"] == 1
    assert lpt["rpc"]["rh"]["rpc_used"] == 120

    alpha = terms["lp_alpha"]
    assert alpha["available"] is True
    assert alpha["source"] == "lp_terminal_journal_30d"
    assert alpha["gross_pnl_usd"] == 230.0
    assert alpha["est_infra_cost_usd"] == 60.0
    assert alpha["net_alpha_usd"] == 170.0
    assert alpha["verdict"] == "POSITIVE ALPHA"

    conc = synthesize_conclusions({
        "terminals": terms,
        "holdings": {},
        "sections": {},
    })
    term_txt = conc["sections"]["terminals"]
    assert "LP-Terminal 30H (3 trade): +230.00 USD" in term_txt
    assert "1/3 tx gagal" in term_txt
    assert "LP Net Alpha: +170.00 USD (POSITIVE ALPHA" in term_txt


def test_lp_terminal_cross_format_bnb_and_simulated_activity(tmp_path: Path):
    """Cross-format test matching exact LP-Terminal journal.py & feed.py wire format across all 4 chains."""
    import time
    from cryptomonitor.terminal_bridge import _read_lp_terminal_dir

    now = time.time()
    lp_data = tmp_path / "LP-Terminal" / "data"
    lp_data.mkdir(parents=True)

    # Exact schema written by LP-Terminal/lp_terminal/core/journal.py + web.py
    journal_rows = [
        {"ts": now - 1800, "chain": "elysium", "symbol": "HYPE", "pool": "0xp1", "how": "closeswap", "auto": True, "depositUsd": 1000.0, "pnlUsd": 120.0, "pnlPct": 12.0, "heldHours": 4.5},
        {"ts": now - 1200, "chain": "bnb", "symbol": "CAKE", "pool": "0xp2", "how": "close", "auto": False, "depositUsd": 500.0, "pnlUsd": 25.0, "pnlPct": 5.0, "heldHours": 2.0},
        {"ts": now - 600, "chain": "rh", "symbol": "NVDA", "pool": "0xp3", "how": "close", "auto": False, "depositUsd": 400.0, "pnlUsd": -40.0, "pnlPct": -10.0, "heldHours": 1.0},
        {"ts": now - 300, "chain": "solana", "symbol": "WIF", "pool": "PoolSol", "how": "closeswap", "auto": True, "depositUsd": 600.0, "pnlUsd": 60.0, "pnlPct": 10.0, "heldHours": 3.0},
    ]
    (lp_data / "journal.jsonl").write_text("\n".join(json.dumps(r) for r in journal_rows) + "\n", encoding="utf-8")

    # Exact schema written by LP-Terminal/lp_terminal/core/feed.py (done, failed, simulated/practice, running)
    acts = [
        {"id": 1, "chain": "elysium", "kind": "closeswap", "title": "[ELY] closeswap HYPE", "symbol": "HYPE", "auto": True, "practice": False, "status": "done", "startedAt": now - 1810, "endedAt": now - 1800, "steps": [], "result": {"ok": True}},
        {"id": 2, "chain": "bnb", "kind": "close", "title": "[BNB] close CAKE", "symbol": "CAKE", "auto": False, "practice": False, "status": "done", "startedAt": now - 1210, "endedAt": now - 1200, "steps": [], "result": {"ok": True}},
        {"id": 3, "chain": "rh", "kind": "swap", "title": "[RH] swap NVDA", "symbol": "NVDA", "auto": False, "practice": False, "status": "failed", "startedAt": now - 610, "endedAt": now - 600, "steps": [], "result": {"ok": False, "error": "slippage"}},
        {"id": 4, "chain": "solana", "kind": "close", "title": "[SOL] close WIF", "symbol": "WIF", "auto": False, "practice": True, "status": "simulated", "startedAt": now - 310, "endedAt": now - 300, "steps": [], "result": {"ok": True, "dryRun": True}},
        {"id": 5, "chain": "bnb", "kind": "open", "title": "[BNB] open CAKE", "symbol": "CAKE", "auto": False, "practice": False, "status": "running", "startedAt": now - 30, "endedAt": None, "steps": [], "result": None},
    ]
    (lp_data / "activity_log.jsonl").write_text("\n".join(json.dumps(a) for a in acts) + "\n", encoding="utf-8")

    # Per-chain RPC budget including bnb
    (lp_data / "bnb").mkdir()
    (lp_data / "bnb" / "rpc_budget.json").write_text(json.dumps({"used": 300, "cap": 1000}), encoding="utf-8")

    lpt = _read_lp_terminal_dir(lp_data)
    assert lpt["n_30d"] == 4
    assert lpt["pnl_30d_usd"] == 165.0
    assert lpt["deposit_30d_usd"] == 2500.0
    assert lpt["win_rate_30d"] == 75.0
    assert lpt["avg_pct_30d"] == 4.25
    assert set(lpt["chains"].keys()) == {"elysium", "bnb", "rh", "solana"}
    assert lpt["chains"]["bnb"] == {"n": 1, "pnl_usd": 25.0, "deposit_usd": 500.0, "win_rate": 100.0}
    assert lpt["rpc"]["bnb"]["rpc_used"] == 300
    assert lpt["rpc"]["bnb"]["rpc_pct"] == 30.0
    # Practice/simulated tx must not inflate live tx_24h
    assert lpt["tx_24h"] == 4  # 2 done + 1 failed + 1 running (simulated excluded)
    assert lpt["tx_ok_24h"] == 2
    assert lpt["tx_fail_24h"] == 1
    assert lpt["tx_simulated_24h"] == 1
    assert lpt["running_now"] == 1



