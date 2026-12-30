"""Analisa & harness The Wire. Offline, nggak nyentuh feed live."""

import json
import socket
import threading
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen

import pytest

from cryptomonitor import radar_wire as w
from cryptomonitor import wire_desk as d
from cryptomonitor.briefing_server import BriefingState, make_handler
from cryptomonitor.lib import load_config

NOW = 1700000000


def q(value, change=None, stale=False, as_of=NOW):
    return dict(value=value, change_pct=change, stale=stale, as_of=as_of, source="x")


def desk(**extra):
    base = dict(
        generated_at=NOW - 60,
        refresh_hours=6,
        holdings=dict(
            BTC=dict(price=50000, v2_mult=2.0, drawdown_pct=60, sma20=48000, sma50=56000, vol_20d=70, change_7d=5,
                     dca_zone_1=dict(low=46000, high=48000, label="20DMA"),
                     dca_zone_2=dict(low=39000, high=42000, label="Swing"),
                     risk_line=dict(price=40000), reclaim_level=dict(price=56000)),
            SOL=dict(price=60, lp_stance="CALM · TIGHT OK"),
        ),
        bond_regime=dict(label="BOND STRESS", stress=True, us10y=5.0, us10y_5d_bps=5, dxy_5d_pct=0.1,
                         reasons=["US10Y 5.00% >= 4.50%"], lp_range_advice="WIDEN RANGE · NO TIGHT DLMM"),
        core=dict(available=True, next_dca_days_away=0, next_dca_date="2027-01-04"),
        settings=dict(tg_configured=False, tg_chat_id="rahasia"),
    )
    base.update(extra)
    return base


def wire(**tape):
    x = w.snapshot({}, w.desk_data({}, {}, {}), NOW)
    x["tape"].update(tape)
    return x


def venue(severity="CRITICAL", tvl=None, news=True, **extra):
    items = [dict(title="Kamino blocked 49,605 exploit probes", link="https://a.co/1")] if news else []
    return dict(name="Kamino", severity=severity, status="EXIT / WITHDRAW NOW", action="Segera tarik dana",
                tvl=tvl if tvl is not None else dict(tvl_usd=8e8, chg_1d_pct=0.3),
                red_flags=["BAD NEWS"], news=dict(items=items), **extra)


def test_stance_counts_only_known_drivers():
    x = wire(TNX=q(5.0), STABLE_7D=q(-0.5), VIX=q(14), HL_BTC_FUNDING=q(11))
    hub = d.build_hub(desk(), x, NOW)
    got = {r["key"]: r["dir"] for r in hub["drivers"]}
    assert got == dict(rates=-1, dollar=0, vix=1, liquidity=-1, etf=None, trend=0, leverage=0)
    assert hub["stance"]["score"] == -1 and hub["stance"]["key"] == "cautious"
    assert hub["stance"]["available"] == 6
    empty = d.build_hub({}, wire(), NOW)
    assert empty["stance"]["key"] == "unknown" and not empty["ready"] and empty["actions"] == []


def test_headline_only_alarm_needs_healthy_onchain_data():
    def one(v, peg=0.9998):
        return d.venues_view(dict(venue_safety=dict(usdc_price=peg, venues=[v])))[0]["headline_only"]

    assert one(venue())
    assert not one(venue(), peg=0.98)
    assert not one(venue(), peg=None)
    assert not one(venue(tvl=dict(tvl_usd=None)))
    assert not one(venue(tvl=dict(chg_1d_pct=-30, tvl_critical=True)))
    assert not one(venue(hacks=[dict(name="x")]))
    assert not one(venue(news=False))
    queued = venue(severity="WARNING")
    queued["news"]["liquidity_count"] = 1
    assert not one(queued)
    assert not one(venue(vault=dict(utilization_pct=94)))

    s = desk(venue_safety=dict(usdc_price=0.9998, venues=[venue()]))
    first = d.build_hub(s, wire(), NOW)["actions"][0]
    # Tetap paling atas dan status asli mesin tetap kelihatan.
    assert first["severity"] == "critical" and "EXIT / WITHDRAW NOW" in first["note"]
    s = desk(venue_safety=dict(usdc_price=0.97, venues=[venue()]))
    assert d.build_hub(s, wire(), NOW)["actions"][0]["do"] == "Segera tarik dana"


def test_bond_stress_beats_tight_signal_and_dca_stays_locked():
    hub = d.build_hub(desk(), wire(TNX=q(5.0), STABLE_7D=q(-0.5), VIX=q(26), HL_BTC_FUNDING=q(11)), NOW)
    assert hub["lp"]["range"] == "Range lebar" and hub["lp"]["conflict"]
    dca = next(a for a in hub["actions"] if "Tranche DCA hari ini" in a["title"])
    assert "BTC 2×" in dca["title"] and dca["severity"] == "warning"
    assert any("nggak membatalkan DCA" in r["title"] for r in hub["reads"])


def test_invalidated_asset_never_gets_a_tranche():
    s = desk()
    s["holdings"]["HYPE"] = dict(price=55, v2_mult=1.5, invalidated=True, dca_zone_1=dict(low=54, high=58))
    titles = [a["title"] for a in d.build_hub(s, wire(), NOW)["actions"]]
    assert any("HYPE 0×" in t for t in titles) and not any("HYPE ada di Zona" in t for t in titles)


def test_zones_follow_the_newest_price():
    def btc(tape):
        return d.holdings_view(desk(), dict(BTC=tape))[0]

    inside = btc(q(47000, -6))
    assert inside["live"] and inside["zones"][0]["inside"] and inside["where"] == "Di dalam Zona 1"
    assert btc(q(47000, stale=True))["price"] == 47000
    assert btc(q(47000, stale=True, as_of=NOW - 9999))["price"] == 50000
    assert btc(q(45000))["where"] == "-6.7% ke Zona 2"
    assert btc(q(30000))["where"] == "Di bawah semua zona"


def test_narrow_rally_is_called_out():
    def titles(up):
        x = wire(BTC=q(52000))
        x["market"]["breadth"]["up_7d_pct"] = up
        return [r["title"] for r in d.build_hub(desk(), x, NOW)["reads"]]

    assert "BTC naik sendirian" in titles(20)
    assert "BTC naik sendirian" not in titles(70) and "BTC naik sendirian" not in titles(None)


def test_odds_pick_nearest_unexpired_touch():
    row = lambda k, p, exp=NOW + 9, kind="touch": dict(strike=k, probability_pct=p, expiry=exp, direction=kind)  # noqa: E731
    ladders = dict(BTC=[row(47500, 62), row(45000, 25), row(47900, 99, NOW - 1), row(47800, 88, kind="above"),
                        row(47700, 50, NOW + 99)])
    assert d.odds_touch(ladders, "BTC", 48000, NOW)["strike"] == 47500
    assert d.odds_touch(ladders, "BTC", 40000, NOW) is None
    x = wire()
    x["predictions"]["ladders"] = ladders
    assert any("62%" in r["text"] for r in d.build_hub(desk(), x, NOW)["reads"])


def test_checks_catch_price_gap_and_old_desk():
    x = wire(BTC=q(50000))
    x["derivatives"]["perps"] = [dict(symbol="BTC", mark=52000)]
    rows = {c["name"]: c["status"] for c in d.build_hub(desk(generated_at=NOW - 9 * 3600), x, NOW)["checks"]}
    assert rows["Harga antar-sumber"] == "warn" and rows["Data desk"] == "warn" and rows["Feed publik"] == "fail"


def test_news_tags_match_whole_words():
    tag = lambda t: d.tag_news([dict(title=t)])[0]["mine"]  # noqa: E731
    assert tag("Kamino recalls loans") == ["Tempat simpan dana"]
    assert tag("Fed rate cut lifts Bitcoin") == ["Posisi BTC", "Pendorong makro"]
    assert tag("Solution for federal parks") == []


def test_broken_desk_section_degrades():
    x = wire()
    assert w.hub(dict(holdings=["rusak"]), x, NOW)["ready"] is False
    assert w.hub(desk(alerts=[dict(key="a", severity="INFO", title="t", body=float("nan"))]), x, NOW)


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.setattr(w, "SOURCES", {})
    state = BriefingState(tmp_path / "monitor.db", load_config())
    state._snapshot = desk()
    with ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state)) as srv:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        yield state, f"http://127.0.0.1:{srv.server_port}"
        srv.shutdown()


def test_every_address_opens_the_same_page(server):
    state, base = server
    for path in ("/", "/wire", "/radar", "/desk", "/briefing"):
        html = urlopen(base + path, timeout=5).read().decode()
        assert "settingsModal" in html and 'id="t-hari-ini"' in html and "FOREX FACTORY" in html


def test_page_never_waits_for_a_cold_snapshot(monkeypatch):
    class Cold:
        def has_warm_snapshot(self):
            return False

        def get_snapshot(self):
            raise AssertionError("halaman nggak boleh nunggu snapshot")

    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(Cold()))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        assert "The <i>Wire</i>" in urlopen(f"http://127.0.0.1:{srv.server_port}/", timeout=5).read().decode()
    finally:
        srv.shutdown()


def test_static_export_hides_live_only_parts():
    from cryptomonitor.briefing_ui import render_briefing_html

    html = render_briefing_html({}, static_mode=True)
    assert "data-static>" in html and "data-static>" not in render_briefing_html({})


def test_saving_a_catalyst_does_not_blank_the_page(server):
    state, base = server
    wired = w.WireState(state)
    wired.run(False)
    assert wired.result["hub"]["ready"] and "rahasia" not in json.dumps(wired.result)
    body = json.dumps(dict(when_label="Jum", title="Unlock")).encode()
    urlopen(Request(base + "/api/catalysts", body, {"Content-Type": "application/json"}), timeout=5).read()
    assert state._snapshot is None
    wired.run(False)
    assert wired.result["hub"]["ready"] and wired.result["hub"]["base_idr"]["BTC"] == 30000000


def test_services_report_only_known_local_ports(server, monkeypatch):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        port = s.getsockname()[1]
        monkeypatch.setattr(d, "SERVICES", (("a", "A", port, "r"),))
        rows = json.load(urlopen(server[1] + "/api/wire/services", timeout=5))["services"]
        assert rows[0]["up"] is True
        assert len(d.probe_services("http://evil.example:80")) == 1
        assert len(d.probe_services("http://localhost:bad")) == 1


def test_saku_port_matches_its_app():
    assert {sid: port for sid, _, port, _ in d.SERVICES}["saku"] == 3456
