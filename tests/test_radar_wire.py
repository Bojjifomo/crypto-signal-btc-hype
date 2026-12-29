"""Offline contract tests. No live feeds or production state."""

import json
import sqlite3
import threading
import time
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import pytest
from cryptomonitor import radar_wire as w
from cryptomonitor.briefing_server import BriefingState, make_handler
from cryptomonitor.lib import load_config

NOW = 1700000000


@pytest.fixture
def state(tmp_path):
    state = BriefingState(tmp_path / "monitor.db", load_config())
    state._snapshot = dict(
        generated_at=NOW,
        settings={"secret": "hidden"},
        core=dict(
            assets={
                "BTC": dict(
                    v2_mult=0, top_zone=dict(low=10, high=20), rev_label="watch"
                )
            }
        ),
        holdings={"SOL": dict(lp_stance="tight"), "HYPE": dict(v2_mult=1.5)},
        bond_regime=dict(label="stress", us10y=4.2),
        venue_safety=dict(
            usdc_price=0.999,
            overall_status="WATCH",
            venues=[dict(name="Kamino", severity="WARNING", tvl=dict(tvl_usd=800))],
        ),
        ihsg=dict(
            ihsg=dict(price=7000),
            readiness=dict(score=3, verdict="wait"),
            bigcaps=[dict(symbol="BBCA", price=123)],
        ),
        catalysts=[dict(title="FOMC", when_label="Wed")],
        terminals=dict(lp_terminal=dict(connected=True, running_now=2)),
    )
    state._pulse_cache[24] = dict(
        chains=dict(solana=dict(activity=dict(active_lps=22)))
    )
    return state


def test_desk(state):
    d = w.desk_data(state._snapshot, state._pulse_cache[24], dict(attention_count=1))
    assert (
        d["lp"]["pulse"]["solana"] == 22
        and d["lp"]["mode"] == "tight"
        and d["lp"]["active"] == 2
    )
    assert (
        d["reversal"]["BTC"]["entry_low"] == 10
        and d["dca"]["HYPE"]["multiplier"] == 1.5
    )
    assert (
        d["venue"]["Kamino"]["tvl"] == 800
        and d["usdc"] == 0.999
        and d["bond"]["regime"] == "stress"
    )
    assert (
        d["ihsg"]["BBCA"]["price"] == 123
        and d["ihsg"]["IHSG"]["score"] == 3
        and d["catalysts"][0]["when"] == "Wed"
    )
    result = w.snapshot({}, d, NOW)
    assert "hidden" not in json.dumps(result)
    brief = result["brief"]
    assert brief == w.morning(result["tape"], d)
    assert len(brief["bullets"]) == 3 and "0.00×" in brief["bullets"][2]


def test_farmer(tmp_path):
    assert not w.read_1bin_farmer(tmp_path)["available"]
    (tmp_path / "farmer_tasks.json").write_text(
        '[{"status":"running"},{"requires_attention":true}]'
    )
    (tmp_path / "journal.jsonl").write_text('{"ts":123}\nbroken\n')
    (tmp_path / "tape").mkdir()
    (tmp_path / "tape/t").touch()
    d = w.read_1bin_farmer(tmp_path)
    assert (
        d["active"] == d["attention_count"] == d["tape_count"] == 1
        and d["journal_at"] == 123
    )
    (tmp_path / "farmer_tasks.json").write_text("broken")
    assert w.read_1bin_farmer(tmp_path)["tasks"] is None


def test_fail_open(state, monkeypatch):
    def fake(k):
        return (
            [{"ts": NOW, "value": 35}]
            if k == "fng"
            else [dict(title="Bitcoin", url=None, source="coindesk", published_at=NOW)]
        )

    monkeypatch.setattr(
        w, "SOURCES", {k: w.SOURCES[k] for k in ("fng", "rss_coindesk")}
    )
    monkeypatch.setattr(w, "fetch", fake)
    wire = w.WireState(state)
    wire.run(False)
    assert wire.result["health"]["live"] == 2
    then = wire.rows["rss_coindesk"]["fetched_at"]

    def fail(k):
        if k == "rss_coindesk":
            raise HTTPError("x", 429, "/private/hidden", {"Retry-After": "300"}, None)
        return fake(k)

    monkeypatch.setattr(w, "fetch", fail)
    fresh = w.WireState(state)
    fresh.run(True)
    r = fresh.result
    assert r["health"]["live"] == r["health"]["stale"] == 1 and r["news"][0]["stale"]
    assert "hidden" not in json.dumps(r)
    with sqlite3.connect(state.db_path.with_name("radar.db")) as db:
        ts, ok, payload, error, retry = db.execute(
            "select fetched_at,ok,payload,error,retry_after from radar_cache where source='rss_coindesk'"
        ).fetchone()
        assert (
            ts == then
            and ok == 0
            and json.loads(payload) == fake("rss_coindesk")
            and error == "rate_limited"
            and retry >= then + 300
        )
    monkeypatch.setattr(w, "fetch", fake)
    fresh.run(True)
    assert fresh.result["health"]["stale"] == 1
    fresh.rows["rss_coindesk"]["retry_after"] = 0
    fresh.run(True)
    assert fresh.result["health"]["live"] == 2
    assert w.snapshot(fresh.rows, r["desk"], then + 4000)["health"]["stale"] == 2


def test_nonblocking(state, monkeypatch):
    gate = threading.Event()
    started = threading.Event()

    def block(k):
        if k == "fng":
            started.set()
            gate.wait(10)
            raise TimeoutError
        return [dict(title="News", url=None, source="rekt", published_at=NOW)]

    monkeypatch.setattr(w, "SOURCES", {k: w.SOURCES[k] for k in ("fng", "rss_rekt")})
    monkeypatch.setattr(w, "fetch", block)
    with ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state)) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:" + str(server.server_port)

        def get(path, headers=None):
            with urlopen(
                Request(
                    base + path,
                    data=b"" if headers is not None else None,
                    headers=headers or {},
                ),
                timeout=2,
            ) as r:
                return json.load(r) if "json" in r.headers["Content-Type"] else r.read()

        try:
            assert get("/api/wire")["refreshing"]
            assert started.wait(2)
            for _ in range(100):
                if get("/api/wire")["news"]:
                    break
                time.sleep(0.01)
            assert get("/api/wire")["news"]
            assert get(
                "/api/wire/refresh", {"Origin": base.replace("http:", "https:")}
            )["coalesced"]
            for headers in (
                {},
                {"Origin": "https://evil.com"},
                {"Origin": base, "Sec-Fetch-Site": "cross-site"},
                None,
            ):
                with pytest.raises(HTTPError) as exc:
                    get("/api/wire/refresh", headers)
                assert exc.value.code == (405 if headers is None else 403)
            for path in (
                "/",
                "/api/briefing",
                "/api/widget/desk",
                "/api/widget/agy",
                "/lp-pulse",
            ):
                assert get(path)
            gate.set()
            for _ in range(100):
                if not get("/api/wire")["refreshing"]:
                    break
                time.sleep(0.01)
            assert get("/api/wire")["health"]["sources"]["fng"]["error"] == "timeout"
        finally:
            gate.set()
            server.shutdown()


@pytest.mark.parametrize(
    "bad",
    [
        "javascript:alert(1)",
        "data:text/plain,x",
        "//evil",
        "https://a@b",
        "http://[broken",
        "file:///etc/passwd",
    ],
)
def test_link(bad):
    assert w.url(bad) is None


def test_feed():
    raw = b"<rss><item><title>Bitcoin exchange hack costs $42 million today</title><link>javascript:bad</link><pubDate>Tue, 14 Nov 2023 22:12:00 GMT</pubDate></item></rss>"
    a = dict(w.rss(raw, "rss_block")[0], stale=False)
    b = dict(a, source="rekt", title=a["title"] + " confirmed")
    rows = w.headlines([a, b, dict(a, title=a["title"].replace("42", "43"))], NOW)
    assert len(rows) == 2 and rows[0]["breaking"] and rows[0]["category"] == "SECURITY"
    assert rows[0]["url"] is None and len(rows[0]["sources"]) == 2
    assert not w.headlines([a], NOW + 4000)[0]["breaking"]
    assert w.url("https://a.co/?utm_x=1&b=2") == "https://a.co/?b=2"
    with pytest.raises(ValueError):
        w.rss(b"<!DOCTYPE rss><rss/>", "rss_rekt")
    assert (
        w.rss(
            b'<feed xmlns="urn:atom"><entry><title>Test</title><link href="https://test.com"/></entry></feed>',
            "rss_block",
        )[0]["url"]
        == "https://test.com"
    )


@pytest.mark.parametrize(
    "title,cat",
    [
        ("SEC lawsuit", "REGULASI"),
        ("Stablecoin depeg", "DEFI"),
        ("Fed hikes", "MAKRO"),
        ("IHSG today", "IHSG"),
        ("BTC ETF", "INSTITUSI"),
    ],
)
def test_categories(title, cat):
    assert (
        w.headlines(
            [
                dict(
                    title=title, source="rekt", published_at=None, stale=False, url=None
                )
            ],
            NOW,
        )[0]["category"]
        == cat
    )


def norm(k, x):
    return w.normalize(k, x, NOW)


def test_market():
    coins = [
        dict(
            symbol=s, name=s, id=s, current_price=1, sparkline_in_7d=dict(price=[1, 2])
        )
        for s in ("usdt", "btc")
    ]
    assert len(norm("cg_markets", coins)) == 1 and norm("cg_markets", coins)[0][
        "sparkline"
    ] == [1, 2]
    assert (
        norm("cg_global", dict(data=dict(total_market_cap=dict(usd=2))))["market_cap"]
        == 2
    )
    assert norm("cg_btc90", dict(prices=[[1000, 5]]))[0]["ts"] == 1
    assert (
        norm("fng", dict(data=[dict(timestamp=i, value=0) for i in (2, 1)]))[0]["ts"]
        == 1
    )
    assert (
        norm(
            "yahoo_tnx",
            dict(
                chart=dict(
                    result=[
                        dict(
                            meta=dict(regularMarketPrice=4),
                            indicators=dict(quote=[dict(close=[2, None, 4])]),
                        )
                    ]
                )
            ),
        )["change_pct"]
        == 100
    )


def test_llama():
    assert (
        len(
            norm(
                "llama_protocols", [dict(name="a", tvl=t) for t in (74999999, 75000000)]
            )
        )
        == 1
    )
    assert (
        len(
            norm(
                "llama_hacks",
                [dict(name="hack", date=NOW - n * w.DAY) for n in (119, 121)],
            )
        )
        == 1
    )
    for k, field in (("llama_dexs", "volume"), ("llama_fees", "fees")):
        out = norm(
            k,
            dict(
                total7d=30,
                change_7dover7d=-5,
                protocols=[
                    dict(name=str(i), total24h=9 - i, total7d=i, total30d=i * 4, change_7dover7d=i)
                    for i in (1, 2)
                ]
                + [dict(name="L1", total24h=99, total7d=99, category="Chain")],
            ),
        )
        assert out["total_7d"] == 30 and out["change_7d_pct"] == -5
        # Diurutkan per minggu, dan fee gas chain nggak dihitung sebagai protokol.
        assert [r["name"] for r in out["rows"]] == ["2", "1"]
        assert out["rows"][0][field + "_30d"] == 8
    assert (
        norm(
            "llama_stables",
            dict(
                peggedAssets=[dict(symbol="A", name="A", circulating=dict(peggedUSD=5), circulatingPrevMonth=dict(peggedUSD=4))]
            ),
        )[0]["change_30d_pct"]
        == 25
    )
    h = norm(
        "llama_stable_chart",
        [
            dict(date=i * w.DAY, totalCirculatingUSD=dict(peggedUSD=i))
            for i in range(201)
        ],
    )
    assert len(h) == 180 and w.delta(h, 7, True) == pytest.approx(700 / 193)


def test_tvl_inflow_skips_noise_and_keeps_age():
    row = dict(tvl=1e8, change_1d=1, listedAt=NOW - w.DAY, category="Lending", chain="Base")
    out = norm(
        "llama_protocols",
        [
            dict(row, name="kecil", change_7d=5),
            dict(row, name="besar", change_7d=50),
            dict(row, name="aneh", change_7d=900),
            dict(row, name="bursa", change_7d=70, category="CEX"),
        ],
    )
    assert [r["name"] for r in out] == ["besar", "kecil"]
    assert out[0]["listed_at"] == NOW - w.DAY


def test_sectors_drop_baskets_duplicates_and_glitches():
    def cat(name, change, cap=2e9, top=None):
        return dict(name=name, market_cap=cap, market_cap_change_24h=change, top_3_coins_id=top or [name])

    out = norm(
        "cg_sectors",
        [
            cat("AI Agents", 11),
            cat("Meme", -2),
            cat("Privacy", 3, 36e9, ["zec", "xmr"]),
            cat("Privacy Coins", 4, 22e9, ["xmr", "zec"]),
            cat("Tokenized Assets", 127),
            cat("YZi Labs Portfolio", 9),
            cat("Dog-Themed", 9),
            cat("USD Stablecoin", 0),
            cat("Kecil", 9, 9e8),
            cat("Kosong", None),
        ],
    )
    assert [r["name"] for r in out] == ["AI Agents", "Privacy", "Meme"]


def test_yields_tiers_and_floor():
    def pool(project, apy, **extra):
        return dict(
            project=project, symbol="USDC", chain="Base", pool="a/b", apy=apy, apyMean30d=4,
            tvlUsd=6e7, stablecoin=True, ilRisk="no", outlier=False
        ) | extra

    out = norm(
        "llama_yields",
        dict(
            data=[
                pool("aave-v3", 4),
                pool("baru", 6),
                pool("aave-v3", 20),
                pool("kecil", 9, tvlUsd=4e7),
                pool("lp", 9, ilRisk="yes"),
                pool("eth", 9, stablecoin=False),
                pool("ngaco", 80),
                pool("nol", 0),
                pool("anomali", 9, outlier=True),
            ]
        ),
    )
    # Bunga 12% ke atas tetap masuk risiko tinggi walau protokolnya besar.
    assert [(r["project"], r["tier"]) for r in out] == [
        ("aave-v3", "besar"), ("baru", "menengah"), ("aave-v3", "tinggi")
    ]
    assert out[0]["url"] == "https://defillama.com/yields/pool/a%2Fb"


def live(payload):
    return dict(payload=payload, fetched_at=NOW, attempted_at=NOW, ok=1, error=None)


def test_breadth_rebound_and_old_cache():
    def coin(i, week, ath=-10):
        return dict(
            symbol=f"C{i}", name=f"C{i}", price=1, market_cap=1, volume_24h=1, change_24h_pct=None,
            change_7d_pct=week, change_30d_pct=1, from_ath_pct=ath, sparkline=[],
        )

    coins = [coin(i, 1 if i < 30 else -1, -80 if i in (3, 40, 150) else -10) for i in range(200)]
    # Payload llama_fees dari versi sebelumnya berupa daftar.
    x = w.snapshot(
        dict(
            cg_markets=live(coins),
            llama_fees=live([dict(name="lama", fees_24h=1)]),
            llama_hacks=live([dict(name="a", ts=NOW - w.DAY, amount_usd=5), dict(name="b", ts=NOW - 40 * w.DAY, amount_usd=9)]),
        ),
        w.desk_data({}, {}, {}),
        NOW,
    )
    assert x["market"]["breadth"]["up_7d_pct"] == 15 and x["market"]["breadth"]["up_24h_pct"] is None
    assert [c["symbol"] for c in x["market"]["rebound"]] == ["C3"]
    assert len(x["market"]["movers"]) <= 10
    assert x["flows"]["fees"] == [] and x["flows"]["hacks_30d"] == dict(count=1, usd=5)
    assert w.share_up([dict(v=1)] * 49, "v") is None


def test_derivatives():
    rows = norm(
        "hl_perps",
        [
            dict(universe=[dict(name=str(i)) for i in range(22)]),
            [
                dict(
                    markPx="2",
                    prevDayPx="1",
                    funding=".0001",
                    openInterest=i,
                    premium=None,
                )
                for i in range(22)
            ],
        ],
    )
    assert (
        len(rows) == 20
        and rows[0]["symbol"] == "21"
        and rows[0]["oi_usd"] == 42
        and rows[0]["funding_apr_pct"] == pytest.approx(87.6)
    )
    dv = norm(
        "dvol_btc",
        dict(result=dict(data=[[i * 3600000, 0, 0, 0, i] for i in range(169)])),
    )
    assert dv["delta_24h"] == 24 and dv["delta_7d"] == 168
    event = dict(
        title="What price will Bitcoin hit in June?",
        slug="btc",
        endDate="2026-06-30T00:00:00Z",
        markets=[
            dict(
                groupItemTitle="↑ $90,000",
                outcomes='["No","Yes"]',
                outcomePrices='["0.8","0.2"]',
            )
        ],
    )
    strike = norm("poly_crypto", [event])["ladders"]["BTC"][0]
    assert strike["strike"] == 90000 and strike["probability_pct"] == 20


def test_ai_and_ssl(monkeypatch):
    monkeypatch.delenv("RADAR_AI_SYNTH", raising=False)
    calls = []

    def offline(*args):
        calls.append(True)
        raise TimeoutError

    monkeypatch.setattr(w, "build_opener", offline)
    assert w.synthesize([dict(value=1)]) is None and not calls
    monkeypatch.setenv("RADAR_AI_SYNTH", "1")
    assert w.synthesize([dict(value=1)]) is None and calls
    assert w.ssl_context().check_hostname
    monkeypatch.setitem(__import__("sys").modules, "certifi", None)
    assert w.ssl_context().verify_mode == w.ssl.CERT_REQUIRED


def test_real_snapshot_projection(tmp_path, monkeypatch):
    from cryptomonitor.briefing_data import build_briefing_snapshot
    import socket

    def offline(*args, **kwargs):
        raise OSError("offline")

    monkeypatch.setattr(socket, "create_connection", offline)
    s = build_briefing_snapshot(tmp_path / "blank.db", load_config())
    d = w.desk_data(s, {}, {})
    assert d["as_of"] == s["generated_at"]
    assert d["bond"]["regime"] == s["bond_regime"]["label"]
    assert all(
        d["dca"][k]["multiplier"] == s["holdings"][k]["v2_mult"]
        for k in ("BTC", "HYPE")
    )
    assert {k.split()[0] for k in d["venue"]} == {"Kamino", "HyperLend", "Bybit"}
    assert "settings" not in d


def test_bad_cache_and_transport(state, monkeypatch):
    from io import BytesIO

    with sqlite3.connect(state.db_path.with_name("radar.db")) as db:
        db.execute(w.SCHEMA)
        db.execute(
            "insert into radar_cache(source,payload,attempted_at,ok) values('fng','[1]',1,1)"
        )
    monkeypatch.setattr(w, "SOURCES", {"fng": w.SOURCES["fng"]})

    class Transport:
        def open(self, req, timeout):
            assert timeout == 8 and req.full_url.startswith(
                "https://api.alternative.me/"
            )
            return BytesIO(b'{"data":[{"timestamp":"1","value":"0"}]}')

    monkeypatch.setattr(w, "build_opener", lambda *args: Transport())
    wire = w.WireState(state)
    wire.run(False)
    assert wire.result["tape"]["FNG"]["value"] == 0
    monkeypatch.setattr(Transport, "open", lambda *a, **kw: BytesIO(b'{"data":[]}'))
    wire.run(True)
    assert wire.result["tape"]["FNG"]["stale"]
    assert wire.result["health"]["sources"]["fng"]["error"] == "invalid_payload"


def test_zerohedge_filter_and_integer_brief_counts():
    rows = [
        dict(title="Local Politician Scandal Sparks Protest", url="https://zerohedge.com/1", source="zerohedge", published_at=NOW - 60, stale=False),
        dict(title="US 10Y Treasury Yield Jumps Above 5% After Hot CPI", url="https://zerohedge.com/2", source="zerohedge", published_at=NOW - 120, stale=False),
        dict(title="Solana DeFi Volume Surges", url="https://theblock.co/1", source="block", published_at=NOW - 90, stale=False),
    ]
    out = w.headlines(rows, NOW)
    titles = [i["title"] for i in out]
    assert "Local Politician Scandal Sparks Protest" not in titles
    assert "US 10Y Treasury Yield Jumps Above 5% After Hot CPI" in titles
    assert "Solana DeFi Volume Surges" in titles

    d = w.desk_data(
        {"generated_at": NOW, "core": {"assets": {"BTC": {"v2_mult": 1.5}, "HYPE": {"v2_mult": 0}}}},
        {"generated_at": NOW, "chains": {"solana": {"activity": {"active_lps": 2}}}},
        {"available": True, "attention_count": 0, "journal_at": NOW},
    )
    tape = {k: None for k in ("BTC", "STABLE_7D", "HL_BTC_FUNDING", "TNX")}
    brief = w.morning(tape, d)
    assert "solana 2" in brief["bullets"][1] and "solana 2.00" not in brief["bullets"][1]
    assert "Farmer alerts 0" in brief["bullets"][2] and "Farmer alerts 0.00" not in brief["bullets"][2]
    assert "HYPE 0.00×" in brief["bullets"][2]
