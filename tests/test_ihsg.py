"""Unit tests for the IHSG Exit & Re-Entry Watch Desk, Foreign Flow classifier, and V4 improvements."""

from __future__ import annotations

from cryptomonitor.briefing_alerts import evaluate_alert_triggers
from cryptomonitor.briefing_conclusions import format_cli_digest, synthesize_conclusions
from cryptomonitor.briefing_ihsg import (
    _compute_idx_zones,
    classify_foreign_flow_news,
    evaluate_ihsg_reentry,
    next_msci_review_window,
)
from cryptomonitor.briefing_macro import RELEVANCE_TERMS
from cryptomonitor.briefing_ui import render_briefing_html


def test_foreign_flow_news_classifier():
    items = [
        {"title": "IHSG Melejit Disertai Net Buy Asing Rp600 M", "amount_hint": "Rp600 M"},
        {"title": "Saham BBCA Diborong Asing Rp353,71 Miliar", "amount_hint": "Rp353,71 Miliar"},
        {"title": "Asing Net Sell saat IHSG Turun Tipis", "amount_hint": ""},
        {"title": "Asing Tampung Saham Big Cap Sesi I", "amount_hint": ""},
    ]
    res = classify_foreign_flow_news(items)
    assert res["buy_hits"] == 3
    assert res["sell_hits"] == 1
    assert res["tone"] == "green"
    assert "NET BUY" in res["label"]


def test_ihsg_reentry_scoring_all_regimes():
    bigcaps_up = [
        {"symbol": s, "price": 5000, "sma20": 4800, "is_bank4": True}
        for s in ("BBCA", "BBRI", "BMRI", "BBNI")
    ]
    bigcaps_dn = [
        {"symbol": s, "price": 4500, "sma20": 4800, "is_bank4": True}
        for s in ("BBCA", "BBRI", "BMRI", "BBNI")
    ]

    # Case 1: Relief rally blocked by Rupiah stress & MSCI overhang -> 3/5 HOLD CASH
    r_mid = evaluate_ihsg_reentry(
        ihsg={"price": 5358, "sma20": 5288, "sma50": 5800, "drawdown_52w_pct": 41.6},
        bigcaps=bigcaps_up,
        eido={"price": 10.76, "sma20": 10.53, "change_1m": 8.2},
        usdidr={"price": 18385, "sma20": 18225, "dist_52w_hi_pct": -0.25},
        foreign_news={"label": "ASING MULAI NET BUY", "buy_hits": 3, "sell_hits": 1},
        msci_news=[{"title": "MSCI Depak 9 Saham RI dan Risiko Standalone Market"}],
        pol_news=[{"title": "Rupiah Tertekan ke Rp18.385"}, {"title": "IHSG Lesu Terancam Badai AS"}],
    )
    assert r_mid["score"] == 3
    assert "HOLD CASH" in r_mid["verdict"]
    assert r_mid["tone"] == "amber"

    # Case 2: All clear -> 5/5 SIAP CICIL RE-ENTRY
    r_go = evaluate_ihsg_reentry(
        ihsg={"price": 6200, "sma20": 5900, "sma50": 5700, "drawdown_52w_pct": 32.0},
        bigcaps=bigcaps_up,
        eido={"price": 12.5, "sma20": 11.8, "change_1m": 12.0},
        usdidr={"price": 17400, "sma20": 17650, "dist_52w_hi_pct": -5.6},
        foreign_news={"label": "ASING MULAI NET BUY", "buy_hits": 4, "sell_hits": 0},
        msci_news=[{"title": "Bobot Indonesia di MSCI Stabil pada Review Kuartalan"}],
        pol_news=[{"title": "Cadev Indonesia Cetak Rekor Baru"}],
    )
    assert r_go["score"] == 5
    assert "SIAP CICIL RE-ENTRY" in r_go["verdict"]
    assert r_go["tone"] == "green"

    # Case 3: Falling knife -> 0/5 STAY IN CASH
    r_bad = evaluate_ihsg_reentry(
        ihsg={"price": 4900, "sma20": 5300, "sma50": 5800, "drawdown_52w_pct": 46.5},
        bigcaps=bigcaps_dn,
        eido={"price": 9.8, "sma20": 10.6, "change_1m": -8.0},
        usdidr={"price": 18420, "sma20": 18100, "dist_52w_hi_pct": -0.05},
        foreign_news={"label": "ASING NET SELL / OUTFLOW", "buy_hits": 0, "sell_hits": 4},
        msci_news=[{"title": "MSCI Pangkas Bobot Indonesia"}],
        pol_news=[{"title": "Rupiah Anjlok dan Gejolak Fiskal"}],
    )
    assert r_bad["score"] == 0
    assert "STAY IN CASH" in r_bad["verdict"]
    assert r_bad["tone"] == "red"


def test_ihsg_zones_msci_schedule_alerts_and_ui():
    z = _compute_idx_zones(5358.0, 4824.0, 5288.0, 5900.0, 6800.0)
    assert z["zone_1"]["low"] < z["zone_1"]["high"] < 5358.0
    assert z["zone_2"]["low"] < z["zone_1"]["low"]
    assert z["reclaim"]["price"] == 5900.0

    msci = next_msci_review_window()
    assert "MSCI" in msci["label"]

    # Relevance filter protects SOL from ETH noise
    assert "solana" in RELEVANCE_TERMS["SOL"]
    assert not any(t in "Why Is Ethereum Up Today?".lower() for t in RELEVANCE_TERMS["SOL"])

    # Alert trigger fires IDR stress warning when USD/IDR is near 52W high
    snap = {
        "holdings": {},
        "nvda": {},
        "ihsg": {
            "ihsg": {"price": 5358, "change_1d": -1.0, "drawdown_52w_pct": 41.6},
            "usdidr": {"price": 18385, "dist_52w_hi_pct": -0.25, "stress_state": "STRESSED"},
            "eido": {"price": 10.76, "change_1m": 8.2},
            "foreign_flow": {"label": "ASING MULAI NET BUY"},
            "readiness": {"score": 3, "max_score": 5, "verdict": "HOLD CASH", "tone": "amber", "action": "Tunggu IDR stabil."},
        },
        "sections": {},
        "terminals": {},
        "week_label": "7 – 11 Dec",
        "generated_local": "Mon 07 Dec",
        "settings": {"desk_title": "Test Desk"},
        "footer_digest": "IHSG 5,358 (3/5)",
    }
    alerts = evaluate_alert_triggers(snap)
    assert any("Rupiah Stress" in a["title"] for a in alerts)

    snap["conclusions"] = synthesize_conclusions(snap)
    assert any("IHSG" in b["label"] for b in snap["conclusions"]["executive"]["playbook"])
    digest = format_cli_digest(snap)
    assert "IHSG EXIT / RE-ENTRY WATCH" in digest

    html = render_briefing_html(snap, static_mode=True)
    assert "sec-ihsg" in html and "copyDigest" in html


def test_terminal_bridge_iso_timestamps(tmp_path):
    from datetime import datetime, timezone
    from cryptomonitor.terminal_bridge import _parse_ts, _read_dlmm_terminal_dir

    assert _parse_ts("2026-11-17T18:09:22+00:00") > 1_790_000_000
    assert _parse_ts("2026-11-17T18:09:22Z") > 1_790_000_000
    assert _parse_ts(1_796_000_000) == 1_796_000_000
    assert _parse_ts("bad") == 0.0

    d = tmp_path / "data"
    d.mkdir()
    now_iso = datetime.now(timezone.utc).isoformat()
    (d / "flips.jsonl").write_text(
        f'{{"ts": "2026-11-17T18:09:22+00:00", "pool": "old"}}\n'
        f'{{"ts": "{now_iso}", "pool": "new"}}\n',
        encoding="utf-8",
    )
    (d / "rpc_usage.jsonl").write_text(
        f'{{"ts": "{now_iso}", "calls": 3}}\n',
        encoding="utf-8",
    )
    out = _read_dlmm_terminal_dir(d)
    assert out["connected"] is True
    assert out["flips_24h"] == 1
    assert out["helius_calls_24h"] == 3

