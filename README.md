# Monitor sinyal beli & jual BTC & HYPE

Catatan DCA gue (Andreas). Tiap 14 hari gue tetap beli, skor cuma ngatur pengalinya: BTC dasar Rp 30jt, HYPE dasar Rp 7,5jt, mentok 2x. Bukan robot trading, bukan saran buat orang lain.

HYPE punya bendera invalidation: kalau daily close di bawah $60, tranche HYPE hari itu nol. Besoknya kalau nutup lagi di atas $60, belinya boleh nyala lagi.

Ada tiga lapis:

- **Skor v2 (beli).** Ngatur pengali tranche. Aturannya dikunci, nggak berubah.
- **Lapisan siklus (jual + konteks value).** Skor panas nentuin kapan mulai jual bertahap, skor value nunjukin seberapa dalam harga sudah murah. Lapisan ini nggak nyentuh tranche v2.
- **Lapisan reversal & zona beli (v4).** Membedakan fase *pisau jatuh* dari *base-building / reversal awal* (kompresi volatilitas + reclaim 20DMA di atas value struktural), mengelompokkan level support + rak volume OHLCV menjadi **zona konfluensi beli**, dan menerjemahkan tranche v2 menjadi rencana eksekusi market vs limit ladder. Juga nggak mengubah pengali tranche v2.

Keluarannya `report.md` (angka, zona, dan bukti MAE/MFE) dan `dashboard.html` (workstation grafik interaktif dengan overlay zona beli, sub-panel kompresi volatilitas, kalkulator limit ladder, dan tabel bukti empiris — buka langsung di browser tanpa server).

## Pasang

Python 3.11 atau lebih baru. Nggak ada API key.

```bash
pip install -r requirements.txt
pytest
```

`pytest` cuma buat tes logika sinyal. Buat jalanin monitornya, stdlib cukup.

## Jalanin

```bash
python -m cryptomonitor fetch      # tarik data (+OHLCV, arsip funding di-cache per bulan) ke data/monitor.db
python -m cryptomonitor backtest   # hitung ulang v1/v2/siklus/reversal, tulis report.md + dashboard.html
python -m cryptomonitor score      # skor hari ini, sekalian segarkan laporan
python -m cryptomonitor zones      # cetak cepat fase reversal, peta zona beli konfluensi, dan rencana limit ladder
python -m cryptomonitor all        # fetch + backtest + skor
python -m cryptomonitor serve      # nyalakan Always-On Desk di http://localhost:8800 (auto-sync tiap 6 jam)
python -m cryptomonitor briefing   # tulis snapshot statis briefing.html dari data live saat ini
python -m cryptomonitor digest     # cetak Playbook & Konklusi (--send-tg untuk kirim ke Telegram)
python -m cryptomonitor alert-check --send-tg  # cek & kirim guardrail alert (deduplikasi 6 jam)
python -m cryptomonitor lp-pulse --sync        # jalankan 3-Chain LP Pulse Census (Elysium/RH wallets.db + Solana Helius RPC)
./run.sh
```

## Always-On Briefing, Holdings (BTC · HYPE · SOL · NVDA) & 3-Chain LP Desk (Mac mini)

Halaman *always-on* bergaya editorial *Week Ahead* yang otomatis memperbarui data setiap **6 jam sekali** (plus tombol **↻ Refresh** manual kapan saja):

- **Kesimpulan & Playbook Harian:** posture ringkas + 3 pilar aksi (Holdings, Prioritas LP 3 Chain, Makro/ETF & Guardrail) + banner active alert.
- **Holdings Chart & Zona DCA (BTC · HYPE · SOL — tanpa budget Rp):** grafik harga SVG 90 hari lengkap dengan pita **Zona DCA #1 (Pullback)** & **Zona DCA #2 (Deep Value)** dari High-Volume Node OHLCV + 20/50/200DMA + swing low 90H, posisi di range 90H, **Berita & Sentimen live (Google News RSS)**, catalyst, serta konklusi aksi per koin (termasuk guard HYPE \$60).
- **NVDA Holding Spotlight & Mega-Cap Earnings:** panel khusus **NVDA** (grafik 90H / level map 52W+SMA + Zona Add #1/#2, P/E, 52W High/Low, Next Earnings & EPS Fcst, cross-check pool stock-token `NVDA/WETH` di RH Chain, berita & sentimen) berdampingan dengan kalender earnings mega-cap & catalyst watchlist.
- **IHSG Exit & Re-Entry Watch (Asing · MSCI · Politik · Big-Cap IDX):** dirancang khusus untuk strategi *exit → kas → cari titik re-entry terbaik* di IHSG — memantau live `IDX:COMPOSITE` (level map 52W/SMA20/50/200), proxy asing `AMEX:EIDO` (MSCI Indonesia ETF), barometer stres `USD/IDR` (`FX_IDC:USDIDR`), tabel Big-Cap IDX (`BBCA`, `BBRI`, `BMRI`, `BBNI`, `TLKM`, `ASII`, `AMMN`, `BREN` dengan `P/E`, `P/BV`, drawdown 52W, & Zona Re-Entry #1), feed 3-jalur berita (Arus Asing Net Buy/Sell · MSCI Indonesia · Politik/Rupiah), jadwal review MSCI berikutnya, serta **Skor Kesiapan Re-Entry 0–5** dengan verdict tegas (`STAY IN CASH` / `HOLD CASH · RELIEF RALLY` / `SIAP CICIL RE-ENTRY`).
- **Forex Factory USD Red + Skenario Dampak ke Crypto:** setiap event USD Red menampilkan **Fcst / Prior**, countdown WIB, plus skenario **▲ Aktual > Estimasi** vs **▼ Aktual < Estimasi** dampaknya ke Crypto & LP.
- **In-Depth BTC Spot ETF:** kartu 6 kolom mingguan (`MON–FRI + WEEK`) + **bar chart 1 bulan terakhir (SVG)**, arus 5D/10D/30D/Cumulative, streak harian, rasio hari hijau, dan klasifikasi rezim institusi.
- **3-Chain LP Pulse & Scanner + Fault-LP Hook (0 RPC berbayar):** DefiLlama TVL/Vol/Fees/Vol-per-TVL + scanner pool live **Robinhood Chain (4663)** & **Elysium (99901)** dengan skor **Pre-Flight (`OK/CAUTION/HIGH RISK`)** dan tombol **`Audit CA →`** ke `Fault-LP-Detector`, plus **Solana Meteora DLMM** memakai aturan **LOTO 28 Nov 2026** (`umur ≥ 6j`, `1h ≤ +5%`, badge `🎯 PICK` & `FLIP OK`).
- **Halaman Khusus `/lp-pulse` (3-Chain LP Pulse Poster — gaya *The Liquid Fleet*):** poster dark-mode 3 kolom (**Activity + How They Set Up**, **Hold Time Pays + Range Depth/Width Pays + Insight Emas**, **Most Opened Pools + Last 5 Days**) dengan tab **Solana**, **Elysium**, & **Robinhood Chain**, toggle **24H / 7D**, dan **Poster Mode**:
  - **Elysium & Robinhood Chain:** census on-chain langsung dari `wallets.db` lokal Mac mini (0 RPC tambahan, filter `launch=0` & bot `<10s`).
  - **Solana (Opsi B — Helius RPC + Meteora Data API):** auto-deteksi `SOLANA_RPC_URL` dari `dlmm-flip-terminal/.env` (atau isi di ⚙ Settings) untuk discover wallet LP publik aktif di top pools (`getProgramAccounts` dataSlice + Helius Enhanced Tx, hemat ~150–300 CU per sync 6 jam) lalu hydrate PnL/hold/depth via Meteora Data API (0 Helius RPC) + hook opsional **Dune Analytics API**.
- **3 Harness Terintegrasi:**
  1. **Telegram 6H Digest & Guardrail Alert** (HYPE guard \$60, USD Red < 2,5j, ETF ±\$1B, NVDA gerak ≥4%/earnings, IHSG Re-Entry ≥4/5 & Rupiah/IHSG stress, Alchemy RPC ≥85%, IPS LP cap >10%).
  2. **Interactive Double-Beta Stress Test (`-15%` / `-25% BTC`)** memakai 60H realized beta live (`BTC`, `ETH`, `HYPE`, `SOL`, `NVDA`, `IHSG`) untuk mengukur risiko gabungan Spot + LP + Saham.
  3. **Mac mini Cross-Terminal Harness (read-only, 0 RPC)** untuk `rh_wallet_finder`/`rh_terminal`, `elysium-wallet-finder`/`elysium_terminal`, `dlmm-flip-terminal`, dan `fund.db` (hard cap 10% IPS).

- **Double-click di Mac mini:** buka `Buka Briefing.command` → otomatis jalan di `http://localhost:8800` (`http://localhost:8800/lp-pulse` untuk poster LP Pulse; akses iPhone via Tailscale; tidak bentrok dengan `8501`/`8502`/`8891`/`7799`).
- **Jalan 24/7 otomatis (`launchd` KeepAlive · sync 6 jam):**
  ```bash
  ./deploy/install_briefing_launchd.sh            # pasang + hidupkan 24/7 (bind 0.0.0.0:8800)
  ./deploy/install_briefing_launchd.sh --remove   # copot
  ```
- **Kalau ada data yang belum kebaca:** halaman tetap tampil dengan sisanya, bagian yang gagal disebut di banner dan dicoba lagi otomatis (10 detik, lalu makin jarang sampai 15 menit). Setelah restart, data terakhir tampil duluan. Kalau tab Sistem bilang folder ditahan macOS, klik **Allow** di layar Mac mini-nya atau isi path folder di Pengaturan. Rinciannya di `logs/briefing.log`.
- **Halaman utama = The Wire (`/`):** desk dan Wire jadi satu halaman, dibagi per tab: Hari Ini (tindakan, playbook,
  neraca makro, posisi, analisa), Terminal, Aset, IHSG, Makro & ETF, LP, Berita, Tools (stress test, tranche DCA, uji range LP,
  ukuran posisi), Sistem (kualitas data dan status aplikasi lain). Mode **Full Desk** nampilin semuanya dalam satu scroll,
  **Week Card** versi ringkas. `/wire` dan `/desk` membuka halaman yang sama.
  Tekan `/` buat cari perintah, `1` sampai `9` buat pindah tab. Pengaturan ada di tombol ⚙.
  Skor makro cuma rangkuman arah, belum di-backtest, dan nggak mengubah aturan DCA v2.
  Tab Makro juga nampilin berapa persen dari 200 koin terbesar yang naik, sektor terkuat dan terlemah, dan koin yang turun jauh
  tapi mulai naik. Tab LP nampilin bunga stablecoin per tingkat risiko, fee protokol 7 hari, dan protokol yang dananya naik.
  Semuanya bacaan dari CoinGecko dan DefiLlama, bukan sinyal.
  Lihat dengan data contoh: `python3 scripts/check_wire_layout.py --serve 8811`.
- **Tab Terminal (gaya Bloomberg, khusus kripto):** ketik kode di baris perintah atau lewat `/`.
  `HYPE` atau `BTC 4h` buka layar aset (candle dengan zona DCA, order book, funding, OI, long/short, fundamental, opsi, berita),
  `FUND` funding Hyperliquid lawan Binance dan Bybit, `OPT ETH` opsi Deribit, `LIQ` likuidasi OKX 24 jam.
  `CARI` nyari koin, token, atau alamat kontrak apa pun di CoinGecko dan DexScreener, plus berita yang nyebut namanya. Nama yang
  bukan kode langsung dicari juga, jadi cukup ketik misalnya `pepe`. Semuanya jalan tanpa Claude atau AI lain.
  Bisa dibuka langsung lewat link, contoh `http://localhost:8800/#go/HYPE/4h`. Semua sumber gratis tanpa API key.
  `PORT` portofolio lo: isi wallet Hyperliquid (cukup alamat publik, read-only) digabung catatan manual buat koin di tempat lain.
  Isinya total nilai, P&L, modal rata-rata, jarak likuidasi, dan funding. Modal rata-rata juga muncul di chart aset, kalkulator DCA,
  dan stress test. Semua disimpan di `data/monitor.db` lokal. Halaman ini nggak pakai password, jadi siapa pun yang bisa buka
  port `8800` di jaringan lo bisa lihat angkanya.
  `FED` peluang keputusan tiap rapat (Polymarket) dicek silang dengan kontrak Fed Funds, `YLD` kurva yield resmi US Treasury plus
  yield riil, `CORR` korelasi harian kripto, saham, emas, dolar, dan yield, lengkap dengan sumbangan risiko tiap koin di PORT.
  `FLOW` duit lagi masuk ke kripto atau ke tempat lain: suplai stablecoin, ETF BTC spot, posisi manajer aset di CME, dan uang yang
  beneran masuk ke ETF sektor saham, emas, obligasi, dan kas. Status kripto butuh minimal dua sumber yang sepakat.
  `RRG` siapa yang lagi kuat dibanding S&P 500, BTC, atau kas dolar. `FLOW` dan `RRG` nampilin hasil ujinya sendiri: dua-duanya
  gambaran keadaan sekarang, belum ada yang kebukti bisa nebak harga.
  `SIM -30,5` harta lo kalau BTC turun 30% dan dolar naik 5% terhadap rupiah, atau ulangi kejadian asli kayak Maret 2020.
  Isinya dari PORT, ditambah rupiah, saham, dan LP yang lo catat di layarnya (disimpan lokal).
  `ASIM` berapa yang boleh dibeli di BTC, HYPE, atau NVDA kalau rugi maksimalnya sudah ditentukan, plus batas rugi, target, dan
  peluang realistisnya. Taruhan yang dicatat dipantau tiap 5 menit dan dikabarin lewat Telegram waktu kena. Angkanya dari
  `scripts/asym_study.py`, bisa dihitung ulang kapan aja (sekitar 10 detik, tanpa API key). Gantiin meteran Priced-In yang lama.
  `LPH` hasil LP lo dibanding kalau tokennya didiemin, dari posisi yang sudah ditutup. Wallet diisi di Pengaturan.
  Bacaannya pakai aturan tetap yang belum di-backtest, dan nggak mengubah aturan DCA v2.
  Likuidasi cuma dari OKX, jadi bukan total pasar. Dari shell atau agent:
  ```bash
  python3 -m cryptomonitor term HYPE          # teks siap baca; tambah --json buat data lengkap
  python3 -m cryptomonitor term PORT          # portofolio, tanpa alamat wallet
  python3 -m cryptomonitor term SIM -30,5     # simulasi harta lo
  python3 -m cryptomonitor term ASIM          # batas rugi, target, dan peluang
  python3 -m cryptomonitor term check         # tes langsung semua sumber, exit 1 kalau ada yang gagal
  ```
  Chart memakai [TradingView Lightweight Charts](https://www.tradingview.com/) (Apache-2.0), disimpan di `cryptomonitor/static/`.
- **Widget iPhone (Scriptable):** `ios/LP Desk Vital.js` (Morning Card + Catalyst & Signal + IHSG Watch) dan
  `ios/AGY Office.js` (status agent), feed `/api/widget/desk` & `/api/widget/agy`. Panduan: [`ios/README.md`](ios/README.md).

Ambang ada di `config.toml`. Jangan digeser cuma biar tabelnya hijau. Kalau lo ubah, tes yang ngunci angka itu (`tests/test_signals.py`, `tests/test_cycle.py`, `tests/test_reversal.py`) harus diubah juga, dan laporan wajib bilang aturannya beda.

## Skor v2, singkat

v1 (F&G < 20 + di bawah 200DMA + drawdown > 25%, sinyal kalau ketiganya nyala) kalah dari beli buta. v2 buang 200DMA. F&G sendirian juga nggak dapat poin.

- Drawdown dari ATH 25% sampai di bawah 50%: 2 poin → 1,5x
- Drawdown ≥ 50%: 3 poin → 2x
- Funding rata-rata 7 hari negatif: +1, cuma kalau drawdown sudah ≥ 25%
- BTC saja: F&G < 20 dan ETF 5 hari keluar antara $500jt dan $1M: +1, juga cuma kalau drawdown sudah masuk. Alirannya di-lag 1 hari
- ETF keluar ≥ $1M: bendera doang, nggak nambah poin

Angka lengkap, dalam sampel vs luar sampel, sama simulasi DCA ada di `report.md` setelah lo jalanin backtest.

## Lapisan siklus, singkat

Tiap hari masuk satu zona: AKUMULASI DALAM, AKUMULASI, NETRAL, DISTRIBUSI, atau DISTRIBUSI KUAT.

Skor panas BTC (maks 8):

- MVRV dan Mayer multiple, masing-masing 1 poin di persentil ≥ 85 dari 4 tahun terakhir, 2 poin di persentil ≥ 95
- Ambang klasik (MVRV ≥ 3,5, Pi Cycle, harga ≥ 5x 2YMA): 2 poin
- Funding 30 hari ≥ 30% setahun: 1 poin. F&G rata-rata 30 hari ≥ 75: 1 poin

Skor panas HYPE (maks 5, eksperimental): Mayer ≥ 1,5 / ≥ 2,0, P/E di persentil ≥ 85 riwayatnya, funding, F&G.

Tangga jual, porsi dari koin yang dipegang per tanggal tranche: skor ≥ 2 → 5%, ≥ 4 → 10%, ≥ 6 → 20%. Skor panas dimatiin kalau drawdown sudah ≥ 25%, jadi satu hari nggak pernah sekaligus "beli 1,5x" dan "jual".

Skor value (maks 4, konteks doang): drawdown ≥ 50%, Mayer < 0,8, harga di bawah 200WMA, MVRV < 1.

Yang perlu lo tahu sebelum makai sisi jual:

- Skor panas ≥ 4 punya median return 365 hari negatif di backtest BTC, tapi n-nya belasan dan puncak siklus cuma ada empat.
- Skor panas **nggak nangkap puncak Okt 2025**. Di hari ATH skornya 0. Puncak yang "dingin" lolos.
- Jual lalu kasnya didiemin kalah dari tahan-terus di sebagian besar titik mulai. Yang ngasih hasil di simulasi itu jual lalu beli lagi pas drawdown ≥ 50%.
- HYPE cuma punya satu siklus. Angkanya ilustrasi.

Detail dan tabelnya di `report.md`. Ambang ada di `[cycle]` di `config.toml`, dikunci `tests/test_cycle.py`.

## Lapisan reversal & zona beli terbaik (v4), singkat

Drawdown sendirian mengukur jarak dari puncak, belum mengukur apakah tekanan jual sudah reda. Lapisan v4 memisahkan:

- **Pilar Value Struktural (DI MANA reversal biasanya terjadi):**
  - BTC (maks 4): drawdown ≥ 25%, drawdown ≥ 50%, dekat/di bawah 200WMA (≤ 1,05x), MVRV ≤ persentil 15 (4 thn) atau < 1.
  - HYPE (maks 3, eksperimental): drawdown ≥ 25%, drawdown ≥ 50%, Mayer < 0,85 atau P/E ≤ persentil 25.
- **Pilar Kelelahan / Infleksi (KAPAN pisau jatuh berhenti — aktif hanya jika drawdown ≥ 25%):**
  - Kompresi volatilitas (+1): vol 20H < 0,75x vol 60H (gejolak jual mereda, pasar membangun lantai).
  - Infleksi (+1): harga merebut kembali 20DMA setelah berada di bawahnya ≥ 10 dari 14 hari terakhir, atau funding 7H negatif.
- **Peta Zona Konfluensi & Limit Ladder:** Menggabungkan level valuasi, siklus, rak volume tinggi 1 tahun (High-Volume Nodes dari OHLCV), dan swing low historis menjadi pita harga, lalu menyusun split eksekusi market vs limit order sesuai fase (`REVERSAL AWAL`, `BASE-BUILDING`, `VALUE DALAM — MASIH GEJOLAK`, `KOREKSI — PISAU JATUH`).
- **Jebakan TA yang ikut diuji transparan:** Daily RSI(14) < 30, Bullish RSI Divergence, dan Mayer ≤ persentil 15 ikut ditampilkan di tabel MAE/MFE supaya kelihatan jelas bahwa ketiganya sering kalah dan memperdalam MAE di luar sampel.

Ambang ada di `[reversal]` di `config.toml`, dikunci `tests/test_reversal.py`.

## Data

Semua sumber publik, tanpa kunci:

| Apa | Dari mana |
| --- | --- |
| Harga BTC harian | `data-api.binance.vision` (spot). `api.binance.com` sering HTTP 451 di luar region Binance |
| Funding BTC | Arsip bulanan `data.binance.vision`. Bulan yang belum terbit diisi funding OKX |
| Harga, funding, OI HYPE | `api.hyperliquid.xyz` info |
| Fear & Greed | `api.alternative.me` |
| ETF BTC | `farside.co.uk` pakai user-agent browser. Kalau Cloudflare nolak, jatuh ke CSV `firsthandbitcoin.com` yang total hariannya sama dengan kolom Total Farside. Gagal dua-duanya? Skor tetap jalan, poin ETF cuma nol |
| Stablecoin | DefiLlama. Konteks, bukan komponen skor |
| Dominasi BTC | CoinGecko, snapshot hari ini. Riwayatnya kunci pro |
| USD/IDR | Yahoo `USDIDR=X` |
| Harga BTC 2010–2017 + MVRV | CoinMetrics community API. Cuma buat lapisan siklus |
| Pendapatan & fee Hyperliquid | DefiLlama. Buat P/E HYPE |
| Market cap HYPE | CoinGecko, 365 hari terakhir |
| OI BTC | OKX. Endpoint OI futures Binance 451 di mesin ini. OI nggak masuk skor |

Satu sumber error nggak membatalkan yang lain.

## Cron

### Mac: launchd

Di Mac, pakai launchd biar jalan sendiri tiap hari 07:15 waktu lokal (dan kejar begitu Mac bangun kalau tadi lagi sleep):

```bash
./deploy/install_launchd.sh            # pasang + langsung jalan sekali
./deploy/install_launchd.sh --remove   # copot
```

Butuh Python 3.11+ (`brew install python@3.13`). Jam bisa diganti: `HOUR=8 MINUTE=0 ./deploy/install_launchd.sh`. Log di `logs/launchd.log`.

Atau cron biasa (Linux, atau Mac kalau lo lebih suka):

```cron
# tiap hari 07:15 WIB = 00:15 UTC
15 0 * * * cd /path/ke/repo && mkdir -p logs && /usr/bin/python3 -m cryptomonitor all >> logs/cron.log 2>&1
```

Ganti `/path/ke/repo` dan path `python3` sesuai mesin lo. `data/*.db` sama `logs/` nggak ikut ke git.

## Format angka

Titik buat ribuan, koma buat desimal. `jt` = juta, `M` = miliar. Rp 30jt, Rp 7,5jt, $500jt, $1M, +3,9%.

## Tes

```bash
pytest
```

Tesnya nggak nyentuh jaringan. Yang dicek: skor v2, invalidation HYPE, lag ETF, grid 14 hari, format angka, parser Farside, plus lapisan siklus (persentil tanpa lihat masa depan, skor panas, tangga jual, simulasi).
