"""CLI: python -m cryptomonitor fetch|backtest|score|zones|all|serve|briefing"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cryptomonitor.briefing_server import run_server, write_static_briefing
from cryptomonitor.engine import print_zones, publish
from cryptomonitor.fetch import run_fetch
from cryptomonitor.lib import load_config, repo_root


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cryptomonitor",
        description="Monitor sinyal beli/jual & zona reversal BTC & HYPE, plus Always-On Briefing & 3-Chain LP Desk.",
    )
    parser.add_argument("--db", type=Path, default=Path("data/monitor.db"))
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--report", type=Path, default=Path("report.md"))
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch", help="Tarik data publik ke SQLite")
    sub.add_parser("backtest", help="Hitung skor v1/v2/siklus/reversal dan tulis report.md + dashboard.html")
    sub.add_parser("score", help="Cetak skor hari ini (sekaligus segarkan laporan)")
    sub.add_parser("zones", help="Cetak fase reversal, peta zona beli konfluensi, dan rencana limit ladder")
    sub.add_parser("all", help="fetch, lalu backtest + skor")

    p_serve = sub.add_parser("serve", help="Jalankan Always-On Briefing & 3-Chain LP Desk di Mac mini")
    p_serve.add_argument("--host", default=None, help="Bind host (default dari config.toml; pakai 0.0.0.0 untuk Tailscale/LAN)")
    p_serve.add_argument("--port", type=int, default=None, help="Port HTTP (default 8800)")
    p_serve.add_argument("--open", action="store_true", help="Buka otomatis di browser setelah server siap")

    p_brief = sub.add_parser("briefing", help="Tulis snapshot statis briefing.html dari data live saat ini")
    p_brief.add_argument("--out", type=Path, default=Path("briefing.html"), help="File output HTML (default briefing.html)")

    p_dig = sub.add_parser("digest", help="Cetak Playbook & Konklusi harian (opsional kirim ke Telegram)")
    p_dig.add_argument("--send-tg", action="store_true", help="Kirim digest ke Telegram bila TG_BOT_TOKEN & TG_CHAT_ID aktif")
    p_dig.add_argument("--force", action="store_true", help="Paksa tarik ulang data live sebelum cetak")

    p_al = sub.add_parser("alert-check", help="Evaluasi guardrail alert (HYPE $60, Macro <2.5j, ETF, NVDA, RPC, IPS)")
    p_al.add_argument("--send-tg", action="store_true", help="Kirim alert baru ke Telegram (deduplikasi 6 jam)")

    p_lpp = sub.add_parser("lp-pulse", help="Jalankan 3-Chain LP Pulse Census (Elysium/RH wallets.db + Solana Helius RPC)")
    p_lpp.add_argument("--window", type=int, default=24, choices=(24, 168), help="Jendela census dalam jam (24 atau 168)")
    p_lpp.add_argument("--sync", action="store_true", help="Paksa tarik ulang Helius RPC + Meteora Data API")
    p_lpp.add_argument("--out", type=Path, default=None, help="Opsional: ekspor poster HTML statis (mis. lp_pulse.html)")
    p_lpp.add_argument("--send-tg", action="store_true", help="Kirim ringkasan LP Pulse ke Telegram")

    p_term = sub.add_parser("term", help="Layar Terminal di shell: HYPE, BTC 4h, PORT, FUND, OPT ETH, LIQ, FED, YLD, CORR, FLOW, RRG, SIM, LPH, atau check")
    p_term.add_argument("code", help="Kode aset (BTC, HYPE, ...), PORT, FUND, OPT, LIQ, FED, YLD, CORR, FLOW, RRG, SIM, LPH, atau check buat ngetes semua sumber")
    p_term.add_argument("arg", nargs="?", default="", help="Timeframe (15m/1h/4h/1d), aset buat OPT, 'gerak BTC,gerak dolar,hari' buat SIM (contoh: \" -30,5,30\"), atau 30/90/365 buat LPH")
    p_term.add_argument("--json", action="store_true", help="Keluarkan JSON lengkap buat agent atau skrip")

    argv = list(sys.argv[1:] if argv is None else argv)
    # Tanpa spasi di depan, argparse ngira "-30,5" itu nama opsi.
    argv = [" " + a if i and argv[i - 1].upper() == "SIM" and a[:1] == "-" and a[1:2].isdigit() else a for i, a in enumerate(argv)]
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    db = args.db if args.db.is_absolute() else repo_root() / args.db
    report = args.report if args.report.is_absolute() else repo_root() / args.report
    # Jalankan dari folder lain tetap nemu config, DB, dan laporan di repo.
    if args.cmd == "serve":
        return run_server(db, cfg, host=args.host, port=args.port, open_browser=args.open)
    if args.cmd == "briefing":
        out = args.out if args.out.is_absolute() else repo_root() / args.out
        written = write_static_briefing(db, cfg, out)
        print(f"Briefing snapshot ditulis ke {written}")
        return 0
    if args.cmd == "digest":
        from cryptomonitor.briefing_alerts import _tg_creds, send_telegram_message
        from cryptomonitor.briefing_conclusions import format_cli_digest
        from cryptomonitor.briefing_data import build_briefing_snapshot, get_settings
        from cryptomonitor.lib import connect

        snap = build_briefing_snapshot(db, cfg, force_fast=args.force, force_slow=args.force)
        text = format_cli_digest(snap)
        print(text)
        if args.send_tg:
            conn = connect(db)
            try:
                tok, cid = _tg_creds(get_settings(conn, cfg))
            finally:
                conn.close()
            ok, detail = send_telegram_message(tok, cid, text)
            print(f"\n[telegram] ok={ok} ({detail})")
        return 0
    if args.cmd == "alert-check":
        import json
        from cryptomonitor.briefing_alerts import run_alert_check
        from cryptomonitor.briefing_data import build_briefing_snapshot

        snap = build_briefing_snapshot(db, cfg)
        res = run_alert_check(db, snap, send_tg=args.send_tg)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "lp-pulse":
        from cryptomonitor.briefing_alerts import _tg_creds, send_telegram_message
        from cryptomonitor.briefing_data import get_settings
        from cryptomonitor.lib import connect
        from cryptomonitor.lp_pulse import build_lp_pulse_snapshot, format_lp_pulse_cli
        from cryptomonitor.lp_pulse_ui import render_lp_pulse_html

        pulse = build_lp_pulse_snapshot(db, cfg, window_hours=args.window, force_sync=args.sync)
        text = format_lp_pulse_cli(pulse)
        print(text)
        if args.out:
            out = args.out if args.out.is_absolute() else repo_root() / args.out
            out.write_text(render_lp_pulse_html(pulse, static_mode=True), encoding="utf-8")
            print(f"\nLP Pulse poster ditulis ke {out}")
        if args.send_tg:
            conn = connect(db)
            try:
                tok, cid = _tg_creds(get_settings(conn, cfg))
            finally:
                conn.close()
            ok, detail = send_telegram_message(tok, cid, text)
            print(f"\n[telegram] ok={ok} ({detail})")
        return 0
    if args.cmd == "term":
        import json
        from cryptomonitor import terminal

        if args.code.lower() == "check":
            rows = terminal.check()
            for r in rows:
                print(json.dumps(r) if args.json else f"{'OK   ' if r['ok'] else 'GAGAL'} {r['name']:<34}{r['ms']:>6} ms  {r['error']}")
            return 0 if all(r["ok"] for r in rows) else 1
        try:
            mine, out = terminal.own_screen(db, args.code, args.arg)
            if not mine and (out := terminal.screen(args.code, args.arg)):
                out["text"] = terminal.as_text(out)
        except Exception as exc:
            print(f"Sumber data gagal ditarik: {type(exc).__name__}. Cek dengan: python -m cryptomonitor term check", file=sys.stderr)
            return 1
        if not out:
            print("Kode nggak dikenal. Contoh: HYPE, BTC 4h, PORT, FUND, OPT ETH, LIQ, FED, YLD, CORR, FLOW, RRG, SIM, LPH, CARI pepe, check", file=sys.stderr)
            return 2
        text = out.pop("text")
        print(json.dumps(out, ensure_ascii=False) if args.json else text)
        return 0
    if args.cmd == "zones":
        return print_zones(db, cfg)
    if args.cmd in ("fetch", "all"):
        code = run_fetch(db, cfg)
        if args.cmd == "fetch" or code != 0:
            return code
    return publish(db, cfg, report)


if __name__ == "__main__":
    sys.exit(main())

