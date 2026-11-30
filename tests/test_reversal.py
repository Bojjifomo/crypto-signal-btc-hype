"""Tes lapisan reversal & zona beli (v4). Nggak nyentuh jaringan."""

from __future__ import annotations

import copy
from datetime import date, timedelta

from cryptomonitor.cycle import build_cycle
from cryptomonitor.lib import load_config
from cryptomonitor.parse import parse_binance_klines_ohlcv
from cryptomonitor.reversal import (
    ReversalPoint,
    build_dca_plan,
    build_reversal,
    compute_rsi,
    compute_weekly_rsi,
    entry_zones,
    realized_vol,
    reversal_score,
    volume_support_nodes,
)
from cryptomonitor.reversal_backtest import analyze_reversal


def _cfg():
    return copy.deepcopy(load_config())


def _days(n: int, start: date = date(2020, 1, 1)) -> list[date]:
    return [start + timedelta(days=i) for i in range(n)]


def _rpoint(**kwargs) -> ReversalPoint:
    base = dict(
        asset="BTC",
        day=date(2024, 6, 1),
        close=100.0,
        high=102.0,
        low=98.0,
        volume=1000.0,
        ath=100.0,
        drawdown=0.0,
        sma20=100.0,
        sma200=100.0,
        sma1400=90.0,
        mayer=1.0,
        mayer_pct=0.5,
        mvrv=1.5,
        mvrv_pct=0.5,
        pe=None,
        pe_pct=None,
        buyback_yield=None,
        vol20=0.40,
        vol60=0.40,
        vol_ratio=1.0,
        reclaim_20dma=False,
        funding_7d=0.0001,
        oi_dd30=0.05,
        stables_chg30=0.01,
        rsi14=50.0,
        wrsi14=50.0,
        bull_rsi_div=False,
        heat_score=0,
    )
    base.update(kwargs)
    return ReversalPoint(**base)


def test_reversal_rules_locked():
    rev = _cfg()["reversal"]
    assert rev["btc_primary_horizon"] == 180
    assert rev["hype_primary_horizon"] == 90
    assert rev["btc_bounce_target"] == 0.20
    assert rev["hype_bounce_target"] == 0.25
    assert rev["btc_wma_buffer"] == 1.05
    assert rev["btc_mvrv_pct_cheap"] == 0.15
    assert rev["hype_mayer_cheap"] == 0.85
    assert rev["hype_pe_pct_cheap"] == 0.25
    assert rev["vol_short_days"] == 20
    assert rev["vol_long_days"] == 60
    assert rev["vol_compress_ratio"] == 0.75
    assert rev["reclaim_sma_days"] == 20
    assert rev["reclaim_lookback_days"] == 14
    assert rev["reclaim_min_below_days"] == 10
    assert rev["zone_cluster_pct"] == 0.06


def test_indicators_have_no_lookahead():
    days = _days(120)
    closes = [100.0 + (i % 7) - 3.0 for i in range(120)]
    altered = closes[:80] + [999.0] * 40

    assert compute_rsi(closes, 14)[:80] == compute_rsi(altered, 14)[:80]
    assert compute_weekly_rsi(days, closes, 14)[:80] == compute_weekly_rsi(days, altered, 14)[:80]
    assert realized_vol(closes, 20)[:80] == realized_vol(altered, 20)[:80]


def test_btc_reversal_score_and_phases():
    cfg = _cfg()
    # Netral
    neutral = reversal_score(_rpoint(), cfg)
    assert neutral.score == 0
    assert neutral.phase == "neutral"

    # Pisau jatuh: DD 30%, belum murah struktural, volatilitas tinggi
    knife = reversal_score(_rpoint(close=70.0, drawdown=0.30, sma1400=50.0, mvrv=1.5, mvrv_pct=0.40, vol_ratio=1.25), cfg)
    assert knife.value_score == 1
    assert knife.exhaustion_score == 0
    assert knife.phase == "falling_knife"

    # Deep value tapi masih gejolak (capitulation)
    cap = reversal_score(
        _rpoint(close=45.0, drawdown=0.55, sma1400=50.0, mvrv=0.95, mvrv_pct=0.08, vol_ratio=1.20),
        cfg,
    )
    assert cap.value_score == 4
    assert cap.exhaustion_score == 0
    assert cap.score == 4
    assert cap.phase == "capitulation"

    # Base-building: value >= 2 + kompresi volatilitas (< 0.75x)
    base = reversal_score(
        _rpoint(close=45.0, drawdown=0.55, sma1400=50.0, mvrv=0.95, mvrv_pct=0.08, vol_ratio=0.65),
        cfg,
    )
    assert base.score == 5
    assert base.exhaustion_score == 1
    assert base.phase == "base_building"

    # Confirmed turn: value >= 2 + reclaim 20DMA
    turn = reversal_score(
        _rpoint(
            close=48.0,
            drawdown=0.52,
            sma1400=50.0,
            mvrv=0.98,
            mvrv_pct=0.10,
            vol_ratio=0.70,
            reclaim_20dma=True,
        ),
        cfg,
    )
    assert turn.score == 6
    assert turn.phase == "confirmed_turn"

    # Overheated overrides
    hot = reversal_score(_rpoint(heat_score=4), cfg)
    assert hot.phase == "overheated"


def test_exhaustion_is_gated_by_drawdown_core():
    cfg = _cfg()
    # Tanpa drawdown >= 25%, kompresi vol & reclaim 20DMA tidak memberi poin reversal
    calm = _rpoint(drawdown=0.10, vol_ratio=0.50, reclaim_20dma=True, funding_7d=-0.001)
    sc = reversal_score(calm, cfg)
    assert sc.exhaustion_score == 0
    assert sc.score == 0


def test_hype_reversal_score_uses_mayer_and_pe():
    cfg = _cfg()
    cheap = _rpoint(
        asset="HYPE",
        close=62.0,
        ath=100.0,
        drawdown=0.38,
        mayer=0.80,
        pe=12.0,
        pe_pct=0.20,
        vol_ratio=0.68,
        funding_7d=-0.0002,
    )
    sc = reversal_score(cheap, cfg)
    assert sc.max_score == 5
    assert sc.value_score == 2  # dd_core + val_cheap
    assert sc.exhaustion_score == 2  # vol_compress + funding<0
    assert sc.score == 4
    assert sc.phase == "base_building"


def test_entry_zones_and_dca_plan_hype_invalidation():
    cfg = _cfg()
    days = _days(250, date(2025, 1, 1))
    prices = [(d, 100.0 if i < 200 else 62.0) for i, d in enumerate(days)]
    ohlcv = {d: (px, px * 1.03, px * 0.97, px, 10_000.0) for d, px in prices}
    cpts = build_cycle("HYPE", prices, cfg)
    rpts = build_reversal(cpts, cfg, ohlcv=ohlcv)
    zones = entry_zones(rpts, cfg)
    assert zones
    # Ada zona di bawah $60 yang diberi bendera invalidation_warning
    assert any(z.invalidation_warning for z in zones)

    sc = reversal_score(rpts[-1], cfg)
    plan_ok = build_dca_plan(
        rpts[-1],
        sc,
        zones,
        tranche_idr=11_250_000,
        fx_rate=16_000.0,
        invalidated=False,
        cfg=cfg,
    )
    assert abs(sum(leg.share for leg in plan_ok.legs) - 1.0) < 1e-9
    assert any("$60" in w for w in plan_ok.warnings)
    # Limit legs tidak boleh memilih zona di bawah invalidation $60
    assert all(leg.price >= 60.0 for leg in plan_ok.legs if leg.order_type == "limit")

    plan_inv = build_dca_plan(
        rpts[-1],
        sc,
        zones,
        tranche_idr=0.0,
        fx_rate=16_000.0,
        invalidated=True,
        cfg=cfg,
    )
    assert plan_inv.invalidated is True
    assert plan_inv.legs == []


def test_volume_support_nodes_finds_heavy_shelf():
    days = _days(120, date(2025, 1, 1))
    pts = []
    for i, d in enumerate(days):
        if i < 60:
            # Rak volume tebal di sekitar $80
            pts.append(_rpoint(day=d, close=80.0, high=82.0, low=78.0, volume=500_000.0))
        else:
            # Harga naik ke $100 dengan volume tipis
            pts.append(_rpoint(day=d, close=100.0, high=102.0, low=98.0, volume=5_000.0))
    nodes = volume_support_nodes(pts, lookback_days=120, bins=20, max_nodes=2)
    assert nodes
    assert any(75.0 <= px <= 85.0 for px, _ in nodes)


def test_analyze_reversal_computes_mae_mfe_and_bounce():
    cfg = _cfg()
    cfg["window"]["shuffle_iters"] = 50
    days = _days(500, date(2020, 1, 1))
    prices = []
    ohlcv = {}
    for i, d in enumerate(days):
        if i < 200:
            px = 100.0
        elif i < 260:
            px = 45.0  # crash 55% lalu datar (kompresi vol!)
        else:
            px = 90.0  # reversal +100%!
        prices.append((d, px))
        ohlcv[d] = (px, px * 1.02, px * 0.98, px, 1000.0)
    cpts = build_cycle("BTC", prices, cfg)
    rpts = build_reversal(cpts, cfg, ohlcv=ohlcv)
    bt = analyze_reversal(rpts, cfg)
    by_key = {row["key"]: row for row in bt["rows"]}
    dd50 = by_key["dd_deep"]["stats"][180]
    assert dd50["n"] >= 1
    assert dd50["rev_prob"] == 1.0
    assert dd50["mfe"] > 0.90
    assert dd50["mae"] >= -0.05
    assert dd50["asymmetry"] > 10.0


def test_parse_binance_klines_ohlcv():
    payload = [[1704067200000, "42000.0", "43000.0", "41500.0", "42500.5", "1234.5", 1704153599999]]
    parsed = parse_binance_klines_ohlcv(payload)
    assert parsed == [(date(2024, 1, 1), 42000.0, 43000.0, 41500.0, 42500.5, 1234.5)]


def test_fetch_health_and_console_status(tmp_path):
    from datetime import datetime, timezone
    from cryptomonitor.lib import connect, load_fetch_health, log_fetch, set_meta
    from cryptomonitor.reversal_report import console_health

    db = tmp_path / "test.db"
    conn = connect(db)
    log_fetch(conn, "btc_price", False, "timeout lama")
    log_fetch(conn, "btc_price", True, "rows=100")
    log_fetch(conn, "hype", True, "prices=50")
    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
    set_meta(conn, "fetched_at", now_iso)
    conn.commit()

    health = load_fetch_health(conn)
    conn.close()
    assert health["total"] == 2
    assert health["ok"] == 2
    assert health["failed"] == []
    assert health["age_hours"] is not None and health["age_hours"] < 1.0

    text, ok = console_health(health, {"BTC": "2026-11-29", "HYPE": "2026-11-29"})
    assert ok is True
    assert "SEHAT" in text

    stale = {**health, "age_hours": 50.0}
    text_stale, ok_stale = console_health(stale, {"BTC": "2026-11-27", "HYPE": "2026-11-27"})
    assert ok_stale is False
    assert "PERLU CEK" in text_stale

