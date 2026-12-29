import json

import pytest

from cryptomonitor import lp_hodl as l
from cryptomonitor import terminal as t
from cryptomonitor.__main__ import main
from cryptomonitor.briefing_data import save_settings
from cryptomonitor.lib import connect
from tests.fixtures.terminal_feed import WALLET, _token, fake_get, fake_raw, finder_db

POOL = dict(poolAddress="P", tokenX="KOIN", tokenY="SOL", tokenXMint="x", tokenYMint=l.SOL)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(t, "cache", t.Cache())
    monkeypatch.setattr(t, "get", fake_get)
    monkeypatch.setattr(t, "raw", fake_raw)


def pos(ins, outs, fees):
    return dict(createdAt=1, closedAt=9, minPrice="1.5", maxPrice="2.5", allTimeDeposits=ins, allTimeWithdrawals=outs, allTimeFees=fees)


def test_split_adds_up():
    r = l.score((1, 100), (1.5, 40), (0.01, 2), (80, 1), 200)
    assert r["il"] == pytest.approx(-20) and r["fee"] == pytest.approx(2.8) and r["edge"] == pytest.approx(-17.2) and r["hodl"] == pytest.approx(-20)
    assert r["pnl"] == pytest.approx(r["hodl"] + r["edge"])


def test_meteora_uses_exit_prices():
    r = l.meteora_position(pos(_token(0, 10, sol=50), _token(2, 6, 80, 40), _token(0, 0.5, sol=40)), POOL)
    # SOL turun 50 ke 40: 10 SOL yang didiemin jadi $400. LP keluar $160 + $240, fee $20.
    assert r["il"] == pytest.approx(0) and r["edge"] == pytest.approx(20) and r["hodl"] == pytest.approx(-100) and not r["bound"]


def test_sold_out_token_gets_a_floor_price():
    r = l.meteora_position(pos(_token(1, 0, 100, 50), _token(0, 2.2, sol=50), _token()), POOL)
    # Token X habis terjual, harganya minimal di ujung atas range: 2,5 SOL = $125.
    assert r["bound"] and r["il"] == pytest.approx(110 - 125)
    assert l.meteora_position(pos(_token(), _token(1, 1), _token()), POOL) is None
    both = l.meteora_position(pos(_token(1, 1), _token(0, 0), _token(1, 1)), POOL)
    assert both is None


def test_finder_db(tmp_path):
    finder_db(tmp_path / "w.db", WALLET)
    d = l.finder(tmp_path / "w.db", [WALLET], 0, "Elysium")
    assert len(d["rows"]) == 1 and d["open"] == 1 and d["skipped"] == 1
    r = d["rows"][0]
    # Masuk 10 HYPE + 700 USDC, keluar 14 + 420 di harga 60, fee 1 HYPE + 20.
    assert r["pair"] == "HYPE/USDC" and r["dep"] == 1400 and r["il"] == pytest.approx(-40) and r["fee"] == pytest.approx(80) and r["hodl"] == pytest.approx(-100)


def test_sureness_needs_many_pools():
    row = lambda i, e: dict(chain="S", pool=i, edge=e, dep=100)  # noqa: E731
    assert l.sureness([row(1, 5)] * 50) is None and l.sureness([row(i, 5) for i in range(10)]) is None
    s = l.sureness([row(i, 5 + i % 3) for i in range(30)])
    assert s["low"] > 0
    # Satu pool raksasa bukan bukti yang luas.
    wide = l.sureness([row(i % 6, 100 if i % 6 == 0 else -20) for i in range(60)])
    assert wide["low"] < 0 < wide["high"]


def test_screen_and_cli(tmp_path, capsys):
    db = tmp_path / "x.db"
    empty = l.build(db)
    assert empty["total"] is None and empty["has"] == dict(solana=False, evm=False)
    finder_db(tmp_path / "w.db", WALLET)
    conn = connect(db)
    save_settings(conn, dict(dlmm_wallet="AlamatContoh", evm_lp_wallet=WALLET, elysium_wallet_db=str(tmp_path / "w.db")))
    conn.close()
    d = l.build(db, "30")
    assert d["total"]["n"] == 55 and d["parts"]["Solana"]["state"] == d["parts"]["Elysium"]["state"] == "ok" and d["sure"]
    text = l.as_text(d) + json.dumps(d)
    assert "AlamatContoh" not in text and WALLET not in text
    assert l.build(db, "31") is None and l.build(db, "x") is None
    assert main(["--db", str(db), "term", "LPH", "30"]) == 0 and "LP vs HODL" in capsys.readouterr().out
    assert main(["--db", str(db), "term", "SIM", "-30,5"]) == 0 and "BTC -30%, dolar terhadap rupiah +5.0%" in capsys.readouterr().out
    assert main(["--db", str(db), "term", "LPH", "9"]) == 2


def test_dead_sources_are_reported(tmp_path, monkeypatch):
    db = tmp_path / "x.db"
    conn = connect(db)
    save_settings(conn, dict(dlmm_wallet="AlamatContoh"))
    conn.close()
    monkeypatch.setattr(t, "get", lambda *a: 1 / 0)
    d = l.build(db)
    assert d["parts"]["Solana"] == dict(state="gagal") and d["total"] is None
