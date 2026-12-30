"""Bagian The Wire yang ditanam di halaman utama (briefing_ui.py): chart, analisa, berita, tools, sistem.

Desk lama tetap jadi fondasi tampilan. Modul ini menambah kartu dengan token dan komponen yang sama
(.card, .badge, table.ed, .btn), dilengkapi skeleton loading, error banner + retry, aksesibilitas
focus/reduced-motion, serta copywriting terpadu. Data dari /api/wire; semua nilai remote masuk lewat
esc() atau link().
"""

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

TABS = (
    ("hari-ini", "Hari Ini"),
    ("terminal", "Terminal"),
    ("aset", "Aset"),
    ("ihsg", "IHSG"),
    ("makro", "Makro & ETF"),
    ("lp", "LP"),
    ("berita", "Berita"),
    ("tools", "Tools"),
    ("sistem", "Sistem"),
)

TAB_LINKS = "".join(
    f'<a class="nav-chip" href="#{k}" data-tab="{k}">{label.replace("&", "&amp;")}</a>' for k, label in TABS
)

HUB_CSS = r"""
/* --- Tab & mode tampilan --- */
.tab { display: flex; flex-direction: column; gap: 16px; scroll-margin-top: 62px; }
html[data-view="tabs"] .tab:not(.on) { display: none; }
html[data-view="card"] .tab:not(.in-card), html[data-view="card"] .hub, html[data-static] .hub { display: none !important; }
.nav-bar { position: sticky; top: 0; z-index: 40; background: var(--bg); border-bottom: 1px solid transparent; transition: border-color 150ms cubic-bezier(0.23, 1, 0.32, 1); }
.nav-bar.stuck { border-bottom-color: var(--border-strong); }
.nav-chip { transition: background-color 150ms cubic-bezier(0.23, 1, 0.32, 1), border-color 150ms cubic-bezier(0.23, 1, 0.32, 1), color 150ms cubic-bezier(0.23, 1, 0.32, 1); }
.nav-chip[aria-current="page"] { background: var(--ink); color: var(--surface); border-color: var(--ink); }
.wm { font-family: "Iowan Old Style", "Palatino Linotype", Georgia, serif; font-size: 23px; font-weight: 700; letter-spacing: -.025em; }
.wm i { color: var(--red); }
.grid-2 { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: 16px; align-items: stretch; }
.grid-2.even { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.stack { display: flex; flex-direction: column; gap: 16px; min-width: 0; }
html[data-view="card"] #execGrid, html[data-static] #execGrid { grid-template-columns: minmax(0, 1fr); }
html[data-static] #btnViewTabs, html[data-static] [data-tab="berita"], html[data-static] [data-tab="sistem"] { display: none; }
#t-sistem .grid-2, #t-berita .grid-2 { align-items: start; }
@media (max-width: 920px) { .grid-2, .grid-2.even { grid-template-columns: minmax(0, 1fr); } }
.card-meta .badge { white-space: normal; }
.etf-cell::after { right: 0 !important; }
.conclusion-box:empty { display: none; }
.more { display: inline-flex; align-items: center; min-height: 34px; font-size: 13px; font-weight: 650; color: var(--blue); text-decoration: none; }
.more:hover { text-decoration: underline; text-underline-offset: 2px; }
.up { color: var(--green); } .down { color: var(--red); } .warn { color: var(--amber); }
.note { font-size: 13px; color: var(--ink-3); margin: 10px 0 0; text-wrap: pretty; }
#notice:not(:empty) { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding: 10px 14px; border-radius: 12px; border: 1px solid var(--border); background: var(--blue-bg); color: var(--blue); font-size: 13.5px; font-weight: 600; }
#notice.is-error:not(:empty) { border-color: var(--red); background: var(--red-bg); color: var(--red); }
#notice button { min-height: 38px; padding: 0 12px; font-size: 12.5px; }

.top-right { flex: 1 1 auto; } .top-right #btnLpPulse { margin-left: auto; }
input[type="range"] { accent-color: var(--rule); } input[type="checkbox"] { accent-color: var(--green); }
.hub button:active, .nav-chip:active { transform: scale(0.98); }
.nav-chip:focus-visible, .hub button:focus-visible, .mini:focus-visible, .inp:focus-visible, .fields input:focus-visible, .fields select:focus-visible, details.fold > summary:focus-visible, #cmds button:focus-visible { outline: 2px solid var(--green); outline-offset: 2px; }

/* --- Chart --- */
.ch { position: relative; }
.ch-plot { position: absolute; inset: 0 58px 0 0; touch-action: pan-y; cursor: crosshair; }
.ch.bare .ch-plot { right: 0; }
.ch svg { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
.ch-dot { position: absolute; width: 9px; height: 9px; border-radius: 50%; background: var(--rule); border: 2px solid var(--surface); box-sizing: content-box; margin: -6.5px; pointer-events: none; }
.ch-y { position: absolute; right: 0; width: 48px; font: 600 11.5px/14px var(--mono); font-variant-numeric: tabular-nums; margin-top: -7px; color: var(--ink-3); white-space: nowrap; letter-spacing: -.03em; }
.ch-y.now { color: var(--ink); font-weight: 800; }
.ch-y.z1 { color: var(--green); } .ch-y.z2 { color: var(--blue); } .ch-y.rk { color: var(--red); } .ch-y.ma { color: var(--amber); }
.ch-x { display: flex; justify-content: space-between; margin-right: 58px; font: 12px var(--mono); color: var(--ink-3); padding-top: 4px; }
.ch-cur { position: absolute; top: 0; bottom: 0; width: 1px; background: var(--ink-3); pointer-events: none; }
.ch-tip { position: absolute; top: -8px; z-index: 3; background: var(--ink); color: var(--surface); font: 600 12px/1 var(--mono); font-variant-numeric: tabular-nums; padding: 6px 8px; border-radius: 7px; white-space: nowrap; pointer-events: none; }

/* --- Pita harga --- */
.tape { display: grid; grid-template-columns: repeat(8, minmax(0, 1fr)); background: var(--surface); border: 1px solid var(--border); border-radius: 16px; box-shadow: var(--shadow); overflow: hidden; }
.tape > div { padding: 12px 13px 10px; border-left: 1px solid var(--border); min-width: 0; }
.tape > div:first-child { border-left: 0; }
.tape span { display: block; font-size: 12px; font-weight: 650; color: var(--ink-3); white-space: nowrap; }
.tape b { display: block; font: 780 16px/1.35 var(--mono); font-variant-numeric: tabular-nums; letter-spacing: -.03em; white-space: nowrap; }
.tape em { font: 650 12px var(--mono); font-variant-numeric: tabular-nums; font-style: normal; color: var(--ink-3); }
.tape em.up { color: var(--green); } .tape em.down { color: var(--red); }
.tape .ch { margin-top: 6px; pointer-events: none; } .tape .ch-dot { display: none; }
@media (max-width: 1080px) { .tape { grid-template-columns: repeat(4, minmax(0, 1fr)); } .tape > div:nth-child(4n+1) { border-left: 0; } .tape > div:nth-child(n+5) { border-top: 1px solid var(--border); } }
@media (max-width: 600px) { .tape { grid-template-columns: repeat(2, minmax(0, 1fr)); } .tape > div:nth-child(odd) { border-left: 0; } .tape > div:nth-child(n+3) { border-top: 1px solid var(--border); } }

.exec-card .pills-row { margin: 13px 0 0; }

/* --- Yang perlu dicek --- */
.acts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 11px; }
@media (max-width: 920px) { .acts { grid-template-columns: minmax(0, 1fr); } }
.act { background: var(--surface-alt); border: 1px solid var(--border); border-left: 4px solid var(--blue); border-radius: 13px; padding: 13px 15px; display: flex; flex-direction: column; gap: 5px; }
.act.warning { border-left-color: var(--pill-amber-bar); } .act.critical { border-left-color: var(--red); background: var(--red-bg); }
.act h3 { margin: 0; font-size: 15px; font-weight: 720; line-height: 1.32; text-wrap: balance; }
.act p { margin: 0; font-size: 13.5px; color: var(--ink-2); overflow-wrap: anywhere; text-wrap: pretty; }
.act p.do { color: var(--ink); font-weight: 620; }
.act .foot { margin-top: auto; padding-top: 4px; display: flex; justify-content: space-between; align-items: center; gap: 10px; }

/* --- Neraca makro --- */
.driver { display: grid; grid-template-columns: minmax(0, 1fr) auto 84px; gap: 12px; align-items: center; padding: 8px 0; border-top: 1px solid var(--border); font-size: 13.5px; }
.driver b { font-weight: 650; display: block; line-height: 1.3; } .driver small { font-size: 12px; color: var(--ink-3); }
.driver strong { font: 700 13.5px var(--mono); font-variant-numeric: tabular-nums; }
.gauge { height: 8px; border-radius: 9px; background: var(--border-strong); position: relative; overflow: hidden; }
.gauge::after { content: ""; position: absolute; left: 50%; top: 0; bottom: 0; width: 2px; margin-left: -1px; background: var(--surface); }
.gauge i { position: absolute; top: 0; bottom: 0; width: 50%; } .gauge .neg { left: 0; background: var(--red); } .gauge .pos { left: 50%; background: var(--green); }

/* --- Posisi ringkas --- */
.minis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 13px; }
@media (max-width: 1080px) { .minis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 600px) { .minis { grid-template-columns: minmax(0, 1fr); } }
.mini { background: var(--surface-soft); border: 1px solid var(--border); border-radius: 16px; padding: 14px 15px 12px; color: inherit; text-decoration: none; display: flex; flex-direction: column; gap: 8px; min-width: 0; transition: border-color 150ms cubic-bezier(0.23, 1, 0.32, 1), background-color 150ms cubic-bezier(0.23, 1, 0.32, 1); }
a.mini:hover { border-color: var(--rule); background: var(--surface); }
.mini .row { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
.mini .row.top { align-items: center; }
.mini .where { font-size: 13px; color: var(--ink-2); border-top: 1px solid var(--border); padding-top: 8px; }
.mini .where b { color: var(--ink); }

.reads { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 11px; }
@media (max-width: 1080px) { .reads { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 700px) { .reads { grid-template-columns: minmax(0, 1fr); } }
.read { background: var(--surface-alt); border: 1px solid var(--border); border-radius: 13px; padding: 13px 15px; display: flex; flex-direction: column; gap: 5px; }
.read h3 { margin: 0; font-size: 14.5px; font-weight: 720; line-height: 1.32; text-wrap: balance; } .read p { margin: 0; font-size: 13.5px; line-height: 1.55; color: var(--ink-2); text-wrap: pretty; }
.read .tags { margin-top: auto; padding-top: 5px; display: flex; flex-wrap: wrap; gap: 5px; }

/* --- Berita --- */
.hub .ed small { font-weight: 500; color: var(--ink-3); } .hub .tbl-wrap + .tbl-wrap { margin-top: 14px; }
.tlink { color: var(--ink); text-decoration: underline; text-decoration-color: var(--ink-3); text-underline-offset: 3px; text-transform: capitalize; }
.story { padding: 11px 0; border-top: 1px solid var(--border); }
.story:first-child { border-top: 0; padding-top: 2px; }
.story > a, .story > .t { display: block; color: var(--ink); text-decoration: none; font-size: 15px; font-weight: 640; line-height: 1.42; overflow-wrap: anywhere; transition: color 150ms cubic-bezier(0.23, 1, 0.32, 1); }
.story > a:hover { color: var(--blue); text-decoration: underline; text-underline-offset: 2px; }
.story .meta { display: flex; flex-wrap: wrap; align-items: center; gap: 5px 9px; margin-top: 5px; font-size: 12.5px; color: var(--ink-3); }
.filters { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
.filters button { transition: background-color 150ms cubic-bezier(0.23, 1, 0.32, 1), border-color 150ms cubic-bezier(0.23, 1, 0.32, 1), color 150ms cubic-bezier(0.23, 1, 0.32, 1); }
.filters button[aria-pressed="true"] { background: var(--ink); color: var(--surface); border-color: var(--ink); }
.inp, .fields input, .fields select { width: 100%; border: 1px solid var(--border-strong); background: var(--surface-alt); color: var(--ink); border-radius: 10px; padding: 9px 11px; font: 600 14px var(--mono); min-width: 0; }
.inp { font: 14px var(--sans); }

/* --- Skeleton loading --- */
.hub-skel { height: 14px; border-radius: 6px; background: var(--surface-alt); margin: 7px 0; animation: hubPulse 1.4s ease-in-out infinite; }
.hub-skel.lg { height: 24px; width: 72%; }
.hub-skel.md { width: 85%; }
.hub-skel.sm { width: 52%; }
@keyframes hubPulse { 0%, 100% { opacity: 1; } 50% { opacity: .45; } }

/* --- Tools --- */
.fields { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 11px; margin: 14px 0; }
.fields label { display: flex; flex-direction: column; justify-content: space-between; gap: 4px; font-size: 13px; font-weight: 620; color: var(--ink-2); }
.out { background: var(--surface-alt); border: 1px solid var(--border); border-radius: 14px; padding: 14px 16px; font-size: 13.5px; }
.out p { margin: 10px 0 0; } .out .ed { margin-top: 10px; } .out .ed tbody tr:nth-child(even) td { background: none; } .out .ed td, .out .ed th { padding-left: 0; }
.big { display: block; font: 780 22px/1.3 var(--mono); font-variant-numeric: tabular-nums; letter-spacing: -.03em; }
.kv { display: flex; justify-content: space-between; gap: 14px; padding: 8px 0; border-top: 1px solid var(--border); font-size: 13.5px; color: var(--ink-2); }
.kv:first-child { border-top: 0; } .kv strong { font-family: var(--mono); font-variant-numeric: tabular-nums; text-align: right; } .kv strong:not(.up,.down,.warn) { color: var(--ink); }
.bar-row { display: grid; grid-template-columns: 92px minmax(0, 1fr) auto; gap: 10px; align-items: center; font-size: 13px; font-variant-numeric: tabular-nums; padding: 4px 0; }
.bar-row i { display: block; height: 9px; border-radius: 3px; background: var(--red); }
.btns { display: flex; flex-wrap: wrap; gap: 8px; }
.svc { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 9px 0; border-top: 1px solid var(--border); font-size: 13.5px; }
.svc:first-child { border-top: 0; } .svc small, .chk small { color: var(--ink-3); font-size: 12.5px; }
.chk { display: grid; grid-template-columns: 78px minmax(0, 1fr); gap: 12px; padding: 10px 0; border-top: 1px solid var(--border); font-size: 13.5px; align-items: start; }
.chk:first-child { border-top: 0; }
details.fold > summary { cursor: pointer; font-size: 13px; font-weight: 650; color: var(--ink-2); padding: 9px 0; }

dialog { border: 1px solid var(--border-strong); border-radius: 16px; background: var(--surface); color: var(--ink); width: min(560px, calc(100vw - 28px)); padding: 14px; margin-top: 12vh; box-shadow: 0 24px 70px rgba(0,0,0,.3); }
dialog::backdrop { background: rgba(20,18,15,.45); }
#cmds { max-height: 46vh; overflow: auto; margin-top: 8px; }
#cmds button { width: 100%; display: flex; justify-content: space-between; align-items: center; min-height: 42px; border: 0; background: none; color: var(--ink); font: 600 14px var(--sans); padding: 6px 10px; border-radius: 9px; cursor: pointer; transition: background-color 120ms cubic-bezier(0.23, 1, 0.32, 1); }
#cmds button.on { background: var(--surface-alt); } #cmds small { color: var(--ink-3); font-weight: 500; }
#toast { position: fixed; left: 50%; bottom: 26px; transform: translateX(-50%); z-index: 99; background: var(--ink); color: var(--surface); font-weight: 650; font-size: 14px; padding: 11px 18px; border-radius: 11px; max-width: calc(100vw - 28px); }
#toast[hidden] { display: none; }
@media (max-width: 780px) {
  .btn, .nav-chip, .seg button, .chain-tabs button, .inp, .fields input, .fields select, .s-inp input, .scanner-filters select, .field input, .field select, details > summary, .more, .del-x, .epill-del, #notice button { min-height: 44px; }
  .btn, .del-x, .epill-del { min-width: 44px; justify-content: center; } .nav-chip { display: inline-flex; align-items: center; padding: 5px 15px; font-size: 14px; }
  .inp, .fields input, .fields select, .s-inp input, .field input, .field select, .field textarea { font-size: 16px; }
  details > summary { padding-top: 12px !important; } .tiny-link { padding: 8px 10px; }
  .bar-row { grid-template-columns: 82px minmax(0, 1fr) auto; }
}
@media (max-width: 600px) {
  .topbar-inner { padding: 10px 16px; gap: 9px; } .brand-group, .brand-group > div:last-child { min-width: 0; } #syncAge { overflow: hidden; text-overflow: ellipsis; } .title-sub { flex-wrap: nowrap; white-space: nowrap; font-size: 12px; letter-spacing: -.04em; }
  #clockLocal, #clockLocal + span, .week-date, #btnCopyDig, #btnAddCat, #find .muted { display: none; }
  .top-right { flex: 1 1 100%; gap: 6px; } .top-right .seg { width: 100%; } .top-right .seg button { flex: 1; } .top-right #btnLpPulse { margin-left: 0; flex: 1; justify-content: center; }
  .top-right .btn { padding-left: 9px; padding-right: 9px; }
  .filters { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; padding-bottom: 2px; }
  .filters::-webkit-scrollbar { display: none; }
  .filters button { flex: 0 0 auto; }
  .acts .foot .btn { width: 100%; } .acts .foot { flex-wrap: wrap; }
}
@media (prefers-reduced-motion: reduce) {
  .hub *, .nav-bar, .nav-chip, .hub-skel { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; }
}
"""

TODAY_TOP = """
  <div id="notice" class="hub" role="status" aria-live="polite" style="margin:0"></div>
  <div class="tape hub" id="tape" aria-label="Harga utama"></div>
  <section class="card hub" id="actionsCard" hidden></section>
"""

DRIVERS_CARD = '<section class="card hub" id="drivers"></section>'

TODAY_REST = """
  <section class="card hub" id="portstrip" hidden></section>
  <section class="card hub" id="flowstrip" hidden></section>
  <section class="card hub" id="minis"></section>
  <section class="card hub" id="reads"></section>
  <div class="grid-2 hub">
    <section class="card" id="topnews"></section>
    <div class="stack"><section class="card" id="agenda"></section><section class="card" id="places" style="flex:1"></section></div>
  </div>
"""

ASSET_EXTRA = """
  <section class="card hub" id="odds"></section>
"""

MACRO_EXTRA = """
  <div class="grid-2 even hub">
    <section class="card" id="stable"></section>
    <section class="card" id="fngcard"></section>
  </div>
  <div class="grid-2 even hub">
    <section class="card" id="breadth"></section>
    <section class="card" id="sectors"></section>
  </div>
  <div class="grid-2 even hub">
    <section class="card" id="macrotbl"></section>
    <section class="card" id="movers"></section>
  </div>
"""

LP_CALL = '<section class="card hub exec-card" id="lpcall"></section>'

LP_EXTRA = """
  <div class="grid-2 even hub">
    <section class="card" id="hacks"></section>
    <section class="card" id="fees"></section>
  </div>
  <div class="grid-2 even hub">
    <section class="card" id="yields"></section>
    <section class="card" id="tvl"></section>
  </div>
"""

NEWS_TAB = """
  <div class="grid-2">
    <section class="card">
      <div class="card-head"><div class="card-kicker"><span class="dot dot-red"></span> BERITA LIVE</div><div class="card-meta" id="count"></div></div>
      <div class="filters" id="filters" role="group" aria-label="Filter topik berita">@FILTERS@</div>
      <input class="inp" id="search" type="search" placeholder="Filter judul, ticker, aset, atau media" aria-label="Cari berita" style="margin-bottom:12px">
      <div id="news"></div>
      <button type="button" class="btn" id="more" style="width:100%;justify-content:center;margin-top:10px;" hidden>Muat lebih banyak</button>
    </section>
    <div class="stack"><section class="card" id="predictions"></section><section class="card" id="coinnews"></section></div>
  </div>
""".replace("@FILTERS@", "".join(f'<button type="button" class="btn" data-filter="{k}" aria-pressed="{"true" if k == "MINE" else "false"}">{label}</button>' for k, label in FILTERS))

_NUM = 'type="number" step="any" inputmode="decimal"'
TOOLS_EXTRA = f"""
  <div class="grid-2 even hub" style="align-items:start">
  <div class="stack">
  <form class="card" id="t-dca"><div class="card-kicker"><span class="dot dot-green"></span> PEMBAGIAN TRANCHE DCA</div>
    <p class="note">Bagi dana tranche ke beli sekarang dan limit di dua zona. Pengali mengikuti aturan v2.</p>
    <div class="fields">
      <label>Aset<select name="asset"><option>BTC</option><option>HYPE</option></select></label>
      <label>Dana tranche (Rp)<input name="fund" min="0" {_NUM}></label>
      <label>Beli sekarang (%)<input name="now" min="0" max="100" {_NUM}></label>
      <label>Kurs USD/IDR<input name="fx" min="1" {_NUM}></label>
      <label>Jumlah dipegang<input name="qty" min="0" {_NUM} placeholder="opsional"></label>
      <label>Harga rata-rata ($)<input name="avg" min="0" {_NUM} placeholder="opsional"></label>
    </div><div class="out" aria-live="polite"></div></form>
  <form class="card" id="t-size"><div class="card-kicker"><span class="dot dot-amber"></span> UKURAN POSISI</div>
    <p class="note">Kunci batas rugi maksimal lebih dulu, baru hitung ukuran posisi.</p>
    <div class="fields">
      <label>Aset<select name="asset"><option>BTC</option><option>HYPE</option><option>SOL</option><option>NVDA</option></select></label>
      <label>Modal ($)<input name="cap" min="0" {_NUM} data-def="10000"></label>
      <label>Risiko per posisi (%)<input name="risk" min="0" max="100" {_NUM} data-def="1"></label>
      <label>Entry ($)<input name="entry" min="0" {_NUM}></label>
      <label>Stop ($)<input name="stop" min="0" {_NUM}></label>
      <label>Target ($)<input name="target" min="0" {_NUM}></label>
    </div><div class="out" aria-live="polite"></div></form>
  </div>
  <div class="stack">
  <form class="card" id="t-range"><div class="card-kicker"><span class="dot dot-violet"></span> UJI RANGE LP</div>
    <p class="note">Estimasi peluang harga bertahan di dalam range dan dampak saat batas ditembus.</p>
    <div class="fields">
      <label>Aset<select name="asset"><option>SOL</option><option>BTC</option><option>HYPE</option></select></label>
      <label>Lama posisi (hari)<input name="days" min="0.1" {_NUM} data-def="7"></label>
      <label>Batas bawah (%)<input name="lo" min="1" max="95" {_NUM} data-def="15"></label>
      <label>Batas atas (%)<input name="hi" min="1" max="95" {_NUM} data-def="15"></label>
      <label>Fee per hari (%)<input name="fee" min="0" {_NUM} data-def="0.5"></label>
      <label>Volatilitas setahun (%)<input name="vol" min="1" {_NUM}></label>
    </div><div class="out" aria-live="polite"></div></form>
  <section class="card"><div class="card-kicker"><span class="dot dot-blue"></span> BAWA KE AGENT</div>
    <p class="note">Salin snapshot pasar, prioritas aksi, dan status kualitas data untuk ditempel ke Claude atau agent lain.</p>
    <div class="btns" style="margin-top:14px"><button type="button" data-do="context" class="btn btn-primary">Salin konteks lengkap</button><button type="button" data-do="digest" class="btn">Salin ringkasan pendek</button></div></section>
  </div>
  </div>
"""

SYSTEM_TAB = """
  <div class="grid-2">
    <section class="card" id="checks"></section>
    <div class="stack">
      <section class="card"><div class="card-head"><div class="card-kicker"><span class="dot dot-blue"></span> APLIKASI LOKAL</div></div><div id="services"></div></section>
      <section class="card"><div class="card-head"><div class="card-kicker"><span class="dot dot-violet"></span> AGENT AGY OFFICE</div></div><div id="agy"></div></section>
      <section class="card"><div class="card-head"><div class="card-kicker"><span class="dot dot-brown"></span> KONTROL</div></div>
        <div class="btns"><button class="btn" onclick="testTelegram()">✈ Test Telegram Digest</button><button class="btn" onclick="openModal('settingsModal')">⚙ Pengaturan</button>
        <a class="btn" href="/dashboard">Chart Workstation</a><a class="btn" href="/lp-pulse">⚡ LP Pulse</a></div></section>
    </div>
  </div>
  <div class="grid-2 even" style="align-items:start"><section class="card"><div class="card-head"><div class="card-kicker"><span class="dot dot-green"></span> SUMBER TERMINAL</div><div class="card-meta">tes semua: python3 -m cryptomonitor term check</div></div><div id="termsrc"></div></section>
  <section class="card" id="sources"></section></div>
"""

OVERLAYS = """
<dialog id="palette" aria-label="Cari perintah"><input class="inp" id="q" type="search" placeholder="Cari koin, kontrak, berita, kode, atau perintah" aria-label="Perintah"><div id="cmds"></div></dialog>
<div id="toast" role="status" hidden></div>
"""

# Dipakai desk dan hub, jadi harus global dan dimuat duluan.
CHART_JS = r"""
const CH = {};
const chOk = Number.isFinite;
/* pts: [{v, l}]. zones: [{low, high, c}]. lines: [{v, c}]. bare = tanpa angka sumbu (sparkline). */
function lineChart(id, pts, { h = 150, zones = [], lines = [], fmt = String, bare = false, bands = [], label = '', stroke = 'var(--ink)', dates = true } = {}) {
  pts = pts.filter((p) => chOk(p.v));
  if (pts.length < 2) return '<div class="muted" style="font-size:13px;padding:18px 0;">Chart belum tersedia.</div>';
  zones = zones.filter((z) => z.low > 0 && z.high > 0); lines = lines.filter((l) => l.v > 0);
  const vals = pts.map((p) => p.v), all = vals.concat(zones.flatMap((z) => [z.low, z.high]), lines.map((l) => l.v));
  let lo = Math.min(...all), hi = Math.max(...all); const pad = (hi - lo || 1) * .07; lo -= pad; hi += pad;
  const y = (v) => 100 - (v - lo) / (hi - lo) * 100, x = (i) => i * 1000 / (pts.length - 1), C = { z1: 'var(--green)', z2: 'var(--blue)', rk: 'var(--red)', ma: 'var(--amber)' };
  CH[id] = { pts, fmt };
  const path = pts.map((p, i) => x(i).toFixed(1) + ',' + y(p.v).toFixed(2)).join(' '), last = pts[pts.length - 1];
  const svg = bands.map((b) => '<rect class="band" x="' + x(Math.max(0, b.from - .5)).toFixed(1) + '" width="' + Math.max(1.5, x(b.to - .5) - x(Math.max(0, b.from - .5))).toFixed(1) + '" y="0" height="100" fill="var(' + b.c + ')"/>').join('') + zones.map((z) => '<rect x="0" width="1000" y="' + y(z.high) + '" height="' + Math.max(1.2, y(z.low) - y(z.high)) + '" fill="' + C[z.c] + '" opacity=".17"/>').join('') +
    '<polygon points="0,100 ' + path + ' 1000,100" fill="' + stroke + '" opacity=".06"/>' +
    lines.map((l) => '<line x1="0" x2="1000" y1="' + y(l.v) + '" y2="' + y(l.v) + '" stroke="' + C[l.c] + '" stroke-width="1.3" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/>').join('') +
    '<polyline points="' + path + '" fill="none" stroke="' + stroke + '" stroke-width="' + (bare ? 1.6 : 2) + '" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>';
  let ys = '';
  if (!bare) {
    const put = [], add = (v, cls, t) => { const p = y(v) / 100 * h; if (put.some((q) => Math.abs(q - p) < 14)) return; put.push(p); ys += '<span class="ch-y ' + cls + '" style="top:' + Math.min(h - 7, Math.max(7, p)).toFixed(1) + 'px">' + t + '</span>'; };
    add(last.v, 'now', chShort(last.v));
    zones.forEach((z) => add((z.low + z.high) / 2, z.c, z.c === 'z1' ? 'Zona 1' : 'Zona 2'));
    lines.forEach((l) => add(l.v, l.c, l.c === 'rk' ? 'Risiko' : l.t || '20DMA'));
    add(Math.max(...vals), '', chShort(Math.max(...vals))); add(Math.min(...vals), '', chShort(Math.min(...vals)));
  }
  return '<div class="ch' + (bare ? ' bare' : '') + '" style="height:' + h + 'px"><div class="ch-plot" data-ch="' + esc(id) + '"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" role="img" aria-label="' + esc(label + ': sekarang ' + fmt(last.v) + ', terendah ' + fmt(Math.min(...vals)) + ', tertinggi ' + fmt(Math.max(...vals))) + '">' + svg + '</svg>' +
    '<i class="ch-dot" style="left:100%;top:' + y(last.v) + '%"></i></div>' + ys + '</div>' + (bare || !dates ? '' : '<div class="ch-x"><span>' + esc(pts[0].l) + '</span><span>' + esc(last.l) + '</span></div>');
}
function barChart(id, pts, { h = 150, fmt = String, label = '' } = {}) {
  pts = pts.filter((p) => chOk(p.v)); if (!pts.length) return '';
  const hi = Math.max(0, ...pts.map((p) => p.v)), lo = Math.min(0, ...pts.map((p) => p.v)), span = (hi - lo || 1) * 1.08, y = (v) => 4 + (hi - v) / span * 100, w = 1000 / pts.length;
  CH[id] = { pts, fmt, bars: true };
  return '<div class="ch" style="height:' + h + 'px"><div class="ch-plot" data-ch="' + esc(id) + '"><svg viewBox="0 0 1000 100" preserveAspectRatio="none" role="img" aria-label="' + esc(label) + '">' +
    pts.map((p, i) => '<rect x="' + (i * w + w * .12) + '" width="' + w * .76 + '" y="' + Math.min(y(p.v), y(0)) + '" height="' + Math.max(.8, Math.abs(y(p.v) - y(0))) + '" fill="var(--' + (p.v < 0 ? 'red' : 'green') + ')"/>').join('') +
    '<line x1="0" x2="1000" y1="' + y(0) + '" y2="' + y(0) + '" stroke="var(--ink-3)" vector-effect="non-scaling-stroke"/></svg></div>' +
    [hi, 0, lo].filter((v, i) => i === 1 || Math.abs(v) / span * h > 14).map((v) => '<span class="ch-y" style="top:' + Math.min(h - 7, Math.max(7, y(v) / 100 * h)) + 'px">' + (v > 0 ? '+' : '') + Math.round(v) + '</span>').join('') +
    '</div><div class="ch-x"><span>' + esc(pts[0].l) + '</span><span>' + esc(pts[pts.length - 1].l) + '</span></div>';
}
function chShort(v) { const a = Math.abs(v); return a >= 1e12 ? (v / 1e12).toFixed(2) + 'T' : a >= 1e9 ? (v / 1e9).toFixed(1) + 'B' : a >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : a >= 1e4 ? (v / 1e3).toFixed(1) + 'K' : a >= 1000 ? Math.round(v).toLocaleString('en-US') : v.toFixed(Number.isInteger(v) ? 0 : a >= 100 ? 1 : 2); }
function chHover(e) {
  document.querySelectorAll('.ch-cur,.ch-tip').forEach((n) => n.remove());
  const box = e.target.closest?.('.ch-plot'), s = box && CH[box.dataset.ch]; if (!s) return;
  const r = box.getBoundingClientRect(), f = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), N = s.pts.length;
  const i = s.bars ? Math.min(N - 1, Math.floor(f * N)) : Math.round(f * (N - 1)), at = s.bars ? (i + .5) / N : i / (N - 1);
  const cur = document.createElement('div'), tip = document.createElement('div');
  cur.className = 'ch-cur'; cur.style.left = at * 100 + '%'; tip.className = 'ch-tip'; tip.textContent = (s.pts[i].l ? s.pts[i].l + '  ' : '') + s.fmt(s.pts[i].v);
  box.append(cur, tip); tip.style.left = Math.min(r.width - tip.offsetWidth, Math.max(0, at * r.width - tip.offsetWidth / 2)) + 'px';
}
document.addEventListener('pointermove', chHover); document.addEventListener('pointerdown', chHover);
/* Judul berita datang dari luar, jadi link selain http(s) nggak boleh jalan. */
document.addEventListener('click', (e) => { const a = e.target.closest?.('a[href]'); if (a && !['http:', 'https:'].includes(a.protocol)) e.preventDefault(); }, true);
"""

HUB_JS = r"""
const Hub = (() => {
"use strict";
const $ = (id) => document.getElementById(id);
const ok = Number.isFinite;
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
const chg = (v) => [pct(v), sign(v)];
const badge = (t, tone = "neutral") => '<span class="badge b-' + tone + '">' + esc(t) + "</span>";
const kv = (k, v, c = "") => '<div class="kv"><span>' + esc(k) + '</span><strong class="' + c + '">' + esc(v) + "</strong></div>";
const none = (t) => '<div class="empty-msg">' + esc(t) + "</div>";
const head = (t, dot, meta = "") => '<div class="card-head"><div class="card-kicker"><span class="dot dot-' + dot + '"></span> ' + esc(t) + '</div><div class="card-meta">' + meta + "</div></div>";
const link = (v, label, cls = "more") => {
  try {
    const u = new URL(v);
    if (["http:", "https:"].includes(u.protocol) && !u.username && !u.password)
      return '<a class="' + cls + '" target="_blank" rel="noopener noreferrer" href="' + esc(u.href) + '">' + esc(label) + "</a>";
  } catch {}
  return '<span class="t">' + esc(label) + "</span>";
};
const table = (cols, rows) => '<div class="tbl-wrap"><table class="ed"><thead><tr>' + cols.map((c, i) => "<th" + (i ? ' class="r"' : "") + ">" + esc(c) + "</th>").join("") + "</tr></thead><tbody>" +
  rows.map((r) => "<tr>" + r.map((c, i) => { const a = Array.isArray(c); return '<td class="' + (i ? "r mono " : "") + (a ? c[1] : "") + '">' + (i ? "" : "<strong>") + (c?.html ?? esc(a ? c[0] : c)) + (i ? "" : "</strong>") + "</td>"; }).join("") + "</tr>").join("") + "</tbody></table></div>";
let toastTimer;
function toast(t) { $("toast").textContent = t; $("toast").hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(() => ($("toast").hidden = true), 4000); }
function setNotice(text, isError = false, showRetry = false) {
  const el = $("notice");
  if (!el) return;
  el.classList.toggle("is-error", !!isError);
  if (!text) { el.innerHTML = ""; return; }
  el.innerHTML = "<span>" + esc(text) + "</span>" + (showRetry ? '<button type="button" class="btn" id="wireRetryBtn">Coba lagi</button>' : "");
  if (showRetry) { const b = $("wireRetryBtn"); if (b) b.onclick = () => load(); }
}
function renderSkeletons() {
  if (!$("tape").innerHTML) {
    $("tape").innerHTML = Array(8).fill('<div><div class="hub-skel sm"></div><div class="hub-skel lg"></div></div>').join("");
  }
  if (!$("drivers").innerHTML) {
    $("drivers").innerHTML = head("NERACA MAKRO", "blue", "memuat...") + '<div class="hub-skel lg"></div><div class="hub-skel md"></div><div class="hub-skel sm"></div>';
  }
  if (!$("minis").innerHTML) {
    $("minis").innerHTML = head("POSISI LO DAN ZONA DCA", "brown") + '<div class="hub-skel lg"></div><div class="hub-skel md"></div>';
  }
}
/* Ganti isi cuma kalau berubah, supaya posisi baca dan <details> yang kebuka nggak hilang. */
const drawn = {};
function put(id, html) {
  if (drawn[id] === html) return;
  const open = [...$(id).querySelectorAll("details")].map((d) => d.open);
  $(id).innerHTML = drawn[id] = html;
  [...$(id).querySelectorAll("details")].forEach((d, i) => { if (open[i]) d.open = true; });
}

let data, filter = "MINE", limit = 15, drawnCharts = "";
const seen = store.get("wire-seen", null);
const pts = (rows) => (rows || []).map((r) => ({ v: r.value, l: day(r.ts) }));
/* Harga harian: kripto dari desk, sisanya dari Yahoo lewat /api/wire. */
function series(sym) {
  const a = DATA?.holdings?.[sym];
  if (a?.chart_90d?.length) return a.chart_90d.map((v, i) => ({ v, l: a.chart_90d_dates?.[i] || "" }));
  return pts(data?.charts?.[sym]);
}

const PART = { macro: "kalender Forex Factory", earnings: "earnings", etf: "arus ETF", regime: "pasar kripto", bond_regime: "yield", venue_safety: "tempat simpan dana", airdrop_radar: "airdrop", holdings_deep: "zona DCA", nvda: "NVDA", ihsg: "IHSG", news: "berita per aset", chains: "data chain", pools_rh: "pool RH", pools_elysium: "pool Elysium", pools_solana: "pool Meteora", terminals: "data lokal Mac mini" };

/* ---------- Hari Ini ---------- */
const SEV = { critical: ["CEK SEKARANG", "red"], warning: ["PERHATIAN", "amber"], info: ["INFO", "blue"] };
const STANCE = { defensive: "red", cautious: "amber", neutral: "neutral", constructive: "green", risk_on: "green", unknown: "neutral" };
const GO = { pasar: ["makro", "Lihat makro"], lp: ["lp", "Lihat LP"], tools: ["tools", "Buka Tools"], sistem: ["sistem", "Lihat sistem"] };
const goTo = (a) => /IHSG/.test(a.title) ? ["ihsg", "Lihat IHSG"] : GO[a.go];
const multText = (h) => (h.mult == null ? "" : h.invalidated ? "DCA STOP" : "DCA " + n(h.mult) + "×");
const MEDIA = { zerohedge: "ZeroHedge", rekt: "Rekt", cointelegraph: "Cointelegraph", block: "The Block", decrypt: "Decrypt", defiant: "The Defiant", coindesk: "CoinDesk" };
const story = (r) => '<div class="story">' + link(r.url, r.title, "") + '<div class="meta"><span>' + esc(ago(r.published_at)) + "</span><span>" + esc(r.sources.map((k) => MEDIA[k] || k).join(", ")) + "</span>" +
  (r.breaking ? badge("PENTING", "red") : "") + (r.mine || []).map((m) => badge(m, "blue")).join("") + (r.stale ? "<span>data lama</span>" : "") + "</div></div>";
const mine = () => (data.news || []).filter((r) => r.mine?.length);
const zonesOf = (h) => h.zones.map((z) => ({ low: z.low, high: z.high, c: "z" + z.n }));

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
  return '<p class="note"><b>Sejak ' + esc(ago(seen.t / 1000)) + ":</b> " + esc(out.join(", ") || "nggak ada perubahan berarti") + ".</p>";
}

function render(x) {
  data = x;
  const h = x.hub, d = x.desk, s = h.stance;
  if (x.status === "unavailable") {
    setNotice("Semua feed gagal ditarik. Cek koneksi atau buka tab Sistem untuk detail per feed.", true, true);
  } else if (DESK_ERR) {
    setNotice("Data desk gagal diambil (" + DESK_ERR + "). Harga dan berita tetap jalan, dicoba lagi otomatis.", true, true);
  } else if (x.status === "warming_up" && DATA.generated_at) {
    setNotice("Menarik harga dan berita live, biasanya kurang dari satu menit.");
  } else if (!h.ready && !DATA.generated_at) {
    setNotice("Menyiapkan snapshot desk, biasanya kurang dari satu menit. Harga dan berita jalan duluan.");
  } else if (DATA.pending?.length) {
    setNotice("Belum terbaca: " + DATA.pending.map((k) => PART[k] || k).join(", ") + ". Dicoba lagi otomatis, sisanya sudah tampil.");
  } else {
    setNotice("");
  }
  put("tape", ["BTC", "HYPE", "SOL", "TNX", "DXY", "USDIDR", "IHSG", "FNG"].map((k) => {
    const q = x.tape[k], name = { TNX: "Yield US 10Y", DXY: "Dolar (DXY)", USDIDR: "USD/IDR", FNG: "Fear & Greed" }[k] || k, coin = ["BTC", "HYPE", "SOL"].includes(k);
    const v = !q ? "–" : coin ? usd(q.value) : n(q.value, k === "IHSG" || k === "USDIDR" ? 0 : 2) + (k === "TNX" ? "%" : "");
    /* Lewat TTL beberapa menit itu wajar. Tandai cuma kalau feed-nya memang macet. */
    const old = q?.stale && Date.now() / 1000 - (x.health.sources[q.source]?.fetched_at || 0) > 1800;
    const line = (k === "FNG" ? pts(x.market.fear_greed) : series(k)).slice(-30);
    return "<div><span>" + esc(name) + "</span><b>" + v + '</b><em class="' + (old ? "warn" : coin || k === "IHSG" ? sign(q?.change_pct) : "") + '">' + (old ? "data lama" : ok(q?.change_pct) ? pct(q.change_pct) : k === "FNG" && q ? (q.value <= 25 ? "Takut" : q.value >= 75 ? "Serakah" : "Sedang") : "&nbsp;") + "</em>" +
      (line.length > 4 ? lineChart("tp-" + k, line, { h: 30, bare: true, label: name + " 30 hari", stroke: "var(--ink-3)" }) : "") + "</div>";
  }).join(""));

  /* Daftar tindakan mencakup semua alert desk, jadi pita alert lama cuma tampil kalau hub belum siap. */
  $("actionsCard").hidden = !h.ready; $("alertRibbon").classList.toggle("hubbed", !!h.ready); $("alertRibbon").style.display = h.ready ? "none" : "";
  put("actionsCard", head("YANG PERLU LO CEK", h.actions.some((a) => a.severity === "critical") ? "red" : "amber", h.actions.length ? h.actions.length + " hal, paling penting duluan" : "") + (h.actions.length ? '<div class="acts">' + h.actions.map((a) => {
    const [label, tone] = SEV[a.severity] || SEV.info, go = goTo(a);
    return '<article class="act ' + esc(a.severity) + '"><div>' + badge(label, tone) + "</div><h3>" + esc(a.title) + "</h3><p>" + esc(a.why) + "</p>" + (a.do ? '<p class="do">' + esc(a.do) + "</p>" : "") + (a.note ? "<p>" + esc(a.note) + "</p>" : "") + (go ? '<div class="foot"><a class="btn" href="#' + go[0] + '">' + go[1] + " →</a></div>" : "") + "</article>";
  }).join("") + "</div>" : h.ready ? none("Nggak ada yang butuh perhatian sekarang.") : lack("Yang perlu dicek")));
  put("drivers", head("NERACA MAKRO", "blue", badge(s.label.toUpperCase() + " · " + (s.score > 0 ? "+" : "") + s.score, STANCE[s.key])) + '<div class="exec-headline" style="margin-bottom:10px">' + esc(s.headline) + "</div>" + h.drivers.map((r) =>
    '<div class="driver"><div><b>' + esc(r.name) + "</b><small>" + esc(r.read) + "</small></div><strong>" + esc(r.value) + '</strong><div class="gauge" role="img" aria-label="' +
    (r.dir == null ? "Belum ada data" : r.dir < 0 ? "Menekan" : r.dir > 0 ? "Mendukung" : "Netral") + '">' + (r.dir ? '<i class="' + (r.dir < 0 ? "neg" : "pos") + '"></i>' : "") + "</div></div>").join("") +
    '<p class="note">Kiri merah menekan, kanan hijau mendukung. Rangkuman arah, belum di-backtest.</p>' + sinceLast(x));
  put("minis", head("POSISI LO DAN ZONA DCA", "brown", "hijau = zona 1, biru = zona 2") + (h.holdings.length ? '<div class="minis">' + h.holdings.map((r) => {
    const c = DATA?.conclusions?.coins?.[r.symbol], line = series(r.symbol), m = multText(r);
    return '<a class="mini" href="' + (r.symbol === "NVDA" ? "#aset" : "#go/" + esc(r.symbol)) + '"><div class="row top"><span class="hold-sym">' + esc(r.symbol) + "</span>" + (m ? badge(m, r.invalidated ? "red" : "green") : "") + '</div><div class="row"><span class="hold-px">' + usd(r.price) + '</span><span class="mono ' + sign(r.change_24h) + '" style="font-size:13px;font-weight:700">' + pct(r.change_24h) + "</span></div>" +
      (line.length > 4 ? lineChart("mn-" + r.symbol, line, { h: 92, bare: true, zones: zonesOf(r), fmt: usd, label: r.symbol + " 90 hari" }) : "") +
      '<div class="where"><b>' + esc(r.where) + "</b>" + (r.zones[0] ? "<br>Zona 1: " + usd(r.zones[0].low) + "–" + usd(r.zones[0].high) : "<br>Zona DCA belum kebaca, dicoba lagi otomatis") + "</div>" + (c?.badge ? "<div>" + badge(c.badge, ["green", "red", "amber", "blue"].includes(c.tone) ? c.tone : "neutral") + "</div>" : "") + "</a>";
  }).join("") + "</div>" : lack("Posisi", "holdings_deep")));
  put("reads", head("ANALISA GABUNGAN", "violet", "dari beberapa sinyal sekaligus") + (h.reads.length ? '<div class="reads">' + h.reads.map((r) =>
    '<article class="read"><h3>' + esc(r.title) + "</h3><p>" + esc(r.text) + '</p><div class="tags">' + r.basis.map((b) => badge(b)).join("") + "</div></article>").join("") + "</div>" : (h.ready ? none("Belum ada kombinasi sinyal yang menonjol.") : lack("Analisa"))));
  put("topnews", head("BERITA BUAT LO", "red", '<a class="more" href="#berita">Semua berita →</a>') + (mine().slice(0, 5).map(story).join("") || none("Belum ada berita yang menyentuh posisi lo.")));
  put("agenda", head("AGENDA", "amber", '<button class="btn" type="button" onclick="openModal(\'catModal\')">+ Tambah</button>') + (h.agenda.map((e) => '<div class="story"><span class="t">' + esc(e.title) + '</span><div class="meta"><span>' + esc(e.when) + "</span>" + badge(e.impact.toUpperCase(), e.impact === "High" ? "red" : "amber") + "<span>Perkiraan " + esc(e.forecast || "–") + ", sebelumnya " + esc(e.previous || "–") + "</span></div>" +
    (e.above ? '<details class="fold"><summary>Skenario</summary><p class="note">Di atas perkiraan: ' + esc(e.above) + '</p><p class="note">Di bawah: ' + esc(e.below) + "</p></details>" : "") + "</div>").join("") +
    d.catalysts.map((c) => '<div class="story"><span class="t">' + esc(c.title) + '</span><div class="meta"><span>' + esc(c.when) + (c.detail ? ". " + esc(c.detail) : "") + "</span></div></div>").join("") || lack("Agenda", "macro", "Nggak ada event USD penting yang tersisa minggu ini.")));

  put("places", head("TEMPAT SIMPAN DANA", h.venues.some((v) => v.severity === "CRITICAL") ? "red" : !h.venues.length || h.venues.some((v) => v.severity === "WARNING") ? "amber" : "green", '<a class="more" href="#sec-venue-safety">Detail →</a>') + (h.venues.map((v) => '<div class="kv"><span>' + esc(v.name) + (v.headline_only ? "<br><small>dari headline, TVL normal</small>" : "") + "</span>" + badge(v.status, { CRITICAL: "red", WARNING: "amber" }[v.severity] || "green") + "</div>").join("") + (h.usdc ? kv("Peg USDC", "$" + n(h.usdc, 4)) : "") || lack("Data venue", "venue_safety")));

  /* Aset */
  const cols = ["Perp", "Harga", "24 jam", "OI", "Funding"], ps = x.derivatives.perps;
  const perp = (r) => [{ html: '<button type="button" class="lnk" data-go="' + esc(r.symbol) + '">' + esc(r.symbol) + "</button>" }, usd(r.mark), [pct(r.change_24h_pct), sign(r.change_24h_pct)], money(r.oi_usd), [pct(r.funding_apr_pct), r.funding_apr_pct > 25 ? "down" : r.funding_apr_pct < 0 ? "up" : ""]];
  put("perps", head("HYPERLIQUID PERPS", "blue", "funding disetahunkan") + (ps.length ? table(cols, ps.slice(0, 7).map(perp)) + (ps.length > 7 ? '<details class="fold"><summary>' + (ps.length - 7) + " perp lagi</summary>" + table(cols, ps.slice(7).map(perp)) + "</details>" : "") : none("Data Hyperliquid perps belum tersedia.")));
  put("odds", head("PELUANG POLYMARKET", "violet", "harga sempat disentuh") + ('<div class="reads">' + Object.entries(x.predictions.ladders).filter(([, r]) => r.length).map(([k, all]) => {
    const px = x.tape[k]?.value ?? x.derivatives.perps.find((r) => r.symbol === k)?.mark, exp = Math.min(...all.map((r) => r.expiry)), rows = all.filter((r) => r.expiry === exp);
    const pick = (ok(px) ? [...rows].sort((a, b) => Math.abs(a.strike / px - 1) - Math.abs(b.strike / px - 1)).slice(0, 8) : rows.slice(0, 8)).sort((a, b) => b.strike - a.strike);
    const title = k + " sampai " + esc(day(exp));
    const body = pick.map((r) => { const v = r.probability_pct; return '<div class="bar-row"><span class="mono">' + usd(r.strike) + '</span><i style="background:var(--' + (ok(px) && r.strike < px ? "red" : "green") + ");width:" + Math.max(1, Math.min(100, v)) + '%"></i><strong class="mono">' + n(v, 0) + "%</strong></div>"; }).join("");
    return pick.length ? '<div class="read"><h3 style="margin-bottom:4px">' + title + "</h3>" + body + "</div>" : "";
  }).join("") + "</div>").replace(/^<div class="reads"><\/div>$/, none("Belum ada kontrak target harga bulanan.")));

  /* Makro */
  put("stable", head("SUPLAI STABLECOIN 180 HARI", "green", '<span class="' + sign(x.flows.stable_7d_pct) + '">' + pct(x.flows.stable_7d_pct, 2) + " seminggu</span>") + '<span class="big">' + money(x.flows.stable_180d.at(-1)?.value) + "</span>" + lineChart("stable", pts(x.flows.stable_180d), { fmt: money, label: "Suplai stablecoin 180 hari" }) +
    (x.flows.stablecoins.length ? table(["Stablecoin", "Suplai", "7 hari", "30 hari"], x.flows.stablecoins.slice(0, 5).map((r) => [r.symbol, money(r.supply), chg(r.change_7d_pct), chg(r.change_30d_pct)])) : "") +
    (ok(x.flows.stable_30d_pct) ? '<p class="note">Total ' + pct(x.flows.stable_30d_pct, 2) + " dalam 30 hari.</p>" : ""));
  const br = x.market.breadth, gl = x.market.global, width = !ok(br.up_7d_pct) ? null : br.up_7d_pct >= 60 ? ["MERATA", "green"] : br.up_7d_pct >= 40 ? ["CAMPURAN", "neutral"] : ["SEMPIT", "amber"];
  put("breadth", head("SEBERAPA MERATA PASARNYA", "blue", width ? badge(...width) : "") + (width ? '<span class="big">' + n(br.up_7d_pct, 0) + '% koin naik</span><p class="note" style="margin-bottom:10px">Dari ' + br.coins + " koin terbesar dalam 7 hari, di luar stablecoin.</p>" : none("Data keluasan pasar belum tersedia.")) +
    (ok(br.up_24h_pct) ? kv("Naik dalam 24 jam", n(br.up_24h_pct, 0) + "%") : "") + (ok(gl.market_cap) ? kv("Total nilai pasar", money(gl.market_cap) + " (" + pct(gl.market_cap_change_24h_pct) + " sehari)") : "") + (ok(gl.btc_dominance_pct) ? kv("Porsi BTC", n(gl.btc_dominance_pct, 1) + "%") : "") +
    (ok(x.flows.dex_7d) ? kv("Volume DEX 7 hari", money(x.flows.dex_7d) + " (" + pct(x.flows.dex_7d_pct) + ")", sign(x.flows.dex_7d_pct)) : "") + (ok(x.flows.fees_7d) ? kv("Fee semua protokol 7 hari", money(x.flows.fees_7d) + " (" + pct(x.flows.fees_7d_pct) + ")", sign(x.flows.fees_7d_pct)) : "") +
    '<p class="note">Persen di dalam kurung dibanding minggu sebelumnya, kecuali nilai pasar. Cuma bacaan, nggak masuk skor makro.</p>');
  const sec = x.market.sectors, secRow = (r) => [r.name, money(r.market_cap), chg(r.change_24h_pct)];
  put("sectors", head("SEKTOR YANG LAGI JALAN", "violet", "24 jam, di atas $1 miliar") + (sec.length ? table(["Terkuat", "Nilai", "24 jam"], sec.slice(0, 5).map(secRow)) + (sec.length > 5 ? table(["Terlemah", "Nilai", "24 jam"], sec.slice(5).slice(-5).reverse().map(secRow)) : "") + '<p class="note">Naik sehari belum tentu narasi. Lihat apakah besok masih di atas.</p>' : none("Data sektor 24 jam belum tersedia.")));
  const fg = x.tape.FNG?.value;
  put("fngcard", head("FEAR & GREED 90 HARI", "red", ok(fg) ? badge(fg <= 25 ? "TAKUT" : fg >= 75 ? "SERAKAH" : "SEDANG", fg <= 25 ? "red" : fg >= 75 ? "amber" : "neutral") : "") + '<span class="big">' + n(fg, 0) + "</span>" + lineChart("fng", pts(x.market.fear_greed), { fmt: (v) => n(v, 0), label: "Fear and Greed 90 hari" }));
  const mac = { TNX: "Yield US 10Y", TYX: "Yield US 30Y", DXY: "Dolar (DXY)", VIX: "VIX", GOLD: "Emas", OIL: "Minyak WTI" }, dv = x.derivatives.dvol;
  put("macrotbl", head("MAKRO DAN VOLATILITAS", "amber", '<button type="button" class="lnk" data-go="FED">FED</button> <button type="button" class="lnk" data-go="YLD">YLD</button> <button type="button" class="lnk" data-go="CORR">CORR</button> <button type="button" class="lnk" data-go="FLOW">FLOW</button>') + table(["Indikator", "Nilai", "Perubahan"], Object.entries(mac).filter(([k]) => x.macro[k]).map(([k, name]) => [name + (x.macro[k].stale ? " (data lama)" : ""), n(x.macro[k].value) + (k === "TNX" || k === "TYX" ? "%" : ""), pct(x.macro[k].change_pct)])
    .concat(["BTC", "ETH"].filter((k) => dv[k]).map((k) => ["Volatilitas opsi " + k, n(dv[k].value, 1), ok(dv[k].delta_7d) ? (dv[k].delta_7d > 0 ? "+" : "") + n(dv[k].delta_7d, 1) + " seminggu" : "–"]))));
  put("movers", head("GERAK TERBESAR 24 JAM", "violet", "100 koin teratas") + (x.market.movers.length ? table(["Koin", "Harga", "24 jam", "7 hari"], x.market.movers.slice(0, 8).map((r) => [r.symbol, usd(r.price), chg(r.change_24h_pct), chg(r.change_7d_pct)])) : none("Data pergerakan 24 jam belum tersedia.")) +
    (x.market.rebound.length ? '<details class="fold"><summary>Turun jauh tapi mulai naik (' + x.market.rebound.length + ")</summary>" + table(["Koin", "Dari puncak", "7 hari", "30 hari"], x.market.rebound.map((r) => [r.symbol, pct(r.from_ath_pct, 0), chg(r.change_7d_pct), chg(r.change_30d_pct)])) + '<p class="note">Minimal 70% di bawah puncak. Bahan riset, bukan sinyal beli.</p></details>' : ""));

  /* LP */
  const lp = h.lp;
  put("lpcall", head("KEPUTUSAN RANGE LP", "green", lp.range ? badge(lp.range.toUpperCase(), lp.macro?.startsWith("WIDEN") ? "amber" : "green") : "") + (!lp.range ? lack("Keputusan range", "bond_regime") : "") + '<div class="exec-headline">' + esc(!lp.range ? "" : lp.conflict ? "Pakai " + lp.range.toLowerCase() + ". Volatilitas SOL lagi tenang, tapi bond regime stres, jadi yang dipakai yang lebih aman." : "Pakai " + lp.range.toLowerCase() + ", ikut bond regime: " + (d.bond.regime || "–") + ".") + '</div><a class="btn" href="#tools">Uji range di Tools →</a>');
  put("hacks", head("INSIDEN KEAMANAN", "red", x.flows.hacks_30d.count + " kejadian, " + money(x.flows.hacks_30d.usd) + " dalam 30 hari") + (x.flows.hacks.length ? table(["Terbesar 120 hari", "Rugi", "Tanggal"], [...x.flows.hacks].sort((a, b) => (b.amount_usd || 0) - (a.amount_usd || 0)).slice(0, 8).map((r) => [{ html: esc(r.name) + (r.technique ? "<br><small>" + esc(r.technique) + "</small>" : "") }, [money(r.amount_usd), "down"], day(r.ts)])) : none("Belum ada insiden keamanan tercatat dalam 120 hari.")));
  put("fees", head("FEE TERBESAR 7 HARI", "green", "dibanding minggu lalu") + (x.flows.fees.length ? table(["Protokol", "Fee 7 hari", "Berubah"], x.flows.fees.slice(0, 8).map((r) => [{ html: esc(r.name) + (ok(r.fees_30d) ? "<br><small>" + money((r.fees_30d * 365) / 30) + " setahun</small>" : "") }, money(r.fees_7d), chg(r.change_7d_pct)])) + '<p class="note">Setahun = fee 30 hari terakhir kalau jalannya tetap begini.</p>' : none("Data fee protokol 7 hari belum tersedia.")));
  const TIER = { besar: "Protokol besar", menengah: "Menengah", tinggi: "Risiko tinggi" }, safe = x.macro.TNX?.value;
  put("yields", head("BUNGA STABLECOIN", "green", "dana minimal $50 juta") + (x.flows.yields.length ? Object.entries(TIER).map(([k, name]) => { const rows = x.flows.yields.filter((r) => r.tier === k); return rows.length ? table([name, "Kini", "30 hari"], rows.slice(0, k === "besar" ? 6 : 3).map((r) => [{ html: link(r.url, r.project.replace(/-/g, " ") + " " + r.symbol, "tlink") + "<br><small>" + esc(r.chain) + " · " + money(r.tvl) + "</small>" }, [pct(r.apy).replace("+", ""), ok(safe) && r.apy < safe ? "warn" : ""], pct(r.apy_30d).replace("+", "")])) : ""; }).join("") +
    '<p class="note">' + (ok(safe) && x.flows.yields.some((r) => r.apy < safe) ? "Kuning = di bawah yield US 10Y (" + n(safe) + "%), jadi risikonya nggak dibayar. " : "") + "Kolom 30 hari itu rata-ratanya. Kalau bunga kini jauh di atasnya, biasanya sebentar. Ini daftar dari DefiLlama, bukan jaminan aman.</p>" : none("Data bunga stablecoin belum tersedia.")));
  put("tvl", head("DANA PROTOKOL NAIK 7 HARI", "blue", "dana minimal $75 juta") + (x.flows.tvl_movers.length ? table(["Protokol", "Dana", "7 hari"], x.flows.tvl_movers.filter((r) => r.change_7d_pct > 0).slice(0, 8).map((r) => [{ html: esc(r.name) + (r.listed_at && Date.now() / 1000 - r.listed_at < 180 * 86400 ? " " + badge("BARU", "blue") : "") + "<br><small>" + esc([r.category, r.chain].filter(Boolean).join(" · ")) + "</small>" }, money(r.tvl), chg(r.change_7d_pct)])) + '<p class="note">Dana bisa naik karena harga koinnya, bukan cuma setoran baru. Baru = tercatat kurang dari 180 hari.</p>' : none("Data kenaikan TVL protokol belum tersedia.")));

  /* Berita & sistem */
  put("predictions", head("PALING RAMAI DI POLYMARKET", "violet", "volume 24 jam") + (x.predictions.events.slice(0, 8).map((e) => '<div class="story">' + link(e.url, e.title, "") + '<div class="meta"><span>' + money(e.volume_24h) + "</span></div></div>").join("") || none("Belum ada pasar prediksi aktif.")));
  const cn = [...["BTC", "HYPE", "SOL"].map((k) => [k, DATA?.holdings?.[k]?.news]), ["NVDA", DATA?.nvda?.news]].filter(([, v]) => v?.items?.length);
  put("coinnews", head("SENTIMEN PER ASET", "green") + (cn.map(([k, v]) => '<div class="kv"><span><b style="color:var(--ink)">' + k + "</b> · " + v.items.length + " judul</span>" + badge(v.sentiment_label || "NEUTRAL", ["green", "red", "amber", "blue"].includes(v.sentiment_tone) ? v.sentiment_tone : "neutral") + "</div>").join("") || lack("Sentimen per aset", "news")));
  const ST = { ok: ["AMAN", "green"], warn: ["CEK", "amber"], fail: ["GAGAL", "red"], off: ["MATI", "neutral"] };
  put("checks", head("KUALITAS DATA", "green", x.health.live + "/" + x.health.total + " feed live") + h.checks.map((c) => { const [t, tone] = ST[c.status] || [c.status, "neutral"]; return '<div class="chk"><div>' + badge(t, tone) + "</div><div><b>" + esc(c.name) + "</b><br><small>" + esc(c.detail) + (c.fix ? "<br>" + esc(c.fix) : "") + "</small></div></div>"; }).join(""));
  put("sources", '<details class="fold"><summary>Rincian ' + x.health.total + " feed</summary>" + table(["Feed", "Status", "Umur"], Object.entries(x.health.sources).map(([k, v]) => [k, [v.status === "live" ? "live" : (v.status === "stale" ? "lama" : "mati") + (v.error ? " (" + v.error + ")" : ""), v.status === "live" ? "up" : "warn"], v.age_s == null ? "–" : Math.floor(v.age_s / 60) + " menit"])) + "</details>");
  news(); calc(); Term.hubChanged();
  /* Kartu desk ikut harga live dan riwayat harian, supaya nggak ada dua angka beda di satu halaman. */
  const key = JSON.stringify([["NVDA", "IHSG"].map((k) => x.charts?.[k]?.at(-1)?.ts), ["BTC", "HYPE", "SOL"].map((k) => x.tape[k]?.value)]);
  if (key !== drawnCharts) { drawnCharts = key; renderHoldings(); renderNvdaAndStocks(); renderIhsg(); }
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
  document.querySelectorAll("[data-filter]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.filter === filter)));
  put("news", rows.slice(0, limit).map(story).join("") || none(term || filter !== "ALL" ? "Nggak ada judul yang cocok dengan filter aktif." : "Belum ada judul berita masuk."));
  $("more").hidden = rows.length <= limit;
}
$("filters").onclick = (e) => { const btn = e.target.closest("[data-filter]"); if (btn) { filter = btn.dataset.filter; limit = 15; news(); } };
$("search").oninput = () => { limit = 15; news(); };
$("more").onclick = () => { limit += 15; news(); };

/* ---------- Tools ---------- */
const FORMS = ["t-dca", "t-range", "t-size"];
const saved = store.get("wire-tools", {});
for (const id of FORMS) for (const el of $(id).elements) {
  if (!el.name) continue;
  const v = saved[id + "." + el.name];
  if (v != null && v !== "") el.value = v;
  if (el.dataset.def) el.placeholder = el.dataset.def;
}
/* Kolom kosong berarti pakai angka live yang kelihatan sebagai placeholder. */
const live = (f, name, v) => { const el = f.elements[name]; el.dataset.def = ok(v) ? v : ""; el.placeholder = ok(v) ? String(+v.toPrecision(7)) : "isi manual"; };
const val = (f, name) => { const el = f.elements[name], v = el.value !== "" ? el.value : el.dataset.def; return v == null || v === "" ? NaN : Number(v); };
const out = (f, html) => { const o = f.querySelector(".out"); if (o.innerHTML !== html) o.innerHTML = html; };
const held = (sym) => data?.hub.holdings.find((h) => h.symbol === sym);
const sub = (t) => '<span class="muted">' + t + "</span>";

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
  const mine = Term.own(sym); if (mine?.avg) { live(f, "qty", mine.qty); live(f, "avg", mine.avg); }
  const fund = val(f, "fund"), fx = val(f, "fx"), now = Math.min(100, Math.max(0, val(f, "now")));
  if (mult === 0 && f.elements.fund.value === "") return out(f, '<span class="big down">Tranche 0</span>' + sub("Aturan v2 lagi nggak kasih jatah beli buat " + sym + "."));
  if (!(fund > 0) || !(fx > 0)) return out(f, none("Isi dana dan kurs dulu."));
  const orders = [["Sekarang", h.price, h.zones.length ? now : 100]], rest = (100 - now) / Math.max(1, h.zones.length);
  h.zones.forEach((z) => orders.push(["Limit Zona " + z.n, Math.min(h.price, (z.low + z.high) / 2), rest]));
  const rows = orders.filter((o) => o[2] > 0).map(([name, px, share]) => ({ name, px, idr: (fund * share) / 100, qty: (fund * share) / 100 / fx / px }));
  const q = rows.reduce((a, r) => a + r.qty, 0), cost = fund / fx, avg = cost / q;
  let more = "";
  const oq = val(f, "qty"), oa = val(f, "avg");
  if (oq > 0 && oa > 0) { const na = (oq * oa + cost) / (oq + q); more = "<p>Rata-rata lo dari " + usd(oa) + " jadi <b>" + usd(na) + "</b>" + (na > h.price ? ", butuh naik " + n((na / h.price - 1) * 100, 1) + "% buat balik modal." : ", sudah di bawah harga sekarang.") + "</p>"; }
  out(f, '<span class="big">' + n(q, 5) + " " + sym + "</span>" + sub("Rata-rata " + usd(avg) + " kalau semua order kena" + (ok(mult) ? ". Pengali v2: " + n(mult) + "×" : "")) + table(["Order", "Harga", "Dana"], rows.map((r) => [r.name, usd(r.px), rp(r.idr)])) + more);
}
function calcRange() {
  const f = $("t-range"), h = held(f.elements.asset.value);
  live(f, "vol", h?.vol_20d);
  const lo = val(f, "lo") / 100, hi = val(f, "hi") / 100, days = val(f, "days"), vol = val(f, "vol") / 100, fee = val(f, "fee") / 100;
  if (!(lo > 0 && lo < 1 && hi > 0 && days > 0 && vol > 0 && fee >= 0)) return out(f, none("Lengkapi isian. Batas bawah harus di bawah 100%."));
  const p = stay(lo, hi, vol, days), a = edge(lo, hi, "lo"), b = edge(lo, hi, "hi");
  let x = 0.005, y = 0.97; for (let i = 0; i < 40; i++) { const m = (x + y) / 2; stay(m, 1 / (1 - m) - 1, vol, days) >= 0.7 ? (y = m) : (x = m); }
  const w = (x + y) / 2, cover = fee > 0 ? -a.pnl / fee : Infinity;
  out(f, '<span class="big ' + (p >= 0.7 ? "up" : p >= 0.4 ? "warn" : "down") + '">' + n(p * 100, 0) + "% bertahan</span>" + sub("peluang harga nggak keluar range selama " + n(days, 1) + " hari") +
    table(["Kalau tembus", "Nilai", "vs pegang aset"], [["Batas bawah", [pct(a.pnl * 100), sign(a.pnl)], [pct(a.il * 100), sign(a.il)]], ["Batas atas", [pct(b.pnl * 100), sign(b.pnl)], [pct(b.il * 100), sign(b.il)]]]) +
    "<p>Fee nutup rugi batas bawah setelah <b>" + (ok(cover) ? n(cover, 0) + " hari" : "–") + "</b>" + (cover > days ? ", lebih lama dari rencana posisi." : ".") + " Buat peluang bertahan 70%, range-nya sekitar <b>-" + n(w * 100, 0) + "% sampai +" + n((1 / (1 - w) - 1) * 100, 0) + "%</b>.</p>" +
    (data.hub.lp.macro?.startsWith("WIDEN") ? '<p class="warn"><b>Bond regime lagi stres, pilih yang lebih lebar.</b></p>' : "") + '<p class="muted">Anggapan: harga bergerak acak tanpa arah dengan volatilitas tetap. Pergerakan ekstrem lebih sering terjadi di pasar asli.</p>');
}
function calcSize() {
  const f = $("t-size"), h = held(f.elements.asset.value);
  live(f, "entry", h?.price); live(f, "stop", h?.risk); live(f, "target", h?.reclaim);
  const cap = val(f, "cap"), risk = val(f, "risk") / 100, en = val(f, "entry"), st = val(f, "stop"), tg = val(f, "target");
  if (!(cap > 0 && risk > 0 && en > 0 && st > 0) || en === st) return out(f, none("Isi modal, risiko, entry, dan stop."));
  if (st > en) return out(f, none("Stop harus di bawah entry. Kalkulator ini buat posisi beli."));
  const dist = (en - st) / en, size = (cap * risk) / dist, used = Math.min(size, cap), loss = used * dist, rr = tg > en ? (tg - en) / (en - st) : NaN, dd = 1 - Math.pow(1 - loss / cap, 5);
  out(f, '<span class="big">' + usd(used) + "</span>" + sub(n(used / en, 5) + " " + esc(f.elements.asset.value) + ", " + n((used / cap) * 100, 0) + "% modal") + '<div style="margin-top:8px"></div>' + kv("Rugi kalau kena stop", usd(-loss) + " (stop -" + n(dist * 100, 1) + "%)") +
    kv("Untung per risiko", ok(rr) ? n(rr, 1) + "×" : "–", rr >= 2 ? "up" : rr < 1.5 ? "warn" : "") + kv("Win rate minimal impas", ok(rr) ? n(100 / (1 + rr), 0) + "%" : "–") + kv("Rugi 5× beruntun", "-" + n(dd * 100, 1) + "%, butuh +" + n((dd / (1 - dd)) * 100, 1) + "%") +
    (size > cap ? "<p>Hitungan risiko minta " + usd(size) + ", tapi dibatasi sebesar modal lo.</p>" : "") + (ok(rr) && rr < 1.5 ? '<p class="warn"><b>Target kurang jauh dibanding stop. Tunggu entry lebih rendah.</b></p>' : ""));
}
function calc() { if (!data) return; calcDca(); calcRange(); calcSize(); }
for (const id of FORMS) {
  $(id).onsubmit = (e) => e.preventDefault();
  $(id).oninput = (e) => {
    const f = $(id);
    if (e.target.name === "asset") for (const el of f.elements) if (["fund", "now", "qty", "avg", "vol", "entry", "stop", "target"].includes(el.name)) el.value = "";
    const all = store.get("wire-tools", {});
    for (const el of f.elements) if (el.name) all[id + "." + el.name] = el.value;
    store.set("wire-tools", all); calc();
  };
}

/* ---------- Perintah ---------- */
const plain = (x, full) => {
  const h = x.hub, s = h.stance, ex = DATA?.conclusions?.executive;
  const L = ["# The Wire, " + clock(x.generated_at), "", ...(ex ? [ex.posture + ". " + ex.headline, ""] : []), "Makro: " + s.label + " (skor " + s.score + "). " + s.headline, "", "## Perlu dicek", ...h.actions.map((a) => "- [" + a.severity + "] " + a.title + ". " + a.why + (a.do ? " " + a.do : "")), "", "## Posisi", ...h.holdings.map((r) => "- " + r.symbol + " " + usd(r.price) + " (" + pct(r.change_24h) + " 24 jam), " + r.where + (r.mult == null ? "" : ", " + multText(r)))];
  if (full) L.push("", "## Playbook", ...(ex?.playbook || []).map((p) => "- " + p.label + ": " + p.text), "", "## Pendorong", ...h.drivers.map((r) => "- " + r.name + ": " + (r.value ?? "–") + ", " + r.read), "", "## Analisa", ...h.reads.map((r) => "- " + r.title + ". " + r.text), "", "## LP", "- " + (h.lp.range || "–"), ...h.venues.map((v) => "- " + v.name + ": " + v.status + (v.headline_only ? " (cuma dari headline)" : "")), "", "## Berita", ...mine().slice(0, 8).map((r) => "- " + r.title + " (" + r.sources.join(", ") + ")"), "", "## Kualitas data", ...h.checks.map((c) => "- " + c.name + ": " + c.status + ". " + c.detail));
  return L.join("\n");
};
async function copy(text) {
  try { await navigator.clipboard.writeText(text); } catch {
    /* http lewat Tailscale bukan secure context, jadi clipboard API nggak ada. */
    const t = document.createElement("textarea"); t.value = text; t.style.cssText = "position:fixed;top:0;opacity:0"; document.body.append(t); t.select();
    const done = document.execCommand("copy"); t.remove(); if (!done) { toast("Browser menolak akses clipboard"); return false; }
  }
  toast("Tersalin"); return true;
}
const run = { context: () => data ? copy(plain(data, true)) : toast("Data belum siap"), digest: () => data ? copy(plain(data, false)) : toast("Data belum siap") };
document.addEventListener("click", (e) => { const b = e.target.closest("[data-do]"); if (b) run[b.dataset.do]?.(); });
const jump = (tab, id) => () => goTab(tab, id);
const COMMANDS = [
  ...[...document.querySelectorAll("[data-tab]")].map((a, i) => [a.textContent, String(i + 1), jump(a.dataset.tab)]),
  ["Stress test portofolio", "tool", jump("tools", "sec-harness")], ["Simulasi harta lo (SIM)", "terminal", () => Term.go("SIM")], ["Asimetri, batas rugi dan target (ASIM)", "terminal", () => Term.go("ASIM")], ["Aliran dana (FLOW)", "terminal", () => Term.go("FLOW")], ["LP lawan HODL (LPH)", "terminal", () => Term.go("LPH")], ["Rotasi aset (RRG)", "terminal", () => Term.go("RRG")], ["Hitung tranche DCA", "tool", jump("tools", "t-dca")], ["Uji range LP", "tool", jump("tools", "t-range")], ["Hitung ukuran posisi", "tool", jump("tools", "t-size")],
  ["Scanner pool", "LP", jump("lp", "sec-lp")], ["Venue safety", "LP", jump("lp", "sec-venue-safety")], ["Forex Factory", "makro", jump("makro", "sec-macro")], ["Arus ETF BTC", "makro", jump("makro", "sec-etf")], ["NVDA & earnings", "aset", jump("aset", "sec-stocks")],
  ["Tambah catalyst", "aksi", () => openModal("catModal")], ["Salin konteks buat agent", "aksi", run.context], ["Salin ringkasan pendek", "aksi", run.digest], ["Refresh semua data", "aksi", () => triggerRefresh()], ["Kirim ringkasan ke Telegram", "aksi", () => testTelegram()], ["Ganti tema", "aksi", () => toggleTheme()],
  ["Pengaturan", "buka", () => openModal("settingsModal")], ["Chart workstation", "buka", () => (location.href = "/dashboard")], ["LP Pulse", "buka", () => (location.href = "/lp-pulse")],
];
let picked = 0, hits = [];
function commands() {
  const t = $("q").value.trim().toLowerCase(); hits = [...Term.suggest(t), ...COMMANDS.filter((c) => c[0].toLowerCase().includes(t)), ...Term.lookup($("q").value)]; picked = Math.max(0, Math.min(picked, hits.length - 1));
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
  if (e.key === "Escape") document.querySelectorAll(".modal-backdrop.open").forEach((m) => m.classList.remove("open"));
  if (STATIC_MODE || document.querySelector(".modal-backdrop.open")) return;
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); if (!$("palette").open) openPalette(); return; }
  if (e.metaKey || e.ctrlKey || e.altKey || $("palette").open || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
  if (e.key === "/") { e.preventDefault(); openPalette(); }
  const tab = document.querySelectorAll("[data-tab]")[+e.key - 1]; if (tab && /^[1-9]$/.test(e.key)) location.hash = tab.dataset.tab;
});

/* ---------- Sistem ---------- */
async function system() {
  try {
    const list = (await (await grab("/api/wire/services", {}, 15000)).json()).services;
    put("services", list.map((s) => '<div class="svc"><span><b>' + esc(s.name) + "</b><br><small>" + esc(s.role) + ", port " + esc(s.port) + "</small></span>" + (s.up ? '<a class="btn" target="_blank" rel="noopener" href="http://' + esc(location.hostname) + ":" + esc(s.port) + '">Buka →</a>' : badge("MATI")) + "</div>").join(""));
  } catch { put("services", none("Status aplikasi gagal dibaca.")); }
  try {
    const a = await (await grab("/api/widget/agy", {}, 15000)).json();
    put("agy", a.available ? kv("Update terakhir", ok(a.age_min) ? a.age_min + " menit lalu" : "–") + kv("Sesi jalan", n(a.counts?.running, 0)) + kv("Butuh perhatian", n(a.counts?.needsAttention, 0), a.counts?.needsAttention ? "warn" : "") + (a.tasks ? kv("Task terbuka", n(a.tasks.open, 0)) : "") + (a.health?.banner ? kv("Kondisi", a.health.banner) : "") : none("Belum ada data dari agy-office di mesin ini."));
  } catch { put("agy", none("Status agent gagal dibaca.")); }
  try {
    const h = Object.entries((await (await grab("/api/term/health", {}, 15000)).json()).sources);
    put("termsrc", h.length ? h.map(([k, v]) => '<div class="svc"><span><b>' + esc(k) + "</b><br><small>" + (v.ok_at ? "berhasil " + esc(ago(v.ok_at)) + (ok(v.ms) ? ", " + v.ms + " ms" : "") : "belum pernah berhasil") + "</small></span>" + badge(v.error ? v.error : "LIVE", v.error ? "amber" : "green") + "</div>").join("") : none("Belum ada yang ditarik. Buka tab Terminal dulu."));
  } catch { put("termsrc", none("Status sumber terminal gagal dibaca.")); }
}

let timer, seq = 0;
async function load() {
  if (STATIC_MODE) return;
  const ticket = ++seq; clearTimeout(timer); let delay = 30000;
  if (!data) renderSkeletons();
  try {
    const r = await grab("/api/wire"); if (!r.ok) throw Error();
    const x = await r.json(); if (ticket !== seq) return;
    render(x); if (x.refreshing || !x.hub.ready) delay = 2500;
  } catch (e) {
    if (ticket === seq) setNotice(data ? "Server nggak menjawab. Menampilkan data terakhir." : "Server belum menjawab. Dicoba lagi otomatis.", true, true);
  } finally { if (ticket === seq) timer = setTimeout(load, document.hidden ? 300000 : delay); }
}
async function refresh() { const r = await grab("/api/wire/refresh", { method: "POST" }); if (r.ok) await load(); }
document.addEventListener("visibilitychange", () => { if (!document.hidden) load(); });
const holding = (s) => data?.hub.holdings.find((h) => h.symbol === s), coin = (s) => data?.market.coins?.find((c) => c.symbol === s.toUpperCase());
const newsOf = (s) => (data?.news || []).filter((r) => r.assets.includes(s) || (r.mine || []).includes("Posisi " + s));
const headlines = (q) => { const k = q.toLowerCase(); return (data?.news || []).filter((r) => (" " + r.title.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ") + " ").includes(" " + k + " ")); };
const forget = (prefix) => Object.keys(drawn).forEach((k) => k.startsWith(prefix) && delete drawn[k]);
return { ui: { forget, usd, money, pct, n, sign, badge, table, none, head, ago, put, story, copy }, holding, coin, news: newsOf, headlines, recalc: calc, quoteIdr: () => data?.tape?.USDIDR?.value, load, refresh, system, toast, series, quote: (k) => data?.tape[k], redraw: () => { if (data) render(data); } };
})();
"""
