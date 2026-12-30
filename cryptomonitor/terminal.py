"""Tab Terminal: data kripto on-demand per aset (gaya Bloomberg), read-only, stdlib-only, tanpa API key.

Sumber: Hyperliquid (candle, order book, funding), OKX (OI, long/short, taker, likuidasi), Deribit (opsi),
DefiLlama, CoinMetrics, mempool.space. Tiap panel berdiri sendiri: satu sumber mati cuma mengosongkan
panelnya. Beda dari /api/wire, request di sini boleh menunggu jaringan, tapi hasilnya dibagi lewat cache
ber-TTL supaya banyak tab atau perangkat nggak menambah beban ke API publik.
"""

from __future__ import annotations

import json
import math
import re
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from .radar_wire import num, ssl_context

HL = "https://api.hyperliquid.xyz/info"
OKX = "https://www.okx.com/api/v5/"
DERIBIT = "https://www.deribit.com/api/v2/public/get_book_summary_by_currency?kind=option&currency="
LLAMA = "https://api.llama.fi/"
GECKO = "https://api.coingecko.com/api/v3/"
DEX = "https://api.dexscreener.com/latest/dex/search?q="
NO_CHART = "?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true"
HOUR, DAY = 3600, 86400
TF = {"15m": 900, "1h": HOUR, "4h": 4 * HOUR, "1d": DAY}
BARS = 300
OPTION_COINS = {"BTC": "BTC", "ETH": "ETH", "SOL": "USDC", "HYPE": "USDC", "XRP": "USDC", "AVAX": "USDC", "TRX": "USDC"}
LIQ_COINS = ("BTC", "ETH", "SOL", "HYPE")
LIQ_PAGES = 45
CHAINS = {"SOL": ("solana", "Solana"), "ETH": ("ethereum", "Ethereum")}
STALE_MAX = HOUR


# ---------- Jaringan dan cache ----------
def raw(url: str, body: dict | None = None) -> bytes:
    req = Request(
        url,
        json.dumps(body).encode() if body else None,
        {"User-Agent": "Mozilla/5.0 (compatible; MarketWire/1.0)", "Content-Type": "application/json"},
    )
    for last in (False, True):
        try:
            with urlopen(req, timeout=8, context=ssl_context()) as r:
                return r.read(24_000_000)
        except HTTPError as exc:
            # Satu layar bisa butuh belasan data sekaligus. Kalau ditolak karena kecepetan, tunggu sebentar dan coba sekali lagi.
            if exc.code != 429 or last:
                raise
            time.sleep(0.8)


def get(url: str, body: dict | None = None):
    return json.loads(raw(url, body))


def okx(path: str) -> list:
    d = get(OKX + path)
    if str(d.get("code")) != "0":
        raise ValueError(f"okx {d.get('code')}")
    return d["data"]


class Cache:
    """TTL per kunci, satu penarik per kunci. Kalau sumber gagal, nilai lama dipakai maksimal STALE_MAX."""

    def __init__(self):
        self._lock = threading.Lock()
        self._keys: dict[str, threading.Lock] = {}
        self._data: dict[str, tuple[float, object]] = {}
        self._retry: dict[str, float] = {}
        self.health: dict[str, dict] = {}

    def __call__(self, key: str, ttl: float, fn, source: str = ""):
        with self._lock:
            # Simbol dibatasi daftar Hyperliquid, tapi jaga-jaga supaya memori nggak tumbuh tanpa batas.
            if len(self._data) > 600:
                for k in sorted(self._data, key=lambda k: self._data[k][0])[:200]:
                    self._data.pop(k, None)
            lock = self._keys.setdefault(key, threading.Lock())
        with lock:
            now, hit = time.time(), self._data.get(key)
            if hit and now - hit[0] < ttl:
                return hit[1]
            if now < self._retry.get(key, 0):
                if hit and now - hit[0] < STALE_MAX:
                    return hit[1]
                raise ConnectionError("sumber baru saja gagal, dicoba lagi sebentar")
            try:
                value = fn()
            except Exception as exc:
                self._retry[key] = time.time() + 15
                self._note(source, exc, now)
                if hit and now - hit[0] < STALE_MAX:
                    return hit[1]
                raise
            self._retry.pop(key, None)
            self._data[key] = (time.time(), value)
            self._note(source, None, now)
            return value

    def _note(self, source, exc, started):
        if not source:
            return
        row = self.health.setdefault(source, dict(ok_at=None, error=None, error_at=None))
        if exc is None:
            row.update(ok_at=int(time.time()), ms=round((time.time() - started) * 1000), error=None)
        else:
            code = getattr(exc, "code", None)
            row.update(error=f"http_{code}" if code else type(exc).__name__, error_at=int(time.time()))


cache = Cache()


def panels(jobs: dict) -> dict:
    """Jalankan semua panel barengan. Panel gagal jadi None, yang lain tetap tampil."""
    out = {}
    with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as ex:
        futures = {k: ex.submit(fn) for k, fn in jobs.items()}
        for k, f in futures.items():
            try:
                out[k] = f.result()
            except Exception:
                out[k] = None
    return out


# ---------- Hyperliquid ----------
def perps() -> dict[str, dict]:
    def load():
        meta, ctx = get(HL, {"type": "metaAndAssetCtxs"})
        out = {}
        for m, c in zip(meta["universe"], ctx):
            px, prev, fund = num(c.get("markPx")), num(c.get("prevDayPx")), num(c.get("funding"))
            if m.get("isDelisted") or not px:
                continue
            out[m["name"]] = dict(
                symbol=m["name"], mark=px, change_24h_pct=(px / prev - 1) * 100 if prev else None,
                funding_apr_pct=fund * 24 * 365 * 100 if fund is not None else None,
                oi_usd=(num(c.get("openInterest")) or 0) * px, volume_24h=num(c.get("dayNtlVlm")),
                premium_pct=(num(c.get("premium")) or 0) * 100, max_leverage=m.get("maxLeverage"),
            )
        return out

    return cache("perps", 10, load, "Hyperliquid")


def resolve(symbol: str) -> str | None:
    """Nama aset persis seperti di Hyperliquid (kPEPE dan sejenisnya peka huruf besar), atau None."""
    if not re.fullmatch(r"[A-Za-z0-9]{1,15}", symbol or ""):
        return None
    names = {k.upper(): k for k in perps()}
    return names.get(symbol.upper()) or names.get("K" + symbol.upper())  # PEPE dijual per 1.000 sebagai kPEPE


def candles(sym: str, tf: str) -> list[dict]:
    def load():
        start = int((time.time() - BARS * TF[tf]) * 1000)
        rows = get(HL, {"type": "candleSnapshot", "req": {"coin": sym, "interval": tf, "startTime": start}})
        return [dict(time=r["t"] // 1000, open=float(r["o"]), high=float(r["h"]), low=float(r["l"]),
                     close=float(r["c"]), volume=float(r["v"])) for r in rows]

    return cache(f"candles:{sym}:{tf}", 12, load, "Hyperliquid")


def book(sym: str) -> dict:
    """Dua ukuran: `best` buat spread asli, `levels` digabung 4 angka penting supaya tembok order kelihatan."""

    def load():
        fine = get(HL, {"type": "l2Book", "coin": sym})["levels"]
        wide = get(HL, {"type": "l2Book", "coin": sym, "nSigFigs": 4})["levels"]
        return book_view(fine, wide)

    return cache(f"book:{sym}", 2.5, load, "Hyperliquid")


def book_view(fine: list, wide: list) -> dict:
    if not fine[0] or not fine[1]:
        return dict(bids=[], asks=[], spread_bps=None, imbalance_pct=None, reach_pct=None)
    bid, ask = float(fine[0][0]["px"]), float(fine[1][0]["px"])
    mid = (bid + ask) / 2
    side = lambda rows: [dict(px=float(r["px"]), usd=float(r["px"]) * float(r["sz"])) for r in rows]  # noqa: E731
    bids, asks = side(wide[0]), side(wide[1])
    # Bandingin di jarak yang sama dari harga tengah, kalau nggak sisi yang levelnya lebih jauh selalu menang.
    reach = min(mid - bids[-1]["px"], asks[-1]["px"] - mid) if bids and asks else 0
    b = sum(r["usd"] for r in bids if mid - r["px"] <= reach)
    a = sum(r["usd"] for r in asks if r["px"] - mid <= reach)
    return dict(
        bid=bid, ask=ask, mid=mid, spread_bps=(ask - bid) / mid * 10_000, bids=bids[:12], asks=asks[:12],
        bid_usd=b, ask_usd=a, imbalance_pct=(b - a) / (a + b) * 100 if a + b else None, reach_pct=reach / mid * 100,
    )


def funding_history(sym: str) -> list[dict]:
    def load():
        rows = get(HL, {"type": "fundingHistory", "coin": sym, "startTime": int((time.time() - 7 * DAY) * 1000)})
        return [dict(ts=r["time"] // 1000, value=float(r["fundingRate"]) * 24 * 365 * 100) for r in rows]

    return cache(f"fundhist:{sym}", 600, load, "Hyperliquid")


VENUE = {"HlPerp": "hl", "BinPerp": "binance", "BybitPerp": "bybit"}


def funding_board(raw: list, markets: dict) -> list[dict]:
    rows = []
    for name, venues in raw:
        m = markets.get(name)
        if not m:
            continue
        r = dict(symbol=name, oi_usd=m["oi_usd"], change_24h_pct=m["change_24h_pct"], hl=None, binance=None, bybit=None)
        for venue, v in venues:
            rate = num((v or {}).get("fundingRate"))
            if venue in VENUE and rate is not None:
                r[VENUE[venue]] = rate / (num(v.get("fundingIntervalHours")) or 8) * 24 * 365 * 100
        have = [r[k] for k in ("hl", "binance", "bybit") if r[k] is not None]
        r["spread"] = max(have) - min(have) if len(have) > 1 else None
        rows.append(r)
    return sorted(rows, key=lambda r: -r["oi_usd"])


def funding() -> list[dict]:
    raw = cache("predicted", 60, lambda: get(HL, {"type": "predictedFundings"}), "Hyperliquid")
    return funding_board(raw, perps())


# ---------- OKX ----------
def flow(sym: str) -> dict:
    """OI, rasio akun long/short, dan volume taker per jam selama 7 hari. Cuma pasar OKX."""

    def rows(path, cols):
        return [dict(zip(("ts", *cols), (int(r[0]) // 1000, *map(float, r[1:])))) for r in reversed(okx(path)[: 7 * 24])]

    def load():
        q = f"ccy={sym}&period=1H"
        out = panels(dict(
            oi=lambda: rows(f"rubik/stat/contracts/open-interest-volume?{q}", ("oi", "volume")),
            ratio=lambda: rows(f"rubik/stat/contracts/long-short-account-ratio?{q}", ("value",)),
            taker=lambda: rows(f"rubik/stat/taker-volume?{q}&instType=CONTRACTS", ("sell", "buy")),
        ))
        if not any(out.values()):
            raise ConnectionError("okx kosong")
        return out

    return cache(f"flow:{sym}", 300, load, "OKX")


_liq: dict[str, dict] = defaultdict(lambda: dict(rows={}, since=None))


def liquidations(sym: str) -> dict:
    """Likuidasi OKX 24 jam. Tarikan pertama mundur sampai 24 jam, berikutnya berhenti begitu ketemu data lama."""

    def load():
        size = {r["instId"]: float(r["ctVal"]) * float(r.get("ctMult") or 1)
                for r in cache("okx_inst", DAY, lambda: okx("public/instruments?instType=SWAP"), "OKX") if r.get("ctVal")}
        ct = size[f"{sym}-USDT-SWAP"]
        mem, now = _liq[sym], time.time()
        cut, after, seen = now - DAY, "", False
        newest = max((r["ts"] for r in mem["rows"].values()), default=None)
        fresh: dict = {}
        oldest = now
        for _ in range(LIQ_PAGES):
            page = [d for x in okx(f"public/liquidation-orders?instType=SWAP&uly={sym}-USDT&state=filled&limit=100{after}")
                    for d in x["details"]]
            if not page:
                oldest, seen = cut, True
                break
            for d in page:
                ts, px, sz = int(d["ts"]) / 1000, float(d["bkPx"]), float(d["sz"])
                long = d["posSide"] == "long" if d.get("posSide") in ("long", "short") else d.get("side") == "sell"
                fresh[(d["ts"], d["bkPx"], d["sz"], long)] = dict(ts=ts, px=px, usd=px * sz * ct, side="long" if long else "short")
            oldest = min(int(d["ts"]) for d in page) / 1000
            if newest is not None and oldest <= newest:
                seen = True
                break
            if oldest <= cut:
                break
            after = f"&after={int(oldest * 1000)}"
        # Ada lubang antara data baru dan lama: buang yang lama supaya cakupan yang ditulis tetap jujur.
        joined = seen and newest is not None and mem["since"] is not None
        rows = {**(mem["rows"] if joined else {}), **fresh}
        mem["rows"] = {k: r for k, r in rows.items() if r["ts"] >= cut}
        mem["since"] = max(cut, mem["since"] if joined else oldest)
        return liq_view(sym, list(mem["rows"].values()), mem["since"], now)

    return cache(f"liq:{sym}", 45, load, "OKX")


def liq_view(sym: str, rows: list[dict], since: float, now: float) -> dict:
    rows = sorted(rows, key=lambda r: -r["ts"])
    side = lambda s, h: sum(r["usd"] for r in rows if r["side"] == s and r["ts"] >= now - h * HOUR)  # noqa: E731
    first = int(now // HOUR) - 23
    hours = [dict(ts=(first + i) * HOUR, long=0.0, short=0.0) for i in range(24)]
    for r in rows:
        i = int(r["ts"] // HOUR) - first
        if 0 <= i < 24:
            hours[i][r["side"]] += r["usd"]
    return dict(
        symbol=sym, covered_h=round((now - since) / HOUR, 1), count=len(rows), hours=hours,
        windows={str(h): dict(long=side("long", h), short=side("short", h)) for h in (1, 4, 24)},
        largest=[dict(r, symbol=sym) for r in sorted(rows, key=lambda r: -r["usd"])[:8]],
        latest=[dict(r, symbol=sym) for r in rows[:15]],
    )


# ---------- Opsi Deribit ----------
def _strike(s: str) -> float:
    return float(s.replace("d", "."))


def _delta(call: bool, spot: float, strike: float, iv: float, years: float) -> float:
    d1 = (math.log(spot / strike) + iv * iv / 2 * years) / (iv * math.sqrt(years))
    n = 0.5 * (1 + math.erf(d1 / math.sqrt(2)))
    return n if call else n - 1


def max_pain(strikes: list[dict]) -> float | None:
    """Strike yang bikin total nilai opsi jatuh tempo paling kecil buat pemegangnya."""
    if not any(s["call"] + s["put"] for s in strikes):
        return None
    pay = lambda p: sum(s["call"] * max(0, p - s["strike"]) + s["put"] * max(0, s["strike"] - p) for s in strikes)  # noqa: E731
    return min((s["strike"] for s in strikes), key=pay)


def option_board(sym: str, rows: list[dict], now: float) -> dict:
    by: dict = defaultdict(list)
    for r in rows:
        name = str(r.get("instrument_name", "")).split("-")
        if len(name) != 4 or name[0].split("_")[0] != sym or name[3] not in "CP":
            continue
        try:
            ts = int(datetime.strptime(name[1], "%d%b%y").replace(hour=8, tzinfo=timezone.utc).timestamp())
            strike = _strike(name[2])
        except ValueError:
            continue
        if ts > now:
            by[ts].append(dict(call=name[3] == "C", strike=strike, oi=num(r.get("open_interest")) or 0,
                               volume=num(r.get("volume")) or 0, iv=num(r.get("mark_iv")), spot=num(r.get("underlying_price"))))
    out = []
    for ts, legs in sorted(by.items()):
        spot = next((x["spot"] for x in legs if x["spot"]), None)
        if not spot:
            continue
        years, grid = (ts - now) / DAY / 365, {}
        for x in legs:
            s = grid.setdefault(x["strike"], dict(strike=x["strike"], call=0.0, put=0.0))
            s["call" if x["call"] else "put"] += x["oi"]
        strikes = sorted(grid.values(), key=lambda s: s["strike"])
        priced = [x for x in legs if x["iv"]]
        near = min((abs(x["strike"] - spot) for x in priced), default=None)
        atm = [x["iv"] for x in priced if abs(x["strike"] - spot) == near]
        iv = sum(atm) / len(atm) if atm else None

        def wing(call, target):
            best = min(((abs(_delta(call, spot, x["strike"], x["iv"] / 100, years) - target), x["iv"])
                        for x in priced if x["call"] == call), default=None)
            return best[1] if best and best[0] <= 0.08 else None

        put25, call25 = wing(False, -0.25), wing(True, 0.25)
        c, p = sum(s["call"] for s in strikes), sum(s["put"] for s in strikes)
        out.append(dict(
            ts=ts, days=round((ts - now) / DAY, 1), spot=spot, call_oi=c, put_oi=p, oi_usd=(c + p) * spot,
            pc=p / c if c else None, max_pain=max_pain(strikes), iv=iv,
            move_pct=iv * math.sqrt(years) if iv else None,
            skew=put25 - call25 if put25 is not None and call25 is not None else None,
            strikes=strikes,
        ))
    c, p = sum(e["call_oi"] for e in out), sum(e["put_oi"] for e in out)
    legs = [x for group in by.values() for x in group]
    vc, vp = (sum(x["volume"] for x in legs if x["call"] == k) for k in (True, False))
    return dict(symbol=sym, spot=out[0]["spot"] if out else None, expiries=out, oi_usd=sum(e["oi_usd"] for e in out),
                pc_oi=p / c if c else None, pc_volume=vp / vc if vc else None)


def options(sym: str) -> dict:
    ccy = OPTION_COINS[sym]
    rows = cache(f"deribit:{ccy}", 120, lambda: get(DERIBIT + ccy)["result"], "Deribit")
    return option_board(sym, rows, time.time())


def main_expiry(opt: dict | None) -> dict | None:
    """Jatuh tempo dengan OI terbesar yang masih relevan (3 sampai 60 hari)."""
    rows = [e for e in (opt or {}).get("expiries", []) if 3 <= e["days"] <= 60] or (opt or {}).get("expiries", [])
    return max(rows, key=lambda e: e["oi_usd"], default=None)


# ---------- Fundamental ----------
def fundamentals(sym: str) -> list[dict]:
    row = lambda label, value, kind, note="": dict(label=label, value=value, kind=kind, note=note)  # noqa: E731

    def btc():
        d = panels(dict(
            mvrv=lambda: get("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=CapMVRVCur&page_size=1")["data"][-1],
            fee=lambda: get("https://mempool.space/api/v1/fees/recommended"),
        ))
        out = []
        if d["mvrv"]:
            v = float(d["mvrv"]["CapMVRVCur"])
            out.append(row("MVRV", v, "x", "di bawah 1: rata-rata pemilik rugi" if v < 1 else "di atas 3,5: historis mahal" if v > 3.5 else "1 = harga beli rata-rata pasar"))
        if d["fee"]:
            out.append(row("Fee jaringan", num(d["fee"].get("fastestFee")), "satvb", "blok berikutnya"))
        return out

    def hype():
        d = get(LLAMA + "summary/fees/hyperliquid?dataType=dailyHoldersRevenue")
        return [row("Buyback 24 jam", num(d.get("total24h")), "usd", "revenue buat pemegang HYPE"),
                row("Buyback 7 hari", num(d.get("total7d")), "usd"),
                row("Buyback 30 hari", num(d.get("total30d")), "usd"),
                row("Setahun kalau tetap", (num(d.get("total30d")) or 0) * 365 / 30 or None, "usd", "dari laju 30 hari")]

    def chain():
        slug, name = CHAINS[sym]
        d = panels(dict(fees=lambda: get(LLAMA + f"overview/fees/{slug}{NO_CHART}"),
                        dex=lambda: get(LLAMA + f"overview/dexs/{slug}{NO_CHART}"),
                        tvl=lambda: next(c["tvl"] for c in get(LLAMA + "v2/chains") if c["name"] == name)))
        if not any(d.values()):
            raise ConnectionError("llama kosong")
        fees, dex = d["fees"] or {}, d["dex"] or {}
        return [row("Fee aplikasi 24 jam", num(fees.get("total24h")), "usd"), row("Fee aplikasi 7 hari", num(fees.get("total7d")), "usd"),
                row("Volume DEX 24 jam", num(dex.get("total24h")), "usd"), row("TVL", num(d["tvl"]), "usd")]

    fn, source = {"BTC": (btc, "CoinMetrics + mempool"), "HYPE": (hype, "DefiLlama")}.get(sym, (chain if sym in CHAINS else None, "DefiLlama"))
    if not fn:
        return []
    return [r for r in cache(f"fund:{sym}", 1800, fn, source) if r["value"] is not None]


# ---------- Bacaan ----------
def flow_stats(f: dict | None) -> dict:
    f = f or {}
    oi, ratio, taker = f.get("oi") or [], f.get("ratio") or [], f.get("taker") or []
    out = dict(oi_24h_pct=None, oi_7d_pct=None, ratio=None, ratio_rank=None, taker_buy_pct=None)
    if len(oi) > 24 and oi[-25]["oi"]:
        out["oi_24h_pct"] = (oi[-1]["oi"] / oi[-25]["oi"] - 1) * 100
    if len(oi) > 100 and oi[0]["oi"]:
        out["oi_7d_pct"] = (oi[-1]["oi"] / oi[0]["oi"] - 1) * 100
    if ratio:
        out["ratio"] = ratio[-1]["value"]
        if len(ratio) > 48:
            out["ratio_rank"] = sum(r["value"] <= ratio[-1]["value"] for r in ratio) / len(ratio) * 100
    day = taker[-24:]
    if total := sum(r["buy"] + r["sell"] for r in day):
        out["taker_buy_pct"] = sum(r["buy"] for r in day) / total * 100
    return out


def _n(v: float, d: int = 1) -> str:
    return f"{v:+.{d}f}%"


def reads(m: dict, st: dict, opt: dict | None, liq: dict | None) -> list[dict]:
    """Rangkuman posisi pasar dari aturan tetap. Bukan sinyal beli/jual dan nggak mengubah DCA v2."""
    out = []
    add = lambda title, text, tone="neutral": out.append(dict(title=title, text=text, tone=tone))  # noqa: E731
    px, oi, f = m.get("change_24h_pct"), st["oi_24h_pct"], m.get("funding_apr_pct")
    if px is not None and oi is not None:
        what = f"Harga {_n(px)} dan OI OKX {_n(oi)} dalam 24 jam."
        if abs(px) < 1 or abs(oi) < 2:
            add("Belum ada dorongan baru", what + " Terlalu kecil buat dibaca sebagai arah.")
        elif px > 0:
            add(*(("Naik karena posisi baru", what + " Kenaikan ini didukung uang baru.", "green") if oi > 0 else
                  ("Naik karena short tutup", what + " Kenaikan dari penutupan posisi biasanya lebih cepat habis.", "amber")))
        else:
            add(*(("Turun dengan posisi baru", what + " Ada yang nambah posisi saat harga turun, tekanannya masih aktif.", "red") if oi > 0 else
                  ("Turun karena posisi ditutup", what + " Leverage lagi dibersihin, bukan short baru.", "amber")))
    if f is not None:
        if f > 25:
            add("Long mulai mahal", f"Funding {f:.0f}% setahun. Long bayar mahal buat bertahan, rawan dibersihin kalau harga turun.", "red")
        elif f < -2:
            add("Short yang bayar", f"Funding {f:.0f}% setahun. Pasar condong short, jadi kenaikan bisa dipercepat short yang tutup.", "green")
    if st["ratio_rank"] is not None and (st["ratio_rank"] >= 95 or st["ratio_rank"] <= 5):
        hi = st["ratio_rank"] >= 95
        add("Akun ritel numpuk di " + ("long" if hi else "short"),
            f"Rasio akun long/short OKX {st['ratio']:.2f}, {'tertinggi' if hi else 'terendah'} dalam 7 hari terakhir atau hampir. Kerumunan satu arah gampang kena likuidasi.", "amber")
    e = main_expiry(opt)
    if e and e["iv"]:
        when = datetime.fromtimestamp(e["ts"], timezone.utc).strftime("%d/%m")
        tail = ""
        if e["skew"] is not None:
            tail = (" Proteksi turun lebih mahal dari taruhan naik." if e["skew"] > 3 else " Taruhan naik lebih mahal dari proteksi turun." if e["skew"] < -3 else " Harga proteksi dan taruhan naik seimbang.")
        lo, hi = e["spot"] * (1 - e["move_pct"] / 100), e["spot"] * (1 + e["move_pct"] / 100)
        add(f"Opsi ngira gerak ±{e['move_pct']:.0f}% sampai {when}", f"Kira-kira {price(lo)} sampai {price(hi)}, peluang sekitar dua pertiga menurut harga opsi.{tail}")
    if liq and liq["covered_h"] >= 23:
        a, b = liq["windows"]["24"]["long"], liq["windows"]["24"]["short"]
        if a + b >= 1e5 and max(a, b) / (a + b) >= 0.7:
            add(f"Yang kena likuidasi mayoritas {'long' if a > b else 'short'}", f"{max(a, b) / (a + b) * 100:.0f}% dari {usd(a + b)} likuidasi OKX 24 jam terakhir.", "amber")
    return out


def usd(v: float | None) -> str:
    if v is None:
        return "–"
    for size, unit in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= size:
            return f"${v / size:.1f}{unit}"
    return f"${v:.0f}"


def price(v: float | None) -> str:
    return "–" if v is None else f"${v:,.0f}" if abs(v) >= 1000 else f"${v:,.2f}" if abs(v) >= 1 else f"${v:.4g}"


# ---------- Layar ----------
def asset(sym: str, tf: str = "1h") -> dict:
    m = perps()[sym]
    jobs = dict(candles=lambda: candles(sym, tf), book=lambda: book(sym), funding_history=lambda: funding_history(sym),
                flow=lambda: flow(sym), fundamentals=lambda: fundamentals(sym),
                venues=lambda: next(r for r in funding() if r["symbol"] == sym))
    if sym in OPTION_COINS:
        jobs["options"] = lambda: options(sym)
    d = panels(jobs)
    # Likuidasi yang belum pernah ditarik butuh sampai 10 detik, jadi layar aset cuma pakai yang sudah ada.
    liq = None
    if sym in LIQ_COINS:
        hit = cache._data.get(f"liq:{sym}")
        liq = hit[1] if hit and time.time() - hit[0] < 600 else None
        if not liq:
            threading.Thread(target=lambda: panels(dict(x=lambda: liquidations(sym))), daemon=True).start()
    st, opt = flow_stats(d["flow"]), d.get("options")
    e = main_expiry(opt)
    return dict(
        kind="asset", symbol=sym, tf=tf, ts=int(time.time()), market=m, candles=d["candles"], book=d["book"],
        funding_history=d["funding_history"], flow=d["flow"], stats=st, venues=d["venues"], fundamentals=d["fundamentals"],
        options=dict({k: v for k, v in e.items() if k != "strikes"}, pc_all=opt["pc_oi"]) if e else None,
        has_options=sym in OPTION_COINS, reads=reads(m, st, opt, liq),
    )


def tick(sym: str, tf: str) -> dict:
    d = panels(dict(book=lambda: book(sym), candles=lambda: candles(sym, tf)))
    return dict(ts=int(time.time()), market=perps().get(sym), book=d["book"], candles=(d["candles"] or [])[-2:])


def liq_board() -> dict:
    d = panels({s: (lambda s=s: liquidations(s)) for s in LIQ_COINS})
    rows = [d[s] for s in LIQ_COINS if d[s]]
    if not rows:
        raise ConnectionError("likuidasi OKX nggak kebaca")
    return dict(kind="liq", ts=int(time.time()), coins=rows, missing=[s for s in LIQ_COINS if not d[s]],
                largest=sorted((r for x in rows for r in x["largest"]), key=lambda r: -r["usd"])[:12])


def find_coins(q: str) -> list[dict]:
    ids = [c["id"] for c in get(GECKO + "search?query=" + quote(q)).get("coins", [])[:8]]
    if not ids:
        return []
    rows = {r["id"]: r for r in get(GECKO + "coins/markets?vs_currency=usd&price_change_percentage=7d&ids=" + quote(",".join(ids)))}
    return [dict(name=r["name"], symbol=r["symbol"].upper(), rank=r.get("market_cap_rank"), price=num(r.get("current_price")),
                 change_24h_pct=num(r.get("price_change_percentage_24h")), change_7d_pct=num(r.get("price_change_percentage_7d_in_currency")),
                 mcap=num(r.get("market_cap")) or None, volume_24h=num(r.get("total_volume")),
                 url="https://www.coingecko.com/en/coins/" + quote(r["id"])) for r in (rows[i] for i in ids if i in rows)]


def find_pools(q: str) -> list[dict]:
    rows = []
    for p in get(DEX + quote(q)).get("pairs") or []:
        base, url = p.get("baseToken") or {}, p.get("url") or ""
        if base.get("address") and url.startswith("https://dexscreener.com/"):
            rows.append(dict(name=base.get("name") or "", symbol=base.get("symbol") or "", quote=(p.get("quoteToken") or {}).get("symbol") or "",
                             address=base["address"], chain=p.get("chainId") or "", dex=p.get("dexId") or "", price=num(p.get("priceUsd")),
                             change_24h_pct=num((p.get("priceChange") or {}).get("h24")), liquidity=num((p.get("liquidity") or {}).get("usd")) or 0,
                             volume_24h=num((p.get("volume") or {}).get("h24")), url=url))
    return sorted(rows, key=lambda r: -r["liquidity"])[:12]


def find(text: str) -> dict | None:
    """Cari koin atau token apa pun lewat nama, ticker, atau alamat kontrak."""
    q = " ".join(re.sub(r"[^\w .-]", " ", text or "").split())
    if not 2 <= len(q) <= 80:
        return None
    key = q if len(q) >= 30 else q.lower()  # alamat Solana peka huruf besar
    d = panels(dict(coins=lambda: cache("coins:" + key, 120, lambda: find_coins(q), "CoinGecko"),
                    pools=lambda: cache("pools:" + key, 60, lambda: find_pools(q), "DexScreener")))
    if d["coins"] is None and d["pools"] is None:
        raise ConnectionError("CoinGecko dan DexScreener nggak kebaca")
    try:
        perp = resolve(q)
    except Exception:
        perp = None
    return dict(kind="cari", ts=int(time.time()), query=q, perp=perp, **d)


def screen(code: str, arg: str = "") -> dict | None:
    """Satu pintu buat halaman, CLI, dan agent. None berarti kodenya nggak dikenal."""
    from . import flows, macro

    c = (code or "").upper()
    if c in flows.SCREENS:
        return flows.SCREENS[c]()
    if c in macro.SCREENS:
        return macro.SCREENS[c]()
    if c == "FUND":
        return dict(kind="fund", ts=int(time.time()), rows=funding())
    if c == "LIQ":
        return liq_board()
    if c == "OPT":
        s = (arg or "BTC").upper()
        return dict(options(s), kind="opt", ts=int(time.time()), coins=list(OPTION_COINS)) if s in OPTION_COINS else None
    if c == "CARI":
        return find(arg)
    s = resolve(code)
    tf = (arg or "1h").lower()
    return asset(s, tf) if s and tf in TF else None


def own_screen(db, code: str, arg: str = "") -> tuple[bool, dict | None]:
    """Layar yang butuh database lokal: (kodenya milik sini, isinya). Teksnya sudah ikut di kunci text."""
    from . import asym, lp_hodl, portfolio, simulate

    c = (code or "").upper()
    if c == "PORT":
        d, mod = portfolio.build(db), portfolio
    elif c == "SIM":
        d, mod = simulate.build(db, arg), simulate
    elif c == "LPH":
        d, mod = lp_hodl.build(db, arg), lp_hodl
    elif c == "ASIM":
        d, mod = asym.build(db), asym
    else:
        return False, None
    return True, dict(d, text=mod.as_text(d)) if d else None


def as_text(d: dict) -> str:
    """Versi teks buat ditempel ke agent atau dibaca di shell."""
    if d["kind"] in ("fed", "yld", "corr"):
        from . import macro

        return macro.as_text(d)
    if d["kind"] in ("flow", "rrg"):
        from . import flows

        return flows.as_text(d)
    pc = lambda v, k=1: "–" if v is None else f"{v:+.{k}f}%"  # noqa: E731
    when = datetime.fromtimestamp(d["ts"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    day = lambda ts: datetime.fromtimestamp(ts, timezone.utc).strftime("%d %b %Y")  # noqa: E731
    show = lambda r: usd(r["value"]) if r["kind"] == "usd" else f"{r['value']:.2f}" + (" sat/vB" if r["kind"] == "satvb" else "×")  # noqa: E731
    if d["kind"] == "asset":
        m, st, b, o = d["market"], d["stats"], d["book"] or {}, d["options"]
        L = [f"# {d['symbol']} {price(m['mark'])} ({pc(m['change_24h_pct'])} 24 jam), {when}", "",
             f"- Hyperliquid: OI {usd(m['oi_usd'])}, volume 24 jam {usd(m['volume_24h'])}, funding {pc(m['funding_apr_pct'])} setahun",
             f"- OKX: OI 24 jam {pc(st['oi_24h_pct'])}, 7 hari {pc(st['oi_7d_pct'])}, rasio long/short {st['ratio'] or '–'}, taker beli {'–' if st['taker_buy_pct'] is None else format(st['taker_buy_pct'], '.0f') + '%'}"]
        if b.get("spread_bps") is not None:
            L.append(f"- Order book: spread {b['spread_bps']:.2f} bps, selisih bid/ask {pc(b['imbalance_pct'], 0)} dalam ±{b['reach_pct']:.2f}%")
        if o:
            L.append(f"- Opsi {day(o['ts'])}: IV {o['iv'] or 0:.0f}%, put/call {o['pc'] or 0:.2f}, max pain {price(o['max_pain'])}")
        L += [f"- {r['label']}: {show(r)}" for r in d["fundamentals"] or []]
        return "\n".join(L + ["", "## Bacaan (aturan tetap, belum di-backtest)"] + [f"- {r['title']}. {r['text']}" for r in d["reads"]])
    if d["kind"] == "cari":
        L = [f"# Cari {d['query']}, {when}", "", "## Koin (CoinGecko)"]
        L += ["gagal dibaca"] if d["coins"] is None else [f"{r['symbol']} | {r['name']} | {price(r['price'])} | 24 jam {pc(r['change_24h_pct'])} | 7 hari {pc(r['change_7d_pct'])} | mcap {usd(r['mcap'])}" for r in d["coins"]] or ["nggak ketemu"]
        L += ["", "## Pool DEX, likuiditas terbesar dulu (DexScreener)"]
        L += ["gagal dibaca"] if d["pools"] is None else [f"{r['symbol']}/{r['quote']} | {r['chain']} {r['dex']} | {price(r['price'])} | 24 jam {pc(r['change_24h_pct'])} | likuiditas {usd(r['liquidity'])} | {r['address']}" for r in d["pools"]] or ["nggak ketemu"]
        return "\n".join(L)
    if d["kind"] == "fund":
        return "\n".join([f"# Funding setahun, {when}", "", "aset | Hyperliquid | Binance | Bybit | selisih | OI Hyperliquid"] +
                         [f"{r['symbol']} | {pc(r['hl'])} | {pc(r['binance'])} | {pc(r['bybit'])} | {'–' if r['spread'] is None else format(r['spread'], '.1f') + ' poin'} | {usd(r['oi_usd'])}" for r in d["rows"][:25]])
    if d["kind"] == "opt":
        return "\n".join([f"# Opsi {d['symbol']} (Deribit), {when}", "", f"OI {usd(d['oi_usd'])}, put/call OI {d['pc_oi'] or 0:.2f}, put/call volume {d['pc_volume'] or 0:.2f}", "",
                          "jatuh tempo | OI | put/call | max pain | IV | gerak 1σ"] +
                         [f"{day(e['ts'])} | {usd(e['oi_usd'])} | {'–' if e['pc'] is None else format(e['pc'], '.2f')} | {price(e['max_pain'])} | {e['iv'] or 0:.0f}% | ±{e['move_pct'] or 0:.1f}%" for e in d["expiries"]])
    return "\n".join([f"# Likuidasi OKX, {when}", "", "aset | long 1j | short 1j | long 24j | short 24j | cakupan"] +
                     [f"{c['symbol']} | {usd(c['windows']['1']['long'])} | {usd(c['windows']['1']['short'])} | {usd(c['windows']['24']['long'])} | {usd(c['windows']['24']['short'])} | {c['covered_h']} jam" for c in d["coins"]])


# ---------- Harness ----------
def check() -> list[dict]:
    """Tes langsung tiap sumber. Dipakai CLI `term check`, bagus dijalankan kalau ada panel kosong."""
    from . import asym, flows, macro

    tests = {
        "Asimetri, harga dan zona": lambda: all(asym.where(a, asym.quote(s), asym.rates()["as_of"]) for s, a in asym.rates()["assets"].items()),
        "Aliran stablecoin": lambda: len(flows.stables()) > 1000, "Aliran ETF BTC": lambda: time.time() / DAY - max(flows.btc_etf()).toordinal() + 719163 < 8,
        "Posisi CME dari CFTC": lambda: time.time() / DAY - max(flows.cftc()).toordinal() + 719163 < 21, "ETF sektor State Street": lambda: all(len(flows.nav(c)) > 700 for c, _ in flows.SECTORS + flows.WIDE),
        "RRG harga harian": lambda: all(flows.history(s) for _, s in flows.ASSETS),
        "Fed, rapat Polymarket": lambda: len(macro.fed()["meetings"]) > 0, "Fed, kontrak Fed Funds": lambda: len(macro.fed()["futures"] or []) > 3,
        "Fed, bunga efektif": lambda: 0 <= macro.fed()["effr"] < 15, "Yield Treasury": lambda: len(macro.yields()["curve"]) > 8,
        "Yield riil Treasury": lambda: macro.yields()["real10"] is not None, "Korelasi harian": lambda: not macro.corr()["missing"],
        "Hyperliquid harga": lambda: {"BTC", "HYPE"} <= perps().keys(), "Hyperliquid candle": lambda: len(candles("BTC", "1h")) > 100,
        "Hyperliquid order book": lambda: book("BTC")["spread_bps"] < 50, "Hyperliquid funding antar bursa": lambda: any(r["binance"] is not None for r in funding()),
        "Pencarian CoinGecko": lambda: any(r["symbol"] == "PEPE" for r in find_coins("pepe")), "Pencarian DexScreener": lambda: len(find_pools("bonk")) > 0,
        "OKX OI dan rasio": lambda: all(flow("BTC").values()), "OKX likuidasi": lambda: liquidations("HYPE")["count"] >= 0,
        **{f"Deribit opsi {s}": (lambda s=s: options(s)["oi_usd"] > 0) for s in ("BTC", "ETH", "SOL", "HYPE")},
        **{f"Fundamental {s}": (lambda s=s: bool(fundamentals(s))) for s in ("BTC", "HYPE", "SOL", "ETH")},
    }

    def one(item):
        name, fn = item
        t = time.time()
        try:
            ok, err = bool(fn()), ""
        except Exception as exc:
            ok, err = False, f"{type(exc).__name__}: {exc}"[:120]
        return dict(name=name, ok=ok, ms=round((time.time() - t) * 1000), error=err or ("" if ok else "datanya nggak masuk akal"))

    with ThreadPoolExecutor(8) as ex:
        return list(ex.map(one, tests.items()))
