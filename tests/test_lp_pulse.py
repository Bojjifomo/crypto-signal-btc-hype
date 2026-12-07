"""Unit tests for the 3-Chain LP Pulse Census Engine (Elysium, Robinhood Chain & Solana Helius+Meteora)."""

from __future__ import annotations

import base64
import json
import sqlite3
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from cryptomonitor.briefing_server import BriefingState, make_handler
from cryptomonitor.lib import load_config
from cryptomonitor.lp_pulse import (
    SOL_MINT,
    _classify_solana_position,
    _extract_owners_from_gpa,
    _tick_width_pct,
    b58decode,
    b58encode,
    compute_evm_lp_pulse,
    compute_solana_lp_pulse,
    discover_helius_rpc,
    format_lp_pulse_cli,
    init_lp_pulse_db,
)
from cryptomonitor.lp_pulse_ui import render_lp_pulse_html


def test_base58_roundtrip_and_gpa_owner_extract():
    sample_pk = "WKX8JSQ7K4XNPHN24MjrDCi8fRVTr4KFkh4aa3TZmpt"
    raw = b58decode(sample_pk)
    assert len(raw) == 32
    assert b58encode(raw) == sample_pk

    # Leading zero byte preservation (1 -> 0x00)
    zraw = b"\x00\x00" + bytes(range(30))
    assert b58decode(b58encode(zraw)) == zraw

    # Helius getProgramAccounts dataSlice decoding + deduplication
    b64 = base64.b64encode(raw).decode("ascii")
    res = [
        {"pubkey": "pos1", "account": {"data": [b64, "base64"]}},
        {"pubkey": "pos2", "account": {"data": [b64, "base64"]}},  # duplicate owner
        {"pubkey": "pos3", "account": {"data": ["short", "base64"]}},  # invalid len
    ]
    assert _extract_owners_from_gpa(res) == [sample_pk]


def test_discover_helius_rpc_reads_only_rpc_url(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("HELIUS_RPC_URL", raising=False)
    monkeypatch.delenv("SOLANA_RPC_URL", raising=False)
    monkeypatch.delenv("HELIUS_API_KEY", raising=False)

    dlmm_root = tmp_path / "dlmm_terminal"
    data_dir = dlmm_root / "data"
    data_dir.mkdir(parents=True)
    (dlmm_root / ".env").write_text(
        "DLMM_PRIVATE_KEY=SUPER_SECRET_NEVER_READ\n"
        "SOLANA_RPC_URL=https://mainnet.helius-rpc.com/?api-key=test-key-12345\n",
        encoding="utf-8",
    )

    info = discover_helius_rpc({"dlmm_data_dir": str(data_dir)}, {})
    assert info["configured"] is True
    assert info["is_helius"] is True
    assert info["api_key"] == "test-key-12345"
    assert "SUPER_SECRET" not in json.dumps(info)
    assert "test-key-12345" not in info["masked_label"]


def test_evm_lp_pulse_census_from_wallets_db(tmp_path: Path):
    db_path = tmp_path / "wallets.db"
    con = sqlite3.connect(db_path)
    con.executescript(
        """
        CREATE TABLE tokens (addr TEXT PRIMARY KEY, symbol TEXT);
        CREATE TABLE pools (id TEXT PRIMARY KEY, c0 TEXT, c1 TEXT, fee INTEGER, venue TEXT);
        CREATE TABLE positions (
            token_id INTEGER PRIMARY KEY, owner TEXT, pool TEXT, tl INTEGER, tu INTEGER,
            open_ts INTEGER, close_ts INTEGER, valued INTEGER,
            dep_usd REAL, pnl_usd REAL, cost_usd REAL, eth_pair INTEGER, single INTEGER,
            launch INTEGER DEFAULT 0, venue TEXT DEFAULT 'v4'
        );
        """
    )
    con.execute("INSERT INTO tokens VALUES ('0xkntq','KNTQ'),('0xhype','WHYPE'),('0xusdc','USDC')")
    con.execute("INSERT INTO pools VALUES ('pool1','0xkntq','0xhype',8000,'Ramses v3')")
    con.execute("INSERT INTO pools VALUES ('pool2','0xusdc','0xhype',1300,'Uni v4')")

    now = 1_800_000_000
    # Tick spans: 1000 ticks ~ 10.5% (<20%), 5000 ticks ~ 64.9% (55-80%), 7000 ticks ~ 101% (>=80%)
    assert 9.0 < _tick_width_pct(0, 1000) < 12.0
    assert 60.0 < _tick_width_pct(0, 5000) < 70.0
    assert _tick_width_pct(0, 7000) > 95.0

    rows = [
        # Current 24h: wide range wins, narrow range loses; wallet A reopens within 60s
        (1, "0xaaa", "pool1", 0, 7000, now - 18000, now - 3600, 1, 1000, 35, 1000, 1, 1, 0, "Ramses v3"),
        (2, "0xaaa", "pool1", 0, 7000, now - 3540, 0, 0, 1000, 0, 1000, 1, 1, 0, "Ramses v3"),
        (3, "0xbbb", "pool1", 0, 7000, now - 14000, now - 2000, 1, 2000, 40, 2000, 1, 0, 0, "Ramses v3"),
        (4, "0xccc", "pool2", 0, 1000, now - 5000, now - 4000, 1, 500, -15, 500, 0, 1, 0, "Uni v4"),
        (5, "0xddd", "pool2", 0, 1000, now - 4500, now - 3500, 1, 500, -10, 500, 0, 1, 0, "Uni v4"),
        # Launch locker (launch=1) -> must be excluded
        (6, "0xdev", "pool1", -887200, 887200, now - 10000, 0, 0, 500000, 0, 500000, 1, 0, 1, "Ramses v3"),
        # Atomic bot (<10s hold) -> must be excluded
        (7, "0xbot", "pool1", 0, 1000, now - 1000, now - 996, 1, 10000, 5, 10000, 1, 0, 0, "Ramses v3"),
        # Previous 24h window for delta check
        (8, "0xeee", "pool1", 0, 5000, now - 100000, now - 95000, 1, 800, 12, 800, 1, 1, 0, "Ramses v3"),
    ]
    con.executemany(
        "INSERT INTO positions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        rows,
    )
    con.commit()
    con.close()

    res = compute_evm_lp_pulse(db_path, "elysium", window_hours=24, now_ts=now)
    assert res["available"] is True
    assert res["activity"]["positions_opened"] == 5  # launch & bot excluded
    assert res["activity"]["active_lps"] == 4
    assert res["activity"]["closed"] == 4
    assert res["activity"]["closed_green_pct"] == 50.0  # 2 green, 2 red
    assert res["activity"]["reopened_2m_pct"] == 25.0  # 1 of 4 closed reopened in 60s
    assert res["most_opened_pools"][0]["name"] == "KNTQ/WHYPE"
    assert res["most_opened_pools"][0]["lp_count"] == 2
    assert "80% or more" in res["gold_insight"]
    assert "under 20%" in res["gold_insight"]
    assert len(res["last_5_days"]) == 5


def test_solana_position_classifier_and_census(tmp_path: Path):
    pool_meta = {
        "poolAddress": "PoolSol111",
        "tokenXMint": "Tok111",
        "tokenYMint": SOL_MINT,
        "tokenX": "MEME",
        "tokenY": "SOL",
        "binStep": "100",
        "baseFee": "2",
    }
    now = 1_800_000_000
    raw_pos = {
        "positionAddress": "Pos111",
        "minPrice": "0.000005",
        "maxPrice": "0.000020",
        "createdAt": now - 10800,
        "closedAt": now - 1800,
        "isClosed": True,
        "pnlSol": "0.15",
        "pnlUsd": "12.0",
        "pnlSolPctChange": "3.0",
        "allTimeDeposits": {
            "tokenX": {"amountSol": "0"},
            "tokenY": {"amountSol": "5.0"},
            "total": {"sol": "5.0", "usd": "400"},
        },
    }
    parsed = _classify_solana_position(raw_pos, pool_meta)
    assert parsed is not None
    assert parsed["setup_type"] == "SOL-Only"
    assert parsed["depth_pct"] == 75.0  # (1 - 5/20)*100
    assert parsed["pool_name"] == "MEME-SOL"

    db_path = tmp_path / "monitor.db"
    conn = sqlite3.connect(db_path)
    init_lp_pulse_db(conn)
    for i, (w, open_dt, close_dt, depth, pnl) in enumerate(
        [
            ("W1", 10800, 1800, 75.0, 2.5),
            ("W2", 9000, 1200, 72.0, 1.8),
            ("W3", 4000, 3000, 12.0, -4.0),
            ("W4", 3800, 2900, 15.0, -2.0),
        ],
        start=1,
    ):
        conn.execute(
            """
            INSERT INTO lp_pulse_solana_positions VALUES
            (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                f"Pos{i}", w, "PoolSol111", "MEME-SOL", 100, 2.0, now - 86400 * 2,
                now - open_dt, now - close_dt, 1, 1, "SOL-Only",
                5.0, 300.0, 0.1, 6.0, pnl, depth, 0.005, 0.02, now,
            ),
        )
    conn.commit()
    res = compute_solana_lp_pulse(conn, window_hours=24, now_ts=now)
    conn.close()

    assert res["available"] is True
    assert res["activity"]["positions_opened"] == 4
    assert res["activity"]["active_lps"] == 4
    assert res["activity"]["closed_green_pct"] == 50.0
    assert "55 to 80%" in res["gold_insight"]
    html = render_lp_pulse_html({"chains": {"solana": res, "elysium": res, "rh": res}}, static_mode=True)
    assert "LP <span>Pulse</span>" in html
    assert "MEME-SOL" in html
    txt = format_lp_pulse_cli({"window_hours": 24, "generated_local": "Now", "chains": {"solana": res}})
    assert "SOLANA" in txt


def test_lp_pulse_http_routes_and_secret_redaction(tmp_path: Path, monkeypatch):
    cfg = load_config()
    db_path = tmp_path / "monitor.db"
    # Prevent live network calls during unit test
    monkeypatch.setattr(
        "cryptomonitor.lp_pulse.sync_solana_census",
        lambda conn, settings, c, force=False: {
            "cached": True, "rpc_configured": False, "rpc_label": "test",
            "helius_calls": 0, "helius_est_cu": 0, "total_census_wallets": 0, "total_census_positions": 0,
        },
    )
    state = BriefingState(db_path, cfg)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        # Save secret Helius URL and confirm GET /api/settings redacts it
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/settings",
            data=json.dumps({"helius_rpc_url": "https://mainnet.helius-rpc.com/?api-key=secret999"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        post_resp = json.loads(urllib.request.urlopen(req, timeout=5).read().decode())
        assert post_resp["ok"] is True
        assert post_resp["settings"].get("helius_rpc_url") == "***"

        get_set = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/settings", timeout=5).read().decode())
        assert get_set.get("helius_rpc_url") == "***"

        # /lp-pulse HTML & /api/lp-pulse JSON
        r_html = urllib.request.urlopen(f"http://127.0.0.1:{port}/lp-pulse", timeout=5)
        body = r_html.read().decode("utf-8")
        assert r_html.status == 200 and "LP <span>Pulse</span>" in body

        r_api = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/lp-pulse?window=168", timeout=5)
        data = json.loads(r_api.read().decode("utf-8"))
        assert r_api.status == 200 and data["window_hours"] == 168
        assert set(data["chains"].keys()) == {"solana", "elysium", "rh"}
    finally:
        srv.shutdown()
        srv.server_close()


def test_discover_paths_smart_scan_and_dir_override(tmp_path: Path, monkeypatch):
    from cryptomonitor.terminal_bridge import discover_paths

    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    # Simulate non-standard Mac mini layout: ~/Projects/rh-wallet-finder/data/wallets.db
    rh_dir = tmp_path / "Projects" / "rh-wallet-finder" / "data"
    rh_dir.mkdir(parents=True)
    rh_db = rh_dir / "wallets.db"
    rh_db.write_bytes(b"SQLite format 3\x00")

    ely_dir = tmp_path / "Desktop" / "elysium-wallet-finder" / "data"
    ely_dir.mkdir(parents=True)
    ely_db = ely_dir / "wallets.db"
    ely_db.write_bytes(b"SQLite format 3\x00")

    found = discover_paths({})
    assert found["rh_wallet_db"] == rh_db
    assert found["elysium_wallet_db"] == ely_db

    # Passing parent repo folder as explicit setting override also resolves to data/wallets.db
    found_dir = discover_paths({"rh_wallet_db": str(tmp_path / "Projects" / "rh-wallet-finder")})
    assert found_dir["rh_wallet_db"] == rh_db

