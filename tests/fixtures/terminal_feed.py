"""Pengganti terminal.get buat tes dan data contoh. Bentuknya sama dengan jawaban asli tiap sumber."""

import functools
import io
import math
import sqlite3
import time
import zipfile

WALLET = "0x" + "ab" * 20
COINS = {"BTC": 50000.0, "ETH": 1600.0, "SOL": 60.0, "HYPE": 70.0, "kPEPE": 0.0042, "LONGSYMBOL": 123456.0}


def _wallet(body):
    """Akun unified: 5.000 USDC, 100 HYPE spot, 50 HYPE stake, 0,1 UBTC, satu long SOL dekat likuidasi."""
    now, kind, dex = int(time.time()), body["type"], body.get("dex")
    if kind == "userAbstraction":
        return "unifiedAccount"
    if kind == "delegatorSummary":
        return dict(delegated="50.0", undelegated="0.0", totalPendingWithdrawal="0.0", nPendingWithdrawals=0)
    if kind == "userVaultEquities":
        return [dict(vaultAddress="0x0", equity="250.0")]
    if kind == "spotClearinghouseState":
        rows = [("USDC", 5000, 0), ("HYPE", 100, 5000), ("UBTC", 0.1, 6000), ("ANEH", 7, 0), ("NOL", 0, 0)]
        return dict(balances=[dict(coin=c, token=i, total=str(q), hold="0.0", entryNtl=str(e)) for i, (c, q, e) in enumerate(rows)])
    if kind == "portfolio":
        line = lambda n, step: [[(now - (n - i) * step) * 1000, str(round(400 * math.sin(i / 7) + i * 9, 2))] for i in range(n)]  # noqa: E731
        part = lambda n, step: dict(accountValueHistory=[[ts, "20750.0"] for ts, _ in line(n, step)], pnlHistory=line(n, step), vlm="0.0")  # noqa: E731
        return [["day", part(24, 3600)], ["week", part(40, 15000)], ["month", part(60, 43200)], ["allTime", part(90, 400000)], ["perpDay", part(5, 3600)]]
    pos = [] if dex else [dict(type="oneWay", position=dict(coin="SOL", szi="50.0", entryPx="66.0", positionValue="3000.0", unrealizedPnl="-300.0", returnOnEquity="-0.9",
                               liquidationPx="54.0", marginUsed="330.0", leverage=dict(type="cross", value=10), cumFunding=dict(allTime="9", sinceOpen="12.5", sinceChange="0")))]
    return dict(marginSummary=dict(accountValue="330.0" if not dex else "0.0", totalNtlPos="3000.0"), assetPositions=pos, withdrawable="0.0")


def _hl(body):
    now, kind = int(time.time()), body["type"]
    if "user" in body:
        return _wallet(body)
    if kind == "perpDexs":
        return [None, dict(name="xyz")]
    if kind == "spotMetaAndAssetCtxs":
        tokens = [dict(name=k, index=i) for i, k in enumerate(["USDC", "HYPE", "UBTC", "PURR"])]
        pairs = [dict(name=n, tokens=[i, 0], index=i) for i, n in ((1, "@107"), (2, "@142"), (3, "PURR/USDC"))]
        return [dict(tokens=tokens, universe=pairs), [dict(coin=n, midPx=p, markPx=p) for n, p in (("@107", "70"), ("@142", "50000"), ("PURR/USDC", "0.07"))]]
    if kind == "metaAndAssetCtxs":
        universe = [dict(name=k, maxLeverage=10) for k in COINS] + [dict(name="DEAD", isDelisted=True)]
        ctx = [dict(funding="0.0000125", openInterest=str(1e9 / p), prevDayPx=str(p * 0.97), dayNtlVlm="250000000",
                    premium="-0.0001", markPx=str(p)) for p in COINS.values()]
        return [dict(universe=universe), ctx + [dict(ctx[0])]]
    if kind == "predictedFundings":
        hl = ["HlPerp", dict(fundingRate="0.0000125", fundingIntervalHours=1)]
        other = lambda name, rate: [name, dict(fundingRate=rate, fundingIntervalHours=8)]  # noqa: E731
        return [["HYPE", [["BinPerp", None], hl, ["BybitPerp", None]]], ["GONE", [hl]]] + [
            [k, [other("BinPerp", "0.0004"), hl, other("BybitPerp", "-0.0001")]] for k in COINS if k != "HYPE"]
    coin = body.get("coin") or body["req"]["coin"]
    p = COINS[coin]
    if kind == "l2Book":
        step = p * (0.001 if body.get("nSigFigs") else 0.00001)
        side = lambda sign: [dict(px=str(round(p + sign * step * (i + 0.5), 8)), sz=str((3 + i % 4) * 9e4 / p), n=3) for i in range(20)]  # noqa: E731
        return dict(coin=coin, levels=[side(-1), side(1)])
    if kind == "fundingHistory":
        return [dict(time=(now - (168 - i) * 3600) * 1000, fundingRate=str(0.0000125 * (1 + math.sin(i / 9)))) for i in range(168)]
    sec = {"15m": 900, "1h": 3600, "4h": 14400, "1d": 86400}[body["req"]["interval"]]
    out, first = [], now // sec - 299
    for i in range(300):
        a, b = (p * (1 + 0.05 * math.sin(x / 17) + 0.01 * math.sin(x)) for x in (i - 299, i - 298))
        out.append(dict(t=(first + i) * sec * 1000, o=str(a), c=str(b), h=str(max(a, b) * 1.004), l=str(min(a, b) * 0.996), v=str(1000 + i % 30 * 90)))
    return out


def _okx(url):
    now = int(time.time())
    if "instruments" in url:
        return [dict(instId=f"{c}-USDT-SWAP", ctVal="0.01", ctMult="1") for c in COINS]
    if "liquidation" in url:
        if "after=" in url:
            return []
        coin = url.split("uly=")[1].split("-")[0]
        return [dict(details=[dict(ts=str((now - i * 1500) * 1000), bkPx=str(COINS[coin]), sz=str(2000 + 900 * (i % 5)),
                                   posSide="short" if i % 4 else "long", side="buy") for i in range(50)])]
    rows = range(200)
    if "open-interest" in url:
        return [[str((now - i * 3600) * 1000), str(2e8 * (1 - i / 1000)), "9000000"] for i in rows]
    if "ratio" in url:
        return [[str((now - i * 3600) * 1000), str(round(2 + math.sin(i / 20), 2))] for i in rows]
    return [[str((now - i * 3600) * 1000), "4000000", "6000000"] for i in range(72)]


def _deribit(url):
    ccy, out = url.rsplit("=", 1)[1], []
    for coin in ([ccy] if ccy != "USDC" else ["SOL", "HYPE", "XRP"]):
        spot = COINS.get(coin, 0.8)
        for days in (1, 6, 30, 90):
            exp = time.strftime("%d%b%y", time.gmtime(time.time() + days * 86400)).upper().lstrip("0")
            for k in range(-14, 15):
                strike = spot * (1 + k * 0.02)
                text = f"{strike:.0f}" if spot > 20 else f"{strike:.3f}".replace(".", "d")
                for side in "CP":
                    out.append(dict(instrument_name=f"{coin}{'_USDC' if ccy == 'USDC' else ''}-{exp}-{text}-{side}",
                                    open_interest=100 + abs(k) * 20 + (300 if k == (5 if side == "C" else -5) else 0),
                                    volume=10, mark_iv=55 - k * 0.4, underlying_price=spot))
    return dict(result=out)


def _macro(url):
    now = time.time()
    if "polymarket" in url:
        probs = {-50: 0.01, -25: 0.01, 0: 0.1, 25: 0.87, 50: 0.01}
        names = {-50: "50+ bps decrease", -25: "25 bps decrease", 0: "No change", 25: "25 bps increase", 50: "50+ bps increase"}
        market = lambda p: [dict(groupItemTitle=names[k], outcomePrices=f'["{v}", "{1 - v}"]', oneWeekPriceChange=0.06) for k, v in p.items()]  # noqa: E731
        end = lambda days: time.strftime("%Y-%m-%dT03:59:00Z", time.gmtime(now + days * 86400))  # noqa: E731
        return [dict(endDate=end(80), volume=2e6, markets=market({-50: 0.02, -25: 0.13, 0: 0.6, 25: 0.24, 50: 0.01})), dict(endDate=end(30), volume=2.5e7, markets=market(probs)),
                dict(endDate=end(-20), volume=9, markets=market(probs)), dict(endDate=end(130), volume=9, markets=market(probs)[:3])]
    if "newyorkfed" in url:
        return dict(refRates=[dict(effectiveDate="2026-12-23", percentRate=4.14, targetRateFrom=4.0, targetRateTo=4.25)])
    if "/ZQ" in url:
        return dict(chart=dict(result=[dict(meta=dict(regularMarketPrice=95.8 - "FGHJKMNQUVXZ".index(url.split("/ZQ")[1][0]) * 0.02, regularMarketTime=int(now)))]))
    seed = sum(map(ord, url.split("/chart/")[1].split("?")[0]))
    back = 1100 if "range=2y" in url or "range=10y" in url else 300
    days = [d for d in range(int(now // 86400) - back, int(now // 86400) + 1) if (d + 3) % 7 < 5 or "-USD" in url]
    px = [100 * math.exp(0.03 * math.sin(d / 17) + 0.012 * math.sin(d * seed)) for d in days]
    return dict(chart=dict(result=[dict(meta=dict(gmtoffset=-18000), timestamp=[d * 86400 + 52200 for d in days], indicators=dict(quote=[dict(close=px)]))]))


def _date(d, style="%Y-%m-%d"):
    return time.strftime(style, time.gmtime(d * 86400))


@functools.lru_cache(None)
def nav_xlsx(code, today):
    """Tabel State Street: unit beredar naik turun, satu kali pecah saham 2:1 di tengah."""
    seed, rows = sum(map(ord, code)), []
    for i, d in enumerate(x for x in range(today - 1400, today) if (x + 3) % 7 < 5):
        half = 2 if code == "xlk" and i > 500 else 1
        nav, units = 100 * math.exp(0.05 * math.sin(i / 40 + seed) + i * 1e-4) / half, 5e8 * (1 + 0.05 * math.sin(i / 60 + seed * 2)) * half
        rows.append((_date(d, "%d-%b-%Y"), nav, units))
    words, body = ["Date", "NAV", "Shares Outstanding"], ['<row r="4"><c r="A4" t="s"><v>0</v></c><c r="B4" t="s"><v>1</v></c><c r="C4" t="s"><v>2</v></c></row>']
    for i, (day, nav, units) in enumerate(reversed(rows)):
        words.append(day)
        body.append(f'<row r="{i + 5}"><c r="A{i + 5}" t="s"><v>{len(words) - 1}</v></c><c r="B{i + 5}"><v>{nav}</v></c><c r="C{i + 5}"><v>{units}</v></c></row>')
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/sharedStrings.xml", "<sst>" + "".join(f"<si><t>{w}</t></si>" for w in words) + "</sst>")
        z.writestr("xl/worksheets/sheet1.xml", "<sheetData>" + "".join(body) + "</sheetData>")
    return out.getvalue()


def _flows(url):
    today = int(time.time() // 86400)
    if "stablecoins" in url:
        return [dict(date=str(d * 86400), totalCirculatingUSD=dict(peggedUSD=2e11 * (1 + 0.03 * math.sin(d / 50)))) for d in range(today - 1200, today + 1)]
    return [dict(report_date_as_yyyy_mm_dd=_date(d) + "T00:00:00.000", open_interest_all="20000", asset_mgr_positions_long=str(6000 + 900 * math.sin(d / 50)), asset_mgr_positions_short="3000") for d in range(today - 5, today - 1000, -7)]


def _token(x=0, y=0, px=100.0, sol=50.0):
    side = lambda q, p: dict(amount=str(q), usd=str(q * p), amountSol=str(q * p / sol))  # noqa: E731
    return dict(tokenX=side(x, px), tokenY=side(y, sol), total=dict(usd=str(x * px + y * sol), sol=str((x * px + y * sol) / sol)))


def meteora_positions(pool, count=9):
    """Tiap posisi: masuk 10 SOL, keluar sebagian token X yang harganya turun ke $80, fee 0,3 SOL."""
    now = int(time.time())
    return [dict(positionAddress=f"{pool}{i}", createdAt=now - 86400 * (i + 2), closedAt=now - 86400 * (i + 1) - i * 5000, isClosed=True, minPrice="1.5", maxPrice="2.5",
                 allTimeDeposits=_token(0, 10), allTimeWithdrawals=_token(2, 6.5 + i % 3 * 0.2, 80), allTimeFees=_token(0, 0.3)) for i in range(count)]


def _meteora(url):
    if "/portfolio/open" in url:
        return dict(totalPositions=2, pools=[])
    if "/portfolio" in url:
        return dict(hasNext=False, pools=[dict(poolAddress=f"POOL{i}", tokenX=f"KOIN{i}", tokenY="SOL", tokenXMint=f"mint{i}", tokenYMint="So11111111111111111111111111111111111111112", lastClosedAt=int(time.time()) - 3600) for i in range(6)])
    return dict(hasNext=False, positions=meteora_positions(url.split("/positions/")[1].split("/")[0]))


def finder_db(path, owner):
    """Database wallet finder versi Elysium: satu posisi beres, satu masih terbuka, satu tanpa harga."""
    now, conn = int(time.time()), sqlite3.connect(path)
    conn.executescript("""CREATE TABLE tokens (addr TEXT, symbol TEXT); CREATE TABLE pools (id TEXT, c0 TEXT, c1 TEXT);
        CREATE TABLE positions (pos_key TEXT, owner TEXT, pool TEXT, open_ts INTEGER, close_ts INTEGER, minted INTEGER, valued INTEGER, launch INTEGER);
        CREATE TABLE events (block INTEGER, log_index INTEGER, pos_key TEXT, kind TEXT, delta TEXT, v_state INTEGER, a0 REAL, a1 REAL, f0 REAL, f1 REAL, u0 REAL, u1 REAL);""")
    conn.executemany("INSERT INTO tokens VALUES (?, ?)", [("0xa", "HYPE"), ("0xb", "USDC")])
    conn.execute("INSERT INTO pools VALUES ('p1', '0xA', '0xB')")
    conn.executemany("INSERT INTO positions VALUES (?, ?, 'p1', ?, ?, 1, ?, 0)", [("v3:1", owner.upper().replace("0X", "0x"), now - 90000, now - 3600, 1), ("v3:2", owner, now - 9000, None, 1), ("v3:3", owner, now - 9000, now - 100, 0), ("v3:4", "0xorang", now - 9000, now - 100, 1)])
    conn.executemany("INSERT INTO events VALUES (?, 0, 'v3:1', ?, ?, 1, ?, ?, ?, ?, ?, 1)", [(1, "inc", "5", 10, 700, 0, 0, 70), (2, "dec", "-5", 14, 420, 0, 0, 60), (3, "col", "0", 14, 420, 1, 20, 60)])
    conn.commit()
    conn.close()


def fake_raw(url, body=None):
    if "ssga.com" in url:
        return nav_xlsx(url.split("us-en-")[1].split(".")[0], int(time.time() // 86400))
    if "etfFlow" in url:
        today = int(time.time() // 86400)
        return ("day,etfFlow\n" + "\n".join(f"{_date(d)},{3e8 * math.sin(d / 50):.0f}" for d in range(today - 700, today) if (d + 3) % 7 < 5)).encode()
    return _treasury(url)


def _treasury(url):
    """CSV Treasury: yield naik 0,1 bps per hari, kurva normal."""
    year, real = int(url.split("daily-treasury-rates.csv/")[1][:4]), "real_yield" in url
    cols = ["5 YR", "7 YR", "10 YR", "20 YR", "30 YR"] if real else ["1 Mo", "1.5 Month", "3 Mo", "6 Mo", "1 Yr", "2 Yr", "3 Yr", "5 Yr", "7 Yr", "10 Yr", "20 Yr", "30 Yr"]
    today, rows = int(time.time() // 86400), []
    for d in range(today - 1, today - 420, -1):
        t = time.gmtime(d * 86400)
        if t.tm_year == year and t.tm_wday < 5:
            rows.append(time.strftime("%m/%d/%Y", t) + "," + ",".join(f"{(2 if real else 4) + i * 0.1 - (today - d) * 0.001:.3f}" for i in range(len(cols))))
    return ("Date," + ",".join(f'"{c}"' for c in cols) + "\n" + "\n".join(rows)).encode()


def _search(url):
    if "dexscreener.com" in url:
        return dict(pairs=[dict(chainId=c, dexId=x, url="https://dexscreener.com/" + c + "/contoh", baseToken=dict(address="Contoh" + "1" * 38, symbol="BONK", name="Bonk"),
                                quoteToken=dict(symbol="SOL"), priceUsd="0.0000019", priceChange=dict(h24=-3.2), liquidity=dict(usd=u), volume=dict(h24=u / 3))
                           for c, x, u in (("solana", "meteora", 150300), ("solana", "orca", 210700), ("base", "uniswap", 9100))])
    if "/search" in url:
        return dict(coins=[dict(id="pepe"), dict(id="pepe-unchained")])
    return [dict(id=i, name=n, symbol="pepe", current_price=p, market_cap=m, market_cap_rank=r, total_volume=m and m / 20,
                 price_change_percentage_24h=0.8, price_change_percentage_7d_in_currency=-6.1)
            for i, n, p, m, r in (("pepe", "Pepe", 3.8e-6, 1.6e9, 41), ("pepe-unchained", "Pepe Unchained", 0.0004, 0, None))]


def fake_get(url, body=None):
    if "coingecko.com" in url or "dexscreener.com" in url:
        return _search(url)
    if any(x in url for x in ("polymarket", "newyorkfed", "finance.yahoo")):
        return _macro(url)
    if "hyperliquid.xyz" in url:
        return _hl(body)
    if "stablecoins.llama" in url or "cftc.gov" in url:
        return _flows(url)
    if "datapi.meteora" in url:
        return _meteora(url)
    if "okx.com" in url:
        return dict(code="0", data=_okx(url))
    if "deribit" in url:
        return _deribit(url)
    if "coinmetrics" in url:
        return dict(data=[dict(CapMVRVCur="1.0132")])
    if "mempool" in url:
        return dict(fastestFee=3)
    if "v2/chains" in url:
        return [dict(name="Solana", tvl=5.1e9), dict(name="Ethereum", tvl=5e10)]
    return dict(total24h=2.0e6, total7d=15.4e6, total30d=85.4e6)
