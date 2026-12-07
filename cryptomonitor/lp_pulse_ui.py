"""Dedicated `/lp-pulse` Dark Editorial Poster UI (Liquid Fleet aesthetic) for Solana, Elysium & Robinhood Chain."""

from __future__ import annotations

import json
from typing import Any


def render_lp_pulse_html(
    initial_snapshot: dict[str, Any] | None = None,
    *,
    static_mode: bool = False,
) -> str:
    payload_json = (
        json.dumps(initial_snapshot, ensure_ascii=False).replace("</", "<\\/")
        if initial_snapshot is not None
        else "null"
    )
    static_flag = "true" if static_mode else "false"
    return f"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>LP Pulse · 3-Chain Census (Solana · Elysium · Robinhood)</title>
<style>
  :root {{
    --bg: #080B13;
    --bg-aura: radial-gradient(ellipse 80% 55% at 50% -10%, rgba(79,70,229,0.22) 0%, rgba(15,23,42,0.55) 45%, #080B13 100%);
    --card: rgba(16, 21, 34, 0.86);
    --card-border: rgba(148, 163, 184, 0.14);
    --card-inner: rgba(255, 255, 255, 0.03);
    --ink: #F1F5F9;
    --ink-2: #94A3B8;
    --ink-3: #64748B;
    --gold: #F0B956;
    --gold-dim: rgba(240, 185, 86, 0.14);
    --gold-bd: rgba(240, 185, 86, 0.34);
    --green: #34D399;
    --green-bar: linear-gradient(90deg, #059669 0%, #34D399 100%);
    --red: #F87171;
    --indigo-bar: linear-gradient(90deg, #4F46E5 0%, #6366F1 55%, #38BDF8 100%);
    --amber-bar: linear-gradient(90deg, #B45309 0%, #F0B956 100%);
    --font: -apple-system, BlinkMacSystemFont, "Inter", "SF Pro Display", "Segoe UI", Roboto, sans-serif;
    --mono: ui-monospace, "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; min-height: 100vh; color: var(--ink);
    background: var(--bg-aura); background-color: var(--bg);
    font-family: var(--font); font-size: 13.5px; line-height: 1.45;
    -webkit-font-smoothing: antialiased;
  }}
  a {{ color: inherit; text-decoration: none; }}
  .mono {{ font-family: var(--mono); font-variant-numeric: tabular-nums; }}
  .pos {{ color: var(--green); }} .neg {{ color: var(--red); }} .gold {{ color: var(--gold); }} .muted {{ color: var(--ink-3); }}

  /* Top Control Bar (hidden cleanly in Poster Mode) */
  .toolbar {{
    position: sticky; top: 0; z-index: 40;
    background: rgba(8, 11, 19, 0.85); backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--card-border);
  }}
  .toolbar-inner {{
    max-width: 1240px; margin: 0 auto; padding: 10px 20px;
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  }}
  .tb-group {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
  .seg {{
    display: inline-flex; background: rgba(255,255,255,0.05);
    border: 1px solid var(--card-border); border-radius: 10px; padding: 3px; gap: 2px;
  }}
  .seg button {{
    border: 0; background: transparent; color: var(--ink-2);
    padding: 5px 12px; border-radius: 7px; font-size: 12px; font-weight: 700; cursor: pointer;
    transition: background 0.14s, color 0.14s;
  }}
  .seg button.active {{
    background: rgba(240,185,86,0.18); color: var(--gold);
    box-shadow: inset 0 0 0 1px rgba(240,185,86,0.35);
  }}
  .btn {{
    border: 1px solid var(--card-border); background: rgba(255,255,255,0.05); color: var(--ink);
    padding: 6px 11px; border-radius: 9px; font-size: 12px; font-weight: 600; cursor: pointer;
    display: inline-flex; align-items: center; gap: 6px;
  }}
  .btn:hover {{ background: rgba(255,255,255,0.1); }}
  .btn-gold {{ background: var(--gold-dim); border-color: var(--gold-bd); color: var(--gold); }}
  .btn-spin {{ animation: spin 0.9s linear infinite; }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}

  body.poster-mode .toolbar {{ display: none; }}
  body.poster-mode .exec-strip {{ display: none; }}
  .poster-exit {{
    display: none; position: fixed; top: 12px; right: 16px; z-index: 60;
    background: rgba(16,21,34,0.92); border: 1px solid var(--gold-bd); color: var(--gold);
    padding: 6px 12px; border-radius: 9px; font-size: 12px; font-weight: 700; cursor: pointer;
  }}
  body.poster-mode .poster-exit {{ display: inline-flex; }}

  /* Poster Container */
  .poster-wrap {{
    max-width: 1240px; margin: 0 auto; padding: 24px 22px 26px;
  }}
  .poster-head {{
    display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 14px;
    margin-bottom: 22px;
  }}
  .ph-left .brand {{ font-size: 16px; font-weight: 800; letter-spacing: -0.01em; color: var(--ink); }}
  .ph-left .sub {{ font-size: 12px; color: var(--ink-3); font-family: var(--mono); margin-top: 2px; }}
  .ph-center {{ text-align: center; }}
  .ph-title {{ font-size: 40px; font-weight: 900; letter-spacing: -0.03em; line-height: 1.05; }}
  .ph-title span {{ color: var(--gold); }}
  .ph-subtitle {{ font-size: 13.5px; color: var(--ink-2); margin-top: 6px; }}
  .ph-right {{ text-align: right; }}
  .ph-date {{ font-size: 20px; font-weight: 800; color: var(--gold); letter-spacing: -0.01em; }}
  .ph-span {{ font-size: 11.5px; color: var(--ink-3); font-family: var(--mono); margin-top: 3px; }}

  /* 3-Column Liquid Fleet Grid */
  .pulse-grid {{
    display: grid; grid-template-columns: 0.92fr 1.26fr 1.08fr; gap: 16px; align-items: stretch;
  }}
  .pcard {{
    background: var(--card); border: 1px solid var(--card-border);
    border-radius: 16px; padding: 20px 20px 18px;
    display: flex; flex-direction: column; justify-content: space-between;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
  }}
  .kicker {{
    font-size: 11px; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase;
    color: var(--ink-2); margin-bottom: 12px;
  }}

  /* Left Card: Activity */
  .hero-num {{
    font-size: 54px; font-weight: 900; color: var(--gold); letter-spacing: -0.03em;
    line-height: 1.0; font-family: var(--mono);
  }}
  .hero-sub {{ font-size: 13px; color: var(--ink-2); margin-top: 6px; margin-bottom: 18px; }}
  .act-grid {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 16px 14px;
    padding: 14px 0 18px; border-top: 1px solid rgba(148,163,184,0.1);
    border-bottom: 1px solid rgba(148,163,184,0.1);
  }}
  .act-val {{ font-size: 24px; font-weight: 800; font-family: var(--mono); line-height: 1.1; }}
  .act-lbl {{ font-size: 12px; color: var(--ink-2); margin-top: 3px; }}
  .act-prev {{ font-size: 11px; color: var(--ink-3); font-family: var(--mono); margin-top: 1px; }}

  .setup-block {{ margin-top: 16px; }}
  .setup-bar {{
    height: 14px; border-radius: 7px; overflow: hidden; display: flex; gap: 2px;
    background: rgba(255,255,255,0.06); margin: 8px 0 10px;
  }}
  .setup-seg {{ height: 100%; border-radius: 3px; }}
  .setup-legend {{ display: flex; flex-wrap: wrap; gap: 6px 12px; font-size: 11.5px; color: var(--ink-2); }}
  .setup-dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 5px; vertical-align: -0.5px; }}
  .setup-foot {{
    margin-top: 12px; padding-top: 10px; border-top: 1px solid rgba(148,163,184,0.1);
    display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap;
    font-size: 12px; font-family: var(--mono); color: var(--ink-2);
  }}
  .setup-foot strong {{ color: var(--ink); }}

  /* Center Card: Hold Time Pays + Range Depth/Width */
  .tbl-head {{
    display: grid; grid-template-columns: 108px 1fr 56px 76px; gap: 10px; align-items: center;
    font-size: 10px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ink-3);
    margin-bottom: 7px;
  }}
  .tbl-head .r {{ text-align: right; }}
  .bar-row {{
    display: grid; grid-template-columns: 108px 1fr 56px 76px; gap: 10px; align-items: center;
    padding: 5px 0; font-size: 12.5px;
  }}
  .bar-lbl {{ color: var(--ink); font-weight: 500; white-space: nowrap; }}
  .bar-track {{
    position: relative; height: 18px; border-radius: 5px; background: rgba(255,255,255,0.04);
    overflow: visible;
  }}
  .bar-fill-hold {{ height: 100%; border-radius: 5px; background: var(--indigo-bar); min-width: 4px; }}
  .bar-fill-range {{ height: 100%; border-radius: 5px; background: var(--green-bar); min-width: 4px; }}
  .prev-tick {{
    position: absolute; top: -3px; bottom: -3px; width: 2px; background: #FFFFFF;
    border-radius: 1px; box-shadow: 0 0 6px rgba(255,255,255,0.65);
  }}
  .num-r {{ text-align: right; font-family: var(--mono); font-weight: 700; font-size: 12.5px; white-space: nowrap; }}
  .delta-tiny {{ font-size: 10.5px; margin-left: 3px; }}
  .range-legend {{ font-size: 11px; color: var(--ink-3); margin-top: 8px; font-family: var(--mono); }}
  .gold-insight {{
    margin-top: 16px; padding-top: 14px; border-top: 1px solid rgba(148,163,184,0.12);
    color: var(--gold); font-size: 14.5px; font-weight: 700; line-height: 1.42;
  }}

  /* Right Card: Most Opened Pools + 5-Day Chart */
  .pool-item {{ margin-bottom: 13px; }}
  .pool-top {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }}
  .pool-name {{ font-size: 15px; font-weight: 800; letter-spacing: -0.01em; }}
  .pool-name:hover {{ color: var(--gold); }}
  .pool-stat {{ font-size: 12px; font-family: var(--mono); color: var(--ink-2); white-space: nowrap; }}
  .pool-badges {{ display: flex; gap: 6px; align-items: center; flex-wrap: wrap; margin: 5px 0 6px; }}
  .pill {{
    font-size: 10.5px; font-family: var(--mono); font-weight: 700;
    padding: 2px 7px; border-radius: 5px; background: rgba(255,255,255,0.06);
    border: 1px solid rgba(148,163,184,0.18); color: var(--ink-2);
  }}
  .pill-gold {{ background: var(--gold-dim); border-color: var(--gold-bd); color: var(--gold); }}
  .pill-audit {{ background: rgba(139,92,246,0.16); border-color: rgba(167,139,250,0.4); color: #C4B5FD; }}
  .pool-bar-track {{ height: 5px; border-radius: 99px; background: rgba(255,255,255,0.06); overflow: hidden; }}
  .pool-bar-fill {{ height: 100%; border-radius: 99px; background: var(--amber-bar); }}

  .days5-box {{ margin-top: 14px; padding-top: 14px; border-top: 1px solid rgba(148,163,184,0.12); }}
  .days5-grid {{
    display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; align-items: end;
    height: 78px; margin-top: 10px;
  }}
  .d5-col {{ display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; gap: 5px; }}
  .d5-bar {{ width: 100%; border-radius: 5px 5px 2px 2px; background: linear-gradient(180deg, #6366F1 0%, #4338CA 100%); min-height: 4px; }}
  .d5-bar.today {{ background: linear-gradient(180deg, #F5C66B 0%, #D9962B 100%); }}
  .d5-val {{ font-size: 11px; font-family: var(--mono); color: var(--ink-2); }}
  .d5-note {{ font-size: 11px; color: var(--ink-3); margin-top: 10px; line-height: 1.38; }}

  /* Poster Footer */
  .poster-foot {{
    margin-top: 16px; display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    font-size: 11.5px; color: var(--ink-3);
  }}

  /* Actionable Indonesian Strip */
  .exec-strip {{
    max-width: 1240px; margin: 0 auto 30px; padding: 0 22px;
  }}
  .exec-card {{
    background: rgba(16,21,34,0.72); border: 1px solid var(--card-border); border-left: 3px solid var(--gold);
    border-radius: 13px; padding: 14px 18px;
    display: flex; flex-direction: column; gap: 8px;
  }}
  .exec-head {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }}
  .exec-list {{ margin: 0; padding-left: 18px; color: var(--ink); font-size: 13px; display: flex; flex-direction: column; gap: 4px; }}

  /* Modal */
  .modal-backdrop {{
    position: fixed; inset: 0; background: rgba(4, 6, 12, 0.72);
    display: none; align-items: center; justify-content: center; z-index: 80; padding: 16px;
  }}
  .modal-backdrop.open {{ display: flex; }}
  .modal {{
    background: #111827; border: 1px solid var(--card-border); border-radius: 14px;
    max-width: 540px; width: 100%; padding: 20px; box-shadow: 0 24px 60px rgba(0,0,0,0.55);
  }}
  .modal h3 {{ margin: 0 0 12px; font-size: 15.5px; display: flex; justify-content: space-between; align-items: center; }}
  .field {{ margin-bottom: 11px; }}
  .field label {{ display: block; font-size: 11.5px; font-weight: 700; color: var(--ink-2); margin-bottom: 4px; }}
  .field input, .field textarea {{
    width: 100%; padding: 8px 10px; border-radius: 8px;
    border: 1px solid var(--card-border); background: #0B101B; color: var(--ink);
    font-family: var(--mono); font-size: 12px;
  }}
  .modal-actions {{ display: flex; justify-content: flex-end; gap: 8px; margin-top: 14px; }}

  .empty-banner {{
    background: rgba(240,185,86,0.08); border: 1px dashed var(--gold-bd);
    border-radius: 11px; padding: 12px 15px; margin-bottom: 16px;
    font-size: 12.5px; color: var(--ink); display: none;
  }}
  .empty-banner.show {{ display: block; }}

  @media (max-width: 1020px) {{
    .pulse-grid {{ grid-template-columns: 1fr; }}
    .poster-head {{ grid-template-columns: 1fr; text-align: left; }}
    .ph-center, .ph-right {{ text-align: left; }}
  }}
</style>
</head>
<body>
<button class="poster-exit" onclick="togglePosterMode()">✕ Exit Poster Mode</button>

<header class="toolbar">
  <div class="toolbar-inner">
    <div class="tb-group">
      <a class="btn" id="btnBackDesk" href="/">← Briefing Desk</a>
      <div class="seg" role="tablist" aria-label="Chain">
        <button id="tab-solana" class="active" onclick="setChain('solana')">Solana DLMM</button>
        <button id="tab-elysium" onclick="setChain('elysium')">Elysium</button>
        <button id="tab-rh" onclick="setChain('rh')">Robinhood Chain</button>
      </div>
      <div class="seg" role="tablist" aria-label="Window">
        <button id="win-24" class="active" onclick="setWindow(24)">24H</button>
        <button id="win-168" onclick="setWindow(168)">7D</button>
      </div>
    </div>
    <div class="tb-group">
      <button class="btn btn-gold" id="btnSync" onclick="syncCensus()"><span id="syncIcon">↻</span> Sync Census</button>
      <button class="btn" onclick="togglePosterMode()">📷 Poster Mode</button>
      <button class="btn" id="btnSettings" onclick="openSettings()">⚙ Helius / Wallets</button>
    </div>
  </div>
</header>

<main class="poster-wrap" id="posterCanvas">
  <div class="empty-banner" id="emptyBanner"></div>

  <div class="poster-head">
    <div class="ph-left">
      <div class="brand" id="phBrand">BOJJIFOMO · LP Fleet</div>
      <div class="sub" id="phSource">3-chain on-chain LP census</div>
    </div>
    <div class="ph-center">
      <div class="ph-title">LP <span>Pulse</span></div>
      <div class="ph-subtitle" id="phSubtitle">What active LPs did in 24 hours</div>
    </div>
    <div class="ph-right">
      <div class="ph-date" id="phDate">–</div>
      <div class="ph-span" id="phSpan">–</div>
    </div>
  </div>

  <section class="pulse-grid">
    <!-- Left Card: ACTIVITY -->
    <div class="pcard">
      <div>
        <div class="kicker">ACTIVITY</div>
        <div class="hero-num" id="actHero">–</div>
        <div class="hero-sub" id="actHeroSub">positions opened</div>
        <div class="act-grid" id="actGrid"></div>
      </div>
      <div class="setup-block">
        <div class="kicker" style="margin-bottom:4px;">HOW THEY SET UP</div>
        <div class="setup-bar" id="setupBar"></div>
        <div class="setup-legend" id="setupLegend"></div>
        <div class="setup-foot" id="setupFoot"></div>
      </div>
    </div>

    <!-- Center Card: HOLD TIME PAYS + RANGE DEPTH/WIDTH -->
    <div class="pcard">
      <div>
        <div class="kicker">HOLD TIME PAYS</div>
        <div class="tbl-head"><span></span><span></span><span class="r">GREEN</span><span class="r">MEDIAN GAIN</span></div>
        <div id="holdRows"></div>

        <div class="kicker" id="rangeTitle" style="margin-top:20px;">RANGE DEPTH BELOW PRICE</div>
        <div class="tbl-head"><span></span><span></span><span class="r">GREEN</span><span class="r">OPENS</span></div>
        <div id="rangeRows"></div>
        <div class="range-legend">| marker and ▲▼ = vs previous window (points)</div>
      </div>
      <div class="gold-insight" id="goldInsight">–</div>
    </div>

    <!-- Right Card: MOST OPENED POOLS + 5-DAY OPENS -->
    <div class="pcard">
      <div>
        <div class="kicker" id="poolsTitle">MOST OPENED POOLS · 24 H</div>
        <div id="poolsList"></div>
      </div>
      <div class="days5-box">
        <div class="kicker" style="margin-bottom:4px;">POSITIONS OPENED · LAST 5 DAYS</div>
        <div class="days5-grid" id="days5Grid"></div>
        <div class="d5-note">Pools ranked by unique LPs who opened.<br>Observation, not a buy signal.</div>
      </div>
    </div>
  </section>

  <footer class="poster-foot">
    <div>Atomic bots &amp; launch lockers removed · medians · valued closes only</div>
    <div class="mono" id="phFootRight">3-Chain LP Census · Information, not advice</div>
  </footer>
</main>

<section class="exec-strip">
  <div class="exec-card">
    <div class="exec-head">
      <div class="kicker" style="margin:0;color:var(--gold);">KESIMPULAN EKSEKUSI LP &amp; STATUS CENSUS</div>
      <div class="mono muted" style="font-size:11.5px;" id="rpcMeter">–</div>
    </div>
    <ul class="exec-list" id="execList"></ul>
  </div>
</section>

<!-- Settings Modal -->
<div class="modal-backdrop" id="setModal" onclick="if(event.target===this)closeSettings()">
  <div class="modal">
    <h3><span>Konfigurasi LP Pulse · Helius RPC &amp; Local DB</span><button class="btn" style="padding:3px 8px;" onclick="closeSettings()">✕</button></h3>
    <div class="field">
      <label>Helius RPC URL (Solana Opsi B — auto-baca dlmm-flip-terminal/.env jika kosong)</label>
      <input id="inHelius" type="password" placeholder="https://mainnet.helius-rpc.com/?api-key=… (biarkan kosong jika tidak ubah)">
      <div class="muted" style="font-size:11px;margin-top:3px;" id="heliusStatusHint"></div>
    </div>
    <div class="field">
      <label>Watchlist Smart-LP Solana tambahan (pisah koma, opsional)</label>
      <textarea id="inSolWallets" rows="2" placeholder="WalletPubkey1, WalletPubkey2"></textarea>
    </div>
    <div class="field">
      <label>Dune Analytics Hook (opsional — untuk full-chain Solana SQL census)</label>
      <div style="display:grid;grid-template-columns:1.3fr 0.7fr;gap:8px;">
        <input id="inDuneKey" type="password" placeholder="Dune API Key (opsional)">
        <input id="inDuneId" placeholder="Query ID">
      </div>
    </div>
    <div class="field">
      <label>Override wallets.db lokal Mac mini (opsional — auto-detect)</label>
      <input id="inElyDb" placeholder="~/Projects/src/elysium-wallet-finder/data/wallets.db">
      <input id="inRhDb" placeholder="~/Projects/src/Capstone1/rh_wallet_finder/data/wallets.db" style="margin-top:6px;">
    </div>
    <div class="modal-actions">
      <button class="btn" onclick="closeSettings()">Batal</button>
      <button class="btn btn-gold" onclick="savePulseSettings()">Simpan &amp; Sync</button>
    </div>
  </div>
</div>

<script>
const STATIC_MODE = {static_flag};
let DATA = {payload_json};
let CHAIN = localStorage.getItem('lp_pulse_chain') || 'solana';
let WINDOW_H = Number(localStorage.getItem('lp_pulse_win') || 24);

function esc(s) {{ return String(s ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c])); }}
function fmtPct(v, d=2) {{ if (v == null || isNaN(v)) return '–'; return (v > 0 ? '+' : '') + Number(v).toFixed(d) + '%'; }}
function fmtIntPct(v) {{ if (v == null || isNaN(v)) return '–'; return Math.round(v) + '%'; }}

function setChain(ch) {{
  CHAIN = ch;
  localStorage.setItem('lp_pulse_chain', ch);
  for (const k of ['solana','elysium','rh']) {{
    const el = document.getElementById('tab-' + k);
    if (el) el.classList.toggle('active', k === ch);
  }}
  render();
}}
async function setWindow(w) {{
  WINDOW_H = w;
  localStorage.setItem('lp_pulse_win', String(w));
  document.getElementById('win-24').classList.toggle('active', w === 24);
  document.getElementById('win-168').classList.toggle('active', w === 168);
  if (!STATIC_MODE) {{
    await fetchPulse(w);
  }} else {{
    render();
  }}
}}
function togglePosterMode() {{ document.body.classList.toggle('poster-mode'); }}
function openSettings() {{
  if (STATIC_MODE) {{ alert('Mode static preview. Jalankan server Mac mini (`python3 -m cryptomonitor serve`) untuk mengubah Helius RPC & DB path.'); return; }}
  const s = DATA?.settings || {{}};
  document.getElementById('inHelius').value = '';
  document.getElementById('heliusStatusHint').textContent = 'Status saat ini: ' + (s.helius_label || '–');
  document.getElementById('inSolWallets').value = s.solana_fleet_wallets || '';
  document.getElementById('inDuneKey').value = '';
  document.getElementById('inDuneId').value = s.dune_query_id || '';
  document.getElementById('inElyDb').value = s.elysium_wallet_db || '';
  document.getElementById('inRhDb').value = s.rh_wallet_db || '';
  document.getElementById('setModal').classList.add('open');
}}
function closeSettings() {{ document.getElementById('setModal').classList.remove('open'); }}

function render() {{
  if (!DATA || !DATA.chains) return;
  const c = DATA.chains[CHAIN] || DATA.chains.solana;
  if (!c) return;
  const act = c.activity || {{}};
  const sm = c.source_meta || {{}};

  document.getElementById('phBrand').textContent = (DATA.settings?.desk_brand || 'BOJJIFOMO') + ' · ' + c.chain_name;
  document.getElementById('phSource').textContent = sm.mode || 'LP CENSUS';
  document.getElementById('phSubtitle').textContent = c.subtitle || '';
  document.getElementById('phDate').textContent = c.date_badge || '–';
  document.getElementById('phSpan').textContent = c.window_span || '';

  const banner = document.getElementById('emptyBanner');
  if (!c.available) {{
    banner.classList.add('show');
    banner.innerHTML = `<strong>${{esc(c.chain_name)}}:</strong> ${{esc(sm.note || 'Belum ada data posisi untuk jendela ini.')}}`;
  }} else {{
    banner.classList.remove('show');
  }}

  // Left: Activity
  document.getElementById('actHero').textContent = act.positions_opened_label ?? '0';
  const dPct = act.opened_delta_pct;
  const dHtml = dPct != null ? ` · <span class="${{dPct >= 0 ? 'pos' : 'neg'}} mono">${{dPct >= 0 ? '+' : ''}}${{dPct.toFixed(1)}}%</span> vs prev` : '';
  document.getElementById('actHeroSub').innerHTML = `positions opened${{dHtml}}`;

  const grCls = (act.closed_green_pct ?? 0) >= 55 ? 'pos' : ((act.closed_green_pct ?? 0) > 0 ? 'gold' : 'muted');
  const mgCls = (act.median_gain_pct ?? 0) > 0 ? 'pos' : ((act.median_gain_pct ?? 0) < 0 ? 'neg' : 'muted');
  document.getElementById('actGrid').innerHTML = `
    <div>
      <div class="act-val">${{(act.active_lps ?? 0).toLocaleString('en-US')}}</div>
      <div class="act-lbl">active LPs</div>
      <div class="act-prev">vs ${{(act.active_lps_prev ?? 0).toLocaleString('en-US')}}</div>
    </div>
    <div>
      <div class="act-val">${{esc(act.closed_label ?? '0')}}</div>
      <div class="act-lbl">closed</div>
      <div class="act-prev">vs ${{esc(act.closed_prev_label ?? '0')}}</div>
    </div>
    <div>
      <div class="act-val ${{grCls}}">${{fmtIntPct(act.closed_green_pct)}}</div>
      <div class="act-lbl">closed green</div>
      <div class="act-prev">vs ${{fmtIntPct(act.closed_green_prev)}}</div>
    </div>
    <div>
      <div class="act-val ${{mgCls}}">${{fmtPct(act.median_gain_pct, 2)}}</div>
      <div class="act-lbl">median gain</div>
      <div class="act-prev">vs ${{fmtPct(act.median_gain_prev, 2)}}</div>
    </div>
    <div>
      <div class="act-val">${{esc(act.median_hold_label || '–')}}</div>
      <div class="act-lbl">median hold</div>
      <div class="act-prev">vs ${{esc(act.median_hold_prev_label || '–')}}</div>
    </div>
    <div>
      <div class="act-val">${{fmtIntPct(act.reopened_2m_pct)}}</div>
      <div class="act-lbl">reopened in 2 min</div>
      <div class="act-prev">vs ${{fmtIntPct(act.reopened_2m_prev_pct)}}</div>
    </div>`;

  // Setup bar
  const segs = c.setup?.segments || [];
  document.getElementById('setupBar').innerHTML = segs.map(s => `<div class="setup-seg" style="width:${{Math.max(2, s.pct)}}%;background:${{s.color}};"></div>`).join('');
  document.getElementById('setupLegend').innerHTML = segs.map(s => `<span><span class="setup-dot" style="background:${{s.color}}"></span>${{esc(s.label)}} <strong>${{Math.round(s.pct)}}%</strong></span>`).join('');
  document.getElementById('setupFoot').innerHTML = `<span><strong>${{esc(c.setup?.median_size_label || '–')}}</strong></span><span><strong>${{esc(c.setup?.median_range_label || '–')}}</strong></span>`;

  // Center: Hold Time Pays
  const holds = c.hold_time_pays || [];
  const maxHoldShare = Math.max(10, ...holds.map(b => b.share_pct || 0));
  document.getElementById('holdRows').innerHTML = holds.map(b => {{
    const w = b.share_pct > 0 ? Math.max(5, (b.share_pct / maxHoldShare) * 100) : 0;
    const gCls = (b.green_pct ?? 0) >= 60 ? 'pos' : ((b.green_pct ?? 0) > 0 ? 'gold' : 'muted');
    const mCls = (b.median_gain_pct ?? 0) > 0 ? 'pos' : ((b.median_gain_pct ?? 0) < 0 ? 'neg' : 'muted');
    return `
      <div class="bar-row">
        <div class="bar-lbl">${{esc(b.label)}}</div>
        <div class="bar-track">${{w > 0 ? `<div class="bar-fill-hold" style="width:${{w.toFixed(1)}}%;"></div>` : ''}}</div>
        <div class="num-r ${{gCls}}">${{fmtIntPct(b.green_pct)}}</div>
        <div class="num-r ${{mCls}}">${{fmtPct(b.median_gain_pct, 2)}}</div>
      </div>`;
  }}).join('');

  // Center: Range Depth / Width Pays
  document.getElementById('rangeTitle').textContent = c.range_title || 'RANGE DEPTH BELOW PRICE';
  const ranges = c.range_pays || [];
  const maxOpenShare = Math.max(10, ...ranges.map(b => Math.max(b.opens_pct || 0, b.prev_opens_pct || 0)));
  document.getElementById('rangeRows').innerHTML = ranges.map(b => {{
    const w = b.opens_pct > 0 ? Math.max(4, (b.opens_pct / maxOpenShare) * 100) : 0;
    const tick = b.prev_opens_pct > 0 ? Math.min(99, (b.prev_opens_pct / maxOpenShare) * 100) : null;
    const gCls = (b.green_pct ?? 0) >= 60 ? 'pos' : ((b.green_pct ?? 0) > 0 ? 'gold' : 'muted');
    const dp = b.delta_pts || 0;
    const dTag = dp > 0 ? `<span class="delta-tiny pos">▲${{dp.toFixed(1)}}</span>` : (dp < 0 ? `<span class="delta-tiny neg">▼${{Math.abs(dp).toFixed(1)}}</span>` : '');
    return `
      <div class="bar-row">
        <div class="bar-lbl">${{esc(b.label)}}</div>
        <div class="bar-track">
          ${{w > 0 ? `<div class="bar-fill-range" style="width:${{w.toFixed(1)}}%;"></div>` : ''}}
          ${{tick != null ? `<div class="prev-tick" style="left:${{tick.toFixed(1)}}%;"></div>` : ''}}
        </div>
        <div class="num-r ${{gCls}}">${{fmtIntPct(b.green_pct)}}</div>
        <div class="num-r">${{Math.round(b.opens_pct || 0)}}%${{dTag}}</div>
      </div>`;
  }}).join('');
  document.getElementById('goldInsight').textContent = c.gold_insight || '–';

  // Right: Most Opened Pools
  document.getElementById('poolsTitle').textContent = `MOST OPENED POOLS · ${{c.window_hours === 168 ? '7 D' : '24 H'}}`;
  const pools = c.most_opened_pools || [];
  document.getElementById('poolsList').innerHTML = pools.length ? pools.map(p => `
    <div class="pool-item">
      <div class="pool-top">
        <a class="pool-name" href="${{esc(p.open_url)}}" target="_blank" rel="noopener">${{esc(p.name)}}</a>
        <div class="pool-stat"><strong>${{p.lp_count}} LPs</strong> · ${{esc(p.vol_label)}}</div>
      </div>
      <div class="pool-badges">
        ${{p.badge_1 ? `<span class="pill">${{esc(p.badge_1)}}</span>` : ''}}
        ${{p.badge_2 ? `<span class="pill pill-gold">${{esc(p.badge_2)}}</span>` : ''}}
        <span class="pill">${{esc(p.age_label)}}</span>
        ${{CHAIN !== 'solana' && p.audit_url ? `<a class="pill pill-audit" href="${{esc(p.audit_url)}}" target="_blank" rel="noopener">Audit CA →</a>` : ''}}
      </div>
      <div class="pool-bar-track"><div class="pool-bar-fill" style="width:${{Math.max(4, p.bar_pct || 0)}}%;"></div></div>
    </div>`).join('') : '<div class="muted" style="padding:18px 0;">Belum ada pool terbuka di jendela ini.</div>';

  // Last 5 Days
  const d5 = c.last_5_days || [];
  document.getElementById('days5Grid').innerHTML = d5.map(d => `
    <div class="d5-col" title="${{esc(d.label)}}: ${{d.count}} opens">
      <div class="d5-bar ${{d.is_today ? 'today' : ''}}" style="height:${{Math.max(8, d.bar_pct || 8)}}%;"></div>
      <div class="d5-val">${{esc(d.count_label)}}</div>
    </div>`).join('');

  // Footer & Exec Strip
  document.getElementById('phFootRight').textContent = `${{c.chain_name}} Census · ${{DATA.generated_local || ''}}`;
  const h = DATA.helius || {{}};
  document.getElementById('rpcMeter').textContent = CHAIN === 'solana'
    ? `Solana Source: ${{h.label || '–'}} · Last sync: ${{h.calls_last_sync || 0}} RPC calls (~${{h.est_cu_last_sync || 0}} CU)`
    : `${{c.chain_name}} Source: ${{sm.note || 'Local wallets.db (0 RPC)'}}`;
  document.getElementById('execList').innerHTML = (c.indonesian_brief || []).map(x => `<li>${{esc(x)}}</li>`).join('');
}}

async function fetchPulse(winH) {{
  if (STATIC_MODE) return;
  const res = await fetch(`/api/lp-pulse?window=${{winH}}`, {{cache: 'no-store'}});
  if (res.ok) {{ DATA = await res.json(); render(); }}
}}
async function syncCensus() {{
  if (STATIC_MODE) {{ alert('Mode static preview. Jalankan server Mac mini untuk menjalankan Helius + Meteora + SQLite census sync.'); return; }}
  const ic = document.getElementById('syncIcon');
  ic.classList.add('btn-spin');
  try {{
    const res = await fetch(`/api/lp-pulse/sync?window=${{WINDOW_H}}`, {{method: 'POST'}});
    if (res.ok) {{ DATA = await res.json(); render(); }}
  }} finally {{ ic.classList.remove('btn-spin'); }}
}}
async function savePulseSettings() {{
  const payload = {{
    solana_fleet_wallets: document.getElementById('inSolWallets').value.trim(),
    dune_query_id: document.getElementById('inDuneId').value.trim(),
    elysium_wallet_db: document.getElementById('inElyDb').value.trim(),
    rh_wallet_db: document.getElementById('inRhDb').value.trim(),
  }};
  const hUrl = document.getElementById('inHelius').value.trim();
  if (hUrl) payload.helius_rpc_url = hUrl;
  const dKey = document.getElementById('inDuneKey').value.trim();
  if (dKey) payload.dune_api_key = dKey;
  const res = await fetch('/api/settings', {{
    method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(payload)
  }});
  if (res.ok) {{ closeSettings(); await syncCensus(); }}
}}

(function init() {{
  if (STATIC_MODE) {{
    for (const id of ['btnBackDesk', 'btnSync', 'btnSettings']) {{
      const el = document.getElementById(id); if (el) el.style.display = 'none';
    }}
  }}
  document.getElementById('win-24').classList.toggle('active', WINDOW_H === 24);
  document.getElementById('win-168').classList.toggle('active', WINDOW_H === 168);
  setChain(CHAIN);
  if (!DATA && !STATIC_MODE) fetchPulse(WINDOW_H);
}})();
</script>
</body>
</html>
"""
