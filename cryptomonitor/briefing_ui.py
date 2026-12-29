"""Halaman utama :8800 — desk editorial (Holdings, IHSG, Makro, ETF, 3-Chain LP) + The Wire dalam satu halaman.

Estetika hangat ala broadsheet/RunnerXBT (canvas linen, header putih + garis emerald,
kartu putih melayang dengan grafik SVG 90H + zona DCA, skenario Forex Factory Above/Below,
bar chart 30H BTC Spot ETF, scanner 3-chain + Fault-LP hook, & Double-Beta Stress Test).
Kartu analisa, berita, dan tools The Wire ada di wire_ui.py dan ditanam ke tab di sini.
Zero external JS CDN — jalan lokal secepat kilat di Mac mini, iPad, dan iPhone via Tailscale.
"""

from __future__ import annotations

import json

from cryptomonitor.terminal_ui import TERM_CSS, TERM_JS, TERM_TAB
from cryptomonitor.wire_ui import (
    ASSET_EXTRA,
    CHART_JS,
    DRIVERS_CARD,
    HUB_CSS,
    HUB_JS,
    LP_CALL,
    LP_EXTRA,
    MACRO_EXTRA,
    NEWS_TAB,
    OVERLAYS,
    SYSTEM_TAB,
    TAB_LINKS,
    TODAY_REST,
    TODAY_TOP,
    TOOLS_EXTRA,
)


def render_briefing_html(initial_snapshot: dict | None = None, *, static_mode: bool = False) -> str:
    boot_json = json.dumps(initial_snapshot or {}, ensure_ascii=False).replace("</", "<\\/")
    static_flag = "true" if static_mode else "false"
    static_attr = " data-static" if static_mode else ""
    return f"""<!DOCTYPE html>
<html lang="id" data-theme="paper" data-view="tabs"{static_attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="theme-color" content="#FFFFFF">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; connect-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<link rel="icon" href="data:,">
<title>The Wire · Holdings &amp; LP Desk</title>
<style>
:root {{
  --bg: #EBE6DD;
  --surface: #FFFFFF;
  --surface-alt: #F7F4EE;
  --surface-soft: #FAF8F4;
  --ink: #191816;
  --ink-2: #57534B;
  --ink-3: #6C665C;
  --muted: var(--ink-2);
  --line: var(--border);
  --surface-muted: var(--border-strong);
  --border: rgba(34, 29, 22, 0.085);
  --border-strong: rgba(34, 29, 22, 0.14);
  --shadow: 0 8px 28px rgba(42, 35, 25, 0.06), 0 1px 3px rgba(42, 35, 25, 0.04);
  --rule: #3AB458;
  --green: #14713A;
  --green-bg: #E6F5EC;
  --red: #B62D24;
  --red-bg: #FCECEB;
  --amber: #8A5200;
  --amber-bg: #FBF1DF;
  --blue: #1F54B8;
  --blue-bg: #E8F0FC;
  --violet: #683DD1;
  --violet-bg: #EFEAFA;
  --pill-amber-bg: #F4EFE1;
  --pill-amber-bar: #D6AE45;
  --pill-blue-bg: #E9EFF7;
  --pill-blue-bar: #6390D4;
  --pill-green-bg: #E7F4EC;
  --pill-green-bar: #3AB458;
  --pill-red-bg: #FAECEB;
  --pill-red-bar: #D83E33;
  --mono: "JetBrains Mono", "SF Mono", ui-monospace, Menlo, Consolas, monospace;
  --sans: "Inter", -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", system-ui, sans-serif;
}}

html[data-theme="night"] {{
  --bg: #131210;
  --surface: #1D1B18;
  --surface-alt: #25221E;
  --surface-soft: #211F1B;
  --ink: #F3F0EA;
  --ink-2: #B9B3A7;
  --ink-3: #A29B8E;
  --border: rgba(255, 248, 236, 0.085);
  --border-strong: rgba(255, 248, 236, 0.16);
  --shadow: 0 12px 32px rgba(0, 0, 0, 0.38);
  --green: #4BD67D;
  --green-bg: rgba(58, 180, 88, 0.15);
  --red: #F26B61;
  --red-bg: rgba(216, 62, 51, 0.17);
  --amber: #F0AC4B;
  --amber-bg: rgba(214, 174, 69, 0.16);
  --blue: #73A5FF;
  --blue-bg: rgba(35, 91, 196, 0.18);
  --violet: #AD90FF;
  --violet-bg: rgba(104, 61, 209, 0.18);
  --pill-amber-bg: rgba(214, 174, 69, 0.14);
  --pill-blue-bg: rgba(99, 144, 212, 0.14);
  --pill-green-bg: rgba(58, 180, 88, 0.14);
  --pill-red-bg: rgba(216, 62, 51, 0.15);
}}

* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
html, body {{ margin: 0; padding: 0; }}
body {{
  background: var(--bg);
  color: var(--ink);
  font-family: var(--sans);
  font-size: 14.5px;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}}

/* --- Top Header --- */
.topbar {{
  background: var(--surface);
  border-bottom: 3px solid var(--rule);
  position: sticky;
  top: 0;
  z-index: 50;
  box-shadow: 0 2px 14px rgba(25, 20, 14, 0.05);
}}
.topbar-inner {{
  max-width: 1240px;
  margin: 0 auto;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}}
.brand-group {{ display: flex; align-items: center; gap: 12px; }}
.mascot {{
  width: 42px; height: 42px; flex-shrink: 0; border-radius: 13px;
  background: var(--surface-alt); border: 1px solid var(--border);
  display: grid; place-items: center;
}}
.title-main {{ font-size: 18px; font-weight: 780; letter-spacing: -0.025em; color: var(--ink); line-height: 1.2; }}
.title-sub {{ display: flex; align-items: center; gap: 7px; margin-top: 2px; font-size: 12.5px; color: var(--ink-3); font-family: var(--mono); flex-wrap: wrap; }}
.live-dot {{ width: 7px; height: 7px; border-radius: 50%; background: var(--rule); display: inline-block; box-shadow: 0 0 0 3px rgba(58, 180, 88, 0.22); animation: pulse 2.4s infinite; }}
@keyframes pulse {{ 0%,100% {{ opacity:1; transform:scale(1); }} 50% {{ opacity:.55; transform:scale(.9); }} }}
.top-right {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
.week-date {{ font-size: 14.5px; font-weight: 750; color: var(--ink); margin-right: 4px; }}
.seg {{ display: inline-flex; background: var(--surface-alt); border: 1px solid var(--border); border-radius: 10px; padding: 2px; }}
.seg button {{ border: 0; background: transparent; color: var(--ink-2); font-family: var(--sans); font-size: 13px; font-weight: 600; padding: 5px 10px; border-radius: 8px; cursor: pointer; }}
.seg button.active {{ background: var(--surface); color: var(--ink); box-shadow: 0 1px 3px rgba(0,0,0,.08); }}
.btn {{
  border: 1px solid var(--border); background: var(--surface); color: var(--ink-2);
  font-family: var(--sans); font-size: 13px; font-weight: 600; padding: 6px 10px;
  border-radius: 9px; cursor: pointer; display: inline-flex; align-items: center; gap: 5px; text-decoration: none;
  transition: background 0.15s, border-color 0.15s, color 0.15s;
}}
.btn:hover {{ color: var(--ink); background: var(--surface-alt); border-color: var(--border-strong); }}
.btn-primary {{ background: var(--ink); color: var(--surface); border-color: var(--ink); }}
.btn-spin {{ animation: spin 0.8s linear infinite; }}
@keyframes spin {{ to {{ transform: rotate(360deg); }} }}

/* --- Quick Nav Strip --- */
.nav-strip {{
  max-width: 1240px; width: 100%; margin: 12px auto 0; padding: 0 20px;
  display: flex; gap: 7px; overflow-x: auto; -webkit-overflow-scrolling: touch; scrollbar-width: none;
}}
.nav-strip::-webkit-scrollbar {{ display: none; }}
.nav-chip {{
  font-size: 13px; font-weight: 600; color: var(--ink-2); text-decoration: none;
  background: var(--surface); border: 1px solid var(--border); border-radius: 999px;
  padding: 5px 12px; white-space: nowrap; transition: all 0.15s;
}}
.nav-chip:hover {{ color: var(--ink); border-color: var(--rule); }}

.sheet {{
  max-width: 1240px; width: 100%; margin: 0 auto; padding: 14px 20px 38px;
  display: flex; flex-direction: column; gap: 16px; flex: 1;
}}

/* --- Cards --- */
.card {{
  background: var(--surface); border-radius: 20px; box-shadow: var(--shadow);
  border: 1px solid var(--border); padding: 20px 24px 22px;
  scroll-margin-top: 84px;
}}
@media (max-width: 600px) {{ .card {{ padding: 16px 15px 18px; border-radius: 16px; }} }}
.card-head {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 14px; flex-wrap: wrap; }}
.card-kicker {{ display: flex; align-items: center; gap: 8px; font-size: 12.5px; font-weight: 750; letter-spacing: 0.11em; text-transform: uppercase; color: var(--ink-2); }}
.dot {{ width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }}
.dot-red {{ background: #D83E33; }} .dot-green {{ background: #34A853; }} .dot-amber {{ background: #DE8A1E; }}
.dot-blue {{ background: #2660C9; }} .dot-violet {{ background: #7447E3; }} .dot-brown {{ background: #8B5E3C; }}
.card-meta {{ font-size: 13px; color: var(--ink-3); font-family: var(--mono); display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}

/* --- Badges & Pills --- */
.badge {{ display: inline-flex; align-items: center; gap: 5px; font-family: var(--mono); font-size: 12px; font-weight: 700; letter-spacing: 0.03em; padding: 3px 8px; border-radius: 7px; white-space: nowrap; }}
.b-green {{ background: var(--green-bg); color: var(--green); }}
.b-red {{ background: var(--red-bg); color: var(--red); }}
.b-amber {{ background: var(--amber-bg); color: var(--amber); }}
.b-blue {{ background: var(--blue-bg); color: var(--blue); }}
.b-violet {{ background: var(--violet-bg); color: var(--violet); }}
.b-neutral {{ background: var(--surface); color: var(--ink-2); box-shadow: inset 0 0 0 1px var(--border-strong); }}
.mono {{ font-family: var(--mono); font-variant-numeric: tabular-nums; }}
.pos {{ color: var(--green); font-weight: 650; }}
.neg {{ color: var(--red); font-weight: 650; }}
.muted {{ color: var(--ink-3); }}

/* --- Alerts Banner --- */
.alert-ribbon {{
  background: var(--red-bg); border: 1px solid rgba(200, 55, 45, 0.22); border-left: 4px solid var(--red);
  border-radius: 14px; padding: 11px 16px; display: none; flex-direction: column; gap: 6px;
}}
.alert-ribbon.show {{ display: flex; }}
.alert-row {{ display: flex; align-items: baseline; gap: 8px; font-size: 13.5px; flex-wrap: wrap; }}

/* --- Executive Playbook --- */
.exec-card {{ border-left: 4px solid var(--rule); display: flex; flex-direction: column; }}
.exec-card .playbook-grid {{ flex: 1; }}
.exec-card > .btn {{ align-self: flex-start; }}
.exec-headline {{ font-size: 15.5px; font-weight: 680; color: var(--ink); margin-bottom: 13px; line-height: 1.45; }}
.playbook-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 11px; }}
@media (max-width: 780px) {{ .playbook-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
.play-item {{ background: var(--surface-alt); border: 1px solid var(--border); border-radius: 13px; padding: 11px 13px; }}
.play-label {{ font-size: 12px; font-weight: 750; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ink-3); margin-bottom: 5px; }}
.play-text {{ font-size: 13.5px; color: var(--ink); line-height: 1.48; }}

/* --- IHSG Exit & Re-Entry Watch --- */
.ihsg-kpi-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 10px; margin-bottom: 12px; }}
@media (max-width: 860px) {{ .ihsg-kpi-grid {{ grid-template-columns: repeat(2, minmax(0,1fr)); }} }}
@media (max-width: 520px) {{ .ihsg-kpi-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
.ihsg-kpi {{ background: var(--surface-alt); border: 1px solid var(--border); border-radius: 13px; padding: 11px 13px; display: flex; flex-direction: column; gap: 4px; }}
.ihsg-kpi-val {{ font-family: var(--mono); font-size: 20px; font-weight: 800; letter-spacing: -0.02em; }}
.ihsg-check-grid {{ display: grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap: 8px; margin-bottom: 12px; }}
@media (max-width: 900px) {{ .ihsg-check-grid {{ grid-template-columns: repeat(2, minmax(0,1fr)); }} }}
@media (max-width: 520px) {{ .ihsg-check-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
.ihsg-chk {{ background: var(--surface-alt); border: 1px solid var(--border); border-radius: 10px; padding: 8px 10px; font-size: 12.5px; line-height: 1.38; }}
.ihsg-chk.pass {{ border-left: 3px solid var(--green); }}
.ihsg-chk.warn {{ border-left: 3px solid var(--amber); }}
.ihsg-chk.fail {{ border-left: 3px solid var(--red); }}
.ihsg-news-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 10px; margin-top: 12px; }}
@media (max-width: 860px) {{ .ihsg-news-grid {{ grid-template-columns: minmax(0, 1fr); }} }}

.conclusion-box {{
  margin-top: 13px; padding: 11px 14px; border-radius: 12px;
  background: var(--pill-amber-bg); border-left: 3px solid var(--pill-amber-bar);
  font-size: 13.5px; color: var(--ink); line-height: 1.52;
}}

/* --- 3-Coin Holdings + Chart Cards --- */
.holdings-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 14px; }}
@media (max-width: 920px) {{ .holdings-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
.hold-card {{
  background: var(--surface-soft); border: 1px solid var(--border); border-radius: 16px;
  padding: 15px 16px; display: flex; flex-direction: column; gap: 9px;
}}
.hold-top {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap; }}
.hold-sym {{ font-size: 16.5px; font-weight: 780; letter-spacing: -0.01em; }}
.hold-px-row {{ display: flex; align-items: baseline; justify-content: space-between; gap: 8px; flex-wrap: wrap; }}
.hold-px {{ font-family: var(--mono); font-size: 22px; font-weight: 780; letter-spacing: -0.025em; }}

/* SVG Chart Wrapper */
.chart-box {{
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  padding: 8px 8px 6px; position: relative;
}}
.chart-legend {{
  display: flex; justify-content: space-between; align-items: center; gap: 6px;
  font-size: 12px; font-family: var(--mono); color: var(--ink-3); margin-bottom: 4px; flex-wrap: wrap;
}}
.lg-dot {{ width: 7px; height: 7px; border-radius: 2px; display: inline-block; margin-right: 3px; vertical-align: middle; }}

/* 90d Range Bar */
.range-bar-wrap {{ display: flex; flex-direction: column; gap: 3px; font-size: 12px; font-family: var(--mono); color: var(--ink-3); }}
.range-track {{ height: 6px; border-radius: 99px; background: var(--border-strong); position: relative; }}
.range-pin {{ position: absolute; top: -3px; width: 12px; height: 12px; border-radius: 50%; background: var(--ink); border: 2px solid var(--surface); transform: translateX(-50%); box-shadow: 0 1px 3px rgba(0,0,0,.25); }}

/* DCA Price Ladder inside Coin Card */
.zone-list {{ display: flex; flex-direction: column; gap: 5px; }}
.zone-row {{
  display: flex; justify-content: space-between; align-items: center; gap: 6px;
  padding: 6px 9px; border-radius: 9px; background: var(--surface); border: 1px solid var(--border);
  font-size: 13px;
}}
.zone-row.z1 {{ border-left: 3px solid var(--green); }}
.zone-row.z2 {{ border-left: 3px solid var(--blue); }}
.zone-row.zr {{ border-left: 3px solid var(--amber); }}
.zone-row.zk {{ border-left: 3px solid var(--red); }}
.zone-lbl {{ color: var(--ink-2); font-size: 12.5px; }}
.zone-val {{ font-family: var(--mono); font-weight: 700; text-align: right; font-size: 13px; }}

.mini-metrics {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 5px 10px; font-size: 12.5px; color: var(--ink-2); padding-top: 2px; }}
.mini-metrics strong {{ color: var(--ink); font-family: var(--mono); }}

/* News & Catalysts inside Coin Card */
.news-box {{
  background: var(--surface); border: 1px solid var(--border); border-radius: 11px; padding: 9px 10px;
  display: flex; flex-direction: column; gap: 5px;
}}
.news-head {{ display: flex; justify-content: space-between; align-items: center; font-size: 12px; font-weight: 700; color: var(--ink-3); text-transform: uppercase; letter-spacing: 0.06em; }}
.news-item {{ font-size: 13px; line-height: 1.38; display: flex; gap: 6px; align-items: flex-start; }}
.news-item a {{ color: var(--ink); text-decoration: none; }}
.news-item a:hover {{ color: var(--blue); text-decoration: underline; }}
.sdot {{ width: 6px; height: 6px; border-radius: 50%; margin-top: 5px; flex-shrink: 0; }}
.sdot-bull {{ background: var(--green); }} .sdot-bear {{ background: var(--red); }} .sdot-neut {{ background: var(--ink-3); }}

.hold-verdict {{
  margin-top: auto;
  padding: 9px 11px; border-radius: 11px; background: var(--pill-amber-bg);
  border-left: 3px solid var(--pill-amber-bar); font-size: 13px; color: var(--ink); line-height: 1.46;
}}

/* --- NVDA & Stocks Section --- */
.nvda-grid {{ display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: 16px; align-items: start; }}
@media (max-width: 840px) {{ .nvda-grid {{ grid-template-columns: minmax(0, 1fr); }} }}

/* --- Tables --- */
.tbl-wrap {{ width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }}
table.ed {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
table.ed th {{
  text-align: left; font-size: 12px; font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase;
  color: var(--ink-3); padding: 4px 10px 9px; border-bottom: 1px solid var(--border); white-space: nowrap;
}}
table.ed th.r, table.ed td.r {{ text-align: right; }}
table.ed th.c, table.ed td.c {{ text-align: center; }}
table.ed td {{ padding: 9px 10px; vertical-align: middle; border-bottom: 1px solid rgba(34,29,22,.038); }}
table.ed tbody tr:nth-child(even) td {{ background: var(--surface-alt); }}
table.ed tbody tr:last-child td {{ border-bottom: 0; }}
table.ed tbody tr.passed {{ opacity: 0.48; }}
.when-cell {{ font-weight: 650; white-space: nowrap; color: var(--ink); font-size: 13.5px; }}
.scen-cell {{ font-size: 12.5px; line-height: 1.4; min-width: 190px; }}
.scen-tag {{ display: inline-block; font-family: var(--mono); font-size: 12px; font-weight: 750; padding: 1px 5px; border-radius: 5px; margin-right: 4px; }}
.sub-note {{ margin-top: 10px; font-size: 13px; color: var(--ink-3); line-height: 1.5; }}
.two-col {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 16px; }}
@media (max-width: 780px) {{ .two-col {{ grid-template-columns: minmax(0, 1fr); }} }}

/* --- Inline Event Pills --- */
.pills-row {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }}
.epill {{
  display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 9px;
  font-size: 13.5px; color: var(--ink); border-left: 3px solid var(--pill-amber-bar);
  background: var(--pill-amber-bg); box-shadow: 0 1px 4px rgba(34,29,22,.04);
}}
.epill strong {{ font-weight: 700; }} .epill span {{ color: var(--ink-2); }}
.epill-blue {{ background: var(--pill-blue-bg); border-left-color: var(--pill-blue-bar); }}
.epill-green {{ background: var(--pill-green-bg); border-left-color: var(--pill-green-bar); }}
.epill-red {{ background: var(--pill-red-bg); border-left-color: var(--pill-red-bar); }}
.epill-del {{ border: 0; background: transparent; color: var(--ink-3); cursor: pointer; font-size: 13.5px; padding: 0 0 0 4px; }}

/* --- In-Depth BTC Spot ETF --- */
.etf-grid {{ display: grid; grid-template-columns: repeat(6, minmax(0,1fr)); gap: 8px; }}
@media (max-width: 640px) {{ .etf-grid {{ grid-template-columns: repeat(3, minmax(0,1fr)); }} }}
.etf-cell {{ text-align: center; padding: 10px 6px; border-radius: 12px; border: 1px solid transparent; position: relative; }}
.etf-cell:not(:last-child):not(.etf-week)::after {{ content: ""; position: absolute; right: -4px; top: 20%; bottom: 20%; width: 1px; background: var(--border); }}
.etf-cell.etf-week {{ background: var(--surface-alt); border-color: var(--border); }}
.etf-day {{ font-size: 12px; font-weight: 700; letter-spacing: 0.08em; color: var(--ink-3); margin-bottom: 5px; }}
.etf-val {{ font-family: var(--mono); font-size: 17px; font-weight: 750; font-variant-numeric: tabular-nums; }}

.etf-kpi-grid {{ display: grid; grid-template-columns: repeat(6, minmax(0,1fr)); gap: 8px; margin-top: 12px; }}
@media (max-width: 780px) {{ .etf-kpi-grid {{ grid-template-columns: repeat(3, minmax(0,1fr)); }} }}
@media (max-width: 440px) {{ .etf-kpi-grid {{ grid-template-columns: repeat(2, minmax(0,1fr)); }} }}
.kpi-tile {{ background: var(--surface-alt); border: 1px solid var(--border); border-radius: 11px; padding: 9px 10px; }}
.kpi-lbl {{ font-size: 12px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ink-3); }}
.kpi-val {{ font-family: var(--mono); font-size: 14.5px; font-weight: 750; margin-top: 3px; }}

/* --- Pool Scanner --- */
.scanner-bar {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }}
.chain-tabs {{ display: inline-flex; background: var(--surface-alt); border: 1px solid var(--border); border-radius: 11px; padding: 3px; gap: 2px; }}
.chain-tabs button {{ border: 0; background: transparent; color: var(--ink-2); font-family: var(--sans); font-size: 13.5px; font-weight: 650; padding: 6px 12px; border-radius: 8px; cursor: pointer; }}
.chain-tabs button.active {{ background: var(--surface); color: var(--ink); box-shadow: 0 1px 4px rgba(0,0,0,.09); }}
.scanner-filters {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13px; color: var(--ink-2); }}
.scanner-filters select {{ border: 1px solid var(--border); background: var(--surface-alt); color: var(--ink); border-radius: 8px; padding: 5px 8px; font-size: 13px; }}
.chain-callout {{
  background: var(--surface-alt); border: 1px solid var(--border); border-radius: 12px;
  padding: 10px 13px; margin-bottom: 12px; font-size: 13px; color: var(--ink-2);
  display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap;
}}
.pool-name {{ font-weight: 680; color: var(--ink); font-size: 13.5px; }}
.pool-sub {{ font-size: 12px; color: var(--ink-3); display: flex; align-items: center; gap: 5px; margin-top: 2px; flex-wrap: wrap; }}
.tiny-link {{ font-family: var(--mono); font-size: 12px; font-weight: 650; color: var(--blue); text-decoration: none; padding: 2px 6px; border-radius: 6px; background: var(--blue-bg); }}
.tiny-link.audit {{ color: var(--violet); background: var(--violet-bg); }}
.tiny-link:hover {{ text-decoration: underline; }}

/* --- Double-Beta Stress Test --- */
.stress-grid {{ display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 16px; align-items: start; }}
@media (max-width: 820px) {{ .stress-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
.stress-inputs {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 9px; }}
.s-inp {{ display: flex; flex-direction: column; gap: 3px; }}
.s-inp label {{ font-size: 12px; font-weight: 700; color: var(--ink-3); text-transform: uppercase; letter-spacing: 0.05em; }}
.s-inp input {{
  border: 1px solid var(--border); background: var(--surface-alt); color: var(--ink);
  border-radius: 9px; padding: 7px 9px; font-family: var(--mono); font-size: 13.5px; font-weight: 600;
}}
.stress-out {{ background: var(--surface-alt); border: 1px solid var(--border); border-radius: 14px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px; }}
.shock-row {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 10px; }}
.shock-tile {{ background: var(--surface); border: 1px solid var(--border); border-radius: 11px; padding: 10px 12px; }}
.shock-val {{ font-family: var(--mono); font-size: 18px; font-weight: 780; margin-top: 2px; }}

/* --- Terminals Harness Grid --- */
.term-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 11px; }}
@media (max-width: 820px) {{ .term-grid {{ grid-template-columns: repeat(2, minmax(0,1fr)); }} }}
@media (max-width: 480px) {{ .term-grid {{ grid-template-columns: minmax(0, 1fr); }} }}
.term-box {{ background: var(--surface-alt); border: 1px solid var(--border); border-radius: 13px; padding: 12px 13px; display: flex; flex-direction: column; gap: 6px; }}
.term-head {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; }}
.term-title {{ font-size: 13.5px; font-weight: 700; }}
.term-kv {{ display: flex; justify-content: space-between; font-size: 12.5px; color: var(--ink-2); gap: 6px; }}
.term-kv strong {{ color: var(--ink); font-family: var(--mono); }}

html[data-view="card"] .desk-only {{ display: none !important; }}
html[data-view="card"] .sheet {{ max-width: 780px; }}

.footer {{
  max-width: 1240px; width: 100%; margin: 0 auto; padding: 12px 20px 28px;
  display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap;
  font-size: 13px; color: var(--ink-3);
}}
.footer-brand {{ font-weight: 750; letter-spacing: 0.14em; text-transform: uppercase; font-size: 12.5px; color: var(--ink-2); }}
.footer-digest {{ font-size: 13px; color: var(--ink-2); text-align: right; }}

.modal-backdrop {{ position: fixed; inset: 0; background: rgba(20,18,15,.45); display: none; place-items: center; z-index: 90; padding: 16px; backdrop-filter: blur(3px); }}
.modal-backdrop.open {{ display: grid; }}
.modal {{ background: var(--surface); border: 1px solid var(--border); border-radius: 18px; width: 100%; max-width: 520px; max-height: 90vh; overflow-y: auto; padding: 20px 22px; }}
.modal h3 {{ margin: 0 0 14px; font-size: 16px; display: flex; justify-content: space-between; align-items: center; }}
.field {{ display: flex; flex-direction: column; gap: 4px; margin-bottom: 10px; }}
.field label {{ font-size: 12px; font-weight: 650; text-transform: uppercase; letter-spacing: 0.08em; color: var(--ink-3); }}
.field input, .field select, .field textarea {{ border: 1px solid var(--border); background: var(--surface-alt); color: var(--ink); border-radius: 10px; padding: 8px 10px; font-size: 13.5px; font-family: var(--sans); }}
.modal-actions {{ display: flex; justify-content: flex-end; gap: 8px; margin-top: 14px; }}
.del-x {{ border: 0; background: transparent; color: var(--ink-3); cursor: pointer; font-size: 14.5px; padding: 2px 5px; border-radius: 6px; }}
.del-x:hover {{ color: var(--red); background: var(--red-bg); }}
.empty-msg {{ font-size: 13.5px; color: var(--ink-3); padding: 10px 4px; grid-column: 1 / -1; font-weight: 400; line-height: 1.5; }} .empty-msg b {{ color: var(--ink-2); }}
.empty-msg.wait {{ border-radius: 10px; padding: 14px; background: var(--surface-muted); animation: wait 1.6s ease-in-out infinite; }} @keyframes wait {{ 50% {{ opacity: .55; }} }}
@media (prefers-reduced-motion: reduce) {{ .empty-msg.wait {{ animation: none; }} }}
.chart-box:empty, .conclusion-box:empty {{ display: none; }}
{HUB_CSS}
{TERM_CSS}
</style>
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <div class="brand-group">
      <div class="mascot" aria-hidden="true">
        <svg width="28" height="28" viewBox="0 0 32 32" fill="none">
          <circle cx="16" cy="16" r="13" fill="#ECE7DF" stroke="#1B1A18" stroke-width="1.6"/>
          <path d="M9.5 18.5C9.5 13 12.2 9.5 16 9.5C19.8 9.5 22.5 13 22.5 18.5C22.5 22 20 24 16 24C12 24 9.5 22 9.5 18.5Z" fill="#1B1A18"/>
          <ellipse cx="16" cy="19.5" rx="4.2" ry="3.8" fill="#FFFFFF"/>
          <circle cx="14.2" cy="14.3" r="1.2" fill="#FFFFFF"/>
          <circle cx="17.8" cy="14.3" r="1.2" fill="#FFFFFF"/>
          <path d="M14.8 16.4L16 17.5L17.2 16.4" stroke="#E08B1F" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M22 14.5L26 12.5" stroke="#3AB458" stroke-width="2" stroke-linecap="round"/>
        </svg>
      </div>
      <div>
        <div class="title-main"><span class="wm">The <i>Wire</i></span></div>
        <div class="title-sub">
          <span class="live-dot"></span>
          <span id="deskTitle" hidden>Week ahead · Holdings &amp; LP Desk</span>
          <span id="clockLocal">--:-- WIB</span>
          <span>·</span>
          <span id="syncAge">auto-update 6j</span>
        </div>
      </div>
    </div>
    <div class="top-right">
      <span class="week-date" id="weekLabel">–</span>
      <div class="seg" role="tablist">
        <button id="btnViewTabs" class="active" onclick="setView('tabs')">Per Tab</button>
        <button id="btnViewFull" onclick="setView('full')">Full Desk</button>
        <button id="btnViewCard" onclick="setView('card')">Week Card</button>
      </div>
      <a class="btn btn-primary" id="btnLpPulse" href="/lp-pulse" style="text-decoration:none;">⚡ LP Pulse</a>
      <button class="btn hub" id="find" title="Cari perintah ( / )">Cari <span class="muted">/</span></button>
      <button class="btn" id="btnCopyDig" onclick="copyDigest()" title="Copy 6H Digest">📋 Copy</button>
      <button class="btn" id="btnAddCat" onclick="openModal('catModal')">+ Catalyst</button>
      <button class="btn" id="btnRefresh" onclick="triggerRefresh()"><span id="refreshIcon">↻</span> Refresh</button>
      <button class="btn" id="btnSettings" onclick="openModal('settingsModal')" title="Settings &amp; Telegram">⚙</button>
      <button class="btn" id="btnTheme" onclick="toggleTheme()" title="Paper / Night">☾</button>
    </div>
  </div>
</header>

<div class="nav-bar" id="navBar"><nav class="nav-strip" id="navStrip" aria-label="Bagian">{TAB_LINKS}</nav></div>

<main class="sheet">
<section class="tab in-card" id="t-hari-ini" aria-label="hari-ini">
  {TODAY_TOP}
  <!-- Active Guardrail Alerts Ribbon -->
  <section class="alert-ribbon" id="alertRibbon"></section>
<div class="grid-2" id="execGrid">
  <!-- 1. Executive Conclusion & Playbook -->
  <section class="card exec-card" id="sec-playbook">
    <div class="card-head">
      <div class="card-kicker"><span class="dot dot-green"></span> KESIMPULAN &amp; PLAYBOOK HARI INI</div>
      <div class="card-meta" id="execMeta"></div>
    </div>
    <div class="exec-headline" id="execHeadline">Menyusun analisa lintas makro, 4 aset hold (BTC · HYPE · SOL · NVDA), IHSG Watch, dan 3 chain LP…</div>
    <div class="playbook-grid" id="playbookGrid"></div>
  <!-- 4. Inline Event Pills -->
  <section class="pills-row" id="pillsRow"></section>
  </section>
  {DRIVERS_CARD}
</div>
  {TODAY_REST}
</section>
<section class="tab hub" id="t-terminal" aria-label="Terminal">{TERM_TAB}</section>
<section class="tab in-card" id="t-aset" aria-label="aset">
  <!-- 2. Holdings Chart-First Deep Dive (BTC · HYPE · SOL) — No Rp Budgets -->
  <section class="card desk-only" id="sec-holdings">
    <div class="card-head">
      <div class="card-kicker"><span class="dot dot-brown"></span> HOLDINGS CHART &amp; ZONA DCA · BTC · HYPE · SOL</div>
      <div class="card-meta">
        <span id="stablesMeta"></span>
        <a class="btn" href="/dashboard" target="_blank" rel="noopener">Chart Workstation →</a>
      </div>
    </div>
    <div class="holdings-grid" id="holdingsGrid"></div>
  </section>
  <!-- 3. NVDA Holding Spotlight & Mega-Cap Earnings / Catalysts -->
  <section class="card" id="sec-stocks">
    <div class="card-head">
      <div class="card-kicker"><span class="dot dot-green"></span> STOCKS · NVDA HOLDING SPOTLIGHT &amp; MEGA-CAP EARNINGS</div>
      <div class="card-meta" id="earnMeta">NYSE / NASDAQ</div>
    </div>
    <div class="nvda-grid">
      <div id="nvdaSpotlight"></div>
      <div style="display:flex;flex-direction:column;gap:14px;">
        <div>
          <div class="card-kicker" style="margin-bottom:8px;font-size:12px;"><span class="dot dot-green"></span> EARNINGS MINGGU INI &amp; RH PROXIES</div>
          <div class="tbl-wrap" id="earningsBody"></div>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
            <div class="card-kicker" style="font-size:12px;"><span class="dot dot-amber"></span> CATALYSTS &amp; WATCHLIST</div>
            <button class="btn" style="padding:3px 8px;font-size:12px;" onclick="openModal('catModal')">+ Tambah</button>
          </div>
          <div class="tbl-wrap" id="catalystsBody"></div>
        </div>
        <div class="hub" id="perps"></div>
      </div>
    </div>
  </section>
  <section class="card desk-only" id="sec-bottom">
    <div class="card-head"><div class="card-kicker"><span class="dot dot-green"></span> BOTTOM OUTLIER DCA</div><div class="card-meta" id="bottomMeta"></div></div>
    <div class="etf-kpi-grid" id="bottomGrid" style="margin-top:0;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));"></div>
  </section>
  {ASSET_EXTRA}
</section>
<section class="tab" id="t-ihsg" aria-label="ihsg">
  <!-- 3B. IHSG Exit & Re-Entry Watch (Asing, MSCI, Politik, Big-Cap IDX) -->
  <section class="card desk-only" id="sec-ihsg">
    <div class="card-head">
      <div class="card-kicker"><span class="dot dot-red"></span> IHSG EXIT &amp; RE-ENTRY WATCH · ARUS ASING · MSCI · POLITIK · BIG-CAP IDX</div>
      <div class="card-meta" id="ihsgMeta">IDX · EIDO · USD/IDR</div>
    </div>
    <div class="ihsg-kpi-grid" id="ihsgKpis"></div>
    <div class="ihsg-check-grid" id="ihsgChecks"></div>
    <div class="chart-box" id="ihsgLevelMap" style="margin-bottom:12px;"></div>
    <div class="tbl-wrap" id="ihsgBigCaps"></div>
    <div class="ihsg-news-grid" id="ihsgNewsGrid"></div>
    <div class="conclusion-box" id="ihsgConclusion"></div>
  </section>
</section>
<section class="tab in-card" id="t-makro" aria-label="makro">
  <!-- 5. Forex Factory USD Red + Above vs Below Crypto Scenarios -->
  <section class="card" id="sec-macro">
    <div class="card-head">
      <div class="card-kicker"><span class="dot dot-red"></span> FOREX FACTORY · USD RED &amp; SKENARIO DAMPAK KE CRYPTO</div>
      <div class="card-meta">
        <span id="macroTzMeta">WIB</span>
        <label style="cursor:pointer;display:inline-flex;align-items:center;gap:4px;">
          <input type="checkbox" id="chkMedMacro" onchange="renderMacro()"> + Medium
        </label>
      </div>
    </div>
    <div class="tbl-wrap" id="macroBody"></div>
    <div class="conclusion-box" id="macroConclusion"></div>
  </section>
  <!-- 6. In-Depth BTC Spot ETF -->
  <section class="card" id="sec-etf">
    <div class="card-head">
      <div class="card-kicker"><span class="dot dot-amber"></span> <span id="etfTitle">BTC SPOT ETF · IN-DEPTH FLOW ANALYSIS · US$M</span></div>
      <div class="card-meta" id="etfMeta"></div>
    </div>
    <div class="etf-grid" id="etfGrid"></div>
    <div class="desk-only" style="margin-top:14px;">
      <div class="chart-box" id="etfBarChart"></div>
      <div class="etf-kpi-grid" id="etfKpis"></div>
    </div>
    <div class="conclusion-box" id="etfConclusion"></div>
  </section>
  {MACRO_EXTRA}
</section>
<section class="tab in-card" id="t-lp" aria-label="lp">
  {LP_CALL}
  <!-- 7b. Venue Safety & Bank-Run Monitor (HyperLend USDC · Kamino SOL/BTC Market · Bybit) -->
  <section class="card" id="sec-venue-safety">
    <div class="card-head">
      <div class="card-kicker"><span class="dot dot-green" id="vsDot"></span> 🛡 VENUE SAFETY &amp; BANK-RUN MONITOR · HYPERLEND · KAMINO SOL/BTC · BYBIT</div>
      <div class="card-meta">
        <span id="vsUsdcPeg">USDC Peg: –</span>
        <span class="badge b-neutral" id="vsOverallBadge">CHECKING</span>
      </div>
    </div>
    <div class="term-grid" id="venueSafetyGrid" style="grid-template-columns:repeat(auto-fit,minmax(290px,1fr));"></div>
  </section>
  <!-- 7. 3-Chain LP Pulse + Pool Scanner with Fault-LP Hook -->
  <section class="card desk-only" id="sec-lp">
    <div class="card-head">
      <div class="card-kicker"><span class="dot dot-violet"></span> 3-CHAIN LP PULSE &amp; LIVE POOL SCANNER (RH · ELYSIUM · SOLANA)</div>
      <div class="card-meta">DefiLlama + GeckoTerminal + Meteora LOTO 28 Nov (0 RPC berbayar)</div>
    </div>
    <div class="tbl-wrap" id="chainsBody"></div>
    <div class="conclusion-box" id="chainsConclusion" style="margin-bottom:16px;"></div>

    <div class="scanner-bar">
      <div class="chain-tabs" role="tablist">
        <button id="tab-solana" class="active" onclick="setChainTab('solana')">Solana DLMM</button>
        <button id="tab-elysium" onclick="setChainTab('elysium')">Elysium</button>
        <button id="tab-rh" onclick="setChainTab('rh')">RH Chain</button>
      </div>
      <div class="scanner-filters">
        <label>Sort:
          <select id="poolSort" onchange="renderPools()">
            <option value="default">Default (PICK / Blend)</option>
            <option value="fee1h">Fee/$1k 1H</option>
            <option value="fee24h">Fee/$1k 24H</option>
            <option value="pace">Pace (1H vs 24H)</option>
            <option value="tvl">TVL</option>
          </select>
        </label>
        <label style="cursor:pointer;display:inline-flex;align-items:center;gap:4px;">
          <input type="checkbox" id="chkCleanOnly" onchange="renderPools()"> Clean / PICK only
        </label>
      </div>
    </div>
    <div class="chain-callout" id="chainCallout"></div>
    <div id="dlmmPortfolioBox"></div>
    <div class="tbl-wrap" id="poolsBody"></div>
  </section>
  <!-- 8b. Terminal Mac mini -->
  <section class="card desk-only" id="sec-terminals">
    <div class="card-head">
      <div class="card-kicker"><span class="dot dot-blue"></span> TERMINAL HARNESS · MAC MINI</div>
      <div class="card-meta"><span id="termMeta"></span><button class="btn" id="btnTestTg" onclick="testTelegram()">✈ Test Telegram Digest</button></div>
    </div>
    <div class="term-grid" id="termGrid"></div>
    <div class="conclusion-box" id="termConclusion"></div>
  </section>
  {LP_EXTRA}
</section>
<section class="tab hub" id="t-berita" aria-label="Berita">{NEWS_TAB}</section>
<section class="tab" id="t-tools" aria-label="tools">
  <!-- 8. Harness #2 (Double-Beta Stress Test) + Cross-Terminal Ops & Telegram -->
  <section class="card desk-only" id="sec-harness">
    <div class="card-head">
      <div class="card-kicker"><span class="dot dot-blue"></span> DOUBLE-BETA STRESS TEST</div>
      <div class="card-meta">
        <span>beta 60 hari live</span>
      </div>
    </div>

    <div class="stress-grid" style="">
      <div>
        <div class="muted" style="font-size:13px;margin-bottom:8px;">
          Masukkan estimasi nilai posisi dalam USD (tersimpan lokal di browser) untuk menghitung <strong>Beta Efektif &amp; Risiko Double-Beta</strong> (Spot + LP + IHSG) pakai 60H realized beta live:
          <span class="mono" id="betaStrip"></span>
        </div>
        <button type="button" class="btn hub" style="margin-bottom:10px" onclick="Term.toStress()">Isi spot dari PORT</button>
        <button type="button" class="btn hub" style="margin-bottom:10px" data-go="SIM">Simulasi pakai posisi asli (SIM)</button>
        <div class="stress-inputs">
          <div class="s-inp"><label for="stBtc">Spot BTC ($)</label><input type="number" id="stBtc" value="30000" step="1000" oninput="calcStress()"></div>
          <div class="s-inp"><label for="stHype">Spot HYPE ($)</label><input type="number" id="stHype" value="10000" step="500" oninput="calcStress()"></div>
          <div class="s-inp"><label for="stSol">Spot SOL ($)</label><input type="number" id="stSol" value="10000" step="500" oninput="calcStress()"></div>
          <div class="s-inp"><label for="stNvda">Spot NVDA ($)</label><input type="number" id="stNvda" value="10000" step="500" oninput="calcStress()"></div>
          <div class="s-inp"><label for="stIhsg">IHSG Equity ($)</label><input type="number" id="stIhsg" value="0" step="500" oninput="calcStress()"></div>
          <div class="s-inp"><label for="stLpStable">LP Stable-Only (USDG/USDC $)</label><input type="number" id="stLpStable" value="4000" step="500" oninput="calcStress()"></div>
          <div class="s-inp"><label for="stLpEth">LP RH ETH-Pair ($)</label><input type="number" id="stLpEth" value="2000" step="500" oninput="calcStress()"></div>
          <div class="s-inp"><label for="stLpHype">LP Elysium HYPE-Pair ($)</label><input type="number" id="stLpHype" value="2000" step="500" oninput="calcStress()"></div>
          <div class="s-inp"><label for="stLpSol">LP Solana SOL-Only DLMM ($)</label><input type="number" id="stLpSol" value="4000" step="500" oninput="calcStress()"></div>
          <div class="s-inp" style="grid-column:1/-1;"><label for="stShock">Kalau BTC turun: <span id="shockLbl">35%</span></label><input type="range" id="stShock" min="5" max="60" step="5" value="35" oninput="calcStress()"></div>
        </div>
      </div>
      <div class="stress-out" id="stressOut"></div>
    </div>
  </section>
  {TOOLS_EXTRA}
</section>
<section class="tab hub" id="t-sistem" aria-label="Sistem">{SYSTEM_TAB}</section>
</main>

<footer class="footer">
  <div class="footer-brand" id="footerBrand">BOJJIFOMO</div>
  <div class="footer-digest" id="footerDigest">–</div>
</footer>

<!-- Add Catalyst Modal -->
<div class="modal-backdrop" id="catModal" onclick="if(event.target===this)closeModal('catModal')">
  <div class="modal">
    <h3><span>Tambah Catalyst / Pill</span><button class="del-x" onclick="closeModal('catModal')">✕</button></h3>
    <div class="field"><label>Tipe</label>
      <select id="catKind"><option value="catalyst">Baris Catalysts &amp; Watchlist</option><option value="pill">Pill Ringkas</option></select>
    </div>
    <div class="field"><label>Waktu (mis. Fri 11 · 22:00 WIB)</label><input id="catWhen" placeholder="Fri 11 · 22:00 WIB"></div>
    <div class="field"><label>Judul Event</label><input id="catTitle" placeholder="Unlock / Insentif Elysium / Earnings"></div>
    <div class="field"><label>Catatan singkat (opsional)</label><input id="catDetail" placeholder="Dampak ke spot &amp; range LP"></div>
    <div class="field"><label>Warna</label>
      <select id="catColor"><option value="amber">Amber</option><option value="blue">Biru</option><option value="green">Hijau</option><option value="red">Merah</option></select>
    </div>
    <div class="modal-actions">
      <button class="btn" onclick="closeModal('catModal')">Batal</button>
      <button class="btn btn-primary" onclick="submitCatalyst()">Simpan</button>
    </div>
  </div>
</div>

<!-- Settings Modal -->
<div class="modal-backdrop" id="settingsModal" onclick="if(event.target===this)closeModal('settingsModal')">
  <div class="modal">
    <h3><span>Pengaturan Desk, Telegram &amp; Mac mini</span><button class="del-x" onclick="closeModal('settingsModal')">✕</button></h3>
    <div class="field"><label>Judul Header &amp; Brand</label>
      <div style="display:grid;grid-template-columns:2fr 1fr;gap:8px;">
        <input id="setTitle" placeholder="Week ahead · Holdings &amp; LP Desk">
        <input id="setBrand" placeholder="BOJJIFOMO">
      </div>
    </div>
    <div class="field"><label>Telegram Morning / 6H Alert (opsional)</label>
      <input id="setTgToken" type="password" placeholder="TG Bot Token (biarkan kosong jika tidak ubah)">
      <input id="setTgChat" placeholder="TG Chat ID" style="margin-top:5px;">
    </div>
    <div class="field"><label>Fault-LP-Detector URL (untuk tombol Audit CA di pool RH/Elysium)</label>
      <input id="setFaultUrl" placeholder="http://localhost:8505">
    </div>
    <div class="field"><label>Solana Wallet (Meteora Open Positions, 0 Helius RPC)</label><input id="setDlmmWallet" placeholder="Public Solana address…"></div>
    <div class="field"><label>EVM LP Wallet 0x… (untuk RH &amp; Elysium wallets.db, 0 RPC)</label><input id="setEvmWallet" placeholder="0x…"></div>
    <div class="field"><label>Watchlist Earnings (EXCHANGE:SYMBOL, pisah koma)</label><textarea id="setTickers" rows="2"></textarea></div>
    <div class="field"><label>Override Path Lokal Mac mini (opsional — auto-detect)</label>
      <input id="setLpTermDir" placeholder="~/Projects/src/LP-Terminal/data (Unified 3-Chain)">
      <input id="setLpInfra" placeholder="Biaya infra RPC+listrik/bln USD (mis. 60)" style="margin-top:5px;">
      <input id="setRhDb" placeholder="~/Projects/src/Capstone1/rh_wallet_finder/data/wallets.db" style="margin-top:5px;">
      <input id="setRhTerm" placeholder="~/Projects/src/Capstone1/rh_terminal/data" style="margin-top:5px;">
      <input id="setElyDb" placeholder="~/Projects/src/elysium-wallet-finder/data/wallets.db" style="margin-top:5px;">
      <input id="setElyTerm" placeholder="~/Projects/src/Capstone1/elysium_terminal/data" style="margin-top:5px;">
      <input id="setDlmmDir" placeholder="~/Projects/src/dlmm-flip-terminal/dlmm_terminal/data" style="margin-top:5px;">
      <input id="setFundDb" placeholder="~/Projects/fund/fund.db" style="margin-top:5px;">
    </div>
    <div class="modal-actions">
      <button class="btn" onclick="closeModal('settingsModal')">Batal</button>
      <button class="btn btn-primary" onclick="submitSettings()">Simpan &amp; Refresh</button>
    </div>
  </div>
</div>

{OVERLAYS}
<script>
{CHART_JS}
const STATIC_MODE = {static_flag};
let DATA = {boot_json};
let DESK_ERR = '';
let CHAIN_TAB = localStorage.getItem('desk_chain_tab') || 'solana';

function esc(s) {{ return String(s ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c])); }}
/* Semua request pakai batas waktu. Tanpa ini satu jawaban yang nyangkut ngabisin jatah koneksi browser dan seluruh halaman ikut beku. */
function grab(url, opt = {{}}, ms = 20000) {{ return fetch(url, {{cache: 'no-store', signal: AbortSignal.timeout(ms), ...opt}}); }}
/* Kartu tanpa data bilang kenapa: masih disiapkan, sumbernya gagal, atau memang kosong. */
function lack(label, sec, empty) {{
  if (!DATA.generated_at) return `<div class="empty-msg wait">${{DESK_ERR ? esc(label) + ' belum bisa disiapkan. Dicoba lagi otomatis.' : 'Menyiapkan ' + esc(label) + '…'}}</div>`;
  const s = DATA.sections?.[sec], e = s?.error || '';
  if (e.startsWith('Belum lengkap')) return `<div class="empty-msg"><b>${{esc(label)}} belum kebaca.</b> Dicoba lagi otomatis.</div>`;
  if (e || (s && !s.updated_at)) return `<div class="empty-msg"><b>${{esc(label)}} belum kebaca.</b> ${{esc(!e || /Timeout|batas waktu/i.test(e) ? 'Sumbernya belum menjawab' : /HTTP Error (\\d+)/.test(e) ? 'Ditolak sumbernya (' + e.match(/HTTP Error (\\d+)/)[1] + ')' : 'Sumbernya error (' + e.split(':')[0] + ')')}}, dicoba lagi otomatis.</div>`;
  return `<div class="empty-msg">${{empty ? esc(empty) : esc(label) + ' lagi kosong dari sumbernya.'}}</div>`;
}}
function fmtUsd(v, dec=0) {{
  if (v == null || isNaN(v)) return '–';
  const n = Number(v), a = Math.abs(n);
  if (a >= 1e9) return '$' + (n/1e9).toFixed(2) + 'B';
  if (a >= 1e6) return '$' + (n/1e6).toFixed(2) + 'M';
  if (a >= 1e3) return '$' + (n/1e3).toFixed(1) + 'K';
  return '$' + n.toFixed(dec);
}}
function fmtPx(v) {{
  if (v == null || isNaN(v) || Number(v) === 0) return '–';
  const n = Number(v);
  if (n >= 1000) return '$' + Math.round(n).toLocaleString('en-US');
  if (n >= 10) return '$' + n.toFixed(2);
  return '$' + n.toFixed(4);
}}
/* Link localhost cuma jalan di Mac mini. Kalau dibuka dari laptop atau HP, arahkan ke mesin yang sama dengan halaman ini. */
function reach(u) {{ return String(u || '').replace(/^(https?:\\/\\/)(localhost|127\\.0\\.0\\.1)(?=[:\\/]|$)/, (_, a) => a + location.hostname); }}
function fmtPct(v) {{ if (v == null || isNaN(v)) return '–'; const n = Number(v); return (n > 0 ? '+' : '') + n.toFixed(1) + '%'; }}
function clsSign(v) {{ return (v == null || isNaN(v) || Number(v) === 0) ? '' : (Number(v) > 0 ? 'pos' : 'neg'); }}
function toneBadge(t) {{ return t==='green'?'b-green':t==='red'?'b-red':t==='amber'?'b-amber':t==='blue'?'b-blue':t==='violet'?'b-violet':'b-neutral'; }}

function setView(mode) {{
  document.documentElement.setAttribute('data-view', mode);
  localStorage.setItem('desk_view2', mode);
  for (const [id, m] of [['btnViewTabs', 'tabs'], ['btnViewFull', 'full'], ['btnViewCard', 'card']])
    document.getElementById(id).classList.toggle('active', mode === m);
  document.getElementById('navBar').style.display = mode === 'card' ? 'none' : '';
  if (mode === 'full' && !STATIC_MODE) Term.open();
  if (mode !== 'tabs') markTab(null);
  else route(false);
}}
function markTab(key) {{
  document.querySelectorAll('[data-tab]').forEach(a => {{
    const on = a.dataset.tab === key;
    document.getElementById('t-' + a.dataset.tab).classList.toggle('on', on);
    if (on) {{ a.setAttribute('aria-current', 'page'); const s = document.getElementById('navStrip'); s.scrollLeft = a.offsetLeft - s.clientWidth / 2 + a.offsetWidth / 2; }}
    else a.removeAttribute('aria-current');
  }});
}}
/* #lp membuka tab, #sec-etf membuka tab yang memuat kartu itu. Mode Full Desk tinggal scroll. */
function route(scroll = true) {{
  let want = decodeURIComponent(location.hash.slice(1)), code = [];
  if (want.startsWith('go/')) {{ code = want.split('/').slice(1); want = 'terminal'; }}
  const full = document.documentElement.getAttribute('data-view') !== 'tabs';
  let tab = document.querySelector('.tab[id="' + CSS.escape('t-' + want) + '"]'), card = null;
  if (!tab && want) {{ card = document.getElementById(want); tab = card?.closest('.tab'); }}
  tab = tab || document.getElementById('t-hari-ini');
  const key = tab.id.slice(2);
  if (!full) markTab(key);
  if (key === 'terminal' || code.length) Term.open(code[0], code[1]);
  if (key === 'sistem' || full) if (!STATIC_MODE) Hub.system();
  if (!scroll) return;
  if (card || full) (card || tab).scrollIntoView({{block: 'start', behavior: 'instant'}});
  else window.scrollTo({{top: Math.min(window.scrollY, document.getElementById('navBar').offsetTop), behavior: 'instant'}});
}}
function goTab(key, cardId) {{
  if (document.documentElement.getAttribute('data-view') === 'card') setView('tabs');
  const h = '#' + (cardId || key);
  if (location.hash === h) route(); else location.hash = h;
}}
function toggleTheme() {{
  const cur = document.documentElement.getAttribute('data-theme') || 'paper';
  const nxt = cur === 'paper' ? 'night' : 'paper';
  document.documentElement.setAttribute('data-theme', nxt);
  localStorage.setItem('desk_theme', nxt);
  document.getElementById('btnTheme').textContent = nxt === 'paper' ? '☾' : '☀';
}}
function setChainTab(tab) {{
  CHAIN_TAB = tab;
  localStorage.setItem('desk_chain_tab', tab);
  for (const k of ['solana', 'elysium', 'rh']) {{
    const el = document.getElementById('tab-' + k);
    if (el) el.classList.toggle('active', k === tab);
  }}
  renderPools();
}}
function openModal(id) {{
  if (STATIC_MODE && id !== 'catModal') {{ alert('Mode static preview. Jalankan `python3 -m cryptomonitor serve` di Mac mini.'); return; }}
  if (id === 'settingsModal' && DATA.settings) {{
    const s = DATA.settings;
    document.getElementById('setTitle').value = s.desk_title || '';
    document.getElementById('setBrand').value = s.desk_brand || '';
    document.getElementById('setTgToken').value = '';
    document.getElementById('setTgChat').value = s.tg_chat_id || '';
    document.getElementById('setFaultUrl').value = s.fault_lp_url || 'http://localhost:8505';
    document.getElementById('setDlmmWallet').value = s.dlmm_wallet || '';
    document.getElementById('setEvmWallet').value = s.evm_lp_wallet || '';
    document.getElementById('setTickers').value = s.earnings_tickers || '';
    document.getElementById('setLpTermDir').value = s.lp_terminal_dir || '';
    document.getElementById('setLpInfra').value = s.lp_monthly_infra_usd || '';
    document.getElementById('setRhDb').value = s.rh_wallet_db || '';
    document.getElementById('setRhTerm').value = s.rh_terminal_dir || '';
    document.getElementById('setElyDb').value = s.elysium_wallet_db || '';
    document.getElementById('setElyTerm').value = s.elysium_terminal_dir || '';
    document.getElementById('setDlmmDir').value = s.dlmm_data_dir || '';
    document.getElementById('setFundDb').value = s.fund_db || '';
  }}
  document.getElementById(id).classList.add('open');
}}
function closeModal(id) {{ document.getElementById(id).classList.remove('open'); }}

/* Riwayat harian dari /api/wire. Kosong di mode static, jadi level map 52W yang dipakai. */
function wireSeries(sym) {{
  const rows = STATIC_MODE ? [] : Hub.series(sym);
  return {{v: rows.map(p => p.v), l: rows.map(p => p.l)}};
}}

/* --- Crisp 90-Day SVG Price Chart with Shaded DCA Zones (+ 52W/MA Level Map fallback) --- */
function buildPriceSvg(series, z1, z2, sma20, riskPrice, meta, dates) {{
  if (!series || series.length < 5) {{
    if (!meta || !meta.price) {{
      return '<div class="muted" style="font-size:12px;padding:18px;text-align:center;">Chart 90H belum tersedia</div>';
    }}
    const W = 280, H = 88, padX = 10;
    const pts = [meta.price, meta.low_52w, meta.high_52w, sma20, meta.sma50, meta.sma200, z1?.low, z1?.high, z2?.low, z2?.high, riskPrice].filter(v => v && v > 0);
    const minV = Math.min(...pts) * 0.96, maxV = Math.max(...pts) * 1.04;
    const span = Math.max(1e-9, maxV - minV);
    const xOf = v => padX + ((v - minV) / span) * (W - padX * 2);
    let zones = '';
    if (z2?.low && z2?.high) {{
      const x1 = xOf(z2.low), x2 = xOf(z2.high);
      zones += `<rect x="${{x1.toFixed(1)}}" y="22" width="${{Math.max(4, x2 - x1).toFixed(1)}}" height="32" rx="3" fill="rgba(35,91,196,0.20)" stroke="rgba(35,91,196,0.55)" stroke-width="1"/>`;
    }}
    if (z1?.low && z1?.high) {{
      const x1 = xOf(z1.low), x2 = xOf(z1.high);
      zones += `<rect x="${{x1.toFixed(1)}}" y="22" width="${{Math.max(4, x2 - x1).toFixed(1)}}" height="32" rx="3" fill="rgba(27,135,68,0.22)" stroke="rgba(27,135,68,0.6)" stroke-width="1"/>`;
    }}
    const markers = [
      [meta.sma200, '#6B5CE7', '200D'],
      [meta.sma50, '#235BC4', '50D'],
      [sma20, '#BD7210', '20D'],
    ].filter(m => m[0] && m[0] > 0).map(([val, col, lbl], idx) => {{
      const mx = xOf(val).toFixed(1);
      const ly = idx % 2 === 0 ? 15 : 72;
      return `<line x1="${{mx}}" y1="20" x2="${{mx}}" y2="56" stroke="${{col}}" stroke-width="1.3" stroke-dasharray="2,2"/><text x="${{mx}}" y="${{ly}}" text-anchor="middle" font-size="8.5" font-family="ui-monospace,monospace" fill="${{col}}">${{lbl}}</text>`;
    }}).join('');
    const px = xOf(meta.price).toFixed(1);
    const fVal = v => meta.symbol === 'COMPOSITE' ? fmtIdr(v) : fmtPx(v);
    return `
      <div class="chart-legend">
        <span><span class="lg-dot" style="background:rgba(27,135,68,0.5)"></span>Z1 <span class="lg-dot" style="background:rgba(35,91,196,0.5);margin-left:5px;"></span>Z2 <span class="lg-dot" style="background:#BD7210;margin-left:5px;"></span>SMA20/50/200</span>
        <span>52W: ${{fVal(meta.low_52w)}}–${{fVal(meta.high_52w)}}</span>
      </div>
      <svg viewBox="0 0 ${{W}} ${{H}}" width="100%" height="88" style="display:block;overflow:visible;">
        <rect x="${{padX}}" y="34" width="${{W - padX * 2}}" height="8" rx="4" fill="var(--surface-muted)" stroke="var(--border-strong)" stroke-width="0.8"/>
        ${{zones}}
        ${{markers}}
        <line x1="${{px}}" y1="18" x2="${{px}}" y2="58" stroke="var(--ink)" stroke-width="2"/>
        <circle cx="${{px}}" cy="38" r="4.5" fill="var(--rule)" stroke="var(--surface)" stroke-width="1.5"/>
        <text x="${{padX}}" y="84" font-size="8.5" font-family="ui-monospace,monospace" fill="var(--ink-3)">${{fVal(meta.low_52w || minV)}}</text>
        <text x="${{W - padX}}" y="84" text-anchor="end" font-size="8.5" font-family="ui-monospace,monospace" fill="var(--ink-3)">${{fVal(meta.high_52w || maxV)}}</text>
      </svg>`;
  }}
  const f = meta?.symbol === 'COMPOSITE' ? fmtIdr : fmtPx, id = 'px-' + (meta?.symbol || series[0]);
  const lo = Math.min(...series), hi = Math.max(...series);
  return `
    <div class="chart-legend">
      <span><span class="lg-dot" style="background:var(--green)"></span>Zona 1 <span class="lg-dot" style="background:var(--blue);margin-left:5px;"></span>Zona 2 <span class="lg-dot" style="background:var(--amber);margin-left:5px;"></span>20DMA${{riskPrice ? ' <span class="lg-dot" style="background:var(--red);margin-left:5px;"></span>Risiko' : ''}}</span>
      ${{['NVDA', 'COMPOSITE'].includes(meta?.symbol) ? `<span>90H: ${{f(lo)}}–${{f(hi)}}</span>` : ''}}
    </div>` + lineChart(id, series.map((v, i) => ({{v, l: dates?.[i] || ''}})), {{
      h: meta?.symbol === 'COMPOSITE' ? 210 : 172, fmt: f, label: (meta?.symbol || '') + ' 90 hari',
      zones: [{{...z1, c: 'z1'}}, {{...z2, c: 'z2'}}], lines: [{{v: sma20, c: 'ma'}}, {{v: riskPrice, c: 'rk'}}],
    }});
}}

/* --- 30-Day BTC Spot ETF Flow Bar Chart (SVG) --- */
function buildEtfBarSvg(history) {{
  if (!history || !history.length) return '';
  return `
    <div class="chart-legend">
      <span><strong>Arus Harian 1 Bulan Terakhir (${{history.length}} hari bursa)</strong> · US$ juta</span>
      <span>Peak +${{Math.max(...history.map(d=>d.flow_m||0)).toFixed(0)}}M / Min ${{Math.min(...history.map(d=>d.flow_m||0)).toFixed(0)}}M</span>
    </div>` + barChart('etf', history.map(d => ({{v: d.flow_m, l: d.label}})), {{h: 170, fmt: v => (v > 0 ? '+' : '') + v + 'M', label: 'Arus harian ETF BTC'}});
}}

function updateClock() {{
  const tzOff = (DATA && DATA.tz_offset_hours != null) ? DATA.tz_offset_hours : 7;
  const tzLbl = (DATA && DATA.tz_label) || 'WIB';
  const now = new Date();
  const loc = new Date(now.getTime() + now.getTimezoneOffset()*60000 + tzOff*3600000);
  const days = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
  const p = x => String(x).padStart(2, '0');
  document.getElementById('clockLocal').textContent = `${{days[loc.getDay()]}} ${{p(loc.getHours())}}:${{p(loc.getMinutes())}} ${{tzLbl}}`;
  if (DATA?.generated_at) {{
    const ageMin = Math.max(0, Math.floor((Date.now()/1000 - DATA.generated_at)/60));
    const hrs = DATA.refresh_hours || 6;
    const remMin = DATA.next_refresh_at ? Math.max(0, Math.floor((DATA.next_refresh_at - Date.now()/1000)/60)) : hrs * 60;
    const remTxt = remMin >= 60 ? `${{(remMin/60).toFixed(1)}}j` : `${{remMin}}m`;
    const syncEl = document.getElementById('syncAge');
    syncEl.title = `Auto-sync tiap ${{hrs}} jam, berikutnya ~${{remTxt}}`;
    syncEl.textContent = STATIC_MODE
      ? `snapshot · ${{DATA.generated_local || ''}}`
      : `sync ${{ageMin}}m lalu`;
  }}
}}

function renderAlerts() {{
  const alerts = DATA.alerts || [];
  const el = document.getElementById('alertRibbon');
  if (!alerts.length) {{ el.classList.remove('show'); return; }}
  el.classList.add('show');
  if (!STATIC_MODE && document.getElementById('actionsCard').hidden === false) el.style.display = 'none';
  el.innerHTML = alerts.map(a => `
    <div class="alert-row">
      <span class="badge ${{a.severity==='CRITICAL'?'b-red':(a.severity==='WARNING'?'b-amber':'b-blue')}}">${{esc(a.severity)}}</span>
      <strong>${{esc(a.title)}}</strong>
      <span class="muted">— ${{esc(a.body)}}</span>
    </div>`).join('');
}}

function renderExecutive() {{
  const ex = DATA.conclusions?.executive;
  const reg = DATA.sections?.regime?.data;
  const parts = [];
  if (ex) parts.push(`<span class="badge ${{toneBadge(ex.tone)}}">${{esc(ex.posture)}}</span>`);
  if (reg?.fear_greed) parts.push(`<span>F&amp;G <strong class="${{reg.fear_greed.value<=25?'neg':(reg.fear_greed.value>=75?'pos':'')}}">${{reg.fear_greed.value}}</strong> (${{esc(reg.fear_greed.label)}})</span>`);
  if (reg?.usdidr) parts.push(`<span>USD/IDR <strong>Rp ${{Number(reg.usdidr).toLocaleString('id-ID')}}</strong></span>`);
  if (DATA.us_session) parts.push(`<span class="badge ${{DATA.us_session.risk==='ok'?'b-green':'b-amber'}}">US: ${{esc(DATA.us_session.state)}}</span>`);
  document.getElementById('execMeta').innerHTML = parts.join('');
  if (ex) document.getElementById('execHeadline').textContent = ex.headline || '–';
  else document.getElementById('execHeadline').innerHTML = lack('Kesimpulan', 'holdings_deep', 'Kesimpulan belum bisa dihitung.');
  document.getElementById('playbookGrid').innerHTML = (ex?.playbook || []).map(b => `
    <div class="play-item"><div class="play-label">${{esc(b.label)}}</div><div class="play-text">${{esc(b.text)}}</div></div>`).join('');
}}

function renderNewsBlock(news, catalysts) {{
  const items = news?.items || [];
  const sentBadge = `<span class="badge ${{toneBadge(news?.sentiment_tone)}}">${{esc(news?.sentiment_label || 'NEUTRAL')}}</span>`;
  const listHtml = items.length
    ? items.map(n => `
      <div class="news-item">
        <span class="sdot ${{n.sentiment==='bullish'?'sdot-bull':(n.sentiment==='bearish'?'sdot-bear':'sdot-neut')}}"></span>
        <div>
          <a href="${{esc(n.url)}}" target="_blank" rel="noopener">${{esc(n.title)}}</a>
          <span class="muted mono" style="font-size:12px;"> · ${{esc(n.source)}} ${{esc(n.age)}}</span>
        </div>
      </div>`).join('')
    : `<div class="muted" style="font-size:12.5px;">Belum ada berita terbaru.</div>`;
  const catHtml = (catalysts && catalysts.length)
    ? `<div style="border-top:1px solid var(--border);margin-top:4px;padding-top:5px;font-size:12.5px;color:var(--ink-2);"><strong>Catalyst:</strong> ${{catalysts.map(esc).join(' · ')}}</div>`
    : '';
  return `<div class="news-box"><div class="news-head"><span>Berita &amp; Sentimen</span>${{sentBadge}}</div>${{listHtml}}${{catHtml}}</div>`;
}}

function renderHoldings() {{
  const h = DATA.holdings || {{}};
  const cMap = DATA.conclusions?.coins || {{}};
  const st = DATA.sections?.regime?.data?.stables;
  if (st) {{
    document.getElementById('stablesMeta').innerHTML = `Global Stables <strong>${{fmtUsd(st.total_usd)}}</strong> (<span class="${{clsSign(st.delta_7d_pct)}}">${{fmtPct(st.delta_7d_pct)}} 7d</span>)`;
  }}

  document.getElementById('holdingsGrid').innerHTML = ['BTC', 'HYPE', 'SOL'].map(sym => {{
    const q = STATIC_MODE ? null : Hub.quote(sym);
    const a = {{...h[sym], ...(q && !q.stale ? {{price: q.value, change_24h: q.change_pct}} : null)}};
    const v = cMap[sym] || {{}};
    if (!h[sym]) return `<div class="hold-card"><div class="hold-top"><span class="hold-sym">${{sym}}</span></div><div class="hold-px-row"><div class="hold-px">${{fmtPx(a.price)}}</div><div class="mono ${{clsSign(a.change_24h)}}" style="font-size:13px;">${{fmtPct(a.change_24h)}} 24h</div></div>${{lack('Zona DCA ' + sym, 'holdings_deep')}}<a class="btn" href="#go/${{sym}}">Buka chart ${{sym}} di Terminal →</a></div>`;
    const z1 = a.dca_zone_1 || {{}}, z2 = a.dca_zone_2 || {{}}, rec = a.reclaim_level || {{}}, rsk = a.risk_line || {{}};
    const chartHtml = buildPriceSvg(a.chart_90d, z1, z2, a.sma20, rsk.price, a, a.chart_90d_dates);
    const pos90 = a.range_90d_pos_pct != null ? a.range_90d_pos_pct : 50;

    let extraMetric = '';
    if (sym === 'HYPE') extraMetric = `<div>HL Rev: <strong>${{a.holders_rev_ann_usd ? fmtUsd(a.holders_rev_ann_usd) + '/thn' : '–'}}</strong></div><div>Elysium: <strong>${{a.elysium_vol_tvl != null ? a.elysium_vol_tvl + 'x V/T' : '–'}}</strong></div>`;
    else if (sym === 'SOL') extraMetric = `<div>DEX 7d: <strong class="${{clsSign(a.solana_dex_7d_chg)}}">${{fmtPct(a.solana_dex_7d_chg)}}</strong></div><div>Vol 7d: <strong>${{a.vol_7d != null ? a.vol_7d + '%' : '–'}}</strong></div>`;
    else extraMetric = `<div>Cycle: <strong>${{esc(a.cycle_zone || '–')}}</strong></div><div>Vol 20/60: <strong>${{a.vol_compression != null ? a.vol_compression + 'x' : '–'}}</strong></div>`;

    return `
      <div class="hold-card">
        <div class="hold-top">
          <div><span class="hold-sym" title="${{esc(a.source || '')}}">${{sym}}</span></div>
          <span style="display:flex;gap:5px;flex-wrap:wrap;">${{a.v2_mult != null ? `<span class="badge ${{a.invalidated ? 'b-red' : 'b-neutral'}}">DCA ${{a.invalidated ? 'STOP' : a.v2_mult + '×'}}</span>` : ''}}<span class="badge ${{toneBadge(v.tone)}}">${{esc(v.badge || 'HOLD')}}</span></span>
        </div>
        <div class="hold-px-row">
          <div class="hold-px">${{fmtPx(a.price)}}</div>
          <div class="mono" style="font-size:13px;">
            <span class="${{clsSign(a.change_24h)}}">${{fmtPct(a.change_24h)}} 24h</span> ·
            <span class="neg">-${{a.drawdown_pct ?? '–'}}% ATH</span>
          </div>
        </div>
        <div class="chart-box">${{chartHtml}}</div>
        <div class="range-bar-wrap">
          <div style="display:flex;justify-content:space-between;"><span>90d Low ${{fmtPx(a.swing_low_90d)}}</span><span>Posisi ${{pos90}}%</span><span>High ${{fmtPx(a.high_90d)}}</span></div>
          <div class="range-track"><div class="range-pin" style="left:${{pos90}}%;"></div></div>
        </div>
        <div class="zone-list">
          <div class="zone-row z1"><span class="zone-lbl"><strong>Zona DCA #1</strong> · ${{esc(z1.label || 'Pullback')}}</span><span class="zone-val">${{fmtPx(z1.low)}}–${{fmtPx(z1.high)}} <span class="muted">(${{fmtPct(z1.dist_pct)}})</span></span></div>
          <div class="zone-row z2"><span class="zone-lbl"><strong>Zona DCA #2</strong> · ${{esc(z2.label || 'Deep Value')}}</span><span class="zone-val">${{fmtPx(z2.low)}}–${{fmtPx(z2.high)}} <span class="muted">(${{fmtPct(z2.dist_pct)}})</span></span></div>
          <div class="zone-row zr"><span class="zone-lbl">${{esc(rec.label || 'Reclaim')}}</span><span class="zone-val">${{fmtPx(rec.price)}} <span class="muted">(${{fmtPct(rec.dist_pct)}})</span></span></div>
          <div class="zone-row zk"><span class="zone-lbl">${{esc(rsk.label || 'Risk Line')}}</span><span class="zone-val">${{fmtPx(rsk.price)}} <span class="muted">(${{fmtPct(rsk.dist_pct)}})</span></span></div>
        </div>
        <div class="mini-metrics">
          <div>Mayer / RSI: <strong>${{a.mayer != null ? a.mayer + '×' : '–'}} · ${{a.rsi14 ?? '–'}}</strong></div>
          <div>HL Fund / RS: <strong>${{fmtPct(a.funding_apr)}} · ${{sym==='BTC'?'Base':fmtPct(a.rs_btc_7d)}}</strong></div>
          ${{extraMetric}}
        </div>
        ${{renderNewsBlock(a.news, a.catalysts)}}
        <div class="hold-verdict"><strong>Konklusi &amp; Aksi:</strong> ${{esc(v.action || '–')}}</div>
      </div>`;
  }}).join('');
}}

function renderNvdaAndStocks() {{
  const n = DATA.nvda || {{}}, nh = wireSeries('NVDA');
  const nv = DATA.conclusions?.coins?.NVDA || {{}};
  const spotEl = document.getElementById('nvdaSpotlight');
  if (!n.price) {{
    spotEl.innerHTML = lack('Data NVDA', 'nvda');
  }} else {{
    const z1 = n.dca_zone_1 || {{}}, z2 = n.dca_zone_2 || {{}}, rec = n.reclaim_level || {{}}, rsk = n.risk_line || {{}};
    const rhHtml = (n.rh_pools && n.rh_pools.length)
      ? `<div class="sub-note" style="margin-top:0;"><strong>RH Chain Stock-Token:</strong> ` + n.rh_pools.map(p => `${{esc(p.name)}} (${{esc(p.dex)}}, TVL ${{fmtUsd(p.tvl)}}, Vol24h ${{fmtUsd(p.vol_24h)}})`).join(' · ') + `</div>`
      : '';
    spotEl.innerHTML = `
      <div class="hold-card">
        <div class="hold-top">
          <div><span class="hold-sym">NVDA</span> <span class="muted" style="font-size:13px;">NVIDIA Corp · Holding</span></div>
          <span class="badge ${{toneBadge(nv.tone)}}">${{esc(nv.badge || 'HOLD')}}</span>
        </div>
        <div class="hold-px-row">
          <div class="hold-px">${{fmtPx(n.price)}}</div>
          <div class="mono" style="font-size:13px;">
            <span class="${{clsSign(n.change_24h)}}">${{fmtPct(n.change_24h)}} 1d</span> ·
            <span class="${{clsSign(n.change_30d)}}">${{fmtPct(n.change_30d)}} 1m</span> ·
            <span class="neg">-${{n.drawdown_52w_pct ?? n.drawdown_pct ?? '–'}}% 52W</span>
          </div>
        </div>
        <div class="chart-box">${{buildPriceSvg(nh.v, z1, z2, n.sma20, rsk.price, n, nh.l)}}</div>
        <div class="zone-list">
          <div class="zone-row z1"><span class="zone-lbl"><strong>Zona Add #1</strong> · ${{esc(z1.label || 'Pullback')}}</span><span class="zone-val">${{fmtPx(z1.low)}}–${{fmtPx(z1.high)}} <span class="muted">(${{fmtPct(z1.dist_pct)}})</span></span></div>
          <div class="zone-row z2"><span class="zone-lbl"><strong>Zona Add #2</strong> · ${{esc(z2.label || 'Support')}}</span><span class="zone-val">${{fmtPx(z2.low)}}–${{fmtPx(z2.high)}} <span class="muted">(${{fmtPct(z2.dist_pct)}})</span></span></div>
          <div class="zone-row zr"><span class="zone-lbl">${{esc(rec.label || 'Reclaim')}}</span><span class="zone-val">${{fmtPx(rec.price)}} <span class="muted">(${{fmtPct(rec.dist_pct)}})</span></span></div>
        </div>
        <div class="mini-metrics">
          <div>P/E TTM / MCap: <strong>${{n.pe_ttm != null ? n.pe_ttm + '×' : '–'}} · ${{fmtUsd(n.market_cap)}}</strong></div>
          <div>52W H/L / RSI: <strong>${{fmtPx(n.high_52w)}}/${{fmtPx(n.low_52w)}} · ${{n.rsi14 ?? '–'}}</strong></div>
          <div>Next Earnings: <strong>${{esc(n.next_earnings_label || '–')}}</strong></div>
          <div>EPS Fcst: <strong>${{esc(n.eps_fcst || '–')}}</strong></div>
        </div>
        ${{rhHtml}}
        ${{renderNewsBlock(n.news, ['Driver AI capex hyperscaler & korelasi high-beta dengan crypto/tech'])}}
        <div class="hold-verdict"><strong>Konklusi NVDA:</strong> ${{esc(nv.action || '–')}}</div>
      </div>`;
  }}

  // Mega-Cap Earnings & Proxies
  const d = DATA.sections?.earnings?.data;
  const el = document.getElementById('earningsBody');
  if (!d) {{ el.innerHTML = lack('Kalender earnings', 'earnings'); }}
  else {{
    const rows = d.this_week?.length ? d.this_week : (d.upcoming || []).slice(0, 5);
    document.getElementById('earnMeta').textContent = (d.this_week?.length ? `${{d.this_week.length}} earnings minggu ini` : 'Upcoming') + (DATA.us_session ? ` · US ${{DATA.us_session.state}}` : '');
    let html = rows.length ? `
      <table class="ed">
        <thead><tr><th style="width:105px;">When (ET)</th><th>Name</th><th class="r" style="width:74px;">EPS</th></tr></thead>
        <tbody>${{rows.map(r => `<tr><td class="when-cell mono">${{esc(r.when_label)}}</td><td><strong>${{esc(r.symbol)}}</strong> · ${{esc(r.name)}}${{r.rh_relevant?' <span class="badge b-blue">RH</span>':''}}</td><td class="r mono">${{esc(r.eps_fcst)}}</td></tr>`).join('')}}</tbody>
      </table>` : `<div class="empty-msg">Tidak ada earnings besar dalam 28 hari.</div>`;
    if (d.proxies?.length) {{
      html += `<div class="sub-note" style="display:flex;gap:8px;flex-wrap:wrap;">` +
        d.proxies.map(p => `<span class="mono"><strong>${{esc(p.symbol)}}</strong> $${{p.close ?? '–'}} <span class="${{clsSign(p.change_pct)}}">${{fmtPct(p.change_pct)}}</span></span>`).join(' · ') + `</div>`;
    }}
    el.innerHTML = html;
  }}

  // Catalysts
  const items = (DATA.catalysts || []).filter(c => c.kind !== 'pill');
  const cEl = document.getElementById('catalystsBody');
  if (!items.length) {{
    cEl.innerHTML = `<div class="empty-msg">Belum ada catalyst manual. Klik <strong>+ Tambah</strong> untuk mencatat unlock, upgrade, atau agenda penting.</div>`;
  }} else {{
    cEl.innerHTML = `<table class="ed"><thead><tr><th style="width:110px;">When</th><th>Event</th><th style="width:26px;"></th></tr></thead><tbody>` +
      items.map(c => `<tr><td class="when-cell mono">${{esc(c.when_label)}}</td><td><strong>${{esc(c.title)}}</strong>${{c.detail?`<div class="muted" style="font-size:12.5px;">${{esc(c.detail)}}</div>`:''}}</td><td class="r"><button class="del-x" onclick="deleteCatalyst(${{c.id}})">×</button></td></tr>`).join('') + `</tbody></table>`;
  }}
}}

function fmtIdr(v) {{
  if (v == null || isNaN(v)) return '–';
  return Number(v).toLocaleString('id-ID', {{maximumFractionDigits: 0}});
}}

function renderIhsg() {{
  const d = DATA.ihsg;
  const kpiEl = document.getElementById('ihsgKpis');
  const chkEl = document.getElementById('ihsgChecks');
  const mapEl = document.getElementById('ihsgLevelMap');
  const capEl = document.getElementById('ihsgBigCaps');
  const newsEl = document.getElementById('ihsgNewsGrid');
  const concEl = document.getElementById('ihsgConclusion');
  if (!d || !d.ihsg?.price) {{
    kpiEl.innerHTML = lack('Data IHSG', 'ihsg');
    chkEl.innerHTML = ''; mapEl.innerHTML = ''; capEl.innerHTML = ''; newsEl.innerHTML = ''; concEl.innerHTML = '';
    return;
  }}
  const idx = d.ihsg, eido = d.eido || {{}}, fx = d.usdidr || {{}}, ff = d.foreign_flow || {{}}, rd = d.readiness || {{}}, msciNxt = d.msci_next_review || {{}};
  document.getElementById('ihsgMeta').innerHTML =
    `<span class="badge ${{toneBadge(rd.tone)}}">RE-ENTRY ${{rd.score ?? 0}}/${{rd.max_score ?? 5}} · ${{esc(rd.verdict || '–')}}</span>` +
    (msciNxt.label ? `<span>${{esc(msciNxt.label)}} (~${{esc(msciNxt.days_away)}}h lagi)</span>` : '');

  kpiEl.innerHTML = `
    <div class="ihsg-kpi">
      <div class="play-label">IHSG (IDX Composite)</div>
      <div class="ihsg-kpi-val">${{fmtIdr(idx.price)}}</div>
      <div class="mono" style="font-size:12.5px;">
        <span class="${{clsSign(idx.change_1d)}}">${{fmtPct(idx.change_1d)}} 1d</span> ·
        <span class="${{clsSign(idx.change_1m)}}">${{fmtPct(idx.change_1m)}} 1m</span> ·
        <span class="neg">-${{idx.drawdown_52w_pct ?? '–'}}% 52W</span>
      </div>
      <div class="muted mono" style="font-size:12px;">SMA20 ${{fmtIdr(idx.sma20)}} · RSI ${{idx.rsi14 ?? '–'}}</div>
    </div>
    <div class="ihsg-kpi">
      <div class="play-label">Proxy Asing · EIDO ETF</div>
      <div class="ihsg-kpi-val">${{eido.price ? '$' + Number(eido.price).toFixed(2) : '–'}}</div>
      <div class="mono" style="font-size:12.5px;">
        <span class="${{clsSign(eido.change_1d)}}">${{fmtPct(eido.change_1d)}} 1d</span> ·
        <span class="${{clsSign(eido.change_1m)}}">${{fmtPct(eido.change_1m)}} 1m</span> ·
        <span class="${{clsSign(eido.change_ytd)}}">${{fmtPct(eido.change_ytd)}} YTD</span>
      </div>
      <div class="muted mono" style="font-size:12px;">SMA20 ${{eido.sma20 ? '$'+eido.sma20 : '–'}} · Vol ${{eido.vol_ratio ? eido.vol_ratio+'×' : '–'}}</div>
    </div>
    <div class="ihsg-kpi">
      <div class="play-label">USD/IDR Stress Barometer</div>
      <div class="ihsg-kpi-val">Rp ${{fmtIdr(fx.price)}}</div>
      <div><span class="badge ${{toneBadge(fx.stress_tone)}}">${{esc(fx.stress_state || '–')}}</span></div>
      <div class="muted mono" style="font-size:12px;">1m ${{fmtPct(fx.change_1m)}} · 52W Hi Rp ${{fmtIdr(fx.high_52w)}}</div>
    </div>
    <div class="ihsg-kpi">
      <div class="play-label">Arus Asing &amp; MSCI Review</div>
      <div><span class="badge ${{toneBadge(ff.tone)}}">${{esc(ff.label || '–')}}</span></div>
      <div class="mono" style="font-size:12.5px;margin-top:2px;">Headline: <strong class="pos">${{ff.buy_hits ?? 0}} Net Buy</strong> vs <strong class="neg">${{ff.sell_hits ?? 0}} Net Sell</strong></div>
      <div class="muted mono" style="font-size:12px;">Next: ${{esc(msciNxt.label || '–')}} (${{esc(msciNxt.effective || '–')}})</div>
    </div>`;

  // 5-Point Re-Entry Readiness Checklist
  chkEl.innerHTML = (rd.checks || []).map(c => `
    <div class="ihsg-chk ${{c.pass ? 'pass' : (c.tone === 'amber' ? 'warn' : 'fail')}}">
      <div style="font-weight:750;margin-bottom:3px;">${{c.pass ? '✓' : '✕'}} ${{esc(c.label)}}</div>
      <div class="muted">${{esc(c.detail)}}</div>
    </div>`).join('');

  // Visual 52W + SMA20/50/200 + Re-Entry Zones Level Map for IHSG
  const ih = wireSeries('IHSG');
  mapEl.innerHTML = buildPriceSvg(ih.v, idx.dca_zone_1, idx.dca_zone_2, idx.sma20, null, {{...idx, symbol: 'COMPOSITE'}}, ih.l);

  // Big-Cap IDX Price Action & Valuation Table
  const caps = d.bigcaps || [];
  capEl.innerHTML = caps.length ? `
    <table class="ed">
      <thead>
        <tr>
          <th>Big-Cap IDX</th>
          <th class="r">Harga (Rp)</th>
          <th class="r">1D / 1M</th>
          <th class="r">-52W Hi</th>
          <th class="r">P/E · P/BV</th>
          <th class="r">RSI</th>
          <th class="r">Zona Re-Entry #1</th>
          <th>Price Action</th>
        </tr>
      </thead>
      <tbody>${{caps.map(b => {{
        const z1 = b.dca_zone_1 || {{}};
        return `
          <tr>
            <td><strong>${{esc(b.symbol)}}</strong>${{b.is_bank4 ? ' <span class="badge b-blue">BANK4</span>' : ''}}<div class="muted" style="font-size:12px;">${{esc((b.name||'').slice(0,28))}}</div></td>
            <td class="r mono"><strong>${{fmtIdr(b.price)}}</strong></td>
            <td class="r mono"><span class="${{clsSign(b.change_1d)}}">${{fmtPct(b.change_1d)}}</span><div class="${{clsSign(b.change_1m)}}" style="font-size:12px;">${{fmtPct(b.change_1m)}} 1m</div></td>
            <td class="r mono neg">-${{b.drawdown_52w_pct ?? '–'}}%</td>
            <td class="r mono">${{b.pe_ttm != null ? b.pe_ttm+'×' : '–'}} · <strong>${{b.pbv != null ? b.pbv+'×' : '–'}}</strong></td>
            <td class="r mono">${{b.rsi14 ?? '–'}}</td>
            <td class="r mono">${{fmtIdr(z1.low)}}–${{fmtIdr(z1.high)}}<div class="muted" style="font-size:12px;">${{esc(z1.label||'')}}</div></td>
            <td><span class="badge ${{toneBadge(b.pa_tone)}}">${{esc(b.pa_status || '–')}}</span></td>
          </tr>`;
      }}).join('')}}</tbody>
    </table>` : '';

  // 3-Track Indonesian Catalyst & News Feed
  function idNewsBox(title, badgeTxt, badgeTone, items) {{
    const rows = (items || []).slice(0, 3).map(n => {{
      const dotCls = n.signal === 'inflow' ? 'sdot-bull' : (n.signal === 'outflow' ? 'sdot-bear' : 'sdot-neut');
      const amt = n.amount_hint ? ` <span class="badge b-blue">${{esc(n.amount_hint)}}</span>` : '';
      return `<div class="news-item"><span class="sdot ${{dotCls}}"></span><div><a href="${{esc(n.url)}}" target="_blank" rel="noopener">${{esc(n.title)}}</a>${{amt}}<span class="muted mono" style="font-size:12px;"> · ${{esc(n.source)}} ${{esc(n.age)}}</span></div></div>`;
    }}).join('') || `<div class="muted" style="font-size:12.5px;">Belum ada berita terbaru.</div>`;
    return `<div class="news-box"><div class="news-head"><span>${{esc(title)}}</span><span class="badge ${{toneBadge(badgeTone)}}">${{esc(badgeTxt)}}</span></div>${{rows}}</div>`;
  }}
  newsEl.innerHTML =
    idNewsBox('Arus Asing (Net Buy / Sell)', ff.label || 'ASING', ff.tone || 'amber', ff.items) +
    idNewsBox('Catalyst MSCI Indonesia', msciNxt.label || 'MSCI', 'red', d.msci_news) +
    idNewsBox('Politik, Fiskal & Rupiah', fx.stress_tone === 'red' ? 'IDR STRESS' : 'WATCH', fx.stress_tone || 'amber', d.political_news);

  concEl.innerHTML = `<strong>Konklusi &amp; Aksi IHSG (Exit → Re-Entry):</strong> ${{esc(rd.action || '–')}}`;
}}

function renderPills() {{
  const pills = [];
  if (DATA.moons?.length) pills.push(`<div class="epill"><strong>${{esc(DATA.moons[0].label)}}</strong><span>· ${{esc(DATA.moons[0].when_local)}}</span></div>`);
  if (DATA.us_session) pills.push(`<div class="epill ${{DATA.us_session.risk==='ok'?'epill-green':'epill-blue'}}"><strong>RH Stock Session</strong><span>· ${{esc(DATA.us_session.label)}} · ${{esc(DATA.us_session.next_transition)}}</span></div>`);
  if (DATA.ihsg?.readiness) {{
    const rd = DATA.ihsg.readiness;
    const cls = rd.tone === 'green' ? 'epill-green' : (rd.tone === 'red' ? 'epill-red' : '');
    pills.push(`<div class="epill ${{cls}}"><strong>IHSG Re-Entry</strong><span>· ${{rd.score}}/${{rd.max_score}} · ${{esc(rd.verdict)}}</span></div>`);
  }}
  for (const c of (DATA.catalysts || []).filter(x => x.kind === 'pill')) {{
    const cls = c.color === 'blue' ? 'epill-blue' : (c.color === 'green' ? 'epill-green' : (c.color === 'red' ? 'epill-red' : ''));
    const del = `<button class="epill-del" onclick="deleteCatalyst(${{c.id}})">×</button>`;
    pills.push(`<div class="epill ${{cls}}"><strong>${{esc(c.title)}}</strong><span>· ${{esc(c.when_label)}}</span>${{del}}</div>`);
  }}
  document.getElementById('pillsRow').innerHTML = pills.join('');
}}

function renderMacro() {{
  const d = DATA.sections?.macro?.data;
  const el = document.getElementById('macroBody');
  document.getElementById('macroTzMeta').textContent = (d?.tz_label || DATA.tz_label || 'WIB') + ' · ForexFactory';
  if (!d) {{ el.innerHTML = lack('Kalender Forex Factory', 'macro'); return; }}
  const showMed = document.getElementById('chkMedMacro').checked;
  let rows = [...(d.red || [])];
  if (showMed) rows = rows.concat(d.medium || []).sort((a,b) => a.ts_utc - b.ts_utc);
  if (!rows.length) {{ el.innerHTML = `<div class="empty-msg">Tidak ada event USD High-Impact minggu ini.</div>`; return; }}

  function scenTag(tone, dir) {{
    const cls = tone === 'bull' ? 'b-green' : (tone === 'bear' ? 'b-red' : 'b-amber');
    const txt = tone === 'bull' ? 'BULL' : (tone === 'bear' ? 'BEAR' : 'MIXED');
    return `<span class="scen-tag ${{cls}}">${{dir}} ${{txt}}</span>`;
  }}

  el.innerHTML = `
    <table class="ed">
      <thead>
        <tr>
          <th style="width:136px;">When (${{esc(d.tz_label)}})</th>
          <th style="width:185px;">Event</th>
          <th class="r" style="width:92px;">Fcst / Prior</th>
          <th>▲ Aktual &gt; Estimasi (ke Crypto)</th>
          <th>▼ Aktual &lt; Estimasi (ke Crypto)</th>
        </tr>
      </thead>
      <tbody>${{rows.map(r => {{
        const sc = r.scenario || {{above_tone:'mixed',above:'–',below_tone:'mixed',below:'–'}};
        const hrs = r.hours_away;
        let cd = '';
        if (!r.passed && hrs != null && hrs >= 0) {{
          const cdTxt = hrs < 24 ? `${{hrs.toFixed(1)}}j lagi` : `${{(hrs/24).toFixed(1)}}h lagi`;
          const cdCls = hrs <= 3 ? 'b-red' : (hrs <= 24 ? 'b-amber' : 'b-neutral');
          cd = `<div style="margin-top:3px;"><span class="badge ${{cdCls}}" style="font-size:12px;padding:1px 6px;">${{hrs <= 3 ? '⚡ ' : ''}}${{cdTxt}}</span></div>`;
        }}
        return `
          <tr class="${{r.passed ? 'passed' : ''}}">
            <td class="when-cell mono">${{esc(r.when_local)}}${{cd}}</td>
            <td>${{r.impact === 'Medium' ? '<span class="badge b-amber" style="margin-right:4px;">MED</span>' : ''}}<strong>${{esc(r.title)}}</strong></td>
            <td class="r mono"><div><strong>${{esc(r.forecast)}}</strong></div><div class="muted" style="font-size:12px;">prev ${{esc(r.previous)}}</div></td>
            <td class="scen-cell">${{scenTag(sc.above_tone, '▲')}}${{esc(sc.above)}}</td>
            <td class="scen-cell">${{scenTag(sc.below_tone, '▼')}}${{esc(sc.below)}}</td>
          </tr>`;
      }}).join('')}}
      </tbody>
    </table>`;
  const mc = DATA.conclusions?.sections?.macro_etf;
  document.getElementById('macroConclusion').innerHTML = mc ? `<strong>Konklusi Makro:</strong> ${{esc(mc)}}` : '';
}}

function renderEtf() {{
  const d = DATA.sections?.etf?.data;
  const grid = document.getElementById('etfGrid');
  if (!d || !d.days?.length) {{ grid.innerHTML = lack('Arus ETF BTC', 'etf'); return; }}
  document.getElementById('etfTitle').textContent = `BTC SPOT ETF · ${{d.period_label || 'LAST WEEK'}} · ${{d.source || 'FARSIDE'}} · US$M`;
  document.getElementById('etfMeta').innerHTML =
    `<span class="badge ${{toneBadge(d.regime_tone)}}">${{esc(d.regime || '–')}}</span>` +
    (d.latest_date ? `<span>Latest: ${{esc(d.latest_date)}}</span>` : '');

  const cells = d.days.map(day => {{
    const v = day.flow_m;
    const txt = v == null ? '–' : ((v > 0 ? '+' : '') + v.toLocaleString('en-US', {{minimumFractionDigits:1, maximumFractionDigits:1}}));
    return `<div class="etf-cell"><div class="etf-day">${{esc(day.label)}}</div><div class="etf-val ${{clsSign(v)}}">${{txt}}</div></div>`;
  }});
  const wt = d.week_total_m;
  const wtTxt = wt == null ? '–' : ((wt > 0 ? '+' : '') + wt.toLocaleString('en-US', {{minimumFractionDigits:1, maximumFractionDigits:1}}));
  cells.push(`<div class="etf-cell etf-week"><div class="etf-day">WEEK</div><div class="etf-val ${{clsSign(wt)}}">${{wtTxt}}</div></div>`);
  grid.innerHTML = cells.join('');

  document.getElementById('etfBarChart').innerHTML = buildEtfBarSvg(d.history_30d || []);
  const kpis = [
    ['5D Net Flow', d.trailing_5d_m != null ? `${{d.trailing_5d_m>0?'+':''}}${{d.trailing_5d_m.toLocaleString('en-US')}}M` : '–', clsSign(d.trailing_5d_m)],
    ['10D Net Flow', d.trailing_10d_m != null ? `${{d.trailing_10d_m>0?'+':''}}${{d.trailing_10d_m.toLocaleString('en-US')}}M` : '–', clsSign(d.trailing_10d_m)],
    ['30D Net Flow', d.trailing_30d_m != null ? `${{d.trailing_30d_m>0?'+':''}}${{d.trailing_30d_m.toLocaleString('en-US')}}M` : '–', clsSign(d.trailing_30d_m)],
    ['Cumulative All', d.cum_total_m != null ? `${{d.cum_total_m < 0 ? '-' : ''}}$${{Math.abs(d.cum_total_m/1000).toFixed(2)}}B` : '–', clsSign(d.cum_total_m)],
    ['Current Streak', d.streak_days ? `${{d.streak_days}}d ${{d.streak_dir}}` : '–', d.streak_dir==='inflow'?'pos':(d.streak_dir==='outflow'?'neg':'')],
    ['30D Green Days', d.total_days_30d ? `${{d.green_days_30d}}/${{d.total_days_30d}} (avg ${{d.avg_daily_30d_m>0?'+':''}}${{d.avg_daily_30d_m}}M)` : '–', clsSign(d.avg_daily_30d_m)],
  ];
  document.getElementById('etfKpis').innerHTML = kpis.map(([l, v, c]) => `<div class="kpi-tile"><div class="kpi-lbl">${{l}}</div><div class="kpi-val ${{c}}">${{v}}</div></div>`).join('');

  const ec = DATA.conclusions?.sections?.etf_indepth;
  document.getElementById('etfConclusion').innerHTML = ec ? `<strong>Analisa In-Depth ETF:</strong> ${{esc(ec)}}` : '';
}}

function renderChains() {{
  const rows = DATA.sections?.chains?.data;
  const el = document.getElementById('chainsBody');
  if (!rows || !rows.length) {{ el.innerHTML = lack('Data 3 chain dari DefiLlama', 'chains'); return; }}
  el.innerHTML = `
    <table class="ed">
      <thead><tr><th>Chain</th><th class="r">TVL</th><th class="r">Stables</th><th class="r">DEX Vol 24h</th><th class="r">7d Vol (Δ)</th><th class="r">Fees 24h</th><th class="r">Vol / TVL</th><th class="c">Regime</th></tr></thead>
      <tbody>${{rows.map(c => `
        <tr style="cursor:pointer;" onclick="setChainTab('${{c.key}}')">
          <td><strong>${{esc(c.short)}}</strong><div class="muted mono" style="font-size:12px;">Gas ${{esc(c.gas)}} · ${{esc(c.stable)}}</div></td>
          <td class="r mono">${{fmtUsd(c.tvl)}}</td>
          <td class="r mono">${{fmtUsd(c.stables)}}</td>
          <td class="r mono">${{fmtUsd(c.vol_24h)}}<div class="${{clsSign(c.vol_chg_1d)}}" style="font-size:12px;">${{fmtPct(c.vol_chg_1d)}} 1d</div></td>
          <td class="r mono">${{fmtUsd(c.vol_7d)}}<div class="${{clsSign(c.vol_chg_7d)}}" style="font-size:12px;">${{fmtPct(c.vol_chg_7d)}} 7d</div></td>
          <td class="r mono">${{fmtUsd(c.fees_24h)}}</td>
          <td class="r mono"><strong>${{c.vol_tvl.toFixed(2)}}x</strong></td>
          <td class="c"><span class="badge ${{toneBadge(c.tone)}}">${{esc(c.verdict)}}</span></td>
        </tr>`).join('')}}
      </tbody>
    </table>`;
  const cc = DATA.conclusions?.sections?.chains_lp;
  document.getElementById('chainsConclusion').innerHTML = cc ? `<strong>Konklusi Rotasi LP 3 Chain:</strong> ${{esc(cc)}}` : '';
}}

function renderPools() {{
  const sortBy = document.getElementById('poolSort').value;
  const cleanOnly = document.getElementById('chkCleanOnly').checked;
  const callout = document.getElementById('chainCallout');
  const portBox = document.getElementById('dlmmPortfolioBox');
  const body = document.getElementById('poolsBody');
  portBox.innerHTML = '';

  const bridge = DATA.terminals?.[CHAIN_TAB === 'solana' ? 'dlmm' : CHAIN_TAB];
  const bridgePill = bridge?.connected
    ? `<span class="badge b-green">Mac DB (${{bridge.age_min ?? 0}}m ago)</span>`
    : `<span class="badge b-neutral">Public Live (0 RPC)</span>`;

  if (CHAIN_TAB === 'rh' || CHAIN_TAB === 'elysium') {{
    const secKey = CHAIN_TAB === 'rh' ? 'pools_rh' : 'pools_elysium';
    const d = DATA.sections?.[secKey]?.data;
    const isRh = CHAIN_TAB === 'rh';
    callout.innerHTML = isRh
      ? `<div><strong>Robinhood Chain (4663)</strong> · Gas ETH, Stable USDG · Tombol <strong>Audit CA →</strong> lempar langsung ke <strong>Fault-LP-Detector</strong> lokal sebelum buka LP malam.</div>${{bridgePill}}`
      : `<div><strong>Elysium (99901 · Hyperliquid L2)</strong> · Gas HYPE, Stable USDC · Waspadai pool launch ElysiumPad 1% (locked) &amp; high-fee ≥5% — cek <strong>Audit CA →</strong> dulu.</div>${{bridgePill}}`;

    if (!d || !d.pools?.length) {{ body.innerHTML = lack('Pool ' + (isRh ? 'Robinhood Chain' : 'Elysium'), secKey, 'Belum ada pool yang lolos filter.'); return; }}
    let list = [...d.pools];
    if (cleanOnly) list = list.filter(p => p.preflight === 'OK' || (p.fee_pct != null && p.fee_pct > 0 && p.fee_pct < 5.0));
    if (sortBy === 'fee1h') list.sort((a,b) => (b.fee_1k_1h || -1) - (a.fee_1k_1h || -1));
    else if (sortBy === 'fee24h') list.sort((a,b) => (b.fee_1k_24h || -1) - (a.fee_1k_24h || -1));
    else if (sortBy === 'pace') list.sort((a,b) => (b.pace || 0) - (a.pace || 0));
    else if (sortBy === 'tvl') list.sort((a,b) => (b.tvl || 0) - (a.tvl || 0));

    body.innerHTML = `
      <table class="ed">
        <thead><tr><th>Pool · DEX</th><th class="c">Pre-Flight</th><th class="r">Fee</th><th class="r">TVL</th><th class="r">Fee/$1k (1h · 24h)</th><th class="r">Blend APR</th><th class="r">Pace</th><th class="r">IL BE</th><th class="r">Tools</th></tr></thead>
        <tbody>${{list.map(p => {{
          const feeTxt = p.fee_pct != null ? `${{p.fee_pct}}%` + (p.fee_source === 'v4-rpc' ? ' ✓' : '') : (p.fee_source === 'v4-dyn' ? 'V4 dyn' : '?');
          return `
            <tr>
              <td>
                <div class="pool-name">${{esc(p.name)}}</div>
                <div class="pool-sub">
                  <span class="badge b-neutral">${{esc(p.dex)}}</span>
                  <span class="${{clsSign(p.chg_1h)}} mono">1h ${{fmtPct(p.chg_1h)}}</span>
                  ${{p.flags.map(f => `<span class="badge ${{f.startsWith('HOT') ? 'b-green' : 'b-amber'}}">${{esc(f)}}</span>`).join('')}}
                </div>
              </td>
              <td class="c"><span class="badge ${{toneBadge(p.preflight_tone)}}">${{esc(p.preflight || 'OK')}}</span></td>
              <td class="r mono">${{esc(feeTxt)}}</td>
              <td class="r mono">${{fmtUsd(p.tvl)}}</td>
              <td class="r mono"><strong>${{p.fee_1k_24h != null ? '$' + p.fee_1k_24h.toFixed(1) : '–'}}</strong><div class="muted" style="font-size:12px;">1h: ${{p.fee_1k_1h != null ? '$' + p.fee_1k_1h.toFixed(2) : '–'}}</div></td>
              <td class="r mono"><strong>${{p.blend != null ? Math.round(p.blend).toLocaleString('en-US') + '%' : '–'}}</strong></td>
              <td class="r mono ${{p.pace >= 1.8 ? 'pos' : ''}}">${{p.pace.toFixed(2)}}x</td>
              <td class="r mono">${{p.il_be_pct != null ? '±' + p.il_be_pct.toFixed(1) + '%' : '–'}}</td>
              <td class="r" style="white-space:nowrap;">
                <a class="tiny-link audit" href="${{esc(reach(p.fault_lp_url))}}" target="_blank" rel="noopener" title="Buka di Fault-LP-Detector lokal">Audit CA →</a>
                <a class="tiny-link" href="${{esc(p.gt_url)}}" target="_blank" rel="noopener">GT</a>
                <a class="tiny-link" href="${{esc(p.ds_url)}}" target="_blank" rel="noopener">DS</a>
              </td>
            </tr>`;
        }}).join('')}}
        </tbody>
      </table>`;
    return;
  }}

  const d = DATA.sections?.pools_solana?.data;
  callout.innerHTML = `
    <div>
      <strong>Solana · Meteora DLMM (LOTO 28 Nov 2026)</strong> ·
      Gate: umur ≥ 6j (32/33 LOTO), 1h ≤ +5% (33/33 LOTO) ·
      <span class="badge b-green">🎯 PICK: ${{d?.pick_count ?? 0}}</span>
      <span class="badge b-blue">PASS: ${{d?.pass_count ?? 0}}</span>
      <span class="badge b-violet">FLIP OK: ${{d?.flip_ready_count ?? 0}}</span>
    </div>${{bridgePill}}`;

  if (d?.open_positions?.length) {{
    portBox.innerHTML = `<div class="chain-callout" style="background:var(--green-bg);"><div><strong>Open Meteora Positions (${{d.open_positions.length}} · 0 Helius RPC):</strong> ` +
      d.open_positions.map(pos => `<span class="mono" style="margin-left:8px;"><strong>${{esc(pos.pool_name)}}</strong> ${{pos.value_usd != null ? fmtUsd(pos.value_usd) : ''}}</span>`).join(' · ') + `</div></div>`;
  }}

  if (!d || !d.pools?.length) {{ body.innerHTML = lack('Pool Meteora', 'pools_solana', 'Belum ada pool Meteora yang lolos filter.'); return; }}
  let list = [...d.pools];
  if (cleanOnly) list = list.filter(p => p.is_pick || p.status === 'PASS');
  if (sortBy === 'fee1h') list.sort((a,b) => b.fee_1k_1h - a.fee_1k_1h);
  else if (sortBy === 'fee24h') list.sort((a,b) => b.fee_1k_24h - a.fee_1k_24h);
  else if (sortBy === 'pace') list.sort((a,b) => b.pace - a.pace);
  else if (sortBy === 'tvl') list.sort((a,b) => b.tvl - a.tvl);

  body.innerHTML = `
    <table class="ed">
      <thead><tr><th>Pool (SOL)</th><th class="r">BS · Fee</th><th class="r">TVL / MCap</th><th class="r">Fee/$1k (1h · 24h)</th><th class="r">Fee/TVL 24h</th><th class="r">Pace</th><th class="r">IL BE</th><th class="c">LOTO Status</th><th class="r">Link</th></tr></thead>
      <tbody>${{list.map(p => {{
        const stLabel = p.is_pick ? '🎯 PICK' : p.status;
        const stCls = p.is_pick ? 'b-green' : (p.status === 'PASS' ? 'b-blue' : (p.status === 'WAIT' ? 'b-red' : 'b-amber'));
        return `
          <tr>
            <td>
              <div class="pool-name">${{esc(p.name)}}</div>
              <div class="pool-sub">
                ${{p.flip_ready ? '<span class="badge b-violet">FLIP OK</span>' : ''}}
                ${{p.age_hours != null ? `<span class="muted mono">${{p.age_hours >= 48 ? Math.round(p.age_hours/24) + 'd' : p.age_hours + 'h'}}</span>` : ''}}
                ${{p.flags.map(f => `<span class="badge b-amber">${{esc(f)}}</span>`).join('')}}
              </div>
            </td>
            <td class="r mono">bs ${{p.bin_step}} · ${{p.base_fee_pct}}%</td>
            <td class="r mono"><div>${{fmtUsd(p.tvl)}}</div><div class="muted" style="font-size:12px;">MC ${{fmtUsd(p.mcap)}}</div></td>
            <td class="r mono"><strong>$${{p.fee_1k_24h.toFixed(1)}}</strong><div class="muted" style="font-size:12px;">1h: $${{p.fee_1k_1h.toFixed(2)}}</div></td>
            <td class="r mono"><strong>${{p.fee_tvl_24h_pct.toFixed(1)}}%</strong></td>
            <td class="r mono ${{p.pace >= 1.5 ? 'pos' : ''}}">${{p.pace.toFixed(2)}}x</td>
            <td class="r mono">±${{p.il_be_pct.toFixed(1)}}%</td>
            <td class="c"><span class="badge ${{stCls}}">${{stLabel}}</span></td>
            <td class="r" style="white-space:nowrap;"><a class="tiny-link" href="${{esc(p.meteora_url)}}" target="_blank" rel="noopener">MET</a> <a class="tiny-link" href="${{esc(p.ds_url)}}" target="_blank" rel="noopener">DS</a></td>
          </tr>`;
      }}).join('')}}
      </tbody>
    </table>`;
}}

/* --- Harness #2: Interactive Double-Beta Stress Test --- */
function loadStressSaved() {{
  try {{
    const raw = localStorage.getItem('desk_stress_v3');
    if (!raw) return;
    const obj = JSON.parse(raw);
    for (const k of ['stBtc','stHype','stSol','stNvda','stIhsg','stLpStable','stLpEth','stLpHype','stLpSol']) {{
      if (obj[k] != null && document.getElementById(k)) document.getElementById(k).value = obj[k];
    }}
  }} catch (e) {{}}
}}
function calcStress() {{
  const b = DATA.betas || {{BTC:1.0, ETH:1.15, HYPE:1.1, SOL:1.35, NVDA:0.65, IHSG:0.35}};
  document.getElementById('betaStrip').textContent = `BTC 1.0× · ETH ${{b.ETH}}× · HYPE ${{b.HYPE}}× · SOL ${{b.SOL}}× · NVDA ${{b.NVDA}}× · IHSG ${{b.IHSG ?? 0.35}}×`;
  const val = id => Math.max(0, Number(document.getElementById(id)?.value || 0));
  const v = {{
    stBtc: val('stBtc'), stHype: val('stHype'), stSol: val('stSol'), stNvda: val('stNvda'), stIhsg: val('stIhsg'),
    stLpStable: val('stLpStable'), stLpEth: val('stLpEth'), stLpHype: val('stLpHype'), stLpSol: val('stLpSol'),
  }};
  try {{ localStorage.setItem('desk_stress_v3', JSON.stringify(v)); }} catch (e) {{}}

  const totalSpot = v.stBtc + v.stHype + v.stSol + v.stNvda + v.stIhsg;
  const totalLp = v.stLpStable + v.stLpEth + v.stLpHype + v.stLpSol;
  const total = totalSpot + totalLp;
  if (total <= 0) {{
    document.getElementById('stressOut').innerHTML = `<div class="muted">Isi nilai posisi > 0 untuk melihat simulasi shock.</div>`;
    return;
  }}

  // Effective Beta: single-sided quote LP carries quote beta + ~0.35x altcoin IL drag on crashes
  const effBetaNum =
    v.stBtc * 1.0 + v.stHype * (b.HYPE || 1.1) + v.stSol * (b.SOL || 1.35) + v.stNvda * (b.NVDA || 0.65) + v.stIhsg * (b.IHSG ?? 0.35) +
    v.stLpStable * 0.45 + v.stLpEth * ((b.ETH || 1.15) + 0.35) + v.stLpHype * ((b.HYPE || 1.1) + 0.35) + v.stLpSol * ((b.SOL || 1.35) + 0.40);
  const effBeta = effBetaNum / total;
  const loss15 = total * 0.15 * effBeta;
  const loss25 = total * 0.25 * effBeta;
  const shock = val('stShock') / 100;
  document.getElementById('shockLbl').textContent = Math.round(shock * 100) + '%';
  const hits = [['Spot BTC', v.stBtc, 1], ['Spot HYPE', v.stHype, b.HYPE || 1.1], ['Spot SOL', v.stSol, b.SOL || 1.35], ['NVDA', v.stNvda, b.NVDA || 0.65], ['IHSG', v.stIhsg, b.IHSG ?? 0.35],
    ['LP stable', v.stLpStable, 0.45], ['LP ETH', v.stLpEth, (b.ETH || 1.15) + 0.35], ['LP HYPE', v.stLpHype, (b.HYPE || 1.1) + 0.35], ['LP SOL', v.stLpSol, (b.SOL || 1.35) + 0.40]]
    .map(([k, amt, beta]) => [k, Math.min(amt, amt * shock * beta)]).filter(h => h[1] > 0).sort((x, y) => y[1] - x[1]);
  const shockLoss = hits.reduce((t, h) => t + h[1], 0);
  const lpPct = (totalLp / total) * 100;
  const volatileLpPct = totalLp > 0 ? ((totalLp - v.stLpStable) / totalLp) * 100 : 0;

  let advice = 'Struktur risiko seimbang — porsi stable-only LP cukup meredam double-beta.';
  let tone = 'b-green', tag = 'RISK BALANCED';
  if (effBeta >= 1.20 || volatileLpPct >= 70) {{
    tag = 'DOUBLE-BETA TINGGI'; tone = 'b-red';
    advice = `Beta efektif ${{effBeta.toFixed(2)}}× (${{volatileLpPct.toFixed(0)}}% LP pakai quote non-stable). Jika BTC turun -15%, spot &amp; LP terseret bersamaan (-${{fmtUsd(loss15)}}). Pertimbangkan geser sebagian LP ke USDG/USDC-only (Fault-LP style).`;
  }} else if (effBeta >= 1.05 || lpPct > 15) {{
    tag = 'MODERATE BETA'; tone = 'b-amber';
    advice = `Beta efektif ${{effBeta.toFixed(2)}}× (porsi LP ${{lpPct.toFixed(1)}}% dari total). Jaga range lebih lebar menjelang FOMC/CPI.`;
  }}

  document.getElementById('stressOut').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
      <div><strong>Total Eksposur:</strong> <span class="mono">${{fmtUsd(total)}}</span> <span class="muted mono">(LP ${{lpPct.toFixed(1)}}%)</span></div>
      <span class="badge ${{tone}}">${{tag}} · β ${{effBeta.toFixed(2)}}×</span>
    </div>
    <div class="shock-row">
      <div class="shock-tile">
        <div class="kpi-lbl">Shock BTC -15%</div>
        <div class="shock-val neg">-${{fmtUsd(loss15)}}</div>
        <div class="muted mono" style="font-size:12px;">-${{(effBeta*15).toFixed(1)}}% total portofolio</div>
      </div>
      <div class="shock-tile">
        <div class="kpi-lbl">Shock BTC -25%</div>
        <div class="shock-val neg">-${{fmtUsd(loss25)}}</div>
        <div class="muted mono" style="font-size:12px;">-${{(effBeta*25).toFixed(1)}}% total portofolio</div>
      </div>
    </div>
    <div>
      <div class="kpi-lbl">Kalau BTC -${{Math.round(shock * 100)}}%: <span class="neg">-${{fmtUsd(shockLoss)}} (-${{(shockLoss / total * 100).toFixed(1)}}%)</span></div>
      ${{hits.slice(0, 5).map(h => `<div class="bar-row"><span>${{h[0]}}</span><i style="width:${{(h[1] / hits[0][1] * 100).toFixed(1)}}%"></i><strong class="mono">-${{fmtUsd(h[1])}}</strong></div>`).join('')}}
      <div class="muted" style="font-size:13px;">Butuh naik ${{shockLoss < total ? (shockLoss / (total - shockLoss) * 100).toFixed(0) + '%' : '–'}} buat balik modal.</div>
    </div>
    <div style="font-size:13px;line-height:1.48;color:var(--ink);"><strong>Konklusi Stress Test:</strong> ${{advice}}</div>
  `;
}}

function copyDigest() {{
  if (!DATA) return;
  const ex = DATA.conclusions?.executive || {{}};
  const lines = [
    `[${{DATA.week_label || ''}}] ${{ex.posture || ''}} — ${{DATA.generated_local || ''}}`,
    ex.headline || '',
    '',
    ...(ex.playbook || []).map(p => `• ${{p.label}}: ${{p.text}}`),
    '',
    `Digest: ${{DATA.footer_digest || ''}}`,
  ];
  const txt = lines.join('\\n');
  const btn = document.getElementById('btnCopyDig');
  const done = () => {{ if (btn) {{ const old = btn.textContent; btn.textContent = '✓ Copied'; setTimeout(() => btn.textContent = old, 1600); }} }};
  Hub.ui.copy(txt).then(ok => ok && done());
}}

function renderTerminals() {{
  const t = DATA.terminals || {{}};
  document.getElementById('termMeta').textContent = `${{t.connected_count ?? 0}}/5 terminal Mac mini · TG ${{DATA.settings?.tg_configured ? 'ON' : 'OFF'}}`;
  const lpt = t.lp_terminal || {{}}, alpha = t.lp_alpha || {{}}, rh = t.rh || {{}}, ely = t.elysium || {{}}, dlmm = t.dlmm || {{}}, fund = t.fund || {{}};
  const lpTile = `
    <div class="term-box">
      <div class="term-head"><span class="term-title">◈ LP-Terminal (3-Chain)</span><span class="badge ${{lpt.connected?'b-green':'b-neutral'}}">${{lpt.connected?'CONNECTED':'STANDBY'}}</span></div>
      <div class="term-kv"><span>30D Journal PnL</span><strong>${{lpt.pnl_30d_usd != null ? fmtUsd(lpt.pnl_30d_usd, 1) + ' (' + (lpt.n_30d ?? 0) + ' tx)' : '–'}}</strong></div>
      <div class="term-kv"><span>Win Rate / Avg%</span><strong>${{lpt.win_rate_30d != null ? lpt.win_rate_30d + '% / ' + (lpt.avg_pct_30d ?? 0) + '%' : '–'}}</strong></div>
      <div class="term-kv"><span>Activity 24h</span><strong>${{lpt.tx_24h != null ? lpt.tx_ok_24h + ' ok / ' + lpt.tx_fail_24h + ' fail' : '–'}}</strong></div>
      <div class="term-kv"><span>Net Alpha (30D)</span><strong>${{alpha.available ? fmtUsd(alpha.net_alpha_usd, 1) + ' · ' + alpha.verdict : '–'}}</strong></div>
    </div>`;
  function evmTile(title, obj) {{
    const term = obj.terminal || {{}};
    return `
      <div class="term-box">
        <div class="term-head"><span class="term-title">${{title}}</span><span class="badge ${{obj.connected?'b-green':'b-neutral'}}">${{obj.connected?'CONNECTED':'STANDBY'}}</span></div>
        <div class="term-kv"><span>Wallets DB</span><strong>${{obj.wallets_indexed != null ? obj.wallets_indexed.toLocaleString('en-US') : '–'}}</strong></div>
        <div class="term-kv"><span>Open LP / Val</span><strong>${{obj.open_count != null ? obj.open_count + ' · ' + fmtUsd(obj.open_value_usd) : 'Isi 0x di ⚙'}}</strong></div>
        <div class="term-kv"><span>7d PnL / Fee</span><strong>${{obj.pnl_7d_usd != null ? fmtUsd(obj.pnl_7d_usd, 1) + ' / ' + fmtUsd(obj.fee_7d_usd, 1) : '–'}}</strong></div>
        <div class="term-kv"><span>Alchemy RPC</span><strong>${{term.rpc_pct != null ? term.rpc_used + '/' + term.rpc_cap + ' (' + term.rpc_pct + '%)' : '0 / idle'}}</strong></div>
      </div>`;
  }}
  const dlmmTile = `
    <div class="term-box">
      <div class="term-head"><span class="term-title">Solana DLMM</span><span class="badge ${{dlmm.connected?'b-green':'b-neutral'}}">${{dlmm.connected?'CONNECTED':'STANDBY'}}</span></div>
      <div class="term-kv"><span>Review PnL</span><strong>${{dlmm.pnl_sol != null ? (dlmm.pnl_sol>=0?'+':'') + dlmm.pnl_sol + ' SOL' : '–'}}</strong></div>
      <div class="term-kv"><span>Win Rate / N</span><strong>${{dlmm.win_rate != null ? dlmm.win_rate + '% (' + dlmm.ladders_n + ')' : '–'}}</strong></div>
      <div class="term-kv"><span>Flips 24h</span><strong>${{dlmm.flips_24h ?? '–'}}</strong></div>
      <div class="term-kv"><span>Bankroll / Size</span><strong>${{dlmm.bankroll_sol ? dlmm.bankroll_sol + ' / ' + dlmm.default_size_sol + ' SOL' : '160 / 5 SOL'}}</strong></div>
    </div>`;
  const fundTile = `
    <div class="term-box">
      <div class="term-head"><span class="term-title">Fund IPS Cap</span><span class="badge ${{fund.connected?(fund.ips_over_cap?'b-red':'b-green'):'b-neutral'}}">${{fund.connected?(fund.ips_lp_status||'CONNECTED'):'STANDBY'}}</span></div>
      <div class="term-kv"><span>LP Aktif (≤10%)</span><strong>${{fund.active_lp_pct != null ? fund.active_lp_pct + '%' : '–'}}</strong></div>
      <div class="term-kv"><span>Crypto Core</span><strong>${{fund.crypto_core_pct != null ? fund.crypto_core_pct + '%' : '–'}}</strong></div>
      <div class="term-kv"><span>Safety Runway</span><strong>${{fund.safety_pct != null ? fund.safety_pct + '%' : '–'}}</strong></div>
      <div class="term-kv"><span>Stable Yield</span><strong>${{fund.stable_pct != null ? fund.stable_pct + '%' : '–'}}</strong></div>
    </div>`;
  const br = DATA.bond_regime || {{}};
  const brBadge = br.tone === 'red' ? 'b-red' : br.tone === 'green' ? 'b-green' : br.tone === 'amber' ? 'b-amber' : 'b-neutral';
  const bondTile = `
    <div class="term-box">
      <div class="term-head"><span class="term-title">🏛 Bond Regime</span><span class="badge ${{brBadge}}">${{esc(br.label || 'STANDBY')}}</span></div>
      <div class="term-kv"><span>US 10Y / 5H</span><strong>${{br.us10y != null ? Number(br.us10y).toFixed(2) + '% / ' + (br.us10y_5d_bps != null ? (br.us10y_5d_bps >= 0 ? '+' : '') + br.us10y_5d_bps + 'bps' : '–') : '–'}}</strong></div>
      <div class="term-kv"><span>DXY / VIX</span><strong>${{br.dxy != null ? Number(br.dxy).toFixed(2) : '–'}} / ${{br.vix != null ? Number(br.vix).toFixed(1) : '–'}}</strong></div>
      <div class="term-kv"><span>LP Range</span><strong>${{esc(br.lp_range_advice || '–')}}</strong></div>
    </div>`;
  const exp = (alpha.expectancy) || (lpt.expectancy) || {{}};
  const pi = DATA.priced_in || {{}};
  const piLine = ['BTC', 'HYPE', 'SOL'].map(s => `${{s}} ${{pi[s]?.score != null ? Math.round(pi[s].score) : '–'}}`).join(' · ');
  const expBadge = exp.investor_a_trap ? 'b-red' : (exp.expectancy_usd > 0 ? 'b-green' : 'b-neutral');
  const expTile = `
    <div class="term-box">
      <div class="term-head"><span class="term-title">⚖ Expectancy &amp; EV</span><span class="badge ${{expBadge}}">${{esc(exp.verdict || 'NO DATA')}}</span></div>
      <div class="term-kv"><span>Payoff / Exp</span><strong>${{exp.trades_n ? (exp.payoff_ratio != null ? exp.payoff_ratio + 'x' : '–') + ' / ' + fmtUsd(exp.expectancy_usd, 1) : '–'}}</strong></div>
      <div class="term-kv"><span>Worst / Recov</span><strong>${{exp.trades_n ? exp.worst_loss_pct + '% / +' + exp.recovery_needed_pct + '%' : '–'}}</strong></div>
      <div class="term-kv"><span>Priced-In</span><strong>${{esc(piLine)}}</strong></div>
    </div>`;
  const bo = DATA.bottom_outliers || {{}};
  const boAny = ['BTC', 'HYPE', 'SOL'].some(s => bo[s]?.is_outlier_bottom);
  const boKnife = ['BTC', 'HYPE', 'SOL'].some(s => bo[s]?.knife_warning);
  const boBadge = boAny ? 'b-green' : (boKnife ? 'b-red' : 'b-neutral');
  document.getElementById('bottomMeta').innerHTML = `<span class="badge ${{boBadge}}">${{boAny ? 'OUTLIER HIT' : (boKnife ? 'FALLING KNIFE' : 'STANDBY')}}</span>`;
  document.getElementById('bottomGrid').innerHTML = !Object.values(bo).some(x => x?.score != null) ? lack('Skor bottom', 'holdings_deep') : ['BTC', 'HYPE', 'SOL'].map(s => {{
    const x = bo[s] || {{}}, sc = Math.max(0, Math.min(100, x.score ?? 0));
    return `<div class="kpi-tile"><div class="kpi-lbl">${{s}} · ${{sc}}/100</div><div class="range-track" style="margin:9px 0;overflow:hidden;"><div style="height:100%;width:${{sc}}%;background:var(--green);"></div></div><div style="font-size:13px;"><strong>${{esc(x.verdict || '–')}}</strong></div></div>`;
  }}).join('');
  const ar = (DATA.airdrop_radar && DATA.airdrop_radar.items) || [];
  const airdropTile = `
    <div class="term-box">
      <div class="term-head"><span class="term-title">🪂 Airdrop Alpha Radar</span><span class="badge b-green">TOP ${{ar.slice(0, 3).length}}</span></div>
      ${{ar.slice(0, 3).map(p => `<div class="term-kv"><span>${{esc(p.name)}}</span><strong>${{p.score}}/100 · ${{p.ann_fee_tvl_pct}}% fee/TVL</strong></div>`).join('') || '<div class="term-kv"><span>Status</span><strong>–</strong></div>'}}
    </div>`;
  if (!DATA.generated_at) {{ document.getElementById('termMeta').textContent = ''; document.getElementById('termGrid').innerHTML = lack('Data lokal Mac mini'); return; }}
  document.getElementById('termGrid').innerHTML = lpTile + evmTile('RH Terminal', rh) + evmTile('Elysium Term', ely) + dlmmTile + fundTile + bondTile + expTile + airdropTile;
  const tc = DATA.conclusions?.sections?.terminals;
  document.getElementById('termConclusion').innerHTML = tc ? `<strong>Status Harness &amp; 6H Sync:</strong> ${{esc(tc)}}` : '';
}}

function renderVenueSafety() {{
  const vs = DATA.venue_safety || {{}};
  const grid = document.getElementById('venueSafetyGrid');
  if (!grid) return;
  const pegEl = document.getElementById('vsUsdcPeg');
  const badgeEl = document.getElementById('vsOverallBadge');
  const dotEl = document.getElementById('vsDot');
  if (pegEl) {{
    pegEl.textContent = vs.usdc_price != null ? `USDC Peg: $${{Number(vs.usdc_price).toFixed(4)}}` : 'USDC Peg: –';
  }}
  if (!vs.venues?.length) vs.overall_status = '';
  const oTone = !vs.overall_status ? 'b-neutral' : vs.overall_tone === 'red' ? 'b-red' : vs.overall_tone === 'amber' ? 'b-amber' : 'b-green';
  if (badgeEl) {{
    badgeEl.className = 'badge ' + oTone;
    badgeEl.textContent = vs.overall_status || 'BELUM DICEK';
  }}
  if (dotEl) {{
    dotEl.className = 'dot ' + (!vs.overall_status ? 'dot-amber' : vs.overall_tone === 'red' ? 'dot-red' : vs.overall_tone === 'amber' ? 'dot-amber' : 'dot-green');
  }}
  const fmtTvl = u => u == null ? '–' : u >= 1e9 ? '$' + (u / 1e9).toFixed(2) + 'B' : '$' + (u / 1e6).toFixed(1) + 'M';
  const fmtChg = v => v == null ? '–' : (v >= 0 ? '+' : '') + Number(v).toFixed(1) + '%';
  const venues = vs.venues || [];
  if (!venues.length) {{
    grid.innerHTML = lack('Data venue', 'venue_safety');
    return;
  }}
  grid.innerHTML = venues.map(v => {{
    const bCls = v.tone === 'red' ? 'b-red' : v.tone === 'amber' ? 'b-amber' : 'b-green';
    const tv = v.tvl || {{}};
    const vlt = v.vault || {{}};
    const flags = [...(v.red_flags || []), ...(v.warnings || [])];
    const newsItems = (v.news && v.news.items) || [];
    const guide = (v.red_flag_guide || []).map(g => `<li style="margin:2px 0;">${{esc(g)}}</li>`).join('');
    return `
      <div class="term-box" style="${{v.tone === 'red' ? 'border-color:var(--red);' : v.tone === 'amber' ? 'border-color:var(--pill-amber-bar);' : ''}}">
        <div class="term-head">
          <span class="term-title">${{esc(v.name)}}</span>
          <span class="badge ${{bCls}}">${{esc(v.status)}}</span>
        </div>
        <div class="term-kv"><span>TVL Overall</span><strong>${{fmtTvl(tv.tvl_usd)}}</strong></div>
        <div class="term-kv"><span>1H / 7H / Z-Score</span><strong>${{fmtChg(tv.chg_1d_pct)}} / ${{fmtChg(tv.chg_7d_pct)}} / ${{tv.zscore_1d != null ? 'Z=' + (tv.zscore_1d >= 0 ? '+' : '') + tv.zscore_1d : 'Z=–'}}</strong></div>
        ${{vlt.apy != null ? `<div class="term-kv"><span>Vault (${{esc(vlt.pool_meta || vlt.symbol || 'USDC')}})</span><strong>${{fmtTvl(vlt.tvl_usd)}} · ${{vlt.apy}}% APY</strong></div>` : ''}}
        ${{(v.market || []).map(r => `<div class="term-kv"><span>${{esc(r.asset)}} terpakai ${{Number(r.utilization_pct).toFixed(1)}}%</span><strong>sisa ${{fmtUsd(r.available_usd)}} · APY ${{Number(r.supply_apy).toFixed(2)}}%</strong></div>`).join('')}}
        <div style="margin-top:8px;font-size:12.5px;line-height:1.45;color:${{v.tone === 'red' ? 'var(--red)' : v.tone === 'amber' ? 'var(--amber)' : 'var(--muted)'}};">
          <strong>Analisa:</strong> ${{esc(v.action)}}
          ${{flags.length ? '<div style="margin-top:4px;">' + flags.map(f => `<div>⚠ ${{esc(f)}}</div>`).join('') + '</div>' : ''}}
        </div>
        ${{newsItems.length ? `<div style="margin-top:6px;font-size:12px;border-top:1px solid var(--line);padding-top:5px;">
          <strong>Berita Terkait (${{newsItems.length}}):</strong>
          ${{newsItems.slice(0, 2).map(n => `<div style="margin-top:2px;"><a href="${{esc(n.link || '#')}}" target="_blank" rel="noopener" style="color:var(--ink);text-decoration:underline;">[${{esc(n.severity)}}] ${{esc(n.title)}}</a></div>`).join('')}}
        </div>` : ''}}
        <details style="margin-top:6px;font-size:12px;color:var(--muted);">
          <summary style="cursor:pointer;">Red-flag checklist (${{v.red_flag_guide?.length || 0}})</summary>
          <ul style="margin:4px 0 0 16px;padding:0;">${{guide}}</ul>
        </details>
      </div>`;
  }}).join('');
}}

function renderAll() {{
  if (!DATA) return;
  document.getElementById('deskTitle').textContent = DATA.settings?.desk_title || 'Week ahead · Holdings & LP Desk';
  document.getElementById('weekLabel').textContent = DATA.week_label || '–';
  document.getElementById('footerBrand').textContent = DATA.settings?.desk_brand || 'BOJJIFOMO';
  document.getElementById('footerDigest').textContent = DATA.footer_digest || '–';
  updateClock();
  renderAlerts();
  renderExecutive();
  renderHoldings();
  renderNvdaAndStocks();
  renderIhsg();
  renderPills();
  renderMacro();
  renderEtf();
  renderChains();
  setChainTab(CHAIN_TAB);
  renderVenueSafety();
  calcStress();
  renderTerminals();
  if (!STATIC_MODE) Hub.redraw();
}}

let snapTimer, snapBusy = false;
async function fetchSnapshot() {{
  if (STATIC_MODE || snapBusy) return;
  snapBusy = true; clearTimeout(snapTimer);
  try {{
    const res = await grab('/api/briefing', {{}}, 45000), x = await res.json();
    if (!res.ok) throw new Error(x.detail || 'HTTP ' + res.status);
    const fresh = x.built_at !== DATA.built_at || DESK_ERR; DESK_ERR = ''; DATA = x;
    if (fresh) {{ renderAll(); Hub.load(); }}
  }} catch (e) {{
    DESK_ERR = /Timeout|Abort/.test(e.name) ? 'server nggak menjawab dalam 45 detik' : e.name === 'TypeError' ? 'koneksi ke server putus' : e.message;
    if (!DATA.generated_at) renderAll();
  }}
  snapBusy = false;
  /* Cepat selama belum lengkap, santai kalau sudah. */
  const soon = !DATA.generated_at || DESK_ERR ? 5 : DATA.pending?.length ? 15 : Math.max(60, Number(DATA.ui_poll_sec || 300));
  snapTimer = setTimeout(() => document.hidden ? fetchSnapshot.late = true : fetchSnapshot(), soon * 1000);
}}
document.addEventListener('visibilitychange', () => {{ if (!document.hidden && fetchSnapshot.late) {{ fetchSnapshot.late = false; fetchSnapshot(); }} }});
async function triggerRefresh() {{
  if (STATIC_MODE) return;
  const icon = document.getElementById('refreshIcon'), btn = document.getElementById('btnRefresh');
  if (btn.disabled) return;
  btn.disabled = true;
  icon.classList.add('btn-spin');
  Hub.toast('Menarik semua data, bisa sekitar satu menit');
  try {{
    const [res] = await Promise.all([grab('/api/refresh', {{method: 'POST'}}, 90000), Hub.refresh().catch(() => {{}})]);
    if (!res.ok) throw new Error();
    DATA = await res.json(); DESK_ERR = '';
    renderAll();
    await Hub.load();
    Hub.toast('Data sudah diperbarui');
  }} catch (e) {{ Hub.toast('Refresh gagal. Data lama tetap dipakai.'); }}
  finally {{ icon.classList.remove('btn-spin'); btn.disabled = false; }}
}}
async function testTelegram() {{
  if (STATIC_MODE) {{ alert('Jalanin server Mac mini untuk kirim Telegram digest.'); return; }}
  const res = await grab('/api/alerts/test', {{method: 'POST'}}, 60000);
  const d = await res.json();
  alert(d.ok ? 'Digest berhasil dikirim ke Telegram!' : ('Telegram: ' + (d.detail || 'belum dikonfigurasi di ⚙ Settings')));
}}
async function submitCatalyst() {{
  const payload = {{
    kind: document.getElementById('catKind').value,
    when_label: document.getElementById('catWhen').value.trim(),
    title: document.getElementById('catTitle').value.trim(),
    detail: document.getElementById('catDetail').value.trim(),
    color: document.getElementById('catColor').value,
  }};
  if (!payload.when_label || !payload.title) {{ alert('Isi Waktu dan Judul Event dulu.'); return; }}
  if (STATIC_MODE) {{
    payload.id = Date.now();
    DATA.catalysts = (DATA.catalysts || []).concat([payload]);
    try {{ localStorage.setItem('desk_static_cats_v3', JSON.stringify(DATA.catalysts)); }} catch (e) {{}}
    document.getElementById('catWhen').value=''; document.getElementById('catTitle').value=''; document.getElementById('catDetail').value='';
    closeModal('catModal');
    renderNvdaAndStocks();
    renderPills();
    return;
  }}
  const res = await grab('/api/catalysts', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(payload) }}, 60000);
  if (res.ok) {{ document.getElementById('catWhen').value=''; document.getElementById('catTitle').value=''; document.getElementById('catDetail').value=''; closeModal('catModal'); await fetchSnapshot(); }}
}}
async function deleteCatalyst(id) {{
  if (STATIC_MODE) {{
    DATA.catalysts = (DATA.catalysts || []).filter(c => c.id !== id);
    try {{ localStorage.setItem('desk_static_cats_v3', JSON.stringify(DATA.catalysts)); }} catch (e) {{}}
    renderNvdaAndStocks();
    renderPills();
    return;
  }}
  const res = await grab(`/api/catalysts/${{id}}`, {{method: 'DELETE'}}, 60000);
  if (res.ok) await fetchSnapshot();
}}
async function submitSettings() {{
  const payload = {{
    desk_title: document.getElementById('setTitle').value,
    desk_brand: document.getElementById('setBrand').value,
    tg_chat_id: document.getElementById('setTgChat').value,
    fault_lp_url: document.getElementById('setFaultUrl').value,
    dlmm_wallet: document.getElementById('setDlmmWallet').value,
    evm_lp_wallet: document.getElementById('setEvmWallet').value,
    earnings_tickers: document.getElementById('setTickers').value,
    lp_terminal_dir: document.getElementById('setLpTermDir').value,
    lp_monthly_infra_usd: document.getElementById('setLpInfra').value,
    rh_wallet_db: document.getElementById('setRhDb').value,
    rh_terminal_dir: document.getElementById('setRhTerm').value,
    elysium_wallet_db: document.getElementById('setElyDb').value,
    elysium_terminal_dir: document.getElementById('setElyTerm').value,
    dlmm_data_dir: document.getElementById('setDlmmDir').value,
    fund_db: document.getElementById('setFundDb').value,
  }};
  const tok = document.getElementById('setTgToken').value.trim();
  if (tok) payload.tg_bot_token = tok;
  const res = await grab('/api/settings', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(payload) }}, 60000);
  if (res.ok) {{ closeModal('settingsModal'); await triggerRefresh(); }}
}}

{HUB_JS}
{TERM_JS}
(function init() {{
  const savedTheme = localStorage.getItem('desk_theme') || 'paper';
  document.documentElement.setAttribute('data-theme', savedTheme);
  document.getElementById('btnTheme').textContent = savedTheme === 'paper' ? '☾' : '☀';
  setView(STATIC_MODE ? 'full' : localStorage.getItem('desk_view2') || 'tabs');
  addEventListener('hashchange', () => {{ if (location.hash !== '#settings') route(); }});
  addEventListener('scroll', () => {{ const b = document.getElementById('navBar'); b.classList.toggle('stuck', window.scrollY > b.offsetTop - 1 && window.scrollY > 40); }}, {{passive: true}});
  loadStressSaved();
  if (STATIC_MODE) {{
    try {{
      const savedCats = JSON.parse(localStorage.getItem('desk_static_cats_v3') || 'null');
      if (Array.isArray(savedCats)) DATA.catalysts = savedCats;
    }} catch (e) {{}}
    for (const id of ['btnRefresh','btnSettings','btnTestTg']) {{
      const el = document.getElementById(id); if (el) el.style.display = 'none';
    }}
  }}
  renderAll();
  if (!STATIC_MODE) {{
    Hub.load();
    fetchSnapshot();
    if (location.hash) requestAnimationFrame(() => route());
  }}
  setInterval(updateClock, 1000);
  if (!STATIC_MODE && location.hash === '#settings') openModal('settingsModal');
}})();
</script>
</body>
</html>
"""
