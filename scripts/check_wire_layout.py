"""Run the actual Wire handlers locally with deterministic fixtures and Chromium."""

import math
from pathlib import Path
import shutil
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cryptomonitor import radar_wire as w
from cryptomonitor.briefing_server import BriefingState, make_handler
from cryptomonitor.lib import load_config


def fixture():
    now = 1770000000
    s = dict(
        generated_at=now,
        holdings=dict(
            BTC=dict(
                v2_mult=0.5, top_zone=dict(low=60000, high=62000), rev_label="Watch"
            ),
            HYPE=dict(v2_mult=1.5),
            SOL=dict(lp_stance="ACTIVE · NORMAL"),
        ),
        bond_regime=dict(label="Tightening", us10y=4.53),
        venue_safety=dict(
            usdc_price=0.9999,
            overall_status="WATCH",
            venues=[
                dict(
                    name="Kamino Overall + RockawayX RWA USDC",
                    severity="WARNING",
                    tvl=dict(tvl_usd=75000000),
                )
            ],
        ),
        terminals=dict(lp_terminal=dict(connected=True, running_now=4, tx_fail_24h=0)),
        ihsg=dict(ihsg=dict(price=7500), readiness=dict(score=3, verdict="WAIT")),
        catalysts=[
            dict(title="Federal Reserve meeting", when_label="Wednesday", tag="Rates")
        ],
    )
    d = w.desk_data(
        s,
        dict(chains=dict(solana=dict(activity=dict(active_lps=42)))),
        dict(
            available=True,
            active=7,
            tasks=9,
            requires_attention=True,
            attention_count=2,
            tape_count=128,
        ),
    )

    def points(count, base, trend):
        return [
            dict(
                ts=now - (count - i) * w.DAY,
                value=base * (1 + trend * i + 0.004 * math.sin(i / 3)),
            )
            for i in range(count)
        ]

    payloads = dict(
        cg_markets=[
            dict(symbol=s, price=p, change_24h_pct=c)
            for s, p, c in [("BTC", 92500, 4.2), ("HYPE", 42, -1.7), ("SOL", 146, 3.7)]
        ],
        cg_btc90=points(90, 60000, 0.005),
        llama_stable_chart=points(180, 250e9, -0.001),
        hl_perps=[
            dict(symbol=s, mark=p, change_24h_pct=2.8, funding_apr_pct=apr, oi_usd=3e9)
            for s, p, apr in [
                ("BTC", 92500, 18.6),
                ("SOL", 146, -2.5),
                ("LONGSYMBOL", 123456789012, 10000),
            ]
        ],
        fng=[dict(ts=now, value=64)],
        llama_fees=[dict(name="Protocol", fees_24h=120000)],
        yahoo_tnx=dict(value=4.53, change_pct=1, as_of=now),
        rss_block=[
            dict(source="block", published_at=now, title=t, url=link)
            for t, link in [
                ("BTC exchange hack prompts investigation", "https://example.com/"),
                ("Fed considers rate cut", "https://example.com/fed"),
                (
                    "Meteora liquidity "
                    + ("x" * 180)
                    + " <img src=x onerror=alert(1)>",
                    "javascript:alert(1)",
                ),
            ]
        ],
        rss_coindesk=[
            dict(source="coindesk", published_at=now, title="IHSG drops", url=None)
        ],
    )
    rows = {
        k: dict(payload=v, fetched_at=now, ok=k != "rss_coindesk")
        for k, v in payloads.items()
    }
    return dict(w.snapshot(rows, d, now), refreshing=False)


CHECK = r"""() => {
 const bad=[];
 const width=document.documentElement.clientWidth;
 if(document.documentElement.scrollWidth>width)bad.push('page overflow');
 for(const e of document.querySelectorAll('body *')){
  const r=e.getBoundingClientRect();
  if(!r.width||!r.height)continue;
  const bounds=e.ownerSVGElement?.getBoundingClientRect()||{left:0,right:width};
  if(r.left<bounds.left-1||r.right>bounds.right+1||(e instanceof HTMLElement&&e.clientWidth&&e.scrollWidth>e.clientWidth+1))bad.push('overflow '+(e.id||e.tagName));
  if(e.matches('button,input,summary,a')&&(r.width<44||r.height<44))bad.push('target '+e.textContent);
 }
 const rails=[...document.querySelectorAll('main>*')].map(e=>e.getBoundingClientRect().width);
 if(width>900 ? Math.abs(rails[0]*2-rails[1])>1||Math.abs(rails[2]-rails[0])>1||rails[0]<200:
 [...document.querySelectorAll('section')].some(e=>Math.abs(e.getBoundingClientRect().width-width+28)>1))bad.push('columns');
 const lum=rgb=>rgb.match(/\d+/g).slice(0,3).map(c=>c/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
 for(const e of document.querySelectorAll('body *')){
  if(!e.getClientRects().length||!Array.from(e.childNodes).some(n=>n.nodeType===3&&n.textContent.trim()))continue;
  let bg=e;
  while(bg.parentElement&&getComputedStyle(bg).backgroundColor==='rgba(0, 0, 0, 0)')bg=bg.parentElement;
  const a=lum(getComputedStyle(e).color),b=lum(getComputedStyle(bg).backgroundColor);
  if((Math.max(a,b)+.05)/(Math.min(a,b)+.05)<4.5)bad.push('contrast '+e.tagName);
 }
 return bad;
}"""


def check(browser, base, width, height, path, edition, out):
    page = browser.new_page(
        viewport=dict(width=width, height=height), color_scheme="light"
    )
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda req: (
            errors.append("external") if not req.url.startswith(base + "/") else None
        ),
    )
    page.on("dialog", lambda dialog: (errors.append("dialog"), dialog.dismiss()))
    page.goto(base + path)
    page.locator("article").first.wait_for()
    for dark in (False, True):
        if dark:
            page.click("#theme")
            page.reload()
            page.locator("article").first.wait_for()
        assert (
            page.evaluate("document.documentElement.classList.contains('dark')") == dark
        )
        assert page.locator("svg").count() == 4
        assert page.locator('img,[href^="javascript:"]').count() == 0
        assert page.locator("#personal .alert").is_visible()
        assert "1 stale" in page.inner_text("#health")
        assert "STALE" in page.inner_text("#news")
        page.screenshot(
            path=out / f"{path[1:]}-{width}-{'dark' if dark else 'light'}.png",
            full_page=True,
        )
        issues = page.evaluate(CHECK)
        assert not issues, (width, path, dark, issues)
        page.click("#health")
        assert not page.evaluate(CHECK), page.evaluate(CHECK)
        page.click("#health")
        page.click('[data-filter="SECURITY"]')
        assert page.locator("article").count() == 1
        page.click('[data-filter="ALL"]')
        page.fill("#search", "Meteora")
        assert page.locator("article").count() == 1
        page.fill("#search", "")
        with page.expect_response(lambda r: r.url.endswith("/api/wire/refresh")) as ack:
            page.click("#refresh")
        assert ack.value.status == 202 and ack.value.request.method == "POST"
        page.evaluate("window.scrollTo(0,700)")
        assert page.locator("#ticker").bounding_box()["y"] == 0
        page.evaluate("window.scrollTo(0,0)")
        assert not errors, errors
        print(path, width, height, "dark" if dark else "light", "passed")
    original = edition.copy()
    try:
        for status in ("warming_up", "unavailable"):
            edition.update(w.snapshot({}, w.desk_data({}, {}, {}), 0), status=status)
            page.reload()
            page.locator("#notice").wait_for()
            assert not page.evaluate(CHECK) and not errors, errors
    finally:
        edition.update(original)
        page.close()


def main():
    out = Path(tempfile.mkdtemp(prefix="wire-layout-"))
    edition = fixture()
    with (
        tempfile.TemporaryDirectory() as tmp,
        patch.object(w.WireState, "get", return_value=edition),
        patch.object(w.WireState, "schedule", return_value=True),
    ):
        state = BriefingState(Path(tmp) / "test.db", load_config())
        with (
            ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state)) as server,
            sync_playwright() as pw,
        ):
            threading.Thread(target=server.serve_forever, daemon=True).start()
            browser = pw.chromium.launch(
                executable_path=shutil.which("chromium")
                or shutil.which("google-chrome")
            )
            try:
                for width, height in ((390, 844), (1280, 800)):
                    for path in ("/wire", "/radar"):
                        check(
                            browser,
                            f"http://127.0.0.1:{server.server_port}",
                            width,
                            height,
                            path,
                            edition,
                            out,
                        )
            finally:
                browser.close()
                server.shutdown()
    print("Screenshots:", out)


if __name__ == "__main__":
    main()
