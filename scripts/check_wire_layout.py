"""Run the actual Wire handlers locally with deterministic fixtures and Chromium."""

import math
from pathlib import Path
import shutil
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cryptomonitor import radar_wire as w
from cryptomonitor import terminal
from cryptomonitor.briefing_server import BriefingState, make_handler
from cryptomonitor.lib import load_config
from cryptomonitor import asym
from cryptomonitor import portfolio
from cryptomonitor import simulate
from cryptomonitor.briefing_data import save_settings
from cryptomonitor.lib import connect
from tests.fixtures.terminal_feed import WALLET, fake_get, fake_raw, finder_db


def fixture():
    now = 1770000000
    s = dict(
        generated_at=now,
        holdings=dict(
            BTC=dict(
                price=92000,
                v2_mult=0.5,
                top_zone=dict(low=60000, high=62000),
                rev_label="Watch",
                dca_zone_1=dict(low=88000, high=93000, label="20DMA"),
                dca_zone_2=dict(low=78000, high=82000, label="Swing low"),
                risk_line=dict(price=76000),
                reclaim_level=dict(price=99000),
                sma20=90000,
                sma50=95000,
                vol_20d=55,
                change_7d=4,
            ),
            HYPE=dict(price=42, v2_mult=1.5, invalidated=True),
            SOL=dict(price=146, lp_stance="CALM · TIGHT OK", vol_20d=70),
        ),
        bond_regime=dict(
            label="Tightening",
            us10y=4.53,
            stress=True,
            lp_range_advice="WIDEN RANGE · NO TIGHT DLMM",
        ),
        venue_safety=dict(
            usdc_price=0.9999,
            overall_status="WATCH",
            venues=[
                dict(
                    name="Kamino Overall + SOL/BTC Market",
                    severity="WARNING",
                    market=[
                        dict(asset=a, utilization_pct=u, available_usd=v, supply_apy=s_, borrow_apy=b)
                        for a, u, v, s_, b in [
                            ("SOL", 88.8, 17500000, 3.67, 4.89),
                            ("USDC", 86.4, 10040000, 3.97, 5.66),
                            ("cbBTC", 1.6, 30700000, 0, 0.18),
                        ]
                    ],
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
            dict(symbol=s, price=p, change_24h_pct=c, change_7d_pct=c * 2, change_30d_pct=-c, from_ath_pct=-20)
            for s, p, c in [("BTC", 92500, 4.2), ("HYPE", 42, -1.7), ("SOL", 146, 3.7)]
        ]
        + [
            dict(symbol=f"KOIN{i}", price=0.0012, change_24h_pct=i - 30, change_7d_pct=i - 35, change_30d_pct=-40, from_ath_pct=-60 - i / 2)
            for i in range(60)
        ],
        cg_global=dict(market_cap=2.4e12, volume_24h=9e10, market_cap_change_24h_pct=1.4, btc_dominance_pct=57.8),
        cg_sectors=[
            dict(name=n, change_24h_pct=c, market_cap=m)
            for n, c, m in [
                ("SocialFi", 12.8, 1e9), ("AI Agents", 11.3, 3e9), ("Decentralized Identifier (DID)", 4.3, 1e9),
                ("Artificial Intelligence (AI)", 4.3, 15e9), ("Lending/Borrowing Protocols", 3.8, 4e9),
                ("Meme", 1.7, 17e9), ("Layer 1 (L1)", -1.4, 1429e9), ("Wallets", -3.2, 2e9),
            ]
        ],
        llama_stables=[
            dict(symbol=n, name=n, supply=v, change_7d_pct=a, change_30d_pct=b)
            for n, v, a, b in [("USDT", 185e9, 0.1, -1.2), ("USDC", 74e9, -0.4, 2.1), ("USDe", 6e9, None, None)]
        ],
        llama_dexs=dict(total_7d=39.5e9, change_7d_pct=-5.5, rows=[]),
        llama_yields=[
            dict(project=p, symbol=y, chain=c, tier=t, apy=a, apy_30d=m, tvl=v, url="https://defillama.com/yields/pool/x")
            for p, y, c, t, a, m, v in [
                ("morpho-blue", "STEAKUSDG", "Robinhood Chain", "besar", 6.95, 6.99, 631e6),
                ("aave-v3", "USDC", "Ethereum", "besar", 3.51, 3.36, 383e6),
                ("centrifuge-protocol", "JTRSYUSDCPANJANG", "Avalanche", "menengah", 7.1, None, 266e6),
                ("protokol-baru", "USDX", "Base", "tinggi", 21.4, 9.8, 52e6),
            ]
        ],
        llama_protocols=[
            dict(name="Protokol Dengan Nama Panjang", category="Onchain Capital Allocator", chain="Multi-Chain", tvl=91e6, change_1d_pct=2, change_7d_pct=88.4, listed_at=now + 300 * w.DAY),
            dict(name="Lending Lama", category="Lending", chain="Solana", tvl=2e9, change_1d_pct=1, change_7d_pct=12.1, listed_at=1),
        ],
        llama_hacks=[dict(name="Protokol Kena Hack", ts=now - 5 * w.DAY, amount_usd=8600000, chain="BSC", technique="Private Key Compromised (Unknown Method)")],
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
        llama_fees=dict(
            total_7d=403e6,
            change_7d_pct=-6.5,
            rows=[dict(name="Hyper Foundation HYPE Staking", category="Staking Pool", fees_24h=9e5, fees_7d=6.1e6, fees_30d=26e6, change_7d_pct=-4.2)],
        ),
        yahoo_tnx=dict(value=4.53, change_pct=1, as_of=now),
        yahoo_usdidr=dict(value=16500, change_pct=0.1, as_of=now),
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
    result = dict(w.snapshot(rows, d, now), refreshing=False)
    result["hub"] = w.hub(s, result, now)
    result["hub"]["base_idr"] = dict(BTC=30000000, HYPE=7500000)
    result["charts"] = dict(IHSG=points(90, 7500, 0.001), NVDA=points(90, 180, -0.002))
    return result, s


VIEWS = ("hari-ini", "go/PORT", "go/HYPE", "go/kPEPE", "go/OPT/BTC", "go/FUND", "go/LIQ", "go/FED", "go/YLD", "go/CORR", "go/FLOW", "go/RRG", "go/SIM", "go/ASIM", "go/LPH", "go/CARI/pepe", "aset", "ihsg", "makro", "lp", "berita", "tools", "sistem")

CHECK = r"""async () => {
 /* Warna tombol berubah lewat transisi 0,15 detik. Ukur warna akhirnya, bukan warna di tengah jalan. */
 await Promise.allSettled(document.getAnimations().filter(a=>a instanceof CSSTransition).map(a=>a.finished));
 const bad=[], width=document.documentElement.clientWidth, seen=e=>e.getClientRects().length;
 if(document.documentElement.scrollWidth>width)bad.push('page overflow');
 for(const e of document.querySelectorAll('body *')){
  const r=e.getBoundingClientRect();
  if(!r.width||!r.height||e.closest('svg,.ch,.range-track,option,.nav-strip,.tbl-wrap,#syncAge'))continue;
  if(r.left<-1||r.right>width+1||(e instanceof HTMLElement&&getComputedStyle(e).display!=='inline'&&e.clientWidth&&e.scrollWidth>e.clientWidth+1&&!e.matches('input,select')))bad.push('overflow '+(e.id||e.className||e.tagName)+' '+Math.round(r.right));
  /* Link di dalam kalimat dan daftar berita punya jarak sendiri, jadi cuma kontrol yang diukur. */
  if(width<780&&e.matches('button,input:not([type=checkbox]),select,summary,a.btn,a.nav-chip,a.more')&&(r.width<43.5||r.height<43.5))bad.push('target '+e.textContent.slice(0,30)+(e.id||''));
 }
 const parse=c=>{const v=c.match(/[\d.]+/g).map(Number);return[v[0],v[1],v[2],v[3]??1]};
 const over=(t,b)=>[0,1,2].map(i=>t[i]*t[3]+b[i]*(1-t[3])).concat(1);
 const back=e=>{const c=parse(getComputedStyle(e).backgroundColor);return c[3]===1||!e.parentElement?c:over(c,back(e.parentElement))};
 const lum=c=>c.slice(0,3).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
 for(const e of document.querySelectorAll('body *')){
  if(!seen(e)||e.closest(':disabled,.passed,option')||!Array.from(e.childNodes).some(n=>n.nodeType===3&&n.textContent.trim()))continue;
  const bg=back(e),a=lum(over(parse(getComputedStyle(e).color),bg)),b=lum(bg);
  if((Math.max(a,b)+.05)/(Math.min(a,b)+.05)<4.5)bad.push('contrast '+e.tagName+' '+e.textContent.trim().slice(0,30));
 }
 return [...new Set(bad)];
}"""


def check(browser, base, width, height, edition, out):
    page = browser.new_page(viewport=dict(width=width, height=height), color_scheme="light")
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda req: errors.append("external") if not req.url.startswith(base + "/") else None,
    )
    page.on("dialog", lambda dialog: (errors.append("dialog"), dialog.dismiss()))
    for dark in (False, True):
        page.goto(base + "/")
        page.locator("#minis .mini").first.wait_for()
        page.evaluate("d => { if ((document.documentElement.dataset.theme === 'night') !== d) toggleTheme(); }", dark)
        for view in VIEWS:
            page.evaluate("v => { location.hash = v }", view)
            page.locator(f"#t-{'terminal' if view.startswith('go/') else view}.on").wait_for()
            if view.startswith("go/"):
                page.locator("#term .card >> nth=1").wait_for()
                if view in ("go/HYPE", "go/kPEPE"):
                    page.locator("#candles canvas").first.wait_for()
            issues = page.evaluate(CHECK)
            assert not issues, (width, view, dark, issues)
            page.screenshot(
                path=out / f"{view.replace('/', '-')}-{width}-{'dark' if dark else 'light'}.png",
                full_page=True,
            )
        assert page.locator('img,[href^="javascript:"]').count() == 0
        page.evaluate("location.hash = 'berita'")
        page.click('[data-filter="SECURITY"]')
        assert page.locator("#news .story").count() == 1
        page.click('[data-filter="ALL"]')
        page.fill("#search", "Meteora")
        assert page.locator("#news .story").count() == 1
        page.fill("#search", "")
        with page.expect_response(lambda r: r.url.endswith("/api/wire/refresh")) as ack:
            page.evaluate("Hub.refresh()")
        assert ack.value.status == 202 and ack.value.request.method == "POST"
        page.click("#find")
        page.fill("#q", "range")
        page.keyboard.press("Enter")
        page.locator("#t-range .big").wait_for()
        assert not errors, errors
        print(width, height, "dark" if dark else "light", "passed")
    original = edition.copy()
    try:
        for status in ("warming_up", "unavailable"):
            blank = w.snapshot({}, w.desk_data({}, {}, {}), 0)
            edition.update(blank, status=status, hub=w.hub({}, blank, 0))
            page.goto(base + "/?" + status)
            page.locator("#notice:not(:empty)").wait_for()
            assert not page.evaluate(CHECK) and not errors, errors
    finally:
        edition.clear()
        edition.update(original)
        page.close()


def main():
    """Pakai `--serve [port]` buat buka halaman dengan data contoh, tanpa internet."""
    serve = "--serve" in sys.argv
    port = int(sys.argv[-1]) if serve and sys.argv[-1].isdigit() else 0
    edition, desk = fixture()
    with (
        tempfile.TemporaryDirectory() as tmp,
        patch.object(w.WireState, "get", return_value=edition),
        patch.object(terminal, "get", fake_get),
        patch.object(terminal, "raw", fake_raw),
        patch.object(w.WireState, "schedule", return_value=True),
    ):
        state = BriefingState(Path(tmp) / "test.db", load_config())
        state._snapshot = desk
        portfolio.update(state.db_path, dict(action="wallet", address=WALLET))
        portfolio.update(state.db_path, dict(action="buy", symbol="BTC", qty=0.25, price=56000, place="Cold wallet dengan nama yang lumayan panjang"))
        portfolio.update(state.db_path, dict(action="set", symbol="PEPE", qty=90000000, place="Exchange"))
        simulate.save(state.db_path, dict(idr_cash=150e6, ihsg=200e6, lp_sol_usd=3000, lp_hype_coin=2000, range=15))
        asym.save(state.db_path, dict(do="add", symbol="BTC", entry=asym.quote("BTC")["price"], target=75, idr=30))
        finder_db(Path(tmp) / "wallets.db", WALLET)
        conn = connect(state.db_path)
        save_settings(conn, dict(dlmm_wallet="ContohWalletSolana", evm_lp_wallet=WALLET, elysium_wallet_db=str(Path(tmp) / "wallets.db")))
        conn.close()
        with ThreadingHTTPServer(("127.0.0.1", port), make_handler(state)) as server:
            base = f"http://127.0.0.1:{server.server_port}"
            if serve:
                print("Data contoh di", base, flush=True)
                return server.serve_forever()
            from playwright.sync_api import sync_playwright

            out = Path(tempfile.mkdtemp(prefix="wire-layout-"))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    executable_path=shutil.which("chromium")
                    or shutil.which("google-chrome")
                )
                try:
                    for width, height in ((390, 844), (1280, 800)):
                        check(browser, base, width, height, edition, out)
                finally:
                    browser.close()
                    server.shutdown()
    print("Screenshots:", out)


if __name__ == "__main__":
    main()
