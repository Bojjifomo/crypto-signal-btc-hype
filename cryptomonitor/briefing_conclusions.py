"""Deterministic 'Analisa & Konklusi Desk' engine (V3 — Chart-First DCA Zones, News Sentiment, NVDA & 3-Chain LP).

Tanpa memaksa budget Rp: fokus pada peta harga & zona DCA terbaik berdasarkan struktur chart,
arus institusi BTC Spot ETF, berita & sentimen terbaru, serta guardrail 3-chain LP.
"""

from __future__ import annotations


def _fmt_p(v: float | None) -> str:
    if v is None:
        return "–"
    return f"${v:,.0f}" if v >= 1000 else f"${v:,.2f}"


def _coin_verdict_btc(btc: dict, etf: dict | None, fng: dict | None) -> dict:
    dd = btc.get("drawdown_pct")
    vol_r = btc.get("vol_compression")
    pos90 = btc.get("range_90d_pos_pct")
    z1 = btc.get("dca_zone_1") or {}
    z2 = btc.get("dca_zone_2") or {}
    reclaim = btc.get("reclaim_level") or {}
    news = btc.get("news") or {}
    fg_val = (fng or {}).get("value")
    etf_5d = (etf or {}).get("trailing_5d_m")

    if dd is not None and dd >= 50:
        badge, tone = "ZONA AKUMULASI DALAM", "green"
    elif dd is not None and dd >= 25:
        badge, tone = "ZONA AKUMULASI", "blue"
    elif (btc.get("heat_score") or 0) >= 4:
        badge, tone = "OVERHEATED · TRIM", "red"
    else:
        badge, tone = "HOLD · TUNGGU PULLBACK", "neutral"

    parts: list[str] = []
    if dd is not None:
        parts.append(f"-{dd:.1f}% dari ATH")
    if pos90 is not None:
        parts.append(f"posisi {pos90:.0f}% di range 90H")
    if fg_val is not None:
        parts.append(f"F&G {fg_val}")
    if news.get("sentiment_label") and news["sentiment_label"] not in ("–", "UNAVAILABLE"):
        parts.append(f"News: {news['sentiment_label']}")
    if etf_5d is not None and etf_5d <= -500:
        parts.append(f"ETF 5H {etf_5d:+,.0f}M")

    z1_txt = f"{_fmt_p(z1.get('low'))}–{_fmt_p(z1.get('high'))}" if z1.get("low") else "support terdekat"
    z2_txt = f"{_fmt_p(z2.get('low'))}–{_fmt_p(z2.get('high'))}" if z2.get("low") else "swing low 90H"
    rec_txt = _fmt_p(reclaim.get("price")) if reclaim.get("price") else "20DMA"

    if dd is not None and dd >= 25 and (vol_r or 1.0) >= 0.85:
        action = (
            f"Valuasi sudah murah tapi volatilitas belum reda (20/60H {vol_r or 0:.2f}×). "
            f"Lebih baik cicil bertahap di Zona #1 ({z1_txt}) & pasang limit cadangan di Zona #2 ({z2_txt}); "
            f"konfirmasi reversal kuat jika reclaim {rec_txt}."
        )
    elif dd is not None and dd >= 25:
        action = f"Struktur lantai mulai tenang — nyaman mulai cicil spot di harga sekarang & Zona #1 ({z1_txt})."
    else:
        action = f"Tahan FOMO di harga sekarang; tunggu pullback sehat ke Zona #1 ({z1_txt}) untuk tambah posisi."

    return {"badge": badge, "tone": tone, "summary": " · ".join(parts) + ".", "action": action}


def _coin_verdict_hype(hype: dict, elysium_chain: dict | None) -> dict:
    px = hype.get("price") or 0.0
    guard = float(hype.get("guard_usd") or 60.0)
    dist_g = ((px / guard - 1.0) * 100.0) if (px > 0 and guard > 0) else None
    z1 = hype.get("dca_zone_1") or {}
    z2 = hype.get("dca_zone_2") or {}
    reclaim = hype.get("reclaim_level") or {}
    rs = hype.get("rs_btc_7d")
    ely_vt = (elysium_chain or {}).get("vol_tvl")
    rev = hype.get("holders_rev_ann_usd")
    news = hype.get("news") or {}

    if px > 0 and px < guard:
        badge, tone = f"DI BAWAH GUARD ${guard:g}", "red"
    elif dist_g is not None and dist_g <= 5.0:
        badge, tone = f"SIAGA GUARD (+{dist_g:.1f}%)", "amber"
    elif hype.get("above_20dma"):
        badge, tone = "STRONG · DI ATAS 20DMA", "green"
    else:
        badge, tone = "AKUMULASI SELEKTIF", "blue"

    parts: list[str] = []
    if dist_g is not None:
        parts.append(f"Guard ${guard:g} ({dist_g:+.1f}%)")
    if rs is not None:
        parts.append(f"RS vs BTC 7H {rs:+.1f}%")
    if rev:
        parts.append(f"HL Rev ~${rev/1e6:.0f}M/thn")
    if ely_vt is not None:
        parts.append(f"Elysium {ely_vt:.2f}× V/T")
    if news.get("sentiment_label") and news["sentiment_label"] not in ("–", "UNAVAILABLE"):
        parts.append(f"News: {news['sentiment_label']}")

    z1_txt = f"{_fmt_p(z1.get('low'))}–{_fmt_p(z1.get('high'))}" if z1.get("low") else "$60"
    z2_txt = f"{_fmt_p(z2.get('low'))}–{_fmt_p(z2.get('high'))}" if z2.get("low") else "$55"
    rec_txt = _fmt_p(reclaim.get("price")) if reclaim.get("price") else "20DMA"

    if px > 0 and px < guard:
        action = f"Daily close < ${guard:g} — tahan tambah spot dulu sampai reclaim ${guard:g}, dan hindari LP HYPE-only range ketat."
    elif dist_g is not None and dist_g <= 6.0:
        action = (
            f"Dekat garis kunci ${guard:g} — paling optimal pasang bid sabar di dekat ${guard:g} / Zona #1 ({z1_txt}), "
            f"dengan jaring dalam di Zona #2 ({z2_txt}) hanya bila struktur pulih; konfirmasi tren jika reclaim {rec_txt}."
        )
    else:
        action = f"Fundamental & relatif terhadap BTC paling kuat — zona tambah ideal di pullback {z1_txt}, target reclaim {rec_txt}."

    return {"badge": badge, "tone": tone, "summary": " · ".join(parts) + ".", "action": action}


def _coin_verdict_sol(sol: dict, sol_chain: dict | None, dlmm: dict | None) -> dict:
    dd = sol.get("drawdown_pct")
    c24 = sol.get("change_24h") or 0.0
    vol7 = sol.get("vol_7d") or 0.0
    mayer = sol.get("mayer")
    z1 = sol.get("dca_zone_1") or {}
    z2 = sol.get("dca_zone_2") or {}
    reclaim = sol.get("reclaim_level") or {}
    pick_n = (dlmm or {}).get("pick_count", 0)
    sol_c7 = (sol_chain or {}).get("vol_chg_7d")
    news = sol.get("news") or {}

    if vol7 >= 100 or abs(c24) >= 7.0:
        badge, tone = "VOLATIL · BID DI PULLBACK", "amber"
    elif dd is not None and dd >= 50 and (sol.get("vol_compression") or 1.0) < 0.8:
        badge, tone = "BASE-BUILDING · SIAP CICIL", "green"
    elif sol.get("above_20dma"):
        badge, tone = "RECLAIM 20DMA", "blue"
    else:
        badge, tone = "ZONA VALUE · SABAR", "neutral"

    parts: list[str] = []
    if dd is not None:
        parts.append(f"-{dd:.1f}% ATH")
    if mayer is not None:
        parts.append(f"Mayer {mayer:.2f}×")
    if vol7:
        parts.append(f"Vol 7H {vol7:.0f}%")
    if sol_c7 is not None:
        parts.append(f"DEX Solana {sol_c7:+.0f}% 7H")
    if news.get("sentiment_label") and news["sentiment_label"] not in ("–", "UNAVAILABLE"):
        parts.append(f"News: {news['sentiment_label']}")

    z1_txt = f"{_fmt_p(z1.get('low'))}–{_fmt_p(z1.get('high'))}" if z1.get("low") else "pullback -5%"
    z2_txt = f"{_fmt_p(z2.get('low'))}–{_fmt_p(z2.get('high'))}" if z2.get("low") else "90d low"
    rec_txt = _fmt_p(reclaim.get("price")) if reclaim.get("price") else "20DMA"

    if vol7 >= 100 or abs(c24) >= 7.0:
        action = (
            f"Jangan kejar candle 24H ({c24:+.1f}%) — pasang limit DCA di retest Zona #1 ({z1_txt}) & Zona #2 ({z2_txt}); "
            f"untuk Meteora DLMM, perkecil size (3 SOL) & pilih hanya {pick_n} pool 🎯 PICK."
        )
    else:
        action = f"Struktur jauh dari ATH ({dd or 0:.0f}%): cicil spot di Zona #1 ({z1_txt}) / Zona #2 ({z2_txt}), konfirmasi tren naik jika reclaim {rec_txt}."

    return {"badge": badge, "tone": tone, "summary": " · ".join(parts) + ".", "action": action}


def _verdict_nvda(nvda: dict) -> dict:
    if not nvda or not nvda.get("price"):
        return {"badge": "NO DATA", "tone": "neutral", "summary": "Data NVDA belum tersedia.", "action": "Refresh saat koneksi normal."}
    dd52 = nvda.get("drawdown_52w_pct") or nvda.get("drawdown_pct") or 0.0
    pe = nvda.get("pe_ttm")
    rsi = nvda.get("rsi14")
    c24 = nvda.get("change_24h") or 0.0
    z1 = nvda.get("dca_zone_1") or {}
    z2 = nvda.get("dca_zone_2") or {}
    reclaim = nvda.get("reclaim_level") or {}
    news = nvda.get("news") or {}

    if dd52 >= 25 or (rsi is not None and rsi <= 32):
        badge, tone = "DISKON · ZONA TAMBAH", "green"
    elif dd52 >= 12:
        badge, tone = "PULLBACK · PANTAU SUPPORT", "blue"
    elif rsi is not None and rsi >= 72:
        badge, tone = "OVERBOUGHT · JANGAN KEJAR", "amber"
    else:
        badge, tone = "HOLD CORE", "neutral"

    parts: list[str] = [f"-{dd52:.1f}% dari 52W High"]
    if pe is not None:
        parts.append(f"P/E {pe}×")
    if rsi is not None:
        parts.append(f"RSI(14) {rsi}")
    if news.get("sentiment_label") and news["sentiment_label"] not in ("–", "UNAVAILABLE"):
        parts.append(f"News: {news['sentiment_label']}")

    z1_txt = f"{_fmt_p(z1.get('low'))}–{_fmt_p(z1.get('high'))}" if z1.get("low") else "support 1"
    z2_txt = f"{_fmt_p(z2.get('low'))}–{_fmt_p(z2.get('high'))}" if z2.get("low") else "support 2"
    rec_txt = _fmt_p(reclaim.get("price")) if reclaim.get("price") else "20DMA"

    if abs(c24) >= 5.0 and c24 < 0:
        action = (
            f"Tekanan jual harian cukup tajam ({c24:+.1f}%) — jangan buru-buru all-in di satu harga; "
            f"pecah entry di Zona #1 ({z1_txt}) & Zona #2 ({z2_txt}), konfirmasi pulih jika reclaim {rec_txt}. "
            "Cek juga spread stock-token NVDA/WETH di RH Chain."
        )
    elif dd52 >= 20:
        action = f"Valuasi relatif atraktif (P/E {pe or '–'}×, -{dd52:.1f}% 52W High): area tambah bertahap di {z1_txt} s/d {z2_txt}."
    else:
        action = f"Hold posisi NVDA saat ini; area tambah sehat di pullback {z1_txt}, pantau earnings berikutnya ({nvda.get('next_earnings_label') or '–'})."

    return {"badge": badge, "tone": tone, "summary": " · ".join(parts) + ".", "action": action}


def synthesize_conclusions(snapshot: dict) -> dict:
    """Build executive playbook + per-coin (BTC/HYPE/SOL/NVDA) & per-section conclusions."""
    secs = snapshot.get("sections") or {}
    macro = (secs.get("macro") or {}).get("data") or {}
    etf = (secs.get("etf") or {}).get("data") or {}
    regime = (secs.get("regime") or {}).get("data") or {}
    chains = (secs.get("chains") or {}).get("data") or []
    dlmm = (secs.get("pools_solana") or {}).get("data") or {}
    holdings = snapshot.get("holdings") or {}
    nvda = snapshot.get("nvda") or {}
    us_sess = snapshot.get("us_session") or {}
    terms = snapshot.get("terminals") or {}

    chain_map = {c["key"]: c for c in chains}
    fng = regime.get("fear_greed")

    coin_conclusions = {
        "BTC": _coin_verdict_btc(holdings.get("BTC") or {}, etf, fng),
        "HYPE": _coin_verdict_hype(holdings.get("HYPE") or {}, chain_map.get("elysium")),
        "SOL": _coin_verdict_sol(holdings.get("SOL") or {}, chain_map.get("solana"), dlmm),
        "NVDA": _verdict_nvda(nvda),
    }

    # --- In-Depth BTC ETF Conclusion ---
    etf_5d = etf.get("trailing_5d_m")
    etf_30d = etf.get("trailing_30d_m")
    etf_reg = etf.get("regime") or "–"
    streak_d = etf.get("streak_days") or 0
    streak_dir = etf.get("streak_dir") or ""
    green_30 = etf.get("green_days_30d")
    tot_30 = etf.get("total_days_30d")
    etf_parts: list[str] = []
    if etf_5d is not None:
        etf_parts.append(
            f"Rezim ETF saat ini {etf_reg}: arus 5H {etf_5d:+,.1f}M, 30H {etf_30d or 0:+,.1f}M"
            + (f" ({green_30}/{tot_30} hari inflow)." if tot_30 else ".")
        )
    if streak_d >= 2:
        etf_parts.append(f"Terjadi streak {streak_d} hari {streak_dir} beruntun.")
    if etf_5d is not None and etf_5d <= -1000:
        etf_parts.append(
            "Secara historis, outflow ≥ $1B/5H menandakan distribusi institusi agresif — jangan front-run breakout; tunggu arus harian berbalik hijau atau limit ladder di support bawah."
        )
    elif etf_5d is not None and etf_5d >= 500:
        etf_parts.append("Permintaan spot ETF kuat memberi lantai suportif untuk BTC dan rotasi ke SOL/HYPE.")
    else:
        etf_parts.append("Arus ETF campuran — pergerakan jangka pendek lebih digerakkan derivatif & rilis makro minggu ini.")

    # --- Macro Scenario Takeaway ---
    shield = macro.get("shield") or {}
    shield_lvl = shield.get("level", "clear")
    next_red = macro.get("next_red")
    macro_notes: list[str] = []
    if next_red:
        hrs = float(next_red.get("hours_away") or 999)
        if hrs <= 24:
            macro_notes.append(f"Event USD Red {next_red['title']} tinggal {hrs:.0f} jam — kurangi eksposur range LP ketat sebelum rilis.")
        else:
            macro_notes.append(f"Jalur makro 24 jam ke depan bersih (event Red terdekat: {next_red['title']} {next_red['when_local']} WIB, ~{hrs/24:.1f} hari lagi).")
    if us_sess.get("state") == "WEEKEND":
        macro_notes.append("NYSE tutup (Weekend): pantau gap stock-token (NVDA/SPY) di RH Chain sampai open Senin.")

    # --- 3-Chain LP Conclusion ---
    best_chain = max(chains, key=lambda c: c.get("vol_tvl", 0.0)) if chains else None
    lp_lines: list[str] = []
    if best_chain:
        lp_lines.append(f"Efisiensi fee tertinggi di {best_chain['short']} (Vol/TVL {best_chain['vol_tvl']:.2f}×, DEX 24H ${best_chain['vol_24h']/1e6:.1f}M).")
    sol_c = chain_map.get("solana")
    if sol_c and (sol_c.get("vol_chg_7d") or 0) >= 30:
        lp_lines.append(f"Momentum 7H terkuat di Solana ({sol_c['vol_chg_7d']:+.0f}% 7H) dengan {dlmm.get('pick_count', 0)} pool 🎯 PICK (LOTO 28 Nov: umur ≥6j, 1H ≤+5%, bs ≤100).")
    rh_c = chain_map.get("rh")
    if rh_c and rh_c.get("vol_tvl", 0) < 0.45:
        lp_lines.append(f"RH Chain agak dingin (Vol/TVL {rh_c['vol_tvl']:.2f}×) — pertahankan gaya defensif USDG-only (Fault-LP style) untuk meredam double-beta BTC+HYPE+SOL+NVDA.")

    # --- Terminals & Guardrail Conclusion ---
    term_alerts: list[str] = []
    lp_term = terms.get("lp_terminal") or {}
    lp_alpha = terms.get("lp_alpha") or {}
    if lp_term.get("connected"):
        if lp_term.get("n_30d"):
            wr = lp_term.get("win_rate_30d")
            wr_txt = f", WR {wr:.0f}%" if wr is not None else ""
            term_alerts.append(
                f"LP-Terminal 30H ({lp_term['n_30d']} trade): {lp_term.get('pnl_30d_usd', 0):+,.2f} USD{wr_txt}."
            )
        if lp_term.get("tx_fail_24h", 0) > 0:
            term_alerts.append(
                f"⚠️ LP-Terminal {lp_term['tx_fail_24h']}/{lp_term.get('tx_24h', 0)} tx gagal 24H terakhir."
            )
    if lp_alpha.get("available"):
        term_alerts.append(
            f"LP Net Alpha: {lp_alpha['net_alpha_usd']:+,.2f} USD ({lp_alpha['verdict']}, infra -${lp_alpha['est_infra_cost_usd']:.0f})."
        )
    fund = terms.get("fund") or {}
    if fund.get("connected") and fund.get("has_balances"):
        lp_pct = fund.get("active_lp_pct", 0.0)
        if fund.get("ips_over_cap"):
            term_alerts.append(f"⚠️ IPS GUARDRAIL: LP Aktif {lp_pct:.1f}% > cap 10% — alirkan profit naik ke Core/Safety.")
        else:
            term_alerts.append(f"IPS OK: LP Aktif {lp_pct:.1f}% (≤10%) · Crypto Core {fund.get('crypto_core_pct', 0):.1f}%.")
    for key, label in (("rh", "RH Terminal"), ("elysium", "Elysium Terminal")):
        t = (terms.get(key) or {}).get("terminal") or {}
        if t.get("rpc_pct") is not None and t["rpc_pct"] >= 80:
            term_alerts.append(f"⚠️ {label} Alchemy RPC {t['rpc_pct']:.0f}% ({t['rpc_used']}/{t['rpc_cap']}).")
    dlmm_t = terms.get("dlmm") or {}
    if dlmm_t.get("connected") and dlmm_t.get("pnl_sol") is not None:
        term_alerts.append(f"DLMM Review ({dlmm_t.get('review_days') or 30}H): {dlmm_t['pnl_sol']:+.2f} SOL (WR {dlmm_t.get('win_rate', 0):.0f}%).")
    if not term_alerts:
        term_alerts.append("Auto-update setiap 6 jam · Harness read-only siap membaca LP-Terminal (journal.jsonl), wallets.db RH/Elysium, review.json DLMM, & fund.db begitu berjalan di Mac mini.")

    # --- Executive Posture ---
    high_vol_cnt = sum(1 for a in (regime.get("assets") or []) if a.get("lp_tone") == "red")
    btc_h = holdings.get("BTC") or {}
    if shield_lvl == "defensive":
        posture, posture_tone = "MACRO STAND-DOWN", "red"
        headline = "Event USD Red < 6 jam — amankan range LP & tahan entry baru sampai rilis lewat."
    elif (btc_h.get("drawdown_pct") or 0) >= 50 or (fng and fng.get("value", 50) <= 20):
        posture, posture_tone = "DEFENSIVE ACCUMULATION", "amber" if high_vol_cnt >= 2 else "green"
        headline = (
            f"Extreme Fear (F&G {fng['value'] if fng else '–'}) + volatilitas tinggi: "
            "gunakan limit ladder di Zona DCA #1/#2 (jangan kejar candle 24H), jaga LP selektif & cek double-beta."
        )
    elif high_vol_cnt >= 2:
        posture, posture_tone = "VOLATILE · SELECTIVE LP", "amber"
        headline = "Volatilitas spot tinggi — lebarkan range CLMM, perkecil size DLMM, dan pakai zona pullback untuk tambah posisi."
    else:
        posture, posture_tone = "CONSTRUCTIVE · LP & HOLD AKTIF", "green"
        headline = "Makro & volatilitas terkendali — nyaman jalankan LP aktif di chain paling efisien sambil pantau zona pullback."

    ihsg_d = snapshot.get("ihsg") or {}
    ihsg_idx = ihsg_d.get("ihsg") or {}
    ihsg_rd = ihsg_d.get("readiness") or {}
    ihsg_fx = ihsg_d.get("usdidr") or {}
    ihsg_ff = ihsg_d.get("foreign_flow") or {}
    if ihsg_idx.get("price"):
        ihsg_play_txt = (
            f"IHSG {ihsg_idx['price']:,.0f} (-{ihsg_idx.get('drawdown_52w_pct', 0):.1f}% 52W) · "
            f"Skor Re-Entry {ihsg_rd.get('score', 0)}/5 ({ihsg_rd.get('verdict', '–')}) · "
            f"USD/IDR Rp {ihsg_fx.get('price', 0):,.0f} · {ihsg_ff.get('label', '–')}."
        )
        ihsg_section_txt = ihsg_rd.get("action") or ihsg_play_txt
    else:
        ihsg_play_txt = "Data IHSG belum tersedia."
        ihsg_section_txt = "Data IHSG belum tersedia."

    playbook = [
        {
            "label": "1. Crypto & US (BTC · HYPE · SOL · NVDA)",
            "text": (
                f"BTC: {coin_conclusions['BTC']['badge']} · HYPE: {coin_conclusions['HYPE']['badge']} · "
                f"SOL: {coin_conclusions['SOL']['badge']} · NVDA: {coin_conclusions['NVDA']['badge']}."
            ),
        },
        {
            "label": "2. IHSG Exit & Re-Entry Watch",
            "text": ihsg_play_txt,
        },
        {
            "label": "3. Prioritas LP 3 Chain",
            "text": " ".join(lp_lines[:2]),
        },
        {
            "label": "4. Makro, ETF & Guardrail",
            "text": " ".join(macro_notes[:1]) + (f" {etf_parts[0]}" if etf_parts else ""),
        },
    ]

    return {
        "executive": {"posture": posture, "tone": posture_tone, "headline": headline, "playbook": playbook},
        "coins": coin_conclusions,
        "sections": {
            "macro_etf": " ".join(macro_notes),
            "etf_indepth": " ".join(etf_parts),
            "ihsg": ihsg_section_txt,
            "chains_lp": " ".join(lp_lines),
            "terminals": " ".join(term_alerts),
        },
    }


def format_cli_digest(snapshot: dict) -> str:
    """Format 6-hour morning/telegram briefing digest."""
    conc = snapshot.get("conclusions") or {}
    ex = conc.get("executive") or {}
    holdings = snapshot.get("holdings") or {}
    nvda = snapshot.get("nvda") or {}
    ihsg_d = snapshot.get("ihsg") or {}
    ihsg_idx = ihsg_d.get("ihsg") or {}
    ihsg_rd = ihsg_d.get("readiness") or {}
    ihsg_fx = ihsg_d.get("usdidr") or {}
    ihsg_eido = ihsg_d.get("eido") or {}
    etf = ((snapshot.get("sections") or {}).get("etf") or {}).get("data") or {}
    chains = ((snapshot.get("sections") or {}).get("chains") or {}).get("data") or []
    alerts = snapshot.get("alerts") or []

    lines = [
        f"=== {snapshot.get('settings', {}).get('desk_title', 'Holdings & LP Desk')} ({snapshot.get('week_label', '')}) ===",
        f"Update  : {snapshot.get('generated_local', '')} (tiap {snapshot.get('refresh_hours', 6)} jam)",
        f"Posture : [{ex.get('posture', '–')}] {ex.get('headline', '')}",
        "",
        "PLAYBOOK HARI INI:",
    ]
    for b in ex.get("playbook") or []:
        lines.append(f"  - {b['label']}: {b['text']}")

    if alerts:
        lines.append("")
        lines.append(f"ACTIVE ALERTS ({len(alerts)}):")
        for a in alerts:
            lines.append(f"  [{a['severity']}] {a['title']} — {a['body']}")

    lines.append("")
    lines.append("HOLDINGS & ZONA DCA (BTC · HYPE · SOL · NVDA):")
    for sym in ("BTC", "HYPE", "SOL"):
        h = holdings.get(sym) or {}
        cv = (conc.get("coins") or {}).get(sym) or {}
        z1 = h.get("dca_zone_1") or {}
        z2 = h.get("dca_zone_2") or {}
        lines.append(
            f"  {sym:4s} {_fmt_p(h.get('price')):>9s} (-{h.get('drawdown_pct', 0):.1f}% ATH) | {cv.get('badge', '–')} | "
            f"Z1 {_fmt_p(z1.get('low'))}–{_fmt_p(z1.get('high'))} | Z2 {_fmt_p(z2.get('low'))}–{_fmt_p(z2.get('high'))}"
        )
        lines.append(f"       -> {cv.get('action', '')}")
    if nvda.get("price"):
        nv = (conc.get("coins") or {}).get("NVDA") or {}
        z1 = nvda.get("dca_zone_1") or {}
        lines.append(
            f"  NVDA {_fmt_p(nvda.get('price')):>9s} ({nvda.get('change_24h', 0):+.1f}%) | {nv.get('badge', '–')} | "
            f"Z1 {_fmt_p(z1.get('low'))}–{_fmt_p(z1.get('high'))}"
        )
        lines.append(f"       -> {nv.get('action', '')}")

    if ihsg_idx.get("price"):
        lines.append("")
        lines.append(
            f"IHSG EXIT / RE-ENTRY WATCH: {ihsg_idx['price']:,.0f} ({ihsg_idx.get('change_1d', 0):+.1f}% 1D, "
            f"-{ihsg_idx.get('drawdown_52w_pct', 0):.1f}% 52W) | Skor {ihsg_rd.get('score', 0)}/5 [{ihsg_rd.get('verdict', '–')}]"
        )
        lines.append(
            f"  USD/IDR Rp {ihsg_fx.get('price', 0):,.0f} ({ihsg_fx.get('stress_state', '–')}) | "
            f"EIDO ${ihsg_eido.get('price', 0):.2f} ({ihsg_eido.get('change_1m', 0):+.1f}% 1M) | "
            f"{(ihsg_d.get('foreign_flow') or {}).get('label', '–')}"
        )
        lines.append(f"  -> {ihsg_rd.get('action', '')}")

    if etf.get("trailing_5d_m") is not None:
        lines.append("")
        lines.append(f"BTC SPOT ETF: {etf.get('regime', '–')} | 5D {etf['trailing_5d_m']:+,.1f}M | 30D {etf.get('trailing_30d_m', 0):+,.1f}M")

    if chains:
        lines.append("")
        lines.append("3-CHAIN LP PULSE:")
        for c in chains:
            lines.append(
                f"  {c['short']:9s} | TVL ${c['tvl']/1e6:7.1f}M | Vol24h ${c['vol_24h']/1e6:7.1f}M | "
                f"Vol/TVL {c['vol_tvl']:4.2f}x | {c['verdict']}"
            )

    bond = snapshot.get("bond_regime") or {}
    if bond.get("label"):
        u10_s = f"{float(bond['us10y']):.2f}%" if bond.get("us10y") is not None else "–"
        bps_s = f"{float(bond['us10y_5d_bps']):+.0f}bps" if bond.get("us10y_5d_bps") is not None else "–"
        dxy_s = f"{float(bond['dxy']):.2f}" if bond.get("dxy") is not None else "–"
        vix_s = f"{float(bond['vix']):.1f}" if bond.get("vix") is not None else "–"
        lines.append("")
        lines.append(
            f"BOND MARKET REGIME: [{bond['label']}] US10Y {u10_s} ({bps_s} 5D) | DXY {dxy_s} | VIX {vix_s}"
        )
        lines.append(f"  -> LP Range: {bond.get('lp_range_advice', '–')}")

    lp_exp = (((snapshot.get("terminals") or {}).get("lp_alpha") or {}).get("expectancy")) or {}
    if lp_exp.get("trades_n"):
        lines.append("")
        lines.append(
            f"LP EXPECTANCY: [{lp_exp.get('verdict', '–')}] Win {lp_exp.get('win_rate_pct')}% ({lp_exp.get('trades_n')} tx) | "
            f"Payoff {lp_exp.get('payoff_ratio')}x | Exp ${lp_exp.get('expectancy_usd', 0):+.2f}/tx | "
            f"Worst {lp_exp.get('worst_loss_pct', 0):.1f}% (Recov +{lp_exp.get('recovery_needed_pct', 0):.1f}%)"
        )

    vt_list = snapshot.get("volatility_triage") or []
    if vt_list:
        lines.append("")
        lines.append("VOLATILITY TRIAGE (WHAT ACTUALLY CHANGED?):")
        for vt in vt_list:
            lines.append(f"  - {vt['symbol']} {float(vt.get('move_pct') or 0):+.1f}% (thr ±{vt.get('threshold_pct')}%)")
            for idx, q in enumerate(vt.get("questions") or [], 1):
                lines.append(f"      {idx}) {q}")

    vs = snapshot.get("venue_safety") or {}
    if vs.get("venues"):
        u_px = f"${float(vs['usdc_price']):.4f}" if vs.get("usdc_price") is not None else "–"
        lines.append("")
        lines.append(f"VENUE SAFETY & BANK-RUN GUARD [{vs.get('overall_status', '–')}] (USDC {u_px}):")
        for v in vs["venues"]:
            tv = v.get("tvl") or {}
            tvl_s = f"${tv['tvl_usd']/1e6:,.1f}M" if tv.get("tvl_usd") else "–"
            c1 = f"{tv['chg_1d_pct']:+.1f}%" if tv.get("chg_1d_pct") is not None else "–"
            z1 = f"Z={tv['zscore_1d']:+.1f}" if tv.get("zscore_1d") is not None else "Z=–"
            lines.append(f"  - {v['name']}: [{v['status']}] TVL {tvl_s} (1H {c1}, {z1})")
            for rf in (v.get("red_flags") or [])[:2]:
                lines.append(f"      RED FLAG: {rf}")

    lines.append("")
    lines.append(f"Digest: {snapshot.get('footer_digest', '')}")
    return "\n".join(lines)
