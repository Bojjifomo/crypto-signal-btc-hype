"""PORT: hitungan nilai, P&L, catatan manual, dan keamanan route. Offline."""

import json
import threading
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from cryptomonitor import portfolio as p
from cryptomonitor import terminal as t
from cryptomonitor.__main__ import main
from cryptomonitor.briefing_server import BriefingState, make_handler
from cryptomonitor.lib import load_config
from tests.fixtures.terminal_feed import WALLET, fake_get


@pytest.fixture(autouse=True)
def db(monkeypatch, tmp_path):
    monkeypatch.setattr(t, "get", fake_get)
    monkeypatch.setattr(t, "cache", t.Cache())
    return tmp_path / "m.db"


def rows(db):
    return {(r["symbol"], r["place"]): (r["qty"], r["avg"]) for r in p.load(db)[1]}


def swap(monkeypatch, **answers):
    """Ganti jawaban beberapa tipe request Hyperliquid."""

    def get(url, body=None):
        if body and body["type"] in answers:
            v = answers[body["type"]]
            if isinstance(v, Exception):
                raise v
            return v(body) if callable(v) else v
        return fake_get(url, body)

    monkeypatch.setattr(t, "get", get)


def test_unified_account_never_counts_perp_equity_twice(db, monkeypatch):
    p.update(db, dict(action="wallet", address=WALLET))
    d = p.build(db)
    # 5000 USDC + 150 HYPE x 70 + 0,1 BTC x 50.000 + 250 vault. Equity perp 330 sudah ada di dalam USDC.
    assert d["total"] == pytest.approx(20750) and d["cash"] == 5000 and d["mismatch"] is None
    swap(monkeypatch, userAbstraction="disabled")
    monkeypatch.setattr(t, "cache", t.Cache())
    assert p.build(db)["total"] == pytest.approx(21080)


def test_pnl_uses_only_lots_with_a_known_cost(db):
    p.update(db, dict(action="wallet", address=WALLET))
    a = {x["symbol"]: x for x in p.build(db)["assets"]}
    assert a["HYPE"]["qty"] == 150 and a["HYPE"]["no_cost"] == 50 and a["HYPE"]["hl_no_cost"]
    assert a["HYPE"]["avg"] == 50 and a["HYPE"]["pnl"] == pytest.approx(2000)
    assert a["BTC"]["pnl"] == pytest.approx(-1000) and "UBTC" not in a
    p.update(db, dict(action="cost", symbol="hype", price=40))
    p.update(db, dict(action="buy", symbol="btc", qty=0.1, price=40000, place="Cold"))
    d = p.build(db)
    a = {x["symbol"]: x for x in d["assets"]}
    assert a["HYPE"]["no_cost"] == 0 and a["HYPE"]["pnl"] == pytest.approx(3500)
    assert a["BTC"]["qty"] == pytest.approx(0.2) and a["BTC"]["avg"] == pytest.approx(50000)
    assert d["unpriced"] == ["ANEH"] and d["pnl"] == pytest.approx(3500 + 0 - 300)
    assert [r["place"] for r in d["manual"]] == ["Cold"]


def test_perp_risk_and_exposure(db):
    p.update(db, dict(action="wallet", address=WALLET))
    d = p.build(db)
    sol = d["perps"][0]
    assert sol["mark"] == 60 and sol["liq_pct"] == pytest.approx(10) and sol["funding"] == -12.5
    assert sol["funding_day"] == pytest.approx(-3000 * 10.95 / 36500)
    assert d["exposure"] == pytest.approx(10500 + 5000 + 3000) and d["drop_20"] == pytest.approx(-3700)
    assert d["reads"][0]["title"] == "SOL long 10% dari likuidasi" and d["reads"][0]["tone"] == "red"
    short = p.combine(dict(p.wallet(WALLET), perps=[dict(sol, side="short")]), [], t.perps(), p.spot_prices())
    assert short["exposure"] == pytest.approx(12500) and short["perps"][0]["funding_day"] > 0


def test_a_failed_wallet_is_said_out_loud(db, monkeypatch):
    p.update(db, dict(action="wallet", address=WALLET))
    p.update(db, dict(action="buy", symbol="BTC", qty=1, price=40000))
    swap(monkeypatch, spotClearinghouseState=TimeoutError())
    d = p.build(db)
    assert d["wallet_ok"] is False and d["total"] == 50000 and "PERINGATAN" in p.as_text(d)
    monkeypatch.setattr(t, "cache", t.Cache())
    swap(monkeypatch, delegatorSummary=TimeoutError())
    d = p.build(db)
    assert d["wallet_ok"] and d["missing"] == ["stake HYPE"]
    assert d["mismatch"] == pytest.approx(3500)


def test_buy_sell_set_delete(db):
    p.update(db, dict(action="buy", symbol="BTC", qty="1", price="40000", place="A"))
    assert "$45,000" in p.update(db, dict(action="buy", symbol="btc", qty=1, price=50000, place="A"))
    assert "untung $5.0K" in p.update(db, dict(action="sell", symbol="BTC", qty=1, price=50000, place="A"))
    assert rows(db) == {("BTC", "A"): (1, 45000)}
    with pytest.raises(p.BadInput, match="cuma ada 1"):
        p.update(db, dict(action="sell", symbol="BTC", qty=2, place="A"))
    p.update(db, dict(action="sell", symbol="BTC", qty=1, place="A"))
    assert rows(db) == {}
    p.update(db, dict(action="set", symbol="ETH", qty=2))
    assert "belum ada" in p.update(db, dict(action="buy", symbol="ETH", qty=1, price=1000)) and rows(db) == {("ETH", "Lainnya"): (3, None)}
    p.update(db, dict(action="delete", symbol="ETH", place="Lainnya"))
    assert rows(db) == {}


def test_thousand_unit_perps_are_priced_per_coin(db):
    p.update(db, dict(action="buy", symbol="pepe", qty=1_000_000, price=0.000004, place="A"))
    a = p.build(db)["assets"][0]
    assert a["symbol"] == "PEPE" and a["code"] == "kPEPE" and a["value"] == pytest.approx(4.2)


@pytest.mark.parametrize("body", [
    dict(action="wallet", address="0x123"), dict(action="wallet", address="a" * 64), dict(action="buy", symbol="ZZZ", qty=1, price=1),
    dict(action="buy", symbol="BTC", qty="nan", price=1), dict(action="buy", symbol="BTC", qty=-1, price=1), dict(action="buy", symbol="BTC", qty=1),
    dict(action="set", symbol="BTC", qty=0), dict(action="buy", symbol="BTC", qty=1, price=1, place="@hl"), dict(action="hapus semua"), {},
])
def test_bad_input_changes_nothing(db, body):
    with pytest.raises(p.BadInput):
        p.update(db, body)
    assert p.load(db) == ("", [])


def test_empty_portfolio(db):
    d = p.build(db)
    assert not d["configured"] and d["total"] == 0 and d["pnl"] is None and d["reads"] == [] and "Belum ada" in p.as_text(d)


def test_first_entry_does_not_trigger_warnings(db):
    p.update(db, dict(action="buy", symbol="BTC", qty=1, price=50000))
    assert p.build(db)["reads"] == []
    p.update(db, dict(action="buy", symbol="HYPE", qty=1, price=70))
    p.update(db, dict(action="set", symbol="USDC", qty=100))
    assert [r["title"] for r in p.build(db)["reads"]] == ["100% ada di BTC", "Kas hampir habis"]


def test_route_guards_writes_and_never_leaks_the_address(db, capsys):
    state = BriefingState(db, load_config())
    with ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state)) as srv:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_port}"

        def post(body, origin=base):
            req = Request(base + "/api/term/port", json.dumps(body).encode(), {"Origin": origin, "Content-Type": "application/json"})
            return json.loads(urlopen(req, timeout=5).read())

        with pytest.raises(HTTPError) as e:
            post(dict(action="wallet", address=WALLET), "https://evil.example")
        assert e.value.code == 403 and p.load(db)[0] == ""
        assert post(dict(action="wallet", address=WALLET))["ok"]
        for bad in ([], dict(action="wallet", address="0xsalah")):
            with pytest.raises(HTTPError) as e:
                post(bad)
            assert e.value.code == 400
        raw = urlopen(base + "/api/term/screen?code=PORT", timeout=5).read().decode()
        d = json.loads(raw)
        assert d["wallet"] == "0xabab…abab" and WALLET not in raw and "0xabab" not in d["text"]
        assert WALLET not in urlopen(base + "/api/term/health", timeout=5).read().decode()
        assert WALLET not in urlopen(base + "/api/settings", timeout=5).read().decode()
        srv.shutdown()
    assert main(["--db", str(db), "term", "port"]) == 0
    out = capsys.readouterr()
    assert "# Portofolio $20.8K" in out.out and WALLET not in out.out + out.err
