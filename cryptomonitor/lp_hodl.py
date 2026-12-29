"""LPH di tab Terminal: LP lo dibanding kalau tokennya didiemin aja. Read-only.

Buat tiap posisi yang sudah ditutup, jumlah token yang masuk dan keluar dibandingin di harga yang sama, yaitu harga waktu keluar:
  rugi harga   = (token keluar - token masuk) x harga keluar
  LP vs HODL   = fee + rugi harga
  gerak harga  = token masuk x (harga keluar - harga masuk)
Solana dari API publik Meteora, EVM dari database wallet finder di komputer yang sama. Alamat wallet nggak pernah ikut keluar dari sini.
"""

from __future__ import annotations

import random
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
from urllib.parse import quote

from . import desk_jobs
from . import terminal as t
from .lib import connect

METEORA = "https://dlmm.datapi.meteora.ag"
SOL = "So11111111111111111111111111111111111111112"
DOLLARS = {"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", "Es9vMFrzaCERmJfrF4H2FYD9aW2FoQbE5oY5Lqo2zsoC"}
WINDOWS = (30, 90, 365)
MAX_POOLS, MAX_PAGES, WAIT = 120, 4, 35
HELD = [(6, "Di bawah 6 jam"), (24, "6 sampai 24 jam"), (168, "1 sampai 7 hari"), (float("inf"), "Lebih dari seminggu")]
ENOUGH = 20


# ---------- Hitungan ----------
def score(ins: tuple, outs: tuple, fees: tuple, end: tuple, dep: float) -> dict:
    """ins/outs/fees = jumlah (token X, token Y), end = harga dolar keduanya waktu keluar, dep = nilai dolar waktu masuk."""
    worth = lambda q: q[0] * end[0] + q[1] * end[1]  # noqa: E731
    il, fee = worth(outs) - worth(ins), worth(fees)
    return dict(dep=dep, fee=fee, il=il, edge=fee + il, hodl=worth(ins) - dep, pnl=worth(outs) + fee - dep)


def meteora_position(p: dict, pool: dict) -> dict | None:
    """Satu posisi tertutup dari Meteora. None kalau angkanya kurang."""
    get = lambda part, tok, key: t.num(((p.get(part) or {}).get(tok) or {}).get(key)) or 0.0  # noqa: E731
    amount = lambda part: (get(part, "tokenX", "amount"), get(part, "tokenY", "amount"))  # noqa: E731
    ins, outs, fees, dep = amount("allTimeDeposits"), amount("allTimeWithdrawals"), amount("allTimeFees"), get("allTimeDeposits", "total", "usd")
    if dep <= 0 or not p.get("closedAt") or not any(outs):
        return None
    out_usd, out_sol = get("allTimeWithdrawals", "total", "usd"), get("allTimeWithdrawals", "total", "sol")

    def end(i, tok, mint):
        if outs[i] > 0 and (usd := get("allTimeWithdrawals", tok, "usd")) > 0:
            return usd / outs[i]
        if mint in DOLLARS:
            return 1.0
        return out_usd / out_sol if mint == SOL and out_usd and out_sol else None

    x, y = end(0, "tokenX", pool.get("tokenXMint")), end(1, "tokenY", pool.get("tokenYMint"))
    low, high, bound = t.num(p.get("minPrice")), t.num(p.get("maxPrice")), False
    # Kalau satu token habis dan harganya nggak ketahuan, harganya minimal setinggi ujung range. Rugi harganya jadi angka minimal.
    if x is None and y and high:
        x, bound = y * high, ins[0] > 0
    if y is None and x and low:
        y, bound = x / low, ins[1] > 0
    if x is None or y is None:
        return None
    return dict(score(ins, outs, fees, (x, y), dep), chain="Solana", pool=pool["poolAddress"], pair=f"{pool.get('tokenX') or '?'}/{pool.get('tokenY') or '?'}",
                opened=int(p["createdAt"]), closed=int(p["closedAt"]), bound=bound)


def evm_position(events: list, pos: dict) -> dict | None:
    """Kejadian LP satu posisi, urut waktu, semua sudah ada harganya."""
    ins, outs, fees, dep, last = [0.0, 0.0], [0.0, 0.0], [0.0, 0.0], 0.0, None
    for e in events:
        if e["v_state"] != 1 or e["u0"] is None or e["u1"] is None:
            return None
        kind, a, f = e["kind"], (e["a0"] or 0, e["a1"] or 0), (e["f0"] or 0, e["f1"] or 0)
        add = kind == "inc" or kind == "v4" and int(e["delta"]) > 0
        if add:
            dep += a[0] * e["u0"] + a[1] * e["u1"]
        if add or kind == "col" or kind == "v4" and int(e["delta"]) < 0:
            side = ins if add else outs
            side[0] += a[0]
            side[1] += a[1]
        if kind != "dec":
            fees[0] += f[0]
            fees[1] += f[1]
        last = (e["u0"], e["u1"])
    if dep <= 0 or not last or not any(outs):
        return None
    return dict(score(ins, outs, fees, last, dep), chain=pos["chain"], pool=pos["pool"], pair=pos["pair"], opened=pos["open_ts"], closed=pos["close_ts"], bound=False)


# ---------- Ambil data ----------
def meteora(wallet: str, since: float) -> dict:
    who, pools, page, more = quote(wallet, safe=""), [], 1, False
    while page <= 5:
        d = t.get(f"{METEORA}/portfolio?user={who}&page={page}&page_size=50")
        rows = d.get("pools") or []
        pools += [r for r in rows if (t.num(r.get("lastClosedAt")) or 0) >= since]
        # Urutannya dari yang paling baru ditutup.
        if not d.get("hasNext") or not rows or (t.num(rows[-1].get("lastClosedAt")) or 0) < since:
            break
        page += 1
    else:
        more = True
    more, pools = more or len(pools) > MAX_POOLS, pools[:MAX_POOLS]
    open_ = t.get(f"{METEORA}/portfolio/open?user={who}&page=1&page_size=50")

    def one(pool):
        rows, n, left = [], 1, False
        while True:
            d = t.get(f"{METEORA}/positions/{pool['poolAddress']}/pnl?user={who}&status=closed&page={n}&page_size=100")
            rows += d.get("positions") or []
            if not d.get("hasNext"):
                return pool, rows, left
            n += 1
            if n > MAX_PAGES:
                return pool, rows, True

    out, skipped, failed = [], 0, 0
    with ThreadPoolExecutor(6) as ex:
        for f in [ex.submit(one, p) for p in pools]:
            try:
                pool, rows, left = f.result()
            except Exception:
                failed += 1
                continue
            more = more or left
            for r in rows:
                if (t.num(r.get("closedAt")) or 0) >= since:
                    got = meteora_position(r, pool)
                    out.append(got) if got else None
                    skipped += got is None
    if pools and failed == len(pools):
        raise ConnectionError("rincian posisi Meteora gagal")
    return dict(rows=out, skipped=skipped, failed=failed, more=more, open=int(open_.get("totalPositions") or 0))


def finder(path: Path, owners: list[str], since: float, chain: str) -> dict:
    conn = sqlite3.connect(f"file:{quote(str(path))}?mode=ro", uri=True, timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        cols = lambda table: {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}  # noqa: E731
        ev, ps = cols("events"), cols("positions")
        key = "pos_key" if "pos_key" in ev and "pos_key" in ps else "token_id"
        kind = "kind" if "kind" in ev else "'v4' AS kind"
        name = {r["addr"].lower(): r["symbol"] for r in conn.execute("SELECT addr, symbol FROM tokens")}
        coins = {r["id"]: "/".join(name.get((r[c] or "").lower()) or "?" for c in ("c0", "c1")) for r in conn.execute("SELECT id, c0, c1 FROM pools")}
        marks = ",".join("?" * len(owners))
        rows = conn.execute(f"SELECT {key} AS k, pool, open_ts, close_ts, minted, valued, launch FROM positions WHERE LOWER(owner) IN ({marks})", owners).fetchall()
        out, skipped = [], 0
        for p in rows:
            if not p["close_ts"] or p["close_ts"] < since:
                continue
            events = conn.execute(f"SELECT delta, {kind}, v_state, a0, a1, f0, f1, u0, u1 FROM events WHERE {key}=? ORDER BY block, log_index", (p["k"],)).fetchall()
            ok = p["minted"] and p["valued"] and not p["launch"]
            got = evm_position(events, dict(chain=chain, pool=p["pool"], pair=coins.get(p["pool"], "?"), open_ts=p["open_ts"], close_ts=p["close_ts"])) if ok else None
            out.append(got) if got else None
            skipped += got is None
        return dict(rows=out, skipped=skipped, failed=0, more=False, open=sum(not p["close_ts"] for p in rows))
    finally:
        conn.close()


# ---------- Ringkasan ----------
def total(rows: list[dict]) -> dict:
    s = {k: sum(r[k] for r in rows) for k in ("dep", "fee", "il", "edge", "hodl", "pnl")}
    return dict(s, n=len(rows), edge_pct=s["edge"] / s["dep"] * 100 if s["dep"] else None, win=sum(r["edge"] > 0 for r in rows) / len(rows) * 100 if rows else None)


def sureness(rows: list[dict], rounds: int = 2000) -> dict | None:
    """Kisaran 90% buat LP vs HODL. Diacak per pool, karena posisi di pool yang sama nasibnya mirip."""
    pools: dict = {}
    for r in rows:
        a = pools.setdefault((r["chain"], r["pool"]), [0.0, 0.0])
        a[0] += r["edge"]
        a[1] += r["dep"]
    v = list(pools.values())
    if len(rows) < ENOUGH or len(v) < 5:
        return None
    rng, got = random.Random(11), []
    for _ in range(rounds):
        pick = rng.choices(v, k=len(v))
        got.append(sum(x[0] for x in pick) / sum(x[1] for x in pick) * 100)
    got.sort()
    return dict(low=got[int(rounds * 0.05)], high=got[int(rounds * 0.95) - 1], pools=len(v))


def setup(db: Path) -> dict:
    """Alamat dan lokasi database, dari Setting di desk."""
    from .briefing_data import get_settings
    from .lib import load_config
    from .terminal_bridge import discover_paths

    conn = connect(db)
    try:
        s = get_settings(conn, load_config())
    finally:
        conn.close()
    sol = [w.strip() for w in [s.get("dlmm_wallet") or "", *(s.get("solana_fleet_wallets") or "").replace("\n", ",").split(",")] if w.strip()]
    evm = [w.strip().lower() for w in (s.get("evm_lp_wallet") or "").replace("\n", ",").split(",") if w.strip()]
    return dict(sol=list(dict.fromkeys(sol)), evm=evm, paths=lambda: discover_paths(s))


def summarize(rows: list[dict], parts: dict, days: int) -> dict:
    pools: dict = {}
    for r in rows:
        pools.setdefault((r["chain"], r["pool"]), []).append(r)
    by_pool = sorted((dict(total(v), chain=c, pair=v[0]["pair"], hours=median((r["closed"] - r["opened"]) / 3600 for r in v), last=max(r["closed"] for r in v)) for (c, _), v in pools.items()), key=lambda r: r["edge"])
    held, floor = [], 0.0
    for top, label in HELD:
        v = [r for r in rows if floor <= (r["closed"] - r["opened"]) / 3600 < top]
        floor = top
        if v:
            held.append(dict(total(v), label=label))
    run, line = 0.0, []
    for r in sorted(rows, key=lambda r: r["closed"]):
        run += r["edge"]
        line.append(dict(ts=r["closed"], v=run))
    out = dict(kind="lph", ts=int(time.time()), days=days, windows=WINDOWS, total=total(rows) if rows else None, sure=sureness(rows), chains=[dict(total(v), label=c) for c in ("Solana", "Robinhood", "Elysium") if (v := [r for r in rows if r["chain"] == c])],
               pools=by_pool, held=held, line=line[:: max(1, len(line) // 300)] + (line[-1:] if len(line) > 300 else []), bound=sum(r["bound"] for r in rows), parts=parts,
               skipped=sum(p.get("skipped", 0) for p in parts.values()), open=sum(p.get("open", 0) for p in parts.values()))
    return dict(out, reads=reads(out))


def build(db: Path, arg: str = "") -> dict | None:
    try:
        days = int(arg or 90)
    except ValueError:
        return None
    if days not in WINDOWS:
        return None
    since, me = time.time() - days * t.DAY, setup(db)
    jobs, parts, rows = {}, {}, []
    for i, w in enumerate(me["sol"]):
        jobs[f"Solana {i + 1}" if len(me["sol"]) > 1 else "Solana"] = lambda w=w: t.cache(f"lph:{w}:{days}", 1800, lambda: meteora(w, since), "Meteora posisi")

    def local(key, chain):
        def read():
            path = me["paths"]().get(key)
            return finder(Path(path), me["evm"], since, chain) if path else None
        # Folder yang izinnya ditahan macOS bisa nyangkut selamanya, jadi dikasih batas waktu.
        return lambda: desk_jobs.bounded(("lph", key, days), read, 8)

    if me["evm"]:
        jobs["Robinhood"], jobs["Elysium"] = local("rh_wallet_db", "Robinhood"), local("elysium_wallet_db", "Elysium")
    started = {k: desk_jobs.start(("lph-part", str(db), k, days), fn) for k, fn in jobs.items()}
    stop = time.monotonic() + WAIT
    for k, job in started.items():
        try:
            d = desk_jobs.result(job, stop - time.monotonic())
        except TimeoutError:
            parts[k] = dict(state="lambat")
        except Exception:
            parts[k] = dict(state="gagal")
        else:
            parts[k] = dict(state="kosong") if d is None else dict({a: b for a, b in d.items() if a != "rows"}, state="ok", n=len(d["rows"]))
            rows += d["rows"] if d else []
    return dict(summarize(rows, parts, days), has=dict(solana=bool(me["sol"]), evm=bool(me["evm"])))


def reads(d: dict) -> list[dict]:
    out, x = [], d["total"]
    add = lambda title, text, tone="neutral": out.append(dict(title=title, text=text, tone=tone))  # noqa: E731
    if not x:
        return out
    cash = lambda v: ("-" if v < 0 else "+") + t.usd(abs(v))  # noqa: E731
    better, s = x["edge"] > 0, d["sure"]
    sure = "Contohnya masih sedikit, jadi belum bisa disimpulin." if not s else f"Kisaran wajarnya {s['low']:+.1f}% sampai {s['high']:+.1f}% dari modal, " + (
        "jadi kemungkinan besar bukan cuma hoki." if s["low"] > 0 else "jadi ruginya konsisten." if s["high"] < 0 else "masih nyebrang nol, jadi bisa aja kebetulan.")
    firm = s and (s["low"] > 0 or s["high"] < 0)
    add(f"LP {'menang' if better else 'kalah'} {t.usd(abs(x['edge']))} dari HODL", f"Fee {cash(x['fee'])}, rugi harga {cash(x['il'])}. {sure}", ("green" if better else "red") if firm else "neutral")
    if x["fee"] > 0 and x["il"] < 0:
        add(f"Tiap $1 rugi harga dibayar fee ${x['fee'] / -x['il']:.2f}", "Di atas $1 berarti LP ngalahin megang tokennya." if better else "Harus di atas $1 biar LP lebih untung dari megang tokennya.")
    if abs(x["hodl"]) > 1.5 * abs(x["edge"]):
        add("Hasil lo lebih ditentuin arah harga", f"Gerak harga token nyumbang {cash(x['hodl'])}, sedangkan LP-nya sendiri {cash(x['edge'])}.", "amber" if x["hodl"] < 0 else "neutral")
    if len(d["pools"]) > 2 and d["pools"][0]["edge"] < 0:
        p = d["pools"][0]
        add(f"Pool yang paling ngerugiin: {p['pair']}", f"{cash(p['edge'])} dibanding HODL dari {p['n']} posisi.", "red")
    good = [h for h in d["held"] if h["n"] >= ENOUGH]
    if len(good) > 1:
        a, b = max(good, key=lambda h: h["edge_pct"]), min(good, key=lambda h: h["edge_pct"])
        add(f"Paling bagus: {a['label'].lower()}", f"{a['edge_pct']:+.1f}% dari modal, dibanding {b['edge_pct']:+.1f}% buat {b['label'].lower()}. Ini pola di masa lalu, bukan bukti lama pegangnya yang bikin untung.")
    return out


def as_text(d: dict) -> str:
    money = lambda v: ("-" if v < 0 else "+") + t.usd(abs(v))  # noqa: E731
    L = [f"# LP vs HODL, posisi yang ditutup {d['days']} hari terakhir", ""]
    if not d["total"]:
        why = [f"{k}: {p['state']}" for k, p in d["parts"].items()]
        return "\n".join(L + ["Belum ada posisi yang bisa dihitung.", *why])
    L += ["kelompok | posisi | modal masuk | fee | rugi harga | LP vs HODL | % modal | gerak harga"]
    row = lambda name, x: f"{name} | {x['n']} | {t.usd(x['dep'])} | {money(x['fee'])} | {money(x['il'])} | {money(x['edge'])} | {x['edge_pct']:+.2f}% | {money(x['hodl'])}"  # noqa: E731
    L += [row("Semua", d["total"]), *(row(c["label"], c) for c in d["chains"]), *(row(h["label"], h) for h in d["held"]), "", "## Per pool"] + [row(f"{p['chain']} {p['pair']}", p) for p in d["pools"][:30]]
    L += ["", f"Dilewat {d['skipped']} posisi yang datanya kurang. {d['open']} posisi masih terbuka dan belum dihitung. {d['bound']} posisi pakai batas minimal rugi harga."]
    if d["reads"]:
        L += ["", "## Bacaan"] + [f"- {r['title']}. {r['text']}" for r in d["reads"]]
    return "\n".join(L)
