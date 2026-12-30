"""Always-on local HTTP server (stdlib only) untuk Briefing & 3-Chain LP Desk di Mac mini.

Jalan ringan 24/7 tanpa framework berat. Data ditarik di background thread secara berkala
(fast 5m, slow 30m) sehingga halaman selalu kebuka instan di Mac maupun iPhone (Tailscale).
"""

from __future__ import annotations

import json
import math
import sys
import threading
import time
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from cryptomonitor.briefing_data import (
    add_catalyst,
    build_briefing_snapshot,
    delete_catalyst,
    get_settings,
    init_briefing_db,
    list_catalysts,
    save_settings,
)
from cryptomonitor.briefing_ui import render_briefing_html
from cryptomonitor.lib import connect, repo_root
from cryptomonitor.lp_pulse import build_lp_pulse_snapshot
from cryptomonitor.lp_pulse_ui import render_lp_pulse_html
from cryptomonitor.widget_feed import build_desk_widget, read_agy_widget

_SECRET_SETTINGS = {"tg_bot_token", "helius_rpc_url", "dune_api_key"}


def _redact_settings(s: dict) -> dict:
    return {k: ("***" if (k in _SECRET_SETTINGS and v) else v) for k, v in s.items()}


class BriefingState:
    """Thread-safe warm snapshot cache + background refresher."""

    def __init__(self, db_path: Path, cfg: dict, dashboard_path: Path | None = None):
        self.db_path = db_path
        self.cfg = cfg
        self.dashboard_path = dashboard_path or (repo_root() / "dashboard.html")
        self._lock = threading.Lock()
        self._fetch_lock = threading.Lock()
        self._snapshot: dict | None = None
        self._pulse_cache: dict[int, dict] = {}
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

        conn = connect(self.db_path)
        try:
            init_briefing_db(conn)
        finally:
            conn.close()

    def has_warm_snapshot(self) -> bool:
        with self._lock:
            return self._snapshot is not None

    def get_snapshot(self, *, force_fast: bool = False, force_slow: bool = False) -> dict:
        if not force_fast and not force_slow:
            with self._lock:
                if self._snapshot is not None:
                    return self._snapshot
        with self._fetch_lock:
            if not force_fast and not force_slow:
                with self._lock:
                    if self._snapshot is not None:
                        return self._snapshot
            return self._build(force_fast=force_fast, force_slow=force_slow)

    def _build(self, **kw) -> dict:
        """Panggil dengan _fetch_lock terpegang."""
        snap = _clean(build_briefing_snapshot(self.db_path, self.cfg, **kw))
        with self._lock:
            self._snapshot = snap
        return snap

    def rebuild(self, **kw) -> dict:
        with self._fetch_lock:
            return self._build(**kw)

    def get_lp_pulse(self, *, window_hours: int = 24, force_sync: bool = False) -> dict:
        win = 168 if int(window_hours) >= 168 else 24
        if not force_sync:
            with self._lock:
                cached = self._pulse_cache.get(win)
                if cached is not None:
                    return cached
        snap = build_lp_pulse_snapshot(self.db_path, self.cfg, window_hours=win, force_sync=force_sync)
        with self._lock:
            self._pulse_cache[win] = snap
            if force_sync:
                self._pulse_cache.pop(168 if win == 24 else 24, None)
        return snap

    def invalidate_memory(self) -> None:
        """Drop in-memory snapshot so the next /api/briefing rebuilds cleanly from SQLite cache."""
        with self._lock:
            self._snapshot = None
            self._pulse_cache.clear()

    def start_background(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="briefing-refresher", daemon=True)
        self._thread.start()
        threading.Thread(target=self._watch, name="asim-watch", daemon=True).start()

    def _watch(self) -> None:
        """Pantau batas rugi dan target di ASIM tiap lima menit. Yang gagal terkirim dicoba lagi di putaran berikutnya."""
        from cryptomonitor import asym
        from cryptomonitor.briefing_alerts import _tg_creds, send_telegram_message

        while not self._stop.is_set():
            try:
                news = asym.check(self.db_path)
                if news:
                    conn = connect(self.db_path)
                    try:
                        creds = _tg_creds(get_settings(conn, self.cfg))
                    finally:
                        conn.close()
                    if all(creds):
                        ok, detail = send_telegram_message(*creds, asym.message(news))
                        if ok:
                            asym.told(self.db_path, [r["id"] for r in news])
                        else:
                            print(f"[asim] Telegram gagal: {detail.split(':')[0]}", file=sys.stderr, flush=True)
            except Exception as exc:
                print(f"[asim] pantauan gagal: {type(exc).__name__}", file=sys.stderr, flush=True)
            self._stop.wait(300)

    def stop_background(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        from cryptomonitor.briefing_alerts import run_alert_check

        bcfg = self.cfg.get("briefing", {})
        interval = max(300, int(bcfg.get("fast_refresh_sec", 21600)))
        # Tampilkan data terakhir dulu supaya halaman nggak kosong sehabis restart.
        try:
            snap = self.rebuild(cached_only=True)
            if not any(x.get("data") for x in snap["sections"].values()):
                with self._lock:
                    self._snapshot = None
        except Exception as exc:
            print(f"[briefing] cache awal nggak kebaca: {type(exc).__name__}", file=sys.stderr, flush=True)
        force, retry, next_full = False, 10, time.monotonic() + interval
        while not self._stop.is_set():
            pending = True
            try:
                snap = self.rebuild(force_fast=force, force_slow=force, budget=25 if force else 12)
                pending = snap["pending"]
                if pending:
                    print(f"[briefing] belum kebaca: {', '.join(pending)}", file=sys.stderr, flush=True)
                else:
                    print("[briefing] data desk lengkap.", flush=True)
                if force:
                    try:
                        self.get_lp_pulse(window_hours=24, force_sync=True)
                    except Exception as pexc:
                        print(f"[lp-pulse] background 6h sync warning: {pexc}", file=sys.stderr, flush=True)
                if (snap.get("settings") or {}).get("tg_configured"):
                    run_alert_check(self.db_path, snap, send_tg=True, cooldown_sec=interval)
            except Exception as exc:
                print(f"[briefing] gagal nyusun data desk: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
            # Yang gagal dicoba lagi dalam hitungan detik lalu makin jarang, bukan nunggu 6 jam.
            left = next_full - time.monotonic()
            wait = min(left, retry) if pending else left
            retry = min(900, retry * 2) if pending else 10
            if self._stop.wait(max(1, wait)):
                return
            force = time.monotonic() >= next_full
            if force:
                next_full = time.monotonic() + interval


def _clean(x):
    """NaN bukan JSON yang sah dan bikin browser nolak seluruh jawaban."""
    if isinstance(x, float):
        return x if math.isfinite(x) else None
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    return [_clean(v) for v in x] if isinstance(x, (list, tuple)) else x


def make_handler(state: BriefingState):
    from .radar_wire import WireState, same_origin
    wire = WireState(state)

    class BriefingHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            if args and str(args[1]).startswith(("4", "5")):
                super().log_message(fmt, *args)

        def _send_json(self, obj: dict | list, status: int = HTTPStatus.OK) -> None:
            try:
                body = json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8")
            except ValueError:
                body = json.dumps(_clean(obj), ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, html: str, status: int = HTTPStatus.OK) -> None:
            body = html.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _term(self, what: str, qs: dict) -> None:
            from . import terminal
            arg = lambda k, d="": (qs.get(k) or [d])[0]  # noqa: E731
            try:
                if what == "symbols":
                    out = {"symbols": list(terminal.perps())}
                elif what == "health":
                    out = {"sources": terminal.cache.health}
                elif what == "tick":
                    sym, tf = terminal.resolve(arg("s")), arg("tf", "1h")
                    out = terminal.tick(sym, tf) if sym and tf in terminal.TF else None
                elif what == "screen":
                    mine, out = terminal.own_screen(state.db_path, arg("code"), arg("arg"))
                    if not mine and (out := terminal.screen(arg("code"), arg("arg"))):
                        out["text"] = terminal.as_text(out)
                else:
                    out = None
            except Exception as exc:
                print(f"[terminal] {what}: {type(exc).__name__}", file=sys.stderr, flush=True)
                self._send_json({"error": "source_down"}, HTTPStatus.BAD_GATEWAY)
                return
            self._send_json(out or {"error": "unknown_code"}, HTTPStatus.OK if out else HTTPStatus.NOT_FOUND)

        def _read_json_body(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > 256_000:
                return {}
            raw = self.rfile.read(length)
            return json.loads(raw.decode("utf-8"))

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            if path in ("/", "/index.html", "/wire", "/radar", "/desk", "/briefing"):
                # Halaman langsung tampil. Selama snapshot belum ada, browser yang menunggu lewat /api/briefing.
                snap = state.get_snapshot() if state.has_warm_snapshot() else None
                self._send_html(render_briefing_html(snap, static_mode=False))
                return
            if path == "/api/wire":
                if getattr(state, "_snapshot", None) and state._snapshot is not wire.desk_snapshot:
                    wire.publish()  # Data desk baru: analisanya ikut dihitung ulang sekarang juga.
                self._send_json(wire.get())
                return
            if path == "/api/wire/refresh":
                self._send_json({"error": "method_not_allowed"}, 405)
                return
            if path == "/api/wire/services":
                from .wire_desk import probe_services
                conn = connect(state.db_path)
                try:
                    fault_url = get_settings(conn, state.cfg).get("fault_lp_url") or ""
                finally:
                    conn.close()
                self._send_json({"services": probe_services(fault_url)})
                return
            if path.startswith("/api/term/"):
                self._term(path.removeprefix("/api/term/"), qs)
                return
            if path == "/static/lightweight-charts.js":
                body = (Path(__file__).parent / "static" / "lightweight-charts.js").read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/javascript; charset=utf-8")
                self.send_header("Cache-Control", "public, max-age=86400")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path in ("/lp-pulse", "/lp-pulse/"):
                win_h = int((qs.get("window") or ["24"])[0]) if (qs.get("window") or ["24"])[0].isdigit() else 24
                pulse = state.get_lp_pulse(window_hours=win_h, force_sync=False)
                self._send_html(render_lp_pulse_html(pulse, static_mode=False))
                return

            if path == "/dashboard":
                if state.dashboard_path.exists():
                    self._send_html(state.dashboard_path.read_text(encoding="utf-8"))
                else:
                    self._send_html(
                        "<html><body style='font-family:sans-serif;padding:32px;'>"
                        "<h2>dashboard.html belum dibuat</h2>"
                        "<p>Jalankan <code>python -m cryptomonitor all</code> terlebih dulu.</p>"
                        "<p><a href='/'>← Kembali ke Briefing</a></p></body></html>",
                        status=HTTPStatus.NOT_FOUND,
                    )
                return

            if path == "/api/health":
                self._send_json({"ok": True, "ts": int(time.time())})
                return

            if path == "/api/briefing":
                try:
                    self._send_json(state.get_snapshot())
                except (OSError, ConnectionError):
                    raise
                except Exception as exc:
                    print(f"[briefing] /api/briefing: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
                    self._send_json({"error": "desk_failed", "detail": type(exc).__name__}, HTTPStatus.SERVICE_UNAVAILABLE)
                return

            if path in ("/api/widget", "/api/widget/desk", "/api/widget/agy"):
                # iPhone widgets (ios/*.js): slim payloads, never trigger a fetch.
                out: dict = {}
                if path in ("/api/widget", "/api/widget/desk"):
                    if state.has_warm_snapshot():
                        out["desk"] = build_desk_widget(state.get_snapshot())
                    else:
                        out["desk"] = {"kind": "desk", "warming": True}
                if path in ("/api/widget", "/api/widget/agy"):
                    conn = connect(state.db_path)
                    try:
                        settings = get_settings(conn, state.cfg)
                    finally:
                        conn.close()
                    out["agy"] = read_agy_widget(settings)
                self._send_json(out if path == "/api/widget" else next(iter(out.values())))
                return

            if path == "/api/lp-pulse":
                win_h = int((qs.get("window") or ["24"])[0]) if (qs.get("window") or ["24"])[0].isdigit() else 24
                pulse = state.get_lp_pulse(window_hours=win_h, force_sync=False)
                self._send_json(pulse)
                return

            if path == "/api/catalysts":
                conn = connect(state.db_path)
                try:
                    self._send_json({"items": list_catalysts(conn)})
                finally:
                    conn.close()
                return

            if path == "/api/settings":
                conn = connect(state.db_path)
                try:
                    self._send_json(_redact_settings(get_settings(conn, state.cfg)))
                finally:
                    conn.close()
                return

            self._send_json({"error": "not found"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            if path == "/api/wire/refresh":
                if not same_origin(self.headers):
                    self._send_json({"error": "forbidden"}, 403)
                    return
                started = wire.schedule(force=True)
                self._send_json({"accepted": True, "refreshing": wire.busy, "coalesced": not started}, 202)
                return
            if path in ("/api/term/port", "/api/term/sim", "/api/term/asim"):
                from . import asym, portfolio, simulate

                if not same_origin(self.headers):
                    self._send_json({"error": "forbidden"}, 403)
                    return
                try:
                    body = self._read_json_body()
                    if not isinstance(body, dict):
                        raise ValueError
                    self._send_json({"ok": True, "message": {"port": portfolio.update, "sim": simulate.save, "asim": asym.save}[path.rsplit("/", 1)[1]](state.db_path, body)})
                except portfolio.BadInput as exc:
                    self._send_json({"error": "bad_input", "message": str(exc)}, HTTPStatus.BAD_REQUEST)
                except ValueError:
                    self._send_json({"error": "invalid json"}, HTTPStatus.BAD_REQUEST)
                except Exception as exc:
                    print(f"[terminal] port: {type(exc).__name__}", file=sys.stderr, flush=True)
                    self._send_json({"error": "failed", "message": "Harganya lagi nggak kebaca, belum kesimpan."}, HTTPStatus.BAD_GATEWAY)
                return
            if path == "/api/refresh":
                snap = state.get_snapshot(force_fast=True, force_slow=True)
                self._send_json(snap)
                return

            if path == "/api/lp-pulse/sync":
                win_h = int((qs.get("window") or ["24"])[0]) if (qs.get("window") or ["24"])[0].isdigit() else 24
                pulse = state.get_lp_pulse(window_hours=win_h, force_sync=True)
                self._send_json(pulse)
                return

            if path == "/api/alerts/test":
                from cryptomonitor.briefing_alerts import send_telegram_message, _tg_creds
                from cryptomonitor.briefing_conclusions import format_cli_digest

                snap = state.get_snapshot()
                conn = connect(state.db_path)
                try:
                    full_settings = get_settings(conn, state.cfg)
                finally:
                    conn.close()
                tok, cid = _tg_creds(full_settings)
                digest = format_cli_digest(snap)
                ok, detail = send_telegram_message(tok, cid, digest)
                self._send_json({"ok": ok, "detail": detail, "alerts": snap.get("alerts") or []})
                return

            if path == "/api/catalysts":
                try:
                    body = self._read_json_body()
                except Exception:
                    self._send_json({"error": "invalid json"}, status=HTTPStatus.BAD_REQUEST)
                    return
                when_label = (body.get("when_label") or "").strip()
                title = (body.get("title") or "").strip()
                if not when_label or not title:
                    self._send_json({"error": "when_label and title required"}, status=HTTPStatus.BAD_REQUEST)
                    return
                conn = connect(state.db_path)
                try:
                    item = add_catalyst(
                        conn,
                        when_label=when_label,
                        title=title,
                        detail=body.get("detail") or "",
                        kind=body.get("kind") or "catalyst",
                        tag=body.get("tag") or "CATALYST",
                        color=body.get("color") or "amber",
                    )
                finally:
                    conn.close()
                state.invalidate_memory()
                wire.nudge()
                self._send_json(item, status=HTTPStatus.CREATED)
                return

            if path == "/api/settings":
                try:
                    body = self._read_json_body()
                except Exception:
                    self._send_json({"error": "invalid json"}, status=HTTPStatus.BAD_REQUEST)
                    return
                conn = connect(state.db_path)
                try:
                    saved = save_settings(conn, body)
                finally:
                    conn.close()
                state.invalidate_memory()
                wire.nudge()
                self._send_json({"ok": True, "settings": _redact_settings(saved)})
                return

            self._send_json({"error": "not found"}, status=HTTPStatus.NOT_FOUND)

        def do_DELETE(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            if path.startswith("/api/catalysts/"):
                raw_id = path.rsplit("/", 1)[-1]
                if not raw_id.isdigit():
                    self._send_json({"error": "invalid id"}, status=HTTPStatus.BAD_REQUEST)
                    return
                conn = connect(state.db_path)
                try:
                    deleted = delete_catalyst(conn, int(raw_id))
                finally:
                    conn.close()
                state.invalidate_memory()
                wire.nudge()
                self._send_json({"deleted": deleted})
                return
            self._send_json({"error": "not found"}, status=HTTPStatus.NOT_FOUND)

    BriefingHandler.wire_stop = wire.stop
    return BriefingHandler


def write_static_briefing(db_path: Path, cfg: dict, out_path: Path) -> Path:
    snap = build_briefing_snapshot(db_path, cfg, force_fast=True, force_slow=True)
    html = render_briefing_html(snap, static_mode=True)
    out_path.write_text(html, encoding="utf-8")
    return out_path


def run_server(
    db_path: Path,
    cfg: dict,
    *,
    host: str | None = None,
    port: int | None = None,
    open_browser: bool = False,
) -> int:
    bcfg = cfg.get("briefing", {})
    bind_host = host or str(bcfg.get("host", "127.0.0.1"))
    bind_port = int(port or bcfg.get("port", 8800))

    state = BriefingState(db_path, cfg)
    server = ThreadingHTTPServer((bind_host, bind_port), make_handler(state))
    state.start_background()
    display_host = "localhost" if bind_host in ("127.0.0.1", "0.0.0.0") else bind_host
    url = f"http://{display_host}:{bind_port}"
    print(f"[briefing] The Wire (halaman utama) aktif di {url} (bind {bind_host}:{bind_port})", flush=True)
    print(f"[briefing] 3-Chain LP Pulse Poster (Solana/Elysium/RH): {url}/lp-pulse", flush=True)
    print(f"[briefing] Chart Workstation BTC/HYPE: {url}/dashboard", flush=True)
    print(f"[briefing] JSON API: {url}/api/briefing & {url}/api/lp-pulse", flush=True)
    print(f"[briefing] iPhone widget feed: {url}/api/widget/desk & {url}/api/widget/agy", flush=True)
    print("[briefing] menarik data awal di background (auto-sync tiap 6 jam)...", flush=True)

    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[briefing] dimatikan.", flush=True)
    finally:
        server.RequestHandlerClass.wire_stop.set()
        state.stop_background()
        server.server_close()
    return 0
