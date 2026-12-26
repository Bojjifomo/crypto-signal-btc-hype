"""PORT di tab Terminal: isi wallet Hyperliquid (read-only, cukup alamat publik) digabung catatan manual.

Alamat dan catatan cuma disimpan di SQLite lokal. Alamat dikirim ke Hyperliquid buat baca isinya, dan sengaja
nggak ikut di snapshot desk, teks buat agent, atau log. Nggak ada private key di sini, jadi nggak bisa transaksi.
"""

from __future__ import annotations

import math
import re
import time
from collections import defaultdict
from pathlib import Path

from . import terminal as t
from .lib import connect

SCHEMA = """
CREATE TABLE IF NOT EXISTS port_manual (
    symbol TEXT NOT NULL, place TEXT NOT NULL, qty REAL NOT NULL, avg REAL, updated_at INTEGER NOT NULL,
    PRIMARY KEY (symbol, place)
);
CREATE TABLE IF NOT EXISTS port_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""
ADDRESS = re.compile(r"0x[0-9a-fA-F]{40}")
HL_COST = "@hl"  # baris khusus: harga beli buat koin di Hyperliquid yang modalnya nggak tercatat (misalnya hasil stake)
STABLE = {"USDC", "USDT", "USDT0", "USDH", "USDE", "USDHL", "FEUSD"}
UNIT = {"UBTC": "BTC", "UETH": "ETH", "USOL": "SOL", "UFART": "FARTCOIN", "UPUMP": "PUMP"}
# Di mode ini saldo spot sudah termasuk margin dan P&L perp. Nambahin equity perp lagi bikin hitungannya dobel.
UNIFIED = {"unifiedAccount", "portfolioMargin"}
DUST = 1.0


class BadInput(ValueError):
    """Salah isian dari user. Pesannya aman ditampilkan."""


# ---------- Simpanan lokal ----------
def _open(db: Path):
    conn = connect(db)
    conn.executescript(SCHEMA)
    return conn


def load(db: Path) -> tuple[str, list[dict]]:
    conn = _open(db)
    try:
        w = conn.execute("SELECT value FROM port_meta WHERE key='wallet'").fetchone()
        rows = conn.execute("SELECT symbol, place, qty, avg, updated_at FROM port_manual ORDER BY symbol, place").fetchall()
        return (w["value"] if w else ""), [dict(r) for r in rows]
    finally:
        conn.close()


def _number(body: dict, key: str, *, zero=False, optional=False) -> float | None:
    raw = body.get(key)
    if raw in (None, "") and optional:
        return None
    try:
        v = float(raw)
    except (TypeError, ValueError):
        raise BadInput("Jumlah atau harganya belum bener.") from None
    if not math.isfinite(v) or v < 0 or v > 1e15 or (v == 0 and not zero):
        raise BadInput("Jumlah dan harga harus lebih dari nol.")
    return v


def _symbol(raw) -> str:
    s = str(raw or "").strip().lstrip("$").upper()
    if s in STABLE:
        return s
    name = t.resolve(s) or t.resolve("k" + s)
    if not name:
        raise BadInput(f"{s[:15] or 'Aset'} belum ada harganya di Hyperliquid, jadi belum bisa dicatat.")
    return name[1:] if name[0] == "k" and name[1:].isupper() else name


def update(db: Path, body: dict) -> str:
    """Satu pintu buat semua perubahan. Balikin kalimat singkat buat ditampilkan."""
    action = body.get("action")
    if action == "wallet":
        a = str(body.get("address") or "").strip()
        if a and not ADDRESS.fullmatch(a):
            raise BadInput("Alamatnya harus 0x diikuti 40 karakter. Jangan pernah isi private key.")
        conn = _open(db)
        try:
            with conn:
                conn.execute("DELETE FROM port_meta WHERE key='wallet'")
                if a:
                    conn.execute("INSERT INTO port_meta VALUES ('wallet', ?)", (a.lower(),))
        finally:
            conn.close()
        return "Wallet tersambung" if a else "Wallet dilepas"

    if action not in ("buy", "sell", "set", "cost", "delete"):
        raise BadInput("Perintahnya nggak dikenal.")
    place = HL_COST if action == "cost" else str(body.get("place") or "").strip()[:40] or "Lainnya"
    if action not in ("cost", "delete") and place.startswith("@"):
        raise BadInput("Nama tempat jangan diawali @.")
    sym = str(body.get("symbol") or "") if action == "delete" else _symbol(body.get("symbol"))
    conn = _open(db)
    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            old = conn.execute("SELECT qty, avg FROM port_manual WHERE symbol=? AND place=?", (sym, place)).fetchone()
            have, avg = (old["qty"], old["avg"]) if old else (0.0, None)
            msg = f"{sym} tersimpan"
            if action == "delete":
                conn.execute("DELETE FROM port_manual WHERE symbol=? AND place=?", (sym, place))
                return f"Catatan {sym} dihapus" if old else "Catatannya sudah nggak ada"
            if action == "cost":
                qty, avg = 0.0, _number(body, "price")
            elif action == "set":
                qty, avg = _number(body, "qty"), _number(body, "price", optional=True)
            elif action == "buy":
                add, price = _number(body, "qty"), _number(body, "price")
                qty = have + add
                if have and avg is None:
                    msg = f"{sym} ditambah, tapi harga rata-rata lama belum ada. Pakai Ubah buat ngisi."
                else:
                    avg = (have * (avg or 0) + add * price) / qty
                    msg = f"{sym} dicatat, rata-rata baru {t.price(avg)}"
            else:
                out, price = _number(body, "qty"), _number(body, "price", optional=True)
                if out > have * (1 + 1e-9):
                    raise BadInput(f"Di {place} cuma ada {have:g} {sym}.")
                qty = have - out
                if price and avg:
                    gain = (price - avg) * out
                    msg = f"{sym} dijual, {'untung' if gain >= 0 else 'rugi'} {t.usd(abs(gain))}"
            if action != "cost" and qty <= have * 1e-9:
                conn.execute("DELETE FROM port_manual WHERE symbol=? AND place=?", (sym, place))
            else:
                conn.execute("INSERT OR REPLACE INTO port_manual VALUES (?, ?, ?, ?, ?)", (sym, place, qty, avg, int(time.time())))
            return msg
    finally:
        conn.close()


# ---------- Hyperliquid ----------
def spot_prices() -> dict[str, float]:
    def fetch():
        meta, ctx = t.get(t.HL, {"type": "spotMetaAndAssetCtxs"})
        name = {x["index"]: x["name"] for x in meta["tokens"]}
        px = {c.get("coin"): t.num(c.get("midPx")) or t.num(c.get("markPx")) for c in ctx}
        out: dict = {}
        for pair in meta["universe"]:
            base, quote = (name.get(i) for i in pair["tokens"])
            if quote == "USDC" and px.get(pair["name"]):
                out.setdefault(base, px[pair["name"]])
        return out

    return t.cache("spot", 60, fetch, "Hyperliquid")


def wallet(address: str) -> dict:
    ask = lambda kind, **kw: t.get(t.HL, {"type": kind, "user": address, **kw})  # noqa: E731

    def fetch():
        dexs = t.cache("perpdexs", 3600, lambda: [d["name"] for d in t.get(t.HL, {"type": "perpDexs"}) if d], "Hyperliquid")
        d = t.panels(dict(
            mode=lambda: ask("userAbstraction"), spot=lambda: ask("spotClearinghouseState"), perp=lambda: ask("clearinghouseState"),
            stake=lambda: ask("delegatorSummary"), vaults=lambda: ask("userVaultEquities"), history=lambda: ask("portfolio"),
        ))
        # Tanpa tiga ini totalnya pasti salah, jadi lebih baik dibilang gagal daripada nampilin angka kurang.
        if d["mode"] is None or d["spot"] is None or d["perp"] is None:
            raise ConnectionError("isi wallet nggak lengkap")
        others = t.panels({x: (lambda x=x: ask("clearinghouseState", dex=x)) for x in dexs})
        missing = [label for k, label in (("stake", "stake HYPE"), ("vaults", "vault")) if d[k] is None]
        missing += [f"dex {x}" for x, v in others.items() if v is None]
        return wallet_view(d, [d["perp"], *filter(None, others.values())], missing)

    return t.cache(f"wallet:{address}", 20, fetch, "Hyperliquid wallet")


def wallet_view(d: dict, dexs: list[dict], missing: list[str]) -> dict:
    unified = d["mode"] in UNIFIED
    perps = []
    for state in dexs:
        for x in state.get("assetPositions") or []:
            p = x["position"]
            size, value, liq = float(p["szi"]), float(p["positionValue"]), t.num(p.get("liquidationPx"))
            if not size:
                continue
            mark = value / abs(size)
            perps.append(dict(
                symbol=p["coin"], side="long" if size > 0 else "short", size=abs(size), value=value, mark=mark, entry=t.num(p.get("entryPx")),
                pnl=float(p["unrealizedPnl"]), roe_pct=(t.num(p.get("returnOnEquity")) or 0) * 100, margin=t.num(p.get("marginUsed")),
                leverage=(p.get("leverage") or {}).get("value"), margin_type=(p.get("leverage") or {}).get("type"), liq=liq,
                liq_pct=abs(mark - liq) / mark * 100 if liq and liq > 0 else None,
                # Hyperliquid nulis funding dari sisi biaya: plus berarti dibayar. Dibalik supaya plus = diterima.
                funding=-(t.num((p.get("cumFunding") or {}).get("sinceOpen")) or 0),
            ))
    stake = d["stake"] or {}
    history = {}
    for name, h in d["history"] or []:
        if name in ("week", "month", "allTime"):
            values = {ts: float(v) for ts, v in h.get("accountValueHistory") or []}
            history[name] = [dict(ts=ts // 1000, pnl=float(v), value=values.get(ts)) for ts, v in h.get("pnlHistory") or []]
    last = next((h.get("accountValueHistory") for name, h in d["history"] or [] if name == "day"), None)
    return dict(
        unified=unified, missing=missing, history=history, reported=float(last[-1][1]) if last else None,
        perp_equity=0.0 if unified else sum(float(s["marginSummary"]["accountValue"]) for s in dexs),
        spot=[dict(coin=b["coin"], qty=float(b["total"]), cost=t.num(b.get("entryNtl")) or None) for b in d["spot"].get("balances") or [] if float(b["total"])],
        staked=sum(t.num(stake.get(k)) or 0 for k in ("delegated", "undelegated", "totalPendingWithdrawal")),
        vaults=sum(t.num(v.get("equity")) or 0 for v in d["vaults"] or []), perps=sorted(perps, key=lambda p: -p["value"]),
    )


# ---------- Gabungan ----------
def combine(w: dict | None, manual: list[dict], perps: dict, spot: dict) -> dict:
    def quote(sym):
        if sym in STABLE:
            return 1.0, 0.0
        m, k = perps.get(sym), perps.get("k" + sym)
        if m:
            return m["mark"], m["change_24h_pct"]
        return (k["mark"] / 1000, k["change_24h_pct"]) if k else (spot.get(sym), None)

    lots: dict = defaultdict(list)
    hl_cost = {r["symbol"]: r["avg"] for r in manual if r["place"] == HL_COST}
    for b in (w or {}).get("spot", []):
        sym = UNIT.get(b["coin"], b["coin"])
        known = b["cost"] is not None and b["cost"] > 0
        lots[sym].append(dict(place="Hyperliquid spot", qty=b["qty"], avg=b["cost"] / b["qty"] if known else hl_cost.get(sym)))
    if w and w["staked"]:
        lots["HYPE"].append(dict(place="Hyperliquid stake", qty=w["staked"], avg=hl_cost.get("HYPE")))
    for r in manual:
        if r["place"] != HL_COST:
            lots[r["symbol"]].append(dict(place=r["place"], qty=r["qty"], avg=r["avg"]))

    assets, unpriced, cash, dust = [], [], 0.0, 0.0
    for sym, parts in lots.items():
        px, chg = quote(sym)
        qty = sum(p["qty"] for p in parts)
        if px is None:
            unpriced.append(sym)
            continue
        value = qty * px
        if sym in STABLE:
            cash += value
            continue
        if abs(value) < DUST:
            dust += value
            continue
        known = [p for p in parts if p["avg"]]
        kq, cost = sum(p["qty"] for p in known), sum(p["qty"] * p["avg"] for p in known)
        assets.append(dict(
            symbol=sym, code=sym if sym in perps else "k" + sym if "k" + sym in perps else None, qty=qty, price=px, value=value, change_24h_pct=chg,
            avg=cost / kq if kq else None, pnl=kq * px - cost if kq else None, pnl_pct=(kq * px / cost - 1) * 100 if cost else None,
            no_cost=sum(p["qty"] for p in parts if not p["avg"]), hl_no_cost=any(not p["avg"] and p["place"].startswith("Hyperliquid") for p in parts), parts=parts,
        ))
    assets.sort(key=lambda a: -a["value"])
    perp_rows = (w or {}).get("perps", [])
    cash += (w or {}).get("perp_equity", 0)
    vaults = (w or {}).get("vaults", 0)
    total = sum(a["value"] for a in assets) + cash + vaults + dust
    day = lambda value, pct: value - value / (1 + pct / 100) if pct is not None and pct > -100 else 0  # noqa: E731
    change = sum(day(a["value"], a["change_24h_pct"]) for a in assets)
    net = {a["symbol"]: a["value"] for a in assets}
    for p in perp_rows:
        m, sign = perps.get(p["symbol"]), 1 if p["side"] == "long" else -1
        p["funding_day"] = -sign * p["value"] * m["funding_apr_pct"] / 36500 if m and m["funding_apr_pct"] is not None else None
        if m:
            # Posisi yang dibuka hari ini dianggap sudah ada dari kemarin, jadi ini perkiraan.
            change += sign * day(p["value"], m["change_24h_pct"])
            net[p["symbol"]] = net.get(p["symbol"], 0) + sign * p["value"]
    for a in assets:
        a["share_pct"] = a["value"] / total * 100 if total > 0 else None
    pnl = [a["pnl"] for a in assets if a["pnl"] is not None] + [p["pnl"] for p in perp_rows]
    hl_total = None
    if w:
        px = lambda s: quote(UNIT.get(s, s))[0] or 0  # noqa: E731
        hl_total = sum(b["qty"] * px(b["coin"]) for b in w["spot"]) + w["staked"] * px("HYPE") + vaults + w["perp_equity"]
    return dict(
        total=total, change_24h=change, change_24h_pct=change / (total - change) * 100 if total - change > 0 else None,
        pnl=sum(pnl) if pnl else None, spot_pnl=sum(a["pnl"] or 0 for a in assets), perp_pnl=sum(p["pnl"] for p in perp_rows),
        cash=cash, vaults=vaults, dust=dust, assets=assets, perps=perp_rows, unpriced=unpriced,
        exposure=sum(net.values()), exposure_pct=sum(net.values()) / total * 100 if total > 0 else None, drop_20=-0.2 * sum(net.values()),
        hl_total=hl_total, reported=(w or {}).get("reported"), missing=(w or {}).get("missing", []),
    )


def mismatch(p: dict) -> float | None:
    """Selisih hitungan sendiri dengan nilai akun versi Hyperliquid, kalau terlalu besar buat dijelasin jeda waktu."""
    if p["hl_total"] is None or p["reported"] is None:
        return None
    gap = p["reported"] - p["hl_total"]
    return gap if abs(gap) > max(25, 0.05 * abs(p["reported"])) else None


def reads(p: dict) -> list[dict]:
    out = []
    add = lambda title, text, tone="neutral": out.append(dict(title=title, text=text, tone=tone))  # noqa: E731
    near = [x for x in p["perps"] if x["liq_pct"] is not None and x["liq_pct"] < 25]
    for x in sorted(near, key=lambda x: x["liq_pct"])[:2]:
        add(f"{x['symbol']} {x['side']} {x['liq_pct']:.0f}% dari likuidasi", f"Kena likuidasi di {t.price(x['liq'])}, sekarang {t.price(x['mark'])}. Tambah margin atau kecilin posisi kalau mau lebih aman.",
            "red" if x["liq_pct"] < 12 else "amber")
    pay = sum(x["funding_day"] or 0 for x in p["perps"])
    if p["perps"] and abs(pay) >= 1:
        add(f"Funding {'nambah' if pay > 0 else 'motong'} {t.usd(abs(pay))} per hari", f"Sekitar {t.usd(abs(pay) * 30)} sebulan kalau rate sekarang bertahan.", "green" if pay > 0 else "amber")
    if p["assets"] and p["total"] > 0:
        a = p["assets"][0]
        # Satu koin atau kas nol biasanya berarti belum semuanya dicatat, bukan tanda bahaya.
        if a["share_pct"] >= 60 and len(p["assets"]) > 1:
            add(f"{a['share_pct']:.0f}% ada di {a['symbol']}", f"Kalau {a['symbol']} turun 20%, total lo turun sekitar {a['share_pct'] * 0.2:.0f}% cuma dari situ, belum termasuk perp.", "amber")
        if p["cash"] > 0 and p["cash"] / p["total"] < 0.05:
            add("Kas hampir habis", f"Kas dan margin tinggal {t.usd(p['cash'])}, {p['cash'] / p['total'] * 100:.0f}% dari total. Ruang buat nambah di zona DCA tipis.", "amber")
    if p["exposure_pct"] is not None and p["exposure_pct"] > 120:
        add(f"Paparan {p['exposure_pct']:.0f}% dari modal", f"Karena perp, turun 20% di semua koin berarti rugi sekitar {t.usd(abs(p['drop_20']))}, lebih besar dari 20% modal lo.", "red")
    for a in p["assets"][:4]:
        if a["pnl_pct"] is not None and abs(a["pnl_pct"]) >= 5:
            under = a["pnl_pct"] < 0
            text = (f"Harga {t.price(a['price'])}, modal rata-rata {t.price(a['avg'])}. " + (f"Butuh naik {(a['avg'] / a['price'] - 1) * 100:.0f}% buat balik modal." if under else f"Harga bisa turun {(1 - a['avg'] / a['price']) * 100:.0f}% sebelum balik ke modal."))
            add(f"{a['symbol']} {abs(a['pnl_pct']):.0f}% di {'bawah' if under else 'atas'} modal", text, "neutral" if under else "green")
    return out


def build(db: Path) -> dict:
    address, manual = load(db)
    out = dict(kind="port", ts=int(time.time()), configured=bool(address or manual), wallet=address[:6] + "…" + address[-4:] if address else None,
               wallet_ok=None, manual=[r for r in manual if r["place"] != HL_COST], hl_costs=[r for r in manual if r["place"] == HL_COST])
    jobs = dict(perps=t.perps)
    if address:
        jobs.update(wallet=lambda: wallet(address), spot=spot_prices)
    d = t.panels(jobs)
    if d["perps"] is None:
        raise ConnectionError("harga nggak kebaca")
    w = d.get("wallet") if d.get("spot") is not None else None
    if address:
        out["wallet_ok"] = w is not None
    out.update(combine(dict(w, perps=[dict(p) for p in w["perps"]]) if w else None, manual, d["perps"], d.get("spot") or {}))
    out.update(history=(w or {}).get("history") or {}, unified=(w or {}).get("unified"), mismatch=mismatch(out), reads=reads(out))
    return out


def as_text(d: dict) -> str:
    pc = lambda v: "–" if v is None else f"{v:+.1f}%"  # noqa: E731
    money = lambda v: "–" if v is None else f"{'-' if v < 0 else ''}{t.usd(abs(v))}"  # noqa: E731
    when = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(d["ts"]))
    if not d["configured"]:
        return f"# Portofolio, {when}\n\nBelum ada isinya. Sambungkan wallet atau catat posisi di tab Terminal, kode PORT."
    L = [f"# Portofolio {money(d['total'])} ({pc(d['change_24h_pct'])} 24 jam), {when}", ""]
    if d["wallet_ok"] is False:
        L += ["PERINGATAN: wallet Hyperliquid gagal dibaca, total ini belum termasuk isinya.", ""]
    L += [f"- P&L belum direalisasi {money(d['pnl'])}, kas dan margin {money(d['cash'])}, vault {money(d['vaults'])}",
          f"- Paparan kripto {money(d['exposure'])}. Kalau semua turun 20%: {money(d['drop_20'])}", "", "aset | nilai | porsi | harga | modal | P&L"]
    L += [f"{a['symbol']} | {money(a['value'])} | {a['share_pct'] or 0:.0f}% | {t.price(a['price'])} | {t.price(a['avg'])} | {pc(a['pnl_pct'])}" for a in d["assets"]]
    if d["perps"]:
        L += ["", "perp | nilai | entry | harga | P&L | likuidasi"]
        L += [f"{p['symbol']} {p['side']} {p['leverage']}x | {money(p['value'])} | {t.price(p['entry'])} | {t.price(p['mark'])} | {money(p['pnl'])} | {t.price(p['liq'])}" for p in d["perps"]]
    if d["reads"]:
        L += ["", "## Bacaan (aturan tetap)"] + [f"- {r['title']}. {r['text']}" for r in d["reads"]]
    return "\n".join(L)
