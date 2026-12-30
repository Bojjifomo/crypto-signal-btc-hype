"""Tab Terminal di halaman utama: baris perintah, layar aset, PORT, FUND, OPT, LIQ, FED, YLD, CORR. Layar FLOW, RRG, SIM, LPH ada di terminal_lab_ui.py."""

from .terminal_lab_ui import LAB_CSS, LAB_JS

TERM_CSS = r"""
/* --- Terminal --- */
.cmdbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.cmdbar form { position: relative; flex: 1 1 260px; }
.cmdbar form::before { content: "›"; position: absolute; left: 13px; top: 50%; transform: translateY(-54%); font: 800 19px var(--mono); color: var(--rule); }
.cmdbar .inp { padding-left: 32px; font: 700 15px var(--mono); }
.cmdbar .inp::placeholder { font-weight: 500; }
.cmdbar .btn[aria-pressed="true"] { background: var(--ink); color: var(--surface); border-color: var(--ink); }
.cmdbar .btn { font-family: var(--mono); font-weight: 700; }
#term { display: flex; flex-direction: column; gap: 16px; }
#term[aria-busy="true"] { opacity: .6; }
.t-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 14px; }
.t-head .sym { font-size: 24px; font-weight: 800; letter-spacing: -.02em; } .t-head .px { font: 800 28px/1.1 var(--mono); letter-spacing: -.04em; }
.t-head .chg { font: 700 15px var(--mono); } .t-head .tools { margin-left: auto; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; align-self: center; }
.stats { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 9px; margin-top: 14px; }
@media (max-width: 1080px) { .stats { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 600px) { .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.stat { background: var(--surface-alt); border: 1px solid var(--border); border-radius: 12px; padding: 9px 12px; min-width: 0; }
.stat span { display: block; font-size: 12px; font-weight: 650; color: var(--ink-3); } .stat b { display: block; font: 780 16px/1.4 var(--mono); letter-spacing: -.03em; overflow-wrap: anywhere; } .stat small { display: block; font-size: 12px; color: var(--ink-3); }
.t-main { display: grid; grid-template-columns: minmax(0, 1fr) 316px; gap: 16px; }
.t-three { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
@media (max-width: 1000px) { .t-main { grid-template-columns: minmax(0, 1fr); } .t-three { grid-template-columns: minmax(0, 1fr); } }
.t-chart { display: flex; flex-direction: column; } #candles { flex: 1 1 430px; min-height: 430px; position: relative; overflow: hidden; } @media (max-width: 600px) { #candles { flex-basis: 320px; min-height: 320px; } }
.legend { display: flex; flex-wrap: wrap; gap: 4px 14px; font: 12.5px var(--mono); color: var(--ink-3); min-height: 19px; margin-bottom: 6px; }
.legend i { display: inline-block; width: 9px; height: 9px; border-radius: 2px; margin-right: 5px; }
.ob { font: 600 12.5px/23px var(--mono); } .ob div { display: flex; justify-content: space-between; padding: 0 8px; position: relative; margin-bottom: 1px; }
.ob div i { position: absolute; right: 0; top: 0; bottom: 0; opacity: .15; border-radius: 3px 0 0 3px; } .ob .bid i { background: var(--green); } .ob .ask i { background: var(--red); }
.ob .bid span:first-child { color: var(--green); } .ob .ask span:first-child { color: var(--red); }
.ob .mid { border-block: 1px solid var(--border); margin: 5px 0; padding-block: 3px; font-weight: 750; }
.balance { height: 9px; display: flex; gap: 2px; margin: 9px 0 5px; } .balance i { border-radius: 3px; min-width: 2px; }
.t-sub { font-size: 13px; font-weight: 700; margin: 15px 0 6px; display: flex; justify-content: space-between; gap: 8px; } .t-sub:first-child { margin-top: 0; } .t-sub span { font-family: var(--mono); }
.read.green { border-left: 4px solid var(--rule); } .read.red { border-left: 4px solid var(--red); } .read.amber { border-left: 4px solid var(--pill-amber-bar); }
.lnk { white-space: nowrap; border: 0; background: none; padding: 0; font: inherit; font-weight: 700; color: var(--blue); cursor: pointer; } .lnk:hover { text-decoration: underline; }
.ladder { display: grid; grid-template-columns: minmax(0, 1fr) 84px minmax(0, 1fr); gap: 3px 8px; font: 600 12.5px/20px var(--mono); align-items: center; }
.ladder .c, .ladder .p { display: flex; align-items: center; gap: 7px; } .ladder .p { flex-direction: row-reverse; }
.ladder i { height: 13px; flex: 0 1 auto; min-width: 1px; } .ladder .c i { background: var(--green); border-radius: 0 3px 3px 0; } .ladder .p i { background: var(--red); border-radius: 3px 0 0 3px; }
.ladder .k { text-align: center; } .ladder .k.here { background: var(--ink); color: var(--surface); border-radius: 6px; }
#term [hidden] { display: none !important; }
.share { display: flex; align-items: center; justify-content: flex-end; gap: 7px; } .share i { height: 8px; border-radius: 3px; background: var(--blue); flex: none; } .share span { min-width: 4ch; }
#term td small { color: var(--ink-3); } .port-form .btns { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.port-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 8px 0; border-top: 1px solid var(--border); font-size: 13.5px; } .port-row > span:first-child { min-width: 0; overflow-wrap: anywhere; } .port-row small { color: var(--ink-3); } .port-row .btns { display: flex; gap: 6px; flex: none; }
.odds { display: flex; gap: 2px; height: 24px; margin: 6px 0 3px; font: 700 12px/24px var(--mono); color: var(--surface); } .odds i { font-style: normal; overflow: hidden; text-align: center; border-radius: 4px; min-width: 3px; }
.odds .cut { background: var(--green); } .odds .hold { background: var(--ink-3); } .odds .hike { background: var(--red); }
.meet { padding: 11px 0; border-top: 1px solid var(--border); font-size: 13.5px; } .meet:first-of-type { border-top: 0; } .meet .row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 2px 12px; } .meet small { color: var(--ink-3); font-size: 12.5px; }
.key { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: 13px; color: var(--ink-2); margin-bottom: 10px; } .key i { display: inline-block; width: 18px; height: 0; border-top: 3px solid; vertical-align: middle; margin-right: 6px; } .key .sq { width: 11px; height: 11px; border: 0; border-radius: 3px; }
.curve { position: relative; height: 230px; } .curve svg { position: absolute; left: 0; top: 0; width: calc(100% - 52px); height: 100%; overflow: visible; } .curve .ch-y { right: 0; left: auto; } .curve .hit { position: absolute; top: 0; bottom: 0; transform: translateX(-50%); } .curve .hit:hover { background: var(--border); opacity: .45; }
.curve-x { position: relative; height: 20px; font: 12px var(--mono); color: var(--ink-3); } .curve-x span { position: absolute; transform: translateX(-50%); top: 5px; }
.cmx { border-collapse: separate; border-spacing: 2px; width: 100%; font: 650 13px var(--mono); } .cmx th { font: 700 12px var(--sans); color: var(--ink-2); padding: 5px 6px; text-align: center; } .cmx tbody th { text-align: left; }
.cmx td { padding: 0; text-align: center; border-radius: 6px; } .cmx button { font: inherit; color: var(--ink); background: none; border: 0; width: 100%; min-width: 46px; min-height: 38px; cursor: pointer; border-radius: 6px; } .cmx button.weak { color: var(--ink-3); font-weight: 500; } .cmx button[aria-pressed="true"] { outline: 2px solid var(--ink); } .cmx .self { color: var(--ink-3); }
.cmx tr > :first-child { position: sticky; left: 0; z-index: 1; background: var(--surface); }
@media (max-width: 780px) { .cmx button { min-height: 44px; } }
.liqbars { display: flex; align-items: center; height: 170px; gap: 3px; } .liqbars div { flex: 1; height: 100%; display: flex; flex-direction: column; min-width: 0; }
.liqbars span { flex: 1; display: flex; } .liqbars span:first-child { align-items: flex-end; border-bottom: 1px solid var(--ink-3); } .liqbars i { width: 100%; border-radius: 2px; }
@media (max-width: 600px) { .cmdbar { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); } .cmdbar form { grid-column: 1 / -1; } }
@media (max-width: 780px) { .t-head .seg button { min-width: 46px; } .lnk { min-height: 44px; min-width: 44px; text-align: left; } }
""" + LAB_CSS

TERM_TAB = """
  <section class="card">
    <div class="card-head"><div class="card-kicker"><span class="dot dot-green"></span> TERMINAL</div><div class="card-meta" id="term-age"></div></div>
    <div class="cmdbar">
      <form id="term-form"><input class="inp" id="term-in" list="term-list" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="Kode, koin, atau kontrak" aria-label="Kode terminal"><datalist id="term-list"></datalist></form>
      <button class="btn" data-go="BTC">BTC</button><button class="btn" data-go="HYPE">HYPE</button><button class="btn" data-go="SOL">SOL</button><button class="btn" data-go="ETH">ETH</button>
      <button class="btn" data-go="PORT" title="Portofolio dan P&amp;L lo">PORT</button><button class="btn" data-go="FUND" title="Funding antar bursa">FUND</button><button class="btn" data-go="OPT" title="Opsi Deribit">OPT</button><button class="btn" data-go="LIQ" title="Likuidasi OKX">LIQ</button>
      <button class="btn" data-go="FED" title="Peluang keputusan The Fed">FED</button><button class="btn" data-go="YLD" title="Yield US Treasury">YLD</button><button class="btn" data-go="CORR" title="Korelasi antar aset">CORR</button>
      <button class="btn" data-go="FLOW" title="Duit lagi masuk ke mana">FLOW</button><button class="btn" data-go="RRG" title="Siapa yang lagi kuat">RRG</button><button class="btn" data-go="SIM" title="Kalau BTC turun, lo gimana">SIM</button><button class="btn" data-go="ASIM" title="Berapa yang boleh dibeli, jual di mana">ASIM</button><button class="btn" data-go="LPH" title="LP lo dibanding HODL">LPH</button>
    </div>
  </section>
  <div id="term" aria-live="off"></div>
"""

TERM_JS = r"""
const Term = (() => {
"use strict";
const $ = (id) => document.getElementById(id), ok = Number.isFinite;
const { usd, money, pct, n, sign, badge, table, none, head, ago, put, story, copy, forget } = Hub.ui;
const FUNCS = { PORT: "Portofolio dan P&L lo", FUND: "Funding antar bursa", OPT: "Opsi Deribit", LIQ: "Likuidasi OKX", FED: "Peluang keputusan The Fed", YLD: "Yield US Treasury", CORR: "Korelasi antar aset", FLOW: "Duit lagi masuk ke mana", RRG: "Siapa yang lagi kuat", SIM: "Simulasi harta lo", ASIM: "Berapa yang boleh dibeli", LPH: "LP lo dibanding HODL", CARI: "Cari koin, token, atau kontrak" };
const ARGS = { OPT: "BTC", SIM: "-30,0,30", LPH: "90", CARI: "BTC" }, SHAPE = { OPT: /^[A-Z]+$/, SIM: /^(EP:[\d-]+|-?\d+(\.\d+)?(,-?\d+(\.\d+)?){0,2})$/, LPH: /^\d+$/, CARI: /^.{2,80}$/ };
const TFS = ["15m", "1h", "4h", "1d"], TFNAME = { "15m": "15M", "1h": "1J", "4h": "4J", "1d": "1H" };
let symbols = ["BTC", "HYPE", "SOL", "ETH"], cur = null, d = null, seq = 0, timer, fullAt = 0, chart = null, lib = null, expiry = null, sort = "oi", port = null, portAt = 0, span = "month", pair = ["BTC", "NASDAQ"], win = "90";
const day = (t) => new Date(t * 1000).toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "2-digit" });
const at = (t) => new Date(t * 1000).toLocaleString("id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const go = (s) => '<button type="button" class="lnk" data-go="' + esc(s) + '">' + esc(s) + "</button>";
const stat = (k, v, note = "", c = "") => '<div class="stat"><span>' + esc(k) + '</span><b class="' + c + '">' + esc(v) + "</b><small>" + esc(note) + "</small></div>";
const down = (what) => none(what + " lagi nggak kebaca. Dicoba lagi otomatis.");
const api = async (path) => { const r = await grab("/api/term/" + path, {}, path.startsWith("tick") ? 10000 : 45000); if (!r.ok) throw Error((await r.json().catch(() => ({}))).error || "gagal"); return r.json(); };

const search = (text) => { const q = String(text).replace(/[^\p{L}\p{N}_ .-]/gu, " ").trim().replace(/\s+/g, " "); return q.length >= 2 && q.length <= 80 ? { code: "CARI", arg: q } : null; };
/* "BTC 4h", "opt eth", "$HYPE" jadi {code, arg}. Null kalau kodenya nggak ada. */
function parse(text) {
  const free = String(text).trim().match(/^cari\s+(.+)$/i); if (free) return search(free[1]);
  let [a, b = ""] = String(text).trim().replace(/^\$/, "").split(/[\s/]+/); if (!a) return null;
  if (FUNCS[a.toUpperCase()]) { a = a.toUpperCase(); b = b.toUpperCase(); return ARGS[a] && b && !SHAPE[a].test(b) ? null : { code: a, arg: ARGS[a] ? (a === "SIM" ? b.toLowerCase() : b) : "" }; }
  const s = symbols.find((x) => x.toUpperCase() === a.toUpperCase()) || symbols.find((x) => x.toUpperCase() === "K" + a.toUpperCase()); if (!s) return null;
  b = b.toLowerCase(); if (b && !TFS.includes(b)) return null; return { code: s, arg: b };
}
const go2 = (text) => { const first = String(text).trim().split(/[\s/]+/)[0].toUpperCase(), c = parse(text) || (FUNCS[first] ? null : search(text)); if (!c) { Hub.toast("Perintah “" + text + "” belum lengkap. Contoh: HYPE, BTC 4h, OPT ETH, atau CARI pepe."); return false; } const h = "#go/" + c.code + (c.arg ? "/" + (c.code === "CARI" ? encodeURIComponent(c.arg) : c.arg) : ""); if (location.hash === h) route(); else location.hash = h; return true; };

/* Dipanggil router. Tanpa argumen: buka layar terakhir. */
function open(code, arg) {
  if (STATIC_MODE) return;
  code = code || cur?.code || "BTC"; if (!FUNCS[code]) arg = TFS.includes(arg) ? arg : cur?.tf || "1h"; else arg = ARGS[code] ? arg || (cur?.code === code ? cur.arg : ARGS[code]) : "";
  const same = cur && cur.code === code && cur.arg === arg; cur = { code, arg, tf: FUNCS[code] ? cur?.tf : arg };
  document.querySelectorAll(".cmdbar [data-go]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.go === code));
  if (same && d) return beat(true);
  if (!d || (d.kind === "asset" ? d.symbol !== code : d.kind !== code.toLowerCase() || code === "OPT" || code === "CARI")) { dropChart(); expiry = null; $("term").innerHTML = '<section class="card">' + none({ LIQ: "Menarik likuidasi 24 jam. Pertama kali bisa sekitar 10 detik.", FLOW: "Menarik data aliran dana dan ngetes sinyalnya. Pertama kali bisa sekitar 10 detik.", LPH: "Membaca posisi LP lo. Pertama kali bisa setengah menit." }[code] || "Menarik data " + code + "…") + "</section>"; d = null; }
  $("term").setAttribute("aria-busy", "true"); full();
}
async function full() {
  const t = ++seq, c = cur; clearTimeout(timer); if (d && Date.now() / 1000 - d.ts > 90) $("term-age").textContent = "memperbarui…";
  try {
    const x = await api("screen?code=" + encodeURIComponent(c.code) + "&arg=" + encodeURIComponent(c.arg)); if (t !== seq) return;
    d = x; fullAt = Date.now(); if (SLOW[x.kind] && (x.missing?.length || Object.values(x.parts || {}).some((p) => p.state === "lambat"))) fullAt -= SLOW[x.kind] - 30000; if (x.kind === "port") { port = x; portAt = fullAt; mine(); } else loadPort(); draw();
  } catch (e) {
    if (t !== seq) return;
    if (!d) $("term").innerHTML = '<section class="card">' + none(e.message === "unknown_code" ? "Kode " + c.code + " " + c.arg + " nggak ada datanya." : "Sumber data nggak menjawab. Dicoba lagi otomatis.") + "</section>";
    else $("term-age").innerHTML = '<span class="warn">Gagal update, ini data ' + esc(ago(d.ts)) + "</span>";
    fullAt = Date.now() - (e.message === "unknown_code" ? 0 : 45000);
  }
  $("term").setAttribute("aria-busy", "false"); next();
}
const next = () => { clearTimeout(timer); timer = setTimeout(beat, 4000); };
/* Harga dan order book tiap 4 detik, sisanya tiap menit, cuma kalau tab ini lagi kelihatan. */
async function beat(now) {
  clearTimeout(timer); if (!cur || document.hidden || !$("term").offsetParent) return;
  if (!d || Date.now() - fullAt > (SLOW[d.kind] || 60000)) return full();
  if (d.kind !== "asset") return next();
  const t = seq;
  try {
    const x = await api("tick?s=" + d.symbol + "&tf=" + d.tf); if (t !== seq || !d) return;
    if (x.market) d.market = x.market; if (x.book) d.book = x.book; d.ts = x.ts;
    if (chart) for (const b of x.candles) chart.add(b);
    header(); bookCard(); age();
  } catch { if (t === seq) $("term-age").innerHTML = '<span class="warn">Harga berhenti update, dicoba lagi</span>'; }
  if (t === seq) next();
}
const age = () => ($("term-age").textContent = "update " + new Date(d.ts * 1000).toLocaleTimeString("id-ID"));

function draw() {
  age();
  if (d.kind === "asset") return drawAsset();
  dropChart();
  if (d.kind === "port") portScreen(); else if (d.kind === "sim") simScreen(); else if (d.kind === "asim") asimScreen(); else if (LAB[d.kind]) $("term").innerHTML = LAB[d.kind](); else if (d.kind === "cari") $("term").innerHTML = found(); else if (d.kind === "fund") $("term").innerHTML = fund(); else if (d.kind === "opt") $("term").innerHTML = opt(); else if (d.kind === "fed") $("term").innerHTML = fed(); else if (d.kind === "yld") $("term").innerHTML = yld(); else if (d.kind === "corr") $("term").innerHTML = corr(); else $("term").innerHTML = liq();
}

/* ---------- Layar aset ---------- */
const SHELL = '<section class="card" id="ta-head"></section><div class="t-main"><section class="card t-chart"><div class="legend" id="ta-leg"></div><div id="candles"></div></section><section class="card" id="ta-book"></section></div>' +
  '<section class="card" id="ta-reads"></section><div class="t-three"><section class="card" id="ta-deriv"></section><section class="card" id="ta-flow"></section><section class="card" id="ta-fund"></section></div><div class="t-main"><section class="card" id="ta-news"></section><section class="card" id="ta-plan"></section></div>';
function drawAsset() {
  if (!$("ta-head")) { forget("ta-"); $("term").innerHTML = SHELL; }
  header(); bookCard();
  const m = d.market, s = d.stats, v = d.venues, o = d.options, h = Hub.holding(d.symbol), f = d.flow || {};
  put("ta-reads", head("BACAAN PASAR", "violet", '<button class="btn" type="button" data-term="copy">Salin buat agent</button>') + (d.reads.length ? '<div class="reads">' + d.reads.map((r) => '<article class="read ' + esc(r.tone) + '"><h3>' + esc(r.title) + "</h3><p>" + esc(r.text) + "</p></article>").join("") + "</div>" : none("Belum ada yang menonjol dari posisi pasar.")) +
    '<p class="note">Aturan tetap dari funding, OI, opsi, dan likuidasi. Belum di-backtest, dan nggak mengubah aturan DCA v2.</p>');
  put("ta-deriv", head("FUNDING", "blue", "disetahunkan") + (v ? '<div class="t-sub"><span style="font-family:inherit">Perkiraan berikutnya</span></div>' + [["Hyperliquid", v.hl], ["Binance", v.binance], ["Bybit", v.bybit]].filter(([, x]) => ok(x)).map(([k, x]) => '<div class="kv"><span>' + k + '</span><strong class="' + (x > 25 ? "down" : x < 0 ? "up" : "") + '">' + pct(x) + "</strong></div>").join("") + (ok(v.binance) || ok(v.bybit) ? "" : '<p class="note">Funding Binance dan Bybit buat ' + esc(d.symbol) + " nggak tersedia dari Hyperliquid.</p>") : "") +
    '<div class="t-sub">Hyperliquid 7 hari</div>' + (d.funding_history?.length ? lineChart("tf-" + d.symbol, d.funding_history.map((r) => ({ v: r.value, l: at(r.ts) })), { h: 120, fmt: (x) => pct(x), label: "Funding 7 hari" }) : down("Riwayat funding")) +
    '<p class="note">Plus: long bayar short. Minus: short bayar long.</p>');
  put("ta-flow", head("POSISI DAN ALIRAN", "amber", "OKX, 7 hari") + (d.flow ? '<div class="t-sub">Open interest <span class="' + sign(s.oi_24h_pct) + '">' + pct(s.oi_24h_pct) + " 24 jam</span></div>" + lineChart("to-" + d.symbol, (f.oi || []).map((r) => ({ v: r.oi, l: at(r.ts) })), { h: 92, fmt: money, label: "OI OKX" }) +
    '<div class="t-sub">Rasio akun long/short <span>' + n(s.ratio) + "</span></div>" + lineChart("tr-" + d.symbol, (f.ratio || []).map((r) => ({ v: r.value, l: at(r.ts) })), { h: 74, fmt: (x) => n(x), label: "Rasio long short" }) +
    (ok(s.taker_buy_pct) ? '<div class="t-sub">Taker 24 jam <span>beli ' + n(s.taker_buy_pct, 0) + "%</span></div>" + balance(s.taker_buy_pct) : "") : none(d.symbol + " nggak ada di data OKX, atau sumbernya lagi mati.")));
  const kind = { usd: money, x: (x) => n(x) + "×", satvb: (x) => n(x, 1) + " sat/vB" }, coin = Hub.coin(d.symbol);
  const zones = h?.zones?.length ? '<div class="t-sub">Zona DCA lo</div>' + h.zones.map((z) => '<div class="kv"><span>Zona ' + z.n + '</span><strong>' + usd(z.low) + "–" + usd(z.high) + "</strong></div>").join("") + (h.risk ? '<div class="kv"><span>Garis risiko</span><strong class="down">' + usd(h.risk) + "</strong></div>" : "") : "";
  put("ta-fund", head("FUNDAMENTAL", "green") + (coin ? [["Kapitalisasi", money(coin.market_cap)], ["Volume spot 24 jam", money(coin.volume_24h)], ["Harga 7 hari", pct(coin.change_7d_pct)]].map(([k, x]) => '<div class="kv"><span>' + k + "</span><strong>" + x + "</strong></div>").join("") : "") +
    (d.fundamentals || []).map((r) => '<div class="kv"><span>' + esc(r.label) + (r.note ? '<br><small class="muted">' + esc(r.note) + "</small>" : "") + "</span><strong>" + (kind[r.kind] || n)(r.value) + "</strong></div>").join("") + (d.fundamentals === null ? down("Data on-chain") : !coin && !d.fundamentals.length ? none("Belum ada sumber fundamental buat " + d.symbol + ".") : ""));
  const o1 = own(d.symbol), legs = (port?.perps || []).filter((x) => x.symbol === d.symbol);
  const posisi = o1 || legs.length ? '<div class="t-sub">Punya lo <button type="button" class="lnk" data-go="PORT">Buka PORT</button></div>' + (o1 ? [["Jumlah", n(o1.qty, 5)], ["Nilai", money(o1.value)], ["Modal rata-rata", o1.avg ? usd(o1.avg) : "belum diisi"]].map(([k, x]) => '<div class="kv"><span>' + k + "</span><strong>" + x + "</strong></div>").join("") + (o1.pnl != null ? '<div class="kv"><span>P&L</span><strong class="' + sign(o1.pnl) + '">' + cash(o1.pnl) + " (" + pct(o1.pnl_pct) + ")</strong></div>" : "") : "") + legs.map((x) => '<div class="kv"><span>Perp ' + x.side + " " + x.leverage + '×</span><strong class="' + sign(x.pnl) + '">' + cash(x.pnl) + "</strong></div>").join("") : "";
  put("ta-plan", head("POSISI, ZONA, OPSI", "amber") + posisi + zones + (o ? '<div class="t-sub">Opsi ' + esc(day(o.ts)) + ' <button type="button" class="lnk" data-go="OPT ' + d.symbol + '">Buka OPT</button></div>' + [["Volatilitas tersirat", n(o.iv, 0) + "%"], ["Put/call", n(o.pc)], ["Max pain", usd(o.max_pain)]].map(([k, x]) => '<div class="kv"><span>' + k + "</span><strong>" + x + "</strong></div>").join("") : d.has_options ? down("Data opsi") : zones || posisi ? "" : none(d.symbol + " nggak ada di rencana DCA dan nggak punya opsi di Deribit.")));
  const rows = Hub.news(d.symbol);
  put("ta-news", head("BERITA " + d.symbol, "red", rows.length + " judul") + (rows.slice(0, 6).map(story).join("") || none("Belum ada berita yang nyebut " + d.symbol + ".")));
  candles();
}
function header() {
  const m = d.market, s = d.stats, h = Hub.holding(d.symbol), b = d.book;
  put("ta-head", '<div class="t-head"><span class="sym">' + esc(d.symbol) + '</span><span class="px">' + usd(m.mark) + '</span><span class="chg ' + sign(m.change_24h_pct) + '">' + pct(m.change_24h_pct, 2) + " 24 jam</span>" +
    (h?.mult != null ? badge(h.invalidated ? "DCA STOP" : "DCA " + n(h.mult) + "×", h.invalidated ? "red" : "green") : "") + (h?.where ? badge(h.where, "blue") : "") + (own(d.symbol)?.pnl_pct != null ? badge("P&L LO " + pct(own(d.symbol).pnl_pct), own(d.symbol).pnl_pct < 0 ? "red" : "green") : "") +
    '<span class="tools"><span class="seg">' + TFS.map((t) => '<button type="button" class="' + (t === d.tf ? "active" : "") + '" data-go="' + esc(d.symbol + " " + t) + '">' + TFNAME[t] + "</button>").join("") + "</span></span></div>" +
    '<div class="stats">' + stat("Funding setahun", pct(m.funding_apr_pct), m.funding_apr_pct < 0 ? "short bayar long" : "long bayar short", m.funding_apr_pct > 25 ? "down" : "") + stat("OI Hyperliquid", money(m.oi_usd), "24 jam OKX " + pct(s.oi_24h_pct)) + stat("Volume 24 jam", money(m.volume_24h), "Hyperliquid") +
    stat("Spread", b?.spread_bps == null ? "–" : n(b.spread_bps, 2) + " bps", "makin kecil makin likuid") + stat("Long/short OKX", n(s.ratio), ok(s.ratio_rank) ? "lebih tinggi dari " + n(s.ratio_rank, 0) + "% jam terakhir" : "rasio akun") + stat("Premi ke oracle", pct(m.premium_pct, 3), m.premium_pct < 0 ? "perp di bawah spot" : "perp di atas spot") + "</div>");
}
const balance = (p) => '<div class="balance" role="img" aria-label="Beli ' + n(p, 0) + ' persen"><i style="width:' + p + '%;background:var(--green)"></i><i style="width:' + (100 - p) + '%;background:var(--red)"></i></div>';
function bookCard() {
  const dec = Math.min(8, Math.max(0, ...(d.book ? d.book.bids.concat(d.book.asks) : []).map((r) => (String(r.px).split(".")[1] || "").length))), fix = (x) => "$" + x.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec });
  const b = d.book; if (!b || !b.bids.length) return put("ta-book", head("ORDER BOOK", "blue") + down("Order book"));
  const max = Math.max(...b.bids.concat(b.asks).map((r) => r.usd)), row = (r, c) => '<div class="' + c + '"><i style="width:' + (r.usd / max * 100).toFixed(1) + '%"></i><span>' + fix(r.px) + "</span><span>" + money(r.usd) + "</span></div>";
  const p = b.bid_usd / (b.bid_usd + b.ask_usd) * 100;
  put("ta-book", head("ORDER BOOK", "blue", "Hyperliquid") + '<div class="ob">' + b.asks.slice(0, 8).reverse().map((r) => row(r, "ask")).join("") + '<div class="mid"><span>' + usd(b.mid) + "</span><span>" + n(b.spread_bps, 2) + " bps</span></div>" + b.bids.slice(0, 8).map((r) => row(r, "bid")).join("") + "</div>" +
    balance(p) + '<div class="note" style="margin:0">Bid ' + money(b.bid_usd) + " lawan ask " + money(b.ask_usd) + " dalam ±" + n(b.reach_pct, 2) + "%. Order bisa dibatalin kapan aja.</div>");
}

/* ---------- Candle (TradingView Lightweight Charts, disajikan lokal) ---------- */
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const loadLib = () => (lib ??= new Promise((yes, no) => { const s = document.createElement("script"); s.src = "/static/lightweight-charts.js"; s.onload = yes; s.onerror = () => { lib = null; s.remove(); no(); }; document.head.append(s); }));
function dropChart() { chart?.api.remove(); chart = null; }
async function candles() {
  const box = $("candles"), key = d.symbol + d.tf;
  if (!d.candles?.length) { dropChart(); box.innerHTML = down("Candle"); return; }
  if (chart?.key === key) return chart.set(d.candles);
  try { await loadLib(); } catch { box.innerHTML = none("File chart gagal dimuat."); return; }
  if (!d || d.kind !== "asset" || d.symbol + d.tf !== key || !$("candles")) return;
  dropChart(); $("candles").innerHTML = "";
  const L = LightweightCharts, p0 = d.candles.at(-1).close, prec = p0 >= 1000 ? 0 : p0 >= 1 ? 2 : Math.min(8, 3 - Math.floor(Math.log10(p0)));
  const look = () => ({ layout: { background: { color: "transparent" }, textColor: css("--ink-3"), fontFamily: css("--mono"), fontSize: 12 }, grid: { vertLines: { visible: false }, horzLines: { color: css("--border") } }, rightPriceScale: { borderColor: css("--border") }, timeScale: { borderColor: css("--border"), timeVisible: d.tf !== "1d" } });
  const api = L.createChart($("candles"), { autoSize: true, ...look(), crosshair: { mode: 0 }, localization: { timeFormatter: (t) => at(t) }, handleScroll: { vertTouchDrag: false } });
  /* Sumbu waktu library ini UTC. Label dan crosshair diterjemahin ke jam lokal. */
  api.timeScale().applyOptions({ tickMarkFormatter: (t, type) => type >= 3 ? new Date(t * 1000).toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit" }) : new Date(t * 1000).toLocaleDateString("id-ID", { day: "numeric", month: "short" }) });
  const tone = () => ({ upColor: css("--green"), borderUpColor: css("--green"), wickUpColor: css("--green"), downColor: css("--red"), borderDownColor: css("--red"), wickDownColor: css("--red") });
  const bars = api.addSeries(L.CandlestickSeries, { ...tone(), priceFormat: { type: "price", precision: prec, minMove: 10 ** -prec } });
  const vol = api.addSeries(L.HistogramSeries, { priceScaleId: "", priceFormat: { type: "volume" }, lastValueVisible: false, priceLineVisible: false }); vol.priceScale().applyOptions({ scaleMargins: { top: .84, bottom: 0 } });
  const ma = api.addSeries(L.LineSeries, { color: css("--amber"), lineWidth: 2, lastValueVisible: false, priceLineVisible: false, crosshairMarkerVisible: false });
  bars.priceScale().applyOptions({ scaleMargins: { top: .06, bottom: .2 } });
  const sym = d.symbol, marks = [];
  const lines = () => { marks.splice(0).forEach((l) => bars.removePriceLine(l)); const h = Hub.holding(sym), a0 = own(sym); const add = (price, color, title) => price > 0 && marks.push(bars.createPriceLine({ price, color: css(color), title, lineWidth: 1, lineStyle: 2, axisLabelVisible: true }));
    add(a0?.avg, "--ink", "Modal lo"); if (!h) return;
    h.zones.forEach((z) => { add(z.high, z.n === 1 ? "--green" : "--blue", "Z" + z.n + " atas"); add(z.low, z.n === 1 ? "--green" : "--blue", "Z" + z.n + " bawah"); }); add(h.risk, "--red", "Risiko"); };
  let rows = [];
  const paint = (r) => ({ time: r.time, value: r.volume, color: css(r.close >= r.open ? "--green" : "--red") + "55" });
  const avg = () => rows.slice(19).map((r, i) => ({ time: r.time, value: rows.slice(i, i + 20).reduce((a, x) => a + x.close, 0) / 20 }));
  const legend = (r) => { if (r && $("ta-leg")) $("ta-leg").innerHTML = "<span>" + esc(at(r.time)) + "</span><span>O " + usd(r.open) + "</span><span>H " + usd(r.high) + "</span><span>L " + usd(r.low) + "</span><span>C " + usd(r.close) + '</span><span class="' + sign(r.close - r.open) + '">' + pct((r.close / r.open - 1) * 100, 2) + '</span><span><i style="background:var(--amber)"></i>MA20</span>'; };
  chart = {
    key, api,
    set(x) { rows = x.slice(); bars.setData(rows); vol.setData(rows.map(paint)); ma.setData(avg()); lines(); legend(rows.at(-1)); },
    add(r) { const last = rows.at(-1); if (r.time < last.time) return; r.time === last.time ? (rows[rows.length - 1] = r) : rows.push(r); bars.update(r); vol.update(paint(r)); const a = rows.slice(-20); ma.update({ time: r.time, value: a.reduce((s, y) => s + y.close, 0) / a.length }); legend(r); },
    theme() { api.applyOptions(look()); bars.applyOptions(tone()); ma.applyOptions({ color: css("--amber") }); vol.setData(rows.map(paint)); lines(); },
  };
  chart.set(d.candles); api.timeScale().setVisibleLogicalRange({ from: rows.length - (box.clientWidth < 500 ? 60 : 130), to: rows.length + 4 });
  api.subscribeCrosshairMove((e) => legend(e.time ? rows.find((r) => r.time === e.time) : rows.at(-1)));
}
new MutationObserver(() => chart?.theme()).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

/* ---------- PORT ---------- */
const own = (s) => port?.assets?.find((a) => a.code === s), cash = (v) => (v == null ? "–" : (v < 0 ? "-" : "+") + money(Math.abs(v)));
async function loadPort() {
  if (STATIC_MODE || Date.now() - portAt < 60000) return; portAt = Date.now();
  try { port = await api("screen?code=PORT"); mine(); } catch { portAt = Date.now() - 45000; }
}
/* PORT dipakai di tempat lain juga: ringkasan Hari Ini, kalkulator DCA, dan layar aset. */
function mine() {
  const p = port, box = $("portstrip"); box.hidden = !p.configured;
  if (p.configured) put("portstrip", head("PORTOFOLIO LO", "blue", '<button type="button" class="lnk" data-go="PORT">Buka PORT →</button>') + (p.wallet_ok === false ? '<p class="warn" style="margin:0 0 10px">Wallet Hyperliquid lagi nggak kebaca, jadi total ini belum termasuk isinya.</p>' : "") + '<div class="stats" style="margin-top:0;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))">' + sums(p).slice(0, 4).join("") + "</div>" + p.reads.filter((r) => r.tone === "red").map((r) => '<p class="note"><b class="down">' + esc(r.title) + ".</b> " + esc(r.text) + "</p>").join(""));
  Hub.recalc(); if (d?.kind === "asset" && $("ta-head")) drawAsset(); else if (d?.kind === "corr") draw();
}
const sums = (p) => { const fx = Hub.quoteIdr(); return [
  stat("Total nilai", money(p.total), fx ? "Rp " + (p.total * fx).toLocaleString("id-ID", { notation: "compact", maximumFractionDigits: 2 }) : ""),
  stat("24 jam", cash(p.change_24h), pct(p.change_24h_pct) + ", perkiraan", sign(p.change_24h)),
  stat("P&L belum direalisasi", cash(p.pnl), p.perps.length ? "koin " + cash(p.spot_pnl) + ", perp " + cash(p.perp_pnl) : p.pnl == null ? "isi harga beli dulu" : "dari yang ada modalnya", sign(p.pnl)),
  stat("Kas dan margin", money(p.cash), p.total > 0 ? n(p.cash / p.total * 100, 0) + "% dari total" : ""),
  stat("Paparan kripto", money(p.exposure), p.exposure_pct == null ? "" : n(p.exposure_pct, 0) + "% dari total, termasuk perp", p.exposure_pct > 120 ? "down" : ""),
  stat("Kalau semua turun 20%", cash(p.drop_20), "koin dan perp", sign(p.drop_20))]; };
const NUM = 'type="number" step="any" min="0" inputmode="decimal"';
const PSHELL = '<section class="card" id="pf-sum"></section><section class="card" id="pf-reads"></section><section class="card" id="pf-assets"></section><section class="card" id="pf-perps"></section>' +
  '<div class="grid-2 even" style="align-items:start"><section class="card port-form"><form id="pf-form"><div class="card-head"><div class="card-kicker"><span class="dot dot-green"></span> CATAT POSISI</div><div class="card-meta">di luar Hyperliquid</div></div><p class="note" style="margin-top:0">Buat koin di exchange lain atau cold wallet. Rata-rata dihitung sendiri tiap lo catat beli.</p><div class="fields">' +
  '<label>Jenis<select name="action"><option value="buy">Beli</option><option value="sell">Jual</option><option value="set">Atur ulang posisi</option><option value="cost">Harga beli koin di Hyperliquid</option></select></label><label>Aset<input name="symbol" autocapitalize="characters" autocomplete="off" spellcheck="false" list="term-list" placeholder="BTC" required></label>' +
  '<label data-f="qty">Jumlah koin<input name="qty" ' + NUM + '></label><label>Harga per koin<input name="price" ' + NUM + '></label><label>Mata uang harga<select name="ccy"><option value="USD">USD ($)</option><option value="IDR">Rupiah (Rp)</option></select></label><label data-f="place">Tempat simpan<input name="place" maxlength="40" autocomplete="off" list="pf-places" placeholder="Lainnya"></label></div><datalist id="pf-places"></datalist><div class="btns"><button class="btn btn-primary">Simpan</button><span class="note" id="pf-hint" style="margin:0"></span></div></form><div id="pf-manual" style="margin-top:16px"></div></section>' +
  '<div class="stack"><section class="card port-form"><form id="pf-wallet"><div class="card-head"><div class="card-kicker"><span class="dot dot-blue"></span> WALLET HYPERLIQUID</div><div class="card-meta" id="pf-wstate"></div></div><label class="note" for="pf-addr" style="display:block;margin:0 0 8px">Alamat publik 0x… aja, cuma buat dibaca. Jangan pernah isi private key.</label><input class="inp" id="pf-addr" autocomplete="off" spellcheck="false" placeholder="0x…"><div class="btns" style="margin-top:11px"><button class="btn btn-primary">Sambungkan</button><button class="btn" type="button" data-port="unlink" id="pf-unlink" hidden>Lepas wallet</button></div></form></section><section class="card" id="pf-hist"></section></div></div>';
function portScreen() {
  const p = d; if (!$("pf-sum")) { forget("pf-"); $("term").innerHTML = PSHELL; formState(); }
  const show = (id, on) => ($(id).hidden = !on), nil = '<span class="muted">–</span>';
  put("pf-sum", head("PORTOFOLIO LO", "blue", p.configured ? '<button type="button" class="btn" data-term="copy">Salin buat agent</button>' : "") + (p.configured ? (p.wallet_ok === false ? '<p class="warn" style="margin:0 0 10px"><b>Wallet Hyperliquid lagi nggak kebaca.</b> Total di bawah belum termasuk isinya, dan bakal dicoba lagi otomatis.</p>' : "") + '<div class="stats" style="margin-top:0">' + sums(p).join("") + "</div>" + notes(p) :
    none("Belum ada isinya. Sambungkan wallet Hyperliquid, atau catat posisi pertama lo di bawah.")));
  show("pf-reads", p.reads.length); if (p.reads.length) put("pf-reads", head("BACAAN PORTOFOLIO", "violet", "aturan tetap") + '<div class="reads">' + p.reads.map((r) => '<article class="read ' + esc(r.tone) + '"><h3>' + esc(r.title) + "</h3><p>" + esc(r.text) + "</p></article>").join("") + "</div>");
  show("pf-assets", p.assets.length); if (p.assets.length) { const top = Math.max(...p.assets.map((a) => a.share_pct || 0), 1);
    put("pf-assets", head("ASET", "green", p.assets.length + " koin") + table(["Aset", "Nilai", "P&L", "Porsi", "24 jam", "Jumlah", "Harga", "Modal rata-rata"], p.assets.map((a) => [{ html: (a.code ? '<button type="button" class="lnk" data-go="' + esc(a.code) + '">' + esc(a.symbol) + "</button>" : esc(a.symbol)) },
      money(a.value), a.pnl == null ? { html: nil } : [cash(a.pnl) + " (" + pct(a.pnl_pct) + ")", sign(a.pnl)],
      { html: '<div class="share"><i style="width:' + Math.max(2, (a.share_pct || 0) / top * 60).toFixed(0) + 'px"></i><span>' + n(a.share_pct, 0) + "%</span></div>" }, [pct(a.change_24h_pct), sign(a.change_24h_pct)], n(a.qty, a.qty >= 1000 ? 0 : 5), usd(a.price),
      a.avg ? { html: usd(a.avg) + (a.no_cost ? "<br>" + (a.hl_no_cost ? '<button type="button" class="lnk" data-cost="' + esc(a.symbol) + '">' + n(a.no_cost, 4) + " tanpa modal</button>" : "<small>" + n(a.no_cost, 4) + " tanpa modal</small>") : "") } : { html: '<button type="button" class="lnk" data-cost="' + esc(a.symbol) + '">Isi modal</button>' }])) + '<p class="note">Modal koin di Hyperliquid ngikut catatan Hyperliquid. Hasil stake biasanya nggak punya catatan modal, jadi bisa lo isi sendiri.</p>'); }
  show("pf-perps", p.perps.length); if (p.perps.length) put("pf-perps", head("PERP", "amber", p.perps.length + " posisi") + table(["Posisi", "Nilai", "P&L", "Likuidasi", "Entry", "Harga", "Funding diterima"], p.perps.map((x) => [{ html: go(x.symbol) + ' <small class="' + (x.side === "long" ? "up" : "down") + '">' + x.side.toUpperCase() + " " + x.leverage + "×</small>" }, money(x.value), [cash(x.pnl) + " (" + pct(x.roe_pct) + ")", sign(x.pnl)],
    x.liq_pct == null ? "–" : [usd(x.liq) + " (" + n(x.liq_pct, 0) + "% lagi)", x.liq_pct < 12 ? "down" : x.liq_pct < 25 ? "warn" : ""], usd(x.entry), usd(x.mark), [cash(x.funding), sign(x.funding)]])) + '<p class="note">Persen P&L dihitung dari margin. Harga likuidasi bisa geser kalau saldo atau posisi lain berubah.</p>');
  put("pf-manual", p.manual.concat(p.hl_costs).length ? '<div class="t-sub">Catatan lo</div>' + p.manual.map((r) => prow(r, n(r.qty, 6) + " " + r.symbol, r.place + (r.avg ? ", modal " + usd(r.avg) : ", modal belum diisi"))).join("") + p.hl_costs.map((r) => prow(r, "Harga beli " + r.symbol, "Hyperliquid, " + usd(r.avg))).join("") : "");
  $("pf-places").innerHTML = [...new Set(p.manual.map((r) => r.place))].map((x) => '<option value="' + esc(x) + '">').join("");
  $("pf-wstate").innerHTML = p.wallet ? badge(p.wallet, p.wallet_ok ? "green" : "amber") : "belum tersambung"; $("pf-unlink").hidden = !p.wallet;
  const hs = Object.keys(p.history).filter((k) => p.history[k].length > 1); if (!hs.includes(span)) span = hs[0] || "month";
  show("pf-hist", hs.length); if (hs.length) { const r = p.history[span]; put("pf-hist", head("P&L HYPERLIQUID", "violet", '<span class="seg">' + hs.map((k) => '<button type="button" class="' + (k === span ? "active" : "") + '" data-span="' + k + '">' + { week: "7 hari", month: "30 hari", allTime: "Semua" }[k] + "</button>").join("") + "</span>") + '<div class="t-sub">Perubahan <span class="' + sign(r.at(-1).pnl - r[0].pnl) + '">' + cash(r.at(-1).pnl - r[0].pnl) + "</span></div>" + lineChart("ph-" + span, r.map((x) => ({ v: x.pnl, l: at(x.ts) })), { h: 150, fmt: cash, label: "P&L Hyperliquid" }) + '<p class="note">Sudah dan belum direalisasi, setoran dan penarikan nggak dihitung. Cuma dari wallet Hyperliquid.</p>'); }
}
const prow = (r, a, b) => '<div class="port-row"><span><b>' + esc(a) + "</b><br><small>" + esc(b) + '</small></span><span class="btns"><button type="button" class="btn" data-port="edit" data-s="' + esc(r.symbol) + '" data-p="' + esc(r.place) + '">Ubah</button><button type="button" class="btn" data-port="delete" data-s="' + esc(r.symbol) + '" data-p="' + esc(r.place) + '">Hapus</button></span></div>';
const notes = (p) => [p.missing.length && "Belum kebaca: " + p.missing.join(", ") + ".", p.unpriced.length && "Nggak ada harganya, jadi nggak dihitung: " + p.unpriced.slice(0, 6).join(", ") + (p.unpriced.length > 6 ? " dan " + (p.unpriced.length - 6) + " lagi" : "") + ".", p.vaults > 1 && "Termasuk " + money(p.vaults) + " di vault.", p.dust > 1 && "Termasuk koin receh " + money(p.dust) + ".",
  p.mismatch != null && "Hyperliquid nyatat isi wallet beda " + cash(p.mismatch) + " dari hitungan ini, jadi totalnya anggap perkiraan."].filter(Boolean).map((x) => '<p class="note">' + esc(x) + "</p>").join("");
/* Isi form nggak ikut digambar ulang tiap menit, jadi ketikan lo aman. */
function formState() {
  const f = $("pf-form"); if (!f) return; const e = f.elements, a = e.action.value, fx = Hub.quoteIdr(), v = +e.price.value, idr = e.ccy.value === "IDR";
  f.querySelectorAll("[data-f]").forEach((x) => (x.hidden = a === "cost")); e.qty.required = a !== "cost"; e.price.required = a === "buy" || a === "cost";
  $("pf-hint").textContent = idr ? (fx ? (v > 0 ? "≈ " + usd(v / fx) + ", kurs Rp " + n(fx, 0) : "Dikonversi pakai kurs sekarang") : "Kurs belum kebaca, pakai USD dulu") : a === "sell" ? "Harga jual opsional, buat lihat untungnya" : a === "set" ? "Ganti isi catatan lama" : "";
}
async function send(body, to = "port") {
  try {
    const r = await grab("/api/term/" + to, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), x = await r.json();
    Hub.toast(r.ok ? x.message : x.message || "Gagal nyimpen. Coba lagi."); if (r.ok) { portAt = 0; if (d?.kind === to) await full(); } return r.ok;
  } catch { Hub.toast("Server nggak kejangkau, belum kesimpan."); return false; }
}
/* Pas mode Ubah, aset dan tempat dikunci. Kalau bisa diganti, catatan lama ketinggalan dan posisinya kehitung dobel. */
const lock = (on) => ["symbol", "place"].forEach((k) => ($("pf-form").elements[k].readOnly = on));
function fill(v) { const f = $("pf-form"); f.reset(); lock(true); for (const k in v) f.elements[k].value = v[k] ?? ""; formState(); f.scrollIntoView({ block: "center", behavior: "smooth" }); f.elements[v.action === "cost" ? "price" : "qty"].focus({ preventScroll: true }); }
document.addEventListener("input", (e) => { if (!e.target.closest("#pf-form")) return; if (e.target.name === "action") lock(false); formState(); });
document.addEventListener("submit", async (e) => {
  const f = e.target; if (f.id !== "pf-form" && f.id !== "pf-wallet") return; e.preventDefault();
  if (f.id === "pf-wallet") { const a = $("pf-addr").value.trim(); if (!a) return Hub.toast("Isi alamatnya dulu."); if (await send({ action: "wallet", address: a })) $("pf-addr").value = ""; return; }
  const v = Object.fromEntries(new FormData(f)), fx = Hub.quoteIdr(); if (v.ccy === "IDR" && v.price) { if (!fx) return Hub.toast("Kurs belum kebaca, isi harga dalam USD dulu."); v.price = v.price / fx; } delete v.ccy;
  const b = f.querySelector(".btn-primary"); b.disabled = true; if (await send(v)) { f.reset(); lock(false); formState(); } b.disabled = false;
});
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-port]"), s = e.target.closest("[data-span]"), c = e.target.closest("[data-cost]");
  if (s) { span = s.dataset.span; portScreen(); }
  if (c) { const a = d.assets.find((x) => x.symbol === c.dataset.cost), m = a.parts.find((x) => !x.place.startsWith("Hyperliquid")); fill(a.hl_no_cost ? { action: "cost", symbol: a.symbol } : { action: "set", symbol: a.symbol, qty: m.qty, place: m.place }); }
  if (!b) return; const { s: symbol, p: place, port: what } = b.dataset;
  if (what === "unlink") return confirm("Lepas wallet Hyperliquid dari PORT? Catatan manual tetap ada.") && send({ action: "wallet", address: "" });
  if (what === "delete") return confirm("Hapus catatan " + symbol + "?") && send({ action: "delete", symbol, place });
  const r = d.manual.concat(d.hl_costs).find((x) => x.symbol === symbol && x.place === place); fill(place === "@hl" ? { action: "cost", symbol, price: r.avg } : { action: "set", symbol, place, qty: r.qty, price: r.avg });
});

/* ---------- FUND ---------- */
const out = (url, text) => ({ html: '<a class="lnk" href="' + esc(url) + '" target="_blank" rel="noopener">' + esc(text) + "</a>" }), move = (x) => [pct(x), sign(x)];
function found() {
  const news = Hub.headlines(d.query);
  return '<section class="card">' + head("KOIN: " + d.query, "green", "CoinGecko") + (d.perp ? '<p class="note">Ada di Hyperliquid, buka layar lengkapnya: ' + go(d.perp) + "</p>" : "") +
    (d.coins === null ? down("CoinGecko") : d.coins.length ? table(["Koin", "Harga", "24 jam", "7 hari", "Mcap", "Volume 24 jam"], d.coins.map((r) => [out(r.url, r.symbol + " · " + r.name), usd(r.price), move(r.change_24h_pct), move(r.change_7d_pct), money(r.mcap), money(r.volume_24h)])) : none("Nggak ada koin dengan nama itu.")) + "</section>" +
    '<section class="card">' + head("POOL DEX", "blue", "DexScreener, likuiditas terbesar dulu") +
    (d.pools === null ? down("DexScreener") : d.pools.length ? table(["Pool", "Chain", "Harga", "24 jam", "Likuiditas", "Volume 24 jam", "Kontrak"], d.pools.map((r) => [out(r.url, r.symbol + "/" + r.quote), r.chain, usd(r.price), move(r.change_24h_pct), money(r.liquidity), money(r.volume_24h), r.address.slice(0, 6) + "…" + r.address.slice(-4)])) + '<p class="note">Ticker bisa dipakai banyak token. Cocokin alamat kontraknya sebelum beli.</p>' : none("Nggak ada pool dengan nama itu.")) + "</section>" +
    '<section class="card">' + head("BERITA", "red", news.length + " judul") + (news.slice(0, 8).map(story).join("") || none("Belum ada berita di The Wire yang nyebut " + d.query + ".")) + "</section>";
}
function fund() {
  const all = d.rows, f = (x) => [pct(x), x > 25 ? "down" : x < 0 ? "up" : ""], cols = ["Aset", "Hyperliquid", "Binance", "Bybit", "Selisih", "OI HL", "24 jam"];
  const line = (r) => [{ html: go(r.symbol) }, f(r.hl), f(r.binance), f(r.bybit), r.spread == null ? "–" : n(r.spread, 1), money(r.oi_usd), [pct(r.change_24h_pct), sign(r.change_24h_pct)]];
  const liquid = all.filter((r) => r.oi_usd >= 5e6), by = { oi: all, spread: [...liquid].filter((r) => r.spread != null).sort((a, b) => b.spread - a.spread), high: [...liquid].sort((a, b) => (b.hl ?? -1e9) - (a.hl ?? -1e9)), low: [...liquid].sort((a, b) => (a.hl ?? 1e9) - (b.hl ?? 1e9)) };
  const tabs = { oi: "OI terbesar", high: "Long bayar paling mahal", low: "Short bayar paling mahal", spread: "Selisih antar bursa" }, main = ["BTC", "ETH", "SOL", "HYPE"].map((s) => all.find((r) => r.symbol === s)).filter(Boolean);
  const neg = liquid.filter((r) => r.hl < 0).length, hot = liquid.filter((r) => r.hl > 25).length;
  return '<section class="card">' + head("FUNDING ANTAR BURSA", "blue", "perkiraan berikutnya, disetahunkan") + '<div class="stats" style="margin-top:0;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))">' + main.map((r) => stat(r.symbol, pct(r.hl), "Binance " + pct(r.binance) + ", Bybit " + pct(r.bybit), r.hl > 25 ? "down" : r.hl < 0 ? "up" : "")).join("") + stat("Long kemahalan", hot + " aset", "funding di atas 25%, OI min. $5M") + stat("Funding minus", neg + " aset", "dari " + liquid.length + " yang OI min. $5M") + "</div></section>" +
    '<section class="card"><div class="filters">' + Object.entries(tabs).map(([k, t]) => '<button type="button" class="btn" data-sort="' + k + '" aria-pressed="' + (k === sort) + '">' + t + "</button>").join("") + "</div>" + table(cols, by[sort].slice(0, 25).map(line)) +
    '<p class="note">Plus: long bayar short. Selisih besar kelihatan menarik buat arbitrase, tapi belum dikurangi fee, slippage, dan funding yang bisa berbalik tiap jam.</p></section>';
}

/* ---------- OPT ---------- */
function opt() {
  const E = d.expiries; if (!E.length) return '<section class="card">' + none("Belum ada opsi " + d.symbol + " yang aktif.") + "</section>";
  const mid = E.filter((e) => e.days >= 3 && e.days <= 60), best = (mid.length ? mid : E).reduce((a, b) => (b.oi_usd > a.oi_usd ? b : a)), e = E.find((x) => x.ts === expiry) || best;
  const live = e.strikes.filter((s) => s.call + s.put > 0), near = [...live].sort((a, b) => Math.abs(a.strike / e.spot - 1) - Math.abs(b.strike / e.spot - 1)).slice(0, 25).sort((a, b) => b.strike - a.strike), max = Math.max(1e-9, ...near.flatMap((s) => [s.call, s.put]));
  const here = near.reduce((a, b) => (Math.abs(b.strike - e.spot) < Math.abs(a.strike - e.spot) ? b : a), near[0]), top = (k) => live.reduce((a, b) => (b[k] > a[k] ? b : a), live[0]);
  const q = (x) => (x ? x.toLocaleString("en-US", { notation: "compact", maximumFractionDigits: 1 }) : "");
  const skew = !ok(e.skew) ? "" : e.skew > 3 ? "Proteksi turun lebih mahal " + n(e.skew, 1) + " poin dari taruhan naik, jadi pasar lebih takut turun." : e.skew < -3 ? "Taruhan naik lebih mahal " + n(-e.skew, 1) + " poin dari proteksi turun." : "Harga proteksi turun dan taruhan naik hampir seimbang.";
  return '<section class="card">' + head("OPSI " + d.symbol, "violet", "Deribit") + '<div class="filters">' + d.coins.map((c) => '<button type="button" class="btn" data-go="OPT ' + c + '" aria-pressed="' + (c === d.symbol) + '">' + c + "</button>").join("") + '</div><div class="stats" style="margin-top:4px">' +
    stat("Harga", usd(d.spot)) + stat("Total OI", money(d.oi_usd), E.length + " jatuh tempo") + stat("Put/call OI", n(d.pc_oi), d.pc_oi > 1 ? "put lebih banyak" : "call lebih banyak") + stat("Put/call volume", n(d.pc_volume), "24 jam") + stat("Max pain " + day(e.ts), usd(e.max_pain), pct((e.max_pain / e.spot - 1) * 100) + " dari harga") + stat("Kira-kira gerak", ok(e.move_pct) ? "±" + n(e.move_pct, 1) + "%" : "–", "sampai " + day(e.ts)) + "</div></section>" +
    '<div class="grid-2 even" style="align-items:start"><section class="card">' + head("OI PER STRIKE", "green", esc(day(e.ts))) + '<div class="ladder"><div class="p"><b class="down">PUT</b></div><div class="k">Strike</div><div class="c"><b class="up">CALL</b></div>' + near.map((s) => '<div class="p"><i style="width:' + (s.put / max * 78).toFixed(1) + '%"></i>' + q(s.put) + '</div><div class="k' + (s === here ? " here" : "") + '">' + n(s.strike, 4) + '</div><div class="c"><i style="width:' + (s.call / max * 78).toFixed(1) + '%"></i>' + q(s.call) + "</div>").join("") + '</div><p class="note">Satuan ' + d.symbol + ". Strike yang digelapin paling dekat dengan harga sekarang.</p></section>" +
    '<div class="stack"><section class="card">' + head("BACAAN OPSI", "violet", esc(day(e.ts))) + (live.length ? '<div class="conclusion-box" style="margin-top:0">Call terbanyak di <b>' + usd(top("call").strike) + "</b>, put terbanyak di <b>" + usd(top("put").strike) + "</b>. Dua level ini sering jadi perhatian pasar menjelang jatuh tempo. " + esc(skew) + "</div>" : "") + '<p class="note">Kira-kira gerak: satu simpangan baku dari volatilitas tersirat, jadi sekitar sepertiga kejadian bakal lewat dari situ. Max pain bukan target harga.</p></section>' +
    '<section class="card">' + head("JATUH TEMPO", "blue", "klik tanggal buat ganti") + table(["Tanggal", "OI", "P/C", "Max pain", "IV", "Gerak"], E.map((x) => [{ html: '<button type="button" class="lnk" data-exp="' + x.ts + '"' + (x === e ? ' aria-current="true" style="color:var(--ink)"' : "") + ">" + esc(day(x.ts)) + "</button>" }, money(x.oi_usd), n(x.pc), usd(x.max_pain), ok(x.iv) ? n(x.iv, 0) + "%" : "–", ok(x.move_pct) ? "±" + n(x.move_pct, 1) + "%" : "–"])) + "</section></div></div>";
}

/* ---------- LIQ ---------- */
function liq() {
  const H = d.coins[0].hours.map((h, i) => ({ ts: h.ts, long: d.coins.reduce((a, c) => a + c.hours[i].long, 0), short: d.coins.reduce((a, c) => a + c.hours[i].short, 0) })), max = Math.max(1, ...H.flatMap((h) => [h.long, h.short]));
  const sum = (w, k) => d.coins.reduce((a, c) => a + c.windows[w][k], 0), L = sum(24, "long"), S = sum(24, "short"), short = d.coins.filter((c) => c.covered_h < 23), peak = H.reduce((a, b) => (b.long + b.short > a.long + a.short ? b : a));
  const verdict = L + S < 1e5 ? "Likuidasi sepi, belum ada pembersihan posisi yang berarti." : (Math.max(L, S) / (L + S) >= .65 ? "Yang paling banyak kebersihin " + (L > S ? "long" : "short") + ", " + n(Math.max(L, S) / (L + S) * 100, 0) + "% dari total." : "Long dan short sama-sama kena, belum berat ke satu sisi.") + " Jam paling ramai " + at(peak.ts) + ", totalnya " + money(peak.long + peak.short) + ".";
  const list = (r) => [{ html: go(r.symbol) }, [r.side === "long" ? "LONG" : "SHORT", r.side === "long" ? "down" : "up"], money(r.usd), usd(r.px), at(r.ts)];
  return '<section class="card">' + head("LIKUIDASI 24 JAM", "red", "OKX saja") + '<div class="stats" style="margin-top:0;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))">' + stat("Long 24 jam", money(L), "", "down") + stat("Short 24 jam", money(S), "", "up") + stat("Long 1 jam", money(sum(1, "long"))) + stat("Short 1 jam", money(sum(1, "short"))) + "</div>" +
    '<div class="t-sub">Per jam <span><span class="up">short</span> di atas, <span class="down">long</span> di bawah</span></div><div class="liqbars" role="img" aria-label="' + esc(verdict) + '">' + H.map((h) => '<div title="' + esc(at(h.ts) + ": short " + money(h.short) + ", long " + money(h.long)) + '"><span><i style="height:' + (h.short / max * 100).toFixed(1) + '%;background:var(--green)"></i></span><span><i style="height:' + (h.long / max * 100).toFixed(1) + '%;background:var(--red)"></i></span></div>').join("") + '</div><div class="ch-x" style="margin-right:0"><span>' + esc(at(H[0].ts)) + "</span><span>" + esc(at(H.at(-1).ts)) + "</span></div>" +
    '<div class="conclusion-box"><b>Bacaan:</b> ' + esc(verdict) + '</div><p class="note">Ini cuma satu bursa, jadi totalnya jauh di bawah seluruh pasar. Pakai buat lihat arah dan waktunya.' + (short.length ? " Data " + esc(short.map((c) => c.symbol + " baru " + c.covered_h + " jam").join(", ")) + "." : "") + (d.missing.length ? " " + esc(d.missing.join(", ")) + " lagi nggak kebaca." : "") + "</p></section>" +
    '<div class="grid-2 even" style="align-items:start"><section class="card">' + head("PER ASET", "amber") + table(["Aset", "Long 1j", "Short 1j", "Long 24j", "Short 24j"], d.coins.map((c) => [{ html: go(c.symbol) }, money(c.windows[1].long), money(c.windows[1].short), [money(c.windows[24].long), "down"], [money(c.windows[24].short), "up"]])) + '</section><section class="card">' + head("TERBESAR 24 JAM", "red") + table(["Aset", "Sisi", "Nilai", "Harga", "Waktu"], d.largest.slice(0, 8).map(list)) + "</section></div>";
}

/* ---------- FED ---------- */
const readCards = (title, meta = "aturan tetap, belum di-backtest") => (d.reads.length ? '<section class="card">' + head(title, "violet", meta) + '<div class="reads">' + d.reads.map((r) => '<article class="read ' + esc(r.tone) + '"><h3>' + esc(r.title) + "</h3><p>" + esc(r.text) + "</p></article>").join("") + "</div></section>" : "");
const copyBtn = '<button type="button" class="btn" data-term="copy">Salin buat agent</button>', bps = (x) => (ok(x) ? (x > 0 ? "+" : "") + n(x, 0) + " bps" : "–"), pc2 = (x) => (ok(x) ? x.toFixed(2) + "%" : "–");
const wib = (t) => new Date(t * 1000).toLocaleString("id-ID", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
function fed() {
  const M = d.meetings, m = M[0], F = d.futures || [], end = M.at(-1), left = m && (m.ts - Date.now() / 1000) / 86400;
  const what = (b) => (!b ? "Ditahan" : (b > 0 ? "Naik " : "Turun ") + Math.abs(b) + (Math.abs(b) === 50 ? "+" : "") + " bps"), seg = (c, v, t) => '<i class="' + c + '" style="width:' + v.toFixed(1) + '%" title="' + t + " " + n(v, 0) + '%">' + (v >= 9 ? n(v, 0) + "%" : "") + "</i>";
  return '<section class="card">' + head("THE FED", "blue", copyBtn) + '<div class="stats" style="margin-top:0">' + stat("Target sekarang", ok(d.low) ? d.low.toFixed(2) + "–" + d.high.toFixed(2) + "%" : "–", "efektif " + pc2(d.effr)) +
    (m ? stat("Rapat berikutnya", day(m.ts), left < 2 ? n(left * 24, 0) + " jam lagi" : n(left, 0) + " hari lagi") + stat("Paling mungkin", what(m.best), n(m.best_pct, 0) + "% peluangnya", m.best > 0 ? "down" : m.best < 0 ? "up" : "") + stat("Berubah seminggu", ok(m.change_1w) ? (m.change_1w > 0 ? "+" : "") + n(m.change_1w, 1) + " poin" : "–", "peluang di atas") : "") +
    (end ? stat("Bunga sesudah " + day(end.ts), pc2(end.path), "menurut Polymarket") : "") + (F.length ? stat("Kontrak " + F.at(-1).label, pc2(F.at(-1).rate), "rata-rata sebulan") : "") + "</div></section>" + readCards("BACAAN THE FED") +
    '<div class="grid-2 even" style="align-items:start"><section class="card">' + head("PELUANG TIAP RAPAT", "red", "Polymarket") + (M.length ? '<div class="key"><span><i class="sq" style="background:var(--green)"></i>Turun</span><span><i class="sq" style="background:var(--ink-3)"></i>Tetap</span><span><i class="sq" style="background:var(--red)"></i>Naik</span></div>' + M.map((r) => '<div class="meet"><div class="row"><b>' + esc(wib(r.ts)) + "</b><span>" + esc(what(r.best)) + " " + n(r.best_pct, 0) + '%</span></div><div class="odds">' + seg("cut", r.cut, "Turun") + seg("hold", r.hold, "Tetap") + seg("hike", r.hike, "Naik") + '</div><div class="row"><small>Turun ' + n(r.cut, 0) + "%, tetap " + n(r.hold, 0) + "%, naik " + n(r.hike, 0) + "%</small><small>taruhan " + money(r.volume) + "</small></div></div>").join("") + '<p class="note">Jam ditulis dalam waktu lokal lo. Keputusan keluar jam 14.00 New York.</p>' : down("Data rapat dari Polymarket")) + "</section>" +
    '<div class="stack"><section class="card">' + head("ARAH SUKU BUNGA", "amber", "kontrak Fed Funds") + (F.length > 1 ? lineChart("fed-path", F.map((x) => ({ v: x.rate, l: x.label })), { h: 170, fmt: pc2, label: "Suku bunga tersirat per bulan" }) + '<p class="note">Rata-rata bunga efektif sebulan yang dipasang pasar, dari ' + esc(F[0].label) + " sampai " + esc(F.at(-1).label) + ".</p>" : down("Kontrak Fed Funds")) + "</section>" +
    '<section class="card">' + head("DUA PASAR DIBANDINGIN", "green", "beda dalam bps") + table(["Rapat", "Polymkt", "Futures", "Beda"], M.map((r) => [day(r.ts), pc2(r.path), pc2(r.futures), ok(r.path) && ok(r.futures) ? bps((r.path - r.futures) * 100).replace(" bps", "") : "–"])) + '<p class="note">Bunga sesudah rapat. Kolom Futures pakai kontrak Fed Funds bulan sesudah rapat. Beda di bawah 15 bps masih wajar.</p></section></div></div>';
}

/* ---------- YLD ---------- */
function curveChart() {
  const C = d.curve, sets = [["y1", "--blue", "2 5"], ["m1", "--amber", "7 5"], ["now", "--ink", ""]], all = C.flatMap((c) => sets.map(([k]) => c[k])).filter(ok), lo = Math.min(...all) - .08, hi = Math.max(...all) + .08, X = (i) => (i / (C.length - 1)) * 100, Y = (v) => (1 - (v - lo) / (hi - lo)) * 100, at = (i) => "calc((100% - 52px) * " + (i / (C.length - 1)).toFixed(4) + ")";
  return '<div class="key"><span><i style="color:var(--ink)"></i>Sekarang</span><span><i style="color:var(--amber);border-top-style:dashed"></i>Sebulan lalu</span><span><i style="color:var(--blue);border-top-style:dotted"></i>Setahun lalu</span></div><div class="curve" role="img" aria-label="Kurva yield, angkanya ada di tabel"><svg viewBox="0 0 100 100" preserveAspectRatio="none">' +
    [0, 1, 2, 3].map((i) => '<line x1="0" x2="100" y1="' + (i * 33.33) + '" y2="' + (i * 33.33) + '" stroke="var(--border)" vector-effect="non-scaling-stroke"/>').join("") + sets.map(([k, c, dash]) => '<polyline fill="none" stroke="var(' + c + ')" stroke-width="2.4" stroke-linejoin="round" vector-effect="non-scaling-stroke"' + (dash ? ' stroke-dasharray="' + dash + '"' : "") + ' points="' + C.map((r, i) => (ok(r[k]) ? X(i) + "," + Y(r[k]) : "")).filter(Boolean).join(" ") + '"/>').join("") + "</svg>" +
    [0, 1, 2, 3].map((i) => '<span class="ch-y" style="top:' + (i * 33.33) + '%">' + (hi - (hi - lo) * i / 3).toFixed(2) + "%</span>").join("") + C.map((r, i) => '<span class="hit" style="left:' + at(i) + ";width:" + (80 / C.length) + '%" title="' + r.label + ": sekarang " + pc2(r.now) + ", sebulan lalu " + pc2(r.m1) + ", setahun lalu " + pc2(r.y1) + '"></span>').join("") + '</div><div class="curve-x">' + C.map((r, i) => '<span style="left:' + at(i) + '">' + r.label + "</span>").join("") + "</div>";
}
function yld() {
  const by = (k) => d.curve.find((c) => c.key === k), chg = (c, k) => (c && ok(c[k]) ? (c.now - c[k]) * 100 : NaN), tint = (x) => (x > 0 ? "down" : x < 0 ? "up" : ""), cell = (c, k) => [bps(chg(c, k)).replace(" bps", ""), tint(Math.round(chg(c, k)))], S = d.series, two = by("2 Yr"), ten = by("10 Yr"), bill = by("3 Mo");
  const L = (id, k, f, lab) => { const r = S.filter((x) => ok(typeof k === "function" ? k(x) : x[k])).map((x) => ({ v: typeof k === "function" ? k(x) : x[k], l: day(x.ts) })); return r.length > 5 ? lineChart(id, r, { h: 105, fmt: f, label: lab }) : down(lab); };
  const kam = (DATA?.venue_safety?.venues || []).flatMap((v) => v.market || []).find((r) => r.asset === "USDC" && ok(r.supply_apy)), reg = DATA?.bond_regime?.label;
  return '<section class="card">' + head("YIELD US TREASURY", "blue", copyBtn) + '<div class="stats" style="margin-top:0">' + stat("2 tahun", pc2(two?.now), bps(chg(two, "m1")) + " sebulan") + stat("10 tahun", pc2(ten?.now), bps(chg(ten, "m1")) + " sebulan") + stat("10T dikurangi 2T", bps(d.s2s10), d.s2s10 < 0 ? "kurva terbalik" : "kurva normal", d.s2s10 < 0 ? "down" : "") + stat("Yield riil 10T", pc2(d.real10), "sesudah inflasi") + stat("Perkiraan inflasi 10T", pc2(d.breakeven), "10T dikurangi riil") + stat("T-bill 3 bulan", pc2(bill?.now), kam ? "USDC di Kamino " + pc2(kam.supply_apy) : "patokan kas dolar") + "</div>" +
    '<p class="note">Penutupan resmi ' + esc(d.date.split("-").reverse().join("/")) + (reg ? ". Status obligasi di desk: " + esc(reg) : "") + "." + (kam && bill ? " USDC di Kamino bayar " + (kam.supply_apy >= bill.now ? "lebih tinggi" : "lebih rendah") + " dari T-bill, selisih " + n(Math.abs(kam.supply_apy - bill.now), 2) + " poin, dengan risiko protokol." : "") + "</p></section>" + readCards("BACAAN YIELD") +
    '<div class="grid-2 even" style="align-items:start"><div class="stack"><section class="card">' + head("KURVA", "blue", "B = bulan, T = tahun") + curveChart() + '</section><section class="card">' + head("SEMUA TENOR", "amber", "perubahan dalam bps") + table(["Tenor", "Yield", "1 hr", "1 mgg", "1 bln", "1 thn"], d.curve.map((c) => [c.label, pc2(c.now), cell(c, "d1"), cell(c, "w1"), cell(c, "m1"), cell(c, "y1")])) + '<p class="note">Merah berarti yield naik, yang biasanya menekan aset berisiko.</p></section></div>' +
    '<section class="card">' + head("SETAHUN TERAKHIR", "green") + '<div class="t-sub">Yield 10 tahun <span>' + pc2(ten?.now) + "</span></div>" + L("y-10", "y10", pc2, "Yield 10 tahun") + '<div class="t-sub">Yield 2 tahun <span>' + pc2(two?.now) + "</span></div>" + L("y-2", "y2", pc2, "Yield 2 tahun") + '<div class="t-sub">10T dikurangi 2T <span>' + bps(d.s2s10) + "</span></div>" + L("y-s", (x) => (x.y10 - x.y2) * 100, (x) => n(x, 0) + "bp", "Selisih 10T dan 2T") + '<div class="t-sub">Yield riil 10 tahun <span>' + pc2(d.real10) + "</span></div>" + L("y-r", "real10", pc2, "Yield riil 10 tahun") + "</section></div>";
}

/* ---------- CORR ---------- */
const mean = (a) => a.reduce((s, x) => s + x, 0) / a.length, cov = (a, b) => { const x = mean(a), y = mean(b); return a.reduce((s, v, i) => s + (v - x) * (b[i] - y), 0) / a.length; };
const rho = (a, b) => { const v = cov(a, a) * cov(b, b); return v > 0 ? cov(a, b) / Math.sqrt(v) : NaN; };
/* Risiko PORT dari return harian yang sama dengan matriks. Bobot minus berarti short. */
function risk(w) {
  if (!port?.configured || !(port.total > 0)) return null;
  const net = {}; port.assets.forEach((a) => (net[a.symbol] = (net[a.symbol] || 0) + a.value)); port.perps.forEach((p) => (net[p.symbol] = (net[p.symbol] || 0) + (p.side === "long" ? 1 : -1) * p.value));
  const keys = Object.keys(net).filter((k) => ["BTC", "ETH", "SOL", "HYPE"].includes(k) && d.returns[k] && net[k]), gross = Object.values(net).reduce((a, x) => a + Math.abs(x), 0); if (!keys.length || !gross) return null;
  const R = Object.fromEntries(keys.map((k) => [k, d.returns[k].slice(-w)])), W = Object.fromEntries(keys.map((k) => [k, net[k] / port.total])), P = R[keys[0]].map((_, i) => keys.reduce((a, k) => a + W[k] * R[k][i], 0)), v = cov(P, P), B = d.returns.BTC.slice(-w); if (!(v > 0)) return null;
  return { vol: Math.sqrt(v * 252), beta: cov(P, B) / cov(B, B), day: Math.sqrt(v), covered: keys.reduce((a, k) => a + Math.abs(net[k]), 0) / gross * 100, parts: keys.map((k) => ({ k, w: W[k] * 100, r: W[k] * cov(R[k], P) / v * 100 })).sort((a, b) => b.r - a.r) };
}
function corr() {
  const N = d.names; if (!d.grid[win]) win = Object.keys(d.grid)[0]; pair = pair.every((x) => N.includes(x)) ? pair : [N[0], N[1]];
  const G = d.grid[win], w = +win, cut = 1.96 / Math.sqrt(w), [a, b] = pair, r = G[N.indexOf(a)][N.indexOf(b)], f2 = (x) => (ok(x) ? (x < 0 ? "-" : "") + Math.abs(x).toFixed(2) : "–"), k = risk(w);
  const roll = d.days.map((t, i) => (i < 29 ? null : { v: rho(d.returns[a].slice(i - 29, i + 1), d.returns[b].slice(i - 29, i + 1)), l: t.split("-").reverse().join("/") })).filter((x) => x && ok(x.v));
  const bg = (v) => "background:color-mix(in srgb, var(" + (v < 0 ? "--red" : "--blue") + ") " + (Math.min(1, Math.abs(v)) * 42).toFixed(0) + "%, transparent)";
  return '<section class="card">' + head("KORELASI HARIAN", "violet", '<span class="seg">' + Object.keys(d.grid).map((x) => '<button type="button" class="' + (x === win ? "active" : "") + '" data-win="' + x + '">' + x + " hari</button>").join("") + "</span>") + '<div class="key"><span><i class="sq" style="background:var(--blue)"></i>Searah</span><span><i class="sq" style="background:var(--red)"></i>Berlawanan</span><span class="muted">Abu-abu: di bawah ' + cut.toFixed(2) + ", bisa jadi kebetulan</span></div>" +
    '<div class="tbl-wrap"><table class="cmx"><thead><tr><th></th>' + N.map((x) => "<th>" + x + "</th>").join("") + "</tr></thead><tbody>" + N.map((y, i) => "<tr><th>" + y + "</th>" + N.map((x, j) => (i === j ? '<td class="self">·</td>' : !ok(G[i][j]) ? "<td>–</td>" : '<td style="' + (Math.abs(G[i][j]) < cut ? "" : bg(G[i][j])) + '"><button type="button" class="' + (Math.abs(G[i][j]) < cut ? "weak" : "") + '" data-pair="' + y + "," + x + '" aria-pressed="' + ((y === a && x === b) || (y === b && x === a)) + '" aria-label="' + y + " dan " + x + ": " + f2(G[i][j]) + '">' + f2(G[i][j]) + "</button></td>")).join("") + "</tr>").join("") + "</tbody></table></div>" +
    '<p class="note">1 = selalu searah, 0 = nggak ada hubungan, -1 = selalu berlawanan. Dihitung dari hari bursa yang sama di semua aset. IHSG tutup lebih dulu dari Amerika, jadi hubungannya cenderung kelihatan lebih kecil. Klik angka buat lihat riwayatnya.' + (d.missing.length ? " Belum kebaca: " + esc(d.missing.join(", ")) + "." : "") + "</p></section>" + readCards("BACAAN KORELASI") +
    '<div class="grid-2 even" style="align-items:start"><section class="card">' + head(esc(a) + " DAN " + esc(b), "blue", "jendela 30 hari bursa") + '<div class="t-sub">Sekarang <span>' + f2(roll.at(-1)?.v) + "</span></div>" + (roll.length > 5 ? lineChart("cr-" + a + b, roll, { h: 170, fmt: f2, label: "Korelasi " + a + " dan " + b }) : down("Riwayat korelasi")) + '<p class="note">Selama ' + win + " hari bursa: " + f2(r) + ". Korelasi bisa berubah cepat, terutama waktu pasar jatuh.</p></section>" +
    '<section class="card">' + head("RISIKO PORTOFOLIO LO", "amber", '<button type="button" class="lnk" data-go="PORT">Buka PORT</button>') + (k ? '<div class="stats" style="margin-top:0;grid-template-columns:repeat(3,minmax(0,1fr))">' + stat("Goyang setahun", n(k.vol, 0) + "%", "volatilitas") + stat("Hari biasa", "±" + n(k.day, 1) + "%", "sekitar " + money(port.total * k.day / 100)) + stat("BTC turun 10%", pct(-10 * k.beta), "kira-kira efek ke lo") + "</div>" + '<div style="margin-top:12px">' + table(["Aset", "Paparan", "Sumbangan risiko"], k.parts.map((x) => [{ html: go(x.k) }, n(x.w, 0) + "%", n(x.r, 0) + "%"])) + '</div><p class="note">Paparan dihitung dari total portofolio, termasuk perp. Kas dan vault dianggap nggak goyang. Hitungan ini mencakup ' + n(k.covered, 0) + "% paparan lo" + (k.covered < 99 ? ", sisanya koin yang nggak ada di matriks" : "") + ".</p>" : none("Isi PORT dulu. Nanti di sini kelihatan seberapa besar goyangan portofolio lo dan koin mana yang paling nyumbang risiko.")) + "</section></div>";
}

/*LAB*/
const LAB = { flow, rrg, lph };

/* ---------- Kejadian ---------- */
document.addEventListener("click", (e) => {
  const g = e.target.closest("[data-go]"), x = e.target.closest("[data-exp]"), s = e.target.closest("[data-sort]");
  const w = e.target.closest("[data-win]"), p = e.target.closest("[data-pair]");
  if (w || p) { const left = document.querySelector("#term .tbl-wrap")?.scrollLeft; if (w) win = w.dataset.win; else pair = p.dataset.pair.split(","); draw(); const box = document.querySelector("#term .tbl-wrap"); if (box) box.scrollLeft = left; return; }
  if (g) go2(g.dataset.go); else if (x) { expiry = +x.dataset.exp; draw(); } else if (s) { sort = s.dataset.sort; draw(); } else if (e.target.closest("[data-term=copy]") && d) copy(d.text);
});
$("term-form").onsubmit = (e) => { e.preventDefault(); if (go2($("term-in").value)) { $("term-in").value = ""; $("term-in").blur(); } };
document.addEventListener("visibilitychange", () => { if (!document.hidden) beat(); });
if (!STATIC_MODE) api("symbols").then((r) => { symbols = r.symbols; $("term-list").innerHTML = symbols.slice(0, 60).concat("PORT", "FUND", "OPT", "LIQ", "FED", "YLD", "CORR", "FLOW", "RRG", "SIM", "ASIM", "LPH").map((s) => '<option value="' + esc(s) + '">').join(""); }).catch(() => {});
if (!STATIC_MODE) setTimeout(flowStrip, 4000);
/* Buat palette: ketik kode, langsung ada di urutan pertama. */
const suggest = (t) => { const c = parse(t); return c ? [[(FUNCS[c.code] ? c.code + " · " + FUNCS[c.code] + (c.arg ? " " + c.arg : "") : c.code + " · layar aset" + (c.arg ? " " + TFNAME[c.arg] : "")), "terminal", () => go2(t)]] : []; };
const lookup = (t) => { const q = parse(t)?.code === "CARI" ? null : search(t); return q ? [["Cari “" + q.arg + "” di koin, token, dan berita", "terminal", () => go2("CARI " + q.arg)]] : []; };
/* Zona, berita, dan kapitalisasi datang dari /api/wire, jadi ikut digambar ulang saat itu berubah. */
const hubChanged = () => { loadPort(); if (port) mine(); else if (d?.kind === "asset" && $("term").offsetParent) drawAsset(); };
/* Tombol di stress test: isi nilai spot dari PORT, sisanya biarin. */
function toStress() { if (!port?.assets?.length) { Hub.toast("PORT masih kosong. Isi dulu di tab Terminal."); return; } const v = (s) => Math.round(Math.max(0, port.assets.find((a) => a.symbol === s)?.value || 0)); for (const [id, s] of [["stBtc", "BTC"], ["stHype", "HYPE"], ["stSol", "SOL"]]) $(id).value = v(s); calcStress(); Hub.toast("Spot BTC, HYPE, dan SOL diisi dari PORT"); }
return { open, go: go2, suggest, lookup, hubChanged, own, toStress };
})();
""".replace("/*LAB*/", LAB_JS)
