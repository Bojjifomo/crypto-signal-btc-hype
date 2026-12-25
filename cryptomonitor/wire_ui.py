"""The Wire: halaman utama :8800. Satu file tanpa dependensi, nilai remote cuma masuk lewat esc()."""

VIEWS = (
    ("ringkas", "Ringkas"),
    ("pasar", "Pasar"),
    ("lp", "LP"),
    ("berita", "Berita"),
    ("tools", "Tools"),
    ("sistem", "Sistem"),
)
FILTERS = (
    ("MINE", "Buat lo"),
    ("ALL", "Semua"),
    ("MAKRO", "Makro"),
    ("CRYPTO", "Kripto"),
    ("DEFI", "DeFi"),
    ("REGULASI", "Regulasi"),
    ("SECURITY", "Keamanan"),
    ("IHSG", "IHSG"),
)


def render_wire_html() -> str:
    tabs = "".join(f'<a href="#{k}" data-tab="{k}">{label}</a>' for k, label in VIEWS)
    filters = "".join(f'<button data-filter="{k}">{label}</button>' for k, label in FILTERS)
    return PAGE.replace("@TABS@", tabs).replace("@FILTERS@", filters)


PAGE = r"""<!doctype html>
<html lang="id"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="The Wire">
<link rel="icon" href="data:,"><title>The Wire</title>
<style>
:root {
  --bg: #f6f6f3; --surface: #ffffff; --ink: #1c1f23; --dim: #595f67; --rule: #dbdbd4; --wash: #ecece6;
  --brand: #a3201d; --up: #146c43; --down: #b3261e; --warn: #835400; --mark: #3b6ea5; --zone: #cfe0f1;
  --serif: Charter, "Iowan Old Style", Georgia, serif;
  --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
  color-scheme: light;
}
:root.dark {
  --bg: #15181b; --surface: #1d2125; --ink: #e9e7e2; --dim: #a7aeb6; --rule: #343a41; --wash: #272c31;
  --brand: #ff8f85; --up: #6fd6a0; --down: #ff958c; --warn: #e8b65a; --mark: #82b1e0; --zone: #2b4258;
  color-scheme: dark;
}
* { box-sizing: border-box; min-width: 0; }
html { scroll-padding-top: 76px; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 16px/1.55 var(--sans); overflow-wrap: anywhere; font-variant-numeric: tabular-nums; }
.wrap { max-width: 1200px; margin: auto; padding: 0 28px 72px; }
h1, h2, h3, p { margin: 0; }
h1 { font: 600 clamp(27px, 3.3vw, 42px)/1.17 var(--serif); letter-spacing: -.015em; text-wrap: balance; }
h2 { font: 600 22px/1.25 var(--serif); margin-bottom: 12px; }
h3 { font: 600 16px/1.4 var(--sans); }
a { color: inherit; }
small, .dim { color: var(--dim); }
small, h2 small { font: 400 13.5px/1.5 var(--sans); letter-spacing: 0; }
.up { color: var(--up); } .down { color: var(--down); } .warn { color: var(--warn); }
[hidden] { display: none !important; }
:focus-visible { outline: 3px solid var(--mark); outline-offset: 2px; }
button, .btn, input, select { font: inherit; color: inherit; min-height: 44px; border: 1px solid var(--rule); border-radius: 8px; background: var(--surface); padding: 0 14px; }
button, .btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-width: 44px; font-weight: 600; font-size: 15px; cursor: pointer; text-decoration: none; }
button:hover, .btn:hover { border-color: var(--ink); }
button.main { background: var(--ink); border-color: var(--ink); color: var(--bg); }
button:disabled { opacity: .55; cursor: default; }
input, select { width: 100%; }
input::placeholder { color: var(--dim); opacity: 1; }
summary { cursor: pointer; min-height: 44px; min-width: 44px; display: flex; align-items: center; font-weight: 600; font-size: 15px; color: var(--dim); }
summary::before { content: "+"; width: 18px; flex: none; }
details[open] > summary::before { content: "−"; }
summary:hover { color: var(--ink); }

/* Header */
.top { position: sticky; top: 0; z-index: 5; background: var(--bg); border-bottom: 1px solid var(--rule); }
.bar { max-width: 1200px; margin: auto; padding: 0 28px; display: flex; align-items: center; gap: 20px; height: 62px; }
.brand { font: 700 27px/1 var(--serif); letter-spacing: -.03em; text-decoration: none; white-space: nowrap; min-height: 44px; display: flex; align-items: center; gap: 6px; }
.brand i { color: var(--brand); }
.tabs { display: flex; gap: 2px; flex: 1; }
.tabs a { min-height: 44px; min-width: 44px; padding: 0 13px; display: flex; align-items: center; justify-content: center; text-decoration: none; font-weight: 600; font-size: 15px; color: var(--dim); border-bottom: 3px solid transparent; }
.tabs a:hover { color: var(--ink); }
.tabs a[aria-current] { color: var(--ink); border-color: var(--brand); }
.bar button { padding: 0 12px; }
#notice { max-width: 1200px; margin: auto; padding: 10px 28px 0; color: var(--warn); font-weight: 600; }
#notice:empty { display: none; }

/* Harga berjalan */
.tape { display: grid; grid-template-columns: repeat(8, 1fr); border-bottom: 1px solid var(--rule); }
.tape div { padding: 14px 0 14px 14px; border-left: 1px solid var(--rule); }
.tape div:first-child { border: 0; padding-left: 0; }
.tape span { display: block; font-size: 13.5px; color: var(--dim); }
.tape b { display: block; font-size: 17px; line-height: 1.35; }
.tape em { font-style: normal; font-size: 13.5px; }

/* Tata letak */
.view { padding-top: 28px; }
.block { margin-top: 44px; }
.block:first-child { margin-top: 0; }
.split { display: grid; grid-template-columns: minmax(0, 7fr) minmax(0, 5fr); gap: 44px; }
.half { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 44px; }
.lead p { font-size: 17px; margin-top: 14px; max-width: 60ch; }
.stance { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-bottom: 14px; font-weight: 600; }
.tag { display: inline-block; font-size: 13.5px; font-weight: 600; line-height: 1.3; padding: 4px 9px; border-radius: 6px; background: var(--wash); color: var(--ink); }
.tag.up { color: var(--up); } .tag.down { color: var(--down); } .tag.warn { color: var(--warn); }
.rows > * { border-top: 1px solid var(--rule); }
.rows > *:last-child { border-bottom: 1px solid var(--rule); }

/* Neraca pendorong */
.driver { display: grid; grid-template-columns: minmax(0, 1fr) auto 84px; gap: 4px 14px; padding: 9px 0; align-items: center; }
.driver b { font-weight: 600; font-size: 15px; display: block; line-height: 1.35; }
.driver small { display: block; line-height: 1.35; }
.driver strong { font-size: 15px; }
.scale { position: relative; height: 10px; border-radius: 5px; background: linear-gradient(var(--dim), var(--dim)) 50% 50% / 1px 100% no-repeat var(--wash); }
.scale i { position: absolute; top: 0; height: 10px; width: 50%; border-radius: 5px; }
.scale .neg { right: 50%; background: var(--down); border-radius: 5px 0 0 5px; }
.scale .pos { left: 50%; background: var(--up); border-radius: 0 5px 5px 0; }

/* Tindakan */
.act { display: grid; grid-template-columns: 116px minmax(0, 1fr) auto; gap: 6px 18px; padding: 17px 0; align-items: start; }
.act h3 { font-size: 17px; }
.act p { margin-top: 3px; }
.act .do { font-weight: 600; }

/* Bacaan silang */
.reads { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 26px 44px; }
.reads article { border-top: 1px solid var(--rule); padding-top: 14px; }
.reads p { margin: 5px 0 7px; }

/* Posisi */
.hold { display: grid; grid-template-columns: 170px minmax(0, 1fr) 170px; gap: 8px 26px; padding: 18px 0; align-items: center; }
.hold .px { font: 600 22px/1.25 var(--sans); }
.track { position: relative; height: 30px; }
.track::before { content: ""; position: absolute; inset: 12px 0; background: var(--wash); border-radius: 3px; }
.track .z { position: absolute; top: 6px; height: 18px; background: var(--zone); border-radius: 3px; min-width: 4px; }
.track .r, .track .c { position: absolute; top: 4px; height: 22px; width: 3px; margin-left: -1px; background: var(--down); border-radius: 2px; }
.track .c { background: var(--up); }
.track .p { position: absolute; top: 8px; width: 14px; height: 14px; margin-left: -7px; border-radius: 50%; background: var(--ink); box-shadow: 0 0 0 3px var(--bg); }
.levels { display: flex; flex-wrap: wrap; gap: 2px 16px; font-size: 13.5px; color: var(--dim); }
.levels b { color: var(--ink); font-weight: 600; }

/* Data */
table { width: 100%; border-collapse: collapse; font-size: 15px; }
th { font-weight: 600; font-size: 13.5px; color: var(--dim); text-align: right; padding: 8px 0 8px 10px; }
td { text-align: right; padding: 10px 0 10px 10px; border-top: 1px solid var(--rule); }
th:first-child, td:first-child { text-align: left; padding-left: 0; }
td:first-child { font-weight: 600; }
td:not(:first-child) { white-space: nowrap; }
#sources td, #macro td { white-space: normal; }
td .link { min-height: 28px; }
.kv { display: flex; justify-content: space-between; gap: 16px; padding: 9px 0; font-size: 15px; }
.kv span { color: var(--dim); } .kv strong { text-align: right; font-weight: 600; }
.box { background: var(--surface); border: 1px solid var(--rule); border-radius: 12px; padding: 20px 22px; }
.link { font-weight: 600; min-height: 44px; min-width: 44px; display: inline-flex; align-items: center; text-underline-offset: 3px; }
.plot { position: relative; height: 170px; margin: 8px 0 4px; touch-action: pan-y; }
.plot svg { display: block; width: 100%; height: 100%; overflow: hidden; }
.plot .cur { position: absolute; top: 0; bottom: 0; width: 1px; background: var(--dim); pointer-events: none; }
.plot .tip { position: absolute; top: 0; padding: 4px 9px; background: var(--ink); color: var(--bg); font-size: 13.5px; font-weight: 600; border-radius: 6px; white-space: nowrap; pointer-events: none; }
.ends { display: flex; justify-content: space-between; font-size: 13.5px; color: var(--dim); }
.big { font: 600 24px/1.2 var(--sans); }

/* Berita */
.filters { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
.filters button { font-size: 14px; padding: 0 13px; }
.filters button[aria-pressed="true"] { background: var(--ink); border-color: var(--ink); color: var(--bg); }
.story { padding: 15px 0; }
.story a, .story .t { font: 600 19px/1.32 var(--serif); text-decoration: none; display: flex; align-items: center; min-height: 44px; min-width: 44px; }
.story a:hover { text-decoration: underline; text-underline-offset: 3px; }
.meta { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: center; font-size: 13.5px; color: var(--dim); }

/* Tools */
.tools { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px; align-items: start; }
.fields { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin: 14px 0 16px; }
label { font-size: 14px; font-weight: 600; color: var(--dim); display: block; }
label input, label select { margin: 4px 0 0; color: var(--ink); font-weight: 400; font-size: 16px; background: var(--bg); }
.wide { grid-column: 1 / -1; }
.out { border-top: 1px solid var(--rule); padding-top: 14px; }
.out .big { display: block; margin-bottom: 2px; }
.out p { margin-top: 10px; }
.btns { display: flex; flex-wrap: wrap; gap: 10px; }

/* Sistem */
.check { display: grid; grid-template-columns: 92px minmax(0, 1fr); gap: 2px 16px; padding: 13px 0; }
.svc { display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 10px 0; }

dialog { border: 1px solid var(--rule); border-radius: 14px; background: var(--surface); color: var(--ink); width: min(560px, calc(100vw - 28px)); padding: 14px; margin-top: 12vh; }
dialog::backdrop { background: rgba(0, 0, 0, .45); }
#cmds { max-height: 46vh; overflow: auto; margin-top: 8px; }
#cmds button { width: 100%; justify-content: space-between; border: 0; background: none; font-weight: 500; }
#cmds button.on { background: var(--wash); }
#toast { position: fixed; left: 50%; bottom: 28px; transform: translateX(-50%); z-index: 9; background: var(--ink); color: var(--bg); font-weight: 600; font-size: 15px; padding: 11px 18px; border-radius: 10px; max-width: calc(100vw - 28px); }

@media (max-width: 900px) {
  .wrap { padding: 0 18px calc(104px + env(safe-area-inset-bottom)); }
  .bar { padding: 0 18px; height: 56px; gap: 8px; justify-content: space-between; }
  #notice { padding: 10px 18px 0; }
  .tabs { position: fixed; z-index: 6; left: 0; right: 0; bottom: 0; background: var(--surface); border-top: 1px solid var(--rule); padding-bottom: env(safe-area-inset-bottom); gap: 0; }
  .tabs a { flex: 1; padding: 0; min-height: 56px; font-size: 13.5px; border-bottom: 0; border-top: 3px solid transparent; }
  .top { position: static; }
  .tape { grid-template-columns: repeat(4, 1fr); }
  .tape div { padding: 10px 0 10px 10px; }
  .tape div:nth-child(4n+1) { border: 0; padding-left: 0; }
  .tape b { font-size: 15.5px; }
  .split, .half, .reads, .tools { grid-template-columns: minmax(0, 1fr); gap: 32px; }
  .reads { gap: 20px; } .tools { gap: 16px; }
  .view { padding-top: 22px; } .block { margin-top: 36px; }
  .act { grid-template-columns: minmax(0, 1fr); gap: 7px; }
  .hold { grid-template-columns: minmax(0, 1fr) auto; }
  .hold .mid { grid-column: 1 / -1; order: 3; }
  .hold .end { text-align: right; }
  .box { padding: 18px 16px; }
  table { font-size: 14px; } th { font-size: 13px; } th, td { padding-left: 6px; }
  td .link { min-height: 44px; }
  .opt { display: none; }
  #toast { bottom: calc(76px + env(safe-area-inset-bottom)); }
}
@media (min-width: 901px) { .hold .end { text-align: right; } }
@media (prefers-reduced-motion: no-preference) { .track .p { transition: left .4s; } }
</style></head><body>
<div class="top"><div class="bar">
  <a class="brand" href="#ringkas"><span>The</span> <i>Wire</i></a>
  <nav class="tabs" aria-label="Bagian">@TABS@</nav>
  <span class="btns" style="flex-wrap:nowrap"><button id="find" aria-label="Cari perintah">Cari <span class="dim opt">/</span></button>
  <button id="refresh" class="main">Refresh</button></span>
</div></div>
<p id="notice" role="status"></p>
<div class="wrap">
<div id="tape" class="tape" aria-label="Harga utama"></div>
<main>
<section class="view" id="v-ringkas">
  <div class="split block"><div class="lead" id="lead"></div><div id="drivers"></div></div>
  <div class="block" id="actions"></div>
  <div class="block" id="holdings"></div>
  <div class="block" id="reads"></div>
  <div class="split block"><div id="topnews"></div><div id="agenda"></div></div>
</section>
<section class="view" id="v-pasar" hidden>
  <div class="block" id="assets"></div>
  <div class="half block"><div id="btcchart"></div><div id="etf"></div></div>
  <div class="half block"><div id="perps"></div><div id="macro"></div></div>
  <div class="half block"><div id="stable"></div><div id="odds"></div></div>
  <div class="half block"><div id="ihsg"></div><div id="movers"></div></div>
</section>
<section class="view" id="v-lp" hidden>
  <div class="block" id="lpcall"></div>
  <div class="block" id="venues"></div>
  <div class="split block"><div id="chains"></div><div id="lpterm"></div></div>
  <div class="block" id="pools"></div>
  <div class="half block"><div id="hacks"></div><div id="fees"></div></div>
</section>
<section class="view" id="v-berita" hidden>
  <div class="split"><div><h2>Berita <small id="count"></small></h2>
    <div class="filters" id="filters">@FILTERS@</div>
    <input id="search" type="search" placeholder="Cari judul, aset, atau media" aria-label="Cari berita">
    <div id="news" class="rows" style="margin-top:14px"></div>
    <button id="more" style="width:100%;margin-top:14px" hidden>Tampilkan lagi</button></div>
  <div id="predictions"></div></div>
</section>
<section class="view" id="v-tools" hidden>
  <div class="tools">
  <form class="box" id="t-dca"><h2>Pembagian tranche DCA</h2>
    <p class="dim">Pecah dana jadi beli sekarang dan limit di dua zona. Pengali ikut aturan v2.</p>
    <div class="fields">
      <label>Aset<select name="asset"><option>BTC</option><option>HYPE</option></select></label>
      <label>Dana tranche (Rp)<input name="fund" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>Beli sekarang (%)<input name="now" type="number" min="0" max="100" step="any" inputmode="decimal"></label>
      <label>Kurs USD/IDR<input name="fx" type="number" min="1" step="any" inputmode="decimal"></label>
      <label>Jumlah yang dipegang<input name="qty" type="number" min="0" step="any" inputmode="decimal" placeholder="opsional"></label>
      <label>Harga rata-rata ($)<input name="avg" type="number" min="0" step="any" inputmode="decimal" placeholder="opsional"></label>
    </div><div class="out" aria-live="polite"></div></form>
  <form class="box" id="t-range"><h2>Uji range LP</h2>
    <p class="dim">Peluang harga tetap di dalam range, dan rugi kalau tembus.</p>
    <div class="fields">
      <label>Aset<select name="asset"><option>SOL</option><option>BTC</option><option>HYPE</option></select></label>
      <label>Lama posisi (hari)<input name="days" type="number" min="0.1" step="any" inputmode="decimal" data-def="7"></label>
      <label>Batas bawah (%)<input name="lo" type="number" min="1" max="95" step="any" inputmode="decimal" data-def="15"></label>
      <label>Batas atas (%)<input name="hi" type="number" min="1" step="any" inputmode="decimal" data-def="15"></label>
      <label>Fee per hari (%)<input name="fee" type="number" min="0" step="any" inputmode="decimal" data-def="0.5"></label>
      <label>Volatilitas setahun (%)<input name="vol" type="number" min="1" step="any" inputmode="decimal"></label>
    </div><div class="out" aria-live="polite"></div></form>
  <form class="box" id="t-size"><h2>Ukuran posisi</h2>
    <p class="dim">Tentuin rugi maksimal dulu, baru besar posisinya.</p>
    <div class="fields">
      <label>Aset<select name="asset"><option>BTC</option><option>HYPE</option><option>SOL</option><option>NVDA</option></select></label>
      <label>Modal ($)<input name="cap" type="number" min="0" step="any" inputmode="decimal" data-def="10000"></label>
      <label>Risiko per posisi (%)<input name="risk" type="number" min="0" max="100" step="any" inputmode="decimal" data-def="1"></label>
      <label>Entry ($)<input name="entry" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>Stop ($)<input name="stop" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>Target ($)<input name="target" type="number" min="0" step="any" inputmode="decimal"></label>
    </div><div class="out" aria-live="polite"></div></form>
  <form class="box" id="t-stress"><h2>Stress test portofolio</h2>
    <p class="dim">Kalau BTC jatuh, seberapa banyak yang ikut keseret. Isian disimpan di browser ini dan sama dengan yang di desk.</p>
    <div class="fields">
      <label class="wide">BTC turun <span id="shock">20%</span><input name="shock" type="range" min="5" max="60" step="5" data-def="20" value="20" style="padding:0"></label>
      <label>Spot BTC ($)<input name="stBtc" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>Spot HYPE ($)<input name="stHype" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>Spot SOL ($)<input name="stSol" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>NVDA ($)<input name="stNvda" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>Saham IDX ($)<input name="stIhsg" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>LP stablecoin ($)<input name="stLpStable" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>LP pasangan ETH ($)<input name="stLpEth" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>LP pasangan HYPE ($)<input name="stLpHype" type="number" min="0" step="any" inputmode="decimal"></label>
      <label>LP pasangan SOL ($)<input name="stLpSol" type="number" min="0" step="any" inputmode="decimal"></label>
    </div><div class="out" aria-live="polite"></div></form>
  <form class="box" id="t-cat"><h2>Catatan agenda</h2>
    <p class="dim">Tambah event sendiri: unlock, insentif, earnings. Muncul di Ringkas.</p>
    <div class="fields">
      <label>Waktu<input name="when" maxlength="60" required placeholder="Jum 11, 22:00 WIB"></label>
      <label>Event<input name="title" maxlength="140" required placeholder="Unlock HYPE"></label>
      <label class="wide">Catatan<input name="detail" maxlength="240" placeholder="opsional"></label>
    </div><button class="main">Simpan event</button><div id="catlist" class="rows" style="margin-top:14px"></div></form>
  <div class="box"><h2>Bawa ke agent</h2>
    <p class="dim">Salin kondisi pasar, tindakan, dan kualitas data dalam satu teks. Tinggal tempel ke Claude atau agent lain.</p>
    <div class="btns" style="margin-top:14px"><button data-do="context" class="main">Salin konteks</button><button data-do="digest">Salin ringkasan pendek</button></div></div>
  </div>
</section>
<section class="view" id="v-sistem" hidden>
  <div class="split block"><div id="checks"></div><div><h2>Aplikasi lain</h2><div id="services" class="rows"></div></div></div>
  <div class="split block"><div><h2>Kontrol</h2><div class="btns">
    <button data-do="resync">Sinkron ulang desk</button><button data-do="telegram">Kirim ringkasan ke Telegram</button>
    <button data-do="theme">Ganti tema</button><a class="btn" href="/desk#settings">Pengaturan</a>
    <a class="btn" href="/desk">Desk lengkap</a><a class="btn" href="/dashboard">Chart workstation</a><a class="btn" href="/lp-pulse">LP Pulse</a></div>
    <p class="dim" style="margin-top:12px">Sinkron ulang menarik semua data desk dari awal dan bisa makan waktu sekitar satu menit.</p></div>
  <div><h2>Agent AGY Office</h2><div id="agy"></div></div></div>
  <div class="block" id="sources"></div>
</section>
</main></div>
<dialog id="palette" aria-label="Cari perintah"><input id="q" type="search" placeholder="Mau ke mana atau ngapain?" aria-label="Perintah"><div id="cmds"></div></dialog>
<div id="toast" role="status" hidden></div>
<script>
"use strict";
const $ = (id) => document.getElementById(id);
const ok = Number.isFinite;
const esc = (v) => String(v ?? "–").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const n = (v, d = 2) => (ok(v) ? v.toLocaleString("en-US", { maximumFractionDigits: d }) : "–");
const usd = (v) => (ok(v) ? (v < 0 ? "-$" : "$") + Math.abs(v).toLocaleString("en-US", Math.abs(v) >= 1 || !v ? { maximumFractionDigits: Math.abs(v) >= 1000 ? 0 : 2 } : { maximumSignificantDigits: 3 }) : "–");
const money = (v) => (ok(v) ? (v < 0 ? "-$" : "$") + Math.abs(v).toLocaleString("en-US", { notation: "compact", maximumFractionDigits: 1 }) : "–");
const pct = (v, d = 1) => (ok(v) ? (v > 0 ? "+" : "") + v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }) + "%" : "–");
const rp = (v) => (ok(v) ? "Rp " + Math.round(v).toLocaleString("id-ID") : "–");
const sign = (v) => (v > 0 ? "up" : v < 0 ? "down" : "");
const clock = (t) => t ? new Date(t * 1000).toLocaleString("id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "–";
const day = (t) => new Date(t * 1000).toLocaleDateString("id-ID", { day: "numeric", month: "short" });
const ago = (t) => {
  if (!t) return "waktu nggak ada";
  const m = Math.max(0, Math.floor((Date.now() / 1000 - t) / 60));
  return m < 1 ? "baru saja" : m < 60 ? m + " menit lalu" : m < 1440 ? Math.floor(m / 60) + " jam lalu" : Math.floor(m / 1440) + " hari lalu";
};
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} },
};
const kv = (k, v, c = "") => '<div class="kv"><span>' + esc(k) + '</span><strong class="' + c + '">' + esc(v) + "</strong></div>";
const none = (t) => '<p class="dim">' + esc(t) + "</p>";
const head = (t, note) => "<h2>" + esc(t) + (note ? " <small>" + esc(note) + "</small>" : "") + "</h2>";
const link = (v, label, cls = "link") => {
  try {
    const u = new URL(v);
    if (["http:", "https:"].includes(u.protocol) && !u.username && !u.password)
      return '<a class="' + cls + '" target="_blank" rel="noopener noreferrer" href="' + esc(u.href) + '">' + esc(label) + "</a>";
  } catch {}
  return '<span class="t">' + esc(label) + "</span>";
};
const table = (cols, rows) => "<table><thead><tr>" + cols.map((c) => "<th>" + esc(c) + "</th>").join("") + "</tr></thead><tbody>" +
  rows.map((r) => "<tr>" + r.map((c) => (Array.isArray(c) ? '<td class="' + c[1] + '">' + esc(c[0]) : "<td>" + (c?.html ?? esc(c))) + "</td>").join("") + "</tr>").join("") + "</tbody></table>";
let toastTimer;
function toast(t) {
  $("toast").textContent = t; $("toast").hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => ($("toast").hidden = true), 4000);
}
/* Ganti isi cuma kalau berubah, supaya posisi baca dan <details> yang kebuka nggak hilang. */
const drawn = {};
function put(id, html) {
  if (drawn[id] === html) return;
  const open = [...$(id).querySelectorAll("details")].map((d) => d.open);
  $(id).innerHTML = drawn[id] = html;
  [...$(id).querySelectorAll("details")].forEach((d, i) => { if (open[i]) d.open = true; });
}

let data, filter = "MINE", limit = 15, services;
const seen = store.get("wire-seen", null);

/* ---------- Grafik ---------- */
const series = {};
function plot(id, rows, fmt, { bars = false, bands = [], color = "mark", label } = {}) {
  const pts = rows.filter((r) => ok(r.value));
  if (pts.length < 2) return none("Datanya belum ada.");
  const vals = pts.map((r) => r.value).concat(bands.flatMap((b) => [b.low, b.high]), bars ? [0] : []);
  let lo = Math.min(...vals), hi = Math.max(...vals);
  const pad = (hi - lo || 1) * 0.06; lo -= pad; hi += pad;
  const y = (v) => 100 - ((v - lo) / (hi - lo)) * 100;
  series[id] = { pts, fmt, bars };
  const w = 1000 / pts.length;
  const body = bars
    ? pts.map((r, i) => '<rect x="' + (i * w + w * 0.15) + '" width="' + w * 0.7 + '" y="' + Math.min(y(r.value), y(0)) + '" height="' + Math.max(0.6, Math.abs(y(r.value) - y(0))) + '" fill="var(--' + (r.value < 0 ? "down" : "up") + ')"/>').join("") + '<path d="M0 ' + y(0) + 'H1000" stroke="var(--dim)" vector-effect="non-scaling-stroke"/>'
    : bands.map((b) => '<rect x="0" width="1000" y="' + y(b.high) + '" height="' + (y(b.low) - y(b.high)) + '" fill="var(--zone)"/>').join("") +
      '<polyline fill="none" stroke="var(--' + color + ')" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke" points="' + pts.map((r, i) => (i * 1000) / (pts.length - 1) + "," + y(r.value)).join(" ") + '"/>';
  const name = (r) => r.label || day(r.ts);
  return '<div class="plot" data-plot="' + id + '"><svg role="img" aria-label="' + esc(label) + '" viewBox="0 0 1000 100" preserveAspectRatio="none">' + body + "</svg></div>" +
    '<div class="ends"><span>' + esc(name(pts[0])) + "</span><span>" + esc(name(pts.at(-1))) + "</span></div>" +
    "<details><summary>Lihat angka</summary>" + table(["Tanggal", "Nilai"], pts.slice(-14).reverse().map((r) => [name(r), fmt(r.value)])) + "</details>";
}
function hover(e) {
  const box = e.target.closest?.(".plot");
  document.querySelectorAll(".plot .cur, .plot .tip").forEach((x) => x.remove());
  if (!box || e.type === "pointerleave") return;
  const s = series[box.dataset.plot], r = box.getBoundingClientRect(), f = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
  const i = s.bars ? Math.min(s.pts.length - 1, Math.floor(f * s.pts.length)) : Math.round(f * (s.pts.length - 1));
  const at = s.bars ? (i + 0.5) / s.pts.length : i / (s.pts.length - 1), p = s.pts[i];
  const cur = document.createElement("div"), tip = document.createElement("div");
  cur.className = "cur"; cur.style.left = "min(" + at * 100 + "%, calc(100% - 1px))";
  tip.className = "tip"; tip.textContent = (p.label || day(p.ts)) + "  " + s.fmt(p.value);
  box.append(cur, tip);
  tip.style.left = Math.min(r.width - tip.offsetWidth, Math.max(0, at * r.width - tip.offsetWidth / 2)) + "px";
}
document.addEventListener("pointermove", hover); document.addEventListener("pointerdown", hover);

/* ---------- Ringkas ---------- */
const SEV = { critical: ["Cek sekarang", "down"], warning: ["Perhatian", "warn"], info: ["Info", ""] };
const STANCE = { defensive: "down", cautious: "warn", neutral: "", constructive: "up", risk_on: "up", unknown: "" };
const GO = { pasar: "Lihat pasar", lp: "Lihat LP", tools: "Buka Tools", sistem: "Lihat sistem" };
function ladder(h) {
  const marks = [h.price, h.risk, h.reclaim, ...h.zones.flatMap((z) => [z.low, z.high])].filter(ok);
  let lo = Math.min(...marks), hi = Math.max(...marks); const pad = (hi - lo || 1) * 0.04; lo -= pad; hi += pad;
  const at = (v) => ((v - lo) / (hi - lo)) * 100;
  return '<div class="track" role="img" aria-label="' + esc(h.symbol + " " + usd(h.price) + ", " + h.where) + '">' +
    h.zones.map((z) => '<span class="z" style="left:' + at(z.low) + "%;width:" + (at(z.high) - at(z.low)) + '%"></span>').join("") +
    (ok(h.risk) ? '<span class="r" style="left:' + at(h.risk) + '%"></span>' : "") + (ok(h.reclaim) ? '<span class="c" style="left:' + at(h.reclaim) + '%"></span>' : "") +
    '<span class="p" style="left:' + at(h.price) + '%"></span></div><div class="levels">' +
    (ok(h.risk) ? "<span>Risiko <b>" + usd(h.risk) + "</b></span>" : "") +
    [...h.zones].reverse().map((z) => "<span>Zona " + z.n + " <b>" + usd(z.low) + "–" + usd(z.high) + "</b></span>").join("") +
    (ok(h.reclaim) ? "<span>Reclaim <b>" + usd(h.reclaim) + "</b></span>" : "") + "</div>";
}
const multText = (h) => (h.mult == null ? "" : h.invalidated ? "DCA berhenti" : "DCA " + n(h.mult) + "×");
const holdRow = (h, full) =>
  '<div class="hold"><div><h3>' + h.symbol + '</h3><span class="px">' + usd(h.price) + '</span> <small class="' + sign(h.change_24h) + '">' + pct(h.change_24h) + "</small></div>" +
  '<div class="mid">' + ladder(h) + (full && h.action ? '<p style="margin-top:8px">' + esc(h.action) + "</p>" : "") +
  (full ? '<div class="levels" style="margin-top:6px"><span>Dari puncak <b>' + (ok(h.drawdown_pct) ? "-" + n(h.drawdown_pct, 1) + "%" : "–") + "</b></span><span>7 hari <b>" + pct(h.change_7d) + "</b></span><span>RSI <b>" + n(h.rsi, 0) + "</b></span>" + (h.cycle ? "<span>Siklus <b>" + esc(h.cycle) + "</b></span>" : "") + (h.reversal ? "<span>Reversal <b>" + esc(h.reversal) + "</b></span>" : "") + "</div>" : "") + "</div>" +
  '<div class="end">' + (h.mult == null ? "" : '<strong class="' + (h.invalidated ? "down" : "") + '">' + multText(h) + "</strong><br>") + "<small>" + esc(h.where) + "</small></div></div>";
const MEDIA = { zerohedge: "ZeroHedge", rekt: "Rekt", cointelegraph: "Cointelegraph", block: "The Block", decrypt: "Decrypt", defiant: "The Defiant", coindesk: "CoinDesk" };
const story = (r) => '<div class="story">' + link(r.url, r.title, "") + '<div class="meta"><span>' + esc(ago(r.published_at)) + "</span><span>" + esc(r.sources.map((k) => MEDIA[k] || k).join(", ")) + "</span>" +
  (r.breaking ? '<span class="tag down">Baru dan penting</span>' : "") + (r.mine || []).map((m) => '<span class="tag">' + esc(m) + "</span>").join("") + (r.stale ? "<span>data lama</span>" : "") + "</div></div>";
const mine = () => (data.news || []).filter((r) => r.mine?.length);

function sinceLast(x) {
  if (!seen || Date.now() - seen.t < 36e5) return "";
  const out = [];
  for (const k of ["BTC", "HYPE", "SOL", "IHSG", "USDIDR"]) {
    const a = seen.v[k], b = x.tape[k]?.value;
    if (a && b && Math.abs(b / a - 1) >= 0.005) out.push(({ USDIDR: "USD/IDR" }[k] || k) + " " + pct((b / a - 1) * 100));
  }
  if (seen.stance && seen.stance !== x.hub.stance.label) out.push("sikap " + seen.stance + " jadi " + x.hub.stance.label);
  const fresh = mine().filter((r) => r.published_at * 1000 > seen.t).length;
  if (fresh) out.push(fresh + " berita baru buat lo");
  return '<p><b>Sejak ' + esc(ago(seen.t / 1000)) + ":</b> " + esc(out.join(", ") || "nggak ada perubahan berarti") + ".</p>";
}

function render(x) {
  data = x;
  const h = x.hub, d = x.desk, s = h.stance;
  $("refresh").textContent = x.refreshing ? "Menarik…" : "Refresh";
  $("notice").textContent = x.status === "unavailable" ? "Semua feed gagal ditarik. Cek koneksi, detailnya ada di Sistem."
    : !h.ready ? "Data desk masih disiapkan. Harga dan berita jalan duluan." : "";
  put("tape", ["BTC", "HYPE", "SOL", "TNX", "DXY", "USDIDR", "IHSG", "FNG"].map((k) => {
    const q = x.tape[k], name = { TNX: "Yield 10Y", DXY: "Dolar", USDIDR: "USD/IDR", FNG: "Fear & Greed" }[k] || k;
    const v = !q ? "–" : ["BTC", "HYPE", "SOL"].includes(k) ? usd(q.value) : n(q.value, k === "IHSG" || k === "USDIDR" ? 0 : 2) + (k === "TNX" ? "%" : "");
    /* Lewat TTL beberapa menit itu wajar. Tandai cuma kalau feed-nya memang macet. */
    const old = q?.stale && Date.now() / 1000 - (x.health.sources[q.source]?.fetched_at || 0) > 1800, tint = ["BTC", "HYPE", "SOL", "IHSG"].includes(k);
    return "<div><span>" + esc(name) + "</span><b>" + v + '</b><em class="' + (old ? "warn" : tint ? sign(q?.change_pct) : "dim") + '">' + (old ? "data lama" : ok(q?.change_pct) ? pct(q.change_pct) : k === "FNG" && q ? (q.value <= 25 ? "Takut" : q.value >= 75 ? "Serakah" : "Sedang") : "&nbsp;") + "</em></div>";
  }).join(""));

  put("lead", '<div class="stance"><span class="tag ' + STANCE[s.key] + '">' + esc(s.label) + "</span><small>Skor makro " + (s.score > 0 ? "+" : "") + s.score + "</small></div><h1>" + esc(s.headline) + "</h1>" +
    "<p>" + s.against + " pendorong menekan dan " + s.support + " mendukung, dari " + s.available + " yang datanya terbaca. " + (h.lp.range ? "Buat LP: <b>" + esc(h.lp.range.toLowerCase()) + "</b>. " : "") +
    (h.session ? esc(h.session) + "." : "") + "</p>" + sinceLast(x) + (x.brief.synthesis ? "<p>" + esc(x.brief.synthesis) + "</p>" : "") +
    '<p><small>Data desk ' + esc(clock(d.as_of)) + ". Skor ini rangkuman arah, bukan sinyal beli yang sudah di-backtest.</small></p>");
  put("drivers", head("Neraca pendorong", "kiri menekan, kanan mendukung") + '<div class="rows">' + h.drivers.map((r) =>
    '<div class="driver"><div><b>' + esc(r.name) + "</b><small>" + esc(r.read) + "</small></div><strong>" + esc(r.value) + '</strong><div class="scale" role="img" aria-label="' +
    (r.dir == null ? "Belum ada data" : r.dir < 0 ? "Menekan" : r.dir > 0 ? "Mendukung" : "Netral") + '">' + (r.dir ? '<i class="' + (r.dir < 0 ? "neg" : "pos") + '"></i>' : "") + "</div></div>").join("") + "</div>");
  put("actions", head("Yang perlu lo cek", h.actions.length ? h.actions.length + " hal" : "") + (h.actions.length ? '<div class="rows">' + h.actions.map((a) => {
    const [label, tone] = SEV[a.severity] || SEV.info;
    return '<div class="act"><div><span class="tag ' + tone + '">' + label + "</span></div><div><h3>" + esc(a.title) + '</h3><p class="dim">' + esc(a.why) + "</p>" + (a.do ? '<p class="do">' + esc(a.do) + "</p>" : "") + (a.note ? "<p><small>" + esc(a.note) + "</small></p>" : "") + "</div>" +
      (GO[a.go] ? '<a class="btn" href="#' + a.go + '">' + GO[a.go] + "</a>" : "") + "</div>";
  }).join("") + "</div>" : none(h.ready ? "Nggak ada yang butuh perhatian sekarang." : "Menunggu data desk.")));
  put("holdings", head("Posisi dan zona", "titik = harga sekarang, blok biru = zona DCA, merah = batas risiko, hijau = reclaim") +
    (h.holdings.length ? '<div class="rows">' + h.holdings.map((r) => holdRow(r, false)).join("") + "</div>" : none("Menunggu data desk.")));
  put("reads", head("Analisa", "gabungan beberapa sinyal") + (h.reads.length ? '<div class="reads">' + h.reads.map((r) =>
    "<article><h3>" + esc(r.title) + "</h3><p>" + esc(r.text) + "</p><small>Dasar: " + esc(r.basis.join(", ")) + "</small></article>").join("") + "</div>" : none("Belum ada kombinasi sinyal yang menonjol.")));
  put("topnews", head("Berita buat lo") + '<div class="rows">' + (mine().slice(0, 5).map(story).join("") || none("Belum ada berita yang nyentuh posisi lo.")) + '</div><a class="link" href="#berita">Semua berita</a>');
  put("agenda", head("Agenda") + '<div class="rows">' + (h.agenda.map((e) => '<div class="kv" style="display:block"><b>' + esc(e.title) + "</b><br><small>" + esc(e.when) + ", dampak " + esc(e.impact.toLowerCase()) + ". Perkiraan " + esc(e.forecast || "–") + ", sebelumnya " + esc(e.previous || "–") + ".</small>" +
    (e.above ? "<details><summary>Skenario</summary><p>Di atas perkiraan: " + esc(e.above) + "</p><p>Di bawah: " + esc(e.below) + "</p></details>" : "") + "</div>").join("") +
    d.catalysts.map((c) => '<div class="kv" style="display:block"><b>' + esc(c.title) + "</b><br><small>" + esc(c.when) + (c.detail ? ". " + esc(c.detail) : "") + "</small></div>").join("") || none("Nggak ada event USD penting yang tersisa minggu ini.")) + '</div><a class="link" href="#tools">Tambah event</a>');

  /* Pasar */
  put("assets", head("Posisi dan zona") + (h.holdings.length ? '<div class="rows">' + h.holdings.map((r) => holdRow(r, true)).join("") + "</div>" : none("Menunggu data desk.")));
  const btc = h.holdings.find((r) => r.symbol === "BTC");
  put("btcchart", head("Bitcoin 90 hari", "blok biru = zona DCA") + '<span class="big">' + usd(x.tape.BTC?.value) + "</span>" + plot("btc", x.market.btc_90d, usd, { bands: btc?.zones || [], label: "Harga Bitcoin 90 hari" }));
  put("etf", head("Arus ETF BTC", "juta dolar per hari") + '<span class="big ' + sign(h.etf.total_5d) + '">' + (ok(h.etf.total_5d) ? (h.etf.total_5d > 0 ? "+" : "") + n(h.etf.total_5d, 0) : "–") + "</span> <small>5 hari terakhir" + (h.etf.streak >= 2 ? ", " + h.etf.streak + " hari " + (h.etf.direction === "inflow" ? "masuk" : "keluar") + " beruntun" : "") + "</small>" +
    plot("etf", h.etf.history, (v) => (v > 0 ? "+" : "") + n(v, 1), { bars: true, label: "Arus harian ETF BTC" }));
  const perp = (r) => [r.symbol, usd(r.mark), [pct(r.change_24h_pct), sign(r.change_24h_pct)], money(r.oi_usd), [pct(r.funding_apr_pct), r.funding_apr_pct > 25 ? "down" : r.funding_apr_pct < 0 ? "up" : ""]];
  const cols = ["Perp", "Harga", "24 jam", "OI", "Funding"], ps = x.derivatives.perps;
  put("perps", head("Hyperliquid", "funding disetahunkan") + (ps.length ? table(cols, ps.slice(0, 8).map(perp)) + (ps.length > 8 ? "<details><summary>" + (ps.length - 8) + " perp lagi</summary>" + table(cols, ps.slice(8).map(perp)) + "</details>" : "") : none("Datanya belum ada.")));
  const mac = { TNX: "Yield 10 tahun", TYX: "Yield 30 tahun", DXY: "Dolar (DXY)", VIX: "VIX", GOLD: "Emas", OIL: "Minyak WTI" };
  const dv = x.derivatives.dvol;
  put("macro", head("Makro dan volatilitas") + table(["Indikator", "Nilai", "Perubahan"], Object.entries(mac).filter(([k]) => x.macro[k]).map(([k, name]) => [name + (x.macro[k].stale ? " (data lama)" : ""), n(x.macro[k].value), pct(x.macro[k].change_pct)])
    .concat(["BTC", "ETH"].filter((k) => dv[k]).map((k) => ["Volatilitas opsi " + k, n(dv[k].value, 1), ok(dv[k].delta_7d) ? (dv[k].delta_7d > 0 ? "+" : "") + n(dv[k].delta_7d, 1) + " seminggu" : "–"]))));
  put("stable", head("Suplai stablecoin 180 hari") + '<span class="big">' + money(x.flows.stable_180d.at(-1)?.value) + '</span> <small class="' + sign(x.flows.stable_7d_pct) + '">' + pct(x.flows.stable_7d_pct, 2) + " seminggu</small>" + plot("stable", x.flows.stable_180d, money, { label: "Suplai stablecoin 180 hari" }));
  put("odds", head("Peluang Polymarket", "harga sempat disentuh") + (Object.entries(x.predictions.ladders).filter(([, r]) => r.length).map(([k, all], i) => {
    const px = x.market.coins.find((c) => c.symbol === k)?.price, t = all.filter((r) => r.direction === "touch"), exp = Math.min(...t.map((r) => r.expiry)), near = t.filter((r) => r.expiry === exp);
    const pick = ok(px) ? near.filter((r) => r.strike < px).slice(-3).concat(near.filter((r) => r.strike >= px).slice(0, 3)) : near.slice(0, 6);
    const title = k + " sampai " + esc(day(exp));
    return pick.length ? (i ? "<details><summary>" + title + "</summary>" : "<h3>" + title + "</h3>") + table(["Level", "Dari harga", "Peluang"], pick.map((r) => [usd(r.strike), ok(px) ? pct((r.strike / px - 1) * 100) : "–", n(r.probability_pct, 0) + "%"])) + (i ? "</details>" : "") : "";
  }).join("") || none("Belum ada event harga bulanan.")));
  const ih = d.ihsg.IHSG;
  put("ihsg", head("IHSG", "siap masuk lagi " + n(ih.score, 0) + "/5") + '<span class="big">' + n(ih.price, 0) + '</span> <small class="' + sign(ih.change_pct) + '">' + pct(ih.change_pct) + "</small>" + (h.ihsg.action ? "<p>" + esc(h.ihsg.action) + "</p>" : "") +
    '<div class="rows" style="margin-top:12px">' + h.ihsg.checks.map((c) => '<div class="check"><span class="' + (c.pass ? "up" : "down") + '"><b>' + (c.pass ? "Lolos" : "Belum") + "</b></span><div><b>" + esc(c.label) + "</b><br><small>" + esc(c.detail) + "</small></div></div>").join("") + "</div>" +
    "<details><summary>Saham pantauan</summary>" + table(["Saham", "Harga", "1 hari"], Object.values(d.ihsg).filter((r) => r.symbol !== "IHSG").map((r) => [r.symbol, n(r.price, 0), [pct(r.change_pct), sign(r.change_pct)]])) + "</details>");
  put("movers", head("Gerak terbesar 24 jam", "100 koin teratas") + (x.market.movers.length ? table(["Koin", "Harga", "24 jam"], x.market.movers.slice(0, 8).map((r) => [r.symbol, usd(r.price), [pct(r.change_24h_pct), sign(r.change_24h_pct)]])) : none("Datanya belum ada.")));

  /* LP */
  const lp = h.lp;
  put("lpcall", "<h1>" + esc(lp.range || "Menunggu bond regime") + "</h1>" + (lp.conflict ? '<p style="margin-top:10px;max-width:70ch">Dua sinyal beda arah. Volatilitas SOL lagi tenang (range sempit boleh), tapi bond regime stres. Yang dipakai adalah yang lebih aman.</p>' : lp.macro ? '<p style="margin-top:10px">Mengikuti bond regime: ' + esc(d.bond.regime) + ".</p>" : "") + '<a class="link" href="#tools">Uji range di Tools</a>');
  put("venues", head("Tempat simpan dana", "USDC " + (ok(h.usdc) ? "$" + h.usdc.toFixed(4) : "–")) + (h.venues.length ? '<div class="rows">' + h.venues.map((v) =>
    '<div class="act"><div><span class="tag ' + (!v.alarm ? "up" : v.severity === "CRITICAL" ? "down" : "warn") + '">' + (!v.alarm ? "Normal" : v.headline_only ? "Verifikasi" : v.severity === "CRITICAL" ? "Bahaya" : "Pantau") + "</span></div><div><h3>" + esc(v.name) + '</h3><p class="dim">TVL ' + money(v.tvl) + ", sehari " + pct(v.chg_1d) + ", seminggu " + pct(v.chg_7d) + (ok(v.apy) ? ", APY " + n(v.apy) + "%" : "") + "</p>" +
    (v.alarm ? "<p>" + esc(v.headline_only ? "Alarmnya cuma dari berita. Data dana dan peg belum ikut berubah." : v.action) + "</p>" + (v.headline_only ? "" : v.flags.map((f) => "<p>" + esc(f) + "</p>").join("")) + v.news.map((i) => link(i.url, i.title)).join("<br>") + "<p><small>Status mesin: " + esc(v.status) + "</small></p>" : "") +
    (v.market.length ? "<p class=\"dim\">Persen terpakai, likuiditas yang masih bisa ditarik, dan bunga per tahun:</p>" + table(["Aset", "Pakai", "Sisa", "Simpan", "Pinjam"], v.market.map((r) => [r.asset, n(r.utilization_pct, 1) + "%", money(r.available_usd), n(r.supply_apy) + "%", n(r.borrow_apy) + "%"])) : "") +
    (v.guide.length ? "<details><summary>Tanda bahaya yang dipantau</summary><ul>" + v.guide.map((g) => "<li>" + esc(g) + "</li>").join("") + "</ul></details>" : "") + "</div></div>").join("") + "</div>" : none("Menunggu data desk.")));
  put("chains", head("Perputaran per chain", "makin tinggi volume dibanding TVL, makin padat fee") + (lp.chains.length ? table(["Chain", "TVL", "Volume 24j", "Vol/TVL", "7 hari"], [...lp.chains].sort((a, b) => b.vol_tvl - a.vol_tvl).map((c) => [c.short, money(c.tvl), money(c.vol_24h), n(c.vol_tvl) + "×", [pct(c.vol_chg_7d, 0), sign(c.vol_chg_7d)]])) : none("Datanya belum ada.")));
  const e = lp.expectancy, f = d.farmer;
  put("lpterm", head("Hasil LP lo", "30 hari") + (lp.connected ? '<div class="rows">' + kv("PnL jurnal", usd(lp.pnl_30d) + (lp.trades_30d ? " dari " + lp.trades_30d + " trade" : ""), sign(lp.pnl_30d)) + kv("Bersih setelah biaya infra", usd(lp.net_alpha), sign(lp.net_alpha)) + kv("Win rate", ok(lp.win_rate) ? n(lp.win_rate, 1) + "%" : "–") +
    (e ? kv("Rata-rata per trade", usd(e.expectancy_usd), sign(e.expectancy_usd)) + kv("Rasio untung/rugi", n(e.payoff_ratio) + "×") + kv("Rugi terburuk", n(e.worst_loss_pct, 1) + "%, butuh +" + n(e.recovery_needed_pct, 1) + "% buat balik") : "") + "</div>" + (e?.investor_a_trap ? '<p class="down"><b>Sering menang, tapi rugi besarnya makan semua profit.</b></p>' : "") : none("LP Terminal belum terbaca dari sini.")) +
    (lp.ips ? kv("Porsi LP dari net worth", n(lp.ips.lp_pct, 1) + "% (batas 10%)", lp.ips.over ? "down" : "") : "") +
    (f.available ? kv("1-Bin Farmer", n(f.active, 0) + " jalan dari " + n(f.tasks, 0) + " task", f.requires_attention ? "warn" : "") : "") +
    Object.entries(d.lp.pulse).filter(([, v]) => ok(v)).map(([k, v]) => kv("LP aktif " + ({ rh: "RH Chain", elysium: "Elysium", solana: "Solana" }[k] || k), n(v, 0))).join("") + '<a class="link" href="/lp-pulse">Buka LP Pulse</a>');
  put("pools", head("Pool Solana lolos saringan", ok(lp.pick_count) ? lp.pick_count + " pilihan" : "") + (lp.pools.length ? table(["Pool", "TVL", "Volume 24j", "Fee/TVL 24j", "Umur"], lp.pools.map((p) => [{ html: link(p.meteora_url, p.name) }, money(p.tvl), money(p.vol_24h), n(p.fee_tvl_24h_pct, 1) + "%", ok(p.age_hours) ? (p.age_hours < 48 ? n(p.age_hours, 0) + " jam" : n(p.age_hours / 24, 0) + " hari") : "–"])) + '<p><small>Fee tinggi di pool kecil biasanya datang bareng risiko harga ambruk. Cek token-nya dulu.</small></p>' : none("Datanya belum ada.")));
  const hk = x.flows.hacks;
  put("hacks", head("Insiden keamanan", "120 hari, terbesar dulu") + (hk.length ? table(["Protokol", "Tanggal", "Rugi"], [...hk].sort((a, b) => (b.amount_usd || 0) - (a.amount_usd || 0)).slice(0, 6).map((r) => [r.name, day(r.ts), money(r.amount_usd)])) : none("Nggak ada catatan.")));
  put("fees", head("Penghasil fee terbesar", "24 jam") + (x.flows.fees.length ? table(["Protokol", "Fee", "7 hari"], x.flows.fees.slice(0, 6).map((r) => [r.name, money(r.fees_24h), [pct(r.change_7d_pct), sign(r.change_7d_pct)]])) : none("Datanya belum ada.")));

  put("predictions", head("Event Polymarket teramai") + '<div class="rows">' + (x.predictions.events.map((r) => "<div>" + link(r.url, r.title) + "<br><small>Volume 24 jam " + money(r.volume_24h) + "</small></div>").join("") || none("Datanya belum ada.")) + "</div>");

  /* Sistem */
  const ST = { ok: ["Aman", "up"], warn: ["Perhatian", "warn"], fail: ["Gagal", "down"], off: ["Mati", "dim"] };
  put("checks", head("Kualitas data") + '<div class="rows">' + h.checks.map((c) => '<div class="check"><b class="' + ST[c.status][1] + '">' + ST[c.status][0] + "</b><div><b>" + esc(c.name) + "</b><br><small>" + esc(c.detail) + (c.fix ? "<br>" + esc(c.fix) : "") + "</small></div></div>").join("") + "</div>");
  put("sources", "<details><summary>Rincian " + x.health.total + " feed</summary>" + table(["Feed", "Status", "Umur"], Object.entries(x.health.sources).map(([k, v]) => [k, [v.status === "live" ? "live" : (v.status === "stale" ? "lama" : "mati") + (v.error ? " (" + v.error + ")" : ""), v.status === "live" ? "up" : "warn"], v.age_s == null ? "–" : Math.floor(v.age_s / 60) + " menit"])) + "</details>");
  put("catlist", d.catalysts.map((c) => '<div class="svc"><span><b>' + esc(c.title) + "</b><br><small>" + esc(c.when) + "</small></span>" + (c.id != null ? '<button type="button" data-del="' + esc(c.id) + '" aria-label="Hapus ' + esc(c.title) + '">Hapus</button>' : "") + "</div>").join(""));
  news(); calc();
  if (h.ready && !render.saved && (!seen || Date.now() - seen.t >= 36e5)) {
    render.saved = true;
    store.set("wire-seen", { t: Date.now(), stance: s.label, v: Object.fromEntries(Object.entries(x.tape).map(([k, q]) => [k, q?.value])) });
  }
}

/* ---------- Berita ---------- */
function news() {
  const term = $("search").value.trim().toLowerCase();
  const rows = (data?.news || []).filter((r) =>
    (filter === "ALL" || (filter === "MINE" && r.mine?.length) || filter === r.category ||
      (filter === "CRYPTO" && (["INSTITUSI", "DEFI"].includes(r.category) || r.assets.some((a) => !["IHSG", "^TNX"].includes(a))))) &&
    [r.title, ...r.assets, ...r.sources, ...(r.mine || [])].join(" ").toLowerCase().includes(term));
  $("count").textContent = rows.length + " judul";
  document.querySelectorAll("[data-filter]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.filter === filter));
  put("news", rows.slice(0, limit).map(story).join("") || none("Nggak ada judul yang cocok."));
  $("more").hidden = rows.length <= limit;
}
$("filters").onclick = (e) => { if (e.target.dataset.filter) { filter = e.target.dataset.filter; limit = 15; news(); } };
$("search").oninput = () => { limit = 15; news(); };
$("more").onclick = () => { limit += 15; news(); };

/* ---------- Tools ---------- */
const FORMS = ["t-dca", "t-range", "t-size", "t-stress"];
const saved = store.get("wire-tools", {});
const stressKeys = [...$("t-stress").elements].map((e) => e.name).filter((k) => k.startsWith("st"));
for (const id of FORMS) for (const el of $(id).elements) {
  if (!el.name) continue;
  const v = el.name.startsWith("st") && id === "t-stress" ? store.get("desk_stress_v3", {})[el.name] || "" : saved[id + "." + el.name];
  if (v != null && v !== "") el.value = v;
  if (el.dataset.def && el.type === "number") el.placeholder = el.dataset.def;
}
/* Kolom kosong berarti pakai angka live yang kelihatan sebagai placeholder. */
const live = (f, name, v) => { const el = f.elements[name]; el.dataset.def = ok(v) ? v : ""; el.placeholder = ok(v) ? String(+v.toPrecision(7)) : "isi manual"; };
const val = (f, name) => { const el = f.elements[name], v = el.value !== "" ? el.value : el.dataset.def; return v == null || v === "" ? NaN : Number(v); };
const out = (f, html) => { const o = f.querySelector(".out"); if (o.innerHTML !== html) o.innerHTML = html; };
const held = (sym) => data?.hub.holdings.find((h) => h.symbol === sym);

/* Peluang gerak Brown tanpa arah tetap di antara dua batas selama t (deret eigen). */
function stay(lo, hi, sigma, days) {
  const a = -Math.log(1 - lo), L = a + Math.log(1 + hi), v = sigma * sigma * (days / 365);
  let p = 0;
  for (let k = 1; k < 400; k += 2) p += (4 / (k * Math.PI)) * Math.sin((k * Math.PI * a) / L) * Math.exp((-k * k * Math.PI * Math.PI * v) / (2 * L * L));
  return Math.min(1, Math.max(0, p));
}
/* Nilai posisi CLMM saat harga di batas, relatif ke setoran awal dan ke sekadar pegang aset. */
function edge(lo, hi, at) {
  const sa = Math.sqrt(1 - lo), sb = Math.sqrt(1 + hi), x0 = 1 - 1 / sb, y0 = 1 - sa, p = at === "lo" ? 1 - lo : 1 + hi;
  const value = at === "lo" ? p * (1 / sa - 1 / sb) : sb - sa;
  return { pnl: value / (x0 + y0) - 1, il: value / (x0 * p + y0) - 1 };
}
function calcDca() {
  const f = $("t-dca"), sym = f.elements.asset.value, h = held(sym);
  if (!h) return out(f, none("Menunggu data desk."));
  const mult = h.invalidated ? 0 : h.mult, base = data.hub.base_idr?.[sym];
  live(f, "fund", ok(base) && ok(mult) ? base * mult : NaN); live(f, "now", ok(h.market_pct) ? h.market_pct : 50); live(f, "fx", data.tape.USDIDR?.value);
  const fund = val(f, "fund"), fx = val(f, "fx"), now = Math.min(100, Math.max(0, val(f, "now")));
  if (mult === 0 && f.elements.fund.value === "") return out(f, '<span class="big down">Tranche 0</span>' + none("Aturan v2 lagi nggak kasih jatah beli buat " + sym + "."));
  if (!(fund > 0) || !(fx > 0)) return out(f, none("Isi dana dan kurs dulu."));
  const orders = [["Sekarang", h.price, now]], rest = (100 - now) / Math.max(1, h.zones.length);
  h.zones.forEach((z) => orders.push(["Limit Zona " + z.n, Math.min(h.price, (z.low + z.high) / 2), rest]));
  const rows = orders.filter((o) => o[2] > 0).map(([name, px, share]) => ({ name, px, idr: (fund * share) / 100, qty: (fund * share) / 100 / fx / px }));
  const q = rows.reduce((a, r) => a + r.qty, 0), cost = fund / fx, avg = cost / q;
  let more = "";
  const oq = val(f, "qty"), oa = val(f, "avg");
  if (oq > 0 && oa > 0) { const na = (oq * oa + cost) / (oq + q); more = "<p>Rata-rata lo dari " + usd(oa) + " jadi <b>" + usd(na) + "</b>" + (na > h.price ? ", butuh naik " + n((na / h.price - 1) * 100, 1) + "% buat balik modal." : ", sudah di bawah harga sekarang.") + "</p>"; }
  out(f, '<span class="big">' + n(q, 5) + " " + sym + "</span><small>Rata-rata " + usd(avg) + " kalau semua order kena" + (ok(mult) ? ". Pengali v2: " + n(mult) + "×" : "") + "</small>" + table(["Order", "Harga", "Dana"], rows.map((r) => [r.name, usd(r.px), rp(r.idr)])) + more);
}
function calcRange() {
  const f = $("t-range"), h = held(f.elements.asset.value);
  live(f, "vol", h?.vol_20d);
  const lo = val(f, "lo") / 100, hi = val(f, "hi") / 100, days = val(f, "days"), vol = val(f, "vol") / 100, fee = val(f, "fee") / 100;
  if (!(lo > 0 && lo < 1 && hi > 0 && days > 0 && vol > 0 && fee >= 0)) return out(f, none("Lengkapi isian. Batas bawah harus di bawah 100%."));
  const p = stay(lo, hi, vol, days), a = edge(lo, hi, "lo"), b = edge(lo, hi, "hi");
  let x = 0.005, y = 0.97; for (let i = 0; i < 40; i++) { const m = (x + y) / 2; stay(m, 1 / (1 - m) - 1, vol, days) >= 0.7 ? (y = m) : (x = m); }
  const w = (x + y) / 2, cover = fee > 0 ? -a.pnl / fee : Infinity;
  out(f, '<span class="big ' + (p >= 0.7 ? "up" : p >= 0.4 ? "warn" : "down") + '">' + n(p * 100, 0) + "% bertahan</span><small>peluang harga nggak keluar range selama " + n(days, 1) + " hari</small>" +
    table(["Kalau tembus", "Nilai posisi", "Dibanding pegang aset"], [["Batas bawah", [pct(a.pnl * 100), sign(a.pnl)], [pct(a.il * 100), sign(a.il)]], ["Batas atas", [pct(b.pnl * 100), sign(b.pnl)], [pct(b.il * 100), sign(b.il)]]]) +
    "<p>Fee nutup rugi batas bawah setelah <b>" + (ok(cover) ? n(cover, 0) + " hari" : "–") + "</b>" + (cover > days ? ", lebih lama dari rencana posisi." : ".") + " Buat peluang bertahan 70%, range-nya sekitar <b>-" + n(w * 100, 0) + "% sampai +" + n((1 / (1 - w) - 1) * 100, 0) + "%</b>.</p>" +
    (data.hub.lp.macro?.startsWith("WIDEN") ? '<p class="warn"><b>Bond regime lagi stres, pilih yang lebih lebar.</b></p>' : "") + "<p><small>Anggapan: harga bergerak acak tanpa arah dengan volatilitas tetap, belum termasuk fee yang masuk. Pergerakan ekstrem lebih sering terjadi di pasar asli.</small></p>");
}
function calcSize() {
  const f = $("t-size"), h = held(f.elements.asset.value);
  live(f, "entry", h?.price); live(f, "stop", h?.risk); live(f, "target", h?.reclaim);
  const cap = val(f, "cap"), risk = val(f, "risk") / 100, en = val(f, "entry"), st = val(f, "stop"), tg = val(f, "target");
  if (!(cap > 0 && risk > 0 && en > 0 && st > 0) || en === st) return out(f, none("Isi modal, risiko, entry, dan stop."));
  if (st > en) return out(f, none("Stop harus di bawah entry. Kalkulator ini buat posisi beli."));
  const dist = (en - st) / en, size = (cap * risk) / dist, used = Math.min(size, cap), loss = used * dist, rr = tg > en ? (tg - en) / (en - st) : NaN, dd = 1 - Math.pow(1 - loss / cap, 5);
  out(f, '<span class="big">' + usd(used) + "</span><small>" + n(used / en, 5) + " " + esc(f.elements.asset.value) + ", " + n((used / cap) * 100, 0) + "% modal</small>" + '<div class="rows" style="margin-top:10px">' + kv("Rugi kalau kena stop", usd(-loss) + " (stop " + n(dist * 100, 1) + "% di bawah)") +
    kv("Untung per risiko", ok(rr) ? n(rr, 1) + "×" : "–", rr >= 2 ? "up" : rr < 1.5 ? "warn" : "") + kv("Win rate minimal biar impas", ok(rr) ? n(100 / (1 + rr), 0) + "%" : "–") + kv("Lima kali rugi beruntun", "-" + n(dd * 100, 1) + "%, butuh +" + n((dd / (1 - dd)) * 100, 1) + "%") + "</div>" +
    (size > cap ? "<p>Hitungan risiko minta " + usd(size) + ", tapi dibatasi sebesar modal lo.</p>" : "") + (ok(rr) && rr < 1.5 ? '<p class="warn"><b>Target kurang jauh dibanding stop. Tunggu entry lebih rendah.</b></p>' : ""));
}
function calcStress() {
  const f = $("t-stress"), b = data?.hub.betas || {}, v = Object.fromEntries(stressKeys.map((k) => [k, Math.max(0, Number(f.elements[k].value) || 0)])), drop = Number(f.elements.shock.value) / 100;
  $("shock").textContent = drop * 100 + "%";
  const be = { E: b.ETH ?? 1.15, H: b.HYPE ?? 1.1, S: b.SOL ?? 1.35, N: b.NVDA ?? 0.65, I: b.IHSG ?? 0.35 };
  const parts = [["Spot BTC", v.stBtc, 1], ["Spot HYPE", v.stHype, be.H], ["Spot SOL", v.stSol, be.S], ["NVDA", v.stNvda, be.N], ["Saham IDX", v.stIhsg, be.I], ["LP stablecoin", v.stLpStable, 0.45], ["LP ETH", v.stLpEth, be.E + 0.35], ["LP HYPE", v.stLpHype, be.H + 0.35], ["LP SOL", v.stLpSol, be.S + 0.4]].filter((r) => r[1] > 0);
  const total = parts.reduce((a, r) => a + r[1], 0);
  if (!total) return out(f, none("Isi nilai posisi lo buat lihat dampaknya."));
  const hit = parts.map(([k, x, beta]) => [k, Math.min(x, x * drop * beta)]).sort((a, c) => c[1] - a[1]), loss = hit.reduce((a, r) => a + r[1], 0), eff = parts.reduce((a, r) => a + r[1] * r[2], 0) / total;
  out(f, '<span class="big down">' + usd(-loss) + "</span><small>" + pct((-loss / total) * 100) + " dari " + usd(total) + ", beta gabungan " + n(eff) + "×</small>" + table(["Paling kena", "Rugi", "Porsi rugi"], hit.slice(0, 4).map(([k, l]) => [k, usd(-l), n((l / loss) * 100, 0) + "%"])) +
    "<p>" + (eff >= 1.2 ? "<b>LP dan spot jatuh bareng.</b> Geser sebagian LP ke pasangan stablecoin." : eff >= 1.05 ? "Sedikit lebih sensitif dari BTC. Jaga range lebar menjelang FOMC atau CPI." : "Risikonya nggak lebih berat dari pegang BTC saja.") + " Butuh naik " + n((loss / (total - loss)) * 100, 0) + "% buat balik.</p>");
}
function calc() { if (!data) return; calcDca(); calcRange(); calcSize(); calcStress(); }
for (const id of FORMS) {
  $(id).onsubmit = (e) => e.preventDefault();
  $(id).oninput = (e) => {
    const f = $(id);
    if (e.target.name === "asset") for (const el of f.elements) if (["fund", "now", "qty", "avg", "vol", "entry", "stop", "target"].includes(el.name)) el.value = "";
    if (id === "t-stress") store.set("desk_stress_v3", Object.fromEntries(stressKeys.map((k) => [k, Number(f.elements[k].value) || 0])));
    const all = store.get("wire-tools", {});
    for (const el of f.elements) if (el.name && !el.name.startsWith("st") || el.name === "stop") all[id + "." + el.name] = el.value;
    store.set("wire-tools", all); calc();
  };
}
async function catalysts(path, opts) {
  const r = await fetch("/api/catalysts" + path, opts);
  if (!r.ok) throw Error();
  await fetch("/api/briefing", { cache: "no-store" });
  await load(); setTimeout(load, 1200);
}
$("t-cat").onsubmit = async (e) => {
  e.preventDefault(); const f = e.target;
  try {
    await catalysts("", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ when_label: f.elements.when.value, title: f.elements.title.value, detail: f.elements.detail.value }) });
    f.reset(); toast("Event tersimpan");
  } catch { toast("Event gagal disimpan. Coba lagi."); }
};

/* ---------- Perintah ---------- */
const plain = (x, full) => {
  const h = x.hub, s = h.stance, L = ["# The Wire, " + clock(x.generated_at), "", s.label + " (skor makro " + s.score + "). " + s.headline, "", "## Perlu dicek", ...h.actions.map((a) => "- [" + a.severity + "] " + a.title + ". " + a.why + (a.do ? " " + a.do : "")), "", "## Posisi", ...h.holdings.map((r) => "- " + r.symbol + " " + usd(r.price) + " (" + pct(r.change_24h) + " 24 jam), " + r.where + (r.mult == null ? "" : ", " + multText(r)))];
  if (full) L.push("", "## Pendorong", ...h.drivers.map((r) => "- " + r.name + ": " + (r.value ?? "–") + ", " + r.read), "", "## Analisa", ...h.reads.map((r) => "- " + r.title + ". " + r.text), "", "## LP", "- " + (h.lp.range || "–"), ...h.venues.map((v) => "- " + v.name + ": " + v.status + (v.headline_only ? " (cuma dari headline)" : "")), "", "## Berita", ...mine().slice(0, 8).map((r) => "- " + r.title + " (" + r.sources.join(", ") + ")"), "", "## Kualitas data", ...h.checks.map((c) => "- " + c.name + ": " + c.status + ". " + c.detail));
  return L.join("\n");
};
async function copy(text) {
  try { await navigator.clipboard.writeText(text); } catch {
    /* http lewat Tailscale bukan secure context, jadi clipboard API nggak ada. */
    const t = document.createElement("textarea"); t.value = text; t.style.cssText = "position:fixed;top:0;opacity:0"; document.body.append(t); t.select();
    const done = document.execCommand("copy"); t.remove(); if (!done) return toast("Browser menolak akses clipboard");
  }
  toast("Tersalin");
}
function theme(dark, keep) { document.documentElement.classList.toggle("dark", dark); if (keep) try { localStorage.setItem("wire-theme", dark ? "dark" : "light"); } catch {} }
let savedTheme; try { savedTheme = localStorage.getItem("wire-theme"); } catch {}
theme(savedTheme ? savedTheme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches);
const run = {
  theme: () => theme(!document.documentElement.classList.contains("dark"), true),
  context: () => data && copy(plain(data, true)),
  digest: () => data && copy(plain(data, false)),
  refresh: () => load(true),
  async telegram() {
    if (!data?.hub.tg) return toast("Telegram belum disetel. Isi dulu di Pengaturan.");
    try { const r = await (await fetch("/api/alerts/test", { method: "POST" })).json(); toast(r.ok ? "Terkirim ke Telegram" : "Gagal: " + (r.detail || "tanpa keterangan")); } catch { toast("Gagal menghubungi server"); }
  },
  async resync() {
    const b = document.querySelector('[data-do="resync"]'); if (b.disabled) return;
    b.disabled = true; b.textContent = "Menyinkronkan…"; toast("Sinkron jalan, sekitar satu menit");
    try { if (!(await fetch("/api/refresh", { method: "POST" })).ok) throw Error(); await load(true); toast("Desk sudah diperbarui"); } catch { toast("Sinkron gagal. Data lama tetap dipakai."); }
    b.disabled = false; b.textContent = "Sinkron ulang desk";
  },
};
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-do],[data-del]"); if (!b) return;
  if (b.dataset.do) return run[b.dataset.do]?.();
  b.disabled = true;
  try { await catalysts("/" + b.dataset.del, { method: "DELETE" }); toast("Event dihapus"); } catch { b.disabled = false; toast("Event gagal dihapus"); }
});
const jump = (tab, id) => () => { location.hash = tab; if (id) setTimeout(() => $(id).scrollIntoView({ block: "start" }), 30); };
const COMMANDS = [
  ...[...document.querySelectorAll("[data-tab]")].map((a, i) => [a.textContent, String(i + 1), jump(a.dataset.tab)]),
  ["Hitung tranche DCA", "tool", jump("tools", "t-dca")], ["Uji range LP", "tool", jump("tools", "t-range")], ["Hitung ukuran posisi", "tool", jump("tools", "t-size")], ["Stress test portofolio", "tool", jump("tools", "t-stress")], ["Tambah event agenda", "tool", jump("tools", "t-cat")],
  ["Salin konteks buat agent", "aksi", run.context], ["Salin ringkasan pendek", "aksi", run.digest], ["Refresh feed", "aksi", run.refresh], ["Sinkron ulang desk", "aksi", run.resync], ["Kirim ringkasan ke Telegram", "aksi", run.telegram], ["Ganti tema", "aksi", run.theme],
  ["Pengaturan", "buka", () => (location.href = "/desk#settings")], ["Desk lengkap", "buka", () => (location.href = "/desk")], ["Chart workstation", "buka", () => (location.href = "/dashboard")], ["LP Pulse", "buka", () => (location.href = "/lp-pulse")],
];
let picked = 0, hits = [];
function commands() {
  const t = $("q").value.trim().toLowerCase(); hits = COMMANDS.filter((c) => c[0].toLowerCase().includes(t)); picked = Math.max(0, Math.min(picked, hits.length - 1));
  $("cmds").innerHTML = hits.map((c, i) => '<button type="button" data-i="' + i + '" class="' + (i === picked ? "on" : "") + '"><span>' + esc(c[0]) + "</span><small>" + esc(c[1]) + "</small></button>").join("") || none("Nggak ketemu.");
  $("cmds").children[picked]?.scrollIntoView?.({ block: "nearest" });
}
const choose = (i) => { const c = hits[i]; if (c) { $("palette").close(); c[2](); } };
const openPalette = () => { $("q").value = ""; picked = 0; $("palette").showModal(); commands(); };
$("find").onclick = openPalette;
$("q").oninput = () => { picked = 0; commands(); };
$("palette").onclick = (e) => { const b = e.target.closest("[data-i]"); if (b) choose(+b.dataset.i); else if (e.target === $("palette")) $("palette").close(); };
$("palette").onkeydown = (e) => {
  if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); picked = (picked + (e.key === "ArrowDown" ? 1 : hits.length - 1)) % (hits.length || 1); commands(); }
  else if (e.key === "Enter" && e.target === $("q")) { e.preventDefault(); choose(picked); }
};
document.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); if (!$("palette").open) openPalette(); return; }
  if (e.metaKey || e.ctrlKey || e.altKey || $("palette").open || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
  if (e.key === "/") { e.preventDefault(); openPalette(); }
  const tab = document.querySelectorAll("[data-tab]")[+e.key - 1]; if (tab && /^[1-6]$/.test(e.key)) location.hash = tab.dataset.tab;
});

/* ---------- Navigasi & sistem ---------- */
async function system() {
  try {
    services = (await (await fetch("/api/wire/services", { cache: "no-store" })).json()).services;
    put("services", services.map((s) => '<div class="svc"><span><b>' + esc(s.name) + "</b><br><small>" + esc(s.role) + ", port " + s.port + "</small></span>" + (s.up ? '<a class="btn" target="_blank" rel="noopener" href="http://' + esc(location.hostname) + ":" + s.port + '">Buka</a>' : '<span class="dim">Nggak menjawab</span>') + "</div>").join(""));
  } catch { put("services", none("Status aplikasi gagal dibaca.")); }
  try {
    const a = await (await fetch("/api/widget/agy", { cache: "no-store" })).json();
    put("agy", a.available ? '<div class="rows">' + kv("Update terakhir", ok(a.age_min) ? a.age_min + " menit lalu" : "–") + kv("Sesi jalan", n(a.counts?.running, 0)) + kv("Butuh perhatian", n(a.counts?.needsAttention, 0), a.counts?.needsAttention ? "warn" : "") + (a.tasks ? kv("Task terbuka", n(a.tasks.open, 0)) : "") + (a.health?.banner ? kv("Kondisi", a.health.banner) : "") + "</div>" : none("Belum ada data dari agy-office di mesin ini."));
  } catch { put("agy", none("Status agent gagal dibaca.")); }
}
function route() {
  const tabs = [...document.querySelectorAll("[data-tab]")], want = location.hash.slice(1), cur = tabs.some((t) => t.dataset.tab === want) ? want : "ringkas";
  tabs.forEach((t) => { const on = t.dataset.tab === cur; $("v-" + t.dataset.tab).hidden = !on; on ? t.setAttribute("aria-current", "page") : t.removeAttribute("aria-current"); });
  $("tape").hidden = !["ringkas", "pasar"].includes(cur);
  window.scrollTo(0, 0);
  if (cur === "sistem") system();
}
addEventListener("hashchange", route); route();

let timer, seq = 0;
async function load(force = false) {
  const ticket = ++seq; clearTimeout(timer); let delay = 30000;
  try {
    if (force === true) { $("refresh").textContent = "Menarik…"; if (!(await fetch("/api/wire/refresh", { method: "POST" })).ok) throw Error(); }
    const r = await fetch("/api/wire", { cache: "no-store" }); if (!r.ok) throw Error();
    const x = await r.json(); if (ticket !== seq) return;
    render(x); if (x.refreshing || !x.hub.ready) delay = 2500;
  } catch (e) {
    if (ticket === seq) { $("refresh").textContent = "Refresh"; $("notice").textContent = "Server nggak menjawab. Yang tampil adalah data terakhir."; }
  } finally { if (ticket === seq) timer = setTimeout(load, document.hidden ? 300000 : delay); }
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) load(); });
$("refresh").onclick = () => load(true);
load();
</script></body></html>"""
