"""Mesin analisa & harness buat The Wire (halaman utama :8800).

Murni: nggak ada I/O kecuali `probe_services`. Semua kalimat lahir dari angka di snapshot,
jadi tiap kesimpulan bisa ditelusuri lewat `basis`. Sinyal yang datanya kosong dilewat,
bukan ditebak. Aturan DCA v2 cuma dibaca, nggak pernah diubah oleh skor makro di sini.
"""

from __future__ import annotations

import os
import re
import socket
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.parse import urlsplit

from cryptomonitor.venue_safety import MARKET_BORROW_APY_WARN, MARKET_UTIL_WARN

SEVERITY = {"critical": 0, "warning": 1, "info": 2}

# (id, nama, port, fungsi). Port mac-terminal ikut env yang sama dengan repo-nya.
SERVICES = (
    ("lp", "LP Terminal", 8899, "Eksekusi LP 4 chain"),
    ("rh", "RH Wallet Finder", 8501, "Indexer wallet LP Robinhood Chain"),
    ("elysium", "Elysium Wallet Finder", 8502, "Indexer wallet LP Elysium"),
    ("fund", "Fund & IPS", 7799, "Net worth dan batas alokasi"),
    ("saku", "Saku", 3456, "Pengeluaran harian"),
    ("mac", "Mac Terminal", None, "Remote dan Ops Deck Mac mini"),
)


def _n(v: Any) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v) if v == v and abs(v) != float("inf") else None


def _usd(v: float | None) -> str:
    if v is None:
        return "–"
    return f"${v:,.0f}" if abs(v) >= 1000 else f"${v:,.2f}"


def _musd(v: float) -> str:
    return f"{'+' if v >= 0 else '-'}${abs(v):,.0f} jt"


def _section(s: dict, name: str) -> Any:
    return ((s.get("sections") or {}).get(name) or {}).get("data")


# --------------------------------------------------------------------------
# Posisi & zona
# --------------------------------------------------------------------------

def holdings_view(s: dict, tape: dict) -> list[dict]:
    """Empat aset hold, jarak zona dihitung ulang dari harga live kalau ada."""
    out = []
    coins = (s.get("conclusions") or {}).get("coins") or {}
    for sym in ("BTC", "HYPE", "SOL", "NVDA"):
        h = (s.get("nvda") if sym == "NVDA" else (s.get("holdings") or {}).get(sym)) or {}
        live = tape.get(sym) or {}
        # Feed yang baru lewat TTL tetap lebih baru daripada desk yang jalan tiap 6 jam.
        newer = (_n(live.get("as_of")) or 0) >= (_n(s.get("generated_at")) or 0)
        fresh = _n(live.get("value")) if newer or not live.get("stale") else None
        price = fresh or _n(h.get("price")) or _n(live.get("value"))
        if price is None:
            continue
        zones = []
        for i, key in enumerate(("dca_zone_1", "dca_zone_2"), 1):
            z = h.get(key) or {}
            lo, hi = _n(z.get("low")), _n(z.get("high"))
            if lo is None or hi is None:
                continue
            zones.append(dict(
                n=i, low=lo, high=hi, label=z.get("label"),
                inside=lo <= price <= hi,
                dist_pct=0.0 if lo <= price <= hi else round(((hi if price > hi else lo) / price - 1) * 100, 1),
            ))
        inside = next((z for z in zones if z["inside"]), None)
        above = [z for z in zones if price > z["high"]]
        if inside:
            where = f"Di dalam Zona {inside['n']}"
        elif above:
            near = max(above, key=lambda z: z["high"])
            where = f"{near['dist_pct']:+.1f}% ke Zona {near['n']}"
        else:
            where = "Di bawah semua zona" if zones else None
        level = lambda key: _n((h.get(key) or {}).get("price"))  # noqa: E731
        verdict = coins.get(sym) or {}
        out.append(dict(
            symbol=sym, price=price, live=fresh is not None,
            desk_price=_n(h.get("price")),
            change_24h=_n(live.get("change_pct")) if fresh is not None else _n(h.get("change_24h")),
            change_7d=_n(h.get("change_7d")), drawdown_pct=_n(h.get("drawdown_pct")),
            mult=_n(h.get("v2_mult")) if sym in ("BTC", "HYPE") else None,
            invalidated=bool(h.get("invalidated")), market_pct=_n(h.get("market_pct")),
            cycle=h.get("cycle_zone"), reversal=h.get("rev_label"),
            rsi=_n(h.get("rsi14")), vol_20d=_n(h.get("vol_20d")),
            sma20=_n(h.get("sma20")), sma50=_n(h.get("sma50")),
            zones=zones, where=where, risk=level("risk_line"), reclaim=level("reclaim_level"),
            badge=verdict.get("badge"), tone=verdict.get("tone"), action=verdict.get("action"),
        ))
    return out


# --------------------------------------------------------------------------
# Pendorong makro
# --------------------------------------------------------------------------

def drivers(s: dict, x: dict, held: dict[str, dict]) -> list[dict]:
    """Tujuh pendorong. dir: +1 mendukung risiko, -1 menekan, 0 netral, None belum ada data."""
    bond, tape = s.get("bond_regime") or {}, x["tape"]
    val = lambda k: _n((tape.get(k) or {}).get("value"))  # noqa: E731
    btc, etf = held.get("BTC") or {}, _section(s, "etf") or {}
    rows: list[dict] = []

    def add(key, name, value, direction, read, short):
        rows.append(dict(key=key, name=name, value=value, dir=direction, read=read, short=short))

    # Ambang yield & VIX sama dengan evaluate_bond_regime.
    y, bps = val("TNX") or _n(bond.get("us10y")), _n(bond.get("us10y_5d_bps"))
    if y is None:
        add("rates", "Yield US 10Y", None, None, "Belum ada data", "")
    else:
        d = -1 if y >= 4.5 or (bps or 0) >= 20 else 1 if (bps or 0) <= -15 or y <= 4.1 else 0
        add("rates", "Yield US 10Y", f"{y:.2f}%", d,
            {-1: "Ambang stres 4.50% terlewati" if y >= 4.5 else "Naik cepat dalam 5 hari",
             0: "Di bawah ambang stres 4.50%", 1: "Longgar, mendukung aset berisiko"}[d],
            {-1: "yield tinggi", 0: "", 1: "yield yang longgar"}[d])

    dx = _n(bond.get("dxy_5d_pct"))
    d = None if dx is None else -1 if dx >= 1 else 1 if dx <= -1 else 0
    add("dollar", "Dolar (DXY)", None if val("DXY") is None else f"{val('DXY'):.1f}", d,
        "Belum ada data" if dx is None else f"{dx:+.1f}% dalam 5 hari",
        {-1: "dolar yang menguat", 1: "dolar yang melemah"}.get(d, ""))

    vix = val("VIX")
    d = None if vix is None else -1 if vix >= 25 else 1 if vix < 16 else 0
    add("vix", "Volatilitas saham (VIX)", None if vix is None else f"{vix:.1f}", d,
        {None: "Belum ada data", -1: "Pasar saham panik", 0: "Normal", 1: "Pasar saham tenang"}[d],
        {-1: "VIX tinggi", 1: "VIX yang tenang"}.get(d, ""))

    st = val("STABLE_7D")
    d = None if st is None else -1 if st <= -0.3 else 1 if st >= 0.3 else 0
    add("liquidity", "Suplai stablecoin 7 hari", None if st is None else f"{st:+.2f}%", d,
        {None: "Belum ada data", -1: "Dana keluar dari kripto", 0: "Datar", 1: "Dana masuk ke kripto"}[d],
        {-1: "suplai stablecoin yang menyusut", 1: "suplai stablecoin yang tumbuh"}.get(d, ""))

    f5 = _n(etf.get("trailing_5d_m"))
    d = None if f5 is None else -1 if f5 <= -500 else 1 if f5 >= 500 else 0
    add("etf", "ETF BTC 5 hari", None if f5 is None else _musd(f5), d,
        {None: "Belum ada data", -1: "Institusi jualan", 0: "Belum ada arah kuat", 1: "Institusi beli"}[d],
        {-1: "arus keluar ETF", 1: "arus masuk ETF"}.get(d, ""))

    p, a, b = btc.get("price"), btc.get("sma20"), btc.get("sma50")
    d = None if None in (p, a, b) else 1 if p > a and p > b else -1 if p < a and p < b else 0
    add("trend", "Tren BTC", _usd(p) if p else None, d,
        {None: "Belum ada data", 1: "Di atas rata-rata 20 dan 50 hari", -1: "Di bawah rata-rata 20 dan 50 hari",
         0: "Di antara rata-rata 20 dan 50 hari"}[d],
        {-1: "tren BTC yang masih turun", 1: "tren BTC yang naik"}.get(d, ""))

    apr = val("HL_BTC_FUNDING")
    d = None if apr is None else -1 if apr >= 25 else 1 if apr < 0 else 0
    add("leverage", "Funding BTC setahun", None if apr is None else f"{apr:.1f}%", d,
        {None: "Belum ada data", -1: "Long terlalu ramai", 0: "Wajar", 1: "Short yang bayar"}[d],
        {-1: "long yang terlalu ramai", 1: "funding negatif"}.get(d, ""))
    return rows


def stance(rows: list[dict]) -> dict:
    """Skor transparan: jumlah arah pendorong. Heuristik, bukan sinyal yang di-backtest."""
    known = [r for r in rows if r["dir"] is not None]
    neg = [r["short"] for r in known if r["dir"] < 0]
    pos = [r["short"] for r in known if r["dir"] > 0]
    score = len(pos) - len(neg)
    join = lambda v: " dan ".join(v[:2])  # noqa: E731
    base = dict(score=score, available=len(known), total=len(rows), against=len(neg), support=len(pos))
    if len(known) < 4:
        return dict(base, key="unknown", label="Data belum cukup",
                    headline="Data makro belum cukup buat baca arah pasar.")
    key, label = (
        ("defensive", "Defensif") if score <= -3 else ("cautious", "Hati-hati") if score < 0
        else ("neutral", "Netral") if score == 0 else ("constructive", "Konstruktif") if score < 3
        else ("risk_on", "Risk-on")
    )
    if neg and pos:
        lead, other = (neg, pos) if score <= 0 else (pos, neg)
        verb = "menekan pasar, ditahan" if score <= 0 else "mendukung pasar, dibebani"
        headline = f"{join(lead)} {verb} {join(other)}."
    elif neg:
        headline = f"{join(neg)} menekan pasar tanpa penahan yang jelas."
    elif pos:
        headline = f"{join(pos)} mendukung pasar tanpa tekanan berarti."
    else:
        headline = "Nggak ada pendorong yang dominan hari ini."
    return dict(base, key=key, label=label, headline=headline[0].upper() + headline[1:])


# --------------------------------------------------------------------------
# Venue
# --------------------------------------------------------------------------

def venues_view(s: dict) -> list[dict]:
    """Pisahkan alarm yang didukung data on-chain dari alarm yang cuma bersumber headline."""
    vs = s.get("venue_safety") or {}
    peg = _n(vs.get("usdc_price"))
    out = []
    for v in vs.get("venues") or []:
        tvl = v.get("tvl") or {}
        chg = _n(tvl.get("chg_1d_pct"))
        util = _n((v.get("vault") or {}).get("utilization_pct"))
        hard = bool(tvl.get("tvl_critical") or tvl.get("tvl_warning") or v.get("hacks")
                    or (v.get("news") or {}).get("liquidity_count") or (util is not None and util >= 85)
                    or any(r["utilization_pct"] >= MARKET_UTIL_WARN or r["borrow_apy"] >= MARKET_BORROW_APY_WARN
                           for r in v.get("market") or [])
                    or (peg is not None and abs(peg - 1) >= 0.005))
        items = [i for i in (v.get("news") or {}).get("items") or [] if i.get("title")]
        alarm = v.get("severity") in ("CRITICAL", "WARNING")
        # "Cuma headline" hanya boleh diklaim kalau TVL dan peg memang terbaca normal.
        only_news = alarm and not hard and bool(items) and chg is not None and peg is not None
        out.append(dict(
            name=v.get("name"), status=v.get("status"), severity=v.get("severity"),
            alarm=alarm, headline_only=only_news, action=v.get("action"),
            tvl=_n(tvl.get("tvl_usd")), chg_1d=chg, chg_7d=_n(tvl.get("chg_7d_pct")),
            apy=_n((v.get("vault") or {}).get("apy")),
            flags=((v.get("red_flags") or []) + (v.get("warnings") or []))[:3],
            news=[dict(title=i["title"], url=i.get("link") or i.get("url")) for i in items[:3]],
            market=v.get("market") or [],
            guide=(v.get("red_flag_guide") or [])[:6],
        ))
    return out


def lp_view(s: dict, venues: list[dict]) -> dict:
    """Satu keputusan range. Bond stress menang atas sinyal volatilitas per koin."""
    bond, terms = s.get("bond_regime") or {}, s.get("terminals") or {}
    sol = ((s.get("holdings") or {}).get("SOL") or {}).get("lp_stance")
    macro = bond.get("lp_range_advice")
    label = {"WIDEN RANGE · NO TIGHT DLMM": "Range lebar", "MODERATE RANGE": "Range sedang",
             "NORMAL · RE-RISK OK": "Range normal", "TIGHT OK": "Range sempit boleh"}.get(macro, macro)
    lp, alpha, fund = (terms.get(k) or {} for k in ("lp_terminal", "lp_alpha", "fund"))
    keep = ("trades_n", "win_rate_pct", "payoff_ratio", "expectancy_usd", "worst_loss_pct",
            "recovery_needed_pct", "investor_a_trap", "verdict")
    exp = alpha.get("expectancy") or {}
    pools = _section(s, "pools_solana") or {}
    return dict(
        range=label, macro=macro, vol_signal=sol,
        conflict=bool(bond.get("stress") and sol and "TIGHT" in sol),
        connected=bool(lp.get("connected")), pnl_30d=_n(lp.get("pnl_30d_usd")), trades_30d=lp.get("n_30d"),
        win_rate=_n(lp.get("win_rate_30d")), net_alpha=_n(alpha.get("net_alpha_usd")),
        expectancy={k: exp.get(k) for k in keep} if exp.get("trades_n") else None,
        ips=dict(lp_pct=_n(fund.get("active_lp_pct")), over=bool(fund.get("ips_over_cap")))
        if fund.get("has_balances") else None,
        chains=[{k: c.get(k) for k in ("key", "short", "tvl", "vol_24h", "vol_tvl", "vol_chg_7d", "verdict")}
                for c in _section(s, "chains") or []],
        pools=[{k: p.get(k) for k in ("name", "tvl", "vol_24h", "fee_tvl_24h_pct", "age_hours", "bin_step",
                                       "status", "is_pick", "meteora_url")}
               for p in pools.get("pools") or [] if p.get("status") != "WAIT"][:8],
        pick_count=pools.get("pick_count"),
        unsafe=[v["name"] for v in venues if v["alarm"]],
    )


# --------------------------------------------------------------------------
# Daftar tindakan
# --------------------------------------------------------------------------

def actions(s: dict, x: dict, held: dict[str, dict], venues: list[dict], lp: dict) -> list[dict]:
    out: list[dict] = []

    def add(sev, title, why, do=None, go=None, note=None):
        out.append(dict(severity=sev, title=title, why=why, do=do, go=go, note=note))

    peg = _n((s.get("venue_safety") or {}).get("usdc_price"))
    for v in venues:
        if not v["alarm"]:
            continue
        sev = "critical" if v["severity"] == "CRITICAL" else "warning"
        why = v["flags"][0] if v["flags"] else v["status"]
        if v["headline_only"]:
            add(sev, f"{v['name']}: cek beritanya dulu", why,
                f"Alarm ini cuma dari headline. TVL sehari {v['chg_1d']:+.1f}% dan USDC ${peg:.4f}, belum ada tanda "
                "dana kabur. Baca sumbernya sebelum mutusin tarik dana.", "lp", f"Status mesin: {v['status']}")
        else:
            add(sev, f"{v['name']}: {v['status']}", why, v["action"], "lp")

    for a in s.get("alerts") or []:
        key = str(a.get("key") or "")
        if key.startswith(("venue_safety_", "bond_stress_")):
            continue
        body = str(a.get("body") or "")
        why, _, do = body.rpartition(" — ") if " — " in body else (body, "", "")
        add(str(a.get("severity") or "info").lower(), a.get("title"), why, do or None,
            "tools" if key.startswith("vol_triage") else "pasar")

    bond = s.get("bond_regime") or {}
    if bond.get("stress"):
        extra = " Sinyal volatilitas SOL bilang range sempit aman, tapi bond stress yang dipakai." if lp["conflict"] else ""
        add("warning", "Lebarin range LP, tahan DLMM sempit",
            f"Bond regime lagi stres: {', '.join(bond.get('reasons') or []) or bond.get('label')}.{extra}",
            "Uji lebar range di Tools sebelum buka posisi.", "tools")

    farmer, dlp = x["desk"].get("farmer") or {}, x["desk"].get("lp") or {}
    if farmer.get("requires_attention"):
        add("warning", "1-Bin Farmer butuh dicek", f"{farmer.get('attention_count') or 'Ada'} task minta perhatian.",
            "Buka LP Terminal dan cek task-nya.", "sistem")
    if _n(dlp.get("failures")):
        add("warning", f"{dlp['failures']} transaksi LP gagal dalam 24 jam", "Terbaca dari log LP Terminal.",
            "Cek RPC dan slippage sebelum eksekusi lagi.", "sistem")

    core = s.get("core") or {}
    days = core.get("next_dca_days_away")
    mults = [h for k in ("BTC", "HYPE") if (h := held.get(k)) and h["mult"] is not None]
    if days is not None and mults:
        text = ", ".join(f"{h['symbol']} {0 if h['invalidated'] else h['mult']:g}×" for h in mults)
        when = "hari ini" if days == 0 else "besok" if days == 1 else f"{days} hari lagi"
        add("warning" if days == 0 else "info", f"Tranche DCA {when}: {text}",
            f"Jadwal {core.get('next_dca_date')}. Pengali dari aturan v2 yang dikunci"
            + (", masih estimasi live karena monitor.db kosong." if core.get("available") is False else "."),
            "Hitung pembagian order di Tools.", "tools")
    for h in held.values():
        z = next((z for z in h["zones"] if z["inside"]), None)
        if z and not h["invalidated"]:
            add("info", f"{h['symbol']} ada di Zona {z['n']}",
                f"{_usd(h['price'])}, zona {_usd(z['low'])} sampai {_usd(z['high'])} ({z['label']}).",
                f"Batas risiko {_usd(h['risk'])}." if h["risk"] else None, "pasar")
    return sorted(out, key=lambda a: SEVERITY.get(a["severity"], 2))


# --------------------------------------------------------------------------
# Bacaan silang
# --------------------------------------------------------------------------

def odds_touch(ladders: dict, sym: str, level: float, now: int) -> dict | None:
    """Strike 'touch' terdekat di bawah/sama dengan level, dari event yang paling cepat jatuh tempo."""
    rows = [r for r in ladders.get(sym) or [] if r.get("direction") == "touch" and (r.get("expiry") or 0) > now]
    if not rows:
        return None
    first = min(r["expiry"] for r in rows)
    rows = [r for r in rows if r["expiry"] == first and r["strike"] <= level]
    return max(rows, key=lambda r: r["strike"]) if rows else None


def cross_reads(s: dict, x: dict, held: dict[str, dict], view: dict, now: int) -> list[dict]:
    """Gabungan dua sinyal atau lebih yang nggak kelihatan kalau dibaca sendiri-sendiri."""
    out: list[dict] = []
    tape = x["tape"]
    val = lambda k: _n((tape.get(k) or {}).get("value"))  # noqa: E731

    def add(title, text, *basis):
        out.append(dict(title=title, text=text, basis=list(basis)))

    btc = held.get("BTC") or {}
    if btc.get("mult") is not None and not btc.get("invalidated"):
        if view["key"] in ("defensive", "cautious") and btc["mult"] > 1:
            add("Makro hati-hati nggak membatalkan DCA",
                f"Skor makro {view['score']:+d}, tapi aturan v2 tetap kasih BTC {btc['mult']:g}× karena harganya sudah "
                f"{btc['drawdown_pct'] or 0:.0f}% di bawah puncak. Makro dipakai buat ngatur LP dan cara eksekusi, "
                "bukan buat motong tranche.", "Skor makro", "DCA v2")
        elif view["key"] in ("constructive", "risk_on") and btc["mult"] <= 1:
            add("Pasar enak, tapi bukan waktunya nambah porsi",
                f"Skor makro {view['score']:+d}, sementara DCA v2 cuma {btc['mult']:g}×. Diskon dari puncak belum cukup "
                "dalam buat naikin tranche.", "Skor makro", "DCA v2")

    z1 = next((z for z in btc.get("zones") or [] if z["n"] == 1), None)
    z2 = next((z for z in btc.get("zones") or [] if z["n"] == 2), None)
    ladders = x["predictions"].get("ladders") or {}
    if z1 and btc["price"] > z1["high"] and (hit := odds_touch(ladders, "BTC", z1["high"], now)):
        text = f"Polymarket kasih peluang {hit['probability_pct']:.0f}% BTC nyentuh {_usd(hit['strike'])} (area Zona 1)"
        deep = z2 and odds_touch(ladders, "BTC", z2["high"], now)
        if deep and deep["strike"] < hit["strike"]:
            text += f" dan {deep['probability_pct']:.0f}% buat {_usd(deep['strike'])} (area Zona 2)"
        text += " sebelum event ini jatuh tempo."
        text += (" Limit order di Zona 1 masih masuk akal ditunggu." if hit["probability_pct"] >= 40
                 else " Limit yang dalam kemungkinan besar nggak kena, jadi sisain porsi beli di harga pasar.")
        add("Seberapa mungkin limit lo kena", text, "Polymarket", "Zona DCA")

    c7, st = btc.get("change_7d"), val("STABLE_7D")
    if c7 is not None and st is not None:
        if c7 >= 2 and st <= -0.3:
            add("Harga naik tanpa dana baru",
                f"BTC {c7:+.1f}% seminggu, tapi suplai stablecoin {st:+.2f}%. Kenaikan begini lebih rapuh karena bukan "
                "didorong uang masuk.", "BTC 7 hari", "Stablecoin 7 hari")
        elif c7 <= -2 and st >= 0.3:
            add("Harga turun, amunisi nambah",
                f"BTC {c7:+.1f}% seminggu sementara suplai stablecoin {st:+.2f}%. Ada dana parkir yang belum dipakai beli.",
                "BTC 7 hari", "Stablecoin 7 hari")

    up = _n((x["market"].get("breadth") or {}).get("up_7d_pct"))
    if c7 is not None and up is not None:
        if c7 >= 2 and up < 40:
            add("BTC naik sendirian",
                f"BTC {c7:+.1f}% seminggu, tapi cuma {up:.0f}% koin besar yang ikut naik. Kenaikan sempit begini belum "
                "jadi alasan nambah altcoin atau LP koin kecil.", "BTC 7 hari", "Koin yang naik")
        elif c7 <= -2 and up >= 60:
            add("Altcoin nggak ikut turun",
                f"BTC {c7:+.1f}% seminggu, tapi {up:.0f}% koin besar malah naik. Uangnya pindah ke altcoin, bukan keluar.",
                "BTC 7 hari", "Koin yang naik")

    iv, rv = val("DVOL"), btc.get("vol_20d")
    if iv is not None and rv:
        if iv <= rv * 0.9:
            add("Pasar opsi lebih tenang dari kenyataan",
                f"Volatilitas tersirat {iv:.0f}%, padahal 20 hari terakhir BTC bergerak setara {rv:.0f}%. Jangan pakai "
                "angka tersirat buat nentuin lebar range LP.", "DVOL", "Volatilitas 20 hari")
        elif iv >= rv * 1.2:
            add("Pasar opsi bersiap gerak besar",
                f"Volatilitas tersirat {iv:.0f}% di atas realisasi {rv:.0f}%. Biasanya ada event yang lagi diantisipasi.",
                "DVOL", "Volatilitas 20 hari")

    fng, rsi = val("FNG"), btc.get("rsi")
    if fng is not None and fng <= 20 and btc.get("sma20") and btc["price"] > btc["sma20"]:
        add("Sentimen takut, harga sudah pulih",
            f"Fear & Greed {fng:.0f}, tapi BTC sudah di atas rata-rata 20 hari ({_usd(btc['sma20'])}). Ketakutan "
            "tertinggal dari harga. Sentimen sendirian nggak nambah skor DCA.", "Fear & Greed", "Tren BTC")
    elif fng is not None and fng >= 75 and rsi and rsi >= 70:
        add("Euforia dan harga sama-sama panas",
            f"Fear & Greed {fng:.0f} dan RSI {rsi:.0f}. Jangan ngejar harga, tunggu pullback ke zona.",
            "Fear & Greed", "RSI 14")

    ihsg = s.get("ihsg") or {}
    fx, ready = ihsg.get("usdidr") or {}, ihsg.get("readiness") or {}
    dist = _n(fx.get("dist_52w_hi_pct"))
    if dist is not None and dist >= -1.5 and _n(fx.get("price")):
        flow = (ihsg.get("foreign_flow") or {}).get("tone")
        tail = " Berita arus asing mulai positif, tapi rupiah belum ikut mengonfirmasi." if flow == "green" else ""
        add("Rupiah masih jadi penghalang IHSG",
            f"USD/IDR Rp {fx['price']:,.0f}, tinggal {abs(dist):.1f}% dari titik terlemah 52 minggu. Skor masuk lagi "
            f"{ready.get('score', 0)}/5.{tail}", "USD/IDR", "Skor IHSG")
    return out[:6]


# --------------------------------------------------------------------------
# Agenda, berita, harness
# --------------------------------------------------------------------------

def agenda(s: dict, now: int) -> list[dict]:
    macro = _section(s, "macro") or {}
    out = []
    for impact, key in (("Tinggi", "red"), ("Sedang", "medium")):
        for e in macro.get(key) or []:
            ts = _n(e.get("ts_utc"))
            if ts is None or ts < now:
                continue
            sc = e.get("scenario") or {}
            out.append(dict(ts=int(ts), when=e.get("when_local"), title=e.get("title"), impact=impact,
                            forecast=e.get("forecast"), previous=e.get("previous"),
                            above=sc.get("above"), below=sc.get("below")))
    out.sort(key=lambda e: e["ts"])
    return out[:8]


MINE = (
    ("BTC", r"\b(btc|bitcoin)\b", "Posisi BTC"),
    ("HYPE", r"\b(hype|hyperliquid)\b", "Posisi HYPE"),
    ("SOL", r"\b(sol|solana)\b", "Posisi SOL"),
    ("NVDA", r"\b(nvda|nvidia)\b", "Posisi NVDA"),
    ("IDX", r"\b(ihsg|jkse|rupiah|indonesia|bbca|bmri|bbri|asii|untr|ptba)\b", "Saham IDX"),
    ("VENUE", r"\b(kamino|hyperlend|bybit|rockawayx)\b", "Tempat simpan dana"),
    ("LP", r"\b(meteora|elysium|robinhood chain|dlmm|uniswap)\b", "Area LP"),
    ("STABLE", r"\b(usdc|usdg|usdt|stablecoins?|depeg)\b", "Stablecoin"),
    ("MACRO", r"\b(fed|fomc|powell|cpi|pce|payrolls?|treasur(y|ies)|yields?|rate (cut|hike)s?|tariffs?|recession)\b",
     "Pendorong makro"),
)


def tag_news(news: list[dict]) -> list[dict]:
    """Tandai berita yang nyentuh posisi, venue, atau pendorong makro user."""
    return [dict(r, mine=[label for _, pat, label in MINE if re.search(pat, r["title"], re.I)][:3]) for r in news]


def checks(s: dict, x: dict, held: dict[str, dict], now: int) -> list[dict]:
    """Harness kualitas data: feed, umur desk, dan konsistensi antar-sumber."""
    out: list[dict] = []

    def add(name, status, detail, fix=None):
        out.append(dict(name=name, status=status, detail=detail, fix=fix))

    h = x["health"]
    off = [k for k, r in h["sources"].items() if r["status"] != "live"]
    add("Feed publik", "ok" if not off else "warn" if h["live"] >= h["total"] * 0.7 else "fail",
        f"{h['live']} dari {h['total']} live" + (f". Bermasalah: {', '.join(off[:5])}" if off else ""),
        "Dicoba ulang otomatis dengan jeda bertahap." if off else None)

    if not s:
        add("Data desk", "warn", "Belum siap, biasanya perlu sekitar satu menit setelah server nyala.",
            "Kalau nggak muncul juga, tekan Sinkron ulang desk.")
        return out
    age = max(0, now - int(_n(s.get("generated_at")) or 0))
    limit = (_n(s.get("refresh_hours")) or 6) * 3600
    add("Data desk", "ok" if age <= limit * 1.25 else "warn", f"Umur {age // 3600} jam {age % 3600 // 60} menit",
        None if age <= limit * 1.25 else "Tekan Sinkron ulang desk.")
    bad = [k for k, r in (s.get("sections") or {}).items() if r.get("error")]
    if s.get("sections"):
        add("Bagian desk", "warn" if bad else "ok",
            f"Gagal ditarik: {', '.join(bad)}" if bad else "Semua bagian berhasil ditarik",
            "Pakai cache lama kalau ada, dan dicoba lagi otomatis." if bad else None)
    core = s.get("core") or {}
    if core.get("available") is not None:
        ok = bool(core["available"])
        add("Sumber sinyal DCA", "ok" if ok else "warn",
            "Dihitung dari monitor.db" if ok else "Masih estimasi live, monitor.db kosong",
            None if ok else "Jalankan: python -m cryptomonitor all")

    perps = {p["symbol"]: _n(p.get("mark")) for p in x["derivatives"]["perps"]}
    gaps = []
    for sym in ("BTC", "HYPE", "SOL"):
        q = x["tape"].get(sym) or {}
        a, b = _n(q.get("value")), perps.get(sym)
        if a and b and not q.get("stale"):
            gaps.append((abs(a / b - 1) * 100, sym))
    if gaps:
        worst = max(gaps)
        add("Harga antar-sumber", "ok" if worst[0] < 1 else "warn",
            f"Selisih CoinGecko dan Hyperliquid paling besar {worst[0]:.2f}% ({worst[1]})",
            None if worst[0] < 1 else "Cek harga di venue sebelum pasang order.")
    drift = [(abs(r["price"] / r["desk_price"] - 1) * 100, k) for k, r in held.items() if r["live"] and r["desk_price"]]
    if drift:
        worst = max(drift)
        add("Zona DCA vs harga live", "ok" if worst[0] < 3 else "warn",
            f"Harga bergeser maksimal {worst[0]:.1f}% ({worst[1]}) sejak zona dihitung",
            None if worst[0] < 3 else "Sinkron ulang desk supaya zonanya dihitung lagi.")
    peg = _n((s.get("venue_safety") or {}).get("usdc_price"))
    add("Peg USDC", "off" if peg is None else "ok" if abs(peg - 1) < 0.003 else "warn" if abs(peg - 1) < 0.01 else "fail",
        "Belum ada data" if peg is None else f"${peg:.4f}")
    n = (s.get("terminals") or {}).get("connected_count")
    if n is not None:
        slow = "terminals" in (s.get("pending") or [])
        add("Data lokal Mac mini", "warn" if slow else "ok" if n else "off",
            "Folder datanya belum bisa dibaca, dicoba lagi otomatis" if slow else f"{n} dari 5 sumber terbaca",
            "Kalau ada popup izin di layar Mac mini-nya, klik Allow." if slow else None if n else "Isi path folder data di Pengaturan.")
    blocked = (s.get("terminals") or {}).get("blocked")
    if blocked:
        add("Izin folder macOS", "warn", f"Folder {', '.join(blocked)} ditahan macOS, jadi data di dalamnya nggak kebaca.",
            "Klik Allow di layar Mac mini-nya, atau isi path folder data di Pengaturan.")
    broken = [k for k in (s.get("problems") or {}) if k not in (s.get("sections") or {}) and k != "terminals"]
    if broken:
        add("Perhitungan desk", "fail", f"Error di: {', '.join(broken)}", "Bagian lain tetap jalan. Detailnya di logs/briefing.log.")
    tg = bool((s.get("settings") or {}).get("tg_configured"))
    add("Alert Telegram", "ok" if tg else "off", "Aktif" if tg else "Belum disetel",
        None if tg else "Isi bot token dan chat ID di Pengaturan.")
    return out


def build_hub(s: dict, x: dict, now: int) -> dict:
    """Semua yang dibutuhkan halaman utama. `x` adalah snapshot Wire yang sudah jadi."""
    held_list = holdings_view(s, x["tape"])
    held = {h["symbol"]: h for h in held_list}
    rows = drivers(s, x, held)
    view = stance(rows)
    venues = venues_view(s)
    lp = lp_view(s, venues)
    etf, ihsg = _section(s, "etf") or {}, s.get("ihsg") or {}
    return dict(
        ready=bool(s), stance=view, drivers=rows, holdings=held_list, venues=venues, lp=lp,
        actions=actions(s, x, held, venues, lp), reads=cross_reads(s, x, held, view, now),
        agenda=agenda(s, now), checks=checks(s, x, held, now), betas=s.get("betas") or {},
        usdc=_n((s.get("venue_safety") or {}).get("usdc_price")),
        etf=dict(total_5d=_n(etf.get("trailing_5d_m")), streak=etf.get("streak_days"), direction=etf.get("streak_dir"),
                 history=[dict(label=r.get("label"), value=_n(r.get("flow_m"))) for r in etf.get("history_30d") or []]),
        ihsg=dict(checks=[{k: c.get(k) for k in ("label", "pass", "detail")}
                          for c in (ihsg.get("readiness") or {}).get("checks") or []],
                  action=(ihsg.get("readiness") or {}).get("action")),
        session=(s.get("us_session") or {}).get("label"),
        tg=bool((s.get("settings") or {}).get("tg_configured")),
    )


def probe_services(fault_url: str = "") -> list[dict]:
    """Cek TCP ke layanan lokal. Daftar port tetap, nggak menerima host dari request."""
    items = []
    for sid, name, port, role in SERVICES:
        if port is None:
            raw = os.environ.get("MAC_REMOTE_PORT", "")
            port = int(raw) if raw.isdigit() and 0 < int(raw) < 65536 else 8787
        items.append(dict(id=sid, name=name, port=port, role=role))
    try:
        u = urlsplit(fault_url)
        if u.hostname in ("localhost", "127.0.0.1") and u.port:
            items.append(dict(id="fault", name="Fault LP Detector", port=u.port, role="Cek risiko pool"))
    except ValueError:
        pass

    def up(item):
        try:
            with socket.create_connection(("127.0.0.1", item["port"]), timeout=0.4):
                return True
        except OSError:
            return False

    with ThreadPoolExecutor(len(items)) as pool:
        return [dict(i, up=ok) for i, ok in zip(items, pool.map(up, items))]
