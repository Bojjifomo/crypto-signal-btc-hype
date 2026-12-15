// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// icon-color: deep-green; icon-glyph: chart-line;
//
// LP Desk Vital v2 — Morning Card + Catalyst & Signal + IHSG Watch + Venue Safety + LP Risk Guard.
// Data: Morning Desk di Mac mini (crypto-signal-btc-hype :8800) → /api/widget/desk
//
// Ukuran & Parameter Widget (Edit Widget → Parameter):
//   Small   = Posture, BTC/HYPE card, Macro/IHSG, Venue Safety / Action strip
//   Medium  = (kosong)=vital · morning · catalyst · ihsg · safety · lp
//   Large   = Executive Desk lengkap: Action Banner, Coin Cards (EV & DCA Z1),
//             Split Catalysts/Signals + IHSG Watch, Venue Safety + LP Alpha/Expectancy/IPS
//   Lock Screen:
//     Rectangular = BTC/HYPE + Macro/Bond + Priority Alert / Venue Safety / IHSG
//     Circular    = (kosong)=HYPE Guard · "ihsg"=IHSG · "safety"=Venue Safety · "lp"=IPS LP %
//     Inline      = BTC + Macro (auto-switch ke 🛡 EXIT / ⛔ TRAP saat CRITICAL)
//
// Ganti SITE ke alamat Mac mini lu lewat Tailscale (MagicDNS / IP 100.x), tanpa "/" di akhir.
const SITE = "http://mac-mini:8800";

const FEED = `${SITE}/api/widget/desk`;
const CACHE = "lp_desk_vital.json";
const STALE_MIN = 420; // snapshot desk normalnya di-refresh tiap 6 jam

// ── tema editorial (light alabaster · dark obsidian) ──────────────────────
const C = {
  bg: Color.dynamic(new Color("#F3EFE7"), new Color("#0D0F0E")),
  card: Color.dynamic(new Color("#FFFFFF"), new Color("#171B18")),
  cardAlt: Color.dynamic(new Color("#FAF7F0"), new Color("#1D221E")),
  ink: Color.dynamic(new Color("#161513"), new Color("#F0ECE4")),
  dim: Color.dynamic(new Color("#6B655C"), new Color("#989389")),
  muted: Color.dynamic(new Color("#9B9488"), new Color("#6E6B64")),
  line: Color.dynamic(new Color("#E4DDD0"), new Color("#262C28")),
  track: Color.dynamic(new Color("#E8E2D7"), new Color("#252B27")),
  green: Color.dynamic(new Color("#0E8256"), new Color("#3AD48E")),
  red: Color.dynamic(new Color("#C63228"), new Color("#FF6B60")),
  amber: Color.dynamic(new Color("#B57414"), new Color("#F5BA45")),
  blue: Color.dynamic(new Color("#1F5FA8"), new Color("#6BA8FF")),
  tintGreen: Color.dynamic(new Color("#0E8256", 0.12), new Color("#3AD48E", 0.16)),
  tintRed: Color.dynamic(new Color("#C63228", 0.12), new Color("#FF6B60", 0.18)),
  tintAmber: Color.dynamic(new Color("#B57414", 0.13), new Color("#F5BA45", 0.17)),
  tintBlue: Color.dynamic(new Color("#1F5FA8", 0.11), new Color("#6BA8FF", 0.16)),
  tintDim: Color.dynamic(new Color("#6B655C", 0.10), new Color("#989389", 0.15)),
};

const tone = (t) => C[t] || C.dim;
const tintOf = (t) =>
  t === "green" ? C.tintGreen
  : t === "red" ? C.tintRed
  : t === "amber" ? C.tintAmber
  : t === "blue" ? C.tintBlue
  : C.tintDim;
const signTone = (v) => (v == null ? C.dim : v > 0 ? C.green : v < 0 ? C.red : C.dim);

// ── format ────────────────────────────────────────────────────────────────
function px(v) {
  if (v == null) return "–";
  if (v >= 10000) return `${(v / 1000).toFixed(v >= 100000 ? 0 : 1)}k`;
  if (v >= 1000) return Math.round(v).toLocaleString("en-US");
  if (v >= 1) return v.toFixed(2);
  return v.toPrecision(3);
}
function usdM(m) {
  if (m == null) return "–";
  if (m >= 1000) return `$${(m / 1000).toFixed(1)}B`;
  return `$${Math.round(m)}M`;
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

// ── UI primitives ────────────────────────────────────────────────────────
function text(stack, s, size, color = C.ink, weight = "regular", lines = 1) {
  const t = stack.addText(String(s));
  t.font = weight === "bold" ? Font.boldSystemFont(size)
    : weight === "semibold" ? Font.semiboldSystemFont(size)
    : weight === "mono" ? Font.semiboldMonospacedSystemFont(size)
    : weight === "monoBold" ? Font.boldMonospacedSystemFont(size)
    : Font.systemFont(size);
  t.textColor = color;
  t.lineLimit = lines;
  t.minimumScaleFactor = 0.72;
  return t;
}

function row(parent, spacing = 4) {
  const s = parent.addStack();
  s.layoutHorizontally();
  s.centerAlignContent();
  s.spacing = spacing;
  return s;
}

function col(parent, spacing = 2) {
  const s = parent.addStack();
  s.layoutVertically();
  s.spacing = spacing;
  return s;
}

function card(parent, padV = 7, padH = 9, bg = C.card, border = C.line) {
  const s = parent.addStack();
  s.layoutVertically();
  s.backgroundColor = bg;
  s.cornerRadius = 10;
  s.borderColor = border;
  s.borderWidth = 1;
  s.setPadding(padV, padH, padV, padH);
  s.spacing = 3;
  return s;
}

function pill(parent, label, toneKey, size = 8.5) {
  const fg = tone(toneKey);
  const p = parent.addStack();
  p.setPadding(1.5, 5, 1.5, 5);
  p.cornerRadius = 5;
  p.backgroundColor = tintOf(toneKey);
  const t = p.addText(String(label));
  t.font = Font.boldSystemFont(size);
  t.textColor = fg;
  t.lineLimit = 1;
  t.minimumScaleFactor = 0.75;
  return p;
}

function divider(parent) {
  const d = parent.addStack();
  d.size = new Size(0, 1);
  d.backgroundColor = C.line;
  return d;
}

function bar(parent, ratio, width, height, fillCol) {
  const clamped = Math.max(0, Math.min(1, Number(ratio) || 0));
  const track = parent.addStack();
  track.layoutHorizontally();
  track.backgroundColor = C.track;
  track.cornerRadius = height / 2;
  track.size = new Size(width, height);
  const fillW = Math.max(clamped > 0 ? Math.min(width, Math.max(height, Math.round(width * clamped))) : 0, 0);
  if (fillW > 0) {
    const f = track.addStack();
    f.backgroundColor = fillCol;
    f.cornerRadius = height / 2;
    f.size = new Size(fillW, height);
  }
  if (fillW < width) track.addSpacer();
  return track;
}

function sectionHeader(parent, label, rightText = null, rightTone = "dim") {
  const r = row(parent, 4);
  text(r, label, 8, C.dim, "bold");
  r.addSpacer();
  if (rightText) text(r, rightText, 8, tone(rightTone), "semibold");
  return r;
}

// ── shared components ────────────────────────────────────────────────────
function header(w, d, offline, compact = false) {
  const h = row(w, 5);
  text(h, "◈ LP DESK", compact ? 9.5 : 10.5, C.ink, "bold");
  const m = d.morning || {};
  if (m.posture) pill(h, m.posture, m.posture_tone || "blue", compact ? 7.5 : 8);
  h.addSpacer();
  const stale = offline || (d.age_min != null && d.age_min > STALE_MIN);
  const fresh = row(h, 2);
  text(fresh, offline ? "⚠︎" : "●", 7, stale ? C.amber : C.green, "bold");
  text(fresh, ageTxt(d.age_min), 8.5, stale ? C.amber : C.dim, "semibold");
}

function actionBanner(parent, d, compact = false) {
  const act = d.action;
  if (!act || !act.line) return null;
  const tKey = act.tone || "blue";
  const box = parent.addStack();
  box.layoutHorizontally();
  box.centerAlignContent();
  box.backgroundColor = tintOf(tKey);
  box.cornerRadius = 8;
  box.borderColor = tone(tKey);
  box.borderWidth = act.level === "critical" ? 1 : 0.5;
  box.setPadding(compact ? 4 : 5, 7, compact ? 4 : 5, 7);
  box.spacing = 5;
  pill(box, act.tag || "DESK", tKey, compact ? 7.5 : 8);
  text(box, act.line, compact ? 8.5 : 9, C.ink, "semibold", 1);
  box.addSpacer();
  return box;
}

function coinMiniCard(parent, c, detailed = false) {
  const box = card(parent, detailed ? 6 : 5, 7, C.card, C.line);
  box.spacing = detailed ? 2 : 1;

  // Row 1: Symbol + highest-priority coin badge
  const top = row(box, 3);
  text(top, c.sym, detailed ? 9 : 8.5, C.dim, "bold");
  top.addSpacer();
  if (c.sym === "HYPE" && c.invalid) {
    pill(top, "INV", "red", 7);
  } else if (c.sym === "HYPE" && c.guard_dist != null) {
    const gt = c.guard_dist < 0 ? "red" : c.guard_dist < 5 ? "amber" : "dim";
    text(top, `G${pct(c.guard_dist, 0)}`, 7.5, tone(gt), "bold");
  } else if (c.knife) {
    pill(top, "🔪", "red", 7);
  } else if (c.bo_hit) {
    pill(top, "BTM", "green", 7);
  } else if (c.mult != null && c.mult >= 1.25) {
    pill(top, `×${c.mult}`, "green", 7);
  } else if (c.dd != null) {
    text(top, `-${Math.abs(c.dd).toFixed(0)}%`, 7.5, C.muted, "semibold");
  }

  // Row 2: Price
  text(box, `$${px(c.px)}`, detailed ? 13.5 : 12.5, C.ink, "monoBold");

  // Row 3: 24h delta + optional EV
  const mid = row(box, 3);
  text(mid, pct(c.chg24), detailed ? 9 : 8.5, signTone(c.chg24), "semibold");
  mid.addSpacer();
  if (c.ev != null) {
    text(mid, `EV${c.ev >= 0 ? "+" : ""}${Math.round(c.ev)}%`, 7.5, c.ev > 5 ? C.green : c.ev < 0 ? C.red : C.dim, "semibold");
  }

  // Row 4 (detailed): DCA Z1 distance or cycle zone
  if (detailed) {
    const bot = row(box, 3);
    if (c.dca1 && c.dca1.dist != null) {
      const close = Math.abs(c.dca1.dist) <= 5;
      text(bot, `Z1 ${pct(c.dca1.dist, 0)}`, 7.5, close ? C.green : C.dim, "semibold");
    } else if (c.zone) {
      text(bot, c.zone, 7.5, C.dim, "semibold");
    } else {
      text(bot, c.dd != null ? `DD -${Math.abs(c.dd).toFixed(0)}%` : "–", 7.5, C.muted);
    }
    bot.addSpacer();
    if (c.pi_score != null) {
      text(bot, `PI ${c.pi_score}`, 7.5, tone(c.pi_tone), "semibold");
    }
  }
  return box;
}

function coinsGrid(parent, d, detailed = false) {
  const r = row(parent, 5);
  const coins = ((d.morning && d.morning.coins) || []).slice(0, 3);
  for (const c of coins) coinMiniCard(r, c, detailed);
  return r;
}

function macroBondStrip(parent, d, size = 8.5) {
  const m = d.morning || {};
  const mc = m.macro || {};
  const bd = m.bond || {};
  const r = row(parent, 5);
  const lvl = mc.level === "defensive" ? C.red : mc.level === "caution" ? C.amber : C.green;
  text(r, "●", size - 1, lvl, "bold");
  if (mc.next) {
    text(r, mc.next, size, C.ink, "semibold");
    if (mc.hours != null) text(r, hrs(mc.hours), size - 0.5, C.amber, "bold");
  } else {
    text(r, mc.badge || "Makro clear", size, C.dim, "semibold");
  }
  r.addSpacer();
  if (m.fng && m.fng.v != null) {
    const v = m.fng.v;
    text(r, `F&G ${v}`, size - 0.5, v <= 25 ? C.red : v <= 45 ? C.amber : v >= 75 ? C.green : C.dim, "semibold");
  }
  if (bd.us10y != null) {
    text(r, `10Y ${bd.us10y.toFixed(2)}%`, size - 0.5, tone(bd.tone), "mono");
  }
  return r;
}

function safetyStrip(parent, d, size = 8.5) {
  const sf = d.safety;
  if (!sf) return null;
  const r = row(parent, 5);
  text(r, "🛡", size, tone(sf.tone), "bold");
  const st = sf.tone === "red" ? "EXIT NOW" : sf.tone === "amber" ? "WATCH" : "ALL SAFE";
  pill(r, st, sf.tone, size - 1);
  if (sf.usdc != null) {
    const uCol = sf.usdc < 0.99 ? C.red : sf.usdc < 0.995 ? C.amber : C.dim;
    text(r, `USDC $${sf.usdc.toFixed(4)}`, size - 0.5, uCol, "mono");
  }
  r.addSpacer();
  const vs = sf.venues || [];
  const bad = vs.find((v) => v.sev === "CRITICAL") || vs.find((v) => v.sev === "WARNING");
  if (bad) {
    text(r, `${bad.name} ${bad.chg1d != null ? pct(bad.chg1d, 1) : ""}`, size - 0.5, tone(bad.tone), "bold");
  } else if (vs.length) {
    text(r, vs.map((v) => v.name).join(" · "), size - 1, C.dim);
  }
  return r;
}

function lpMetricsLine(parent, d, size = 8.5) {
  const lp = d.lp || {};
  const r = row(parent, 6);
  if (lp.alpha_usd != null) {
    text(r, `LP α ${lp.alpha_usd >= 0 ? "+" : "−"}$${Math.abs(lp.alpha_usd)}`, size, signTone(lp.alpha_usd), "bold");
  }
  if (lp.payoff != null) {
    text(r, `PO ${lp.payoff}x`, size, lp.payoff < 0.5 ? C.red : lp.payoff >= 1.2 ? C.green : C.ink, "semibold");
  } else if (lp.win_30d != null) {
    text(r, `W ${lp.win_30d}%`, size, C.dim, "semibold");
  }
  if (lp.trap) pill(r, "TRAP!", "red", size - 1);
  r.addSpacer();
  if (lp.ips_lp_pct != null) {
    const colIps = lp.ips_over ? C.red : lp.ips_lp_pct >= 8 ? C.amber : C.green;
    text(r, `IPS ${lp.ips_lp_pct}%`, size, colIps, "bold");
  }
  text(r, `${lp.connected ?? 0}/5`, size - 0.5, C.muted, "semibold");
  return r;
}

function catalystRows(parent, d, n, size = 8.5) {
  const items = (d.catalysts || []).slice(0, n);
  if (!items.length) {
    text(parent, "Nggak ada katalis dekat", size, C.dim);
    return;
  }
  for (const c of items) {
    const r = row(parent, 4);
    pill(r, c.tag, c.tone || "amber", size - 1.5);
    text(r, c.title, size, C.ink, "semibold");
    r.addSpacer();
    text(r, c.h != null ? hrs(c.h) : c.when || "", size - 1, C.dim, "mono");
  }
}

function signalStrip(parent, d, size = 8.5) {
  const s = d.signals || {};
  const r = row(parent, 6);
  const b = (s.bottom || [])[0];
  if (b) {
    const lbl = b.knife ? `${b.sym} 🔪 KNIFE` : b.hit ? `${b.sym} BTM ${b.score}` : `${b.sym} ${b.score}`;
    text(r, lbl, size, b.knife ? C.red : b.hit ? C.green : C.dim, "bold");
  }
  const a = (s.airdrop || [])[0];
  if (a) text(r, `🪂 ${a.name} ${a.tier || ""}`, size, tone(a.tone), "semibold");
  r.addSpacer();
  if (s.etf_week_m != null) {
    text(r, `ETF ${s.etf_week_m > 0 ? "+" : ""}${Math.round(s.etf_week_m)}M`, size, signTone(s.etf_week_m), "mono");
  }
  return r;
}

// ── LAYOUT: SMALL ────────────────────────────────────────────────────────
function small(w, d, offline) {
  header(w, d, offline, true);
  w.addSpacer(4);

  const box = card(w, 5, 7);
  box.spacing = 3;
  for (const c of ((d.morning || {}).coins || []).slice(0, 2)) {
    const r = row(box, 3);
    text(r, c.sym, 9, C.dim, "bold");
    if (c.sym === "HYPE" && c.guard_dist != null) {
      text(r, `G${pct(c.guard_dist, 0)}`, 7.5, c.guard_dist < 0 ? C.red : c.guard_dist < 5 ? C.amber : C.muted, "semibold");
    } else if (c.mult != null && c.mult >= 1.25) {
      text(r, `×${c.mult}`, 7.5, C.green, "bold");
    }
    r.addSpacer();
    text(r, `$${px(c.px)}`, 11.5, C.ink, "monoBold");
    text(r, pct(c.chg24), 8.5, signTone(c.chg24), "semibold");
  }

  w.addSpacer(4);
  macroBondStrip(w, d, 8);
  w.addSpacer(2);

  const ih = d.ihsg;
  if (ih) {
    const r = row(w, 4);
    text(r, `IHSG ${idr(ih.px)}`, 8.5, C.ink, "semibold");
    r.addSpacer();
    pill(r, `${ih.score}/${ih.max}`, ih.tone, 7.5);
  }

  w.addSpacer();
  const sf = d.safety;
  if (sf && (sf.tone === "red" || sf.tone === "amber")) {
    safetyStrip(w, d, 8);
  } else if (d.action && (d.action.level === "critical" || d.action.level === "opportunity")) {
    actionBanner(w, d, true);
  } else if (sf) {
    safetyStrip(w, d, 8);
  }
}

// ── LAYOUT: MEDIUM (6 modes) ─────────────────────────────────────────────
function medium(w, d, offline, mode) {
  header(w, d, offline);
  w.addSpacer(5);

  if (mode === "safety") {
    const sf = d.safety;
    if (!sf) {
      text(w, "🛡 Venue Safety belum tersedia", 10, C.dim, "semibold");
      return;
    }
    safetyStrip(w, d, 9.5);
    w.addSpacer(5);
    const box = card(w, 6, 8);
    box.spacing = 4;
    const vs = (sf.venues || []).slice(0, 3);
    vs.forEach((v, idx) => {
      const r = row(box, 5);
      text(r, "●", 8.5, tone(v.tone), "bold");
      text(r, v.name, 9.5, C.ink, "bold");
      if (v.tvl_m != null) text(r, usdM(v.tvl_m), 8.5, C.dim, "mono");
      if (v.chg1d != null) text(r, `1H ${pct(v.chg1d, 1)}`, 8.5, signTone(v.chg1d), "mono");
      if (v.z1d != null) text(r, `Z${v.z1d >= 0 ? "+" : ""}${v.z1d.toFixed(1)}`, 8, v.z1d <= -2.2 ? C.red : C.muted, "semibold");
      r.addSpacer();
      pill(r, v.sev === "CRITICAL" ? "EXIT" : v.sev === "WARNING" ? "WATCH" : "SAFE", v.tone, 7.5);
      if (v.flag) text(box, `  ⚠ ${v.flag}`, 8, tone(v.tone), "semibold", 1);
      if (idx < vs.length - 1) divider(box);
    });
    return;
  }

  if (mode === "lp" || mode === "risk") {
    const lp = d.lp || {};
    const bd = (d.morning && d.morning.bond) || {};
    const top = row(w, 6);

    const left = card(top, 6, 8);
    sectionHeader(left, "LP EXPECTANCY", lp.trap ? "TRAP!" : "OK", lp.trap ? "red" : "green");
    const l1 = row(left, 6);
    text(l1, lp.alpha_usd != null ? `${lp.alpha_usd >= 0 ? "+" : "−"}$${Math.abs(lp.alpha_usd)}` : "–", 14, signTone(lp.alpha_usd), "monoBold");
    if (lp.payoff != null) pill(l1, `${lp.payoff}x PO`, lp.payoff < 0.5 ? "red" : lp.payoff >= 1.2 ? "green" : "amber", 8);
    text(left, `Win ${lp.win_30d ?? "–"}% (${lp.trades_30d ?? 0}t)${lp.exp_usd != null ? ` · E $${lp.exp_usd}` : ""}`, 8, C.dim, "semibold");

    const right = card(top, 6, 8);
    sectionHeader(right, "IPS LP CAP", lp.ips_over ? "OVER!" : "≤10%", lp.ips_over ? "red" : "green");
    const pctVal = lp.ips_lp_pct != null ? lp.ips_lp_pct : 0;
    text(right, lp.ips_lp_pct != null ? `${lp.ips_lp_pct}%` : "–", 14, lp.ips_over ? C.red : pctVal >= 8 ? C.amber : C.green, "monoBold");
    bar(right, pctVal / 10, 110, 4, lp.ips_over ? C.red : pctVal >= 8 ? C.amber : C.green);

    w.addSpacer(5);
    const bot = card(w, 5, 8, C.cardAlt, C.line);
    const r1 = row(bot, 6);
    text(r1, "BOND", 8, C.dim, "bold");
    if (bd.us10y != null) text(r1, `10Y ${bd.us10y.toFixed(2)}%`, 8.5, tone(bd.tone), "mono");
    if (bd.vix != null) text(r1, `VIX ${bd.vix.toFixed(1)}`, 8.5, bd.vix >= 25 ? C.red : C.dim, "mono");
    r1.addSpacer();
    if (bd.lp_advice) pill(r1, bd.lp_advice, bd.tone || "blue", 7.5);
    const chs = lp.chains || [];
    if (chs.length) {
      const r2 = row(bot, 8);
      text(r2, "3-CHAIN", 7.5, C.dim, "bold");
      for (const ch of chs) {
        const lbl = ch.vtvl != null ? `${ch.k} ${ch.vtvl}x` : `${ch.k} ${pct(ch.chg7d, 0)} 7d`;
        text(r2, lbl, 8, C.ink, "mono");
      }
      r2.addSpacer();
    }
    return;
  }

  if (mode === "catalyst") {
    const box = card(w, 6, 8);
    box.spacing = 4;
    catalystRows(box, d, 3, 9);
    w.addSpacer(5);
    const sig = card(w, 5, 8, C.cardAlt, C.line);
    signalStrip(sig, d, 8.5);
    return;
  }

  if (mode === "ihsg") {
    const ih = d.ihsg;
    if (!ih) {
      text(w, "IHSG belum tersedia", 10, C.dim, "semibold");
      return;
    }
    const hero = card(w, 6, 8);
    const r1 = row(hero, 5);
    text(r1, "IHSG", 9, C.dim, "bold");
    text(r1, idr(ih.px), 13.5, C.ink, "monoBold");
    text(r1, pct(ih.chg1d, 2), 9, signTone(ih.chg1d), "semibold");
    r1.addSpacer();
    pill(r1, `${ih.score}/${ih.max}`, ih.tone, 8.5);
    const r2 = row(hero, 6);
    bar(r2, (ih.score || 0) / (ih.max || 5), 76, 4, tone(ih.tone));
    text(r2, ih.verdict || "", 8.5, tone(ih.tone), "bold");
    text(hero, `USD ${idr(ih.usdidr)} · Asing: ${ih.foreign || "–"} · MSCI ${ih.msci_days != null ? `${ih.msci_days}h` : ""}`, 8, C.dim, "regular", 1);

    w.addSpacer(5);
    const br = row(w, 5);
    for (const b of (ih.banks || []).slice(0, 4)) {
      const bc = card(br, 4, 6, C.cardAlt, C.line);
      bc.spacing = 1;
      text(bc, b.sym, 7.5, C.dim, "bold");
      text(bc, idr(b.px), 10, C.ink, "monoBold");
      text(bc, pct(b.chg1d, 1), 8, signTone(b.chg1d), "semibold");
    }
    return;
  }

  if (mode === "morning") {
    actionBanner(w, d, true);
    w.addSpacer(4);
    coinsGrid(w, d, true);
    w.addSpacer(4);
    macroBondStrip(w, d, 8.5);
    return;
  }

  // Default Medium: VITAL
  coinsGrid(w, d, false);
  w.addSpacer(5);
  const foot = card(w, 5, 8, C.cardAlt, C.line);
  foot.spacing = 3;
  macroBondStrip(foot, d, 8.5);
  const ih = d.ihsg;
  const r2 = row(foot, 5);
  if (ih) {
    text(r2, "IHSG", 8, C.dim, "bold");
    text(r2, idr(ih.px), 9, C.ink, "mono");
    text(r2, pct(ih.chg1d, 1), 8, signTone(ih.chg1d), "semibold");
    pill(r2, `${ih.score}/${ih.max}`, ih.tone, 7.5);
  }
  r2.addSpacer();
  const sf = d.safety;
  if (sf) {
    const st = sf.tone === "red" ? "EXIT!" : sf.tone === "amber" ? "WATCH" : "SAFE";
    pill(r2, `🛡 ${st}`, sf.tone, 7.5);
  }
}

// ── LAYOUT: LARGE (Executive Desk) ───────────────────────────────────────
function large(w, d, offline) {
  header(w, d, offline);
  w.addSpacer(5);

  // 1. Priority Action Banner
  actionBanner(w, d, false);
  w.addSpacer(6);

  // 2. Holdings & EV / DCA Z1 Cards
  coinsGrid(w, d, true);
  w.addSpacer(5);

  // 3. Macro + Bond + F&G + DCA Countdown Strip
  const m = d.morning || {};
  const strip = card(w, 5, 8, C.cardAlt, C.line);
  strip.spacing = 2;
  macroBondStrip(strip, d, 8.5);
  const rSub = row(strip, 6);
  if (m.dca && m.dca.days != null) {
    text(rSub, m.dca.days === 0 ? "DCA HARI INI" : `DCA ${m.dca.days}h`, 8, m.dca.days === 0 ? C.green : C.dim, "semibold");
  }
  const bd = m.bond || {};
  if (bd.vix != null) text(rSub, `VIX ${bd.vix.toFixed(1)}`, 8, bd.vix >= 25 ? C.red : C.dim, "mono");
  if (bd.dxy != null) text(rSub, `DXY ${bd.dxy.toFixed(1)}`, 8, C.dim, "mono");
  rSub.addSpacer();
  if (bd.lp_advice) text(rSub, bd.lp_advice, 8, tone(bd.tone), "bold");

  w.addSpacer(6);

  // 4. Two-Column Split: Catalysts & Signals | IHSG Watch
  const split = row(w, 6);
  split.topAlignContent();

  const cLeft = card(split, 6, 8);
  cLeft.spacing = 3;
  sectionHeader(cLeft, "CATALYST & SIGNAL");
  catalystRows(cLeft, d, 2, 8.5);
  divider(cLeft);
  signalStrip(cLeft, d, 8);

  const cRight = card(split, 6, 8);
  cRight.spacing = 3;
  const ih = d.ihsg;
  sectionHeader(cRight, "IHSG WATCH", ih ? `${ih.score}/${ih.max}` : "–", ih ? ih.tone : "dim");
  if (ih) {
    const ir = row(cRight, 4);
    text(ir, idr(ih.px), 11, C.ink, "monoBold");
    text(ir, pct(ih.chg1d, 2), 8.5, signTone(ih.chg1d), "semibold");
    bar(cRight, (ih.score || 0) / (ih.max || 5), 118, 3.5, tone(ih.tone));
    text(cRight, `USD ${idr(ih.usdidr)} · ${ih.foreign || "–"}`, 7.5, C.dim, "regular", 1);
    const bks = (ih.banks || []).slice(0, 2);
    if (bks.length) {
      const br = row(cRight, 6);
      for (const b of bks) text(br, `${b.sym} ${pct(b.chg1d, 1)}`, 7.5, signTone(b.chg1d), "semibold");
    }
  } else {
    text(cRight, "Belum tersedia", 8.5, C.dim);
  }

  w.addSpacer(6);

  // 5. Venue Safety + LP Risk Guard Footer Card
  const guard = card(w, 6, 8);
  guard.spacing = 4;
  if (d.safety) {
    safetyStrip(guard, d, 8.5);
    divider(guard);
  }
  lpMetricsLine(guard, d, 8.5);
}

// ── LAYOUT: LOCK SCREEN ──────────────────────────────────────────────────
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
  const lp = d.lp || {};
  const ih = d.ihsg;
  const al = ((d.signals || {}).alerts || [])[0];
  const l3 = badV ? `🛡 ${badV.sev === "CRITICAL" ? "EXIT" : "WATCH"}: ${badV.name}`
    : lp.trap ? `⛔ LP TRAP (PO ${lp.payoff || "?"}x)`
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
  if (mode === "lp" && d.lp) {
    text(s, "IPS LP", 8, Color.white(), "bold").centerAlignText();
    text(s, d.lp.ips_lp_pct != null ? `${d.lp.ips_lp_pct}%` : "–", 14, Color.white(), "bold").centerAlignText();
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
  if (d.lp && d.lp.trap) {
    text(w, `⛔ LP TRAP · PO ${d.lp.payoff || "?"}x`, 12, Color.white());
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
  w.setPadding(11, 12, 10, 12);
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
