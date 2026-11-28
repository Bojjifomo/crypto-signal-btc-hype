"""Bagian laporan & ringkasan terminal buat lapisan reversal dan peta zona beli terbaik."""

from __future__ import annotations

from cryptomonitor.lib import fmt_idr, fmt_number, fmt_pct, fmt_px, fmt_usd, fmt_win
from cryptomonitor.reversal import PHASE_NOTES, PHASES

PART_NAMES = {
    "dd_core": "drawdown ≥ 25%",
    "dd_deep": "drawdown ≥ 50%",
    "near_200wma": "dekat/di bawah 200WMA",
    "mvrv_cheap": "MVRV murah (≤ persentil 15 / < 1)",
    "val_cheap": "Mayer < 0,85 / P/E ≤ persentil 25",
    "vol_compress": "kompresi volatilitas (< 0,75x)",
    "inflection": "infleksi (reclaim 20DMA / funding < 0)",
}

STATUS_LABELS = {
    "in_zone": "DI DALAM ZONA",
    "below": "TARGET LIMIT",
    "above": "di atas harga",
}


def _parts_text(parts: dict[str, int]) -> str:
    on = [PART_NAMES.get(k, k) for k, v in parts.items() if v]
    return ", ".join(on) if on else "belum ada yang nyala"


def _num(val: float | None, digits: int = 2) -> str:
    return "n/a" if val is None else fmt_number(val, digits)


def _asym(val: float | None) -> str:
    return "—" if val is None else fmt_number(val, 2) + "x"


def _n_cell(stat: dict) -> str:
    n = stat["n"]
    return fmt_number(n, 0) + ("†" if 0 < n < 20 else "")


def live_lines(bundle: dict) -> list[str]:
    """Ringkasan fase bottoming, skor reversal, zona konfluensi beli, dan rencana eksekusi tranche."""
    rev_bundle = bundle.get("reversal") or {}
    if not rev_bundle:
        return []
    lines: list[str] = []
    for asset in ("BTC", "HYPE"):
        block = rev_bundle.get(asset)
        if not block:
            continue
        pt = block["point"]
        sc = block["score"]
        zones = block["zones"]
        plan = block["plan"]

        lines.append(f"### {asset}: {PHASES[sc.phase]} (Skor Reversal {sc.score}/{sc.max_score})")
        lines.append("")
        lines.append(f"> {PHASE_NOTES[sc.phase]}")
        lines.append("")
        lines.append(
            f"- **Skor Reversal {sc.score}/{sc.max_score}** — "
            f"Value struktural {sc.value_score}, kelelahan/infleksi {sc.exhaustion_score} ({_parts_text(sc.parts)})."
        )
        vol_txt = "n/a"
        if pt.vol_ratio is not None and pt.vol20 is not None and pt.vol60 is not None:
            status = "REDA (kompresi nyala)" if pt.vol_ratio < float(bundle["cfg"]["reversal"]["vol_compress_ratio"]) else "masih tinggi"
            vol_txt = (
                f"{fmt_number(pt.vol_ratio, 2)}x "
                f"(vol 20H {fmt_win(pt.vol20, 0)} vs vol 60H {fmt_win(pt.vol60, 0)} — {status})"
            )
        lines.append(f"- **Kompresi volatilitas (vol 20H ÷ vol 60H):** {vol_txt}.")
        sma20_txt = "n/a" if pt.sma20 is None else f"{fmt_px(pt.sma20)} (harga {fmt_pct(pt.close / pt.sma20 - 1)} dari 20DMA)"
        lines.append(f"- **Infleksi jangka pendek (20DMA):** {sma20_txt}; reclaim 20DMA = {'YA' if pt.reclaim_20dma else 'belum'}.")
        if pt.oi_dd30 is not None:
            lines.append(f"- **Flush OI 30H:** turun {fmt_win(pt.oi_dd30, 1)} dari puncak OI 30 hari terakhir.")
        if pt.stables_chg30 is not None:
            lines.append(f"- **Likuiditas stablecoin 30H:** {fmt_pct(pt.stables_chg30)}.")
        if asset == "HYPE" and pt.buyback_yield is not None:
            lines.append(
                f"- **Yield pendapatan holder HYPE (disetahunkan):** {fmt_win(pt.buyback_yield, 1)} "
                f"(P/E {fmt_number(pt.pe, 1)}x"
                + (f", persentil {fmt_number(pt.pe_pct * 100, 0)}" if pt.pe_pct is not None else "")
                + ")."
            )
        rsi_txt = f"Daily RSI(14) {_num(pt.rsi14, 1)}, Weekly RSI(14) {_num(pt.wrsi14, 1)}"
        lines.append(f"- **Konteks momentum (bukan pemicu skor):** {rsi_txt}.")
        for warn in plan.warnings:
            lines.append(f"- **Catatan risiko:** {warn}")
        lines.append("")

        if zones:
            lines.append(f"#### Peta Zona Konfluensi Beli {asset}")
            lines.append("")
            lines.append("Level support struktural yang berdekatan (≤ 6%) digabung menjadi satu pita harga. Makin tinggi konfluensi, makin kuat historisnya sebagai lantai reversal.")
            lines.append("")
            lines.append("| Rentang Harga | Titik Tengah | Jarak | Konfluensi | Status | Pilar Penopang |")
            lines.append("| ---: | ---: | ---: | ---: | --- | --- |")
            for z in zones:
                rng = f"{fmt_px(z.low)} – {fmt_px(z.high)}"
                st = STATUS_LABELS[z.status]
                if z.invalidation_warning:
                    st += " ⚠ (< $60)"
                anchors = "; ".join(a.label for a in z.anchors)
                lines.append(
                    f"| {rng} | {fmt_px(z.mid)} | {fmt_pct(z.distance_pct)} | {z.strength} | {st} | {anchors} |"
                )
            lines.append("")

        lines.append(f"#### Rencana Eksekusi Tranche {asset} (Market vs Limit Ladder)")
        lines.append("")
        lines.append(plan.summary)
        lines.append("")
        if plan.legs:
            lines.append("| Kaki Order | Tipe | Harga Target | Jarak | Porsi | Alokasi IDR | Estimasi USD | Estimasi Koin | Alasan |")
            lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
            for leg in plan.legs:
                coins_txt = "—" if leg.coins is None else fmt_number(leg.coins, 4 if leg.coins >= 10 else 6)
                lines.append(
                    f"| {leg.label} | {leg.order_type.upper()} | {fmt_px(leg.price)} | {fmt_pct(leg.distance_pct)} | "
                    f"{fmt_win(leg.share, 0)} | {fmt_idr(leg.idr, 2)} | {fmt_usd(leg.usd, 1)} | {coins_txt} | {leg.note} |"
                )
            lines.append("")
    return lines


def rules_lines(cfg: dict) -> list[str]:
    rev = cfg["reversal"]
    return [
        "Lapisan reversal tidak mengubah pengali tranche v2. Tujuannya memisahkan dua pertanyaan yang sering tercampur:",
        "",
        "1. **DI MANA (Value Struktural):** Apakah harga sudah berada di area yang secara historis sering melahirkan reversal besar?",
        f"   - BTC (maks 4 poin): drawdown ≥ 25%, drawdown ≥ 50%, dekat/di bawah 200WMA (≤ {fmt_number(float(rev['btc_wma_buffer']), 2)}x), "
        f"MVRV murah (≤ persentil {fmt_number(float(rev['btc_mvrv_pct_cheap']) * 100, 0)} 4 thn atau MVRV < 1).",
        f"   - HYPE (maks 3 poin, eksperimental): drawdown ≥ 25%, drawdown ≥ 50%, "
        f"Mayer < {fmt_number(float(rev['hype_mayer_cheap']), 2)} atau P/E ≤ persentil {fmt_number(float(rev['hype_pe_pct_cheap']) * 100, 0)}.",
        "2. **KAPAN (Kelelahan Jual & Infleksi — aktif hanya jika drawdown ≥ 25%):** Apakah pisau jatuh sudah berhenti berdarah?",
        f"   - Kompresi volatilitas (+1): vol {rev['vol_short_days']}H < {fmt_number(float(rev['vol_compress_ratio']), 2)}x vol {rev['vol_long_days']}H (gejolak jual mereda, pasar membangun dasar).",
        f"   - Infleksi (+1): harga merebut kembali {rev['reclaim_sma_days']}DMA setelah berada di bawahnya ≥ {rev['reclaim_min_below_days']} dari {rev['reclaim_lookback_days']} hari sebelumnya, ATAU funding 7H negatif.",
        "",
        "Indikator TA klasik (Daily RSI < 30, Bullish RSI Divergence, Mayer ≤ persentil 15) sengaja ikut diuji di tabel bukti supaya terlihat transparan mana yang bekerja dan mana yang justru menangkap pisau jatuh.",
    ]


def backtest_lines(asset: str, block: dict) -> list[str]:
    bt = block["bt"]
    primary = int(bt["primary"])
    bounce = float(bt["bounce_target"])
    bounce_lbl = fmt_number(bounce * 100, 0) + "%"
    lines = [f"## Lapisan Reversal {asset}: bukti empiris (MAE vs MFE & probabilitas pantulan)", ""]
    if asset == "HYPE":
        lines.append(
            "**Sampel kecil (~2 tahun).** Angka HYPE adalah ilustrasi awal, bukan bukti multi-siklus."
        )
        lines.append("")
    lines.append(
        f"Horizon utama **{primary}H**. **Prob. Reversal** = persentase kejadian yang sempat memantul ≥ +{bounce_lbl} dalam {primary} hari "
        f"(diukur sampai high harian). **MAE** = median penurunan terdalam *setelah* beli (diukur sampai low harian — makin kecil makin aman dari pisau jatuh). "
        f"**MFE** = median puncak pantulan. **Asimetri** = MFE ÷ |MAE| (makin tinggi makin bagus)."
    )
    lines.append("")
    head = (
        f"| Sinyal | n {primary}H | Menang {primary}H | Reversal ≥{bounce_lbl} | Median {primary}H | "
        f"MAE {primary}H | MAE p90 | MFE {primary}H | Asimetri |"
    )
    sep = "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    if asset == "BTC":
        head += " OOS 2022+ Med | OOS MAE | OOS Rev |"
        sep += " ---: | ---: | ---: |"
    lines.extend([head, sep])

    for row in bt["rows"]:
        st = row["stats"][primary]
        cells = [
            row["label"],
            _n_cell(st),
            fmt_win(st["win"]),
            fmt_win(st["rev_prob"]),
            fmt_pct(st["median"]),
            fmt_pct(st["mae"]),
            fmt_pct(st["p90_mae"]),
            fmt_pct(st["mfe"]),
            _asym(st["asymmetry"]),
        ]
        if asset == "BTC":
            oos = row["oos"]
            cells += [fmt_pct(oos["median"]), fmt_pct(oos["mae"]), fmt_win(oos["rev_prob"])]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")

    # Ringkasan bacaan otomatis
    by_key = {row["key"]: row for row in bt["rows"]}
    base = by_key["baseline"]["stats"][primary]
    comp = by_key.get("value_and_compress", {}).get("stats", {}).get(primary)
    lines.append("### Bacaan reversal")
    lines.append("")
    if asset == "BTC":
        r4 = by_key["rev_4"]["stats"][primary]
        r4_oos = by_key["rev_4"]["oos"]
        r5 = by_key["rev_5"]["stats"][primary]
        traps = [by_key[k] for k in ("trap_rsi30", "trap_bull_div", "trap_mayer15") if k in by_key]
        lines.append(
            f"Baseline {primary}H: median {fmt_pct(base['median'])}, MAE {fmt_pct(base['mae'])}, asimetri {_asym(base['asymmetry'])}. "
            f"**Skor Reversal ≥ 4** (n={r4['n']}): median {fmt_pct(r4['median'])}, reversal ≥{bounce_lbl} di {fmt_win(r4['rev_prob'], 0)} kejadian, "
            f"**MAE turun drastis ke {fmt_pct(r4['mae'])}** (asimetri **{_asym(r4['asymmetry'])}**); "
            f"di luar sampel 2022+ tetap kuat: median {fmt_pct(r4_oos['median'])}, MAE {fmt_pct(r4_oos['mae'])}, reversal {fmt_win(r4_oos['rev_prob'], 0)} (n={r4_oos['n']}). "
            f"**Skor Reversal ≥ 5** (n={r5['n']}): median {fmt_pct(r5['median'])}, menang {fmt_win(r5['win'], 0)}, MAE {fmt_pct(r5['mae'])}, asimetri **{_asym(r5['asymmetry'])}**."
        )
        lines.append("")
        if comp and comp["n"]:
            lines.append(
                f"Efek kompresi volatilitas / reclaim 20DMA di zona value (n={comp['n']}): "
                f"median {fmt_pct(comp['median'])}, MAE {fmt_pct(comp['mae'])}, MFE {fmt_pct(comp['mfe'])}, asimetri {_asym(comp['asymmetry'])}. "
                "Menunggu volatilitas mereda di zona murah secara konsisten memotong risiko 'terlalu cepat menangkap pisau jatuh'."
            )
            lines.append("")
        if traps:
            trap_bits = []
            for t in traps:
                ts = t["stats"][primary]
                to = t["oos"]
                trap_bits.append(
                    f"{t['label'].replace('Jebakan TA: ', '')}: ALL {fmt_pct(ts['median'])} / MAE {fmt_pct(ts['mae'])}, "
                    f"OOS 2022+ {fmt_pct(to['median'])}"
                )
            lines.append("**Jebakan TA yang gagal di data historis:** " + "; ".join(trap_bits) + ".")
            lines.append("")
    else:
        r3 = by_key.get("rev_3", {}).get("stats", {}).get(primary)
        if r3 and r3["n"]:
            lines.append(
                f"Baseline {primary}H: median {fmt_pct(base['median'])}, MAE {fmt_pct(base['mae'])}, asimetri {_asym(base['asymmetry'])}. "
                f"Skor Reversal ≥ 3 (n={r3['n']}†): median {fmt_pct(r3['median'])}, menang {fmt_win(r3['win'], 0)}, "
                f"MAE {fmt_pct(r3['mae'])}, asimetri {_asym(r3['asymmetry'])}. Tetap ingat: sampel HYPE baru ~2 tahun."
            )
            lines.append("")

    if bt.get("shuffles"):
        lines.append("### Uji acak sinyal reversal (return & pengurangan MAE)")
        lines.append("")
        lines.append("| Sinyal | Potongan | n | Median | p (return) | MAE | p (MAE lebih kecil) |")
        lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: |")
        for sh in bt["shuffles"]:
            split = "semua" if sh["split"] == "all" else "2022+"
            pr = "—" if sh["p_ret"] is None else fmt_number(sh["p_ret"], 3)
            pm = "—" if sh["p_mae"] is None else fmt_number(sh["p_mae"], 3)
            lines.append(
                f"| {sh['label']} | {split} | {fmt_number(sh['k'], 0)} | {fmt_pct(sh['obs_ret'])} | {pr} | "
                f"{fmt_pct(sh['obs_mae'])} | {pm} |"
            )
        lines.append("")
    return lines


def console_zones(bundle: dict) -> str:
    """Output terminal ringkas & langsung eksekusi untuk `python -m cryptomonitor zones`."""
    rev_bundle = bundle.get("reversal") or {}
    lines = [f"=== ZONA REVERSAL & RENCANA DCA ({bundle['generated']}) ===", ""]
    for asset in ("BTC", "HYPE"):
        block = rev_bundle.get(asset)
        if not block:
            continue
        pt = block["point"]
        sc = block["score"]
        plan = block["plan"]
        vol_s = "n/a" if pt.vol_ratio is None else f"{fmt_number(pt.vol_ratio, 2)}x"
        lines.append(
            f"[{asset}] {fmt_px(pt.close)} (DD {fmt_win(pt.drawdown, 1)}) | "
            f"Fase: {PHASES[sc.phase]} | RevScore: {sc.score}/{sc.max_score} "
            f"(Val {sc.value_score}, Exh {sc.exhaustion_score}) | Vol20/60: {vol_s}"
        )
        lines.append(f"  Pilar aktif: {_parts_text(sc.parts)}")
        for w in plan.warnings:
            lines.append(f"  ! {w}")
        lines.append("  Zona beli konfluensi:")
        for z in block["zones"]:
            if z.status == "above":
                continue
            tag = "<<< HARGA SEKARANG" if z.status == "in_zone" else "limit"
            warn = " [DI BAWAH $60!]" if z.invalidation_warning else ""
            anchors = " + ".join(a.label for a in z.anchors[:3])
            lines.append(
                f"    - {fmt_px(z.low)}–{fmt_px(z.high)} ({fmt_pct(z.distance_pct)}, str={z.strength}) "
                f"{tag}{warn} :: {anchors}"
            )
        if plan.legs:
            lines.append(f"  Rencana Tranche ({fmt_idr(plan.total_idr, 2)}):")
            for leg in plan.legs:
                coins_s = "" if leg.coins is None else f" (~{fmt_number(leg.coins, 4 if leg.coins >= 10 else 6)} {asset})"
                lines.append(
                    f"    * {fmt_win(leg.share, 0):>4s} {leg.order_type.upper():<6s} @ {fmt_px(leg.price)} ({fmt_pct(leg.distance_pct)}) "
                    f"= {fmt_idr(leg.idr, 2)}{coins_s} — {leg.note}"
                )
        lines.append("")
    return "\n".join(lines)
