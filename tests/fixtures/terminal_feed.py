"""Pengganti terminal.get buat tes dan data contoh. Bentuknya sama dengan jawaban asli tiap sumber."""

import math
import time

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


def fake_get(url, body=None):
    if "hyperliquid.xyz" in url:
        return _hl(body)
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
