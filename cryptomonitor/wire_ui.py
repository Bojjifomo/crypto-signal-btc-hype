"""Self-contained newspaper shell. Remote values only enter escaped text nodes."""

from html import escape


def render_wire_html() -> str:
    return PAGE.replace(
        "@FILTERS@",
        "".join(
            f'<button data-filter="{escape(name)}">{escape(name)}</button>'
            for name in (
                "ALL",
                "MAKRO",
                "CRYPTO",
                "DEFI",
                "REGULASI",
                "SECURITY",
                "IHSG",
            )
        ),
    )


PAGE = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<link rel="icon" href="data:,"><title>The Wire · Macro &amp; Digital Assets</title>
<style>
:root {
  --paper: #f7f5ef;
  --ink: #171717;
  --dim: #525252;
  --red: #a01919;
  --green: #12613d;
  --rule: #85827b;
  --wash: #eae7de;
  --mono: ui-monospace, "SFMono-Regular", Consolas, "Liberation Mono", monospace;
  color-scheme: light;
}
:root.dark {
  --paper: #101214;
  --ink: #f2efe7;
  --dim: #b8bec4;
  --red: #ff8585;
  --green: #64d9a0;
  --rule: #777e85;
  --wash: #212529;
  color-scheme: dark;
}
* {
  box-sizing: border-box;
  min-width: 0;
}
body {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font:
    14px/1.4 Arial,
    sans-serif;
  overflow-wrap: anywhere;
  font-variant-numeric: tabular-nums;
}
.wrapper {
  max-width: 1640px;
  margin: auto;
  padding: 0 2.25vw 48px;
}
a,
button,
input,
summary {
  font: inherit;
  color: inherit;
  min-height: 44px;
  min-width: 44px;
  cursor: pointer;
}
a,
button,
summary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  text-decoration: none;
}
a:hover,
summary:hover {
  color: var(--red);
  text-decoration: underline;
}
button,
input {
  border: 1px solid var(--rule);
  background: transparent;
  padding: 0 12px;
  font-weight: bold;
}
button:hover,
button[aria-pressed="true"],
#refresh {
  background: var(--ink);
  color: var(--paper);
}
:focus-visible {
  outline: 3px solid var(--green);
  outline-offset: 2px;
}
.num {
  white-space: nowrap;
}
.num,
time,
small,
.tag,
.ticker,
table,
.metric,
#health,
svg text {
  font-family: var(--mono);
  font-variant-numeric: tabular-nums;
}
small,
time,
.tag,
.muted {
  color: var(--dim);
}
small,
.tag,
time {
  font-size: 11px;
  font-weight: bold;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.red,
.down {
  color: var(--red);
}
.up {
  color: var(--green);
}
.ticker {
  position: sticky;
  z-index: 5;
  top: 0;
  background: #161819;
  color: #fff;
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  font-size: 12px;
  text-align: center;
  padding: 7px 0;
}
.tick {
  border-right: 1px solid #555;
}
.tick b {
  color: #d5d5d5;
  display: block;
  font-size: 10px;
  letter-spacing: 0.04em;
}
.tick .up {
  color: #88efb9;
}
.tick .down {
  color: #ff9898;
}
header,
nav,
.spread {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
header {
  padding: 15px 0 12px;
  border-bottom: 4px double;
}
.brand {
  font:
    bold 54px/0.9 Georgia,
    serif;
  letter-spacing: -3px;
}
.brand i {
  color: var(--red);
}
.brand small {
  display: block;
  letter-spacing: 0.18em;
  margin-top: 9px;
  font: bold 10px Arial;
}
nav {
  font-size: 13px;
  font-weight: bold;
  gap: 15px;
}
#health {
  font-size: 11px;
  border: 1px solid var(--rule);
  border-radius: 24px;
  padding: 0 12px;
}
nav {
  position: relative;
}
summary:before {
  content: "＋";
  padding-right: 4px;
}
details[open] > summary:before {
  content: "−";
}
#sources {
  position: absolute;
  right: 0;
  z-index: 4;
  background: var(--paper);
  width: min(355px, 90vw);
  padding: 12px;
  border: 1px solid;
  max-height: 65vh;
  overflow: auto;
}
main {
  display: grid;
  grid-template-columns: 1fr 2fr 1fr;
  grid-template-areas: "left center right";
  margin-top: 15px;
}
.left {
  grid-area: left;
  padding-right: 16px;
}
.right {
  grid-area: right;
  padding-left: 16px;
}
.center {
  grid-area: center;
  border-inline: 1px solid var(--rule);
  padding: 0 20px;
}
section {
  border-top: 2px solid;
  margin-bottom: 22px;
}
h1,
h3 {
  font-family: Georgia, "Times New Roman", serif;
  margin: 0;
  line-height: 1.04;
}
h1 {
  text-wrap: balance;
  font-size: clamp(34px, 3.3vw, 62px);
  letter-spacing: -0.04em;
  margin: 12px 0 17px;
}
h2 {
  margin: 0 0 6px;
  padding: 9px 0 7px;
  font: bold 12px Arial;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  border-bottom: 1px solid var(--rule);
}
h3 {
  font-size: 21px;
}
p {
  margin: 7px 0;
}
.hero {
  border-top: 4px solid var(--red);
  padding-top: 9px;
}
.kicker {
  font-weight: 900;
  font-size: 12px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--red);
}
ol {
  list-style: none;
  counter-reset: line;
  padding: 0;
  margin: 6px 0 13px;
}
li {
  counter-increment: line;
  display: flex;
  gap: 10px;
  padding: 7px 0;
  border-top: 1px dotted var(--rule);
}
li:before {
  flex: none;
  content: "0" counter(line);
  font: bold 13px var(--mono);
  color: var(--red);
}
.regimes {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  background: var(--wash);
  font-size: 12px;
}
.regimes div {
  padding: 10px;
  border-left: 2px solid var(--rule);
}
.regimes div:first-child {
  border-color: var(--green);
}
.regimes div:last-child {
  border-color: var(--red);
}
.regimes b {
  display: block;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 3px;
}
.metric {
  display: flex;
  justify-content: space-between;
  gap: 7px;
  padding: 7px 0;
  font-size: 12px;
  border-bottom: 1px dotted var(--rule);
}
.metric span {
  color: var(--dim);
}
.metric strong {
  text-align: right;
  min-width: min(9ch, 40%);
}
.alert {
  border: 1px solid var(--red);
  color: var(--red);
  font-weight: bold;
  padding: 9px;
  margin: 6px 0;
}
table {
  border-collapse: collapse;
  width: 100%;
  font-size: 11px;
  table-layout: fixed;
  text-align: right;
}
td,
th {
  padding: 7px 2px;
  border-bottom: 1px solid var(--rule);
}
th {
  font-size: 10px;
  color: var(--dim);
}
td:first-child,
th:first-child {
  text-align: left;
  font-weight: bold;
}
td.hot {
  background: var(--red);
  color: var(--paper);
}
td.cold {
  background: var(--green);
  color: var(--paper);
}
#filters {
  display: flex;
  flex-wrap: wrap;
  margin: 5px 0;
  gap: 2px;
}
#filters button {
  font: bold 11px Arial;
  padding: 0 6px;
  flex: 1 0 auto;
  border: 0;
}
input {
  width: 100%;
  cursor: text;
  font-weight: normal;
}
input::placeholder {
  color: var(--dim);
}
article {
  border-bottom: 1px solid var(--rule);
  padding: 12px 0;
}
article a,
.headline {
  display: flex;
  justify-content: flex-start;
  width: 100%;
  font:
    bold 22px/1.13 Georgia,
    serif;
  letter-spacing: -0.02em;
}
article .spread {
  margin-bottom: 4px;
}
.item {
  border-bottom: 1px dotted var(--rule);
  padding: 7px 0;
}
.item a {
  text-align: left;
  justify-content: flex-start;
  width: 100%;
  font-weight: bold;
}
svg {
  width: 100%;
  display: block;
  margin: 8px 0;
  color: var(--ink);
}
svg text {
  font-size: 12px;
  fill: currentColor;
}
.chart {
  padding: 9px 0;
  border-bottom: 1px solid var(--rule);
}
#more {
  width: 100%;
  margin: 10px 0;
}
[hidden] {
  display: none !important;
}
@media (max-width: 1150px) {
  .ticker {
    grid-template-columns: repeat(6, 1fr);
    row-gap: 6px;
  }
  nav {
    gap: 8px;
  }
  header {
    justify-content: center;
  }
  .left {
    padding-right: 9px;
  }
  .right {
    padding-left: 9px;
  }
  .center {
    padding: 0 12px;
  }
}
@media (max-width: 900px) {
  .wrapper {
    padding: 0 14px 20px;
  }
  .ticker {
    grid-template-columns: repeat(4, 1fr);
    font-size: 11px;
    line-height: 1.2;
  }
  .tick b {
    font-size: 9px;
  }
  header {
    gap: 6px;
  }
  .brand {
    font-size: 43px;
    text-align: center;
  }
  nav {
    width: 100%;
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    font-size: 12px;
    gap: 4px;
  }
  nav button {
    padding: 0 4px;
  }
  #health {
    font-size: 10px;
    padding: 3px 5px;
    border-radius: 4px;
    text-align: center;
    width: 100%;
  }
  #sources {
    right: auto;
    left: 50%;
    transform: translateX(-50%);
  }
  main {
    display: flex;
    flex-direction: column;
  }
  .left,
  .center,
  .right {
    display: contents;
  }
  #verdict {
    order: -4;
  }
  .hero {
    order: -5;
  }
  #personal {
    order: -3;
  }
  #stories {
    order: -2;
  }
  #charts {
    order: -1;
  }
  h1 {
    font-size: 35px;
  }
  .regimes div {
    padding: 7px;
  }
  .metric,
  table {
    font-size: 13px;
  }
  section {
    margin-bottom: 16px;
  }
  #filters button {
    padding: 0 11px;
  }
}
</style></head><body>
<div id="ticker" class="ticker" aria-label="Market tape"></div>
<div class="wrapper">
<header><div class="brand">The <i>Wire</i><small>Macro &amp; digital assets</small></div>
<nav><a href="/">LP Desk</a><a href="/lp-pulse">LP Pulse</a><a href="/dashboard">Dashboard</a>
<button id="theme">Dark ink</button><details><summary id="health">Connecting</summary><div id="sources"></div></details>
<button id="refresh">Refresh Wire</button></nav></header>
<p id="notice" class="red" role="status"></p>
<main>
<aside class="left">
<section id="verdict"></section><section id="perps"></section>
<section id="odds"></section><section id="hacks"></section><section id="macro"></section>
</aside>
<div class="center">
<section class="hero" id="brief"></section>
<section id="stories"><div class="spread"><h3>The live wire</h3><small id="count"></small></div>
<div id="filters">@FILTERS@</div>
<input id="search" type="search" placeholder="Search headlines, symbols or publishers" aria-label="Search headlines">
<div id="news"></div><button id="more" hidden>More headlines ↓</button></section>
<section id="charts"></section></div>
<aside class="right">
<section id="personal"></section><section id="guard"></section>
<section id="entries"></section><section id="watch"></section>
<section id="events"></section><section id="predictions"></section>
</aside>
</main></div>
<script>
"use strict";
const $ = (id) => document.getElementById(id);
const esc = (v) =>
  String(v ?? "—").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const figures = (v) =>
  esc(v).replace(/-?\d[\d,.]*[%×]?/g, (m) => '<span class="num">' + m + "</span>");
const n = (v, d = 2, s = "") =>
  Number.isFinite(v) ? v.toLocaleString("en-US", { maximumFractionDigits: d }) + s : "—";
const pct = (v) => n(v, 2, "%");
const money = (v) =>
  Number.isFinite(v)
    ? "$" + v.toLocaleString("en-US", { notation: "compact", maximumFractionDigits: 1 })
    : "—";
const sign = (v) => (v > 0 ? "up" : v < 0 ? "down" : "");
const stamp = (t) =>
  t
    ? new Date(t * 1000).toLocaleString("en-GB", {
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
        timeZone: "UTC",
      }) + " UTC"
    : "—";
const metric = (k, v, c = "") =>
  '<div class="metric"><span>' +
  esc(k) +
  '</span><strong class="' +
  c +
  '">' +
  esc(v) +
  "</strong></div>";
const blank = '<p class="muted">No verified data yet.</p>';
const small = (v) => "<small>" + esc(v) + "</small>";
const title = (v) => "<h2>" + esc(v) + "</h2>";
const panel = (id, name, body, source) =>
  ($(id).innerHTML = title(name) + (source ? status(source) : "") + (body || blank));
const link = (v, label) => {
  try {
    const u = new URL(v);
    if (["http:", "https:"].includes(u.protocol) && !u.username && !u.password)
      return (
        '<a target="_blank" rel="noopener noreferrer" href="' +
        esc(u.href) +
        '">' +
        esc(label) +
        "</a>"
      );
  } catch {}
  return "<span>" + esc(label) + "</span>";
};
let data,
  filter = "ALL",
  limit = 12;
function status(key) {
  const v = data.health.sources[key];
  return v?.status === "live"
    ? ""
    : small(
        (v?.status || "unavailable") +
          (v?.age_s != null ? " · " + Math.floor(v.age_s / 60) + "m old" : ""),
      );
}
function theme(dark) {
  document.documentElement.classList.toggle("dark", dark);
  $("theme").textContent = dark ? "Light paper" : "Dark ink";
  localStorage.setItem("wire-theme", dark ? "dark" : "light");
}
theme(
  (localStorage.getItem("wire-theme") ||
    (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark",
);
$("theme").onclick = () => theme(!document.documentElement.classList.contains("dark"));
function news() {
  const term = $("search").value.trim().toLowerCase();
  const rows = (data?.news || []).filter(
    (r) =>
      (filter === "ALL" ||
        filter === r.category ||
        (filter === "CRYPTO" &&
          (r.category === "INSTITUSI" ||
            r.category === "DEFI" ||
            r.assets.some((a) => !["IHSG", "^TNX"].includes(a))))) &&
      [r.title, ...r.assets, ...r.sources].join(" ").toLowerCase().includes(term),
  );
  $("count").textContent = rows.length + " stories";
  document
    .querySelectorAll("[data-filter]")
    .forEach((b) => b.setAttribute("aria-pressed", b.dataset.filter === filter));
  $("news").innerHTML =
    rows
      .slice(0, limit)
      .map(
        (r) =>
          '<article><div class="spread"><small>' +
          (r.breaking ? '<b class="red">BREAKING · </b>' : "") +
          esc(r.category) +
          (r.stale ? " · STALE" : "") +
          "</small><time>" +
          stamp(r.published_at) +
          '</time></div><div class="headline">' +
          link(r.url, r.title) +
          "</div>" +
          small(r.sources.join(" + ") + "   /   " + r.assets.join(" · ")) +
          "</article>",
      )
      .join("") || '<p class="muted">No matching headlines.</p>';
  $("more").hidden = rows.length <= limit;
}
$("filters").onclick = (e) => {
  if (e.target.dataset.filter) {
    filter = e.target.dataset.filter;
    limit = 12;
    news();
  }
};
$("search").oninput = () => {
  limit = 12;
  news();
};
$("more").onclick = () => {
  limit += 12;
  news();
};
function historyChart(label, rows, color, key) {
  const values = rows.map((p) => p.value).filter(Number.isFinite);
  if (!values.length) return title(label) + status(key) + blank;
  const lo = Math.min(...values),
    hi = Math.max(...values);
  const points = values
    .map(
      (v, i) =>
        (i * 520) / Math.max(values.length - 1, 1) +
        "," +
        (hi === lo ? 46 : 85 - (78 * (v - lo)) / (hi - lo)),
    )
    .join(" ");
  return (
    '<div class="chart">' +
    metric(label, money(values.at(-1))) +
    status(key) +
    '<svg role="img" aria-label="' +
    esc(label) +
    '" viewBox="0 0 520 110"><path d="M0 46H520 M0 86H520" stroke="var(--rule)" stroke-dasharray="3 4"/><polyline points="' +
    points +
    '" fill="none" stroke="var(--' +
    color +
    ')" stroke-width="2.5"/><text y="105">' +
    stamp(rows[0].ts).slice(0, 6) +
    '</text><text x="520" y="105" text-anchor="end">' +
    stamp(rows.at(-1).ts).slice(0, 6) +
    "</text></svg></div>"
  );
}
function bars(label, rows, field, key) {
  const items = rows.filter((r) => Number.isFinite(r[field])).slice(0, 8);
  const max = Math.max(...items.map((r) => Math.abs(r[field])), 1);
  const center = field === "change_24h_pct",
    base = center ? 275 : 150;
  return (
    title(label) +
    status(key) +
    (items.length
      ? '<svg role="img" aria-label="' +
        esc(label) +
        '" viewBox="0 0 520 ' +
        items.length * 26 +
        '">' +
        items
          .map((r, i) => {
            const v = r[field],
              width = (Math.abs(v) / max) * (center ? 140 : 260),
              y = i * 26;
            return (
              '<text x="0" y="' +
              (y + 16) +
              '">' +
              esc(String(center ? r.symbol : r.name).slice(0, 17)) +
              '</text><rect x="' +
              (base - (v < 0 ? width : 0)) +
              '" y="' +
              (y + 4) +
              '" height="14" width="' +
              width +
              '" fill="var(--' +
              (v < 0 ? "red" : "green") +
              ')"/><text x="518" y="' +
              (y + 16) +
              '" text-anchor="end">' +
              (center ? pct(v) : money(v)) +
              "</text>"
            );
          })
          .join("") +
        "</svg>"
      : blank)
  );
}
function render(x) {
  data = x;
  const h = x.health,
    d = x.desk,
    f = d.farmer,
    l = d.lp,
    b = x.brief,
    flows = x.flows;
  $("health").textContent =
    h.live +
    "/" +
    h.total +
    " live · " +
    h.stale +
    " stale" +
    (h.unavailable ? " · " + h.unavailable + " off" : "");
  $("sources").innerHTML = Object.entries(h.sources)
    .map(([k, v]) =>
      metric(
        k,
        v.status +
          " " +
          (v.error || "") +
          (v.age_s != null ? " " + Math.floor(v.age_s / 60) + "m" : ""),
        v.status === "live" ? "up" : "red",
      ),
    )
    .join("");
  $("refresh").textContent = x.refreshing ? "Refreshing…" : "Refresh Wire";
  $("notice").textContent =
    x.status === "warming_up"
      ? "Loading independently verified feeds…"
      : x.status === "unavailable"
        ? "Feeds unavailable. Check source health for details."
        : "";
  $("ticker").innerHTML = Object.entries(x.tape)
    .map(([k, q]) => {
      const label =
        {
          TNX: "^TNX",
          USDIDR: "USD/IDR",
          FNG: "F&G",
          STABLE_7D: "Stable 7d",
          HL_BTC_FUNDING: "HL BTC APR",
        }[k] || k;
      return (
        '<div class="tick"><b>' +
        esc(label) +
        '</b><span class="' +
        sign(q?.change_pct ?? (k.includes("_") ? q?.value : 0)) +
        '">' +
        n(q?.value, 2, k.includes("_") || k === "TNX" ? "%" : "") +
        (q?.stale ? " *" : "") +
        "</span></div>"
      );
    })
    .join("");
  const dca = Object.entries(d.dca)
    .map(([s, r]) =>
      metric(s + " DCA v2", n(r.multiplier, 2, "×") + (r.invalidated ? " · INVALID" : "")),
    )
    .join("");
  panel(
    "verdict",
    "Morning verdict",
    dca +
      metric("Bond regime", d.bond.regime) +
      metric("SOL LP mode", l.mode) +
      metric("Venue safety", d.venue_status) +
      small("Desk · " + stamp(d.as_of)),
  );
  $("brief").innerHTML =
    '<div class="spread"><span class="kicker">ZeroHedge Morning Tape</span>' +
    small(stamp(x.generated_at)) +
    "</div><h1>" +
    figures(b.headline) +
    "</h1>" +
    small("What actually matters") +
    "<ol>" +
    b.bullets.map((t) => "<li><span>" + figures(t) + "</span></li>").join("") +
    '</ol><div class="regimes">' +
    Object.entries(b.regime)
      .map(
        ([k, v]) =>
          '<div><b class="' +
          (k === "bull" ? "up" : k === "bear" ? "red" : "") +
          '">' +
          esc(k) +
          "</b>" +
          figures(v || "No confirmation") +
          "</div>",
      )
      .join("") +
    "</div>" +
    (b.synthesis ? "<p>" + small("Local synthesis") + " " + esc(b.synthesis) + "</p>" : "");
  const expanded = $("perps").querySelector("details")?.open;
  const perps = x.derivatives.perps;
  panel(
    "perps",
    "Hyperliquid · OI & funding",
    perps.length
      ? "<table><thead><tr><th>PERP</th><th>MARK</th><th>24H</th><th>OI $</th><th>APR</th></tr></thead><tbody>" +
          perps
            .map(
              (r) =>
                "<tr><td>" +
                esc(r.symbol) +
                "</td><td>" +
                n(r.mark, r.mark < 1 ? 5 : 2) +
                '</td><td class="' +
                sign(r.change_24h_pct) +
                '">' +
                pct(r.change_24h_pct) +
                "</td><td>" +
                money(r.oi_usd) +
                '</td><td class="' +
                (r.funding_apr_pct > 20 ? "hot" : r.funding_apr_pct < 0 ? "cold" : "") +
                '">' +
                pct(r.funding_apr_pct) +
                "</td></tr>",
            )
            .join("") +
          "</tbody></table><details><summary>Volume &amp; premium</summary>" +
          perps
            .map((r) => metric(r.symbol, money(r.volume_24h_usd) + " / " + pct(r.premium_pct)))
            .join("") +
          "</details>"
      : "",
    "hl_perps",
  );
  if (expanded && $("perps").querySelector("details"))
    $("perps").querySelector("details").open = true;
  const odds = Object.entries(x.predictions.ladders)
    .map(
      ([k, rows]) =>
        title(k) +
        (rows.length
          ? rows
              .map(
                (r) =>
                  '<div class="item">' +
                  small(stamp(r.expiry)) +
                  " " +
                  esc(r.event) +
                  metric(r.direction + " $" + n(r.strike), pct(r.probability_pct)) +
                  "</div>",
              )
              .join("")
          : "No monthly strikes"),
    )
    .join("");
  panel("odds", "Polymarket · monthly odds", odds, "poly_crypto");
  panel(
    "hacks",
    "Security · 120 days",
    flows.hacks
      .slice(0, 8)
      .map((r) => metric(r.name, money(r.amount_usd), "red") + small(stamp(r.ts)))
      .join("") || "<p>No incident records available.</p>",
    "llama_hacks",
  );
  panel(
    "macro",
    "Macro & volatility",
    Object.entries(x.macro)
      .map(([k, r]) =>
        metric(
          k + (r.stale ? " *" : ""),
          n(r.value) + " / " + pct(r.change_pct),
          sign(r.change_pct),
        ),
      )
      .join("") +
      Object.entries(x.derivatives.dvol)
        .map(
          ([s, r]) =>
            title(s + " DVOL") +
            status("dvol_" + s.toLowerCase()) +
            metric("Index", n(r?.value)) +
            metric("Δ 24h / 7d", n(r?.delta_24h) + " / " + n(r?.delta_7d)),
        )
        .join("") +
      small("* stale quote"),
  );
  panel(
    "personal",
    "LP & 1-Bin Farmer",
    (f.requires_attention || l.requires_attention
      ? '<div class="alert">Requires attention · ' +
        (f.requires_attention ? "Farmer " : "") +
        (l.requires_attention ? "LP failures" : "") +
        "</div>"
      : "") +
      metric("LP Terminal", l.available ? "Connected" : "Unavailable") +
      metric("Running / failed 24h", n(l.active) + " / " + n(l.failures)) +
      metric("Net alpha", money(l.alpha)) +
      title("Pulse · active LPs") +
      (Object.entries(l.pulse)
        .map(([k, v]) => metric(k, n(v)))
        .join("") || small("Pulse cache pending")) +
      title("1-Bin Farmer") +
      (f.available
        ? metric("Active / tasks", n(f.active) + " / " + n(f.tasks)) +
          metric("Alerts / tape", n(f.attention_count) + " / " + n(f.tape_count)) +
          small("Journal · " + stamp(f.journal_at))
        : small("Local data unavailable")),
  );
  panel(
    "guard",
    "Venue safety guard",
    (!d.usdc ? small("Peg data unavailable · verify independently") : "") +
      metric("USDC peg", n(d.usdc, 5)) +
      Object.values(d.venue)
        .map(
          (r) =>
            metric(r.name, r.status, r.requires_attention ? "red" : "") +
            small("TVL " + money(r.tvl)),
        )
        .join(""),
  );
  panel(
    "entries",
    "DCA v2 & reversal",
    Object.entries(d.dca)
      .map(([s, r]) => {
        const z = d.reversal[s];
        return (
          title(s + " · " + n(r.multiplier, 2, "×")) +
          small(r.label) +
          (r.zones || [])
            .map((a, i) => metric("DCA " + (i + 1), n(a.low) + " – " + n(a.high)))
            .join("") +
          metric("Reversal", z.status) +
          metric("Entry zone", n(z.entry_low) + " – " + n(z.entry_high))
        );
      })
      .join(""),
  );
  panel(
    "watch",
    "IHSG watch",
    metric("Readiness", n(d.ihsg.IHSG.score) + "/5") +
      small(d.ihsg.IHSG.status) +
      Object.values(d.ihsg)
        .map((r) =>
          metric(
            r.symbol + (r.stale ? " *" : ""),
            n(r.price) + " / " + pct(r.change_pct),
            sign(r.change_pct),
          ),
        )
        .join(""),
  );
  panel(
    "events",
    "Upcoming catalysts",
    d.catalysts
      .map(
        (r) =>
          '<div class="item">' +
          small(r.when) +
          "<p>" +
          esc(r.title) +
          "</p>" +
          small(r.impact) +
          "</div>",
      )
      .join(""),
  );
  panel(
    "predictions",
    "Most traded events",
    x.predictions.events
      .map(
        (r) =>
          '<div class="item">' +
          link(r.url, r.title) +
          small("24h · " + money(r.volume_24h)) +
          "</div>",
      )
      .join(""),
    "poly_crypto",
  );
  panel(
    "charts",
    "Price & liquidity",
    historyChart("Bitcoin · 90 days", x.market.btc_90d, "red", "cg_btc90") +
      historyChart("Stable supply · 180 days", flows.stable_180d, "green", "llama_stable_chart") +
      bars("Fee leaders · 24h", flows.fees, "fees_24h", "llama_fees") +
      bars("Top movers · 24h", x.market.movers, "change_24h_pct", "cg_markets"),
  );
  news();
}
let timer,
  seq = 0;
async function load(force = false) {
  const ticket = ++seq;
  clearTimeout(timer);
  let delay = 15000;
  try {
    if (force) {
      const ack = await fetch("/api/wire/refresh", { method: "POST" });
      if (!ack.ok) throw Error();
    }
    const response = await fetch("/api/wire", { cache: "no-store" });
    if (!response.ok) throw Error();
    const x = await response.json();
    if (ticket !== seq) return;
    if (
      !data ||
      x.generated_at !== data.generated_at ||
      x.refreshing !== data.refreshing ||
      x.health.live !== data.health.live ||
      x.health.unavailable !== data.health.unavailable ||
      $("notice").textContent.startsWith("Wire update")
    )
      render(x);
    if (x.refreshing) delay = 2500;
  } catch {
    $("notice").textContent = "Wire update unavailable. Displaying the last received edition.";
  } finally {
    if (ticket === seq) timer = setTimeout(() => load(), delay);
  }
}
$("refresh").onclick = () => load(true);
load();
</script></body></html>"""
