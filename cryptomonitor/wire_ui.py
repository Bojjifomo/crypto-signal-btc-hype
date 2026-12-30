"""Self-contained broadsheet UI for The Crypto Wire (/wire).

Remote values only enter escaped text nodes. Zero external CDNs or network
egress from the browser. Semantic tokens support warm Paper and Night modes.
"""

from html import escape

_FILTERS = (
    ("ALL", "All"),
    ("MAKRO", "Macro"),
    ("CRYPTO", "Crypto"),
    ("DEFI", "DeFi"),
    ("REGULASI", "Policy"),
    ("SECURITY", "Security"),
    ("IHSG", "IHSG"),
)


def render_wire_html() -> str:
    return PAGE.replace(
        "@FILTERS@",
        "".join(
            f'<button type="button" data-filter="{escape(code)}" aria-pressed="{"true" if code == "ALL" else "false"}">{escape(label)}</button>'
            for code, label in _FILTERS
        ),
    )


PAGE = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<link rel="icon" href="data:,"><title>The Crypto Wire · Macro, On-Chain &amp; Desk</title>
<style>
:root {
  --paper: #f7f4ed;
  --surface: #fffdf8;
  --wash: #efeae0;
  --ink: #191714;
  --ink-2: #48433c;
  --dim: #615c53;
  --red: #a61c1c;
  --red-bg: #fbe9e8;
  --green: #14633e;
  --green-bg: #e5f4ec;
  --amber: #9a5b0a;
  --amber-bg: #fbf1df;
  --rule: #cfc8ba;
  --rule-strong: #23201c;
  --tape-bg: #1b1916;
  --tape-ink: #f4f0e8;
  --tape-dim: #b8b1a5;
  --tape-rule: rgba(244, 240, 232, 0.14);
  --tape-up: #7be8b0;
  --tape-down: #ff9490;
  --focus: #14633e;
  --radius-sm: 4px;
  --radius-md: 8px;
  --sans: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", system-ui, sans-serif;
  --serif: Georgia, "Iowan Old Style", "Times New Roman", serif;
  --mono: "SF Mono", ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
  --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  --z-popover: 20;
  --z-sticky: 30;
  color-scheme: light;
}
:root.dark {
  --paper: #131210;
  --surface: #1b1916;
  --wash: #221f1b;
  --ink: #f3efe7;
  --ink-2: #cac4b8;
  --dim: #9e978b;
  --red: #f2746e;
  --red-bg: rgba(242, 116, 110, 0.16);
  --green: #5ad699;
  --green-bg: rgba(90, 214, 153, 0.15);
  --amber: #f0b054;
  --amber-bg: rgba(240, 176, 84, 0.15);
  --rule: #38332c;
  --rule-strong: #e8e2d6;
  --tape-bg: #0c0b09;
  --tape-ink: #f3efe7;
  --tape-dim: #a19a8e;
  --tape-rule: rgba(243, 239, 231, 0.12);
  --tape-up: #6ee7a8;
  --tape-down: #ff8e8a;
  --focus: #5ad699;
  color-scheme: dark;
}
* {
  box-sizing: border-box;
  min-width: 0;
}
html {
  background: var(--paper);
}
body {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font: 14px/1.5 var(--sans);
  overflow-wrap: anywhere;
  font-variant-numeric: tabular-nums;
  -webkit-font-smoothing: antialiased;
}
.wrapper {
  max-width: 1560px;
  margin: 0 auto;
  padding: 0 clamp(14px, 2.2vw, 32px) 56px;
}

/* Interactive controls */
a,
button,
input,
summary {
  font: inherit;
  color: inherit;
}
a {
  text-decoration: none;
  transition: color 150ms var(--ease-out);
}
a:hover,
summary:hover {
  color: var(--red);
  text-decoration: underline;
  text-underline-offset: 2px;
}
button,
input,
summary,
nav a {
  min-height: 44px;
}
button,
summary,
nav a {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}
button,
input {
  border: 1px solid var(--rule);
  border-radius: var(--radius-sm);
  background: var(--surface);
  padding: 0 12px;
  transition: background-color 150ms var(--ease-out), border-color 150ms var(--ease-out), color 150ms var(--ease-out), transform 120ms var(--ease-out);
}
button {
  font-size: 12.5px;
  font-weight: 650;
  white-space: nowrap;
}
button:hover {
  border-color: var(--rule-strong);
  background: var(--wash);
}
button:active {
  transform: scale(0.98);
}
button[aria-pressed="true"] {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--paper);
}
button:disabled,
button[aria-busy="true"] {
  opacity: 0.65;
  cursor: progress;
}
.btn-primary {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--paper);
}
.btn-primary:hover {
  background: var(--ink-2);
  border-color: var(--ink-2);
  color: var(--paper);
}
:focus-visible {
  outline: 2px solid var(--focus);
  outline-offset: 2px;
}

/* Type helpers */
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
.pill,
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
  font-weight: 600;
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

/* Market Tape */
.ticker {
  position: sticky;
  z-index: var(--z-sticky);
  top: 0;
  background: var(--tape-bg);
  color: var(--tape-ink);
  border-bottom: 1px solid var(--tape-rule);
  display: flex;
  overflow-x: auto;
  scrollbar-width: none;
  scroll-snap-type: x proximity;
  font-size: 12px;
}
.ticker::-webkit-scrollbar {
  display: none;
}
.tick {
  flex: 1 0 auto;
  min-width: 96px;
  padding: 7px 10px;
  text-align: center;
  border-right: 1px solid var(--tape-rule);
  scroll-snap-align: start;
}
.tick:last-child {
  border-right: 0;
}
.tick b {
  color: var(--tape-dim);
  display: block;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.06em;
  margin-bottom: 1px;
}
.tick .up {
  color: var(--tape-up);
}
.tick .down {
  color: var(--tape-down);
}

/* Masthead */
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
  padding: 18px 0 14px;
  border-bottom: 3px double var(--rule-strong);
  gap: 14px;
}
.brand-wrap {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.brand {
  font: 700 clamp(30px, 3vw, 46px)/0.96 var(--serif);
  letter-spacing: -0.025em;
  color: var(--ink);
}
.brand i {
  font-style: italic;
  color: var(--red);
}
.edition-line {
  font-family: var(--mono);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--dim);
}
nav {
  position: relative;
  font-size: 13px;
  font-weight: 600;
  gap: 6px;
}
.nav-links {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  margin-right: 6px;
}
nav a {
  padding: 0 10px;
  border-radius: var(--radius-sm);
  color: var(--ink-2);
}
nav a:hover {
  background: var(--wash);
  color: var(--ink);
  text-decoration: none;
}
.nav-controls {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
#health {
  font-size: 11px;
  font-weight: 650;
  border: 1px solid var(--rule);
  border-radius: 999px;
  background: var(--surface);
  padding: 0 12px;
  gap: 6px;
  list-style: none;
}
#health::-webkit-details-marker {
  display: none;
}
.health-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--green);
  flex: none;
}
.health-dot.warn {
  background: var(--amber);
}
.health-dot.err {
  background: var(--red);
}
#sources {
  position: absolute;
  right: 0;
  top: calc(100% + 6px);
  z-index: var(--z-popover);
  background: var(--surface);
  width: min(360px, 92vw);
  padding: 12px 14px;
  border: 1px solid var(--rule-strong);
  border-radius: var(--radius-md);
  box-shadow: 0 12px 30px rgba(20, 16, 12, 0.16);
  max-height: 62vh;
  overflow: auto;
}
.sources-head {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--dim);
  padding-bottom: 6px;
  margin-bottom: 4px;
  border-bottom: 1px solid var(--rule);
}

/* Status Notice Banner */
.notice-bar {
  margin: 12px 0 0;
  padding: 9px 12px;
  border: 1px solid var(--rule);
  border-radius: var(--radius-sm);
  background: var(--wash);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  font-size: 12.5px;
  color: var(--ink-2);
}
.notice-bar.is-error {
  border-color: var(--red);
  background: var(--red-bg);
  color: var(--red);
  font-weight: 600;
}
.notice-bar button {
  padding: 0 12px;
  font-size: 12px;
}

/* 3-Column Broadsheet Grid */
main {
  display: grid;
  grid-template-columns: minmax(250px, 1fr) minmax(0, 2.05fr) minmax(250px, 1fr);
  grid-template-areas: "left center right";
  margin-top: 18px;
  align-items: start;
}
.left {
  grid-area: left;
  padding-right: 18px;
}
.right {
  grid-area: right;
  padding-left: 18px;
}
.center {
  grid-area: center;
  border-inline: 1px solid var(--rule);
  padding: 0 24px;
}
section {
  border-top: 2px solid var(--rule-strong);
  margin-bottom: 24px;
}
.panel-priority {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-top: 3px solid var(--rule-strong);
  border-radius: var(--radius-sm);
  padding: 12px 14px 10px;
}
.panel-priority h2 {
  padding-top: 0;
}

h1,
h3 {
  font-family: var(--serif);
  margin: 0;
  line-height: 1.08;
}
h1 {
  text-wrap: balance;
  font-size: clamp(28px, 2.75vw, 44px);
  letter-spacing: -0.025em;
  margin: 10px 0 14px;
}
h2 {
  margin: 0 0 8px;
  padding: 9px 0 7px;
  font: 700 11px/1.2 var(--sans);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ink-2);
  border-bottom: 1px solid var(--rule);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.subhead {
  margin: 12px 0 4px;
  padding-bottom: 4px;
  font: 700 10.5px/1.2 var(--mono);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--dim);
  border-bottom: 1px solid var(--rule);
}
h3 {
  font-size: 22px;
  letter-spacing: -0.015em;
}
p {
  margin: 7px 0;
  max-width: 68ch;
  text-wrap: pretty;
}

/* Hero Morning Edition */
.hero {
  border-top: 4px solid var(--red);
  padding-top: 12px;
}
.kicker {
  font-weight: 800;
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--red);
}
ol {
  list-style: none;
  counter-reset: line;
  padding: 0;
  margin: 4px 0 16px;
}
li {
  counter-increment: line;
  display: flex;
  align-items: baseline;
  gap: 11px;
  padding: 8px 0;
  border-top: 1px dotted var(--rule);
  font-size: 14px;
  line-height: 1.48;
}
li:before {
  flex: none;
  content: "0" counter(line);
  font: 700 12px var(--mono);
  color: var(--red);
}
.regimes {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1px;
  background: var(--rule);
  border: 1px solid var(--rule);
  border-radius: var(--radius-sm);
  overflow: hidden;
  font-size: 12px;
}
.regimes div {
  padding: 10px 11px;
  background: var(--surface);
  border-top: 3px solid var(--rule);
}
.regimes div:first-child {
  border-top-color: var(--green);
}
.regimes div:last-child {
  border-top-color: var(--red);
}
.regimes b {
  display: block;
  font-family: var(--mono);
  font-size: 10.5px;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  margin-bottom: 4px;
}
.synth-note {
  margin-top: 12px;
  padding: 9px 11px;
  background: var(--wash);
  border-radius: var(--radius-sm);
  font-size: 12.5px;
  color: var(--ink-2);
}

/* Badges & Metrics */
.pill {
  display: inline-flex;
  align-items: center;
  padding: 2px 7px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  line-height: 1.3;
  white-space: nowrap;
}
.pill-up {
  background: var(--green-bg);
  color: var(--green);
}
.pill-down {
  background: var(--red-bg);
  color: var(--red);
}
.pill-warn {
  background: var(--amber-bg);
  color: var(--amber);
}
.pill-neutral {
  background: var(--wash);
  color: var(--ink-2);
}

.metric {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
  padding: 6px 0;
  font-size: 12px;
  border-bottom: 1px dotted var(--rule);
}
.metric:last-of-type {
  border-bottom: 0;
}
.metric span {
  color: var(--ink-2);
}
.metric strong {
  text-align: right;
  font-weight: 650;
  min-width: min(9ch, 45%);
}
.alert {
  border: 1px solid var(--red);
  background: var(--red-bg);
  color: var(--red);
  border-radius: var(--radius-sm);
  font-size: 12px;
  font-weight: 700;
  padding: 8px 10px;
  margin: 0 0 8px;
}

/* Data Tables */
.table-wrap {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}
table {
  border-collapse: collapse;
  width: 100%;
  font-size: 11.5px;
  text-align: right;
}
td,
th {
  padding: 6px 4px;
  border-bottom: 1px solid var(--rule);
  white-space: nowrap;
}
th {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.05em;
  color: var(--dim);
}
td:first-child,
th:first-child {
  text-align: left;
  font-weight: 700;
  padding-left: 0;
}
td:last-child,
th:last-child {
  padding-right: 0;
}
tbody tr:hover td {
  background: var(--wash);
}
td.hot {
  background: var(--red-bg);
  color: var(--red);
  font-weight: 700;
}
td.cold {
  background: var(--green-bg);
  color: var(--green);
  font-weight: 700;
}
details.sub-drawer summary {
  justify-content: flex-start;
  font-size: 11.5px;
  font-weight: 650;
  color: var(--ink-2);
  gap: 5px;
}
details.sub-drawer summary::before {
  content: "+";
  font-family: var(--mono);
}
details.sub-drawer[open] summary::before {
  content: "-";
}

/* Live Wire Filters & Feed */
#stories .spread {
  margin-bottom: 8px;
}
#filters {
  display: flex;
  gap: 5px;
  margin: 8px 0 10px;
  overflow-x: auto;
  scrollbar-width: none;
  padding-bottom: 2px;
}
#filters::-webkit-scrollbar {
  display: none;
}
#filters button {
  font: 650 11.5px var(--sans);
  padding: 0 12px;
  min-height: 36px;
  flex: 0 0 auto;
  border-radius: 999px;
}
.search-wrap {
  margin-bottom: 8px;
}
input[type="search"] {
  width: 100%;
  cursor: text;
  font-weight: 400;
  font-size: 13.5px;
}
input::placeholder {
  color: var(--dim);
}
article {
  border-bottom: 1px solid var(--rule);
  padding: 13px 0;
}
article:last-child {
  border-bottom: 0;
}
article .spread {
  margin-bottom: 5px;
}
.story-meta {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.headline a,
.headline span {
  display: block;
  width: 100%;
  text-align: left;
  font: 700 19px/1.22 var(--serif);
  letter-spacing: -0.015em;
  padding: 2px 0;
  color: var(--ink);
}
.headline a:hover {
  color: var(--red);
}
.byline {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 5px;
}
.asset-chip {
  font-family: var(--mono);
  font-size: 10px;
  font-weight: 650;
  padding: 1px 6px;
  border-radius: var(--radius-sm);
  background: var(--wash);
  color: var(--ink-2);
}

/* Rail Items */
.item {
  border-bottom: 1px dotted var(--rule);
  padding: 8px 0;
}
.item:last-child {
  border-bottom: 0;
}
.item a {
  display: block;
  width: 100%;
  text-align: left;
  font-weight: 650;
  line-height: 1.35;
  padding: 2px 0;
}
.item-title {
  margin: 3px 0;
  font-weight: 600;
  font-size: 13px;
  line-height: 1.35;
}

/* Charts */
svg {
  width: 100%;
  display: block;
  margin: 8px 0 4px;
  color: var(--ink);
}
svg text {
  font-size: 11px;
  fill: var(--dim);
}
.chart {
  padding: 10px 0 12px;
  border-bottom: 1px solid var(--rule);
}
.chart:last-child {
  border-bottom: 0;
}
#more {
  width: 100%;
  margin: 12px 0 4px;
}

/* Skeleton Loading */
.skel {
  height: 14px;
  border-radius: var(--radius-sm);
  background: var(--wash);
  margin: 8px 0;
  animation: pulse 1.4s ease-in-out infinite;
}
.skel.h1 {
  height: 36px;
  width: 92%;
}
.skel.w60 {
  width: 60%;
}
.skel.w80 {
  width: 80%;
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.45; }
}

.empty-state {
  font-size: 12.5px;
  color: var(--dim);
  padding: 8px 0;
  margin: 0;
}
[hidden] {
  display: none !important;
}

@media (max-width: 1180px) {
  .left {
    padding-right: 12px;
  }
  .right {
    padding-left: 12px;
  }
  .center {
    padding: 0 16px;
  }
}

@media (max-width: 900px) {
  .ticker {
    position: static;
    font-size: 11.5px;
  }
  .tick {
    min-width: 88px;
    padding: 6px 8px;
  }
  header {
    padding: 14px 0 12px;
    flex-direction: column;
    align-items: stretch;
  }
  .brand-wrap {
    text-align: left;
  }
  nav {
    width: 100%;
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }
  .nav-links {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    margin-right: 0;
    gap: 6px;
  }
  nav a {
    border: 1px solid var(--rule);
    background: var(--surface);
    font-size: 12.5px;
  }
  .nav-controls {
    display: grid;
    grid-template-columns: auto 1fr auto;
    gap: 6px;
  }
  #health {
    width: 100%;
    border-radius: var(--radius-sm);
    padding: 0 8px;
    font-size: 10.5px;
  }
  #sources {
    right: 0;
    left: 0;
    width: 100%;
  }
  main {
    display: flex;
    flex-direction: column;
    margin-top: 14px;
  }
  .left,
  .center,
  .right {
    display: contents;
  }
  .hero {
    order: -6;
  }
  #verdict {
    order: -5;
  }
  #personal {
    order: -4;
  }
  #guard {
    order: -3;
  }
  #stories {
    order: -2;
  }
  #charts {
    order: -1;
  }
  .regimes {
    grid-template-columns: 1fr;
  }
  .metric,
  table {
    font-size: 12.5px;
  }
  section {
    margin-bottom: 18px;
  }
  #filters button {
    min-height: 44px;
  }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
</style></head><body>
<div id="ticker" class="ticker" role="region" aria-label="Live market tape"></div>
<div class="wrapper">
<header>
  <div class="brand-wrap">
    <div class="brand">The Crypto <i>Wire</i></div>
    <div class="edition-line" id="edition">Macro, on-chain &amp; desk edition</div>
  </div>
  <nav aria-label="Primary navigation">
    <div class="nav-links">
      <a href="/">LP Desk</a>
      <a href="/lp-pulse">LP Pulse</a>
      <a href="/dashboard">Dashboard</a>
    </div>
    <div class="nav-controls">
      <button type="button" id="theme" aria-label="Switch color theme">Night</button>
      <details>
        <summary id="health"><span class="health-dot"></span><span>Connecting</span></summary>
        <div id="sources"></div>
      </details>
      <button type="button" id="refresh" class="btn-primary">Refresh</button>
    </div>
  </nav>
</header>
<div id="notice" class="notice-bar" role="status" aria-live="polite" hidden></div>
<main>
  <aside class="left" aria-label="Market signals">
    <section id="verdict" class="panel-priority"></section>
    <section id="perps"></section>
    <section id="odds"></section>
    <section id="hacks"></section>
    <section id="macro"></section>
  </aside>
  <div class="center">
    <section class="hero" id="brief"></section>
    <section id="stories">
      <div class="spread">
        <h3>Live Wire</h3>
        <small id="count">Syncing...</small>
      </div>
      <div id="filters" role="group" aria-label="Filter headlines by topic">@FILTERS@</div>
      <div class="search-wrap">
        <input id="search" type="search" placeholder="Filter by ticker, topic, or outlet" aria-label="Filter headlines">
      </div>
      <div id="news"></div>
      <button type="button" id="more" hidden>Load more headlines</button>
    </section>
    <section id="charts"></section>
  </div>
  <aside class="right" aria-label="Desk risk and watchlist">
    <section id="personal" class="panel-priority"></section>
    <section id="guard" class="panel-priority"></section>
    <section id="entries"></section>
    <section id="watch"></section>
    <section id="events"></section>
    <section id="predictions"></section>
  </aside>
</main>
</div>
<script>
"use strict";
const $ = (id) => document.getElementById(id);
const esc = (v) =>
  String(v ?? "–").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const figures = (v) =>
  esc(v).replace(/[+-]?\d[\d,.]*[%×]?/g, (m) => '<span class="num">' + m + "</span>");
const n = (v, d = 2, s = "") =>
  Number.isFinite(v) ? v.toLocaleString("en-US", { maximumFractionDigits: d }) + s : "–";
const pct = (v, signed = false) =>
  Number.isFinite(v)
    ? (signed && v > 0 ? "+" : "") + v.toLocaleString("en-US", { maximumFractionDigits: 2 }) + "%"
    : "–";
const money = (v) =>
  Number.isFinite(v)
    ? "$" + v.toLocaleString("en-US", { notation: "compact", maximumFractionDigits: 1 })
    : "–";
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
    : "–";
const CAT_LABELS = {
  ALL: "All",
  MAKRO: "Macro",
  CRYPTO: "Crypto",
  DEFI: "DeFi",
  REGULASI: "Policy",
  SECURITY: "Security",
  IHSG: "IHSG",
  INSTITUSI: "Institutional",
};
const catLabel = (c) => CAT_LABELS[c] || c || "Wire";
const pill = (text, tone = "neutral") =>
  '<span class="pill pill-' + tone + '">' + esc(text) + "</span>";
const statusTone = (v) => {
  const s = String(v || "").toUpperCase();
  if (/SAFE|OK|LIVE|BULL|CONNECTED|PASS|GOLDILOCKS/.test(s)) return "up";
  if (/CRIT|DANGER|STRESS|BEAR|FAIL|INVALID|RED|UNAVAIL/.test(s)) return "down";
  if (/WARN|WATCH|WAIT|STALE|AMBER|TIGHT/.test(s)) return "warn";
  return "neutral";
};
const metric = (k, v, c = "") =>
  '<div class="metric"><span>' +
  esc(k) +
  '</span><strong class="' +
  c +
  '">' +
  esc(v) +
  "</strong></div>";
const emptyMsg = (txt) => '<p class="empty-state">' + esc(txt) + "</p>";
const small = (v) => "<small>" + esc(v) + "</small>";
const title = (v, right = "") =>
  "<h2><span>" + esc(v) + "</span>" + (right || "") + "</h2>";
const subhead = (v) => '<div class="subhead">' + esc(v) + "</div>";
const panel = (id, name, body, source, emptyText = "No verified data yet.", rightBadge = "") => {
  $(id).innerHTML =
    title(name, rightBadge) +
    (source ? status(source) : "") +
    (body || emptyMsg(emptyText));
};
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

function renderSkeletons() {
  $("brief").innerHTML =
    '<div class="spread"><span class="kicker">Morning Edition · Desk Brief</span><small>Syncing</small></div>' +
    '<div class="skel h1"></div><div class="skel w80"></div><div class="skel w80"></div><div class="skel w60"></div>';
  $("news").innerHTML =
    '<div class="skel w60"></div><div class="skel h1"></div><div class="skel w80"></div><div class="skel h1"></div>';
}

function setNotice(text, isError = false, showRetry = false) {
  const el = $("notice");
  if (!text) {
    el.hidden = true;
    el.className = "notice-bar";
    el.innerHTML = "";
    return;
  }
  el.hidden = false;
  el.className = "notice-bar" + (isError ? " is-error" : "");
  el.innerHTML =
    "<span>" +
    esc(text) +
    "</span>" +
    (showRetry ? '<button type="button" id="retryBtn">Retry</button>' : "");
  if (showRetry) {
    $("retryBtn").onclick = () => load(true);
  }
}

let data,
  filter = "ALL",
  limit = 12;

function status(key) {
  const v = data?.health?.sources?.[key];
  return v?.status === "live"
    ? ""
    : small(
        (v?.status || "unavailable") +
          (v?.age_s != null ? " · " + Math.floor(v.age_s / 60) + "m old" : ""),
      );
}

function theme(dark) {
  document.documentElement.classList.toggle("dark", dark);
  $("theme").textContent = dark ? "Paper" : "Night";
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
      [r.title, catLabel(r.category), ...r.assets, ...r.sources]
        .join(" ")
        .toLowerCase()
        .includes(term),
  );
  $("count").textContent = rows.length + (rows.length === 1 ? " story" : " stories");
  document
    .querySelectorAll("[data-filter]")
    .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.filter === filter)));
  $("news").innerHTML =
    rows
      .slice(0, limit)
      .map(
        (r) =>
          '<article><div class="spread"><div class="story-meta">' +
          (r.breaking ? pill("Breaking", "down") : "") +
          small(catLabel(r.category) + (r.stale ? " · Stale" : "")) +
          "</div><time>" +
          stamp(r.published_at) +
          '</time></div><div class="headline">' +
          link(r.url, r.title) +
          '</div><div class="byline">' +
          small(r.sources.join(" + ")) +
          (r.assets.length
            ? r.assets.map((a) => '<span class="asset-chip">' + esc(a) + "</span>").join("")
            : "") +
          "</div></article>",
      )
      .join("") ||
    emptyMsg(
      term || filter !== "ALL"
        ? "No headlines match your active filter."
        : "No headlines received yet.",
    );
  $("more").hidden = rows.length <= limit;
}

$("filters").onclick = (e) => {
  const btn = e.target.closest("[data-filter]");
  if (btn) {
    filter = btn.dataset.filter;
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
  if (!values.length) {
    return '<div class="chart">' + subhead(label) + status(key) + emptyMsg("History series unavailable.") + "</div>";
  }
  const lo = Math.min(...values),
    hi = Math.max(...values);
  const coords = values.map((v, i) => [
    (i * 520) / Math.max(values.length - 1, 1),
    hi === lo ? 48 : 84 - (72 * (v - lo)) / (hi - lo),
  ]);
  const points = coords.map(([x, y]) => x.toFixed(1) + "," + y.toFixed(1)).join(" ");
  const [lx, ly] = coords[coords.length - 1];
  const area = "0,88 " + points + " 520,88";
  return (
    '<div class="chart">' +
    metric(label, money(values.at(-1))) +
    status(key) +
    '<svg role="img" aria-label="' +
    esc(label) +
    '" viewBox="0 0 520 110"><path d="M0 12H520 M0 50H520 M0 88H520" stroke="var(--rule)" stroke-dasharray="2 4"/>' +
    '<polygon points="' +
    area +
    '" fill="var(--' +
    color +
    ')" opacity="0.08"/>' +
    '<polyline points="' +
    points +
    '" fill="none" stroke="var(--' +
    color +
    ')" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>' +
    '<circle cx="' +
    lx.toFixed(1) +
    '" cy="' +
    ly.toFixed(1) +
    '" r="3.5" fill="var(--' +
    color +
    ')" stroke="var(--paper)" stroke-width="1.5"/>' +
    '<text y="105">' +
    stamp(rows[0].ts).slice(0, 6) +
    " · Low " +
    money(lo) +
    '</text><text x="520" y="105" text-anchor="end">High ' +
    money(hi) +
    " · " +
    stamp(rows.at(-1).ts).slice(0, 6) +
    "</text></svg></div>"
  );
}

function bars(label, rows, field, key) {
  const items = rows.filter((r) => Number.isFinite(r[field])).slice(0, 8);
  const max = Math.max(...items.map((r) => Math.abs(r[field])), 1);
  const center = field === "change_24h_pct",
    base = center ? 280 : 155;
  return (
    '<div class="chart">' +
    subhead(label) +
    status(key) +
    (items.length
      ? '<svg role="img" aria-label="' +
        esc(label) +
        '" viewBox="0 0 520 ' +
        items.length * 26 +
        '">' +
        (center
          ? '<line x1="' +
            base +
            '" y1="0" x2="' +
            base +
            '" y2="' +
            items.length * 26 +
            '" stroke="var(--rule)"/>'
          : "") +
        items
          .map((r, i) => {
            const v = r[field],
              width = Math.max(2, (Math.abs(v) / max) * (center ? 130 : 250)),
              y = i * 26;
            return (
              '<text x="0" y="' +
              (y + 16) +
              '">' +
              esc(String(center ? r.symbol : r.name).slice(0, 17)) +
              '</text><rect x="' +
              (base - (v < 0 ? width : 0)).toFixed(1) +
              '" y="' +
              (y + 5) +
              '" height="13" rx="2" width="' +
              width.toFixed(1) +
              '" fill="var(--' +
              (v < 0 ? "red" : "green") +
              ')" opacity="0.88"/><text x="518" y="' +
              (y + 16) +
              '" text-anchor="end">' +
              (center ? pct(v, true) : money(v)) +
              "</text>"
            );
          })
          .join("") +
        "</svg>"
      : emptyMsg("Series data unavailable.")) +
    "</div>"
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

  $("edition").textContent =
    "Macro, on-chain & desk edition · " +
    (x.generated_at ? stamp(x.generated_at) : "Syncing");

  const dotCls = h.unavailable > 0 ? "err" : h.stale > 0 ? "warn" : "";
  $("health").innerHTML =
    '<span class="health-dot ' +
    dotCls +
    '"></span><span>' +
    h.live +
    "/" +
    h.total +
    " live" +
    (h.stale ? " · " + h.stale + " stale" : "") +
    (h.unavailable ? " · " + h.unavailable + " off" : "") +
    "</span>";

  $("sources").innerHTML =
    '<div class="sources-head">Feed health (' +
    h.live +
    "/" +
    h.total +
    " live)</div>" +
    Object.entries(h.sources)
      .map(([k, v]) =>
        metric(
          k,
          v.status +
            (v.error ? " · " + v.error : "") +
            (v.age_s != null ? " · " + Math.floor(v.age_s / 60) + "m" : ""),
          v.status === "live" ? "up" : "red",
        ),
      )
      .join("");

  const refBtn = $("refresh");
  refBtn.textContent = x.refreshing ? "Syncing..." : "Refresh";
  refBtn.setAttribute("aria-busy", String(Boolean(x.refreshing)));

  if (x.status === "warming_up") {
    setNotice("Syncing live market, on-chain, and desk feeds...", false, false);
  } else if (x.status === "unavailable") {
    setNotice("Feeds unavailable. Check feed health for per-source errors.", true, true);
  } else {
    setNotice("");
  }

  $("ticker").innerHTML = Object.entries(x.tape)
    .map(([k, q]) => {
      const label =
        {
          TNX: "US 10Y",
          USDIDR: "USD/IDR",
          FNG: "F&G",
          STABLE_7D: "Stable 7d",
          HL_BTC_FUNDING: "HL BTC APR",
        }[k] || k;
      const isPct = k.includes("_") || k === "TNX";
      const valText =
        k === "STABLE_7D" || k === "HL_BTC_FUNDING"
          ? pct(q?.value, true)
          : n(q?.value, 2, isPct ? "%" : "");
      return (
        '<div class="tick"><b>' +
        esc(label) +
        '</b><span class="' +
        sign(q?.change_pct ?? (k.includes("_") ? q?.value : 0)) +
        '">' +
        valText +
        (q?.stale ? " *" : "") +
        "</span></div>"
      );
    })
    .join("");

  const dca = Object.entries(d.dca)
    .map(([s, r]) =>
      metric(
        s + " DCA v2",
        n(r.multiplier, 2, "×") + (r.invalidated ? " · INVALID" : ""),
        r.invalidated ? "red" : "",
      ),
    )
    .join("");
  panel(
    "verdict",
    "Morning Verdict",
    dca +
      metric("Bond regime", d.bond.regime || "Pending") +
      metric("SOL LP mode", l.mode || "Pending") +
      metric("Venue safety", d.venue_status || "Pending", statusTone(d.venue_status) === "down" ? "red" : statusTone(d.venue_status) === "up" ? "up" : "") +
      small("Desk synced · " + stamp(d.as_of)),
    null,
    "Desk snapshot pending.",
    d.venue_status ? pill(d.venue_status, statusTone(d.venue_status)) : "",
  );

  $("brief").innerHTML =
    '<div class="spread"><span class="kicker">Morning Edition · Desk Brief</span>' +
    small(stamp(x.generated_at)) +
    "</div><h1>" +
    figures(b.headline) +
    "</h1><ol>" +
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
    (b.synthesis
      ? '<div class="synth-note">' + small("Local note") + " " + esc(b.synthesis) + "</div>"
      : "");

  const expanded = $("perps").querySelector("details")?.open;
  const perps = x.derivatives.perps;
  panel(
    "perps",
    "Hyperliquid Perps · OI & Funding",
    perps.length
      ? '<div class="table-wrap"><table><thead><tr><th>Perp</th><th>Mark</th><th>24h</th><th>OI</th><th>APR</th></tr></thead><tbody>' +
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
                pct(r.change_24h_pct, true) +
                "</td><td>" +
                money(r.oi_usd) +
                '</td><td class="' +
                (r.funding_apr_pct > 20 ? "hot" : r.funding_apr_pct < 0 ? "cold" : "") +
                '">' +
                pct(r.funding_apr_pct, true) +
                "</td></tr>",
            )
            .join("") +
          '</tbody></table></div><details class="sub-drawer"><summary>24h volume &amp; premium</summary>' +
          perps
            .map((r) => metric(r.symbol, money(r.volume_24h_usd) + " / " + pct(r.premium_pct, true)))
            .join("") +
          "</details>"
      : "",
    "hl_perps",
    "Hyperliquid perp metrics unavailable.",
  );
  if (expanded && $("perps").querySelector("details"))
    $("perps").querySelector("details").open = true;

  const odds = Object.entries(x.predictions.ladders)
    .map(
      ([k, rows]) =>
        subhead(k + " monthly strikes") +
        (rows.length
          ? rows
              .map(
                (r) =>
                  '<div class="item">' +
                  small(stamp(r.expiry)) +
                  '<div class="item-title">' +
                  esc(r.event) +
                  "</div>" +
                  metric(r.direction + " $" + n(r.strike), pct(r.probability_pct)) +
                  "</div>",
              )
              .join("")
          : emptyMsg("No active monthly strikes.")),
    )
    .join("");
  panel("odds", "Polymarket Odds", odds, "poly_crypto", "Prediction ladders unavailable.");

  panel(
    "hacks",
    "Security Log · 120d",
    flows.hacks
      .slice(0, 8)
      .map((r) => metric(r.name, money(r.amount_usd), "red") + small(stamp(r.ts)))
      .join(""),
    "llama_hacks",
    "No protocol exploits logged in the last 120 days.",
  );

  panel(
    "macro",
    "Macro & Volatility",
    Object.entries(x.macro)
      .map(([k, r]) =>
        metric(
          k + (r.stale ? " *" : ""),
          n(r.value) + " (" + pct(r.change_pct, true) + ")",
          sign(r.change_pct),
        ),
      )
      .join("") +
      Object.entries(x.derivatives.dvol)
        .map(
          ([s, r]) =>
            subhead(s + " DVOL") +
            status("dvol_" + s.toLowerCase()) +
            metric("Index", n(r?.value)) +
            metric("24h / 7d delta", n(r?.delta_24h) + " / " + n(r?.delta_7d)),
        )
        .join("") +
      small("* stale quote"),
    null,
    "Macro quotes unavailable.",
  );

  const attention = f.requires_attention || l.requires_attention;
  panel(
    "personal",
    "LP & 1-Bin Farmer",
    (attention
      ? '<div class="alert">Action needed · ' +
        [f.requires_attention ? "Farmer alerts" : "", l.requires_attention ? "LP tx failures" : ""]
          .filter(Boolean)
          .join(" + ") +
        "</div>"
      : "") +
      metric("LP Terminal", l.available ? "Connected" : "Offline", l.available ? "up" : "") +
      metric("Running / failed 24h", n(l.active, 0) + " / " + n(l.failures, 0), l.failures > 0 ? "red" : "") +
      metric("Net alpha", money(l.alpha), sign(l.alpha)) +
      subhead("Pulse · active LPs") +
      (Object.entries(l.pulse)
        .map(([k, v]) => metric(k, n(v, 0)))
        .join("") || emptyMsg("Pulse cache pending.")) +
      subhead("1-Bin Farmer") +
      (f.available
        ? metric("Active / tasks", n(f.active, 0) + " / " + n(f.tasks, 0)) +
          metric("Alerts / tape", n(f.attention_count, 0) + " / " + n(f.tape_count, 0), f.attention_count > 0 ? "red" : "") +
          small("Journal · " + stamp(f.journal_at))
        : emptyMsg("Local farmer journal unavailable.")),
    null,
    "Terminal telemetry unavailable.",
    pill(attention ? "Check" : l.available ? "Live" : "Standby", attention ? "down" : l.available ? "up" : "neutral"),
  );

  panel(
    "guard",
    "Venue Safety Guard",
    (!d.usdc ? small("USDC peg missing · verify independently") : "") +
      metric("USDC peg", n(d.usdc, 5)) +
      Object.values(d.venue)
        .map(
          (r) =>
            metric(r.name, r.status || "Unknown", r.requires_attention ? "red" : "") +
            small("TVL " + money(r.tvl)),
        )
        .join(""),
    null,
    "Venue safety checks pending.",
    d.venue_status ? pill(d.venue_status, statusTone(d.venue_status)) : "",
  );

  panel(
    "entries",
    "DCA v2 & Reversal Zones",
    Object.entries(d.dca)
      .map(([s, r]) => {
        const z = d.reversal[s];
        return (
          subhead(s + " · " + n(r.multiplier, 2, "×")) +
          small(r.label || "Standard") +
          (r.zones || [])
            .map((a, i) => metric("DCA Zone " + (i + 1), n(a.low) + " – " + n(a.high)))
            .join("") +
          metric("Reversal state", z.status || "–") +
          metric("Entry band", n(z.entry_low) + " – " + n(z.entry_high))
        );
      })
      .join(""),
    null,
    "DCA zone data pending.",
  );

  panel(
    "watch",
    "IHSG Watch",
    metric("Re-entry score", n(d.ihsg.IHSG.score, 0) + "/5") +
      small(d.ihsg.IHSG.status || "Pending") +
      Object.values(d.ihsg)
        .map((r) =>
          metric(
            r.symbol + (r.stale ? " *" : ""),
            n(r.price) + " (" + pct(r.change_pct, true) + ")",
            sign(r.change_pct),
          ),
        )
        .join(""),
    null,
    "IHSG desk data unavailable.",
  );

  panel(
    "events",
    "Upcoming Catalysts",
    d.catalysts
      .map(
        (r) =>
          '<div class="item">' +
          small(r.when) +
          '<div class="item-title">' +
          esc(r.title) +
          "</div>" +
          small(r.impact) +
          "</div>",
      )
      .join(""),
    null,
    "No upcoming desk catalysts logged.",
  );

  panel(
    "predictions",
    "Top Prediction Markets",
    x.predictions.events
      .map(
        (r) =>
          '<div class="item">' +
          link(r.url, r.title) +
          small("24h vol · " + money(r.volume_24h)) +
          "</div>",
      )
      .join(""),
    "poly_crypto",
    "No active prediction markets available.",
  );

  panel(
    "charts",
    "Price & Liquidity",
    historyChart("Bitcoin · 90d", x.market.btc_90d, "red", "cg_btc90") +
      historyChart("Stablecoin supply · 180d", flows.stable_180d, "green", "llama_stable_chart") +
      bars("Protocol fees · 24h", flows.fees, "fees_24h", "llama_fees") +
      bars("Top movers · 24h", x.market.movers, "change_24h_pct", "cg_markets"),
    null,
    "Chart feeds unavailable.",
  );

  news();
}

let timer,
  seq = 0;
async function load(force = false) {
  const ticket = ++seq;
  clearTimeout(timer);
  let delay = 15000;
  if (!data) renderSkeletons();
  if (force) {
    $("refresh").textContent = "Syncing...";
    $("refresh").setAttribute("aria-busy", "true");
  }
  try {
    if (force) {
      const ack = await fetch("/api/wire/refresh", { method: "POST" });
      if (!ack.ok) throw Error("refresh_failed");
    }
    const response = await fetch("/api/wire", { cache: "no-store" });
    if (!response.ok) throw Error("fetch_failed");
    const x = await response.json();
    if (ticket !== seq) return;
    if (
      !data ||
      x.generated_at !== data.generated_at ||
      x.refreshing !== data.refreshing ||
      x.health.live !== data.health.live ||
      x.health.unavailable !== data.health.unavailable ||
      $("notice").classList.contains("is-error")
    )
      render(x);
    if (x.refreshing) delay = 2500;
  } catch {
    $("refresh").textContent = "Refresh";
    $("refresh").setAttribute("aria-busy", "false");
    setNotice("Live refresh failed. Showing the last received edition.", true, true);
  } finally {
    if (ticket === seq) timer = setTimeout(() => load(), delay);
  }
}
$("refresh").onclick = () => load(true);
load();
</script></body></html>"""
