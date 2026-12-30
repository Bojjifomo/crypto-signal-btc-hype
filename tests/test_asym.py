import json
import time

import pytest

from cryptomonitor import asym as a
from cryptomonitor import terminal as t
from cryptomonitor.portfolio import BadInput
from tests.fixtures.terminal_feed import fake_get, fake_raw

DAY = t.DAY


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(t, "cache", t.Cache())
    monkeypatch.setattr(t, "get", fake_get)
    monkeypatch.setattr(t, "raw", fake_raw)


@pytest.fixture
def feed(monkeypatch):
    px = {s: dict(price=100.0, bars=[], splits=[]) for s in a.ASSETS}
    monkeypatch.setattr(a, "quote", lambda s: px[s])
    return px


def test_first_hit_counts_the_stop_first_and_the_gap():
    assert a.first_hit([(80, 120, 100), (90, 180, 170)], 100, 75) == (1, 0.75)
    assert a.first_hit([(70, 180, 160)], 100, 75) == (0, -0.25)  # Dua-duanya kena di hari yang sama.
    assert a.first_hit([(50, 60, 55)], 100, 75) == (0, pytest.approx(-0.45))
    assert a.first_hit([(80, 120, 100)], 100, 75) is None


def test_bands():
    assert [a.band("dd", x) for x in (0, -0.05, -0.4, -0.41, -0.99)] == [0, 0, 4, 4, 9]
    assert [a.band("mvrv", x) for x in (0.5, 0.8, 0.97, 1, 5)] == [0, 1, 1, 2, 5]


def test_shipped_rates_are_complete():
    d = a.rates()
    assert set(d["assets"]) == set(a.ASSETS) and 25 <= d["loss_pct"] < 40
    for x in d["assets"].values():
        assert all(0 < lo <= hi < 100 for lo, hi in (x["odds"][str(k)] for k in a.TARGETS))
        assert all(z["win"] <= z["n"] for z in x["zones"].values())


def test_zone_uses_highest_close_and_splits_after_the_study():
    x = dict(by="dd", top=200, zone_peers=3, base=40, zones={str(i): dict(win=0, n=0, peer=i) for i in range(10)})
    q = dict(price=100, bars=[(0, 90, 500, 150)], splits=[])
    assert a.where(x, q, "2026-12-30")["x"] == pytest.approx(-0.5)
    after, before = a.calendar.timegm((2027, 1, 5, 0, 0, 0)), a.calendar.timegm((2026, 1, 5, 0, 0, 0))
    assert a.where(x, dict(q, splits=[(before, 10)]), "2026-12-30")["x"] == pytest.approx(-0.5)
    assert a.where(x, dict(q, price=20, bars=[], splits=[(after, 10)]), "2026-12-30")["x"] == 0


def test_settle_ignores_the_entry_day_and_follows_splits():
    now = int(time.time())
    row = dict(entry=100, target=75, opened_at=now - 3 * DAY)
    q = dict(price=100, splits=[], bars=[(now - 3 * DAY, 10, 500, 100)])
    assert a.settle(row, q) is None
    q["bars"].append((now - DAY, 70, 110, 100))  # Server mati waktu itu, tetap ketahuan.
    assert a.settle(row, q) == ("rugi", now - DAY)
    assert a.settle(row, dict(price=10, bars=[], splits=[(now - DAY, 10)])) is None


def test_watch_reports_once_after_it_was_sent(tmp_path, feed):
    db = tmp_path / "x.db"
    a.save(db, dict(do="add", symbol="BTC", entry="100", target=75, idr="30"))
    assert a.check(db) == [] and a.build(db)["log"] == dict(open=3, done=0, win=0)
    feed["BTC"]["price"] = 74.0
    news = a.check(db)
    assert [r["state"] for r in news] == ["rugi"] and a.check(db) == news  # Belum terkirim, jadi masih diantre.
    assert "BTC kena batas rugi -25%" in a.message(news)
    a.told(db, [news[0]["id"]])
    assert a.check(db) == []
    d = a.build(db)
    assert d["bets"][0]["state"] == "rugi" and d["log"] == dict(open=2, done=1, win=0)


def test_dead_source_keeps_bets_running(tmp_path, feed, monkeypatch):
    db = tmp_path / "x.db"
    a.save(db, dict(do="add", symbol="NVDA", entry=100, target=50))

    def quote(s):
        if s == "NVDA":
            raise ConnectionError
        return feed[s]

    monkeypatch.setattr(a, "quote", quote)
    assert a.check(db) == []
    d = a.build(db)
    assert d["bets"][0]["state"] == "jalan" and d["bets"][0]["price"] is None and d["cards"][2]["price"] is None


def test_save_rejects_bad_input(tmp_path, feed):
    db = tmp_path / "x.db"
    bad = [dict(), dict(do="risk", risk="nan"), dict(do="risk", risk=-1), dict(do="add", symbol="DOGE", entry=1, target=75), dict(do="add", symbol="BTC", entry=100, target=30),
           dict(do="add", symbol="BTC", entry=140, target=75), dict(do="add", symbol="BTC", entry=50, target=75), dict(do="del", id="1")]
    for body in bad:
        with pytest.raises(BadInput):
            a.save(db, body)
    a.save(db, dict(do="risk", risk="12.5"))
    a.save(db, dict(do="add", symbol="BTC", entry=100, target=100))
    d = a.build(db)
    assert d["risk"] == 12.5 and d["bets"][0]["idr"] is None and d["bets"][0]["goal"] == 200
    a.save(db, dict(do="del", id=d["bets"][0]["id"]))
    assert a.build(db)["bets"] == []


def test_screen_and_text(tmp_path):
    mine, d = t.own_screen(tmp_path / "x.db", "asim")
    assert mine and d["kind"] == "asim" and json.dumps(d) and all(c["zone"] for c in d["cards"])
    assert "HYPE" in d["text"] and "data kurang" in d["text"]
