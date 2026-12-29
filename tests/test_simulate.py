import math
import random
from datetime import date, timedelta

import pytest

from cryptomonitor import portfolio, simulate as s
from cryptomonitor import terminal as t
from tests.fixtures.terminal_feed import WALLET, fake_get, fake_raw


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(t, "cache", t.Cache())
    monkeypatch.setattr(t, "get", fake_get)
    monkeypatch.setattr(t, "raw", fake_raw)


@pytest.fixture
def db(tmp_path):
    p = tmp_path / "x.db"
    portfolio.update(p, dict(action="wallet", address=WALLET))
    return p


def test_parse():
    assert s.parse("") == dict(btc=-30, idr=0, days=30) and s.parse("-50,5,7") == dict(btc=-50, idr=5, days=7) and s.parse("ep:2020-03-12") == dict(ep="2020-03-12")
    assert [s.parse(x) for x in ("-100", "abc", "10,5,31", "nan", "1,2,30,4", "ep:apa")] == [None] * 6


def test_beta_recovers_the_truth():
    rng, a, b, x, y = random.Random(2), {}, {}, 0.0, 0.0
    for i in range(500):
        d, r = date(2024, 1, 1) + timedelta(days=i), rng.gauss(0, 0.03)
        x, y = x + r, y + 1.5 * r + rng.gauss(0, 0.02)
        a[d], b[d] = math.exp(x), math.exp(y)
    got = s.beta(b, a)
    assert abs(got["beta"] - 1.5) < 2.5 * got["se"] and got["se"] < 0.2 and got["r2"] > 0.7
    mid, low, high = s.move(got, -0.3, 30)
    assert low < mid < high < 0 and s.move(got, -0.3, 90)[1] < low
    assert s.beta(dict(list(b.items())[:60]), a) is None


def test_lp_value():
    assert s.lp_value(1, 20) == pytest.approx(1)
    assert s.lp_value(2, 20) == s.lp_value(1.2, 20)  # Di atas range isinya dolar semua.
    assert s.lp_value(0.4, 20) == pytest.approx(s.lp_value(0.8, 20) / 2)  # Di bawah range isinya koin semua.
    assert 0.5 < s.lp_value(0.5, 20) / 0.5 / 1.0 < 1.1 and s.lp_value(0.5, 20) < 0.75


def test_screen(db):
    flat = s.build(db, "0,0,7")
    port = portfolio.build(db)
    assert flat["before"] == pytest.approx(port["total"]) and flat["after"]["mid"] == pytest.approx(port["total"])
    d = s.build(db, "-30")
    btc = next(r for r in d["rows"] if r["name"] == "BTC")
    assert btc["mid"] == pytest.approx(btc["value"] * -0.3) and d["after"]["low"] <= d["after"]["mid"] <= d["after"]["high"]
    assert WALLET[2:] not in s.as_text(d) and s.build(db, "ngawur") is None


def test_perp_loss_stops_at_liquidation(db, monkeypatch):
    monkeypatch.setattr(s, "beta", lambda *a: dict(beta=1.0, se=0.0, resid=0.0, r2=1.0, n=100))
    d = s.build(db, "-50")
    r = next(r for r in d["rows"] if r["group"] == "Perp")
    assert r["note"] == "kena likuidasi" and r["mid"] == pytest.approx(-3000 * 0.1)  # Harga $60, likuidasi $54.
    assert any("likuidasi" in x["title"] for x in d["reads"])


def test_rupiah_side(db):
    before = s.build(db, "0")["before"]
    assert "tersimpan" in s.save(db, dict(idr_cash="1000000", range="25", nggak_ada="5"))
    assert s.extras(db) == dict(idr_cash=1e6, range=25)
    d = s.build(db, "0,25,30")
    r = next(r for r in d["rows"] if r["name"] == "Kas rupiah")
    assert d["before"] == pytest.approx(before + 1e6 / d["fx"]) and r["mid"] == pytest.approx(-0.2 * r["value"])
    with pytest.raises(portfolio.BadInput):
        s.save(db, dict(range="0.1"))
    s.save(db, {})
    assert s.extras(db) == {}


def test_episode_uses_real_moves(db):
    ep = s.build(db, "0")["episodes"][0]
    d = s.build(db, "ep:" + ep["end"])
    assert d["scenario"]["btc"] == ep["btc"] and next(r for r in d["rows"] if r["name"] == "BTC")["move"] == pytest.approx(ep["btc"])
    assert s.build(db, "ep:1999-01-01") is None
