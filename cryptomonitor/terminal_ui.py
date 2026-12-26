"""Tab Terminal di halaman utama: baris perintah, layar aset, FUND, OPT, LIQ. Datanya dari terminal.py."""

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
.liqbars { display: flex; align-items: center; height: 170px; gap: 3px; } .liqbars div { flex: 1; height: 100%; display: flex; flex-direction: column; min-width: 0; }
.liqbars span { flex: 1; display: flex; } .liqbars span:first-child { align-items: flex-end; border-bottom: 1px solid var(--ink-3); } .liqbars i { width: 100%; border-radius: 2px; }
@media (max-width: 600px) { .cmdbar { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); } .cmdbar form { grid-column: 1 / -1; } }
@media (max-width: 780px) { .t-head .seg button { min-width: 46px; } .lnk { min-height: 44px; min-width: 44px; text-align: left; } }
"""

TERM_TAB = """
  <section class="card">
    <div class="card-head"><div class="card-kicker"><span class="dot dot-green"></span> TERMINAL</div><div class="card-meta" id="term-age"></div></div>
    <div class="cmdbar">
      <form id="term-form"><input class="inp" id="term-in" list="term-list" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="HYPE, BTC 4h, OPT ETH, FUND, LIQ" aria-label="Kode terminal"><datalist id="term-list"></datalist></form>
      <button class="btn" data-go="BTC">BTC</button><button class="btn" data-go="HYPE">HYPE</button><button class="btn" data-go="SOL">SOL</button><button class="btn" data-go="ETH">ETH</button>
      <button class="btn" data-go="FUND" title="Funding antar bursa">FUND</button><button class="btn" data-go="OPT" title="Opsi Deribit">OPT</button><button class="btn" data-go="LIQ" title="Likuidasi OKX">LIQ</button>
    </div>
  </section>
  <div id="term" aria-live="off"></div>
"""

TERM_JS = r"""
const Term = (() => {
"use strict";
const $ = (id) => document.getElementById(id), ok = Number.isFinite;
const { usd, money, pct, n, sign, badge, table, none, head, ago, put, story, copy, forget } = Hub.ui;
const FUNCS = { FUND: "Funding antar bursa", OPT: "Opsi Deribit", LIQ: "Likuidasi OKX" };
const TFS = ["15m", "1h", "4h", "1d"], TFNAME = { "15m": "15M", "1h": "1J", "4h": "4J", "1d": "1H" };
let symbols = ["BTC", "HYPE", "SOL", "ETH"], cur = null, d = null, seq = 0, timer, fullAt = 0, chart = null, lib = null, expiry = null, sort = "oi";
const day = (t) => new Date(t * 1000).toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "2-digit" });
const at = (t) => new Date(t * 1000).toLocaleString("id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const go = (s) => '<button type="button" class="lnk" data-go="' + esc(s) + '">' + esc(s) + "</button>";
const stat = (k, v, note = "", c = "") => '<div class="stat"><span>' + esc(k) + '</span><b class="' + c + '">' + esc(v) + "</b><small>" + esc(note) + "</small></div>";
const down = (what) => none(what + " lagi nggak kebaca. Dicoba lagi otomatis.");
const api = async (path) => { const r = await fetch("/api/term/" + path, { cache: "no-store" }); if (!r.ok) throw Error((await r.json().catch(() => ({}))).error || "gagal"); return r.json(); };

/* "BTC 4h", "opt eth", "$HYPE" jadi {code, arg}. Null kalau kodenya nggak ada. */
function parse(text) {
  let [a, b = ""] = String(text).trim().replace(/^\$/, "").split(/[\s/]+/); if (!a) return null;
  if (FUNCS[a.toUpperCase()]) { a = a.toUpperCase(); return { code: a, arg: a === "OPT" ? (b || "BTC").toUpperCase() : "" }; }
  const s = symbols.find((x) => x.toUpperCase() === a.toUpperCase()); if (!s) return null;
  b = b.toLowerCase(); return { code: s, arg: TFS.includes(b) ? b : "" };
}
const go2 = (text) => { const c = parse(text); if (!c) { Hub.toast("Kode “" + text + "” nggak ada. Coba HYPE, FUND, OPT, atau LIQ."); return false; } const h = "#go/" + c.code + (c.arg ? "/" + c.arg : ""); if (location.hash === h) route(); else location.hash = h; return true; };

/* Dipanggil router. Tanpa argumen: buka layar terakhir. */
function open(code, arg) {
  if (STATIC_MODE) return;
  code = code || cur?.code || "BTC"; if (!FUNCS[code]) arg = TFS.includes(arg) ? arg : cur?.tf || "1h"; else arg = code === "OPT" ? arg || (cur?.code === "OPT" ? cur.arg : "BTC") : "";
  const same = cur && cur.code === code && cur.arg === arg; cur = { code, arg, tf: FUNCS[code] ? cur?.tf : arg };
  document.querySelectorAll(".cmdbar [data-go]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.go === code));
  if (same && d) return beat(true);
  if (!d || d.symbol !== code || d.kind !== "asset") { dropChart(); expiry = null; $("term").innerHTML = '<section class="card">' + none(code === "LIQ" ? "Menarik likuidasi 24 jam. Pertama kali bisa sekitar 10 detik." : "Menarik data " + code + "…") + "</section>"; d = null; }
  $("term").setAttribute("aria-busy", "true"); full();
}
async function full() {
  const t = ++seq, c = cur; clearTimeout(timer);
  try {
    const x = await api("screen?code=" + encodeURIComponent(c.code) + "&arg=" + encodeURIComponent(c.arg)); if (t !== seq) return;
    d = x; fullAt = Date.now(); draw();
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
  if (!d || Date.now() - fullAt > 60000) return full();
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
  if (d.kind === "fund") $("term").innerHTML = fund(); else if (d.kind === "opt") $("term").innerHTML = opt(); else $("term").innerHTML = liq();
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
  put("ta-deriv", head("FUNDING", "blue", "disetahunkan") + (v ? '<div class="t-sub"><span style="font-family:inherit">Perkiraan berikutnya</span></div>' + [["Hyperliquid", v.hl], ["Binance", v.binance], ["Bybit", v.bybit]].map(([k, x]) => '<div class="kv"><span>' + k + '</span><strong class="' + (x > 25 ? "down" : x < 0 ? "up" : "") + '">' + pct(x) + "</strong></div>").join("") : "") +
    '<div class="t-sub">Hyperliquid 7 hari</div>' + (d.funding_history?.length ? lineChart("tf-" + d.symbol, d.funding_history.map((r) => ({ v: r.value, l: at(r.ts) })), { h: 120, fmt: (x) => pct(x), label: "Funding 7 hari" }) : down("Riwayat funding")) +
    '<p class="note">Plus: long bayar short. Minus: short bayar long.</p>');
  put("ta-flow", head("POSISI DAN ALIRAN", "amber", "OKX, 7 hari") + (d.flow ? '<div class="t-sub">Open interest <span class="' + sign(s.oi_24h_pct) + '">' + pct(s.oi_24h_pct) + " 24 jam</span></div>" + lineChart("to-" + d.symbol, (f.oi || []).map((r) => ({ v: r.oi, l: at(r.ts) })), { h: 92, fmt: money, label: "OI OKX" }) +
    '<div class="t-sub">Rasio akun long/short <span>' + n(s.ratio) + "</span></div>" + lineChart("tr-" + d.symbol, (f.ratio || []).map((r) => ({ v: r.value, l: at(r.ts) })), { h: 74, fmt: (x) => n(x), label: "Rasio long short" }) +
    (ok(s.taker_buy_pct) ? '<div class="t-sub">Taker 24 jam <span>beli ' + n(s.taker_buy_pct, 0) + "%</span></div>" + balance(s.taker_buy_pct) : "") : none(d.symbol + " nggak ada di data OKX, atau sumbernya lagi mati.")));
  const kind = { usd: money, x: (x) => n(x) + "×", satvb: (x) => n(x, 1) + " sat/vB" }, coin = Hub.coin(d.symbol);
  const zones = h?.zones?.length ? '<div class="t-sub">Zona DCA lo</div>' + h.zones.map((z) => '<div class="kv"><span>Zona ' + z.n + '</span><strong>' + usd(z.low) + "–" + usd(z.high) + "</strong></div>").join("") + (h.risk ? '<div class="kv"><span>Garis risiko</span><strong class="down">' + usd(h.risk) + "</strong></div>" : "") : "";
  put("ta-fund", head("FUNDAMENTAL", "green") + (coin ? [["Kapitalisasi", money(coin.market_cap)], ["Volume spot 24 jam", money(coin.volume_24h)], ["Harga 7 hari", pct(coin.change_7d_pct)]].map(([k, x]) => '<div class="kv"><span>' + k + "</span><strong>" + x + "</strong></div>").join("") : "") +
    (d.fundamentals || []).map((r) => '<div class="kv"><span>' + esc(r.label) + (r.note ? '<br><small class="muted">' + esc(r.note) + "</small>" : "") + "</span><strong>" + (kind[r.kind] || n)(r.value) + "</strong></div>").join("") + (d.fundamentals === null ? down("Data on-chain") : !coin && !d.fundamentals.length ? none("Belum ada sumber fundamental buat " + d.symbol + ".") : ""));
  put("ta-plan", head("ZONA DAN OPSI", "amber") + zones + (o ? '<div class="t-sub">Opsi ' + esc(day(o.ts)) + ' <button type="button" class="lnk" data-go="OPT ' + d.symbol + '">Buka OPT</button></div>' + [["Volatilitas tersirat", n(o.iv, 0) + "%"], ["Put/call", n(o.pc)], ["Max pain", usd(o.max_pain)]].map(([k, x]) => '<div class="kv"><span>' + k + "</span><strong>" + x + "</strong></div>").join("") : d.has_options ? down("Data opsi") : zones ? "" : none(d.symbol + " nggak ada di rencana DCA dan nggak punya opsi di Deribit.")));
  const rows = Hub.news(d.symbol);
  put("ta-news", head("BERITA " + d.symbol, "red", rows.length + " judul") + (rows.slice(0, 6).map(story).join("") || none("Belum ada berita yang nyebut " + d.symbol + ".")));
  candles();
}
function header() {
  const m = d.market, s = d.stats, h = Hub.holding(d.symbol), b = d.book;
  put("ta-head", '<div class="t-head"><span class="sym">' + esc(d.symbol) + '</span><span class="px">' + usd(m.mark) + '</span><span class="chg ' + sign(m.change_24h_pct) + '">' + pct(m.change_24h_pct, 2) + " 24 jam</span>" +
    (h?.mult != null ? badge(h.invalidated ? "DCA STOP" : "DCA " + n(h.mult) + "×", h.invalidated ? "red" : "green") : "") + (h?.where ? badge(h.where, "blue") : "") +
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
  const lines = () => { marks.splice(0).forEach((l) => bars.removePriceLine(l)); const h = Hub.holding(sym); if (!h) return; const add = (price, color, title) => price > 0 && marks.push(bars.createPriceLine({ price, color: css(color), title, lineWidth: 1, lineStyle: 2, axisLabelVisible: true }));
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

/* ---------- FUND ---------- */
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

/* ---------- Kejadian ---------- */
document.addEventListener("click", (e) => {
  const g = e.target.closest("[data-go]"), x = e.target.closest("[data-exp]"), s = e.target.closest("[data-sort]");
  if (g) go2(g.dataset.go); else if (x) { expiry = +x.dataset.exp; draw(); } else if (s) { sort = s.dataset.sort; draw(); } else if (e.target.closest("[data-term=copy]") && d) copy(d.text);
});
$("term-form").onsubmit = (e) => { e.preventDefault(); if (go2($("term-in").value)) { $("term-in").value = ""; $("term-in").blur(); } };
document.addEventListener("visibilitychange", () => { if (!document.hidden) beat(); });
if (!STATIC_MODE) api("symbols").then((r) => { symbols = r.symbols; $("term-list").innerHTML = symbols.slice(0, 60).concat("FUND", "OPT", "LIQ").map((s) => '<option value="' + esc(s) + '">').join(""); }).catch(() => {});
/* Buat palette: ketik kode, langsung ada di urutan pertama. */
const suggest = (t) => { const c = parse(t); return c ? [[(FUNCS[c.code] ? c.code + " · " + FUNCS[c.code] + (c.arg ? " " + c.arg : "") : c.code + " · layar aset" + (c.arg ? " " + TFNAME[c.arg] : "")), "terminal", () => go2(t)]] : []; };
/* Zona, berita, dan kapitalisasi datang dari /api/wire, jadi ikut digambar ulang saat itu berubah. */
const hubChanged = () => { if (d?.kind === "asset" && $("term").offsetParent) drawAsset(); };
return { open, go: go2, suggest, hubChanged };
})();
"""
