// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// icon-color: deep-green; icon-glyph: chart-line;
//
// LP Desk Vital — Morning Card + Catalyst & Signal + IHSG Watch dalam 1 widget.
// Data: Morning Desk di Mac mini (crypto-signal-btc-hype :8800) → /api/widget/desk
//
// Ukuran:
//   Small   = posture, BTC/HYPE, event makro berikutnya, skor IHSG, Venue Safety
//   Medium  = parameter widget pilih fokus: (kosong)=vital · morning · catalyst · ihsg · safety
//   Large   = semuanya: Morning, Catalyst, Signal, IHSG + bank, Venue Safety, LP alpha & IPS
//   Lock Screen: Rectangular (BTC/HYPE + makro + Venue Safety/IHSG), Circular (guard HYPE; param "ihsg" / "safety"),
//                Inline (BTC + event berikutnya; auto-switch ke 🛡 EXIT kalau ada venue CRITICAL)
//
// Ganti SITE ke alamat Mac mini lu lewat Tailscale (MagicDNS / IP 100.x), tanpa "/" di akhir.
const SITE = "http://mac-mini:8800";

const FEED = `${SITE}/api/widget/desk`;
const CACHE = "lp_desk_vital.json";
const STALE_MIN = 420; // snapshot desk normalnya di-refresh tiap 6 jam

// ── tema ──────────────────────────────────────────────────────────────────
const C = {
  bg: Color.dynamic(new Color("#F4EFE6"), new Color("#111311")),
  card: Color.dynamic(new Color("#FFFFFF"), new Color("#1B1E1B")),
  ink: Color.dynamic(new Color("#181715"), new Color("#ECE8E0")),
  dim: Color.dynamic(new Color("#6D675E"), new Color("#9A958C")),
  line: Color.dynamic(new Color("#E5DFD3"), new Color("#2A2E2A")),
  green: Color.dynamic(new Color("#11845A"), new Color("#3FD18F")),
  red: Color.dynamic(new Color("#C4352B"), new Color("#FF6B5E")),
  amber: Color.dynamic(new Color("#B7791F"), new Color("#F4B740")),
  blue: Color.dynamic(new Color("#2563A8"), new Color("#6AA8FF")),
};
const tone = (t) => C[t] || C.dim;
const signTone = (v) => (v == null ? C.dim : v > 0 ? C.green : v < 0 ? C.red : C.dim);

// ── format ────────────────────────────────────────────────────────────────
function px(v) {
  if (v == null) return "–";
  if (v >= 10000) return `${(v / 1000).toFixed(v >= 100000 ? 0 : 1)}k`;
  if (v >= 1000) return Math.round(v).toLocaleString("en-US");
  if (v >= 1) return v.toFixed(2);
  return v.toPrecision(3);
}
const idr = (v) => (v == null ? "–" : Math.round(v).toLocaleString("id-ID"));
const pct = (v, d = 1) => (v == null ? "–" : `${v > 0 ? "+" : ""}${v.toFixed(d)}%`);
function hrs(h) {
  if (h == null) return "";
  if (h < 1) return `${Math.max(0, Math.round(h * 60))}m`;
  if (h < 48) return `${Math.round(h)}j`;
  return `${Math.round(h / 24)}h`;
}
const ageTxt = (m) => (m == null ? "?" : m < 60 ? `${m}m` : m < 1440 ? `${Math.floor(m / 60)}j` : `${Math.floor(m / 1440)}h`);

// ── data (fetch → cache fallback) ────────────────────────────────────────
async function load() {
  const fm = FileManager.local();
  const path = fm.joinPath(fm.cacheDirectory(), CACHE);
  try {
    const r = new Request(FEED);
    r.timeoutInterval = 8;
    const d = await r.loadJSON();
    if (d && d.kind === "desk" && !d.warming) {
      fm.writeString(path, JSON.stringify(d));
      return { d, offline: false };
    }
    if (d && d.warming && !fm.fileExists(path)) return { d: null, offline: false, msg: "Desk lagi narik data perdana…" };
  } catch (e) {
    // jatuh ke cache
  }
  if (fm.fileExists(path)) {
    const d = JSON.parse(fm.readString(path));
    if (d.generated_at) d.age_min = Math.max(0, Math.round((Date.now() / 1000 - d.generated_at) / 60));
    return { d, offline: true };
  }
  return { d: null, offline: true, msg: "Mac mini nggak kejangkau. Cek Tailscale & SITE." };
}

// ── helper layout ────────────────────────────────────────────────────────
function text(stack, s, size, color = C.ink, weight = "regular", lines = 1) {
  const t = stack.addText(String(s));
  t.font = weight === "bold" ? Font.boldSystemFont(size) : weight === "semibold" ? Font.semiboldSystemFont(size)
    : weight === "mono" ? Font.semiboldMonospacedSystemFont(size) : Font.systemFont(size);
  t.textColor = color;
  t.lineLimit = lines;
  t.minimumScaleFactor = 0.7;
  return t;
}
function row(parent, spacing = 4) {
  const s = parent.addStack();
  s.layoutHorizontally();
  s.centerAlignContent();
  s.spacing = spacing;
  return s;
}
function col(parent, spacing = 1) {
  const s = parent.addStack();
  s.layoutVertically();
  s.spacing = spacing;
  return s;
}
function pill(parent, label, color, size = 9) {
  const p = parent.addStack();
  p.setPadding(1, 5, 1, 5);
  p.cornerRadius = 4;
  p.borderColor = color;
  p.borderWidth = 1;
  const t = p.addText(String(label));
  t.font = Font.boldSystemFont(size);
  t.textColor = color;
  t.lineLimit = 1;
  return p;
}
function section(parent, label) {
  const r = row(parent, 4);
  text(r, label, 8.5, C.dim, "bold");
  r.addSpacer();
  return r;
}

function header(w, d, offline, compact = false) {
  const h = row(w, 5);
  text(h, "◈ LP DESK", compact ? 10 : 11, C.ink, "bold");
  const m = d.morning || {};
  if (m.posture) pill(h, m.posture, tone(m.posture_tone), compact ? 8 : 9);
  h.addSpacer();
  const stale = offline || (d.age_min != null && d.age_min > STALE_MIN);
  text(h, `${offline ? "⚠︎ " : ""}${ageTxt(d.age_min)}`, 9, stale ? C.amber : C.dim, "semibold");
}

function coinCell(parent, c, big = false) {
  const s = col(parent, 0);
  const top = row(s, 3);
  text(top, c.sym, big ? 10 : 9, C.dim, "bold");
  if (c.sym === "HYPE" && c.guard_dist != null) {
    text(top, `G${pct(c.guard_dist, 0)}`, 8, c.guard_dist < 0 ? C.red : c.guard_dist < 5 ? C.amber : C.dim, "semibold");
  }
  text(s, `$${px(c.px)}`, big ? 15 : 13, C.ink, "mono");
  text(s, pct(c.chg24), big ? 10 : 9, signTone(c.chg24), "semibold");
  if (big && c.zone) text(s, c.zone, 7.5, C.dim, "semibold");
  return s;
}

function coinsRow(parent, d, big = false) {
  const r = row(parent, 0);
  const coins = (d.morning && d.morning.coins) || [];
  coins.forEach((c, i) => {
    coinCell(r, c, big);
    if (i < coins.length - 1) r.addSpacer();
  });
  return r;
}

function macroLine(parent, d, size = 9.5) {
  const m = (d.morning && d.morning.macro) || {};
  const r = row(parent, 4);
  const lvl = m.level === "defensive" ? C.red : m.level === "caution" ? C.amber : C.green;
  text(r, "●", size - 1, lvl, "bold");
  if (m.next) {
    text(r, `${m.next}`, size, C.ink, "semibold");
    text(r, `${m.when || ""}${m.hours != null ? ` · ${hrs(m.hours)}` : ""}`, size - 0.5, C.dim);
  } else {
    text(r, m.badge || "Makro clear", size, C.dim, "semibold");
  }
  return r;
}

function pulseLine(parent, d, size = 9) {
  const m = d.morning || {};
  const r = row(parent, 7);
  if (m.fng && m.fng.v != null) {
    const v = m.fng.v;
    text(r, `F&G ${v}`, size, v <= 25 ? C.red : v <= 45 ? C.amber : v >= 75 ? C.green : C.ink, "semibold");
  }
  if (m.dca && m.dca.days != null) text(r, m.dca.days === 0 ? "DCA HARI INI" : `DCA ${m.dca.days}h`, size, m.dca.days === 0 ? C.green : C.ink, "semibold");
  const hype = (m.coins || []).find((c) => c.sym === "HYPE");
  if (hype && hype.invalid) text(r, "HYPE INVALID", size, C.red, "bold");
  const btc = (m.coins || []).find((c) => c.sym === "BTC");
  if (btc && btc.mult != null) text(r, `BTC ×${btc.mult}`, size, btc.mult >= 1.5 ? C.green : C.ink, "semibold");
  if (m.bond && m.bond.us10y != null) text(r, `10Y ${m.bond.us10y.toFixed(2)}`, size, tone(m.bond.tone), "semibold");
  return r;
}

function ihsgLine(parent, d, size = 9.5) {
  const ih = d.ihsg;
  const r = row(parent, 4);
  if (!ih) {
    text(r, "IHSG –", size, C.dim);
    return r;
  }
  text(r, "IHSG", size - 0.5, C.dim, "bold");
  text(r, idr(ih.px), size, C.ink, "mono");
  text(r, pct(ih.chg1d, 2), size - 0.5, signTone(ih.chg1d), "semibold");
  pill(r, `${ih.score}/${ih.max}`, tone(ih.tone), size - 1.5);
  if (ih.usdidr) text(r, `USD ${idr(ih.usdidr)}`, size - 1, ih.fx_state && /STRESS|ELEV|TINGGI/i.test(ih.fx_state) ? C.amber : C.dim);
  return r;
}

function catalystRows(parent, d, n, size = 9) {
  const items = (d.catalysts || []).slice(0, n);
  if (!items.length) text(parent, "Nggak ada katalis dekat", size, C.dim);
  for (const c of items) {
    const r = row(parent, 4);
    pill(r, c.tag, tone(c.tone), size - 2);
    text(r, c.title, size, C.ink, "semibold");
    r.addSpacer();
    text(r, c.h != null ? hrs(c.h) : c.when || "", size - 1, C.dim);
  }
}

function signalLine(parent, d, size = 9) {
  const s = d.signals || {};
  const r = row(parent, 6);
  const b = (s.bottom || [])[0];
  if (b) {
    const lbl = b.knife ? `${b.sym} 🔪 pisau jatuh` : b.hit ? `${b.sym} BOTTOM ${b.score}` : `${b.sym} skor ${b.score}`;
    text(r, lbl, size, b.knife ? C.red : b.hit ? C.green : C.dim, "semibold");
  }
  const a = (s.airdrop || [])[0];
  if (a) text(r, `🪂 ${a.name} ${a.tier || ""}`, size, tone(a.tone), "semibold");
  if (s.etf_week_m != null) text(r, `ETF ${s.etf_week_m > 0 ? "+" : ""}${Math.round(s.etf_week_m)}M`, size, signTone(s.etf_week_m), "semibold");
  return r;
}

function alertLine(parent, d, size = 9) {
  const al = ((d.signals || {}).alerts || [])[0];
  if (!al) return null;
  const r = row(parent, 4);
  text(r, al.sev === "CRITICAL" ? "⛔" : "⚠︎", size, al.sev === "CRITICAL" ? C.red : C.amber, "bold");
  text(r, al.title, size, al.sev === "CRITICAL" ? C.red : C.amber, "semibold");
  return r;
}

function lpFooter(parent, d, size = 8.5) {
  const lp = d.lp || {};
  const r = row(parent, 8);
  if (lp.alpha_usd != null) text(r, `LP α ${lp.alpha_usd >= 0 ? "+" : "−"}$${Math.abs(lp.alpha_usd)}`, size, signTone(lp.alpha_usd), "semibold");
  if (lp.win_30d != null) text(r, `win ${lp.win_30d}% (${lp.trades_30d || 0})`, size, C.dim, "semibold");
  if (lp.ips_lp_pct != null) text(r, `IPS LP ${lp.ips_lp_pct}%`, size, lp.ips_over ? C.red : lp.ips_lp_pct >= 8 ? C.amber : C.green, "bold");
  r.addSpacer();
  text(r, `${lp.connected ?? 0}/5 link`, size - 0.5, C.dim);
  return r;
}

function safetyLine(parent, d, size = 9) {
  const sf = d.safety;
  if (!sf) return null;
  const r = row(parent, 5);
  text(r, "🛡", size, tone(sf.tone), "bold");
  const shortSt = sf.tone === "red" ? "EXIT NOW" : sf.tone === "amber" ? "WATCH" : "ALL SAFE";
  pill(r, shortSt, tone(sf.tone), size - 1.5);
  if (sf.usdc != null) {
    const uCol = sf.usdc < 0.99 ? C.red : sf.usdc < 0.995 ? C.amber : C.dim;
    text(r, `USDC $${sf.usdc.toFixed(4)}`, size - 0.5, uCol, "mono");
  }
  const vs = sf.venues || [];
  const bad = vs.find((v) => v.sev === "CRITICAL") || vs.find((v) => v.sev === "WARNING");
  if (bad) {
    text(r, `${bad.name}${bad.chg1d != null ? ` ${pct(bad.chg1d, 1)}` : ""}`, size - 0.5, tone(bad.tone), "bold");
  } else if (vs.length) {
    text(r, vs.map((v) => v.name).join(" · "), size - 1, C.dim);
  }
  return r;
}

// ── layout per ukuran ────────────────────────────────────────────────────
function small(w, d, offline) {
  header(w, d, offline, true);
  w.addSpacer(4);
  for (const c of ((d.morning || {}).coins || []).slice(0, 2)) {
    const r = row(w, 4);
    text(r, c.sym, 9, C.dim, "bold");
    r.addSpacer();
    text(r, `$${px(c.px)}`, 12, C.ink, "mono");
    text(r, pct(c.chg24), 9, signTone(c.chg24), "semibold");
  }
  w.addSpacer(4);
  macroLine(w, d, 9);
  w.addSpacer(2);
  const ih = d.ihsg;
  if (ih) {
    const r = row(w, 4);
    text(r, `IHSG ${idr(ih.px)}`, 9, C.ink, "semibold");
    pill(r, `${ih.score}/${ih.max}`, tone(ih.tone), 8);
  }
  w.addSpacer();
  const sf = d.safety;
  if (sf && (sf.tone === "red" || sf.tone === "amber")) safetyLine(w, d, 8.5);
  else alertLine(w, d, 8.5) || safetyLine(w, d, 8.5) || pulseLine(w, d, 8.5);
}

function medium(w, d, offline, mode) {
  header(w, d, offline);
  w.addSpacer(5);
  if (mode === "safety") {
    const sf = d.safety;
    if (!sf) {
      text(w, "🛡 Venue Safety belum tersedia", 10, C.dim, "semibold");
      return;
    }
    safetyLine(w, d, 10.5);
    w.addSpacer(4);
    for (const v of (sf.venues || []).slice(0, 3)) {
      const r = row(w, 5);
      text(r, "●", 9, tone(v.tone), "bold");
      text(r, v.name, 9.5, C.ink, "bold");
      if (v.chg1d != null) text(r, `1H ${pct(v.chg1d, 1)}`, 9, signTone(v.chg1d), "mono");
      if (v.z1d != null) text(r, `Z${v.z1d >= 0 ? "+" : ""}${v.z1d.toFixed(1)}`, 8.5, v.z1d <= -2.2 ? C.red : C.dim, "semibold");
      r.addSpacer();
      pill(r, v.sev === "CRITICAL" ? "EXIT" : v.sev === "WARNING" ? "WATCH" : "SAFE", tone(v.tone), 8);
      if (v.flag) text(w, `  ⚠ ${v.flag}`, 8, tone(v.tone), "semibold", 1);
    }
    return;
  }
  if (mode === "catalyst") {
    catalystRows(w, d, 4, 9.5);
    w.addSpacer();
    signalLine(w, d, 9);
    return;
  }
  if (mode === "ihsg") {
    const ih = d.ihsg;
    ihsgLine(w, d, 11);
    if (ih) {
      w.addSpacer(3);
      text(w, ih.verdict || "", 9.5, tone(ih.tone), "bold");
      text(w, `Asing: ${ih.foreign || "–"} · ${ih.msci || "MSCI"} ${ih.msci_days != null ? `${ih.msci_days}h` : ""} · ${ih.pa || ""}`, 8.5, C.dim, "regular", 2);
      w.addSpacer(4);
      const r = row(w, 0);
      (ih.banks || []).forEach((b, i) => {
        const c = col(r, 0);
        text(c, b.sym, 8.5, C.dim, "bold");
        text(c, idr(b.px), 11, C.ink, "mono");
        text(c, pct(b.chg1d, 1), 8.5, signTone(b.chg1d), "semibold");
        if (i < ih.banks.length - 1) r.addSpacer();
      });
    }
    return;
  }
  coinsRow(w, d);
  w.addSpacer(5);
  if (mode === "morning") {
    pulseLine(w, d, 9.5);
    w.addSpacer(3);
    macroLine(w, d, 9.5);
    w.addSpacer(2);
    const adv = ((d.morning || {}).macro || {}).advice;
    if (adv) text(w, adv, 8.5, C.dim, "regular", 1);
    return;
  }
  macroLine(w, d, 9.5);
  w.addSpacer(2);
  ihsgLine(w, d, 9.5);
  w.addSpacer();
  const sf = d.safety;
  if (sf && (sf.tone === "red" || sf.tone === "amber")) safetyLine(w, d, 9);
  else alertLine(w, d, 9) || safetyLine(w, d, 9) || catalystRows(w, d, 1, 9);
}

function large(w, d, offline) {
  header(w, d, offline);
  const hl = (d.morning || {}).headline;
  if (hl) text(w, hl, 9, C.dim, "regular", 1);
  w.addSpacer(6);
  coinsRow(w, d, true);
  w.addSpacer(5);
  pulseLine(w, d, 9.5);
  w.addSpacer(3);
  macroLine(w, d, 9.5);
  alertLine(w, d, 9);

  w.addSpacer(7);
  section(w, "CATALYST & SIGNAL");
  w.addSpacer(3);
  catalystRows(w, d, 3, 9.5);
  w.addSpacer(2);
  signalLine(w, d, 9);

  w.addSpacer(7);
  section(w, "IHSG WATCH");
  w.addSpacer(3);
  ihsgLine(w, d, 10);
  const ih = d.ihsg;
  if (ih) {
    text(w, `${ih.verdict || ""} · Asing ${ih.foreign || "–"}`, 8.5, tone(ih.tone), "semibold");
    const r = row(w, 9);
    for (const b of ih.banks || []) text(r, `${b.sym} ${idr(b.px)} ${pct(b.chg1d, 1)}`, 8.5, signTone(b.chg1d), "semibold");
  }
  if (d.safety) {
    w.addSpacer(5);
    safetyLine(w, d, 9);
  }
  w.addSpacer();
  lpFooter(w, d, 8.5);
}

function lockRect(w, d) {
  const m = d.morning || {};
  const coins = m.coins || [];
  const btc = coins.find((c) => c.sym === "BTC");
  const hype = coins.find((c) => c.sym === "HYPE");
  const l1 = [btc && `BTC ${px(btc.px)} ${pct(btc.chg24)}`, hype && `HYPE ${px(hype.px)}`].filter(Boolean).join(" · ");
  text(w, l1 || "LP Desk", 12, Color.white(), "semibold");
  const mc = m.macro || {};
  text(w, mc.next ? `${mc.next} · ${hrs(mc.hours)}` : mc.badge || "Makro clear", 11, Color.white());
  const sf = d.safety;
  const badV = sf && (sf.venues || []).find((v) => v.sev === "CRITICAL" || v.sev === "WARNING");
  const ih = d.ihsg;
  const al = ((d.signals || {}).alerts || [])[0];
  const l3 = badV ? `🛡 ${badV.sev === "CRITICAL" ? "EXIT" : "WATCH"}: ${badV.name}`
    : al ? `⚠︎ ${al.title}`
    : sf && sf.usdc != null && sf.usdc < 0.995 ? `🛡 USDC $${sf.usdc.toFixed(4)}`
    : ih ? `IHSG ${idr(ih.px)} · ${ih.score}/${ih.max}` : "";
  text(w, l3, 11, Color.white());
}

function lockCircle(w, d, mode) {
  w.addAccessoryWidgetBackground = true;
  const s = col(w, 0);
  s.centerAlignContent();
  if (mode === "safety" && d.safety) {
    text(s, "VENUE", 8, Color.white(), "bold").centerAlignText();
    const lbl = d.safety.tone === "red" ? "EXIT!" : d.safety.tone === "amber" ? "WATCH" : "SAFE";
    text(s, lbl, 13, Color.white(), "bold").centerAlignText();
    return;
  }
  if (mode === "ihsg" && d.ihsg) {
    text(s, "IHSG", 9, Color.white(), "bold").centerAlignText();
    text(s, `${d.ihsg.score}/${d.ihsg.max}`, 16, Color.white(), "bold").centerAlignText();
    return;
  }
  const hype = ((d.morning || {}).coins || []).find((c) => c.sym === "HYPE");
  text(s, "GUARD", 8, Color.white(), "bold").centerAlignText();
  text(s, hype && hype.guard_dist != null ? pct(hype.guard_dist, 0) : "–", 14, Color.white(), "bold").centerAlignText();
}

function lockInline(w, d) {
  const sf = d.safety;
  if (sf && sf.tone === "red") {
    const bad = (sf.venues || []).find((v) => v.sev === "CRITICAL");
    text(w, `🛡 EXIT ${bad ? bad.name : "VENUE"}${sf.usdc != null ? ` · USDC $${sf.usdc.toFixed(3)}` : ""}`, 12, Color.white());
    return;
  }
  const m = d.morning || {};
  const btc = (m.coins || []).find((c) => c.sym === "BTC");
  const mc = m.macro || {};
  text(w, `BTC ${btc ? px(btc.px) : "–"} ${btc ? pct(btc.chg24) : ""}${mc.next ? ` · ${mc.next} ${hrs(mc.hours)}` : ""}`, 12, Color.white());
}

// ── main ─────────────────────────────────────────────────────────────────
const family = config.widgetFamily || "large";
const mode = String(args.widgetParameter || "").trim().toLowerCase();
const { d, offline, msg } = await load();

const w = new ListWidget();
w.url = SITE + "/";
w.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000);
const isLock = family.startsWith("accessory");
if (!isLock) {
  w.backgroundColor = C.bg;
  w.setPadding(12, 13, 10, 13);
}

if (!d) {
  text(w, "◈ LP DESK", 11, isLock ? Color.white() : C.ink, "bold");
  text(w, msg || "Belum ada data", 9.5, isLock ? Color.white() : C.dim, "regular", 3);
} else if (family === "small") small(w, d, offline);
else if (family === "medium") medium(w, d, offline, mode);
else if (family === "accessoryRectangular") lockRect(w, d);
else if (family === "accessoryCircular") lockCircle(w, d, mode);
else if (family === "accessoryInline") lockInline(w, d);
else large(w, d, offline);

if (config.runsInWidget) Script.setWidget(w);
else if (family === "small") await w.presentSmall();
else if (family === "medium") await w.presentMedium();
else await w.presentLarge();
Script.complete();
