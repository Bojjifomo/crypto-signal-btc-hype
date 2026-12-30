"""Tab Terminal: hitungan, cache, dan route. Offline, semua sumber diganti fixture."""

import json
import threading
import time
from collections import defaultdict
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from cryptomonitor import terminal as t
from cryptomonitor.__main__ import main
from cryptomonitor.briefing_server import BriefingState, make_handler
from cryptomonitor.lib import load_config
from tests.fixtures.terminal_feed import fake_get, fake_raw


@pytest.fixture(autouse=True)
def feed(monkeypatch):
    calls = []

    def get(url, body=None):
        calls.append(url)
        return fake_get(url, body)

    monkeypatch.setattr(t, "get", get)
    monkeypatch.setattr(t, "raw", fake_raw)
    monkeypatch.setattr(t, "cache", t.Cache())
    monkeypatch.setattr(t, "_liq", defaultdict(lambda: dict(rows={}, since=None)))
    return calls


def test_funding_is_annualised_by_each_venue_interval():
    rows = {r["symbol"]: r for r in t.funding()}
    btc = rows["BTC"]
    assert btc["hl"] == pytest.approx(10.95) and btc["binance"] == pytest.approx(43.8) and btc["bybit"] == pytest.approx(-10.95)
    assert btc["spread"] == pytest.approx(54.75)
    assert rows["HYPE"]["binance"] is None and rows["HYPE"]["spread"] is None
    assert "GONE" not in rows and "DEAD" not in t.perps()


def test_max_pain_and_put_call():
    assert t.max_pain([dict(strike=90, call=0, put=1), dict(strike=100, call=5, put=5), dict(strike=110, call=1, put=0)]) == 100
    assert t.max_pain([dict(strike=90, call=0, put=0)]) is None
    now = 1798250400
    leg = lambda name, oi: dict(instrument_name=name, open_interest=oi, volume=1, mark_iv=50, underlying_price=100)  # noqa: E731
    d = t.option_board("SOL", [leg("SOL_USDC-29JAN27-100-C", 10), leg("SOL_USDC-29JAN27-100-P", 5), leg("SOL_USDC-29JAN27-0d5-P", 5),
                               leg("SOL_USDC-1DEC26-100-C", 99), leg("XRP_USDC-29JAN27-1-C", 99), leg("ngawur", 1)], now)
    assert len(d["expiries"]) == 1 and d["pc_oi"] == 1 and d["oi_usd"] == 2000
    e = d["expiries"][0]
    assert e["strikes"][0]["strike"] == 0.5 and e["iv"] == 50
    assert e["move_pct"] == pytest.approx(50 * (e["days"] / 365) ** 0.5, rel=0.01)


def test_book_compares_both_sides_at_the_same_distance():
    side = lambda *rows: [dict(px=str(p), sz=str(s)) for p, s in rows]  # noqa: E731
    b = t.book_view([side((99.9, 1)), side((100.1, 1))], [side((99, 1), (98, 1)), side((101, 1), (120, 1000))])
    assert b["spread_bps"] == pytest.approx(20)
    assert b["ask_usd"] == 101 and b["bid_usd"] == 197  # tembok di 120 di luar jangkauan sisi bid
    assert t.book_view([[], []], [[], []])["spread_bps"] is None


def test_liquidations_in_usd_and_honest_coverage(monkeypatch, feed):
    d = t.liquidations("BTC")
    # 0,01 BTC per kontrak x 2000 kontrak x $50.000 = $1 juta buat baris pertama
    assert d["latest"][0]["usd"] == pytest.approx(1_000_000) and d["latest"][0]["side"] == "long"
    assert d["covered_h"] == pytest.approx(20.4, abs=4) and sum(h["long"] for h in d["hours"]) > 0

    now = time.time()
    page = lambda ages: [dict(details=[dict(ts=str(int((now - a) * 1000)), bkPx="100", sz="1", posSide="long") for a in ages])]  # noqa: E731
    pages = iter([page([10, 20]), page([30, 40])])
    monkeypatch.setattr(t, "LIQ_PAGES", 2)
    monkeypatch.setattr(t, "_liq", defaultdict(lambda: dict(rows={}, since=None)))
    monkeypatch.setattr(t, "cache", t.Cache())
    monkeypatch.setattr(t, "okx", lambda p: [dict(instId="BTC-USDT-SWAP", ctVal="1")] if "instruments" in p else next(pages))
    assert t.liquidations("BTC")["covered_h"] == 0.0  # batas halaman kena, jangan ngaku 24 jam


def test_liquidation_refresh_stops_at_known_rows_and_drops_old_data_after_a_gap(monkeypatch):
    now, asked = time.time(), []
    pages = {"": [5, 50]}

    def okx(path):
        if "instruments" in path:
            return [dict(instId="BTC-USDT-SWAP", ctVal="1")]
        asked.append(path)
        ages = pages.get("" if "after" not in path else "after", [])
        return [dict(details=[dict(ts=str(int((now - a) * 1000)), bkPx="100", sz="1", posSide="short") for a in ages])] if ages else []

    monkeypatch.setattr(t, "okx", okx)
    old = now - 60
    t._liq["BTC"].update(rows={"lama": dict(ts=old, px=1, usd=7, side="long")}, since=now - 40000)
    pages["after"] = [70]
    d = t.liquidations("BTC")
    assert len(asked) == 2 and d["count"] == 4 and d["covered_h"] == pytest.approx(11.1, abs=0.1)

    monkeypatch.setattr(t, "cache", t.Cache())
    monkeypatch.setattr(t, "LIQ_PAGES", 1)
    t._liq["BTC"].update(rows={"lama": dict(ts=now - 9000, px=1, usd=7, side="long")}, since=now - 40000)
    assert t.liquidations("BTC")["count"] == 2


def test_reads_follow_price_oi_and_funding():
    st = dict(oi_24h_pct=6, ratio=3, ratio_rank=99)
    titles = [r["title"] for r in t.reads(dict(change_24h_pct=-4, funding_apr_pct=40), st, None, None)]
    assert titles == ["Turun dengan posisi baru", "Long mulai mahal", "Akun ritel numpuk di long"]
    st = dict(oi_24h_pct=-6, ratio=None, ratio_rank=None)
    assert t.reads(dict(change_24h_pct=4, funding_apr_pct=-9), st, None, None)[0]["title"] == "Naik karena short tutup"
    assert t.reads(dict(change_24h_pct=None, funding_apr_pct=None), dict(st, oi_24h_pct=None), None, None) == []


def test_one_dead_source_only_empties_its_panel(monkeypatch):
    def get(url, body=None):
        if "okx" in url or "deribit" in url:
            raise TimeoutError
        return fake_get(url, body)

    monkeypatch.setattr(t, "get", get)
    d = t.screen("btc", "4H")
    assert d["symbol"] == "BTC" and d["tf"] == "4h" and len(d["candles"]) == 300
    assert d["flow"] is None and d["options"] is None and d["fundamentals"]
    assert t.cache.health["OKX"]["error"] and not t.cache.health["Hyperliquid"]["error"]
    assert "OI 24 jam –" in t.as_text(d)


def test_cache_shares_results_backs_off_and_serves_old_value():
    c, n = t.Cache(), []

    def fail():
        n.append(1)
        raise OSError

    assert c("k", 60, lambda: 1) == 1 and c("k", 60, fail) == 1 and not n
    assert c("k", 0, fail) == 1 and c("k", 0, fail) == 1 and len(n) == 1
    with pytest.raises(OSError):
        c("baru", 60, fail)
    with pytest.raises(ConnectionError):
        c("baru", 60, fail)
    assert len(n) == 2


def test_unknown_codes_never_reach_a_url(feed):
    t.perps()
    feed.clear()
    for code, arg in [("../x", ""), ("BTC&x=1", ""), ("ZZZ", ""), ("", ""), ("OPT", "DOGE"), ("BTC", "7m")]:
        assert t.screen(code, arg) is None
    assert not feed
    assert t.resolve("kpepe") == "kPEPE"


def test_routes_and_vendored_chart(tmp_path):
    state = BriefingState(tmp_path / "m.db", load_config())
    with ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state)) as srv:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_port}"
        read = lambda p: urlopen(base + p, timeout=10).read()  # noqa: E731
        for code, kind in [("HYPE", "asset"), ("FUND", "fund"), ("OPT&arg=SOL", "opt"), ("LIQ", "liq")]:
            d = json.loads(read(f"/api/term/screen?code={code}"))
            assert d["kind"] == kind and d["text"].startswith("# ")
        assert json.loads(read("/api/term/tick?s=btc&tf=1h"))["book"]["bids"]
        assert "BTC" in json.loads(read("/api/term/symbols"))["symbols"]
        assert json.loads(read("/api/term/health"))["sources"]["OKX"]["ok_at"]
        assert b"TradingView Lightweight Charts" in read("/static/lightweight-charts.js")[:200]
        for path in ("/api/term/screen?code=ZZZ", "/api/term/apa", "/api/term/tick?s=BTC&tf=9z", "/static/../config.toml", "/static/x.js"):
            with pytest.raises(HTTPError) as e:
                read(path)
            assert e.value.code == 404
        srv.shutdown()


def test_cli(capsys):
    assert main(["term", "HYPE"]) == 0 and "# HYPE" in capsys.readouterr().out
    assert main(["term", "FUND", "--json"]) == 0 and json.loads(capsys.readouterr().out)["kind"] == "fund"
    assert main(["term", "ZZZ"]) == 2
    assert main(["term", "check"]) == 0 and "GAGAL" not in capsys.readouterr().out


def test_check_reports_a_broken_source(monkeypatch, capsys):
    monkeypatch.setattr(t, "options", lambda s: 1 / 0)
    assert main(["term", "check"]) == 1 and "GAGAL Deribit opsi BTC" in capsys.readouterr().out


def test_search_finds_coins_pools_and_says_what_failed(monkeypatch):
    pool = dict(chainId="solana", dexId="meteora", url="https://dexscreener.com/solana/p", baseToken=dict(address="Abc", symbol="PEPE", name="Pepe"),
                quoteToken=dict(symbol="SOL"), priceUsd="0.5", liquidity=dict(usd=10))
    urls = []

    def get(url, body=None):
        urls.append(url)
        if "coingecko.com" in url:
            if "/search" in url:
                return {"coins": [{"id": "pepe"}]}
            return [dict(id="pepe", name="Pepe", symbol="pepe", current_price=1.5, market_cap=9e6, market_cap_rank=30, total_volume=5)]
        if "dexscreener.com" in url:
            return {"pairs": [pool, dict(pool, liquidity=dict(usd=99), chainId="base"), dict(pool, url="javascript:x")]}
        return fake_get(url, body)

    monkeypatch.setattr(t, "get", get)
    d = t.screen("CARI", 'pepe"&x=1/..')
    assert d["query"] == "pepe x 1 .." and not any("&x=1" in u or '"' in u for u in urls)
    d = t.screen("CARI", "pepe")
    assert d["coins"][0]["symbol"] == "PEPE" and [p["chain"] for p in d["pools"]] == ["base", "solana"] and d["perp"] == "kPEPE"
    assert "PEPE | Pepe | $1.50" in t.as_text(d)
    assert t.screen("CARI", "x") is None and t.screen("CARI", "") is None

    def half(url, body=None):
        if "coingecko.com" in url:
            raise OSError("down")
        return get(url, body)

    monkeypatch.setattr(t, "cache", t.Cache())
    monkeypatch.setattr(t, "get", half)
    d = t.screen("CARI", "pepe")
    assert d["coins"] is None and d["pools"] and "gagal dibaca" in t.as_text(d)


def test_a_coin_sold_per_thousand_opens_by_its_own_name():
    assert t.resolve("PEPE") == "kPEPE"
