"""Hitung ulang peluang buat layar ASIM: python3 scripts/asym_study.py (sekitar 10 detik, tanpa API key).

Aturannya: beli, jual rugi di -25%, target +50/75/100%, maksimal tiga tahun. Low dan high harian dipakai, dan kalau dua-duanya
kena di hari yang sama, dihitung rugi. Peluang diambil dari riwayat aset itu sendiri dan dari aset sejenis, termasuk yang
ambruk, karena aset yang kita pegang sekarang kepilih justru karena sudah naik.
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cryptomonitor import terminal as t
from cryptomonitor.asym import OUT, STOP, TARGETS, band, first_hit

STOCKS = """CSCO INTC MSFT ORCL QCOM AMD MU IBM META NFLX TSLA AAPL AMZN GOOGL AVGO PYPL SHOP ZM PTON NOK TXN ADBE CRM BA GE C AIG F
EBAY BIDU BABA SNAP COIN LUMN VOD PFE MRNA""".split()
COINS = """SOL AVAX DOT LINK ADA BNB XRP DOGE ETH LTC ATOM FIL NEAR APT21794 UNI7083 AAVE FTT LUNC EOS XLM TRX BCH ICP ALGO SAND MANA
AXS CRO DYDX SUI20947 ARB11841 OP""".split()
CHAIN = "eth ltc bch doge xrp ada dash zec etc xlm link uni aave".split()
SKIP, YEARS = 60, 3


def yahoo(sym):
    r = t.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1=915148800&period2={int(time.time())}&interval=1d")["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    adj = (r["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]
    return [(lo * a / c, hi * a / c, a) for lo, hi, c, a in zip(q["low"], q["high"], q["close"], adj) if lo and hi and c and a]


def chain(sym):
    d = t.get("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=" + sym +
              "&metrics=PriceUSD,CapMVRVCur&frequency=1d&page_size=10000&start_time=2013-01-01")["data"]
    d = [(float(r["PriceUSD"]), float(r["CapMVRVCur"])) for r in d if r.get("PriceUSD") and r.get("CapMVRVCur")]
    return [(p, p, p) for p, _ in d], [m for _, m in d]


def drawdown(bars):
    top, out = 0, []
    for b in bars:
        top = max(top, b[2])
        out.append(b[2] / top - 1)
    return out


def trades(bars, year, picks, target=75):
    """Satu pembelian tiap bulan di hari yang dipilih. Yang belum kelar nggak dihitung."""
    out, last = [], -999
    for i in picks:
        if i - last < year // 12:
            continue
        last = i
        r = first_hit(bars[i + 1:i + 1 + YEARS * year], bars[i][2], target)
        if r:
            out.append(r)
    return out


def rate(rows):
    return round(100 * sum(w for w, _ in rows) / len(rows)) if rows else None


def main():
    names = ["BTC-USD", "HYPE32196-USD", "NVDA"] + STOCKS + [c + "-USD" for c in COINS]

    def safe(fn, s):
        for wait in (0, 3, 8):
            time.sleep(wait)
            try:
                return s, fn(s)
            except Exception as exc:
                err = exc
        print("dilewat", s, err, file=sys.stderr)
        return s, None

    with ThreadPoolExecutor(6) as ex:
        px = {s: v for s, v in ex.map(lambda s: safe(yahoo, s), names) if v and len(v) > 300}
        ch = {s: v for s, v in ex.map(lambda s: safe(chain, s), ["btc"] + CHAIN) if v and len(v[0]) > 700}
    peers = dict(koin=[s for s in px if s.endswith("-USD") and s[:-4] in COINS], saham=[s for s in px if s in STOCKS])
    if len(peers["koin"]) < 25 or len(peers["saham"]) < 30 or len(ch) < 10 or not {"BTC-USD", "HYPE32196-USD", "NVDA"} <= px.keys():
        sys.exit("Terlalu banyak sumber yang gagal. File lama dibiarkan.")
    per = lambda s: 252 if s == "NVDA" or s in STOCKS else 365  # noqa: E731
    every = lambda s, tg: trades(px[s], per(s), range(SKIP, len(px[s])), tg)  # noqa: E731
    pool = {k: {tg: [r for s in v for r in every(s, tg)] for tg in TARGETS} for k, v in peers.items()}
    lost = [x for v in pool.values() for w, x in v[75] if not w]
    out = dict(as_of=time.strftime("%Y-%m-%d", time.gmtime()), loss_pct=round(-100 * sum(lost) / len(lost)), assets={})
    zones = {}
    for kind, group in peers.items():
        zones[kind] = {}
        for s in group:
            dd = drawdown(px[s])
            for b in range(10):
                zones[kind].setdefault(b, []).extend(trades(px[s], per(s), [i for i in range(SKIP, len(dd)) if band("dd", dd[i]) == b]))
    mv = {b: [r for s, (bars, m) in ch.items() if s != "btc" for r in trades(bars, 365, [i for i, x in enumerate(m) if band("mvrv", x) == b])] for b in range(6)}
    mv_all = rate([r for s, (bars, _) in ch.items() if s != "btc" for r in trades(bars, 365, range(len(bars)))])
    for name, sym, kind in (("BTC", "BTC-USD", "koin"), ("HYPE", "HYPE32196-USD", "koin"), ("NVDA", "NVDA", "saham")):
        own = {tg: every(sym, tg) for tg in TARGETS}
        a = dict(peer=kind, peers=len(peers[kind]), n=len(own[75]), years=round(len(px[sym]) / per(sym), 1), top=max(b[2] for b in px[sym]),
                 odds={str(tg): sorted((rate(own[tg]), rate(pool[kind][tg]))) for tg in TARGETS})
        if name == "BTC":
            bars, m = ch["btc"]
            a.update(by="mvrv", zone_peers=len(ch) - 1, base=mv_all)
            mine, others = {b: trades(bars, 365, [i for i, x in enumerate(m) if band("mvrv", x) == b]) for b in range(6)}, mv
        else:
            dd = drawdown(px[sym])
            a.update(by="dd", zone_peers=len(peers[kind]), base=rate(pool[kind][75]))
            mine, others = {b: trades(px[sym], per(sym), [i for i in range(SKIP, len(dd)) if band("dd", dd[i]) == b]) for b in range(10)}, zones[kind]
        a["zones"] = {str(b): dict(win=sum(w for w, _ in v), n=len(v), peer=rate(others[b])) for b, v in mine.items()}
        out["assets"][name] = a
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
