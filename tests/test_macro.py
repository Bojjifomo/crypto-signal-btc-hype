"""FED, YLD, CORR. Offline, semua sumber diganti fixture."""

import json
from datetime import datetime, timezone

import pytest

from cryptomonitor import macro as m
from cryptomonitor import terminal as t
from cryptomonitor.__main__ import main
from tests.fixtures.terminal_feed import fake_get, fake_raw


@pytest.fixture(autouse=True)
def feed(monkeypatch):
    monkeypatch.setattr(t, "get", fake_get)
    monkeypatch.setattr(t, "raw", fake_raw)
    monkeypatch.setattr(t, "cache", t.Cache())


def broken(monkeypatch, *names):
    def get(url, body=None):
        if any(n in url for n in names):
            raise TimeoutError
        return fake_get(url, body)

    monkeypatch.setattr(t, "get", get)


def event(end, probs):
    names = {v: k for k, v in m.MOVES.items()}
    return dict(endDate=end, markets=[dict(groupItemTitle=names[k], outcomePrices=json.dumps([str(v), "0"])) for k, v in probs.items()])


def test_meeting_time_is_two_pm_new_york_on_the_decision_day():
    p = {-50: 0, -25: 0, 0: 0.5, 25: 0.5, 50: 0}
    rows = m.meetings([event("2027-03-18T03:59:00Z", p), event("2027-01-28T04:59:00Z", p)], 1_700_000_000)
    assert [r["date"] for r in rows] == ["2027-01-27", "2027-03-17"]
    hours = [datetime.fromtimestamp(r["ts"], timezone.utc).hour for r in rows]
    assert hours == [19, 18]  # jam musim dingin lalu musim panas
    assert rows[0]["expected_bps"] == 12.5 and m.meetings([event("2020-01-28T04:59:00Z", p)], 1_700_000_000) == []


def test_probabilities_are_normalised_and_broken_markets_skipped():
    r = m.meetings([event("2027-01-28T04:59:00Z", {-50: 0.02, -25: 0.02, 0: 0.2, 25: 0.8, 50: 0.06})], 0)[0]
    assert r["cut"] + r["hold"] + r["hike"] == pytest.approx(100) and r["best"] == 25 and r["best_pct"] == pytest.approx(0.8 / 1.1 * 100)
    assert m.meetings([event("2027-01-28T04:59:00Z", {0: 0.5, 25: 0.5})], 0) == []
    assert m.meetings([event("2027-01-28T04:59:00Z", {-50: 0, -25: 0, 0: 0.1, 25: 0.1, 50: 0})], 0) == []


def test_fed_path_adds_up_and_uses_the_month_after_the_meeting():
    d = m.fed()
    a, b = d["meetings"]
    assert a["path"] == pytest.approx(4.14 + a["expected_bps"] / 100)
    assert b["path"] == pytest.approx(a["path"] + b["expected_bps"] / 100)
    y, mo = map(int, a["date"].split("-")[:2])
    want = f"{y + mo // 12}-{mo % 12 + 1:02d}"
    assert a["futures"] == next(f["rate"] for f in d["futures"] if f["month"] == want)


def test_fed_survives_each_source_and_fails_without_any(monkeypatch):
    broken(monkeypatch, "polymarket")
    d = m.fed()
    assert d["meetings"] == [] and d["futures"] and d["reads"] == []
    monkeypatch.setattr(t, "cache", t.Cache())
    broken(monkeypatch, "newyorkfed", "/ZQ")
    d = m.fed()
    assert d["meetings"][0]["path"] is None and d["effr"] is None and "–" in m.as_text(d)
    monkeypatch.setattr(t, "cache", t.Cache())
    broken(monkeypatch, "polymarket", "newyorkfed", "/ZQ")
    with pytest.raises(ConnectionError):
        m.fed()


def test_fed_reads_flag_disagreement_and_deadline():
    row = dict(ts=100_000, date="2027-01-27", best=25, best_pct=60, change_1w=-8, path=4.4, futures=4.1)
    titles = [r["title"] for r in m.fed_reads(dict(meetings=[row], effr=4.14), 40_000)]
    assert titles == ["27 Jan: pasar belum yakin", "Keputusan Fed tinggal 17 jam", "Arahnya naik sekitar 26 bps sampai 27 Jan", "Dua pasar nggak sepakat"]


def test_curve_parsing_and_lookback():
    rows = m.parse_curve('Date,"1 Mo","2 Yr","10 Yr"\n12/24/2026,4.35,4.85,5.04\n12/23/2026,,4.86,\nrusak,1,2,3\n')
    assert rows["2026-12-24"] == {"1 Mo": 4.35, "2 Yr": 4.85, "10 Yr": 5.04} and rows["2026-12-23"] == {"2 Yr": 4.86} and len(rows) == 2
    from datetime import date
    assert m.before(rows, date(2026, 12, 27)) == rows["2026-12-24"] and m.before(rows, date(2027, 2, 1)) is None
    assert m.parse_curve('Date,"10 YR"\n12/24/2026,2.87\n') == {"2026-12-24": {"10 Yr": 2.87}}


def test_yields_spreads_and_reads(monkeypatch):
    d = m.yields()
    by = {c["key"]: c for c in d["curve"]}
    assert d["s2s10"] == pytest.approx((by["10 Yr"]["now"] - by["2 Yr"]["now"]) * 100)
    assert d["breakeven"] == pytest.approx(by["10 Yr"]["now"] - d["real10"]) and by["10 Yr"]["y1"] is not None and len(d["series"]) > 200
    flat = dict(d, curve=[dict(key="2 Yr", now=5.0, m1=4.7), dict(key="10 Yr", now=4.8, m1=4.7)], s2s10=-20, real10=None)
    titles = [r["title"] for r in m.yield_reads(flat)]
    assert titles == ["Yield lagi naik", "Kurva terbalik"]
    monkeypatch.setattr(t, "cache", t.Cache())
    monkeypatch.setattr(t, "raw", lambda url, body=None: fake_raw(url) if "real_yield" not in url else 1 / 0)
    assert m.yields()["real10"] is None


def test_correlation_maths():
    a = [1.0, -2.0, 3.0, 0.5, -1.0, 2.0, 0.0, 1.5, -0.5, 2.5]
    assert m.pearson(a, [2 * x + 1 for x in a]) == pytest.approx(1) and m.pearson(a, [-x for x in a]) == pytest.approx(-1)
    assert m.pearson(a, [1.0] * 10) is None and m.pearson(a[:5], a[:5]) is None
    d = m.corr()
    assert len(d["days"]) == len(d["returns"]["BTC"]) >= 90
    for g in d["grid"].values():
        assert all(g[i][i] == 1 and g[i][j] == pytest.approx(g[j][i]) for i in range(len(g)) for j in range(len(g)))
    assert all(datetime.fromisoformat(x).weekday() < 5 for x in d["days"])  # akhir pekan kripto digabung ke Senin
    assert d["days"][-1] < datetime.now(timezone.utc).date().isoformat()  # hari berjalan nggak ikut


def test_corr_drops_a_dead_asset_and_needs_btc(monkeypatch):
    broken(monkeypatch, "NVDA")
    d = m.corr()
    assert d["missing"] == ["NVDA"] and "NVDA" not in d["names"]
    monkeypatch.setattr(t, "cache", t.Cache())
    broken(monkeypatch, "hyperliquid")
    with pytest.raises(ConnectionError):
        m.corr()


def test_text_and_cli(capsys):
    for code, start in (("FED", "# The Fed"), ("yld", "# Yield US Treasury"), ("CORR", "# Korelasi")):
        assert main(["term", code]) == 0 and capsys.readouterr().out.startswith(start)
