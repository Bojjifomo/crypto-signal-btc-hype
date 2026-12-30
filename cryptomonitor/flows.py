"""FLOW dan RRG di tab Terminal. Stdlib-only, tanpa API key, jaringan dan cache lewat terminal.py.

FLOW : uang yang beneran pindah, bukan ditebak dari harga. Suplai stablecoin (DefiLlama), arus ETF BTC spot, posisi
       manajer aset di CME (CFTC), dan penerbitan unit ETF State Street buat sektor saham, emas, obligasi, dan kas.
RRG  : kekuatan relatif lawan patokan. Dua sumbunya skor z, jadi bisa dibedain mana tren dan mana gerak acak.

Dua layar ini juga ngetes dirinya sendiri: apakah sinyalnya pernah nebak return berikutnya. Hasilnya ditampilin apa adanya.
"""

from __future__ import annotations

import csv
import io
import math
import random
import re
import time
import zipfile
from bisect import bisect_right
from datetime import date, datetime, timedelta, timezone
from operator import mul
from statistics import fmean, pstdev, stdev

from . import terminal as t
from .macro import CHART, tanggal

SSGA = "https://www.ssga.com/library-content/products/fund-data/etfs/us/navhist-us-en-{}.xlsx"
STABLES = "https://stablecoins.llama.fi/stablecoincharts/all"
ETF_CSV = "https://firsthandbitcoin.com/data/api/series/etfFlow.csv"
COT = ("https://publicreporting.cftc.gov/resource/gpe5-46if.json?$select=report_date_as_yyyy_mm_dd,open_interest_all,"
       "asset_mgr_positions_long,asset_mgr_positions_short&$limit=700&$where=cftc_contract_market_code='133741'"
       "&$order=report_date_as_yyyy_mm_dd%20DESC")
SECTORS = [("xlk", "Teknologi"), ("xlf", "Keuangan"), ("xle", "Energi"), ("xlv", "Kesehatan"), ("xly", "Belanja sekunder"), ("xlp", "Kebutuhan pokok"),
           ("xli", "Industri"), ("xlu", "Utilitas"), ("xlb", "Bahan baku"), ("xlre", "Properti"), ("xlc", "Komunikasi")]
WIDE = [("spy", "Saham AS luas"), ("spem", "Negara berkembang"), ("gld", "Emas"), ("sptl", "Obligasi AS panjang"), ("jnk", "Obligasi berisiko"), ("bil", "T-bill (kas dolar)")]
ASSETS = [("BTC", "BTC-USD"), ("ETH", "ETH-USD"), ("SOL", "SOL-USD"), ("HYPE", "hl:HYPE"), ("NVDA", "NVDA"), ("NASDAQ", "QQQ"), ("EMAS", "GC=F"),
          ("MINYAK", "CL=F"), ("OBLIGASI", "TLT"), ("IHSG", "%5EJKSE")]
GBTC_START = 619_220  # BTC di GBTC waktu berubah jadi ETF, 11 Januari 2024. Buat perkiraan dana kelolaan.
D = timedelta
SHIFTS, LIMIT = 400, 0.05


# ---------- Tarik data ----------
def parse_nav(blob: bytes) -> dict[date, tuple[float, float]]:
    """Tabel harian State Street: tanggal -> (NAV, jumlah unit beredar)."""
    z = zipfile.ZipFile(io.BytesIO(blob))
    words = [re.sub("<[^>]+>", "", x) for x in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)]
    rows, head = [], None
    for row in re.findall(r"<row.*?</row>", z.read("xl/worksheets/sheet1.xml").decode(), re.S):
        c = {a: (words[int(v)] if 't="s"' in attr else v) for a, attr, v in re.findall(r'<c r="([A-Z]+)\d+"([^>]*)><v>(.*?)</v>', row)}
        if head is None:
            names = {v.strip().lower(): k for k, v in c.items()}
            if {"date", "nav", "shares outstanding"} <= names.keys():
                head = [names[k] for k in ("date", "nav", "shares outstanding")]
            continue
        try:
            day, nav, units = datetime.strptime(c[head[0]], "%d-%b-%Y").date(), float(c[head[1]]), float(c[head[2]])
        except (KeyError, ValueError):
            continue
        if nav > 0 and units > 0:
            rows.append((day, (nav, units)))
    if len(rows) < 100:
        raise ValueError("tabel NAV nggak kebaca")
    return dict(sorted(rows))


def nav(code: str) -> dict[date, tuple[float, float]]:
    return t.cache(f"nav:{code}", 6 * t.HOUR, lambda: parse_nav(t.raw(SSGA.format(code))), "State Street ETF")


def fund_flow(rows: dict[date, tuple[float, float]]) -> dict[date, tuple[float, float]]:
    """tanggal -> (uang masuk bersih, dana kelolaan). Unit baru dikali NAV hari itu."""
    out, days = {}, list(rows)
    for a, b in zip(days, days[1:]):
        (p0, u0), (p1, u1) = rows[a], rows[b]
        ratio, k = u1 / u0, 1.0
        # Pecah saham: unit berubah besar tapi nilainya tetap. Itu bukan uang masuk.
        if not 0.72 <= ratio <= 1.4 and abs(ratio * p1 / p0 - 1) < 0.12:
            k = p0 / p1
            k = float(round(k)) if k > 1 else 1 / round(1 / k)
        out[b] = ((u1 - u0 * k) * p1, p1 * u1)
    return out


def stables() -> dict[date, float]:
    def load():
        rows = {datetime.fromtimestamp(int(x["date"]), timezone.utc).date(): x["totalCirculatingUSD"]["peggedUSD"] for x in t.get(STABLES)}
        rows = {k: v for k, v in sorted(rows.items()) if v and k >= date(2018, 1, 1)}
        if len(rows) < 100:
            raise ValueError("riwayat stablecoin kosong")
        return rows

    return t.cache("flow:stable", 3 * t.HOUR, load, "DefiLlama stablecoin")


def btc_etf() -> dict[date, float]:
    def load():
        rows = {date.fromisoformat(r["day"]): v for r in csv.DictReader(io.StringIO(t.raw(ETF_CSV).decode())) if (v := t.num(r.get("etfFlow"))) is not None}
        if len(rows) < 60:
            raise ValueError("arus ETF kosong")
        return dict(sorted(rows.items()))

    return t.cache("flow:etf", 3 * t.HOUR, load, "ETF BTC spot")


def cftc() -> dict[date, float]:
    """Posisi bersih manajer aset di futures BTC CME, persen dari open interest, per Selasa."""

    def load():
        out = {}
        for r in t.get(COT):
            oi, long, short = (t.num(r.get(k)) for k in ("open_interest_all", "asset_mgr_positions_long", "asset_mgr_positions_short"))
            if oi and long is not None and short is not None:
                out[date.fromisoformat(r["report_date_as_yyyy_mm_dd"][:10])] = (long - short) / oi * 100
        if len(out) < 60:
            raise ValueError("laporan CFTC kosong")
        return dict(sorted(out.items()))

    return t.cache("flow:cot", 6 * t.HOUR, load, "CFTC")


def history(symbol: str, span: str = "2y") -> dict[date, float]:
    """Harga tutup harian yang sudah selesai. Awalan hl: berarti candle Hyperliquid."""
    if symbol.startswith("hl:"):
        now = time.time()
        return {datetime.fromtimestamp(c["time"], timezone.utc).date(): c["close"] for c in t.candles(symbol[3:], "1d") if c["time"] + t.DAY <= now}

    def load():
        r = t.get(f"{CHART}{symbol}?range={span}&interval=1d")["chart"]["result"][0]
        shift = r["meta"].get("gmtoffset") or 0
        day = lambda ts: datetime.fromtimestamp(ts + shift, timezone.utc).date()  # noqa: E731
        return {day(ts): c for ts, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c and day(ts) < day(time.time())}

    return t.cache(f"hist:{symbol}:{span}", 3 * t.HOUR, load, "Yahoo harian")


# ---------- Statistik ----------
def ranks(v: list[float]) -> list[float]:
    """Peringkat, nilai kembar dapat peringkat tengah."""
    order, out, i = sorted(range(len(v)), key=v.__getitem__), [0.0] * len(v), 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2
        i = j + 1
    return out


def unit(v: list[float]) -> list[float] | None:
    m = fmean(v)
    size = math.sqrt(sum((x - m) ** 2 for x in v))
    return [(x - m) / size for x in v] if size > 0 else None


def link(a: list[float], b: list[float], test: bool = True) -> dict | None:
    """Korelasi peringkat. Nilai p dari menggeser satu deret melingkar, supaya deret yang mulus nggak kelihatan pintar cuma karena mulus."""
    if len(a) < 200:
        return None
    x, y = unit(ranks(a)), unit(ranks(b))
    if not x or not y:
        return None
    rho, n, p = sum(map(mul, x, y)), len(x), None
    if test:
        rng, hit = random.Random(7), 0
        for _ in range(SHIFTS):
            k = rng.randrange(60, n - 60)
            hit += abs(sum(map(mul, x[k:] + x[:k], y))) >= abs(rho) - 1e-12
        p = (hit + 1) / (SHIFTS + 1)
    return dict(rho=rho, p=p, n=n)


def percentile(v: float, past: list[float]) -> float:
    return (sum(x < v for x in past) + sum(x == v for x in past) / 2) / len(past) * 100


def at_or_before(days: list[date], when: date, gap: int = 7) -> date | None:
    i = bisect_right(days, when) - 1
    return days[i] if i >= 0 and (when - days[i]).days <= gap else None


# ---------- FLOW: kripto ----------
def crypto_signals(stable: dict | None, etf: dict | None, cot: dict | None, btc: dict[date, float]) -> dict[str, dict]:
    """Tiap sinyal: deret persen, jeda sampai datanya terbit (hari), dan nilai dolarnya kalau ada."""
    out = {}
    if stable:
        s = {d: (v / stable[d - D(30)] - 1) * 100 for d, v in stable.items() if d - D(30) in stable}
        out["stable"] = dict(name="Suplai stablecoin", window="30 hari", lag=1, series=s, usd={d: stable[d] - stable[d - D(30)] for d in s},
                             week={d: (v / stable[d - D(7)] - 1) * 100 for d, v in stable.items() if d - D(7) in stable}, source="DefiLlama", unit="dari total suplai")
    if etf and btc:
        held, days, coins, value = GBTC_START, list(etf), {}, sorted(btc)
        for d in days:
            k = at_or_before(value, d)
            if k:
                held += etf[d] / btc[k]
                coins[d] = held * btc[k]
        total = lambda i, n: sum(etf[x] for x in days[i - n + 1:i + 1])  # noqa: E731
        rows = [(i, d) for i, d in enumerate(days) if i >= 20 and d in coins and days[i - 20] in coins]
        out["etf"] = dict(name="ETF BTC spot", window="20 hari bursa", lag=1, series={d: total(i, 20) / coins[days[i - 20]] * 100 for i, d in rows}, usd={d: total(i, 20) for i, d in rows},
                          week={d: total(i, 5) / coins[days[i - 5]] * 100 for i, d in rows}, source="penerbit ETF", unit="dari dana kelolaan (perkiraan)", aum=coins)
    if cot:
        days = list(cot)
        s = {b: cot[b] - cot[a] for a, b in zip(days, days[4:]) if (b - a).days <= 35}
        # Posisi hari Selasa baru terbit Jumat sore.
        out["cot"] = dict(name="Manajer aset di CME", window="4 minggu", lag=4, series=s, usd=None, week={b: cot[b] - cot[a] for a, b in zip(days, days[1:])}, source="CFTC", unit="poin dari open interest", level=cot)
    return out


def vote(value: float, rank: float) -> int:
    """Masuk atau keluar cuma kalau arahnya jelas dan ada di sepertiga paling ujung dari riwayatnya sendiri."""
    return 1 if value > 0 and rank >= 200 / 3 else -1 if value < 0 and rank <= 100 / 3 else 0


def votes(sig: dict) -> dict[date, tuple[int, float]]:
    """Suara per tanggal data, cuma pakai riwayat yang sudah ada waktu itu (dua tahun ke belakang)."""
    out, days, vals = {}, list(sig["series"]), list(sig["series"].values())
    for i, d in enumerate(days):
        j = bisect_right(days, d - D(730))
        past = vals[j:i + 1]
        if (d - days[j]).days >= 180 and len(past) >= 20:
            r = percentile(vals[i], past)
            out[d] = (vote(vals[i], r), r)
    return out


def combine(v: list[int]) -> int | None:
    """Minimal dua sumber sepakat dan nggak ada yang melawan."""
    if len(v) < 2:
        return None
    return 1 if v.count(1) >= 2 and -1 not in v else -1 if v.count(-1) >= 2 and 1 not in v else 0


def timeline(sigs: dict, first: date, last: date) -> dict[date, int]:
    """Kesimpulan gabungan tiap hari, pakai data yang sudah terbit di hari itu."""
    V = {k: votes(s) for k, s in sigs.items()}
    keys, out, d = {k: list(v) for k, v in V.items()}, {}, first
    while d <= last:
        now = [V[k][x][0] for k in V if (x := at_or_before(keys[k], d - D(sigs[k]["lag"]), 12))]
        c = combine(now)
        if c is not None:
            out[d] = c
        d += D(1)
    return out


def forward(series: dict[date, float], btc: dict[date, float], lag: int, h: int) -> tuple[list, list]:
    """Pasangan (sinyal, return BTC h hari sesudah sinyalnya terbit)."""
    rows = [(v, btc[a], btc[b]) for d, v in series.items() if (a := d + D(lag)) in btc and (b := a + D(h)) in btc]
    return [r[0] for r in rows], [math.log(r[2] / r[1]) for r in rows]


def backtest(sigs: dict, states: dict[date, int], btc: dict[date, float]) -> list[dict]:
    rows = [(s["name"], s["series"], s["lag"]) for s in sigs.values()] + [("Kesimpulan gabungan", {d: float(v) for d, v in states.items()}, 0)]
    out = []
    for name, series, lag in rows:
        same = [(v, math.log(btc[d] / btc[d - D(30)])) for d, v in series.items() if d in btc and d - D(30) in btc]
        out.append(dict(name=name, since=min(series).isoformat() if series else None, same=link([x for x, _ in same], [y for _, y in same], False),
                        d7=link(*forward(series, btc, lag, 7)), d30=link(*forward(series, btc, lag, 30))))
    tests = sum(r[k] is not None for r in out for k in ("d7", "d30"))
    for r in out:
        r["works"] = any(r[k] and r[k]["p"] < LIMIT / max(1, tests) and r[k]["rho"] > 0 for k in ("d7", "d30"))
    return out


def after(states: dict[date, int], btc: dict[date, float], h: int = 30) -> list[dict]:
    """Return BTC sesudah tiap status, dibanding semua hari."""
    rows = [(s, math.log(btc[d + D(h)] / btc[d])) for d, s in states.items() if d in btc and d + D(h) in btc]
    out = []
    for label, keep in (("Masuk", 1), ("Campur", 0), ("Keluar", -1), ("Semua hari", None)):
        v = [r for s, r in rows if keep is None or s == keep]
        if v:
            out.append(dict(label=label, days=len(v), mean=(math.exp(fmean(v)) - 1) * 100, up=sum(x > 0 for x in v) / len(v) * 100))
    return out


# ---------- FLOW: di luar kripto ----------
def fund_row(code: str, name: str, kind: str, rows: dict) -> dict:
    f = fund_flow(rows)
    days = list(f)[-(756 + 20):]
    moved, size = [f[d][0] for d in days], [f[d][1] for d in days]
    pct = lambda i, n: sum(moved[i - n + 1:i + 1]) / size[i - n] * 100  # noqa: E731
    line = [pct(i, 20) for i in range(20, len(days))]
    return dict(code=code.upper(), name=name, kind=kind, date=days[-1].isoformat(), usd20=sum(moved[-20:]), usd5=sum(moved[-5:]), pct20=line[-1], pct5=pct(len(days) - 1, 5),
                rank=percentile(line[-1], line), aum=size[-1])


def sector_test(navs: dict[str, dict], step: int = 20) -> dict | None:
    """Tiap 20 hari bursa: apakah sektor yang paling banyak kemasukan uang menang di 20 hari berikutnya?"""
    base = list(navs.get("spy") or {})
    flows_ = {c: fund_flow(navs[c]) for c, _ in SECTORS if c in navs}
    same, ahead = [], []
    for i in range(step + 1, len(base) - step, step):
        a, b, c = base[i - step], base[i], base[i + step]
        rows = []
        for k, f in flows_.items():
            n = navs[k]
            if a in f and b in n and c in n:
                rows.append((sum(f[x][0] for x in base[i - step + 1:i + 1] if x in f) / f[a][1], n[b][0] / n[a][0], n[c][0] / n[b][0]))
        if len(rows) >= 8:
            x, y, z = (unit(ranks([r[j] for r in rows])) for j in range(3))
            if x and y and z:
                same.append(sum(map(mul, x, y)))
                ahead.append(sum(map(mul, x, z)))
    if len(ahead) < 30:
        return None
    score = lambda v: dict(rho=fmean(v), t=fmean(v) / (stdev(v) / math.sqrt(len(v))))  # noqa: E731
    return dict(periods=len(ahead), since=base[0].year, same=score(same), ahead=score(ahead))


def flow() -> dict:
    now = time.time()
    funds = SECTORS + WIDE
    d = t.panels(dict(stable=stables, etf=btc_etf, cot=cftc, btc=lambda: history("BTC-USD", "10y"), **{c: (lambda c=c: nav(c)) for c, _ in funds}))
    navs = {c: d[c] for c, _ in funds if d[c]}
    btc = d["btc"] or {}
    sigs = crypto_signals(d["stable"], d["etf"], d["cot"], btc)
    if not sigs and not navs:
        raise ConnectionError("semua sumber aliran dana gagal")
    today = datetime.fromtimestamp(now, timezone.utc).date()

    def heavy():
        first = min((min(s["series"]) for s in sigs.values()), default=today)
        states = timeline(sigs, max(first, date(2018, 6, 1)), today)
        return dict(states=states, tests=backtest(sigs, states, btc) if btc else [], after=after(states, btc), sector=sector_test(navs))

    # Kuncinya ikut tanggal data, jadi dihitung ulang cuma kalau ada data baru.
    stamp = ",".join(f"{k}{max(s['series'])}" for k, s in sigs.items()) + f"|{today}|{len(navs)}|{max(btc, default='')}"
    h = t.cache("flow:tests:" + stamp, 12 * t.HOUR, heavy)
    crypto = []
    for k, s in sigs.items():
        last, v = max(s["series"]), votes(s)
        crypto.append(dict(key=k, name=s["name"], window=s["window"], source=s["source"], unit=s["unit"], date=last.isoformat(), age=(today - last).days, value=s["series"][last],
                           week=s["week"].get(last), usd=s["usd"][last] if s["usd"] else None, rank=v[last][1] if last in v else None, vote=v[last][0] if last in v else 0,
                           level=s["level"][last] if "level" in s else None))
    rows = [fund_row(c, n, "sektor" if (c, n) in SECTORS else "lain", navs[c]) for c, n in funds if c in navs]
    if "etf" in sigs:
        e = next(c for c in crypto if c["key"] == "etf")
        tail = list(d["etf"])[-5:]
        rows.append(dict(code="BTC", name="ETF BTC spot", kind="kripto", date=e["date"], usd20=e["usd"], usd5=sum(d["etf"][x] for x in tail), pct20=e["value"], pct5=e["week"], rank=e["rank"], aum=sigs["etf"]["aum"][max(sigs["etf"]["aum"])]))
    states = h["states"]
    state = states.get(today)
    since = today
    while states.get(since - D(1)) == state and state is not None:
        since -= D(1)
    last = {k: max((x for x, v in states.items() if v == s), default=None) for k, s in (("in", 1), ("out", -1))}
    year = [x for x in sorted(btc) if x >= today - D(730)]
    out = dict(
        kind="flow", ts=int(now), state=state, since=since.isoformat() if state is not None else None, crypto=crypto, last_in=last["in"].isoformat() if last["in"] else None, last_out=last["out"].isoformat() if last["out"] else None, funds=sorted(rows, key=lambda r: -r["pct20"]),
        chart=[dict(d=x.isoformat(), px=btc[x], s=states.get(x)) for x in year], tests=h["tests"], after=h["after"], sector_test=h["sector"],
        etf_days=[dict(d=k.isoformat(), v=v) for k, v in list((d["etf"] or {}).items())[-60:]],
        stable_days=[dict(d=k.isoformat(), v=v) for k, v in list(sigs["stable"]["usd"].items())[-365:]] if "stable" in sigs else [],
        missing=[n for k, n in (("stable", "suplai stablecoin"), ("etf", "ETF BTC"), ("cot", "CFTC")) if k not in sigs] + [n for c, n in funds if c not in navs],
    )
    return dict(out, reads=flow_reads(out))


STATE = {1: "Duit lagi masuk ke kripto", -1: "Duit lagi keluar dari kripto", 0: "Arah duit ke kripto belum jelas"}


def flow_reads(d: dict) -> list[dict]:
    out = []
    add = lambda title, text, tone="neutral": out.append(dict(title=title, text=text, tone=tone))  # noqa: E731
    say = {1: "masuk", -1: "keluar", 0: "biasa aja"}
    each = ", ".join(f"{c['name']} {say[c['vote']]}" for c in d["crypto"])
    if d["state"] is None:
        add("Kesimpulan kripto belum bisa dibuat", f"Butuh minimal dua sumber. Yang kebaca: {each or 'nggak ada'}.", "amber")
    else:
        add(STATE[d["state"]], f"{each}. Statusnya begini sejak {tanggal(date.fromisoformat(d['since']))}. " + ("Butuh minimal dua sumber sepakat dan nggak ada yang melawan." if d["state"] == 0 else "Minimal dua sumber sepakat dan nggak ada yang melawan."),
            {1: "green", -1: "red", 0: "neutral"}[d["state"]])
        if d["state"] != 1 and d["last_in"]:
            x = date.fromisoformat(d["last_in"])
            add(f"Terakhir duit jelas masuk ke kripto: {tanggal(x)} {x.year}", "Tanggal ini berubah sendiri begitu dua sumber sepakat masuk lagi. Riwayatnya ada di grafik.")
    clear = [r for r in d["funds"] if r["kind"] != "kripto"]
    many = lambda rows: ", ".join(f"{r['name']} {r['pct20']:+.1f}%" for r in rows)  # noqa: E731
    into, out_of = [r for r in clear if vote(r["pct20"], r["rank"]) > 0][:3], [r for r in reversed(clear) if vote(r["pct20"], r["rank"]) < 0][:3]
    if into:
        add("Di luar kripto, paling deras masuk ke " + into[0]["name"], f"{many(into)} dari dana kelolaan dalam 20 hari bursa. Buat ukuran mereka sendiri ini termasuk banyak.", "green")
    if out_of:
        add("Paling banyak ditinggalin: " + out_of[0]["name"], f"{many(out_of)} dalam 20 hari bursa.", "red")
    if clear and not into and not out_of:
        add("Di luar kripto nggak ada yang menonjol", "Semua sektor masih di kisaran normalnya dalam 20 hari terakhir.")
    if d["tests"]:
        good = [r["name"] for r in d["tests"] if r["works"]]
        add("Ini keadaan sekarang, bukan ramalan" if not good else "Yang pernah kebukti: " + ", ".join(good),
            "Waktu dites ke belakang, nggak ada sinyal di sini yang terbukti bisa nebak return BTC berikutnya. Uang dan harga biasanya gerak barengan." if not good else "Hasil di masa lalu tetap bisa hilang. Lihat angkanya di kartu uji.", "amber")
    return out


# ---------- RRG ----------
SPAN, LAG, TRAIL, STEP, NOISE = 14, 4, 8, 5, 2.0
W_RATIO = [(SPAN - 1 - j) / SPAN for j in range(SPAN)]
W_MOM = [(W_RATIO[j] if j < SPAN else 0) - (W_RATIO[j - LAG] if j >= LAG else 0) for j in range(SPAN + LAG)]
N_RATIO, N_MOM = (math.sqrt(sum(x * x for x in w)) for w in (W_RATIO, W_MOM))


def rotate(steps: list[float], i: int) -> tuple[float, float] | None:
    """Skor kekuatan dan momentum di langkah ke-i.

    Kekuatan = harga relatif dibanding rata-rata 14 minggunya. Momentum = perubahan kekuatan itu dalam 4 minggu.
    Dua-duanya dibagi simpangan yang wajar kalau gerakannya acak, jadi 0 berarti biasa dan 2 berarti jarang terjadi kebetulan.
    """
    past = steps[max(0, i - 51):i + 1]
    if len(past) < 26 or not (sd := pstdev(past)):
        return None
    x = sum(w * steps[i - j] for j, w in enumerate(W_RATIO)) / N_RATIO / sd
    y = sum(w * steps[i - j] for j, w in enumerate(W_MOM)) / N_MOM / sd
    return x, y


def quadrant(x: float, y: float) -> str:
    return ("leading" if y > 0 else "weakening") if x > 0 else ("improving" if y > 0 else "lagging")


def relative(price: dict[date, float], base: dict[date, float] | None, grid: list[date]) -> tuple[list[date], list[float]]:
    """Return log mingguan aset dikurangi patokan, di tanggal yang sama."""
    a, b = sorted(price), sorted(base) if base is not None else None
    pts = []
    for g in grid:
        k, m = at_or_before(a, g), at_or_before(b, g) if b is not None else g
        if k and m:
            pts.append((g, math.log(price[k] / (base[m] if base is not None else 1))))
        else:
            pts = []  # Data bolong: mulai lagi dari sini supaya langkahnya tetap mingguan.
    return [g for g, _ in pts[1:]], [y[1] - x[1] for x, y in zip(pts, pts[1:])]


def rrg_group(prices: dict[str, dict], base: dict | None, skip: str = "") -> list[dict]:
    cal = sorted(prices.get("SPY") or next(iter(prices.values())))
    grid = cal[::-1][::STEP][:110][::-1]
    out = []
    for name, p in prices.items():
        if name in ("SPY", skip) and (name == skip or base is not None):
            continue
        days, steps = relative(p, base, grid)
        pts = [dict(d=days[i].isoformat(), x=v[0], y=v[1]) for i in range(max(0, len(steps) - TRAIL), len(steps)) if i >= SPAN + LAG and (v := rotate(steps, i))]
        if pts:
            z = pts[-1]
            out.append(dict(name=name, trail=pts, x=z["x"], y=z["y"], q=quadrant(z["x"], z["y"]), clear=math.hypot(z["x"], z["y"]) >= NOISE, m1=(math.exp(sum(steps[-4:])) - 1) * 100, m3=(math.exp(sum(steps[-13:])) - 1) * 100))
    return sorted(out, key=lambda r: -r["x"])


def rrg_test(navs: dict[str, dict]) -> dict | None:
    """Sektor saham sejak awal datanya: return relatif lawan SPY 4 minggu sesudah tiap kuadran."""
    spy = {k: v[0] for k, v in (navs.get("spy") or {}).items()}
    if len(spy) < 1500:
        return None
    grid, got = list(spy)[::-1][::STEP][::-1], {}
    for c, _ in SECTORS:
        if c not in navs:
            continue
        days, steps = relative({k: v[0] for k, v in navs[c].items()}, spy, grid)
        for i in range(52, len(steps) - 4):
            if v := rotate(steps, i):
                got.setdefault(days[i], []).append((quadrant(*v), sum(steps[i + 1:i + 5]), math.hypot(*v) >= NOISE))
    if len(got) < 200:
        return None
    every = [r for rows in got.values() for _, r, _ in rows]
    base, out = fmean(every), []
    for q in ("leading", "weakening", "lagging", "improving"):
        # Satu angka per tanggal, tanggalnya berjarak 4 minggu: sektor di hari yang sama dan jendela yang tumpang tindih bukan bukti terpisah.
        weeks = [fmean(x) for k in sorted(got) if (x := [r for a, r, clear in got[k] if a == q and clear])]
        if len(weeks) < 60:
            continue
        ts = [fmean(v) / (stdev(v) / math.sqrt(len(v))) for i in range(4) if (v := [x - base for x in weeks[i::4]])]
        rows = [r for x in got.values() for a, r, clear in x if a == q and clear]
        out.append(dict(q=q, n=len(rows), mean=(fmean(rows) - base) * 100, win=sum(r > 0 for r in rows) / len(rows) * 100, t=sorted(ts)[1] / 2 + sorted(ts)[2] / 2))
    return dict(since=min(got).year, base=base * 100, win=sum(r > 0 for r in every) / len(every) * 100, rows=out)


BASES = {"SPY": "S&P 500", "BTC": "BTC", "USD": "Kas dolar"}


def rrg() -> dict:
    d = t.panels(dict(SPY=lambda: history("SPY"), IDR=lambda: history("IDR=X"), navs=lambda: t.panels({c: (lambda c=c: nav(c)) for c, _ in SECTORS + [("spy", "")]}),
                      **{k: (lambda s=s: history(s)) for k, s in ASSETS}))
    if not d["SPY"]:
        raise ConnectionError("patokan S&P 500 gagal")
    if d["IHSG"] and d["IDR"]:
        fx = sorted(d["IDR"])
        # Dolar semua, supaya rupiah yang melemah ikut kehitung.
        d["IHSG"] = {k: v / d["IDR"][m] for k, v in d["IHSG"].items() if (m := at_or_before(fx, k))}
    else:
        d["IHSG"] = None
    assets = {"SPY": d["SPY"], **{k: d[k] for k, _ in ASSETS if d[k]}}
    navs = {k: v for k, v in (d["navs"] or {}).items() if v}
    names = dict(SECTORS)
    cut = max(d["SPY"]) - D(800)
    sectors = {names[c]: {k: v[0] for k, v in navs[c].items() if k >= cut} for c in names if c in navs}
    if d["BTC"] and sectors:
        sectors["BTC"] = d["BTC"]
    pick = {"SPY": d["SPY"], "BTC": d["BTC"], "USD": None}
    groups = {}
    for g, prices in (("aset", assets), ("sektor", {"SPY": d["SPY"], **sectors} if sectors else {})):
        groups[g] = {b: rrg_group(prices, pick[b], b) for b in BASES if prices and (b == "USD" or pick[b])}
    test = t.cache(f"rrg:test:{max(navs['spy'], default='')}:{len(navs)}", 12 * t.HOUR, lambda: rrg_test(navs)) if navs.get("spy") else None
    out = dict(kind="rrg", ts=int(time.time()), date=max(d["SPY"]).isoformat(), groups=groups, bases=BASES, noise=NOISE, test=test,
               missing=[k for k, _ in ASSETS if not d[k]] + [n for c, n in SECTORS if c not in navs])
    return dict(out, reads=rrg_reads(out))


def rrg_reads(d: dict) -> list[dict]:
    out = []
    add = lambda title, text, tone="neutral": out.append(dict(title=title, text=text, tone=tone))  # noqa: E731
    listed = lambda rows: ", ".join(r["name"] for r in rows)  # noqa: E731
    for g, what in (("aset", "aset lo"), ("sektor", "sektor saham")):
        rows = [r for r in d["groups"].get(g, {}).get("SPY", []) if g == "aset" or r["name"] != "BTC"]
        if not rows:
            continue
        by = {q: [r for r in rows if r["clear"] and r["q"] == q] for q in ("leading", "weakening", "lagging", "improving")}
        parts = [f"{lab}: {listed(by[q])}" for q, lab in (("leading", "Kuat dan makin kuat"), ("weakening", "Kuat tapi mulai kendor"), ("improving", "Lemah tapi mulai pulih"), ("lagging", "Lemah dan makin lemah")) if by[q]]
        vague = [r for r in rows if not r["clear"]]
        if parts:
            add(f"Lawan S&P 500, {what}", ". ".join(parts) + "." + (f" Belum jelas: {listed(vague)}." if vague else ""))
        else:
            add(f"Belum ada rotasi yang jelas di {what}", "Semua masih di dalam lingkaran, jadi geraknya belum bisa dibedain dari kebetulan.")
    if x := d["test"]:
        strong = [r for r in x["rows"] if abs(r["t"]) >= 2.5]
        add("RRG nggak terbukti bisa nebak" if not strong else "Ada kuadran yang pernah beda dari rata-rata",
            f"Dites di 11 sektor saham sejak {x['since']}: sesudah masuk kuadran mana pun, return relatif 4 minggu berikutnya " + ("hampir sama dengan rata-rata." if not strong else "nggak selalu sama. Lihat kartu uji.") + " Pakai buat lihat siapa yang lagi kuat, bukan buat sinyal beli.", "amber")
    return out


# ---------- Teks ----------
def as_text(d: dict) -> str:
    when = datetime.fromtimestamp(d["ts"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    num = lambda v, f="+.2f": "–" if v is None else format(v, f)  # noqa: E731
    if d["kind"] == "rrg":
        L = [f"# RRG lawan S&P 500, data sampai {d['date']}", "", "Kekuatan dan momentum dalam skor z. Jarak di bawah 2 dari titik tengah belum bisa dibedain dari gerak acak."]
        for g, by in d["groups"].items():
            L += ["", f"## {g}", "nama | kuadran | kekuatan | momentum | jelas | 4 minggu | 13 minggu"]
            L += [f"{r['name']} | {r['q']} | {r['x']:+.2f} | {r['y']:+.2f} | {'ya' if r['clear'] else 'belum'} | {r['m1']:+.1f}% | {r['m3']:+.1f}%" for r in by.get("SPY", [])]
        if d["test"]:
            L += ["", f"## Uji sejak {d['test']['since']} (11 sektor, selisih return 4 minggu berikutnya dari rata-rata)"] + [f"{r['q']}: {r['mean']:+.2f}%, t {r['t']:+.1f}, n {r['n']}" for r in d["test"]["rows"]]
    else:
        money = lambda v: "–" if v is None else ("-" if v < 0 else "+") + t.usd(abs(v))  # noqa: E731
        L = [f"# Aliran dana, {when}", "", STATE.get(d["state"], "Kesimpulan kripto belum bisa dibuat") + (f" (sejak {d['since']})" if d["since"] else ""), "", "sumber | jendela | perubahan | dolar | peringkat 2 tahun | data per"]
        L += [f"{c['name']} | {c['window']} | {c['value']:+.2f}% | {money(c['usd'])} | {num(c['rank'], '.0f')} | {c['date']}" for c in d["crypto"]]
        L += ["", "## Semua tempat, uang masuk bersih 20 hari bursa", "nama | % dana kelolaan | dolar | 5 hari | peringkat"]
        L += [f"{r['name']} ({r['code']}) | {r['pct20']:+.2f}% | {money(r['usd20'])} | {num(r['pct5'])}% | {num(r['rank'], '.0f')}" for r in d["funds"]]
        if d["tests"]:
            L += ["", "## Uji: korelasi peringkat dengan return BTC", "sinyal | barengan 30 hari | 7 hari ke depan (p) | 30 hari ke depan (p)"]
            show = lambda x: "–" if not x else f"{x['rho']:+.2f}" + (f" ({x['p']:.3f})" if x["p"] is not None else "")  # noqa: E731
            L += [f"{r['name']} | {show(r['same'])} | {show(r['d7'])} | {show(r['d30'])}" for r in d["tests"]]
    if d["missing"]:
        L += ["", "Nggak kebaca: " + ", ".join(d["missing"])]
    if d["reads"]:
        L += ["", "## Bacaan"] + [f"- {r['title']}. {r['text']}" for r in d["reads"]]
    return "\n".join(L)


SCREENS = {"FLOW": flow, "RRG": rrg}
