"""dashboard.html: workstation analisa reversal, zona beli konfluensi, dan DCA BTC & HYPE.

Satu file HTML mandiri, tanpa server atau library eksternal, jalan offline di browser.
"""

from __future__ import annotations

import html
import json
from datetime import date

from cryptomonitor.cycle import ZONES, heat_score, value_score, zone_key
from cryptomonitor.cycle_report import ZONE_TEXT, heat_max
from cryptomonitor.lib import fmt_idr, fmt_number, fmt_pct, fmt_px, fmt_usd, fmt_win
from cryptomonitor.reversal import PHASE_NOTES, PHASES, reversal_score
from cryptomonitor.reversal_report import unified_analysis_rows

ZONE_ORDER = ["deep", "accumulate", "neutral", "trim", "trim_hard"]

_CSS = """
:root{
  color-scheme:light;
  --page:#f6f5f1;--surface:#ffffff;--surface2:#f0efe9;--ink:#121211;--ink2:#55534e;--muted:#88857d;
  --grid:#e4e2da;--axis:#c6c3b8;--border:rgba(18,18,17,.10);--border-strong:rgba(18,18,17,.22);
  --line:#121211;--accent:#16549c;--accent-bg:rgba(22,84,156,.09);
  --good:#157347;--good-bg:rgba(21,115,71,.10);
  --warn:#9a6700;--warn-bg:rgba(154,103,0,.11);
  --bad:#b42318;--bad-bg:rgba(180,35,24,.10);
  --z-deep:#184f95;--z-accumulate:#7eb0ec;--z-neutral:#dddcd4;--z-trim:#eba09e;--z-trim_hard:#c93434;
  --ov-wma:#157347;--ov-sma200:#9a6700;--ov-sma20:#2563eb;--ov-rp:#7c3aed;
}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]){
    color-scheme:dark;
    --page:#0e0f10;--surface:#161719;--surface2:#1e2023;--ink:#f1f0ec;--ink2:#b9b6ad;--muted:#7e7b73;
    --grid:#27292d;--axis:#3b3d42;--border:rgba(255,255,255,.10);--border-strong:rgba(255,255,255,.22);
    --line:#f1f0ec;--accent:#5ca4f5;--accent-bg:rgba(92,164,245,.14);
    --good:#3fb97c;--good-bg:rgba(63,185,124,.14);
    --warn:#e5a93c;--warn-bg:rgba(229,169,60,.14);
    --bad:#f0655d;--bad-bg:rgba(240,101,93,.14);
    --z-deep:#3987e5;--z-accumulate:#8dbcf2;--z-neutral:#33353a;--z-trim:#e89695;--z-trim_hard:#e34948;
    --ov-wma:#3fb97c;--ov-sma200:#e5a93c;--ov-sma20:#60a5fa;--ov-rp:#c084fc;
  }
}
:root[data-theme="dark"]{
  color-scheme:dark;
  --page:#0e0f10;--surface:#161719;--surface2:#1e2023;--ink:#f1f0ec;--ink2:#b9b6ad;--muted:#7e7b73;
  --grid:#27292d;--axis:#3b3d42;--border:rgba(255,255,255,.10);--border-strong:rgba(255,255,255,.22);
  --line:#f1f0ec;--accent:#5ca4f5;--accent-bg:rgba(92,164,245,.14);
  --good:#3fb97c;--good-bg:rgba(63,185,124,.14);
  --warn:#e5a93c;--warn-bg:rgba(229,169,60,.14);
  --bad:#f0655d;--bad-bg:rgba(240,101,93,.14);
  --z-deep:#3987e5;--z-accumulate:#8dbcf2;--z-neutral:#33353a;--z-trim:#e89695;--z-trim_hard:#e34948;
  --ov-wma:#3fb97c;--ov-sma200:#e5a93c;--ov-sma20:#60a5fa;--ov-rp:#c084fc;
}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:14.5px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased}
main{max-width:1120px;margin:0 auto;padding:24px 16px 56px}
.topbar{display:flex;flex-wrap:wrap;gap:12px 16px;align-items:flex-start;justify-content:space-between;margin-bottom:20px}
h1{font-size:23px;letter-spacing:-.02em;margin:0 0 4px}
h2{font-size:19px;letter-spacing:-.01em;margin:0}
h3{font-size:15px;margin:0 0 8px}
.sub{color:var(--ink2);margin:0;font-size:13.5px}
.ctx-strip{display:flex;flex-wrap:wrap;gap:8px 16px;font-size:13px;color:var(--ink2);margin-top:8px}
.ctx-strip strong{color:var(--ink);font-weight:600}
.theme-btn{font:inherit;font-size:13px;background:var(--surface);color:var(--ink);border:1px solid var(--border-strong);border-radius:8px;padding:6px 12px;cursor:pointer}
.theme-btn:hover{background:var(--surface2)}
.card{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:18px 20px;margin:0 0 24px;box-shadow:0 1px 3px rgba(0,0,0,.03)}
.head{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;justify-content:space-between;margin-bottom:10px}
.head-left{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 12px}
.price-big{font-size:22px;font-weight:700;font-variant-numeric:tabular-nums}
.dd-tag{font-size:13px;color:var(--ink2);font-variant-numeric:tabular-nums}
.badges{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.pill{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:600;letter-spacing:.01em}
.pill.good{background:var(--good-bg);color:var(--good)}
.pill.warn{background:var(--warn-bg);color:var(--warn)}
.pill.bad{background:var(--bad-bg);color:var(--bad)}
.pill.accent{background:var(--accent-bg);color:var(--accent)}
.pill.muted{background:var(--surface2);color:var(--ink2)}
.sw{width:10px;height:10px;border-radius:3px;display:inline-block;flex:none}
.phase-box{background:var(--surface2);border-radius:10px;padding:11px 14px;font-size:13.5px;color:var(--ink);margin:0 0 14px}
.phase-box .warn-line{color:var(--warn);font-size:13px;margin-top:6px;font-weight:500}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:0 0 16px}
.tile{background:var(--surface2);border:1px solid var(--border);border-radius:10px;padding:10px 12px}
.tile .lbl{color:var(--ink2);font-size:12px;display:block;margin-bottom:2px}
.tile b{display:block;font-size:18px;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.25}
.tile .sublbl{color:var(--ink2);font-size:12px;display:block;margin-top:2px}
.ctrl-bar{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:center;justify-content:space-between;margin:10px 0 8px}
.btn-group{display:flex;flex-wrap:wrap;gap:4px;align-items:center}
.btn-group button{font:inherit;font-size:12.5px;color:var(--ink2);background:none;border:1px solid var(--border);border-radius:6px;padding:4px 9px;cursor:pointer;transition:background .12s,border-color .12s}
.btn-group button:hover{background:var(--surface2)}
.btn-group button[aria-pressed="true"]{background:var(--surface2);color:var(--ink);border-color:var(--border-strong);font-weight:600}
.toggles{display:flex;flex-wrap:wrap;gap:6px 12px;font-size:12.5px;color:var(--ink2);align-items:center}
.toggles label{display:inline-flex;align-items:center;gap:5px;cursor:pointer;user-select:none}
.toggles input{accent-color:var(--accent);margin:0}
.legend{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;color:var(--ink2);margin:4px 0 8px}
.legend span{display:inline-flex;align-items:center;gap:5px}
.plot{position:relative;margin-top:4px}
.plot svg{display:block;width:100%;height:auto;touch-action:pan-y}
.tip{position:absolute;pointer-events:none;background:var(--surface);border:1px solid var(--border-strong);border-radius:10px;padding:9px 11px;font-size:12.5px;line-height:1.45;box-shadow:0 8px 24px rgba(0,0,0,.16);white-space:nowrap;display:none;z-index:10;font-variant-numeric:tabular-nums}
.tip b{display:block;margin-bottom:2px}
.axis text{fill:var(--muted);font-size:11px;font-variant-numeric:tabular-nums}
.tabs{display:flex;gap:4px;border-bottom:1px solid var(--grid);margin:18px 0 14px;overflow-x:auto}
.tabs button{font:inherit;font-size:13.5px;font-weight:500;color:var(--ink2);background:none;border:none;border-bottom:2px solid transparent;padding:8px 12px;cursor:pointer;white-space:nowrap}
.tabs button[aria-selected="true"]{color:var(--ink);border-bottom-color:var(--accent);font-weight:600}
.tab-panel{display:none}
.tab-panel.active{display:block}
.planner{background:var(--surface2);border:1px solid var(--border);border-radius:10px;padding:12px 14px;margin-top:14px}
.planner-bar{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;justify-content:space-between;margin-bottom:10px}
.planner-inputs{display:flex;flex-wrap:wrap;gap:10px;align-items:center;font-size:13px}
.planner-inputs input,.planner-inputs select{font:inherit;font-size:13px;background:var(--surface);color:var(--ink);border:1px solid var(--border-strong);border-radius:6px;padding:4px 8px}
.planner-inputs input[type="number"]{width:96px;font-variant-numeric:tabular-nums}
.blend-stat{font-size:13px;color:var(--ink2);font-variant-numeric:tabular-nums}
.blend-stat strong{color:var(--ink)}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13px;margin-top:6px}
th,td{padding:6px 8px;border-bottom:1px solid var(--grid);text-align:left;vertical-align:top}
th{color:var(--ink2);font-weight:600;font-size:12px;white-space:nowrap}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.now td{background:var(--accent-bg);font-weight:600}
tr.in-zone td{background:var(--good-bg)}
tr.trap-row td{color:var(--muted)}
.str-bar{display:inline-flex;align-items:center;gap:6px}
.str-track{width:46px;height:6px;background:var(--grid);border-radius:3px;overflow:hidden;display:inline-block}
.str-fill{height:100%;background:var(--accent);border-radius:3px}
.good-txt{color:var(--good);font-weight:600}
.bad-txt{color:var(--bad);font-weight:600}
.warn-txt{color:var(--warn);font-weight:600}
.note{color:var(--ink2);font-size:13px;margin:8px 0 0}
.topbar-right{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.master-tbl th:first-child,.master-tbl td:first-child{width:220px;color:var(--ink2);font-weight:500;white-space:nowrap}
.master-tbl th:not(:first-child){font-size:14px;color:var(--ink)}
.master-tbl tr.hl td{background:var(--surface2);color:var(--ink);font-weight:600}
footer{color:var(--ink2);font-size:12.5px;margin-top:20px;line-height:1.5}
@media (max-width:600px){
  .card{padding:14px 14px}
  .tiles{grid-template-columns:repeat(2,minmax(0,1fr))}
  .master-tbl th:first-child,.master-tbl td:first-child{white-space:normal;width:130px}
}
"""

_JS = r"""
const DATA = JSON.parse(document.getElementById('data').textContent);
const NS = 'http://www.w3.org/2000/svg';
const el = (n, a, p) => {
  const e = document.createElementNS(NS, n);
  for (const k in a) e.setAttribute(k, a[k]);
  if (p) p.appendChild(e);
  return e;
};
const fmtPx = v => '$' + (Math.abs(v) >= 1000
  ? Math.round(v).toLocaleString('id-ID')
  : v.toLocaleString('id-ID', {minimumFractionDigits: 2, maximumFractionDigits: 2}));
const fmtPct = v => {
  if (v === null || v === undefined) return '—';
  const s = (v * 100).toLocaleString('id-ID', {minimumFractionDigits: 1, maximumFractionDigits: 1});
  return (v > 0 ? '+' : '') + s + '%';
};
const fmtIdr = v => {
  if (v >= 1e9) return 'Rp ' + (v / 1e9).toLocaleString('id-ID', {maximumFractionDigits: 2}) + 'M';
  if (v >= 1e6) return 'Rp ' + (v / 1e6).toLocaleString('id-ID', {maximumFractionDigits: 2}) + 'jt';
  return 'Rp ' + Math.round(v).toLocaleString('id-ID');
};

// Live freshness pill (cek apakah update harian jalan)
const freshEl = document.getElementById('freshness-pill');
if (freshEl && DATA.generatedIso) {
  const hrs = Math.max(0, (Date.now() - Date.parse(DATA.generatedIso)) / 36e5);
  const ageTxt = hrs < 1 ? Math.round(hrs * 60) + ' mnt lalu'
    : (hrs < 48 ? hrs.toLocaleString('id-ID', {maximumFractionDigits: 1}) + ' jam lalu'
      : (hrs / 24).toLocaleString('id-ID', {maximumFractionDigits: 1}) + ' hari lalu');
  const h = DATA.health || {};
  const srcTxt = h.total ? ` · ${h.ok}/${h.total} sumber` : '';
  const hasFail = (h.failed || []).length > 0;
  if (hrs <= 26 && !hasFail) {
    freshEl.className = 'pill good';
    freshEl.textContent = 'Update harian OK · ' + ageTxt + srcTxt;
  } else if (hrs <= 48) {
    freshEl.className = 'pill warn';
    freshEl.textContent = (hasFail ? 'Sebagian sumber gagal' : 'Perlu update harian') + ' · ' + ageTxt + srcTxt;
  } else {
    freshEl.className = 'pill bad';
    freshEl.textContent = 'Data basi (' + ageTxt + ') — cek cron Mac mini';
  }
}

// Theme toggle
const themeBtn = document.getElementById('theme-toggle');
if (themeBtn) {
  const curDark = () => document.documentElement.dataset.theme === 'dark' ||
    (!document.documentElement.dataset.theme && matchMedia('(prefers-color-scheme:dark)').matches);
  const syncLbl = () => { themeBtn.textContent = curDark() ? 'Mode terang' : 'Mode gelap'; };
  syncLbl();
  themeBtn.addEventListener('click', () => {
    document.documentElement.dataset.theme = curDark() ? 'light' : 'dark';
    syncLbl();
  });
}

function drawChart(card, d, state) {
  const svg = card.querySelector('svg');
  const tip = card.querySelector('.tip');
  svg.textContent = '';
  const W = Math.max(300, card.querySelector('.plot').clientWidth);
  const small = W < 560;
  const L = 6, R = small ? 54 : 68, T = 12, PB = small ? 220 : 300;
  const SUB_TOP = PB + 20, SUB_H = small ? 72 : 86, SUB_BOT = SUB_TOP + SUB_H;
  const AX = SUB_BOT + 16;
  svg.setAttribute('viewBox', `0 0 ${W} ${AX + 6}`);

  const endMs = Date.parse(d.t[d.t.length - 1]);
  const from = state.days ? new Date(endMs - state.days * 864e5).toISOString().slice(0, 10) : d.t[0];
  let i0 = d.t.findIndex(t => t >= from);
  if (i0 < 0) i0 = 0;
  const n = d.t.length - i0;
  const x = i => L + (W - L - R) * (n > 1 ? (i - i0) / (n - 1) : 0);

  // Price bounds (include visible overlays / zones gently)
  let lo = Infinity, hi = 0;
  for (let i = i0; i < d.t.length; i++) {
    lo = Math.min(lo, d.c[i]);
    hi = Math.max(hi, d.c[i]);
    if (state.ovMa && d.wma[i]) { lo = Math.min(lo, d.wma[i]); hi = Math.max(hi, d.wma[i]); }
    if (state.ovRp && d.rp[i]) { lo = Math.min(lo, d.rp[i]); hi = Math.max(hi, d.rp[i]); }
  }
  const a = Math.log(Math.max(lo * 0.92, 1e-4));
  const b = Math.log(hi * 1.08);
  const y = v => T + (PB - T) * (1 - (Math.log(Math.max(v, 1e-4)) - a) / (b - a));

  // Clip main price plot
  const clipId = 'clip-' + card.dataset.asset;
  const defs = el('defs', {}, svg);
  const cp = el('clipPath', {id: clipId}, defs);
  el('rect', {x: L, y: T, width: W - L - R, height: PB - T}, cp);

  // Y grid & labels
  const ax = el('g', {class: 'axis'}, svg);
  const ticks = [];
  for (let e = -2; e < 7; e++) for (const m of [1, 2, 5]) {
    const v = m * 10 ** e;
    if (v >= lo * 0.92 && v <= hi * 1.08) ticks.push(v);
  }
  const keep = ticks.length > (small ? 5 : 7) ? ticks.filter((_, idx) => idx % 2 === 0) : ticks;
  for (const v of keep) {
    el('line', {x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: 'var(--grid)', 'stroke-width': 1}, ax);
    el('text', {x: W - R + 6, y: y(v) + 4}, ax).textContent = fmtPx(v);
  }

  // Shaded Confluence Buy Zones on price chart
  const mainG = el('g', {'clip-path': `url(#${clipId})`}, svg);
  if (state.ovZones && d.zones && d.zones.length) {
    for (const z of d.zones) {
      if (z.status === 'above') continue;
      const y1 = y(z.high), y2 = y(z.low);
      const col = z.warn ? 'var(--bad)' : (z.status === 'in_zone' ? 'var(--good)' : 'var(--accent)');
      const op = z.status === 'in_zone' ? 0.16 : 0.10;
      el('rect', {x: L, y: Math.min(y1, y2), width: W - L - R, height: Math.max(Math.abs(y2 - y1), 3), fill: col, 'fill-opacity': op}, mainG);
      el('line', {x1: L, x2: W - R, y1: y(z.mid), y2: y(z.mid), stroke: col, 'stroke-width': 1, 'stroke-dasharray': '4 3', 'stroke-opacity': 0.55}, mainG);
    }
  }

  // Helper to draw optional series line
  const drawLine = (arr, color, dash, width) => {
    let path = '', open = false;
    for (let i = i0; i < d.t.length; i++) {
      const v = arr[i];
      if (v === null || v === undefined || v <= 0) { open = false; continue; }
      path += (open ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(v).toFixed(1);
      open = true;
    }
    if (path) {
      const attrs = {d: path, fill: 'none', stroke: color, 'stroke-width': width || 1.4, 'stroke-opacity': 0.85};
      if (dash) attrs['stroke-dasharray'] = dash;
      el('path', attrs, mainG);
    }
  };
  if (state.ovMa) {
    drawLine(d.wma, 'var(--ov-wma)', '', 1.6);
    drawLine(d.s200, 'var(--ov-sma200)', '4 3', 1.3);
  }
  if (state.ovSma20) drawLine(d.s20, 'var(--ov-sma20)', '2 2', 1.2);
  if (state.ovRp) drawLine(d.rp, 'var(--ov-rp)', '5 3', 1.4);

  // Main Close Line
  let p = '';
  for (let i = i0; i < d.t.length; i++) p += (i === i0 ? 'M' : 'L') + x(i).toFixed(1) + ' ' + y(d.c[i]).toFixed(1);
  el('path', {d: p, fill: 'none', stroke: 'var(--line)', 'stroke-width': 1.9, 'stroke-linejoin': 'round'}, mainG);

  // Historical high-reversal markers
  if (state.ovMarks) {
    const thr = d.revStrong;
    let lastMark = -999;
    for (let i = i0; i < d.t.length; i++) {
      if (d.rv[i] >= thr && i - lastMark >= 14) {
        el('circle', {cx: x(i), cy: y(d.c[i]), r: small ? 2.6 : 3.2, fill: 'var(--good)', stroke: 'var(--surface)', 'stroke-width': 1}, mainG);
        lastMark = i;
      }
    }
  }
  const li = d.t.length - 1;
  el('circle', {cx: x(li), cy: y(d.c[li]), r: 4, fill: 'var(--line)', stroke: 'var(--surface)', 'stroke-width': 2}, svg);

  // Sub-panel frame
  el('line', {x1: L, x2: W - R, y1: SUB_TOP, y2: SUB_TOP, stroke: 'var(--grid)'}, ax);
  el('line', {x1: L, x2: W - R, y1: SUB_BOT, y2: SUB_BOT, stroke: 'var(--grid)'}, ax);

  if (state.sub === 'rev') {
    // Bottom 18px = cycle zone strip; upper part = Reversal Score bars
    const stripH = 16, barTop = SUB_TOP + 6, barBot = SUB_BOT - stripH - 6;
    let s = i0;
    for (let i = i0 + 1; i <= d.t.length; i++) {
      if (i === d.t.length || d.z[i] !== d.z[s]) {
        const x0 = x(s), x1 = i === d.t.length ? x(i - 1) : x(i);
        el('rect', {x: x0, y: SUB_BOT - stripH, width: Math.max(x1 - x0, 0.8), height: stripH, fill: 'var(--z-' + DATA.zones[d.z[s]].key + ')'}, svg);
        s = i;
      }
    }
    const bw = Math.max(1, (W - L - R) / Math.max(n, 1));
    for (let i = i0; i < d.t.length; i++) {
      if (d.rv[i] > 0) {
        const h = (d.rv[i] / d.rvMax) * (barBot - barTop);
        const col = d.rv[i] >= d.revStrong ? 'var(--good)' : (d.rv[i] >= 2 ? 'var(--accent)' : 'var(--axis)');
        el('rect', {x: x(i) - bw / 2, y: barBot - h, width: Math.max(bw, 1.2), height: h, fill: col, 'fill-opacity': 0.85}, svg);
      }
    }
    el('text', {x: W - R + 6, y: barTop + 8}, ax).textContent = 'Rev ' + d.rvMax;
    el('text', {x: W - R + 6, y: SUB_BOT - 4}, ax).textContent = 'Zona';
  } else if (state.sub === 'vol') {
    const ymin = 0.3, ymax = 2.0;
    const ys = v => SUB_TOP + 6 + (SUB_H - 12) * (1 - (Math.max(ymin, Math.min(ymax, v)) - ymin) / (ymax - ymin));
    el('rect', {x: L, y: ys(0.75), width: W - L - R, height: SUB_BOT - 6 - ys(0.75), fill: 'var(--good)', 'fill-opacity': 0.12}, svg);
    el('line', {x1: L, x2: W - R, y1: ys(0.75), y2: ys(0.75), stroke: 'var(--good)', 'stroke-dasharray': '4 3'}, svg);
    el('line', {x1: L, x2: W - R, y1: ys(1.0), y2: ys(1.0), stroke: 'var(--axis)', 'stroke-dasharray': '2 3'}, svg);
    let vp = '', open = false;
    for (let i = i0; i < d.t.length; i++) {
      const v = d.vr[i];
      if (v === null || v === undefined) { open = false; continue; }
      vp += (open ? 'L' : 'M') + x(i).toFixed(1) + ' ' + ys(v).toFixed(1);
      open = true;
    }
    if (vp) el('path', {d: vp, fill: 'none', stroke: 'var(--accent)', 'stroke-width': 1.5}, svg);
    el('text', {x: W - R + 6, y: ys(1.0) + 4}, ax).textContent = '1,0x';
    el('text', {x: W - R + 6, y: ys(0.75) + 4, fill: 'var(--good)'}, ax).textContent = '0,75x';
  } else if (state.sub === 'dd') {
    const ys = v => SUB_TOP + 6 + (SUB_H - 12) * Math.min(1, Math.max(0, v));
    el('line', {x1: L, x2: W - R, y1: ys(0.25), y2: ys(0.25), stroke: 'var(--accent)', 'stroke-dasharray': '3 3'}, svg);
    el('line', {x1: L, x2: W - R, y1: ys(0.50), y2: ys(0.50), stroke: 'var(--good)', 'stroke-dasharray': '3 3'}, svg);
    let dp = `M${x(i0).toFixed(1)} ${ys(0).toFixed(1)}`;
    for (let i = i0; i < d.t.length; i++) dp += `L${x(i).toFixed(1)} ${ys(d.dd[i]).toFixed(1)}`;
    dp += `L${x(li).toFixed(1)} ${ys(0).toFixed(1)}Z`;
    el('path', {d: dp, fill: 'var(--bad)', 'fill-opacity': 0.18, stroke: 'var(--bad)', 'stroke-width': 1.2}, svg);
    el('text', {x: W - R + 6, y: ys(0.25) + 4}, ax).textContent = '-25%';
    el('text', {x: W - R + 6, y: ys(0.50) + 4}, ax).textContent = '-50%';
  } else if (state.sub === 'rsi') {
    const ys = v => SUB_TOP + 6 + (SUB_H - 12) * (1 - v / 100);
    el('line', {x1: L, x2: W - R, y1: ys(30), y2: ys(30), stroke: 'var(--good)', 'stroke-dasharray': '3 3'}, svg);
    el('line', {x1: L, x2: W - R, y1: ys(70), y2: ys(70), stroke: 'var(--bad)', 'stroke-dasharray': '3 3'}, svg);
    const drawRsi = (arr, col, w) => {
      let rp = '', open = false;
      for (let i = i0; i < d.t.length; i++) {
        if (arr[i] === null || arr[i] === undefined) { open = false; continue; }
        rp += (open ? 'L' : 'M') + x(i).toFixed(1) + ' ' + ys(arr[i]).toFixed(1);
        open = true;
      }
      if (rp) el('path', {d: rp, fill: 'none', stroke: col, 'stroke-width': w}, svg);
    };
    drawRsi(d.rsi, 'var(--accent)', 1.2);
    drawRsi(d.wrsi, 'var(--warn)', 1.6);
    el('text', {x: W - R + 6, y: ys(70) + 4}, ax).textContent = '70';
    el('text', {x: W - R + 6, y: ys(30) + 4}, ax).textContent = '30';
  }

  // X Axis dates
  const span = (Date.parse(d.t[li]) - Date.parse(d.t[i0])) / 864e5;
  let last = '', lx = -99;
  for (let i = i0; i < d.t.length; i++) {
    const key = span > 1100 ? d.t[i].slice(0, 4) : d.t[i].slice(0, 7);
    if (key !== last && i > i0) {
      el('line', {x1: x(i), x2: x(i), y1: SUB_BOT, y2: SUB_BOT + 4, stroke: 'var(--axis)'}, ax);
      if (x(i) < W - R - 18 && x(i) > L + 18 && x(i) - lx >= 52) {
        lx = x(i);
        el('text', {x: x(i), y: AX, 'text-anchor': 'middle'}, ax).textContent = span > 1100 ? key : key.slice(5) + '/' + key.slice(2, 4);
      }
    }
    last = key;
  }

  // Interactive crosshair
  const ch = el('line', {y1: T, y2: SUB_BOT, stroke: 'var(--axis)', 'stroke-width': 1, visibility: 'hidden'}, svg);
  const dot = el('circle', {r: 4, fill: 'var(--line)', stroke: 'var(--surface)', 'stroke-width': 2, visibility: 'hidden'}, svg);
  const hit = el('rect', {x: L, y: T, width: W - L - R, height: SUB_BOT - T, fill: 'transparent'}, svg);
  const move = ev => {
    const r = svg.getBoundingClientRect();
    const px = (ev.clientX - r.left) / r.width * W;
    let i = Math.round(i0 + (px - L) / (W - L - R) * (n - 1));
    i = Math.max(i0, Math.min(li, i));
    ch.setAttribute('x1', x(i)); ch.setAttribute('x2', x(i)); ch.setAttribute('visibility', 'visible');
    dot.setAttribute('cx', x(i)); dot.setAttribute('cy', y(d.c[i])); dot.setAttribute('visibility', 'visible');
    const z = DATA.zones[d.z[i]];
    const vrTxt = d.vr[i] !== null ? d.vr[i].toLocaleString('id-ID', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + 'x' : 'n/a';
    const rsiTxt = d.rsi[i] !== null ? Math.round(d.rsi[i]) : 'n/a';
    const valExtra = d.asset === 'BTC'
      ? (d.mv[i] !== null ? `MVRV ${d.mv[i].toLocaleString('id-ID', {minimumFractionDigits: 2, maximumFractionDigits: 2})}` : '')
      : (d.pe[i] !== null ? `P/E ${d.pe[i].toLocaleString('id-ID', {minimumFractionDigits: 1, maximumFractionDigits: 1})}x` : '');
    tip.innerHTML =
      `<b>${d.t[i]} · ${fmtPx(d.c[i])}</b>` +
      `DD -${(d.dd[i] * 100).toLocaleString('id-ID', {minimumFractionDigits: 1, maximumFractionDigits: 1})}% · ` +
      `<span class="sw" style="background:var(--z-${z.key})"></span> ${z.name}` +
      `<br>Skor Reversal <b>${d.rv[i]}/${d.rvMax}</b> · Vol 20/60: ${vrTxt}` +
      `<br>RSI14: ${rsiTxt}${valExtra ? ' · ' + valExtra : ''} · Panas ${d.h[i]}/${d.hmax}`;
    tip.style.display = 'block';
    const tw = tip.offsetWidth, cx = x(i) / W * r.width;
    tip.style.left = Math.max(0, Math.min(r.width - tw, cx + (cx > r.width / 2 ? -tw - 14 : 14))) + 'px';
    tip.style.top = (small ? -4 : 10) + 'px';
  };
  hit.addEventListener('pointermove', move);
  hit.addEventListener('pointerdown', move);
  hit.addEventListener('pointerleave', () => {
    tip.style.display = 'none';
    ch.setAttribute('visibility', 'hidden');
    dot.setAttribute('visibility', 'hidden');
  });
}

function setupPlanner(card, d) {
  const input = card.querySelector('.budget-in');
  const modeSel = card.querySelector('.mode-in');
  const tbody = card.querySelector('.plan-body');
  const blendEl = card.querySelector('.blend-stat');
  if (!input || !tbody) return;
  const fx = DATA.fx || 16000;
  const curPx = d.c[d.c.length - 1];
  const targets = (d.zones || []).filter(z => z.status === 'below' && !z.warn)
    .sort((a, b) => b.strength - a.strength || b.mid - a.mid).slice(0, 2)
    .sort((a, b) => b.mid - a.mid);

  const renderPlan = () => {
    const jt = Math.max(0, parseFloat(input.value) || 0);
    const totalIdr = jt * 1e6;
    const mode = modeSel.value;
    let legs = [];
    if (mode === 'market' || targets.length === 0) {
      legs = [{lbl: 'Market sekarang', type: 'MARKET', px: curPx, share: 1.0, note: 'Eksekusi penuh jadwal 14 hari'}];
    } else if (mode === 'aggressive') {
      legs = [
        {lbl: 'Market sekarang', type: 'MARKET', px: curPx, share: 0.70, note: 'Mayoritas langsung masuk'},
        {lbl: 'Limit Zona #1', type: 'LIMIT', px: targets[0].mid, share: 0.30, note: targets[0].top},
      ];
    } else if (mode === 'conservative') {
      if (targets.length >= 2) {
        legs = [
          {lbl: 'Market sekarang', type: 'MARKET', px: curPx, share: 0.30, note: 'Posisi awal'},
          {lbl: 'Limit Zona #1', type: 'LIMIT', px: targets[0].mid, share: 0.40, note: targets[0].top},
          {lbl: 'Limit Zona #2', type: 'LIMIT', px: targets[1].mid, share: 0.30, note: targets[1].top},
        ];
      } else {
        legs = [
          {lbl: 'Market sekarang', type: 'MARKET', px: curPx, share: 0.40, note: 'Posisi awal'},
          {lbl: 'Limit Zona #1', type: 'LIMIT', px: targets[0].mid, share: 0.60, note: targets[0].top},
        ];
      }
    } else {
      // auto sesuai fase dari server
      legs = d.autoLegs.length ? d.autoLegs : [{lbl: 'Market sekarang', type: 'MARKET', px: curPx, share: 1.0, note: 'DCA rutin'}];
    }
    let totUsd = 0, totCoins = 0;
    tbody.innerHTML = legs.map(leg => {
      const idr = totalIdr * leg.share;
      const usd = idr / fx;
      const coins = leg.px > 0 ? usd / leg.px : 0;
      totUsd += usd; totCoins += coins;
      const dist = leg.px / curPx - 1;
      const coinFmt = coins >= 10 ? coins.toLocaleString('id-ID', {maximumFractionDigits: 3}) : coins.toLocaleString('id-ID', {maximumFractionDigits: 6});
      return `<tr>
        <td>${leg.lbl}</td>
        <td><span class="pill ${leg.type === 'MARKET' ? 'accent' : 'good'}">${leg.type}</span></td>
        <td class="n">${fmtPx(leg.px)}</td>
        <td class="n">${fmtPct(dist)}</td>
        <td class="n">${Math.round(leg.share * 100)}%</td>
        <td class="n">${fmtIdr(idr)}</td>
        <td class="n">${coinFmt} ${d.asset}</td>
        <td>${leg.note}</td>
      </tr>`;
    }).join('');
    if (totCoins > 0) {
      const avgPx = totUsd / totCoins;
      const save = avgPx / curPx - 1;
      blendEl.innerHTML = `Rata-rata harga jika semua limit kena: <strong>${fmtPx(avgPx)}</strong> (${fmtPct(save)} dari harga sekarang) · Total <strong>${totCoins.toLocaleString('id-ID', {maximumFractionDigits: totCoins >= 10 ? 3 : 6})} ${d.asset}</strong>`;
    } else {
      blendEl.textContent = 'Masukkan nominal budget IDR (juta) di sebelah kiri.';
    }
  };
  input.addEventListener('input', renderPlan);
  modeSel.addEventListener('change', renderPlan);
  renderPlan();
}

function setupEvidence(card, d) {
  const btns = card.querySelectorAll('.ev-horizons button');
  const tbody = card.querySelector('.ev-body');
  if (!btns.length || !tbody) return;
  const renderEv = h => {
    const rows = d.evidence[h] || [];
    tbody.innerHTML = rows.map(r => {
      const asym = r.asym !== null ? r.asym.toLocaleString('id-ID', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + 'x' : '—';
      const retCls = r.ret !== null ? (r.ret > 0 ? 'good-txt' : 'bad-txt') : '';
      const oosCell = d.asset === 'BTC' ? `<td class="n">${fmtPct(r.oos_ret)}</td><td class="n">${fmtPct(r.oos_mae)}</td>` : '';
      return `<tr class="${r.trap ? 'trap-row' : ''}">
        <td>${r.label}</td>
        <td class="n">${r.n}${r.n > 0 && r.n < 20 ? '†' : ''}</td>
        <td class="n">${r.win !== null ? Math.round(r.win * 100) + '%' : '—'}</td>
        <td class="n">${r.rev !== null ? Math.round(r.rev * 100) + '%' : '—'}</td>
        <td class="n ${retCls}">${fmtPct(r.ret)}</td>
        <td class="n">${fmtPct(r.mae)}</td>
        <td class="n">${fmtPct(r.mfe)}</td>
        <td class="n"><strong>${asym}</strong></td>
        ${oosCell}
      </tr>`;
    }).join('');
  };
  btns.forEach(b => b.addEventListener('click', () => {
    btns.forEach(x => x.setAttribute('aria-pressed', x === b));
    renderEv(b.dataset.h);
  }));
  const init = card.querySelector('.ev-horizons button[aria-pressed="true"]') || btns[0];
  renderEv(init.dataset.h);
}

document.querySelectorAll('.card[data-asset]').forEach(card => {
  const d = DATA.assets[card.dataset.asset];
  const state = {
    days: +(card.querySelector('.ranges button[aria-pressed="true"]')?.dataset.days || 0),
    sub: 'rev',
    ovZones: true,
    ovMa: true,
    ovSma20: false,
    ovRp: card.dataset.asset === 'BTC',
    ovMarks: true,
  };
  const redraw = () => drawChart(card, d, state);

  card.querySelectorAll('.ranges button').forEach(b => b.addEventListener('click', () => {
    card.querySelectorAll('.ranges button').forEach(x => x.setAttribute('aria-pressed', x === b));
    state.days = +b.dataset.days;
    redraw();
  }));
  card.querySelectorAll('.sub-switch button').forEach(b => b.addEventListener('click', () => {
    card.querySelectorAll('.sub-switch button').forEach(x => x.setAttribute('aria-pressed', x === b));
    state.sub = b.dataset.sub;
    redraw();
  }));
  card.querySelectorAll('.toggles input').forEach(cb => cb.addEventListener('change', () => {
    state[cb.dataset.ov] = cb.checked;
    redraw();
  }));
  card.querySelectorAll('.tabs button').forEach(tab => tab.addEventListener('click', () => {
    card.querySelectorAll('.tabs button').forEach(x => x.setAttribute('aria-selected', x === tab));
    card.querySelectorAll('.tab-panel').forEach(p => p.classList.toggle('active', p.dataset.panel === tab.dataset.tab));
  }));

  redraw();
  setupPlanner(card, d);
  setupEvidence(card, d);
  let w = card.clientWidth;
  addEventListener('resize', () => { if (card.clientWidth !== w) { w = card.clientWidth; redraw(); } });
});
"""


def _phase_tone(phase: str) -> str:
    if phase in ("confirmed_turn", "base_building"):
        return "good"
    if phase == "capitulation":
        return "accent"
    if phase == "falling_knife":
        return "warn"
    if phase == "overheated":
        return "bad"
    return "muted"


def _round_opt(val: float | None, digits: int) -> float | None:
    return None if val is None else round(val, digits)


def _series_payload(asset: str, cyc_block: dict, rev_block: dict | None, cfg: dict, start: date) -> dict:
    rev_map = {p.day: p for p in rev_block["points"]} if rev_block else {}
    out = {
        "asset": asset,
        "hmax": heat_max(asset, cfg),
        "rvMax": 6 if asset == "BTC" else 5,
        "revStrong": 4 if asset == "BTC" else 3,
        "t": [],
        "c": [],
        "z": [],
        "h": [],
        "v": [],
        "s": [],
        "dd": [],
        "rv": [],
        "vr": [],
        "rsi": [],
        "wrsi": [],
        "wma": [],
        "s200": [],
        "s20": [],
        "rp": [],
        "mv": [],
        "pe": [],
        "zones": [],
        "autoLegs": [],
        "evidence": {},
    }
    px_digits = 1 if asset == "BTC" else 3
    for point in cyc_block["points"]:
        if point.day < start:
            continue
        heat = heat_score(point, cfg)
        rp_pt = rev_map.get(point.day)
        r_score = reversal_score(rp_pt, cfg).score if rp_pt else 0
        realized = (point.close / point.mvrv) if (point.mvrv and point.mvrv > 0) else None
        out["t"].append(point.day.isoformat())
        out["c"].append(round(point.close, px_digits))
        out["z"].append(ZONE_ORDER.index(zone_key(point, cfg)))
        out["h"].append(heat.score)
        out["v"].append(value_score(point, cfg).score)
        out["s"].append(round(heat.sell_fraction * 100))
        out["dd"].append(round(point.drawdown, 4))
        out["rv"].append(r_score)
        out["vr"].append(_round_opt(rp_pt.vol_ratio if rp_pt else None, 3))
        out["rsi"].append(_round_opt(rp_pt.rsi14 if rp_pt else None, 1))
        out["wrsi"].append(_round_opt(rp_pt.wrsi14 if rp_pt else None, 1))
        out["wma"].append(_round_opt(point.sma1400, px_digits))
        out["s200"].append(_round_opt(point.sma200, px_digits))
        out["s20"].append(_round_opt(rp_pt.sma20 if rp_pt else None, px_digits))
        out["rp"].append(_round_opt(realized, px_digits))
        out["mv"].append(_round_opt(point.mvrv, 2))
        out["pe"].append(_round_opt(point.pe, 1))

    if rev_block:
        for z in rev_block["zones"]:
            out["zones"].append(
                {
                    "low": round(z.low, px_digits),
                    "high": round(z.high, px_digits),
                    "mid": round(z.mid, px_digits),
                    "strength": z.strength,
                    "status": z.status,
                    "warn": z.invalidation_warning,
                    "top": " + ".join(a.label for a in z.anchors[:2]),
                }
            )
        for leg in rev_block["plan"].legs:
            out["autoLegs"].append(
                {
                    "lbl": leg.label,
                    "type": leg.order_type.upper(),
                    "px": round(leg.price, px_digits),
                    "share": leg.share,
                    "note": leg.note,
                }
            )
        bt = rev_block["bt"]
        for h in bt.get("horizons", [90, 180, 365]):
            ev_rows = []
            for row in bt["rows"]:
                st = row["stats"][h]
                oos = row["oos"] if h == bt["primary"] else {"median": None, "mae": None}
                ev_rows.append(
                    {
                        "label": row["label"],
                        "trap": row["trap"],
                        "n": st["n"],
                        "win": _round_opt(st["win"], 3),
                        "rev": _round_opt(st["rev_prob"], 3),
                        "ret": _round_opt(st["median"], 4),
                        "mae": _round_opt(st["mae"], 4),
                        "mfe": _round_opt(st["mfe"], 4),
                        "asym": _round_opt(st["asymmetry"], 2),
                        "oos_ret": _round_opt(oos["median"], 4),
                        "oos_mae": _round_opt(oos["mae"], 4),
                    }
                )
            out["evidence"][str(h)] = ev_rows
    return out


def render_dashboard(bundle: dict) -> str:
    cfg = bundle["cfg"]
    cycle = bundle.get("cycle") or {}
    reversal = bundle.get("reversal") or {}
    live = bundle.get("live") or {}
    ctx = bundle.get("context") or {}
    start = date.fromisoformat(cfg["cycle"]["start"])

    health = bundle.get("health") or {}
    data = {
        "fx": ctx.get("fx"),
        "generatedIso": bundle.get("generated_iso"),
        "health": {
            "ok": health.get("ok", 0),
            "total": health.get("total", 0),
            "failed": health.get("failed") or [],
        },
        "zones": [{"key": key, "name": ZONES[key]} for key in ZONE_ORDER],
        "assets": {},
    }
    legend = "".join(
        f'<span><i class="sw" style="background:var(--z-{key})"></i>{html.escape(ZONES[key].capitalize())}</span>'
        for key in ZONE_ORDER
    )

    cards = []
    for asset in ("BTC", "HYPE"):
        cyc_block = cycle.get(asset)
        if not cyc_block:
            continue
        rev_block = reversal.get(asset)
        series = _series_payload(asset, cyc_block, rev_block, cfg, start)
        data["assets"][asset] = series

        point, heat, value = cyc_block["point"], cyc_block["heat"], cyc_block["value"]
        snap = live.get(asset)
        tranche_val = 0.0 if snap is None else float(snap["tranche"])
        tranche_str = "n/a" if snap is None else fmt_idr(tranche_val, 2)
        mult_str = "" if snap is None else fmt_number(snap["v2"].multiplier, 1).replace(",0", "") + "x dari dasar"
        if snap is not None and snap["v2"].invalidated:
            mult_str = "invalidation nyala"
        sell_str = "0%" if heat.sell_fraction <= 0 else fmt_number(heat.sell_fraction * 100, 0) + "%"

        # Reversal metrics
        if rev_block:
            rpt = rev_block["point"]
            rsc = rev_block["score"]
            plan = rev_block["plan"]
            phase_badge = f'<span class="pill {_phase_tone(rsc.phase)}">{html.escape(PHASES[rsc.phase])}</span>'
            phase_note = html.escape(PHASE_NOTES[rsc.phase])
            warn_html = "".join(f'<div class="warn-line">⚠ {html.escape(w)}</div>' for w in plan.warnings)
            rev_tile_main = f"{rsc.score} / {rsc.max_score}"
            rev_tile_sub = f"value {rsc.value_score} · reda {rsc.exhaustion_score}"
            if rpt.vol_ratio is not None:
                is_comp = rpt.vol_ratio < float(cfg["reversal"]["vol_compress_ratio"])
                vol_main = fmt_number(rpt.vol_ratio, 2) + "x"
                vol_sub = "REDA (< 0,75x)" if is_comp else "masih bergejolak (≥ 0,75x)"
            else:
                vol_main, vol_sub = "n/a", "vol 20H ÷ vol 60H"
            if asset == "BTC":
                val_main = f"MVRV {fmt_number(point.mvrv, 2)}" if point.mvrv is not None else "n/a"
                val_sub = (
                    f"persentil {fmt_number(point.mvrv_pct * 100, 0)}"
                    if point.mvrv_pct is not None
                    else ""
                )
                if point.sma1400:
                    val_sub += f" · 200WMA {fmt_pct(point.close / point.sma1400 - 1)}"
                micro_main = (
                    f"OI -{fmt_win(rpt.oi_dd30, 1)}" if rpt.oi_dd30 is not None else "n/a"
                )
                etf_s = fmt_usd(snap["feature"].etf_5d) if snap else "n/a"
                micro_sub = f"flush OI 30H · ETF 5H {etf_s}"
            else:
                val_main = f"P/E {fmt_number(point.pe, 1)}x" if point.pe is not None else "n/a"
                val_sub = (
                    f"yield {fmt_win(rpt.buyback_yield, 1)}/thn"
                    if rpt.buyback_yield is not None
                    else "valuasi holder"
                )
                inv = float(cfg["dca"]["hype_invalidation_close"])
                micro_main = f"{fmt_pct(point.close / inv - 1)} vs ${inv:.0f}"
                f7 = snap["feature"].funding_7d if snap else None
                micro_sub = f"batas invalidation · fund7H {fmt_pct(f7, 4) if f7 is not None else 'n/a'}"
        else:
            phase_badge = ""
            phase_note = html.escape(ZONE_TEXT[cyc_block["zone"]])
            warn_html = ""
            rev_tile_main, rev_tile_sub = "—", "—"
            vol_main, vol_sub = "—", "—"
            val_main, val_sub = "—", "—"
            micro_main, micro_sub = "—", "—"

        # Confluence zones table
        zone_rows = []
        if rev_block:
            max_str = max((z.strength for z in rev_block["zones"]), default=1)
            for z in rev_block["zones"]:
                cls = "in-zone" if z.status == "in_zone" else ""
                st_lbl = "DI DALAM ZONA" if z.status == "in_zone" else ("TARGET LIMIT" if z.status == "below" else "Di atas")
                if z.invalidation_warning:
                    st_lbl += " ⚠ <$60"
                st_cls = "good" if z.status == "in_zone" else ("bad" if z.invalidation_warning else ("accent" if z.status == "below" else "muted"))
                bar_w = int(round(z.strength / max(max_str, 1) * 100))
                anchors = "; ".join(html.escape(a.label) for a in z.anchors)
                zone_rows.append(
                    f'<tr class="{cls}"><td class="n">{fmt_px(z.low)} – {fmt_px(z.high)}</td>'
                    f'<td class="n">{fmt_pct(z.distance_pct)}</td>'
                    f'<td><span class="str-bar"><span class="str-track"><span class="str-fill" style="width:{bar_w}%"></span></span>{z.strength}</span></td>'
                    f'<td><span class="pill {st_cls}">{st_lbl}</span></td>'
                    f"<td>{anchors}</td></tr>"
                )

        # Complete level map
        lvl_rows = []
        placed = False
        for label, price, side in reversed(cyc_block["levels"]):
            if not placed and price < point.close:
                lvl_rows.append(
                    f'<tr class="now"><td class="n">{fmt_px(point.close)}</td><td class="n">0,0%</td><td>Harga sekarang</td><td>—</td></tr>'
                )
                placed = True
            lvl_rows.append(
                f'<tr><td class="n">{fmt_px(price)}</td><td class="n">{fmt_pct(price / point.close - 1)}</td>'
                f"<td>{html.escape(label)}</td><td>{html.escape(side)}</td></tr>"
            )
        if not placed:
            lvl_rows.append(
                f'<tr class="now"><td class="n">{fmt_px(point.close)}</td><td class="n">0,0%</td><td>Harga sekarang</td><td>—</td></tr>'
            )

        ranges = [("Semua", 0, False), ("4 thn", 1461, True), ("2 thn", 730, False), ("1 thn", 365, False), ("180 hr", 180, False)]
        if asset != "BTC":
            ranges = [("Semua", 0, True), ("1 thn", 365, False), ("180 hr", 180, False), ("90 hr", 90, False)]
        range_btns = "".join(
            f'<button type="button" data-days="{days}" aria-pressed="{"true" if on else "false"}">{name}</button>'
            for name, days, on in ranges
        )
        default_jt = round(tranche_val / 1e6, 2) if tranche_val > 0 else round(
            float(cfg["dca"]["btc_base_idr" if asset == "BTC" else "hype_base_idr"]) / 1e6, 2
        )
        primary_h = int(cfg["reversal"]["btc_primary_horizon" if asset == "BTC" else "hype_primary_horizon"])
        bounce_lbl = fmt_number(
            float(cfg["reversal"]["btc_bounce_target" if asset == "BTC" else "hype_bounce_target"]) * 100, 0
        ) + "%"
        ev_h_btns = "".join(
            f'<button type="button" data-h="{h}" aria-pressed="{"true" if h == primary_h else "false"}">{h}H</button>'
            for h in (90, 180, 365)
        )
        rp_toggle = (
            '<label><input type="checkbox" data-ov="ovRp" checked> Realized Price</label>'
            if asset == "BTC"
            else ""
        )
        oos_th = '<th class="n">OOS 2022+</th><th class="n">OOS MAE</th>' if asset == "BTC" else ""

        cards.append(
            f"""<section class="card" data-asset="{asset}">
<div class="head">
  <div class="head-left">
    <h2>{asset}</h2>
    <span class="price-big">{fmt_px(point.close)}</span>
    <span class="dd-tag">DD -{fmt_number(point.drawdown * 100, 1)}% dari ATH {fmt_px(point.ath)}{" · candle berjalan" if cyc_block["partial"] else ""}</span>
  </div>
  <div class="badges">
    {phase_badge}
    <span class="pill muted"><i class="sw" style="background:var(--z-{cyc_block["zone"]})"></i>{ZONES[cyc_block["zone"]]}</span>
  </div>
</div>

<div class="phase-box">{phase_note}{warn_html}</div>

<div class="tiles">
  <div class="tile"><span class="lbl">Beli Tranche 14H (v2)</span><b>{tranche_str}</b><span class="sublbl">{mult_str}</span></div>
  <div class="tile"><span class="lbl">Skor Reversal (v4)</span><b>{rev_tile_main}</b><span class="sublbl">{rev_tile_sub}</span></div>
  <div class="tile"><span class="lbl">Kompresi Volatilitas</span><b>{vol_main}</b><span class="sublbl">{vol_sub}</span></div>
  <div class="tile"><span class="lbl">Valuasi Struktural</span><b>{val_main}</b><span class="sublbl">{val_sub}</span></div>
  <div class="tile"><span class="lbl">Konteks Risiko / Aliran</span><b>{micro_main}</b><span class="sublbl">{micro_sub}</span></div>
  <div class="tile"><span class="lbl">Jual Siklus (Panas {heat.score}/{heat_max(asset, cfg)})</span><b>{sell_str}</b><span class="sublbl">value siklus {value.score}/4</span></div>
</div>

<div class="ctrl-bar">
  <div class="btn-group ranges">{range_btns}</div>
  <div class="btn-group sub-switch">
    <button type="button" data-sub="rev" aria-pressed="true">Skor Reversal + Zona</button>
    <button type="button" data-sub="vol" aria-pressed="false">Kompresi Vol 20/60</button>
    <button type="button" data-sub="dd" aria-pressed="false">Drawdown</button>
    <button type="button" data-sub="rsi" aria-pressed="false">RSI 14</button>
  </div>
</div>
<div class="toggles">
  <label><input type="checkbox" data-ov="ovZones" checked> Zona Beli Konfluensi</label>
  <label><input type="checkbox" data-ov="ovMa" checked> {"200WMA & " if asset == "BTC" else ""}200DMA</label>
  <label><input type="checkbox" data-ov="ovSma20"> 20DMA</label>
  {rp_toggle}
  <label><input type="checkbox" data-ov="ovMarks" checked> Titik Reversal Kuat (≥{"4" if asset == "BTC" else "3"})</label>
</div>
<div class="legend">{legend}</div>
<div class="plot"><svg role="img" aria-label="Grafik harga {asset} dengan zona konfluensi reversal"></svg><div class="tip"></div></div>

<div class="tabs" role="tablist">
  <button type="button" role="tab" data-tab="zones" aria-selected="true">Zona Beli &amp; Kalkulator Limit Ladder</button>
  <button type="button" role="tab" data-tab="evidence" aria-selected="false">Bukti Empiris Reversal (MAE vs MFE)</button>
  <button type="button" role="tab" data-tab="levels" aria-selected="false">Peta Semua Level Aturan</button>
</div>

<div class="tab-panel active" data-panel="zones">
  <div class="scroll">
    <table>
      <tr><th class="n">Pita Harga</th><th class="n">Jarak</th><th>Konfluensi</th><th>Status</th><th>Pilar Penopang</th></tr>
      {"".join(zone_rows)}
    </table>
  </div>
  <div class="planner">
    <div class="planner-bar">
      <div class="planner-inputs">
        <label>Budget DCA (Rp juta): <input type="number" class="budget-in" min="0" step="2.5" value="{default_jt}"></label>
        <label>Gaya eksekusi:
          <select class="mode-in">
            <option value="auto" selected>Otomatis sesuai fase ({html.escape(PHASES[rev_block["score"].phase]) if rev_block else "default"})</option>
            <option value="conservative">Konservatif (30% Market / 40% / 30% Limit)</option>
            <option value="aggressive">Agresif (70% Market / 30% Limit)</option>
            <option value="market">100% Market sekarang</option>
          </select>
        </label>
      </div>
      <div class="blend-stat"></div>
    </div>
    <div class="scroll">
      <table>
        <tr><th>Kaki Order</th><th>Tipe</th><th class="n">Target</th><th class="n">Jarak</th><th class="n">Porsi</th><th class="n">Alokasi</th><th class="n">Est. Koin</th><th>Alasan</th></tr>
        <tbody class="plan-body"></tbody>
      </table>
    </div>
  </div>
</div>

<div class="tab-panel" data-panel="evidence">
  <div class="ctrl-bar" style="margin-top:0">
    <span class="note" style="margin:0">Reversal = pantulan ≥ +{bounce_lbl}. MAE = median penurunan terdalam setelah beli (makin kecil makin aman). Baris pudar = jebakan TA klasik.</span>
    <div class="btn-group ev-horizons">{ev_h_btns}</div>
  </div>
  <div class="scroll">
    <table>
      <tr><th>Sinyal</th><th class="n">n</th><th class="n">Menang</th><th class="n">Rev ≥{bounce_lbl}</th><th class="n">Median</th><th class="n">MAE</th><th class="n">MFE</th><th class="n">Asimetri</th>{oos_th}</tr>
      <tbody class="ev-body"></tbody>
    </table>
  </div>
</div>

<div class="tab-panel" data-panel="levels">
  <div class="scroll">
    <table>
      <tr><th class="n">Harga</th><th class="n">Jarak</th><th>Level Aturan</th><th>Sisi</th></tr>
      {"".join(lvl_rows)}
    </table>
  </div>
</div>
</section>"""
        )

    fx_s = f"Rp {fmt_number(ctx['fx'], 0)}" if ctx.get("fx") else "n/a"
    dom_s = f"{fmt_number(ctx['dominance'], 1)}%" if ctx.get("dominance") is not None else "n/a"
    st_s = fmt_usd(ctx.get("stables")) if ctx.get("stables") is not None else "n/a"
    btc_rev = reversal.get("BTC")
    st_chg = (
        f" ({fmt_pct(btc_rev['point'].stables_chg30)} 30H)"
        if btc_rev and btc_rev["point"].stables_chg30 is not None
        else ""
    )

    master_assets, master_rows = unified_analysis_rows(bundle)
    master_card = ""
    if master_assets and master_rows:
        th_cells = "".join(f"<th>{html.escape(a)}</th>" for a in master_assets)
        tr_html = []
        for row in master_rows:
            cls = ' class="hl"' if row["highlight"] else ""
            tds = "".join(f"<td>{html.escape(row['values'][a])}</td>" for a in master_assets)
            tr_html.append(f"<tr{cls}><td>{html.escape(row['label'])}</td>{tds}</tr>")
        master_card = f"""<section class="card master-card">
<div class="head">
  <h2>1 Tabel Analisa Utama (BTC vs HYPE)</h2>
  <span class="sub">Semua keputusan inti, fase reversal, zona beli, limit ladder &amp; bukti historis dalam 1 tabel</span>
</div>
<div class="scroll">
  <table class="master-tbl">
    <tr><th>Analisa</th>{th_cells}</tr>
    {"".join(tr_html)}
  </table>
</div>
</section>"""

    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Analisa DCA &amp; Reversal BTC &amp; HYPE</title><style>{_CSS}</style></head><body><main>
<header class="topbar">
  <div>
    <h1>Monitor DCA &amp; Zona Reversal — BTC &amp; HYPE</h1>
    <p class="sub">Dibikin {html.escape(bundle["generated"])}. Aturan beli v2 &amp; siklus v3 tetap terkunci; lapisan v4 membantu membaca fase reversal dan peta limit beli.</p>
    <div class="ctx-strip">
      <span>USD/IDR <strong>{fx_s}</strong></span>
      <span>Dominasi BTC <strong>{dom_s}</strong></span>
      <span>Stablecoin <strong>{st_s}{st_chg}</strong></span>
    </div>
  </div>
  <div class="topbar-right">
    <span id="freshness-pill" class="pill muted">Cek status update...</span>
    <button type="button" id="theme-toggle" class="theme-btn">Mode gelap</button>
  </div>
</header>
{master_card}
{"".join(cards)}
<footer>Catatan analisa DCA pribadi, bukan saran investasi. Backtest dihitung tanpa melihat masa depan (dedupe 14 hari), namun sampel bear market tetap terbatas — terutama HYPE (~2 tahun). Baca <code>report.md</code> untuk rincian penuh termasuk uji acak dan jebakan indikator TA.</footer>
</main><script type="application/json" id="data">{payload}</script><script>{_JS}</script></body></html>
"""
