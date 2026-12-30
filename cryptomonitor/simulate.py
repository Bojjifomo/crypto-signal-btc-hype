"""SIM di tab Terminal: apa yang terjadi ke seluruh harta kalau BTC dan rupiah gerak sekian. Read-only.

Isi PORT dipakai apa adanya. Yang nggak kebaca otomatis (rupiah, saham, LP) dicatat di SQLite lokal, tabel port_meta.
Koin lain digerakkan dengan beta terukur, lengkap dengan kisaran melesetnya. Kejadian lama pakai gerakan asli tiap aset.
"""

from __future__ import annotations

import json
import math
import re
import time
from datetime import date, timedelta
from pathlib import Path
from statistics import fmean

from . import flows, portfolio
from . import terminal as t

HOLD, DAYS = 5, (7, 30, 90)
# Kisaran 80%: 1,28 simpangan ke atas dan ke bawah.
WIDE = 1.28
YAHOO = {"BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "HYPE": "hl:HYPE", "NVDA": "NVDA", "IHSG": "%5EJKSE", "IDR": "IDR=X"}
FIELDS = {"idr_cash": "Kas rupiah", "ihsg": "Saham Indonesia", "nvda": "NVDA dan saham AS", "usd_cash": "Kas dolar di luar PORT",
          **{f"lp_{c}_{k}": f"LP {c.upper()}/dolar" if k == "usd" else f"LP token lain/{c.upper()}" for c in ("sol", "hype", "eth") for k in ("usd", "coin")}, "range": "Lebar range LP"}
RANGE = 20.0


def extras(db: Path) -> dict[str, float]:
    conn = portfolio._open(db)
    try:
        row = conn.execute("SELECT value FROM port_meta WHERE key='sim'").fetchone()
        return json.loads(row["value"]) if row else {}
    finally:
        conn.close()


def save(db: Path, body: dict) -> str:
    out = {}
    for k in FIELDS:
        raw = str(body.get(k) or "").strip()
        if raw and raw != "0":
            v = portfolio._number({k: raw}, k)
            if k == "range" and not 1 <= v <= 300:
                raise portfolio.BadInput("Lebar range LP diisi antara 1 sampai 300 persen.")
            out[k] = v
    conn = portfolio._open(db)
    try:
        with conn:
            conn.execute("INSERT OR REPLACE INTO port_meta VALUES ('sim', ?)", (json.dumps(out),))
    finally:
        conn.close()
    return "Isian SIM tersimpan"


def parse(arg: str) -> dict | None:
    """'-30', '-30,5,30' (BTC %, dolar terhadap rupiah %, hari) atau 'ep:2022-11-09'."""
    arg = (arg or "").strip()
    if m := re.fullmatch(r"ep:(\d{4}-\d{2}-\d{2})", arg):
        return dict(ep=m[1])
    p = [x.strip() for x in arg.split(",")] if arg else []
    try:
        btc, idr, days = float(p[0]) if p else -30.0, float(p[1]) if len(p) > 1 else 0.0, int(p[2]) if len(p) > 2 else 30
    except ValueError:
        return None
    return dict(btc=btc, idr=idr, days=days) if -95 <= btc <= 500 and -50 <= idr <= 100 and days in DAYS and len(p) <= 3 else None


def beta(px: dict[date, float], btc: dict[date, float]) -> dict | None:
    """Regresi return 5 hari terhadap BTC. Lima hari supaya jam tutup bursa yang beda nggak bikin betanya kekecilan."""
    days = sorted(px.keys() & btc.keys())[-520:]
    pairs = [(math.log(btc[b] / btc[a]), math.log(px[b] / px[a])) for a, b in zip(days, days[HOLD:]) if (b - a).days <= 14]
    if len(pairs) < 100:
        return None
    mx, my = fmean(x for x, _ in pairs), fmean(y for _, y in pairs)
    sxx, syy = sum((x - mx) ** 2 for x, _ in pairs), sum((y - my) ** 2 for _, y in pairs)
    if not sxx or not syy:
        return None
    b = sum((x - mx) * (y - my) for x, y in pairs) / sxx
    left = sum((y - my - b * (x - mx)) ** 2 for x, y in pairs)
    # Jendela tumpang tindih, jadi jumlah pengamatan yang beneran bebas cuma seperlimanya.
    free, var = len(pairs) / HOLD, left / len(pairs)
    return dict(beta=b, se=math.sqrt(var / (sxx / len(pairs)) / free), resid=math.sqrt(var), r2=1 - left / syy, n=int(free))


def move(b: dict, shock: float, days: int) -> tuple[float, float, float]:
    """(tengah, bawah, atas) dalam perubahan pecahan."""
    x = math.log1p(shock)
    mid, sd = b["beta"] * x, math.sqrt((b["se"] * x) ** 2 + b["resid"] ** 2 * days / HOLD)
    return math.expm1(mid), math.expm1(mid - WIDE * sd), math.expm1(mid + WIDE * sd)


def lp_value(r: float, width: float) -> float:
    """Nilai LP koin/dolar kalau harga koinnya jadi r kali semula. Range simetris, dibuka di harga sekarang, fee nggak dihitung."""
    hi = 1 + width / 100
    a, b, p = 1 / math.sqrt(hi), math.sqrt(hi), math.sqrt(max(r, 1e-9))
    q = min(max(p, a), b)
    worth = lambda s, px: px * (1 / s - 1 / b) + (s - a)  # noqa: E731
    return worth(q, r) / worth(1.0, 1.0)


def episodes(btc: dict[date, float], count: int = 5, span: int = 30) -> list[dict]:
    """30 hari terburuk BTC sepuluh tahun terakhir, nggak saling tumpang tindih, ditambah kenaikan 30 hari terbesar setahun ini."""
    rows = [(btc[e] / btc[s] - 1, s, e) for e in btc if (s := e - timedelta(days=span)) in btc]
    out: list = []
    for chg, s, e in sorted(rows):
        if len(out) < count and all(abs((e - x[2]).days) > span for x in out):
            out.append((chg, s, e))
    up = max((r for r in rows if r[2] >= max(btc) - timedelta(days=365)), default=None)
    return [dict(btc=c * 100, start=s.isoformat(), end=e.isoformat()) for c, s, e in out + ([up] if up and up[0] > 0 else [])]


def actual(px: dict[date, float] | None, start: date, end: date) -> float | None:
    if not px:
        return None
    days = sorted(px)
    a, b = flows.at_or_before(days, start), flows.at_or_before(days, end)
    return px[b] / px[a] - 1 if a and b and a < b else None


def build(db: Path, arg: str = "") -> dict | None:
    s = parse(arg)
    if s is None:
        return None
    own, port = extras(db), portfolio.build(db)
    need = {"BTC", "IDR"} | {a["symbol"] for a in port["assets"]} | {p["symbol"] for p in port["perps"]}
    need |= {k.split("_")[1].upper() for k in own if k.startswith("lp_")} | ({"IHSG"} if own.get("ihsg") else set()) | ({"NVDA"} if own.get("nvda") else set())
    perps = t.perps()

    def past(k):
        if k in YAHOO:
            return flows.history(YAHOO[k], "10y")
        name = k if k in perps else "k" + k if "k" + k in perps else None
        if not name:
            raise ValueError("nggak ada riwayat harga")
        return flows.history("hl:" + name)

    # Enam sekaligus: Hyperliquid nolak kalau ditanya terlalu banyak barengan.
    keys, px = sorted(need), {}
    for i in range(0, len(keys), 6):
        px.update(t.panels({k: (lambda k=k: past(k)) for k in keys[i:i + 6]}))
    if not px["BTC"] or not px["IDR"]:
        raise ConnectionError("riwayat BTC atau kurs gagal")
    fx, eps = px["IDR"][max(px["IDR"])], episodes(px["BTC"])
    betas = {k: beta(v, px["BTC"]) for k, v in px.items() if v and k not in ("BTC", "IDR")}
    real, guess = {}, set()
    if "ep" in s:
        ep = next((e for e in eps if e["end"] == s["ep"]), None)
        if not ep:
            return None
        a, b = date.fromisoformat(ep["start"]), date.fromisoformat(ep["end"])
        real = {k: m for k in need if (m := actual(px.get(k), a, b)) is not None}
        s = dict(ep=ep["end"], btc=ep["btc"], idr=real.get("IDR", 0) * 100, days=30)
    shock, idr = s["btc"] / 100, s["idr"] / 100

    def change(sym):
        """(tengah, bawah, atas, asalnya)"""
        if sym == "BTC":
            return shock, shock, shock, "skenario"
        if sym in real:
            return real[sym], real[sym], real[sym], "kejadian asli"
        if betas.get(sym):
            return *move(betas[sym], shock, s["days"]), "beta"
        guess.add(sym)
        return shock, shock, shock, "disamain BTC"

    rows = []

    def add(name, group, value, m, sym=None, note=""):
        if value:
            rows.append(dict(name=name, group=group, symbol=sym, value=value, move=m[0] * 100, low=value * m[1], mid=value * m[0], high=value * m[2], how=m[3], note=note))

    for a in port["assets"]:
        add(a["symbol"], "Spot", a["value"], change(a["symbol"]), a["symbol"])
    for p in port["perps"]:
        side, m, liq = 1 if p["side"] == "long" else -1, change(p["symbol"]), p["liq"]
        # Rugi berhenti di harga likuidasi: sesudah itu posisinya sudah ditutup paksa.
        stop = side * (liq / p["mark"] - 1) if liq and liq > 0 and p["mark"] else None
        got = [max(side * x, stop) if stop is not None and stop < 0 else side * x for x in m[:3]]
        hit = [stop is not None and stop < 0 and side * x <= stop for x in m[:3]]
        note = "kena likuidasi" if hit[0] else "bisa kena likuidasi" if any(hit) else ""
        rows.append(dict(name=f"{p['symbol']} {p['side']}", group="Perp", symbol=p["symbol"], value=p["value"], move=m[0] * 100, low=p["value"] * min(got), mid=p["value"] * got[0], high=p["value"] * max(got), how=m[3], note=note, liq=liq))
    width = own.get("range") or RANGE
    for k, v in own.items():
        if k.startswith("lp_"):
            _, coin, quote = k.split("_")
            sym = coin.upper()
            m = change(sym)
            if quote == "usd":
                m = (*(lp_value(1 + x, width) - 1 for x in m[:3]), m[3])
            add(FIELDS[k], "LP", v, m, sym, f"range ±{width:g}%" if quote == "usd" else f"minimal ikut {sym}, token satunya bisa lebih parah")
    flat, usd = (0.0, 0.0, 0.0, "tetap"), 1 / (1 + idr) - 1
    add("Kas dan margin", "Kas", port["cash"] + port["dust"], flat)
    add("Vault", "Kas", port["vaults"], flat, note="dianggap tetap")
    add("Kas dolar", "Kas", own.get("usd_cash", 0), flat)
    add("Kas rupiah", "Rupiah", own.get("idr_cash", 0) / fx, (usd, usd, usd, "kurs"))
    if own.get("ihsg"):
        m = change("IHSG")
        add("Saham Indonesia", "Rupiah", own["ihsg"] / fx, (*((1 + x) * (1 + usd) - 1 for x in m[:3]), m[3]), "IHSG")
    if own.get("nvda"):
        add("Saham AS", "Saham", own["nvda"], change("NVDA"), "NVDA", "dihitung pakai NVDA")
    before = sum(r["value"] for r in rows if r["group"] != "Perp")
    total = {k: before + sum(r[k] for r in rows) for k in ("low", "mid", "high")}
    fx2 = fx * (1 + idr)
    out = dict(kind="sim", ts=int(time.time()), arg=arg or "-30,0,30", scenario=s, fx=fx, fx_after=fx2, before=before, before_idr=before * fx, after=total, after_idr={k: v * fx2 for k, v in total.items()},
               rows=sorted(rows, key=lambda r: r["mid"]), betas={k: b for k, b in betas.items() if b}, episodes=eps, extras=own, fields=FIELDS, guess=sorted(guess), wallet_ok=port["wallet_ok"],
               configured=port["configured"] or bool(own), unpriced=port["unpriced"], missing=[k for k, v in px.items() if not v])
    return dict(out, reads=reads(out))


def reads(d: dict) -> list[dict]:
    out = []
    add = lambda title, text, tone="neutral": out.append(dict(title=title, text=text, tone=tone))  # noqa: E731
    if d["before"] <= 0:
        return out
    chg, s = d["after"]["mid"] - d["before"], d["scenario"]
    pct, rupiah = chg / d["before"] * 100, d["after_idr"]["mid"] / d["before_idr"] - 1
    add(f"Total {'turun' if chg < 0 else 'naik'} sekitar {abs(pct):.0f}%", f"Dari {t.usd(d['before'])} jadi {t.usd(d['after']['mid'])}. Dalam rupiah {rupiah * 100:+.0f}%." +
        (f" Kisaran kasarnya {t.usd(d['after']['low'])} sampai {t.usd(d['after']['high'])}." if d["after"]["high"] - d["after"]["low"] > 1 else ""), "red" if pct <= -20 else "amber" if pct < -5 else "green" if pct > 0 else "neutral")
    for r in d["rows"]:
        if r["group"] == "Perp" and r["note"]:
            add(f"{r['name']} {r['note']}", f"Harga likuidasinya {t.price(r['liq'])}. Kalau jaminannya koin yang ikut turun, likuidasi bisa kena lebih cepat dari hitungan ini.", "red")
    worst = min(d["rows"], key=lambda r: r["mid"])
    if chg < 0 and worst["mid"] < 0:
        add(f"Yang paling nyakitin: {worst['name']}", f"Rugi {t.usd(-worst['mid'])}, {worst['mid'] / sum(r['mid'] for r in d['rows'] if r['mid'] < 0) * 100:.0f}% dari semua kerugian.", "neutral")
    weak = [k for k, b in d["betas"].items() if b["r2"] < 0.3 and any(r["symbol"] == k and r["how"] == "beta" for r in d["rows"])]
    if weak and "ep" not in s:
        add("Hubungannya ke BTC lemah: " + ", ".join(weak), "Kurang dari sepertiga gerakannya dijelasin BTC, jadi angka tengahnya kurang bisa dipegang. Lihat kisarannya.", "amber")
    if d["guess"]:
        down = [k for k in d["guess"] if k in d["missing"]]
        add("Dianggap gerak persis BTC: " + ", ".join(d["guess"]), ("Riwayat harganya lagi nggak kebaca, coba buka lagi sebentar lagi." if down else "Riwayat harganya kurang buat ngukur.") + " Koin kecil biasanya turun lebih dalam dari BTC.", "amber")
    return out


def as_text(d: dict) -> str:
    money = lambda v: ("-" if v < 0 else "") + t.usd(abs(v))  # noqa: E731
    s = d["scenario"]
    L = [f"# SIM: BTC {s['btc']:+.0f}%, dolar terhadap rupiah {s['idr']:+.1f}%, {s['days']} hari" + (f" (kejadian asli sampai {s['ep']})" if "ep" in s else ""), "",
         f"Total {money(d['before'])} jadi {money(d['after']['mid'])}, kisaran {money(d['after']['low'])} sampai {money(d['after']['high'])}", f"Rupiah: Rp{d['before_idr']:,.0f} jadi Rp{d['after_idr']['mid']:,.0f}", "", "posisi | nilai | gerak harga | dampak | kisaran | asal"]
    L += [f"{r['name']} | {money(r['value'])} | {r['move']:+.0f}% | {money(r['mid'])} | {money(r['low'])} sampai {money(r['high'])} | {r['how']}{', ' + r['note'] if r['note'] else ''}" for r in d["rows"]]
    if d["betas"]:
        L += ["", "aset | beta ke BTC | R2"] + [f"{k} | {b['beta']:.2f} ± {b['se'] * 1.96:.2f} | {b['r2']:.2f}" for k, b in d["betas"].items()]
    if d["reads"]:
        L += ["", "## Bacaan"] + [f"- {r['title']}. {r['text']}" for r in d["reads"]]
    return "\n".join(L)
