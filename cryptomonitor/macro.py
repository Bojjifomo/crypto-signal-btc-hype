"""FED, YLD, dan CORR di tab Terminal. Stdlib-only, tanpa API key, jaringan dan cache lewat terminal.py.

FED  : peluang keputusan per rapat (Polymarket) dicek silang dengan kontrak Fed Funds (CBOT lewat Yahoo).
YLD  : kurva resmi US Treasury, nominal dan riil.
CORR : korelasi return harian kripto, saham, emas, dolar, dan yield.
"""

from __future__ import annotations

import csv
import io
import json
import math
import time
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import terminal as t

NY = ZoneInfo("America/New_York")
POLY_FED = "https://gamma-api.polymarket.com/events?series_slug=fomc&closed=false&limit=20"
EFFR = "https://markets.newyorkfed.org/api/rates/unsecured/effr/last/1.json"
CHART = "https://query1.finance.yahoo.com/v8/finance/chart/"
TREASURY = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
            "{y}/all?type=daily_treasury_{kind}_curve&field_tdr_date_value={y}&page&_format=csv")
MOVES = {"50+ bps decrease": -50, "25 bps decrease": -25, "No change": 0, "25 bps increase": 25, "50+ bps increase": 50}
MONTHS = "FGHJKMNQUVXZ"
TENORS = [("1 Mo", "1B"), ("3 Mo", "3B"), ("6 Mo", "6B"), ("1 Yr", "1T"), ("2 Yr", "2T"), ("3 Yr", "3T"), ("5 Yr", "5T"),
          ("7 Yr", "7T"), ("10 Yr", "10T"), ("20 Yr", "20T"), ("30 Yr", "30T")]
# (kode, simbol, sumber). Yield dihitung dari selisih poin, sisanya dari persen.
CORR = [("BTC", "BTC", "hl"), ("ETH", "ETH", "hl"), ("SOL", "SOL", "hl"), ("HYPE", "HYPE", "hl"), ("NASDAQ", "%5ENDX", "y"), ("NVDA", "NVDA", "y"),
        ("EMAS", "GC=F", "y"), ("DOLAR", "DX-Y.NYB", "y"), ("US10Y", "%5ETNX", "y"), ("IHSG", "%5EJKSE", "y")]
BULAN = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()


def tanggal(d: date) -> str:
    return f"{d.day} {BULAN[d.month - 1]}"


# ---------- FED ----------
def meetings(events: list, now: float) -> list[dict]:
    out = []
    for e in events:
        try:
            # endDate Polymarket ada di malam hari rapat waktu New York. Keputusannya keluar jam 14.00 di sana.
            day = datetime.fromisoformat(e["endDate"].replace("Z", "+00:00")).astimezone(NY).date()
            ts = datetime(day.year, day.month, day.day, 14, tzinfo=NY).timestamp()
            probs, shift = {}, {}
            for m in e["markets"]:
                bps = MOVES.get(m.get("groupItemTitle"))
                if bps is not None:
                    probs[bps] = float(json.loads(m["outcomePrices"])[0])
                    shift[bps] = t.num(m.get("oneWeekPriceChange"))
        except (KeyError, ValueError, TypeError, IndexError):
            continue
        total = sum(probs.values())
        # Kalau jumlahnya jauh dari 100%, ada pilihan yang hilang atau pasarnya sudah nggak wajar.
        if len(probs) != len(MOVES) or not 0.9 <= total <= 1.15 or ts < now:
            continue
        p = {k: v / total * 100 for k, v in probs.items()}
        best = max(p, key=p.get)
        out.append(dict(
            ts=int(ts), date=day.isoformat(), cut=p[-50] + p[-25], hold=p[0], hike=p[25] + p[50], best=best, best_pct=p[best],
            change_1w=shift[best] * 100 if shift[best] is not None else None, expected_bps=sum(k * v / 100 for k, v in p.items()), volume=t.num(e.get("volume")),
        ))
    return sorted(out, key=lambda m: m["ts"])


def futures(now: float, count: int = 9) -> list[dict]:
    """Suku bunga rata-rata sebulan yang dipasang pasar: 100 dikurangi harga kontrak."""
    first = datetime.fromtimestamp(now, timezone.utc)
    jobs = {}
    for i in range(count):
        y, m = divmod(first.year * 12 + first.month - 1 + i, 12)
        jobs[(y, m + 1)] = lambda y=y, m=m: t.get(f"{CHART}ZQ{MONTHS[m]}{y % 100:02d}.CBT?range=5d&interval=1d")["chart"]["result"][0]["meta"]
    out = []
    for (y, m), meta in t.panels(jobs).items():
        px, at = t.num((meta or {}).get("regularMarketPrice")), t.num((meta or {}).get("regularMarketTime")) or 0
        if px and 80 < px < 101 and now - at < 10 * t.DAY:
            out.append(dict(month=f"{y}-{m:02d}", label=f"{BULAN[m - 1]} {y % 100:02d}", rate=100 - px, as_of=int(at)))
    if not out:
        raise ConnectionError("kontrak Fed Funds kosong")
    return out


def fed() -> dict:
    now = time.time()
    d = t.panels(dict(
        events=lambda: t.cache("fomc", 300, lambda: t.get(POLY_FED), "Polymarket"),
        effr=lambda: t.cache("effr", 3600, lambda: t.get(EFFR)["refRates"][0], "NY Fed"),
        futures=lambda: t.cache("zq", 900, lambda: futures(now), "Fed Funds (Yahoo)"),
    ))
    rows, e = meetings(d["events"] or [], now), d["effr"] or {}
    rate, low, high = t.num(e.get("percentRate")), t.num(e.get("targetRateFrom")), t.num(e.get("targetRateTo"))
    if not rows and rate is None and not d["futures"]:
        raise ConnectionError("semua sumber Fed gagal")
    ahead, by_month = 0.0, {f["month"]: f["rate"] for f in d["futures"] or []}
    for m in rows:
        ahead += m["expected_bps"]
        m["path"] = rate + ahead / 100 if rate is not None else None
        y, mo = map(int, m["date"].split("-")[:2])
        # Rapat ada di tengah atau akhir bulan, jadi bulan berikutnya yang paling bersih nunjukin bunga sesudah rapat.
        m["futures"] = by_month.get(f"{y + mo // 12}-{mo % 12 + 1:02d}")
    out = dict(kind="fed", ts=int(now), effr=rate, low=low, high=high, effr_date=e.get("effectiveDate"), meetings=rows, futures=d["futures"])
    return dict(out, reads=fed_reads(out, now))


def say(bps: int) -> str:
    return "ditahan" if not bps else f"{'naik' if bps > 0 else 'turun'} {abs(bps)}{'+' if abs(bps) == 50 else ''} bps"


def fed_reads(d: dict, now: float) -> list[dict]:
    out = []
    add = lambda title, text, tone="neutral": out.append(dict(title=title, text=text, tone=tone))  # noqa: E731
    if not d["meetings"]:
        return out
    m = d["meetings"][0]
    when, days = tanggal(date.fromisoformat(m["date"])), (m["ts"] - now) / t.DAY
    move = f" Berubah {m['change_1w']:+.0f} poin dalam seminggu." if m["change_1w"] is not None and abs(m["change_1w"]) >= 5 else ""
    if m["best_pct"] >= 80:
        add(f"{when}: {'hampir pasti' if m['best_pct'] >= 95 else 'kemungkinan besar'} {say(m['best'])}", f"Peluangnya {m['best_pct']:.0f}%, jadi mestinya sebagian besar sudah masuk harga. Yang bisa bikin gerak besar justru kalau hasilnya beda, atau nada pernyataannya berubah.{move}")
    else:
        add(f"{when}: pasar belum yakin", f"Paling mungkin {say(m['best'])}, tapi baru {m['best_pct']:.0f}%. Makin nggak pasti, makin besar potensi gerak waktu diumumin.{move}", "amber")
    if days <= 3:
        add("Keputusan Fed tinggal " + (f"{days * 24:.0f} jam" if days < 2 else f"{days:.0f} hari"), "Range LP yang sempit rawan ketembus di sekitar pengumuman. Lebarin atau tunggu sampai lewat.", "red" if days < 1 else "amber")
    last = [x for x in d["meetings"] if x["path"] is not None]
    if last and d["effr"] is not None:
        gap = (last[-1]["path"] - d["effr"]) * 100
        to = tanggal(date.fromisoformat(last[-1]["date"]))
        if gap >= 15:
            add(f"Arahnya naik sekitar {gap:.0f} bps sampai {to}", "Bunga yang naik biasanya jadi beban buat kripto dan saham teknologi, dan bikin kas dolar lebih menarik.", "red")
        elif gap <= -15:
            add(f"Arahnya turun sekitar {-gap:.0f} bps sampai {to}", "Bunga yang turun biasanya ngebantu aset berisiko, kecuali turunnya karena ekonomi memburuk.", "green")
        else:
            add(f"Bunga diperkirakan nyaris tetap sampai {to}", f"Total perubahan yang dipasang cuma {gap:+.0f} bps.")
    both = [x for x in d["meetings"] if x["path"] is not None and x["futures"] is not None]
    far = max(both, key=lambda x: abs(x["path"] - x["futures"]), default=None)
    if far and abs(far["path"] - far["futures"]) >= 0.15:
        add("Dua pasar nggak sepakat", f"Setelah rapat {tanggal(date.fromisoformat(far['date']))}, Polymarket mengarah ke {far['path']:.2f}% dan kontrak Fed Funds {far['futures']:.2f}%. Kontrak Fed Funds jauh lebih likuid, jadi lebih bisa dipegang.", "amber")
    return out


# ---------- YLD ----------
def parse_curve(text: str) -> dict[str, dict[str, float]]:
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        try:
            day = datetime.strptime(r["Date"], "%m/%d/%Y").date().isoformat()
        except (KeyError, ValueError, TypeError):
            continue
        out[day] = {k.strip().title(): v for k, raw in r.items() if k and k != "Date" and (v := t.num(raw)) is not None}
    return out


def treasury(kind: str) -> dict[str, dict[str, float]]:
    def load():
        year = datetime.now(timezone.utc).year
        # Setahun ke belakang butuh dua file, dan file tahun baru masih kosong di awal Januari.
        parts = t.panels({y: (lambda y=y: parse_curve(t.raw(TREASURY.format(y=y, kind=kind)).decode("utf-8-sig"))) for y in (year - 1, year)})
        rows = {k: v for p in parts.values() if p for k, v in p.items()}
        if not rows or (parts[year] is None and datetime.now(timezone.utc).month > 1):
            raise ConnectionError("kurva kosong")
        return rows

    return t.cache(f"tsy:{kind}", 3600, load, "US Treasury")


def before(rows: dict, day: date) -> dict | None:
    """Baris terakhir pada atau sebelum tanggal itu, maksimal mundur 10 hari."""
    found = [k for k in rows if (day - timedelta(days=10)).isoformat() <= k <= day.isoformat()]
    return rows[max(found)] if found else None


def yields() -> dict:
    d = t.panels(dict(nominal=lambda: treasury("yield"), real=lambda: treasury("real_yield")))
    if not d["nominal"]:
        raise ConnectionError("kurva Treasury gagal")
    rows, real = d["nominal"], d["real"] or {}
    last = max(rows)
    today = date.fromisoformat(last)
    past = {k: before(rows, today - timedelta(days=n)) for k, n in (("d1", 1), ("w1", 7), ("m1", 30), ("y1", 365))}
    curve = [dict(key=k, label=lab, now=rows[last].get(k), **{p: (r or {}).get(k) for p, r in past.items()}) for k, lab in TENORS if rows[last].get(k) is not None]
    series = [dict(ts=int(datetime.fromisoformat(k).replace(hour=20, tzinfo=timezone.utc).timestamp()), y2=r.get("2 Yr"), y10=r.get("10 Yr"), y30=r.get("30 Yr"),
                   real10=(real.get(k) or {}).get("10 Yr")) for k, r in sorted(rows.items()) if r.get("2 Yr") and r.get("10 Yr")][-250:]

    def spread(a, b, row):
        return (row[a] - row[b]) * 100 if row and a in row and b in row else None

    r_last = max((k for k in real if k <= last), default=None)
    r_now, r_past = (real.get(r_last) or {}).get("10 Yr"), before(real, today - timedelta(days=30)) or {}
    out = dict(
        kind="yld", ts=int(time.time()), date=last, curve=curve, series=series,
        s2s10=spread("10 Yr", "2 Yr", rows[last]), s2s10_m1=spread("10 Yr", "2 Yr", past["m1"]), s3m10=spread("10 Yr", "3 Mo", rows[last]),
        real10=r_now, real10_m1=r_past.get("10 Yr"), breakeven=rows[last]["10 Yr"] - r_now if r_now is not None and rows[last].get("10 Yr") else None,
    )
    return dict(out, reads=yield_reads(out))


def yield_reads(d: dict) -> list[dict]:
    out = []
    add = lambda title, text, tone="neutral": out.append(dict(title=title, text=text, tone=tone))  # noqa: E731
    by = {c["key"]: c for c in d["curve"]}
    two, ten = by.get("2 Yr"), by.get("10 Yr")
    if two and ten and two["m1"] is not None and ten["m1"] is not None:
        a, b = (two["now"] - two["m1"]) * 100, (ten["now"] - ten["m1"]) * 100
        what = f"Sebulan ini yield 2 tahun {a:+.0f} bps dan 10 tahun {b:+.0f} bps."
        if max(abs(a), abs(b)) < 10:
            add("Yield lagi anteng", what + " Belum jadi pendorong besar buat aset berisiko.")
        elif a + b > 0:
            add("Yield lagi naik", what + (" Yang panjang naik lebih cepat, biasanya karena takut inflasi atau utang pemerintah." if b > a + 5 else " Yang pendek memimpin, artinya pasar nunggu bunga Fed lebih tinggi." if a > b + 5 else " Naiknya merata di semua tenor.") + " Yield naik biasanya bukan angin segar buat kripto.", "red")
        else:
            add("Yield lagi turun", what + (" Yang pendek turun lebih cepat, artinya pasar nunggu bunga dipotong." if a < b - 5 else " Yang panjang memimpin, sering karena uang cari aman." if b < a - 5 else " Turunnya merata di semua tenor."), "green")
    if d["s2s10"] is not None:
        if d["s2s10"] < 0:
            add("Kurva terbalik", f"Yield 10 tahun {-d['s2s10']:.0f} bps di bawah 2 tahun. Dulu sering muncul sebelum resesi, tapi jaraknya bisa berbulan-bulan.", "amber")
        elif d["s2s10_m1"] is not None and d["s2s10_m1"] < 0:
            add("Kurva baru normal lagi", "Sebulan lalu masih terbalik. Peralihan kayak gini sering barengan sama pasar yang gampang goyang.", "amber")
    if d["real10"] is not None and d["real10_m1"] is not None:
        c = (d["real10"] - d["real10_m1"]) * 100
        level = "tinggi" if d["real10"] >= 2 else "sedang" if d["real10"] >= 1 else "rendah"
        add(f"Yield riil 10 tahun {d['real10']:.2f}%, {level}", f"Berubah {c:+.0f} bps sebulan ini. Ini imbal hasil setelah inflasi, saingan langsung aset yang nggak ngasih bunga seperti BTC dan emas.", "red" if d["real10"] >= 2 and c > 0 else "neutral")
    return out


# ---------- CORR ----------
def closes(symbol: str, source: str) -> dict[str, float]:
    """Harga tutup per tanggal, cuma hari yang sudah selesai."""
    now = time.time()
    if source == "hl":
        return {datetime.fromtimestamp(c["time"], timezone.utc).date().isoformat(): c["close"] for c in t.candles(symbol, "1d") if c["time"] + t.DAY <= now}

    def load():
        r = t.get(f"{CHART}{symbol}?range=1y&interval=1d")["chart"]["result"][0]
        shift = r["meta"].get("gmtoffset") or 0
        day = lambda ts: datetime.fromtimestamp(ts + shift, timezone.utc).date().isoformat()  # noqa: E731
        return {day(ts): c for ts, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c and day(ts) < day(now)}

    return t.cache(f"closes:{symbol}", 3600, load, "Yahoo harian")


def pearson(a: list[float], b: list[float]) -> float | None:
    n = len(a)
    if n < 10:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va, vb = sum((x - ma) ** 2 for x in a), sum((y - mb) ** 2 for y in b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb) if va > 0 and vb > 0 else None


def corr() -> dict:
    got = {k: v for k, v in t.panels({k: (lambda s=s, src=src: closes(s, src)) for k, s, src in CORR}).items() if v and len(v) > 40}
    names = [k for k, _, _ in CORR if k in got]
    if "BTC" not in names or len(names) < 3:
        raise ConnectionError("harga harian kurang")
    # Cuma tanggal yang ada di semua aset, jadi return akhir pekan kripto nyatu ke hari Senin seperti saham.
    days = sorted(set.intersection(*(set(got[k]) for k in names)))[-181:]
    step = {k: [(got[k][b] - got[k][a]) if k == "US10Y" else math.log(got[k][b] / got[k][a]) * 100 for a, b in zip(days, days[1:])] for k in names}
    grid = {str(n): [[1.0 if a == b else pearson(step[a][-n:], step[b][-n:]) for b in names] for a in names] for n in (30, 90) if len(days) > n}
    if not grid:
        raise ConnectionError("tanggal yang sama kurang")
    out = dict(kind="corr", ts=int(time.time()), names=names, missing=[k for k, _, _ in CORR if k not in names], days=days[1:], returns=step, grid=grid)
    return dict(out, reads=corr_reads(out))


def noise(n: int) -> float:
    """Di bawah angka ini korelasi belum bisa dibedain dari kebetulan (kira-kira 95%)."""
    return 1.96 / math.sqrt(n)


def corr_reads(d: dict) -> list[dict]:
    out, names = [], d["names"]
    n = "90" if "90" in d["grid"] else "30"
    get = lambda a, b, w=n: d["grid"][w][names.index(a)][names.index(b)] if w in d["grid"] and a in names and b in names else None  # noqa: E731
    add = lambda title, text, tone="neutral": out.append(dict(title=title, text=text, tone=tone))  # noqa: E731
    coins = [(k, get("BTC", k)) for k in ("ETH", "SOL", "HYPE")]
    coins = [(k, v) for k, v in coins if v is not None]
    if coins:
        tight = [k for k, v in coins if v >= 0.7]
        low = min(coins, key=lambda x: x[1])
        listed = ", ".join(f"{k} {v:.2f}" for k, v in coins)
        if len(tight) == len(coins):
            add("Kripto lo gerak bareng semua", f"Korelasi ke BTC: {listed}. Megang beberapa koin sekaligus nggak banyak nyebar risiko.", "amber")
        else:
            add(f"{low[0]} paling lepas dari BTC", f"Korelasi ke BTC: {listed}. Makin rendah, makin besar gunanya buat nyebar risiko.")
    nq = get("BTC", "NASDAQ")
    if nq is not None:
        if nq >= 0.5:
            add("BTC lagi ikut saham teknologi", f"Korelasi ke Nasdaq {nq:.2f}. Jadi berita Fed dan laporan emiten teknologi ikut nentuin arah BTC.", "amber")
        elif nq < noise(int(n)):
            add("BTC lagi jalan sendiri", f"Korelasi ke Nasdaq {nq:.2f}, belum bisa dibedain dari kebetulan.")
        else:
            add("BTC agak ikut saham teknologi", f"Korelasi ke Nasdaq {nq:.2f}. Ada pengaruhnya, tapi bukan pendorong utama.")
    if len(d["grid"]) == 2:
        # Korelasi 30 hari banyak goyangnya, jadi cuma perubahan besar yang disebut.
        moved = [(k, get("BTC", k, "30") - get("BTC", k, "90")) for k in names if k != "BTC" and get("BTC", k, "30") is not None and get("BTC", k, "90") is not None]
        k, c = max(moved, key=lambda x: abs(x[1]), default=(None, 0))
        if abs(c) >= 0.3:
            add(f"Hubungan BTC dan {k} lagi berubah", f"Dari {get('BTC', k, '90'):.2f} di 90 hari jadi {get('BTC', k, '30'):.2f} di 30 hari terakhir.")
    return out


# ---------- Teks ----------
def as_text(d: dict) -> str:
    when = datetime.fromtimestamp(d["ts"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    num = lambda v, f=".2f", end="": "–" if v is None else format(v, f) + end  # noqa: E731
    if d["kind"] == "fed":
        target = f"{d['low']:.2f}–{d['high']:.2f}%" if d["low"] is not None and d["high"] is not None else "–"
        L = [f"# The Fed, {when}", "", f"Target sekarang {target}, bunga efektif {num(d['effr'], end='%')}", "", "rapat | turun | tetap | naik | arah Polymarket | kontrak Fed Funds"]
        L += [f"{m['date']} | {m['cut']:.0f}% | {m['hold']:.0f}% | {m['hike']:.0f}% | {num(m['path'], end='%')} | {num(m['futures'], end='%')}" for m in d["meetings"]]
    elif d["kind"] == "yld":
        L = [f"# Yield US Treasury, tutup {d['date']}", "", "tenor | sekarang | seminggu | sebulan | setahun lalu"]
        L += [f"{c['key']} | {c['now']:.2f}% | {num(c['w1'], end='%')} | {num(c['m1'], end='%')} | {num(c['y1'], end='%')}" for c in d["curve"]]
        L += ["", f"10T dikurangi 2T {num(d['s2s10'], '+.0f', ' bps')}, yield riil 10T {num(d['real10'], end='%')}, perkiraan inflasi 10T {num(d['breakeven'], end='%')}"]
    else:
        n = "90" if "90" in d["grid"] else "30"
        L = [f"# Korelasi return harian, {n} hari bursa, {when}", "", " | ".join(["", *d["names"]])]
        L += [" | ".join([a, *(num(v, "+.2f") for v in row)]) for a, row in zip(d["names"], d["grid"][n])]
    if d["reads"]:
        L += ["", "## Bacaan (aturan tetap, belum di-backtest)"] + [f"- {r['title']}. {r['text']}" for r in d["reads"]]
    return "\n".join(L)


SCREENS = {"FED": fed, "YLD": yields, "CORR": corr}
