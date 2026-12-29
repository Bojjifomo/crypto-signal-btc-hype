import io
import math
import random
import zipfile
from datetime import date, timedelta

import pytest

from cryptomonitor import flows as f
from cryptomonitor import terminal as t
from tests.fixtures.terminal_feed import fake_get, fake_raw

D0 = date(2020, 1, 1)
DAYS = [D0 + timedelta(days=i) for i in range(1500)]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(t, "cache", t.Cache())
    monkeypatch.setattr(t, "get", fake_get)
    monkeypatch.setattr(t, "raw", fake_raw)


def test_fund_flow_counts_units_not_price():
    a, b, c, d = DAYS[:4]
    got = f.fund_flow({a: (100, 1000), b: (110, 1000), c: (110, 1100), d: (55, 2200)})
    assert got[b][0] == 0  # Harga naik doang bukan uang masuk.
    assert got[c] == (11000, 121000)
    assert got[d][0] == pytest.approx(0)  # Pecah saham 2:1.


def test_nav_rejects_a_changed_table():
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as x:
        x.writestr("xl/sharedStrings.xml", "<si><t>Apa</t></si>")
        x.writestr("xl/worksheets/sheet1.xml", '<row><c r="A1" t="s"><v>0</v></c></row>')
    with pytest.raises(ValueError):
        f.parse_nav(z.getvalue())


def test_link_is_not_fooled_by_smooth_noise():
    """Dua deret mulus yang nggak ada hubungannya nggak boleh sering dibilang nyambung."""
    rng, wrong = random.Random(3), 0
    for _ in range(20):
        walks = []
        for _ in range(2):
            v, out = 0.0, []
            for _ in range(600):
                v = 0.97 * v + rng.gauss(0, 1)
                out.append(v)
            walks.append(out)
        wrong += f.link(*walks)["p"] < 0.05
    assert wrong <= 4
    x = [rng.gauss(0, 1) for _ in range(600)]
    assert f.link(x, [v + rng.gauss(0, 1) for v in x])["p"] < 0.01
    assert f.link(x[:50], x[:50]) is None


def test_votes_only_use_the_past():
    s = dict(series={d: float(i % 100) for i, d in enumerate(DAYS)})
    cut = dict(series=dict(list(s["series"].items())[:900]))
    full, short = f.votes(s), f.votes(cut)
    assert all(full[d] == short[d] for d in short)


def test_status_needs_two_sources_that_agree():
    assert [f.combine(v) for v in ([1], [1, 1], [1, 1, 0], [1, 1, -1], [-1, 0], [-1, -1, 0])] == [None, 1, 1, 0, 0, -1]
    assert f.vote(0.5, 90) == 1 and f.vote(-0.1, 90) == 0 and f.vote(0.5, 50) == 0 and f.vote(-1, 10) == -1


def test_release_lag_is_respected():
    sigs = {k: dict(series={d: 1.0 if i < 1000 else 5.0 for i, d in enumerate(DAYS)}, lag=4) for k in "ab"}
    states = f.timeline(sigs, DAYS[990], DAYS[1010])
    assert min(d for d, s in states.items() if s == 1) == DAYS[1004]


def test_rrg_score_is_one_sigma_for_noise():
    rng, got = random.Random(5), []
    for _ in range(400):
        got.append(f.rotate([rng.gauss(0, 0.03) for _ in range(60)], 59))
    for k in (0, 1):
        assert math.sqrt(sum(g[k] ** 2 for g in got) / len(got)) == pytest.approx(1, abs=0.15)
    steps = [rng.gauss(0, 0.01) for _ in range(60)]
    assert f.rotate(steps, 20) is None
    assert f.rotate([s + (0.02 if i > 45 else 0) for i, s in enumerate(steps)], 59)[0] > 2


def test_flow_screen():
    d = f.flow()
    assert not d["missing"] and len(d["crypto"]) == 3 and d["state"] in (-1, 0, 1)
    assert {r["code"] for r in d["funds"]} >= {"XLK", "SPY", "GLD", "BTC"}
    # Unit XLK di data contoh gerak maksimal beberapa persen. Kalau pecah sahamnya kehitung, angkanya puluhan persen.
    assert all(abs(r["pct20"]) < 5 for r in d["funds"] if r["code"] != "BTC")
    assert len(d["tests"]) == 4 and d["reads"] and "Uji" in f.as_text(d)


def test_flow_survives_missing_sources(monkeypatch):
    monkeypatch.setattr(t, "raw", lambda *a: 1 / 0)
    d = f.flow()
    assert "ETF BTC" in d["missing"] and "Teknologi" in d["missing"] and d["funds"] == [] and len(d["crypto"]) == 2
    monkeypatch.setattr(t, "cache", t.Cache())
    monkeypatch.setattr(t, "get", lambda *a: 1 / 0)
    with pytest.raises(ConnectionError):
        f.flow()


def test_rrg_screen():
    d = f.rrg()
    assert set(d["groups"]) == {"aset", "sektor"} and set(d["groups"]["aset"]) == {"SPY", "BTC", "USD"}
    names = [r["name"] for r in d["groups"]["aset"]["BTC"]]
    assert "BTC" not in names and "HYPE" in names
    for r in d["groups"]["aset"]["SPY"]:
        assert r["q"] == f.quadrant(r["x"], r["y"]) and 1 <= len(r["trail"]) <= f.TRAIL and r["clear"] == (math.hypot(r["x"], r["y"]) >= 2)
    assert "RRG" in f.as_text(d)
