"""ASIM di tab Terminal: berapa yang boleh dibeli kalau rugi maksimalnya sudah ditentukan.

Peluangnya dari `static/asym_rates.json` (dihitung `scripts/asym_study.py`): rentang antara riwayat aset itu sendiri dan aset
sejenis. Zona harga cuma ditampilkan sebagai konteks, karena di aset lain zonanya nggak bikin peluang naik. Taruhan yang dicatat
dipantau tiap lima menit pakai low dan high harian, jadi sentuhan waktu server mati tetap ketahuan. Nggak pernah transaksi.
"""

from __future__ import annotations

import calendar
import json
import math
import time
from pathlib import Path

from . import terminal as t
from .lib import connect
from .portfolio import BadInput

SCHEMA = """
CREATE TABLE IF NOT EXISTS asym_bets (
    id INTEGER PRIMARY KEY, symbol TEXT NOT NULL, paper INTEGER NOT NULL, entry REAL NOT NULL, target INTEGER NOT NULL,
    idr_m REAL, opened_at INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'jalan', hit_at INTEGER, told INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS asym_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""
OUT = Path(__file__).parent / "static" / "asym_rates.json"
ASSETS = ("BTC", "HYPE", "NVDA")
STOP, TARGETS, ROOM = 25, (50, 75, 100), 10
WEEK, NEWS_AGE = 7 * t.DAY, 7 * t.DAY
MVRV = (0.8, 1, 1.25, 2, 3)
YOUNG = 5  # riwayat di bawah lima tahun dianggap kurang


def band(by: str, x: float) -> int:
    return sum(x >= e for e in MVRV) if by == "mvrv" else min(9, int(-x * 10 + 1e-9))


def first_hit(bars, entry: float, target: float):
    """(menang, hasil) dari bar (low, high, close) pertama yang kena. Rugi dicatat di harga tutup kalau tutupnya lebih jelek dari batas."""
    lo, hi = entry * (1 - STOP / 100), entry * (1 + target / 100)
    for low, high, close in bars:
        if low <= lo:
            return 0, min(close / entry - 1, -STOP / 100)
        if high >= hi:
            return 1, target / 100
    return None


def rates() -> dict:
    return json.loads(OUT.read_text(encoding="utf-8"))


# ---------- Harga ----------
def quote(sym: str) -> dict:
    """Harga sekarang, bar harian [(ts, low, high, close)], dan pemecahan saham [(ts, kali)]."""
    if sym != "NVDA":
        return dict(price=t.perps()[sym]["mark"], bars=[(c["time"], c["low"], c["high"], c["close"]) for c in t.candles(sym, "1d")], splits=[])

    def load():
        r = t.get("https://query1.finance.yahoo.com/v8/finance/chart/NVDA?range=2y&interval=1d&events=split")["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        low, high = q.get("low") or q["close"], q.get("high") or q["close"]
        bars = [x for x in zip(r["timestamp"], low, high, q["close"]) if all(x)]
        price = r["meta"].get("regularMarketPrice") or next(c for c in reversed(q["close"]) if c)
        cut = ((r.get("events") or {}).get("splits") or {}).values()
        return dict(price=price, bars=bars, splits=[(x["date"], x["numerator"] / x["denominator"]) for x in cut])

    return t.cache("asym:NVDA", 120, load, "Yahoo harian")


def where(a: dict, q: dict, as_of: str) -> dict:
    """Zona harga sekarang dan hasil zona itu di masa lalu."""
    if a["by"] == "mvrv":
        x = t.cache("asym:mvrv", 3600, lambda: float(t.get(
            "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=CapMVRVCur&page_size=1")["data"][-1]["CapMVRVCur"]), "CoinMetrics")
    else:
        top = a["top"]
        for ts, k in q["splits"]:
            top /= k if ts >= calendar.timegm(time.strptime(as_of, "%Y-%m-%d")) else 1  # Yang lebih lama sudah masuk studi.
        x = q["price"] / max(top, q["price"], *(b[3] for b in q["bars"])) - 1
    return dict(by=a["by"], x=x, peers=a["zone_peers"], base=a["base"], **a["zones"][str(band(a["by"], x))])


# ---------- Simpanan ----------
def _open(db: Path):
    conn = connect(db)
    conn.executescript(SCHEMA)
    return conn


def _amount(raw, name: str, *, optional=False) -> float | None:
    if raw in (None, "") and optional:
        return None
    try:
        v = float(raw)
    except (TypeError, ValueError):
        raise BadInput(f"{name} belum bener.") from None
    if not math.isfinite(v) or not 0 < v < 1e12:
        raise BadInput(f"{name} harus lebih dari nol.")
    return v


def save(db: Path, body: dict) -> str:
    do = body.get("do")
    if do == "risk":
        v = _amount(body.get("risk"), "Rugi maksimal")
        conn = _open(db)
        try:
            conn.execute("INSERT INTO asym_meta VALUES('risk', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (repr(v),))
            conn.commit()
        finally:
            conn.close()
        return "Rugi maksimal tersimpan."
    if do == "add":
        sym, entry = str(body.get("symbol") or ""), _amount(body.get("entry"), "Harga beli")
        idr = _amount(body.get("idr"), "Jumlah uang", optional=True)
        if sym not in ASSETS or body.get("target") not in TARGETS:
            raise BadInput("Aset atau targetnya nggak dikenal.")
        px = quote(sym)["price"]
        if px <= entry * (1 - STOP / 100):
            raise BadInput("Dari harga beli itu, harga sekarang sudah lewat batas rugi.")
        if px >= entry * (1 + body["target"] / 100):
            raise BadInput("Dari harga beli itu, harga sekarang sudah lewat target.")
        conn = _open(db)
        try:
            conn.execute("INSERT INTO asym_bets(symbol, paper, entry, target, idr_m, opened_at) VALUES(?, 0, ?, ?, ?, ?)", (sym, entry, body["target"], idr, int(time.time())))
            conn.commit()
        finally:
            conn.close()
        return f"{sym} dicatat dan mulai dipantau."
    if do == "del" and isinstance(body.get("id"), int):
        conn = _open(db)
        try:
            conn.execute("DELETE FROM asym_bets WHERE id=? AND paper=0", (body["id"],))
            conn.commit()
        finally:
            conn.close()
        return "Catatan dihapus."
    raise BadInput("Isiannya nggak dikenal.")


# ---------- Pantauan ----------
def basis(row: dict, q: dict | None) -> float:
    """Harga beli, disesuaikan kalau sahamnya dipecah sesudah dibeli."""
    return row["entry"] / math.prod(k for ts, k in (q or {}).get("splits", []) if ts > row["opened_at"])


def settle(row: dict, q: dict) -> tuple[str, int] | None:
    """Hari beli cuma pakai harga sekarang, karena low dan high hari itu bisa terjadi sebelum beli."""
    entry = basis(row, q)
    day = row["opened_at"] // t.DAY
    for ts, low, high in [b[:3] for b in q["bars"] if b[0] // t.DAY > day] + [(int(time.time()), q["price"], q["price"])]:
        r = first_hit([(low, high, low)], entry, row["target"])
        if r:
            return ("target" if r[0] else "rugi"), int(ts)
    return None


def check(db: Path) -> list[dict]:
    """Selesaikan taruhan yang kena, buka tebakan mingguan, dan balikin yang belum dikabari."""
    now, live = int(time.time()), t.panels({s: (lambda s=s: quote(s)) for s in ASSETS})
    conn = _open(db)
    try:
        for r in [dict(r) for r in conn.execute("SELECT * FROM asym_bets WHERE state='jalan'")]:
            hit = settle(r, live[r["symbol"]]) if live[r["symbol"]] else None
            if hit:
                conn.execute("UPDATE asym_bets SET state=?, hit_at=? WHERE id=?", (*hit, r["id"]))
        for s in ASSETS:
            last = conn.execute("SELECT MAX(opened_at) FROM asym_bets WHERE paper=1 AND symbol=?", (s,)).fetchone()[0] or 0
            if live[s] and now - last >= WEEK:
                conn.execute("INSERT INTO asym_bets(symbol, paper, entry, target, opened_at) VALUES(?, 1, ?, 75, ?)", (s, live[s]["price"], now))
        conn.commit()
        return [dict(r) for r in conn.execute("SELECT * FROM asym_bets WHERE paper=0 AND told=0 AND state!='jalan' AND hit_at>? ORDER BY id", (now - NEWS_AGE,))]
    finally:
        conn.close()


def told(db: Path, ids: list[int]) -> None:
    conn = _open(db)
    try:
        conn.executemany("UPDATE asym_bets SET told=1 WHERE id=?", [(i,) for i in ids])
        conn.commit()
    finally:
        conn.close()


def message(rows: list[dict]) -> str:
    line = lambda r: (f"🔴 {r['symbol']} kena batas rugi -{STOP}%" if r["state"] == "rugi" else f"🟢 {r['symbol']} kena target +{r['target']}%") + f" dari harga beli {t.price(r['entry'])}."  # noqa: E731
    return "\n".join(["Taruhan di layar ASIM:", *map(line, rows), "", "The Wire nggak pernah jual atau beli. Cek harganya, terus putusin sendiri."])


# ---------- Layar ----------
def build(db: Path) -> dict:
    study, live = rates(), t.panels({s: (lambda s=s: quote(s)) for s in ASSETS})
    if not any(live.values()):
        raise ConnectionError("harga nggak kebaca")
    zone = t.panels({s: (lambda s=s: where(study["assets"][s], live[s], study["as_of"])) for s in ASSETS if live[s]})
    cards = [dict(symbol=s, price=live[s] and live[s]["price"], odds=a["odds"], peer=a["peer"], peers=a["peers"], n=a["n"], years=a["years"],
                  young=a["years"] < YOUNG, zone=zone.get(s)) for s, a in study["assets"].items()]
    conn = _open(db)
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM asym_bets ORDER BY id DESC")]
        risk = conn.execute("SELECT value FROM asym_meta WHERE key='risk'").fetchone()
    finally:
        conn.close()
    bets = []
    for r in (r for r in rows if not r["paper"]):
        q = live[r["symbol"]]
        e = basis(r, q)
        bets.append(dict(id=r["id"], symbol=r["symbol"], entry=e, target=r["target"], idr=r["idr_m"], opened_at=r["opened_at"], state=r["state"], hit_at=r["hit_at"],
                         stop=e * (1 - STOP / 100), goal=e * (1 + r["target"] / 100), price=q and q["price"]))
    paper = [r for r in rows if r["paper"]]
    return dict(kind="asim", ts=int(time.time()), cards=cards, bets=bets, risk=float(risk["value"]) if risk else None, stop=STOP, loss=study["loss_pct"], room=ROOM,
                as_of=study["as_of"], log=dict(open=sum(r["state"] == "jalan" for r in paper), done=sum(r["state"] != "jalan" for r in paper), win=sum(r["state"] == "target" for r in paper)))


def as_text(d: dict) -> str:
    need = round(100 * d["loss"] / (d["loss"] + 75))
    L = [f"# Asimetri, target +75%, jual rugi -{d['stop']}%", "", f"Impas di {need}% berhasil. Peluang dari studi {d['as_of']}, bukan ramalan.", "", "aset | harga | jual rugi | target | peluang realistis"]
    L += [f"{c['symbol']} | {t.price(c['price'])} | {t.price(c['price'] and c['price'] * (1 - d['stop'] / 100))} | {t.price(c['price'] and c['price'] * 1.75)} | " +
          "–".join(map(str, c["odds"]["75"])) + "%" + (", data kurang" if c["young"] else "") for c in d["cards"]]
    L += ["", f"Taruhan dicatat: {len(d['bets'])}"] + [f"- {b['symbol']} beli {t.price(b['entry'])}, jual rugi {t.price(b['stop'])}, target {t.price(b['goal'])}: {b['state']}" for b in d["bets"]]
    return "\n".join(L)
