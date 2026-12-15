// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// icon-color: purple; icon-glyph: users-cog;
//
// AGY Office — status agent AI lu dari iPhone: session jalan / perlu dicek, tekanan context,
// tool yang diblok safety guard, dan TASKS.md.
// Data: hook agy-office nulis widget.json → Morning Desk (:8800) nyajiin di /api/widget/agy
//
// Ukuran: Small (angka besar), Medium (angka + 3 session), Large (5 session + tasks + tools),
//         Lock Screen Rectangular / Circular (context max %) / Inline.
//
// Ganti SITE ke alamat Mac mini lu lewat Tailscale, tanpa "/" di akhir.
const SITE = "http://mac-mini:8800";

const FEED = `${SITE}/api/widget/agy`;
const CACHE = "agy_office_widget.json";

const C = {
  bg: Color.dynamic(new Color("#F3F1F8"), new Color("#121119")),
  ink: Color.dynamic(new Color("#1A1726"), new Color("#ECEAF4")),
  dim: Color.dynamic(new Color("#6B6680"), new Color("#9C97B0")),
  green: Color.dynamic(new Color("#11845A"), new Color("#3FD18F")),
  red: Color.dynamic(new Color("#C4352B"), new Color("#FF6B5E")),
  amber: Color.dynamic(new Color("#B7791F"), new Color("#F4B740")),
  violet: Color.dynamic(new Color("#6D4AE0"), new Color("#A78BFA")),
};
const STATUS = {
  needs_attention: { dot: "●", c: C.red, label: "CEK" },
  running: { dot: "●", c: C.green, label: "JALAN" },
  idle: { dot: "○", c: C.dim, label: "IDLE" },
  finished: { dot: "○", c: C.dim, label: "SELESAI" },
};
const ctxColor = (p) => (p >= 85 ? C.red : p >= 70 ? C.amber : C.green);
const ago = (m) => (m == null ? "?" : m < 60 ? `${m}m` : m < 1440 ? `${Math.floor(m / 60)}j` : `${Math.floor(m / 1440)}h`);
const ktok = (n) => (n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : n >= 1e3 ? `${Math.round(n / 1e3)}k` : String(n || 0));

async function load() {
  const fm = FileManager.local();
  const path = fm.joinPath(fm.cacheDirectory(), CACHE);
  try {
    const r = new Request(FEED);
    r.timeoutInterval = 8;
    const d = await r.loadJSON();
    if (d && d.available) {
      fm.writeString(path, JSON.stringify(d));
      return { d, offline: false };
    }
    if (d && d.available === false && !fm.fileExists(path)) return { d: null, msg: d.reason };
  } catch (e) {
    // jatuh ke cache
  }
  if (fm.fileExists(path)) {
    const d = JSON.parse(fm.readString(path));
    if (d.generatedAt) d.age_min = Math.max(0, Math.round((Date.now() - d.generatedAt) / 60000));
    return { d, offline: true };
  }
  return { d: null, msg: "Mac mini nggak kejangkau. Cek Tailscale & SITE." };
}

function text(stack, s, size, color = C.ink, weight = "regular", lines = 1) {
  const t = stack.addText(String(s));
  t.font = weight === "bold" ? Font.boldSystemFont(size) : weight === "semibold" ? Font.semiboldSystemFont(size)
    : weight === "mono" ? Font.boldMonospacedSystemFont(size) : Font.systemFont(size);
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
function col(parent, spacing = 0) {
  const s = parent.addStack();
  s.layoutVertically();
  s.spacing = spacing;
  return s;
}

function header(w, d, offline) {
  const h = row(w, 5);
  text(h, "◆ AGY OFFICE", 11, C.violet, "bold");
  h.addSpacer();
  text(h, `${offline ? "⚠︎ " : ""}${ago(d.age_min)}`, 9, offline || d.age_min > 180 ? C.amber : C.dim, "semibold");
}

function stat(parent, value, label, color) {
  const s = col(parent, 0);
  text(s, value, 20, color, "mono");
  text(s, label, 8, C.dim, "bold");
}

function stats(w, d) {
  const c = d.counts || {};
  const r = row(w, 0);
  stat(r, c.running ?? 0, "JALAN", (c.running || 0) > 0 ? C.green : C.dim);
  r.addSpacer();
  stat(r, c.needsAttention ?? 0, "PERLU CEK", (c.needsAttention || 0) > 0 ? C.red : C.dim);
  r.addSpacer();
  stat(r, `${d.maxCtxPct ?? 0}%`, "CTX MAX", ctxColor(d.maxCtxPct || 0));
  r.addSpacer();
  stat(r, c.subagentsRunning ?? 0, "SUBAGENT", (c.subagentsRunning || 0) > 0 ? C.violet : C.dim);
}

function sessionRow(w, s) {
  const st = STATUS[s.status] || STATUS.idle;
  const r = row(w, 5);
  text(r, st.dot, 9, st.c, "bold");
  const c = col(r, 0);
  text(c, s.title, 10, C.ink, "semibold");
  const meta = [s.repo, s.lastTool, s.subagentsRunning ? `${s.subagentsRunning} sub` : null, `${ago(s.ageMin)}`].filter(Boolean).join(" · ");
  text(c, s.warning || meta, 8, s.warning ? C.red : C.dim);
  r.addSpacer();
  text(r, `${s.ctxPct}%`, 10, ctxColor(s.ctxPct), "mono");
}

function todayLine(w, d, size = 9) {
  const t = d.today || {};
  const r = row(w, 8);
  text(r, `${t.toolCalls || 0} tool`, size, C.ink, "semibold");
  text(r, `${ktok(t.tokens)} token`, size, C.dim, "semibold");
  text(r, `${t.blocked || 0} blok`, size, (t.blocked || 0) > 0 ? C.red : C.dim, "semibold");
  if (d.tasks) text(r, `☐ ${d.tasks.open}/${d.tasks.open + d.tasks.done}`, size, d.tasks.open ? C.amber : C.green, "semibold");
}

function small(w, d, offline) {
  header(w, d, offline);
  w.addSpacer(6);
  const c = d.counts || {};
  const r = row(w, 10);
  stat(r, c.running ?? 0, "JALAN", (c.running || 0) > 0 ? C.green : C.dim);
  stat(r, c.needsAttention ?? 0, "CEK", (c.needsAttention || 0) > 0 ? C.red : C.dim);
  w.addSpacer(4);
  const r2 = row(w, 4);
  text(r2, "ctx", 9, C.dim, "bold");
  text(r2, `${d.maxCtxPct ?? 0}%`, 12, ctxColor(d.maxCtxPct || 0), "mono");
  w.addSpacer();
  const top = (d.sessions || [])[0];
  if (top) text(w, top.title, 9, C.dim, "semibold", 2);
}

function medium(w, d, offline) {
  header(w, d, offline);
  w.addSpacer(5);
  stats(w, d);
  w.addSpacer(6);
  const list = (d.sessions || []).slice(0, 2);
  if (!list.length) text(w, "Nggak ada session 24 jam terakhir", 9.5, C.dim);
  list.forEach((s) => sessionRow(w, s));
  w.addSpacer();
  todayLine(w, d, 8.5);
}

function large(w, d, offline) {
  header(w, d, offline);
  w.addSpacer(6);
  stats(w, d);
  w.addSpacer(8);
  text(w, "SESSION", 8.5, C.dim, "bold");
  w.addSpacer(3);
  const list = (d.sessions || []).slice(0, 5);
  if (!list.length) text(w, "Nggak ada session 24 jam terakhir", 9.5, C.dim);
  list.forEach((s) => {
    sessionRow(w, s);
    w.addSpacer(3);
  });
  w.addSpacer(4);
  if (d.tasks && d.tasks.next) {
    const r = row(w, 4);
    text(r, "NEXT", 8.5, C.amber, "bold");
    text(r, d.tasks.next, 9, C.ink, "semibold");
  }
  if (d.topTools && d.topTools.length) {
    text(w, `Top tool: ${d.topTools.map((t) => `${t.name} ${t.n}`).join(" · ")}`, 8.5, C.dim);
  }
  if (d.lastBlocked) text(w, `⛔ ${d.lastBlocked.reason} (${ago(d.lastBlocked.ageMin)})`, 8.5, C.red, "semibold");
  w.addSpacer();
  todayLine(w, d, 9);
}

function lockRect(w, d) {
  const c = d.counts || {};
  text(w, `◆ ${c.running || 0} jalan · ${c.needsAttention || 0} cek`, 12, Color.white(), "semibold");
  text(w, `ctx max ${d.maxCtxPct || 0}% · ${(d.today || {}).toolCalls || 0} tool`, 11, Color.white());
  const top = (d.sessions || [])[0];
  text(w, top ? top.title : "idle", 11, Color.white());
}

function lockCircle(w, d) {
  w.addAccessoryWidgetBackground = true;
  const s = col(w, 0);
  text(s, "CTX", 8, Color.white(), "bold").centerAlignText();
  text(s, `${d.maxCtxPct || 0}%`, 15, Color.white(), "bold").centerAlignText();
}

const family = config.widgetFamily || "large";
const { d, offline, msg } = await load();
const w = new ListWidget();
w.refreshAfterDate = new Date(Date.now() + 10 * 60 * 1000);
const isLock = family.startsWith("accessory");
if (!isLock) {
  w.backgroundColor = C.bg;
  w.setPadding(12, 13, 10, 13);
}

if (!d) {
  text(w, "◆ AGY OFFICE", 11, isLock ? Color.white() : C.violet, "bold");
  text(w, msg || "Belum ada data", 9.5, isLock ? Color.white() : C.dim, "regular", 3);
} else if (family === "small") small(w, d, offline);
else if (family === "medium") medium(w, d, offline);
else if (family === "accessoryRectangular") lockRect(w, d);
else if (family === "accessoryCircular") lockCircle(w, d);
else if (family === "accessoryInline") text(w, `◆ ${(d.counts || {}).running || 0} jalan · ctx ${d.maxCtxPct || 0}%`, 12, Color.white());
else large(w, d, offline);

if (config.runsInWidget) Script.setWidget(w);
else if (family === "small") await w.presentSmall();
else if (family === "medium") await w.presentMedium();
else await w.presentLarge();
Script.complete();
