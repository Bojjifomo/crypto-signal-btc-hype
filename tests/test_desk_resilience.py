"""Data desk tetap jalan walau ada sumber yang nyangkut atau error. Offline."""

import json
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from cryptomonitor import airdrop_radar, briefing_data as b, briefing_ihsg, desk_framework, desk_jobs, terminal_bridge as tb, venue_safety
from cryptomonitor.briefing_server import BriefingState, make_handler
from cryptomonitor.lib import load_config

EMPTY = dict(fetch_macro_calendar={"red": []}, fetch_earnings={}, fetch_btc_etf_flows={}, fetch_market_regime={},
             fetch_three_coin_deep={k: {"dca_zone_1": {"low": 1}} for k in ("BTC", "ETH", "SOL", "HYPE")},
             fetch_nvda_deep={"price": 1.0}, fetch_all_news={}, fetch_chain_pulse=[], fetch_evm_pools={}, fetch_solana_dlmm={})


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    for name, value in EMPTY.items():
        monkeypatch.setattr(b, name, lambda *a, value=value, **k: value)
    monkeypatch.setattr(desk_framework, "fetch_bond_regime", lambda: {"us10y": 5.0, "label": "X"})
    monkeypatch.setattr(venue_safety, "fetch_venue_safety", dict)
    monkeypatch.setattr(airdrop_radar, "fetch_airdrop_radar", dict)
    monkeypatch.setattr(briefing_ihsg, "fetch_ihsg_desk", lambda: {"ihsg": {"price": 1.0}})
    monkeypatch.setattr(tb, "read_all_terminals", lambda s: {"connected_count": 2})


@pytest.fixture
def gate():
    g = threading.Event()
    yield g
    g.set()


def test_stuck_source_does_not_hold_the_page_and_lands_later(tmp_path, monkeypatch, gate):
    monkeypatch.setattr(b, "fetch_all_news", lambda cfg: gate.wait(20) and {"BTC": {"items": []}})
    t = time.monotonic()
    s = b.build_briefing_snapshot(tmp_path / "x.db", load_config(), budget=0.5)
    assert time.monotonic() - t < 3 and s["pending"] == ["news"] and s["bond_regime"]["us10y"] == 5.0
    assert "TimeoutError" in s["sections"]["news"]["error"]
    gate.set()
    s = b.build_briefing_snapshot(tmp_path / "x.db", load_config(), budget=5)
    assert s["pending"] == [] and s["sections"]["news"]["data"] == {"BTC": {"items": []}}


def test_stuck_local_folder_does_not_hold_the_page(tmp_path, monkeypatch, gate):
    monkeypatch.setattr(tb, "read_all_terminals", lambda s: gate.wait(20))
    t = time.monotonic()
    s = b.build_briefing_snapshot(tmp_path / "x.db", load_config(), budget=0.2)
    assert time.monotonic() - t < 5 and s["pending"] == ["terminals"] and s["terminals"]["connected_count"] == 0


def test_one_broken_calculation_keeps_the_rest(tmp_path, monkeypatch):
    monkeypatch.setattr(b, "_merge_holdings", lambda *a: 1 / 0)
    s = b.build_briefing_snapshot(tmp_path / "x.db", load_config(), budget=5)
    assert s["holdings"] == {} and "ZeroDivisionError" in s["problems"]["holdings"] and s["bond_regime"]["us10y"] == 5.0 and s["pending"] == []


def test_cached_only_never_fetches_and_keeps_the_real_age(tmp_path, monkeypatch):
    db = tmp_path / "x.db"
    b.build_briefing_snapshot(db, load_config(), budget=5)
    b._with_db(db, lambda c: (c.execute("UPDATE briefing_cache SET updated_at=1000"), c.commit()))
    monkeypatch.setattr(b, "fetch_all_news", lambda cfg: pytest.fail("nggak boleh narik"))
    s = b.build_briefing_snapshot(db, load_config(), cached_only=True)
    assert s["generated_at"] == 1000 and s["bond_regime"]["us10y"] == 5.0 and "news" in s["pending"]


def test_background_retries_quickly_until_complete(tmp_path, monkeypatch):
    tries = []

    def news(cfg):
        tries.append(1)
        if len(tries) < 2:
            raise ConnectionError("putus")
        return {}

    monkeypatch.setattr(b, "fetch_all_news", news)
    state = BriefingState(tmp_path / "x.db", load_config())
    waits = []
    real = state._stop.wait
    monkeypatch.setattr(state._stop, "wait", lambda s: waits.append(s) or real(0) or len(waits) > 1)
    state._loop()
    assert waits[0] == 10 and waits[1] > 3600 and state._snapshot["pending"] == []


def test_protected_mac_folder_is_skipped_and_reported(tmp_path, monkeypatch, gate):
    (tmp_path / "Desktop" / "rh-wallet-x" / "data").mkdir(parents=True)
    (tmp_path / "Library" / "rh-wallet-y" / "data").mkdir(parents=True)
    (tmp_path / "Library" / "rh-wallet-y" / "data" / "wallets.db").write_text("x")
    good = tmp_path / "kerja" / "rh-wallet-z" / "data"
    good.mkdir(parents=True)
    (good / "wallets.db").write_text("x")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    real = tb.os.scandir
    monkeypatch.setattr(tb.os, "scandir", lambda p: gate.wait(20) if str(p).endswith("Desktop") else real(p))
    monkeypatch.setattr(tb, "_blocked", set())
    assert tb.discover_paths({})["rh_wallet_db"] == good / "wallets.db"
    assert tb._blocked == {"Desktop"}


def test_one_missing_coin_is_patched_and_retried(tmp_path, monkeypatch):
    db = tmp_path / "x.db"
    b.build_briefing_snapshot(db, load_config(), budget=5)
    monkeypatch.setattr(b, "fetch_three_coin_deep", lambda cfg: {**EMPTY["fetch_three_coin_deep"], "BTC": {"dca_zone_1": {"low": 2}}, "HYPE": {}})
    for force in (True, False):  # Yang belum lengkap ditarik lagi walau cache-nya masih baru.
        s = b.build_briefing_snapshot(db, load_config(), budget=5, force_slow=force)
        deep = s["sections"]["holdings_deep"]["data"]
        assert s["pending"] == ["holdings_deep"] and deep["BTC"]["dca_zone_1"]["low"] == 2 and deep["HYPE"]["dca_zone_1"]["low"] == 1
    monkeypatch.setattr(b, "fetch_three_coin_deep", lambda cfg: EMPTY["fetch_three_coin_deep"])
    assert b.build_briefing_snapshot(db, load_config(), budget=5)["pending"] == []


def test_new_desk_data_reaches_the_analysis_right_away(tmp_path):
    state = BriefingState(tmp_path / "x.db", load_config())
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        state.rebuild(budget=5)
        assert json.load(urlopen(f"http://127.0.0.1:{srv.server_port}/api/wire", timeout=5))["hub"]["ready"] is True
    finally:
        srv.shutdown()


def test_same_job_is_not_started_twice(gate):
    n = []
    a = desk_jobs.start("k", lambda: n.append(1) or gate.wait(5))
    assert desk_jobs.start("k", lambda: n.append(2)) is a
    gate.set()
    assert desk_jobs.result(a, 2) and n == [1]


def test_api_never_sends_nan_and_reports_failure(tmp_path):
    state = BriefingState(tmp_path / "x.db", load_config())
    state._snapshot = {"a": float("nan"), "b": [1.5, float("inf")]}
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/api/briefing"
    try:
        assert json.loads(urlopen(url, timeout=5).read(), parse_constant=pytest.fail) == {"a": None, "b": [1.5, None]}
        state.get_snapshot = lambda: 1 / 0
        with pytest.raises(HTTPError) as e:
            urlopen(url, timeout=5)
        assert e.value.code == 503 and json.load(e.value)["detail"] == "ZeroDivisionError"
    finally:
        srv.shutdown()
