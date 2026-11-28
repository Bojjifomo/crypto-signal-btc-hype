# Laporan sinyal beli & jual — BTC & HYPE

Dibikin 2026-11-28 17:36 UTC. Buat Andreas, bukan saran buat orang lain.

Gue kunci aturannya dulu di `config.toml`, baru habis itu mesin ini ngitung. Ambang nggak digeser setelah angkanya keluar. Kalau hasil v2 jelek, ya gue tulis jelek.

## Ringkasan: hari ini ngapain

| | BTC | HYPE |
| --- | --- | --- |
| Harga | $59.492 (candle belum tutup) | $62,27 (candle belum tutup) |
| Zona siklus | **AKUMULASI DALAM** | **AKUMULASI** |
| Fase reversal (v4) | **VALUE DALAM — MASIH GEJOLAK** | **KOREKSI — PISAU JATUH** |
| Skor reversal | **4 dari 6** (value 4, reda 0) | **1 dari 5** (value 1, reda 0) |
| Beli, per tranche 14 hari (v2) | **Rp 60jt** (2x) | **Rp 11,25jt** (1,5x) |
| Jual, per tranche 14 hari | **0%**, tahan | **0%**, tahan |
| Skor panas | 0 dari 8 | 0 dari 5 |
| Skor value | 2 dari 4 | 0 dari 4 |
| Level terdekat di atas | $62.329 (+4,8%): Drawdown 50% dari ATH (v2 naik ke 2x) | $70,61 (+13,4%): 200DMA |
| Level terdekat di bawah | $57.413 (-3,5%): Mayer 0,8 (value +1) | $56,49 (-9,3%): Mayer 0,8 (value +1) |

- **BTC:** Harga sudah di wilayah yang dulu murah. Beli sesuai tranche v2, jangan jual.
- **HYPE:** Drawdown sudah masuk inti v2. Beli sesuai tranche v2, jangan jual.

Beli itu aturan v2 yang lama, nggak berubah. Jual itu lapisan siklus yang baru. Buktinya jauh lebih tipis dari sisi beli (puncak siklus BTC cuma ada 4), baca bagiannya di bawah sebelum dipakai.

## Analisa Reversal & Peta Zona Beli Terbaik (v4)

### BTC: VALUE DALAM — MASIH GEJOLAK (Skor Reversal 4/6)

> Area valuasi sudah sangat murah, tapi volatilitas masih tinggi (tekanan jual belum benar-benar reda). Eksekusi terbaik: cicil sebagian di harga sekarang, sisanya pasang limit bertahap di zona konfluensi bawah.

- **Skor Reversal 4/6** — Value struktural 4, kelelahan/infleksi 0 (drawdown ≥ 25%, drawdown ≥ 50%, dekat/di bawah 200WMA, MVRV murah (≤ persentil 15 / < 1)).
- **Kompresi volatilitas (vol 20H ÷ vol 60H):** 1,17x (vol 20H 44% vs vol 60H 38% — masih tinggi).
- **Infleksi jangka pendek (20DMA):** $64.467 (harga -7,7% dari 20DMA); reclaim 20DMA = belum.
- **Flush OI 30H:** turun 30,1% dari puncak OI 30 hari terakhir.
- **Likuiditas stablecoin 30H:** -5,7%.
- **Konteks momentum (bukan pemicu skor):** Daily RSI(14) 25,9, Weekly RSI(14) 33,4.
- **Catatan risiko:** OI futures turun 30,1% dari puncak 30H — leverage spekulatif sudah banyak tersapu.

#### Peta Zona Konfluensi Beli BTC

Level support struktural yang berdekatan (≤ 6%) digabung menjadi satu pita harga. Makin tinggi konfluensi, makin kuat historisnya sebagai lantai reversal.

| Rentang Harga | Titik Tengah | Jarak | Konfluensi | Status | Pilar Penopang |
| ---: | ---: | ---: | ---: | --- | --- |
| $65.493 – $68.307 | $66.900 | +12,5% | 6 | di atas harga | 200WMA (historis win 90%–100%); MVRV persentil 15 (1,24) |
| $61.394 – $63.264 | $62.329 | +4,8% | 2 | di atas harga | Drawdown 50% dari ATH (v2 2x) |
| $57.413 – $57.800 | $57.606 | -3,2% | 4 | TARGET LIMIT | Swing low (2026-07-01); Mayer 0,8 (value +1) |
| $49.863 – $52.699 | $51.281 | -13,8% | 6 | TARGET LIMIT | Realized Price / MVRV 1,0 (win 88%–96%); Drawdown 60% dari ATH (zona bear dalam) |

#### Rencana Eksekusi Tranche BTC (Market vs Limit Ladder)

Zona valuasi sudah dalam tapi volatilitas masih tinggi: pecah tranche — sebagian beli sekarang untuk kunci posisi di area murah, sisanya pasang limit di zona konfluensi bawah.

| Kaki Order | Tipe | Harga Target | Jarak | Porsi | Alokasi IDR | Estimasi USD | Estimasi Koin | Alasan |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Eksekusi sekarang (Market / DCA) | MARKET | $59.492 | 0,0% | 40% | Rp 24jt | $1.312 | 0,022051 | Kunci alokasi jadwal 14 hari |
| Limit Zona #1 (konfluensi 4) | LIMIT | $57.606 | -3,2% | 35% | Rp 21jt | $1.148 | 0,019926 | Swing low (2026-07-01) + Mayer 0,8 (value +1) |
| Limit Zona #2 (konfluensi 6) | LIMIT | $51.281 | -13,8% | 25% | Rp 15jt | $820 | 0,015988 | Realized Price / MVRV 1,0 (win 88%–96%) + Drawdown 60% dari ATH (zona bear dalam) |

### HYPE: KOREKSI — PISAU JATUH (Skor Reversal 1/5)

> Drawdown sudah masuk, tapi struktur value belum dalam dan volatilitas masih tinggi. Jalankan DCA rutin tanpa buru-buru all-in; tunggu kompresi volatilitas atau area konfluensi lebih dalam.

- **Skor Reversal 1/5** — Value struktural 1, kelelahan/infleksi 0 (drawdown ≥ 25%).
- **Kompresi volatilitas (vol 20H ÷ vol 60H):** 1,12x (vol 20H 77% vs vol 60H 69% — masih tinggi).
- **Infleksi jangka pendek (20DMA):** $66,40 (harga -6,2% dari 20DMA); reclaim 20DMA = belum.
- **Likuiditas stablecoin 30H:** -5,7%.
- **Yield pendapatan holder HYPE (disetahunkan):** 6,7% (P/E 15,0x, persentil 32).
- **Konteks momentum (bukan pemicu skor):** Daily RSI(14) 37,3, Weekly RSI(14) 45,4.
- **Catatan risiko:** HYPE hanya 3,8% di atas batas invalidation $60. Perhatikan: zona value dalam HYPE (Mayer < 0,85 / DD 50%) berada di sekitar atau di bawah $60.

#### Peta Zona Konfluensi Beli HYPE

Level support struktural yang berdekatan (≤ 6%) digabung menjadi satu pita harga. Makin tinggi konfluensi, makin kuat historisnya sebagai lantai reversal.

| Rentang Harga | Titik Tengah | Jarak | Konfluensi | Status | Pilar Penopang |
| ---: | ---: | ---: | ---: | --- | --- |
| $71,86 – $74,05 | $72,96 | +17,2% | 1 | di atas harga | Drawdown 25% dari ATH (v2 1,5x) |
| $60,00 – $60,91 | $60,46 | -2,9% | 8 | TARGET LIMIT | Rak volume tinggi 1 thn (8,2% vol); Mayer 0,85 (value murah HYPE); Batas invalidation HYPE ($60) |
| $55,64 – $57,34 | $56,49 | -9,3% | 2 | TARGET LIMIT ⚠ (< $60) | Mayer 0,8 (value +1) |
| $46,40 – $48,64 | $47,52 | -23,7% | 5 | TARGET LIMIT ⚠ (< $60) | Drawdown 50% dari ATH (v2 2x); P/E persentil 25 (~11,2x) |
| $38,91 – $41,18 | $40,04 | -35,7% | 5 | TARGET LIMIT ⚠ (< $60) | Rak volume tinggi 1 thn (3,5% vol); Drawdown 60% dari ATH (zona bear dalam) |
| $37,59 – $38,74 | $38,16 | -38,7% | 1 | TARGET LIMIT ⚠ (< $60) | Swing low (2026-05-14) |
| $33,91 – $34,94 | $34,42 | -44,7% | 1 | TARGET LIMIT ⚠ (< $60) | Swing low (2026-04-02) |

#### Rencana Eksekusi Tranche HYPE (Market vs Limit Ladder)

Koreksi belum menunjukkan kompresi volatilitas: setengah beli terjadwal sekarang, setengahnya pasang limit di zona support di bawah.

| Kaki Order | Tipe | Harga Target | Jarak | Porsi | Alokasi IDR | Estimasi USD | Estimasi Koin | Alasan |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Eksekusi sekarang (Market / DCA) | MARKET | $62,27 | 0,0% | 60% | Rp 6,75jt | $369 | 5,925342 | Kunci alokasi jadwal 14 hari |
| Limit Zona #1 (konfluensi 8) | LIMIT | $60,46 | -2,9% | 40% | Rp 4,5jt | $246 | 4,068495 | Rak volume tinggi 1 thn (8,2% vol) + Mayer 0,85 (value murah HYPE) |

## Skor beli hari ini (v2)

USD/IDR 18.295. Dominasi BTC 57,8%. Stablecoin $281,4M (2026-11-28).

### BTC

Harga $59.492 (Rp 1,09M). ATH $124.659, drawdown 52,3%. Harga ini candle yang belum tutup.

- F&G 10 (Extreme Fear). Nggak masuk skor sendirian.
- 200DMA $71.766. Cuma buat lihat skor v1, nggak dipakai v2.
- Funding rata-rata 7H +0,0034% per interval.
- ETF 5 print (lag 1 hari) -$2,3M.
- Bendera kapitulasi ETF nyala (keluar ≥ $1M). Nggak nambah poin.
- Skor v2 **3** (drawdown 3, funding 0, ETF 0) → **2x** → tranche **Rp 60jt**.
- Skor v1 (pembanding) 3: F&G 1, di bawah 200DMA 1, drawdown 1.
- OI terakhir $1,93M (2026-11-28).

### HYPE

Harga $62,27 (Rp 1,14jt). ATH $97,27, drawdown 36,0%. Harga ini candle yang belum tutup.

- F&G 10 (Extreme Fear). Nggak masuk skor sendirian.
- 200DMA $70,61. Cuma buat lihat skor v1, nggak dipakai v2.
- Funding rata-rata 7H +0,0009% per interval.
- ETF 5 print (lag 1 hari) n/a.
- Invalidation close < $60: nggak nyala.
- Skor v2 **2** (drawdown 2, funding 0, ETF 0) → **1,5x** → tranche **Rp 11,25jt**.
- Skor v1 (pembanding) 3: F&G 1, di bawah 200DMA 1, drawdown 1.
- OI terakhir $1,15M (2026-11-28).

Cek silang CoinGecko (bukan sumber backtest): BTC CoinGecko $59475 vs DB 59492.01; HYPE CoinGecko $62.28 vs DB 62.27.


## Zona siklus hari ini

### BTC: AKUMULASI DALAM

- Tren: turun (di bawah 200DMA yang turun). Konteks doang, 200DMA nggak punya edge di backtest.
- Mayer (harga ÷ 200DMA) 0,83, persentil 10 dari 4 tahun terakhir.
- MVRV 1,13 (persentil 5 dari 4 tahun terakhir). Realized price kira-kira $52.699. Data on-chain telat 1 hari.
- 200WMA $68.307, harga -12,9% dari situ.
- Ambang klasik: Pi Cycle 0,51 (nyala di 1), harga 0,67x 2YMA (nyala di 5).
- Funding 30H disetahunkan +4,8% (panas di +30%). F&G rata-rata 30H 21 (panas di 75).
- Skor panas **0** dari 8 (nggak ada yang nyala) → nggak jual.
- Skor value **2** dari 4 (drawdown ≥ 50% 1, di bawah 200WMA 1).

Peta harga BTC. Di tiap level ini ada aturan yang berubah status:

| Harga | Jarak | Level | Sisi |
| ---: | ---: | --- | --- |
| $130.011 | +118,5% | MVRV 2,47 = persentil 95 (panas) | jual |
| $124.659 | +109,5% | ATH | info |
| $119.457 | +100,8% | MVRV 2,27 = persentil 85 (hangat) | jual |
| $104.145 | +75,1% | Mayer 1,45 = persentil 95 (panas) | jual |
| $95.885 | +61,2% | Mayer 1,34 = persentil 85 (hangat) | jual |
| $93.494 | +57,2% | Batas bawah zona jual (di bawah ini skor panas dimatiin) | info |
| $93.494 | +57,2% | Drawdown 25% dari ATH (v2 naik ke 1,5x) | beli |
| $71.766 | +20,6% | 200DMA | info |
| $68.307 | +14,8% | 200WMA (value +1 kalau di bawahnya) | beli |
| $62.329 | +4,8% | Drawdown 50% dari ATH (v2 naik ke 2x) | beli |
| **$59.492** | | **harga sekarang** | |
| $57.413 | -3,5% | Mayer 0,8 (value +1) | beli |
| $52.699 | -11,4% | Realized price, MVRV 1 (value +1 kalau di bawahnya) | beli |

Level jual geser tiap hari (ikut 200DMA, realized price, sama persentilnya). Level beli ikut ATH. Jangan dihafal, lihat lagi pas tanggal tranche.

### HYPE: AKUMULASI

- Tren: di bawah 200DMA, 200DMA masih nanjak. Konteks doang, 200DMA nggak punya edge di backtest.
- Mayer (harga ÷ 200DMA) 0,88.
- P/E (market cap ÷ pendapatan holder 30H disetahunkan): 15,0x (persentil 32 riwayatnya sendiri).
- HYPE/BTC: +6,4% dari rata-rata 200 harinya. Konteks, nggak masuk skor.
- Funding 30H disetahunkan +11,8% (panas di +30%). F&G rata-rata 30H 21 (panas di 75).
- Skor panas **0** dari 5 (nggak ada yang nyala) → nggak jual.
- Skor value **0** dari 4 (nggak ada yang nyala).

Peta harga HYPE. Di tiap level ini ada aturan yang berubah status:

| Harga | Jarak | Level | Sisi |
| ---: | ---: | --- | --- |
| $141,23 | +126,8% | Mayer 2,0 (panas) | jual |
| $105,92 | +70,1% | Mayer 1,5 (hangat) | jual |
| $97,27 | +56,2% | ATH | info |
| $72,96 | +17,2% | Batas bawah zona jual (di bawah ini skor panas dimatiin) | info |
| $72,96 | +17,2% | Drawdown 25% dari ATH (v2 naik ke 1,5x) | beli |
| $70,61 | +13,4% | 200DMA | info |
| **$62,27** | | **harga sekarang** | |
| $56,49 | -9,3% | Mayer 0,8 (value +1) | beli |
| $48,64 | -21,9% | Drawdown 50% dari ATH (v2 naik ke 2x) | beli |

Level jual geser tiap hari (ikut 200DMA, realized price, sama persentilnya). Level beli ikut ATH. Jangan dihafal, lihat lagi pas tanggal tranche.

## Aturan beli v2, dikunci sebelum tes

v2 buang 200DMA. F&G sendirian juga nggak dapat poin. Intinya drawdown dari ATH.

- Drawdown < 25,0%: 0 poin, tranche tetap 1x.
- Drawdown 25,0% sampai di bawah 50,0%: 2 poin (tranche 1,5x).
- Drawdown ≥ 50,0%: 3 poin (angka bulat, bukan hasil dioptimasi). Ini sudah tranche 2x.
- Funding rata-rata 7 hari negatif: +1, cuma kalau drawdown sudah ≥ 25% dan minimal ada 4 hari data di jendela itu.
- BTC saja: F&G di bawah 20 DAN aliran ETF 5 print antara keluar $500jt dan belum tembus $1M: +1, juga cuma kalau drawdown sudah ≥ 25%. Aliran yang dipakai di-lag 1 hari.
- Aliran ETF 5 print keluar ≥ $1M: nggak dapat poin. Cuma bendera kapitulasi. Drawdown-nya nggak gue batalkan, karena yang kebukti di dua siklus cuma drawdown.
- Pengali: skor 0–1 → 1x, skor 2 → 1,5x, skor ≥ 3 → 2x. Mentok 2x.
- Dasar DCA: BTC Rp 30jt dan HYPE Rp 7,5jt tiap 14 hari. Skor cuma ngubah pengali, bukan nyuruh stop beli BTC.
- HYPE daily close di bawah $60: bendera invalidation, tranche HYPE hari itu 0. Besoknya kalau nutup lagi di atas level itu, belinya boleh nyala lagi. Bukan larangan seumur hidup (harga listing HYPE jauh di bawah $60).
- ETF nggak dipakai buat HYPE. Priornya soal BTC.

## Aturan lapisan siklus (sisi jual)

Ini lapisan baru di atas v2. Tranche beli nggak disentuh. Pilihan pakai persentil datang setelah gue lihat ambang klasik kelewatan puncak 2021 dan 2025. Angkanya (85/95, tangga 5/10/20%) angka bulat yang ditulis di `config.toml` sebelum event study dan simulasi dijalankan, dan nggak digeser sesudahnya.

Skor panas BTC (maks 8):

- MVRV di persentil ≥ 85 dari 4 tahun terakhir: 1 poin. Persentil ≥ 95: 2 poin.
- Mayer multiple, aturan persentil yang sama: 1 atau 2 poin.
- Ambang klasik (MVRV ≥ 3,5, Pi Cycle nyilang, atau harga ≥ 5x 2YMA): 2 poin. Terakhir nyala 2021.
- Funding rata-rata 30 hari ≥ 30% setahun: 1 poin.
- F&G rata-rata 30 hari ≥ 75: 1 poin.

Skor panas HYPE (maks 5, eksperimental): Mayer ≥ 1,5 dapat 1, ≥ 2,0 dapat 2. P/E di persentil ≥ 85 riwayatnya sendiri dapat 1. Funding dan F&G sama kayak BTC. HYPE belum punya riwayat 4 tahun, jadi Mayer-nya pakai ambang tetap.

- Kenapa persentil: puncak tiap siklus makin rendah. Nov 2021 dan Okt 2025 nggak pernah nyentuh ambang klasik. Persentil 4 tahun (satu siklus halving) cuma pakai data sebelum hari itu.
- Skor panas dimatiin kalau drawdown sudah ≥ 25%. Satu hari nggak boleh sekaligus beli 1,5x dan jual.
- Tangga jual, porsi dari koin yang masih dipegang, sekali per tanggal tranche 14 hari: skor ≥ 2 → 5%, skor ≥ 4 → 10%, skor ≥ 6 → 20%.
- DCA dasar tetap jalan waktu skor panas nyala. Yang dijual itu tumpukan lama, bukan jadwal belinya.
- Skor value (maks 4, konteks, bukan pengali): drawdown ≥ 50%, Mayer < 0,8, harga di bawah 200WMA, MVRV < 1.
- Zona: AKUMULASI DALAM kalau drawdown ≥ 50% atau skor value ≥ 2. AKUMULASI kalau drawdown ≥ 25%. DISTRIBUSI kalau skor panas ≥ 2, DISTRIBUSI KUAT kalau ≥ 4. Sisanya NETRAL.

## Aturan lapisan reversal & zona beli (v4)

Lapisan reversal tidak mengubah pengali tranche v2. Tujuannya memisahkan dua pertanyaan yang sering tercampur:

1. **DI MANA (Value Struktural):** Apakah harga sudah berada di area yang secara historis sering melahirkan reversal besar?
   - BTC (maks 4 poin): drawdown ≥ 25%, drawdown ≥ 50%, dekat/di bawah 200WMA (≤ 1,05x), MVRV murah (≤ persentil 15 4 thn atau MVRV < 1).
   - HYPE (maks 3 poin, eksperimental): drawdown ≥ 25%, drawdown ≥ 50%, Mayer < 0,85 atau P/E ≤ persentil 25.
2. **KAPAN (Kelelahan Jual & Infleksi — aktif hanya jika drawdown ≥ 25%):** Apakah pisau jatuh sudah berhenti berdarah?
   - Kompresi volatilitas (+1): vol 20H < 0,75x vol 60H (gejolak jual mereda, pasar membangun dasar).
   - Infleksi (+1): harga merebut kembali 20DMA setelah berada di bawahnya ≥ 10 dari 14 hari sebelumnya, ATAU funding 7H negatif.

Indikator TA klasik (Daily RSI < 30, Bullish RSI Divergence, Mayer ≤ persentil 15) sengaja ikut diuji di tabel bukti supaya terlihat transparan mana yang bekerja dan mana yang justru menangkap pisau jatuh.

## Temuan v1 yang jadi alasan (bukan hitungan ulang)

Ini angka laporan lama. Dipakai buat milih aturan, terus ditaruh di sini biar lo lihat v2 dibanding apa.

- **v1 skor ≥ 3:** median 90H -4,1% vs baseline +3,9%.
- **F&G < 20 sendirian:** median 90H +0,2% vs baseline +3,7%, dan 180H-nya lebih jelek.
- **Harga di bawah 200DMA:** nggak ada edge.
- **Drawdown dari ATH > 25%:** satu-satunya yang ngalahin baseline di kedua siklus, median 90H +7,6% vs +3,7%.
- **Funding 7H < 0:** kuat cuma di siklus 2018–21: +14,6% vs baseline +6,9%.
- **F&G < 20 dan ETF 5H keluar > $500jt:** n=8, median +20,9%, menang 75%. Menarik, tapi sampelnya tipis.
- **ETF 5H keluar > $1M sendirian:** bearish, median -11%.

## Cara ngitungnya

Sinyal dihitung pas hari pertama dia nyala, terus diam 14 hari biar satu jurang harga nggak kehitung puluhan kali. Sinyal yang cuma nyala beberapa hari tetap ketangkap. Baseline itu aturan yang sama kalau syaratnya selalu benar, jadi jadwalnya beli buta tiap 14 hari. Return 30/90/180 hari itu close beli ke close pertama pada atau setelah tanggal itu. Kalau jaraknya lebih dari seminggu dari target, kejadiannya dibuang.

Dalam sampel = tanggal beli sampai 31 Des 2021. Luar sampel = 1 Jan 2022 sampai sekarang. Siklusnya ikut tanggal beli, bukan tanggal return-nya. Jujur: v1 sudah lihat dua siklus itu, jadi ini bukan eksperimen buta. Yang luar sampel cuma ngecek apakah polanya masih ada setelah 2021, dengan ambang yang nggak gue utak-atik.

Backtest nggak memakai candle UTC hari ini kalau candle-nya belum tutup. Skor hari ini boleh pakai harga terakhir, dan gue tandain kalau masih partial.

† artinya n di bawah 20. Jangan dibaca sebagai edge.

Satuan: `jt` juta (10^6), `M` miliar (10^9). $500jt = 500 juta dolar. $1M = 1 miliar dolar.

## BTC

Harga 2017-08-17 → 2026-11-28 (3.391 hari). Funding 2020-01-01 → 2026-11-28 (2.524 hari). F&G 3219 hari. ETF 739 hari sampai 2026-11-27.

### v2 vs baseline vs v1

| Sinyal | n | Menang 90H | Median 90H | Baseline 90H | Selisih | n 2018–21 | Median 2018–21 | n 2022+ | Median 2022+ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline, beli tiap 14 hari | 226 | 53,1% | +2,5% | +2,5% | 0,0% | 105 | +0,2% | 121 | +2,7% |
| v1 skor ≥ 3 | 42 | 50,0% | +0,1% | +2,5% | -2,4% | 24 | +4,8% | 18† | -5,8% |
| Drawdown dari ATH > 25% | 169 | 56,2% | +7,5% | +2,5% | +5,0% | 88 | +6,9% | 81 | +7,5% |
| v2 tranche ≥ 1,5x | 169 | 56,2% | +7,5% | +2,5% | +5,0% | 88 | +6,9% | 81 | +7,5% |
| v2 tranche 2x | 116 | 54,3% | +4,2% | +2,5% | +1,7% | 63 | +7,8% | 53 | +1,8% |

### Bacaan

Baseline median 90H +2,5% (n=226). v1 skor ≥ 3 median +0,1% (n=42), di 2022+ -5,8% (n=18) lawan baseline +2,7%.

Drawdown > 25% median +7,5% (n=169), 2018–21 +6,9% (n=88), 2022+ +7,5% (n=81) lawan baseline 2022+ +2,7%. v2 ≥ 1,5x median +7,5% (n=169, 2022+ +7,5%). v2 2x median +4,2% (n=116, 2022+ +1,8% lawan baseline +2,7%). Di luar sampel, pengali 2x nggak ngalahin beli buta. Yang masih di atas baseline di dua siklus cuma drawdown 25% / tranche 1,5x.

F&G < 20 sendirian median 180H -9,1% (90H +0,2%, n=50). Funding 7H negatif (arsipnya mulai 2020, jadi kolom 2018–21 cuma 2020–21): +67,3% (n=8), 2022+ -2,1% (n=22). Kombo ETF sempit nyala 12 hari, setelah dedupe yang punya return 90H tinggal n=5, median 90H +15,6%, median 180H -14,5%.

DCA v2 kelipatan 5,13x atas modal Rp 11,05M. DCA 1x kelipatan 4,43x atas modal Rp 6,99M.

### Komponen, biar kelihatan yang mana yang sebenarnya kerja

| Sinyal | n | Menang 90H | Median 90H | Baseline 90H | Selisih | n 2018–21 | Median 2018–21 | n 2022+ | Median 2022+ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v1 skor ≥ 3 | 42 | 50,0% | +0,1% | +2,5% | -2,4% | 24 | +4,8% | 18† | -5,8% |
| F&G < 20 sendirian | 50 | 52,0% | +0,2% | +2,5% | -2,3% | 29 | +0,7% | 21 | 0,0% |
| Harga di bawah 200DMA | 116 | 51,7% | +2,1% | +2,5% | -0,4% | 53 | +3,8% | 63 | -1,0% |
| Drawdown dari ATH > 25% | 169 | 56,2% | +7,5% | +2,5% | +5,0% | 88 | +6,9% | 81 | +7,5% |
| Drawdown dari ATH ≥ 50% | 102 | 56,9% | +7,6% | +2,5% | +5,2% | 60 | +1,8% | 42 | +10,4% |
| Funding rata-rata 7H < 0 | 30 | 60,0% | +18,4% | +2,5% | +15,9% | 8† | +67,3% | 22 | -2,1% |
| F&G < 20 dan ETF 5H keluar $500jt–$1M | 5† | 80,0% | +15,6% | +2,5% | +13,1% | 0 | — | 5† | +15,6% |
| ETF 5H keluar ≥ $1M | 15† | 33,3% | -12,1% | +2,5% | -14,6% | 0 | — | 15† | -12,1% |

### Median 30H dan 180H

| Sinyal | n 90H | Median 30H | Median 90H | Median 180H |
| --- | ---: | ---: | ---: | ---: |
| Baseline, beli tiap 14 hari | 226 | +0,8% | +2,5% | +9,2% |
| v1 skor ≥ 3 | 42 | +2,1% | +0,1% | -9,1% |
| F&G < 20 sendirian | 50 | +2,1% | +0,2% | -9,1% |
| Harga di bawah 200DMA | 116 | +1,5% | +2,1% | +5,5% |
| Drawdown dari ATH > 25% | 169 | +1,6% | +7,5% | +19,3% |
| Funding rata-rata 7H < 0 | 30 | +5,0% | +18,4% | +27,2% |
| F&G < 20 dan ETF 5H keluar $500jt–$1M | 5† | +4,3% | +15,6% | -14,5% |
| ETF 5H keluar ≥ $1M | 15† | -4,0% | -12,1% | -17,7% |
| v2 tranche ≥ 1,5x | 169 | +1,6% | +7,5% | +19,3% |
| v2 tranche 2x | 116 | +3,9% | +4,2% | +22,6% |

### Sejak ETF nyala (11 Jan 2024), masih di dalam luar-sampel

| Sinyal | n | Menang 90H | Median 90H | Baseline 90H | Selisih |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline, beli tiap 14 hari | 68 | 52,9% | +1,0% | +1,0% | 0,0% |
| v1 skor ≥ 3 | 11† | 45,5% | -9,4% | +1,0% | -10,4% |
| Drawdown dari ATH > 25% | 28 | 53,6% | +12,3% | +1,0% | +11,3% |
| F&G < 20 dan ETF 5H keluar $500jt–$1M | 5† | 80,0% | +15,6% | +1,0% | +14,6% |
| ETF 5H keluar ≥ $1M | 15† | 33,3% | -12,1% | +1,0% | -13,1% |
| v2 tranche ≥ 1,5x | 28 | 53,6% | +12,3% | +1,0% | +11,3% |
| v2 tranche 2x | 11† | 45,5% | -7,8% | +1,0% | -8,9% |

### Tes acak

Null-nya: ambil sejumlah tanggal yang sama dari jadwal beli-buta 14 hari, ulang 1.000 kali, seed 42. p = seberapa sering median acakan itu sama atau lebih tinggi dari sinyal asli. p gede = sinyalnya nggak beda dari beli buta. Return 90 hari masih saling tumpuk, jadi p ini kasar.

| Sinyal | Potongan | n | Median 90H | p |
| --- | --- | ---: | ---: | ---: |
| v2 tranche ≥ 1,5x | semua | 169 | +7,5% | 0,007 |
| v2 tranche ≥ 1,5x | 2022+ | 81 | +7,5% | 0,009 |
| v2 tranche 2x | semua | 116 | +4,2% | 0,214 |
| v2 tranche 2x | 2022+ | 53 | +1,8% | 0,589 |
| v1 skor ≥ 3 | semua | 42 | +0,1% | 0,653 |
| v1 skor ≥ 3 | 2022+ | 18 | -5,8% | 0,907 |
| Drawdown dari ATH > 25% | semua | 169 | +7,5% | 0,007 |
| Drawdown dari ATH > 25% | 2022+ | 81 | +7,5% | 0,009 |

### Simulasi DCA 14 hari

Tiap titik grid, beli pengali × Rp 30jt. Pembandingnya beli 1x terus, termasuk hari HYPE di bawah $60. Kelipatan = nilai akhir ÷ modal yang benar-benar kepake. Ini yang adil, soalnya 2x otomatis naro duit lebih banyak.

| | v2 | DCA 1x |
| --- | ---: | ---: |
| Keputusan grid | 233 | 233 |
| Tranche nol | 0 | 0 |
| Modal | Rp 11,05M | Rp 6,99M |
| Koin | 53,462219 | 29,180079 |
| Harga rata-rata | Rp 206,78jt | Rp 239,55jt |
| Nilai akhir | Rp 56,73M | Rp 30,96M |
| Kelipatan modal | 5,13x | 4,43x |

## Lapisan Reversal BTC: bukti empiris (MAE vs MFE & probabilitas pantulan)

Horizon utama **180H**. **Prob. Reversal** = persentase kejadian yang sempat memantul ≥ +20% dalam 180 hari (diukur sampai high harian). **MAE** = median penurunan terdalam *setelah* beli (diukur sampai low harian — makin kecil makin aman dari pisau jatuh). **MFE** = median puncak pantulan. **Asimetri** = MFE ÷ |MAE| (makin tinggi makin bagus).

| Sinyal | n 180H | Menang 180H | Reversal ≥20% | Median 180H | MAE 180H | MAE p90 | MFE 180H | Asimetri | OOS 2022+ Med | OOS MAE | OOS Rev |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline, beli tiap 14 hari | 350 | 62,3% | 68,9% | +26,3% | -19,7% | -53,6% | +46,5% | 2,36x | +15,3% | -20,4% | 58,3% |
| Drawdown ≥ 25% (inti v2) | 263 | 62,0% | 70,7% | +28,6% | -18,1% | -55,0% | +48,0% | 2,65x | +22,1% | -15,8% | 63,5% |
| Drawdown ≥ 50% | 169 | 63,9% | 75,7% | +35,8% | -16,8% | -53,3% | +52,5% | 3,13x | +36,2% | -14,8% | 74,4% |
| Dekat/di bawah 200WMA (≤ 1,05x) | 38 | 89,5% | 89,5% | +60,4% | -6,4% | -27,4% | +78,7% | 12,23x | +40,2% | -13,4% | 85,7% |
| MVRV ≤ persentil 15 (4 thn) atau < 1 | 60 | 75,0% | 78,3% | +46,8% | -14,3% | -45,2% | +62,9% | 4,40x | +27,8% | -22,6% | 63,2% |
| MVRV < 1,0 (di bawah Realized Price) | 50 | 80,0% | 88,0% | +54,5% | -13,3% | -30,1% | +67,3% | 5,05x | +41,6% | -19,9% | 80,0% |
| DD ≥ 25% + Kompresi Volatilitas (< 0,75x) | 119 | 67,2% | 68,9% | +37,4% | -14,5% | -55,2% | +64,5% | 4,44x | +23,7% | -16,4% | 57,6% |
| DD ≥ 25% + Reclaim 20DMA | 75 | 58,7% | 72,0% | +22,4% | -20,9% | -54,9% | +36,9% | 1,76x | +18,8% | -16,4% | 65,2% |
| Value struktural ≥ 2 + Kompresi Vol / Reclaim 20DMA | 105 | 68,6% | 78,1% | +37,3% | -12,2% | -52,3% | +58,6% | 4,80x | +43,0% | -11,5% | 76,0% |
| Skor Reversal ≥ 2 | 220 | 60,9% | 71,8% | +26,5% | -18,8% | -55,1% | +46,7% | 2,48x | +17,2% | -18,1% | 64,4% |
| Skor Reversal ≥ 3 | 143 | 69,9% | 76,2% | +37,3% | -15,4% | -52,2% | +55,5% | 3,62x | +29,3% | -15,1% | 69,0% |
| Skor Reversal ≥ 4 (zona kuat) | 65 | 76,9% | 78,5% | +45,0% | -7,2% | -42,9% | +66,5% | 9,19x | +42,8% | -12,2% | 80,8% |
| Skor Reversal ≥ 5 (konfluensi ekstrem) | 27 | 88,9% | 85,2% | +59,7% | -6,9% | -27,6% | +75,6% | 10,98x | +43,8% | -21,0% | 75,0% |
| Jebakan TA: Daily RSI(14) < 30 | 41 | 53,7% | 70,7% | +13,1% | -26,0% | -55,5% | +40,4% | 1,55x | +2,2% | -20,3% | 64,3% |
| Jebakan TA: Bullish RSI Divergence (di DD ≥ 25%) | 51 | 47,1% | 68,6% | -11,2% | -31,6% | -56,2% | +30,4% | 0,96x | +3,6% | -19,0% | 62,5% |
| Jebakan TA: Mayer ≤ persentil 15 (4 thn) | 63 | 41,3% | 65,1% | -9,1% | -28,5% | -52,4% | +30,9% | 1,09x | -10,8% | -27,0% | 47,4% |

### Bacaan reversal

Baseline 180H: median +26,3%, MAE -19,7%, asimetri 2,36x. **Skor Reversal ≥ 4** (n=65): median +45,0%, reversal ≥20% di 78% kejadian, **MAE turun drastis ke -7,2%** (asimetri **9,19x**); di luar sampel 2022+ tetap kuat: median +42,8%, MAE -12,2%, reversal 81% (n=26). **Skor Reversal ≥ 5** (n=27): median +59,7%, menang 89%, MAE -6,9%, asimetri **10,98x**.

Efek kompresi volatilitas / reclaim 20DMA di zona value (n=105): median +37,3%, MAE -12,2%, MFE +58,6%, asimetri 4,80x. Menunggu volatilitas mereda di zona murah secara konsisten memotong risiko 'terlalu cepat menangkap pisau jatuh'.

**Jebakan TA yang gagal di data historis:** Daily RSI(14) < 30: ALL +13,1% / MAE -26,0%, OOS 2022+ +2,2%; Bullish RSI Divergence (di DD ≥ 25%): ALL -11,2% / MAE -31,6%, OOS 2022+ +3,6%; Mayer ≤ persentil 15 (4 thn): ALL -9,1% / MAE -28,5%, OOS 2022+ -10,8%.

### Uji acak sinyal reversal (return & pengurangan MAE)

| Sinyal | Potongan | n | Median | p (return) | MAE | p (MAE lebih kecil) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Skor Reversal ≥ 4 (zona kuat) | semua | 65 | +45,0% | 0,015 | -7,2% | 0,000 |
| Skor Reversal ≥ 4 (zona kuat) | 2022+ | 26 | +42,8% | 0,000 | -12,2% | 0,006 |
| Skor Reversal ≥ 5 (konfluensi ekstrem) | semua | 27 | +59,7% | 0,010 | -6,9% | 0,002 |
| Skor Reversal ≥ 5 (konfluensi ekstrem) | 2022+ | 16 | +43,8% | 0,005 | -21,0% | 0,560 |
| Value struktural ≥ 2 + Kompresi Vol / Reclaim 20DMA | semua | 105 | +37,3% | 0,084 | -12,2% | 0,000 |
| Value struktural ≥ 2 + Kompresi Vol / Reclaim 20DMA | 2022+ | 25 | +43,0% | 0,000 | -11,5% | 0,002 |
| Dekat/di bawah 200WMA (≤ 1,05x) | semua | 38 | +60,4% | 0,003 | -6,4% | 0,000 |
| Dekat/di bawah 200WMA (≤ 1,05x) | 2022+ | 28 | +40,2% | 0,001 | -13,4% | 0,011 |

## Lapisan siklus BTC: buktinya

Harga 2010-07-18 → 2026-11-27: CoinMetrics sampai Binance mulai (Agu 2017), Binance sesudahnya. Kejadian dihitung dari 2013-01-01, cara dedupe 14 harinya sama kayak v2. Funding baru ada 2020 dan F&G 2018, jadi dua komponen itu nggak ikut di siklus awal.

### Sinyal jual: sesudah nyala, harganya ke mana

Buat sinyal jual, yang bagus itu median yang LEBIH RENDAH dari baseline. Titik terendah/tertinggi = median dari harga paling rendah/tinggi dalam 365 hari sesudah sinyal, dibanding harga pas sinyal.

| Sinyal | Kejadian | n 365H | Median 90H | Median 180H | Median 365H | Naik di 365H | Titik terendah 365H | Titik tertinggi 365H | ≤2016 | 2016–20 | 2020–24 | 2024+ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline, tiap 14 hari | 363 | 337 | +8,2% | +26,3% | +71,6% | 68,5% | -20,4% | +106,8% | +102,4% (n=92) | +87,9% (n=100) | +71,8% (n=103) | -13,6% (n=42) |
| MVRV ≥ persentil 85 (4 thn) | 53 | 53 | +11,9% | +10,3% | +10,0% | 50,9% | -24,4% | +72,5% | -4,4% (n=3) | +155,3% (n=23) | -10,7% (n=17) | -25,3% (n=10) |
| MVRV ≥ persentil 95 (4 thn) | 20 | 20 | +38,9% | +9,3% | +0,8% | 50,0% | -29,4% | +120,5% | -31,0% (n=1) | +31,0% (n=12) | -21,7% (n=7) | — |
| Mayer ≥ persentil 85 (4 thn) | 50 | 50 | +44,8% | +20,2% | +21,2% | 70,0% | -22,3% | +129,8% | +242,1% (n=7) | +49,0% (n=25) | +20,1% (n=16) | -12,0% (n=2) |
| Mayer ≥ persentil 95 (4 thn) | 14 | 14† | -31,5% | -18,6% | -27,0% | 28,6% | -52,7% | +34,8% | +93,0% (n=2) | -57,7% (n=7) | -5,0% (n=5) | — |
| Ambang klasik (MVRV 3,5 / Pi Cycle / 5x 2YMA) | 38 | 38 | -1,1% | -10,2% | -30,5% | 39,5% | -48,3% | +72,5% | +74,7% (n=23) | -59,3% (n=10) | -23,8% (n=5) | — |
| Funding 30H ≥ 30% setahun | 19 | 19† | -4,4% | +2,4% | +14,0% | 52,6% | -39,3% | +53,9% | — | +438,4% (n=3) | -8,4% (n=16) | — |
| F&G rata-rata 30H ≥ 75 | 18 | 18† | +7,5% | +3,9% | +17,6% | 61,1% | -18,1% | +56,9% | — | -23,8% (n=1) | +28,4% (n=13) | -9,1% (n=4) |
| Tes doang: close < 200DMA, ATH ≤ 365 hari lalu | 105 | 86 | -9,1% | -22,8% | -19,5% | 39,5% | -51,3% | +47,8% | -45,4% (n=19) | +31,4% (n=22) | -30,6% (n=33) | +33,8% (n=12) |
| Skor panas ≥ 2 (jual 5%) | 45 | 45 | +26,4% | +18,3% | +19,2% | 62,2% | -22,2% | +132,6% | +53,8% (n=8) | +88,8% (n=18) | +11,5% (n=16) | -11,2% (n=3) |
| Skor panas ≥ 4 (jual 10%) | 19 | 19† | +5,0% | -9,2% | -10,7% | 36,8% | -33,5% | +53,9% | -4,4% (n=3) | -43,5% (n=6) | +0,4% (n=10) | — |
| Skor panas ≥ 6 (jual 20%) | 9 | 9† | +6,2% | -12,4% | -23,8% | 33,3% | -39,1% | +45,5% | — | -67,3% (n=4) | -4,4% (n=5) | — |

Baseline 365H median +71,6% (n=337). Skor panas ≥ 2 (jual 5%): median +19,2% (n=45), di bawah baseline. Harganya masih lebih tinggi 365 hari kemudian di 62% kejadian, dan di jalan sempat naik median +132,6% dan turun median -22,2%. Skor panas ≥ 4 (jual 10%): median -10,7% (n=19), di bawah baseline. Harganya masih lebih tinggi 365 hari kemudian di 37% kejadian, dan di jalan sempat naik median +53,9% dan turun median -33,5%. Skor panas ≥ 6 (jual 20%): median -23,8% (n=9), di bawah baseline. Harganya masih lebih tinggi 365 hari kemudian di 33% kejadian, dan di jalan sempat naik median +45,5% dan turun median -39,1%.

Sejak halving terakhir, skor panas paling tinggi 3 (2024-11-21, harga $98.317). Di hari ATH (2025-10-06, $124.659) skornya 0. Artinya puncak terakhir itu 'dingin': indikatornya nggak pernah panas, dan lapisan ini NGGAK nangkap puncaknya. Yang ketangkap cuma reli-reli sebelumnya (lihat tabel episode). Kandidat buat puncak dingin, jual pas tren patah (close < 200DMA dalam setahun dari ATH), gue tes tapi nggak gue masukin skor: median 365H sesudahnya -19,5% (n=86), di bawah baseline +71,6%. Kelihatannya kuat, tapi per siklus nggak konsisten (2 dari 4 siklus mediannya malah positif), aturannya gue tambahin SETELAH lihat skor panas kelewatan puncak, dan dia tabrakan sama v2 yang nambah beli di drawdown ≥ 25%. Jadi ini catatan buat diamati, bukan aturan. Kolom per siklus juga nunjukin sinyal persentil 85 sendirian nyala jauh sebelum puncak 2017.

### Episode jual di simulasi

Tanggal jual yang berdekatan (jarak ≤ 60 hari) digabung. Kolom sesudahnya dibanding harga jual rata-rata episode itu.

| Episode | Kali jual | Porsi terbesar | Harga jual rata-rata | 365H kemudian | Terendah 365H | Tertinggi 365H |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2013-03-12 → 2013-04-09 | 3 | 10% | $146,10 | +203,1% | -54,6% | +676,8% |
| 2013-11-05 → 2013-12-03 | 3 | 10% | $688,93 | -45,4% | -53,1% | +64,7% |
| 2017-05-02 → 2018-01-09 | 17 | 20% | $8.445 | -53,0% | -62,0% | +76,5% |
| 2020-12-22 → 2021-04-13 | 9 | 20% | $44.607 | -7,8% | -33,2% | +51,4% |
| 2021-11-09 | 1 | 5% | $66.948 | -76,2% | -76,2% | 0,0% |
| 2024-03-12 → 2024-04-09 | 3 | 10% | $70.405 | +17,3% | -23,4% | +50,8% |
| 2024-11-19 → 2024-12-17 | 3 | 5% | $98.098 | -12,1% | -22,2% | +27,1% |

### Simulasi: tahan terus vs tangga jual

DCA rata $100 tiap 14 hari, dalam USD. Kelipatan = (nilai koin + kas) ÷ modal. Versi ketiga beliin lagi 12,5% dari kas tiap tanggal tranche selama drawdown ≥ 50%. Nggak ada pajak, fee, atau bunga kas.

| Mulai | Strategi | Kelipatan modal | Drawdown terdalam | Kali jual | Harga jual rata-rata | Sisa kas (% nilai akhir) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2013-01-01 | Tahan terus | 110,12x | 83% | 0 | — | 0% |
| 2013-01-01 | Tangga jual, kas didiemin | 27,10x | 68% | 39 | $12.704 | 82% |
| 2013-01-01 | Tangga jual, kas dibeliin lagi pas drawdown ≥ 50% | 196,58x | 77% | 39 | $34.485 | 36% |
| 2018-01-01 | Tahan terus | 3,64x | 75% | 0 | — | 0% |
| 2018-01-01 | Tangga jual, kas didiemin | 3,27x | 52% | 15 | $50.470 | 60% |
| 2018-01-01 | Tangga jual, kas dibeliin lagi pas drawdown ≥ 50% | 5,81x | 52% | 15 | $58.352 | 30% |
| 2022-01-01 | Tahan terus | 1,40x | 49% | 0 | — | 0% |
| 2022-01-01 | Tangga jual, kas didiemin | 1,48x | 41% | 5 | $79.868 | 21% |
| 2022-01-01 | Tangga jual, kas dibeliin lagi pas drawdown ≥ 50% | 1,48x | 41% | 5 | $79.868 | 19% |

Mulai 2013-01-01: tahan 110,12x, tangga jual 27,10x, tangga jual + beli lagi 196,58x. Drawdown terdalam 83% / 68% / 77%. Mulai 2018-01-01: tahan 3,64x, tangga jual 3,27x, tangga jual + beli lagi 5,81x. Drawdown terdalam 75% / 52% / 52%. Mulai 2022-01-01: tahan 1,40x, tangga jual 1,48x, tangga jual + beli lagi 1,48x. Drawdown terdalam 49% / 41% / 41%. Jual terus kasnya didiemin ngalahin tahan-terus di 1 dari 3 titik mulai. Jual terus dibeliin lagi pas drawdown dalam ngalahin di 3 dari 3. Jadi yang ngasih hasil itu pasangan jual-lalu-beli-lagi, bukan jualnya sendiri: kas yang nganggur kalah sama tren naik jangka panjang. Titik mulainya saling tumpuk, ini bukan tes yang independen, dan selisih gede di titik mulai awal datang dari dua-tiga bear market yang turunnya 77–85%. Siklus terakhir turunnya jauh lebih dangkal.

### Sisi beli: sinyal value, riwayat panjang

Di sini yang bagus median yang LEBIH TINGGI dari baseline. Ini konteks buat tranche v2, bukan pengali baru.

| Sinyal | Kejadian | n 365H | Median 90H | Median 180H | Median 365H | Naik di 365H | Titik terendah 365H | Titik tertinggi 365H | ≤2016 | 2016–20 | 2020–24 | 2024+ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline, tiap 14 hari | 363 | 337 | +8,2% | +26,3% | +71,6% | 68,5% | -20,4% | +106,8% | +102,4% (n=92) | +87,9% (n=100) | +71,8% (n=103) | -13,6% (n=42) |
| Drawdown ≥ 25% (inti v2) | 276 | 250 | +9,7% | +28,6% | +99,3% | 72,8% | -18,1% | +125,6% | +119,8% (n=85) | +81,1% (n=78) | +101,4% (n=82) | -11,0% (n=5) |
| Drawdown ≥ 50% | 173 | 169 | +8,1% | +35,8% | +95,8% | 82,2% | -17,9% | +134,5% | +119,9% (n=69) | +58,2% (n=54) | +125,3% (n=46) | — |
| Mayer < 0,8 | 76 | 68 | -3,4% | -7,5% | +42,9% | 66,2% | -33,9% | +70,9% | +25,2% (n=20) | +103,9% (n=23) | +23,7% (n=24) | -32,0% (n=1) |
| Harga di bawah 200WMA | 37 | 31 | +24,9% | +55,9% | +127,9% | 100,0% | -5,5% | +157,9% | +155,6% (n=5) | +1.092,1% (n=1) | +110,2% (n=25) | — |
| MVRV < 1 | 50 | 50 | +6,8% | +54,5% | +87,9% | 96,0% | -12,5% | +126,9% | +87,9% (n=24) | +104,4% (n=11) | +48,3% (n=15) | — |
| Skor value ≥ 2 | 91 | 87 | +9,0% | +30,8% | +88,1% | 81,6% | -18,4% | +113,6% | +67,0% (n=32) | +99,1% (n=24) | +75,5% (n=31) | — |
| Skor value ≥ 3 | 43 | 41 | +9,2% | +46,0% | +82,1% | 95,1% | -10,4% | +108,1% | +69,0% (n=16) | +117,5% (n=10) | +48,3% (n=15) | — |

Baseline 365H median +71,6%, naik 69% (n=337). Drawdown ≥ 25% (inti v2) +99,3%, naik 73% (n=250); Drawdown ≥ 50% +95,8%, naik 82% (n=169); Harga di bawah 200WMA +127,9%, naik 100% (n=31); MVRV < 1 +87,9%, naik 96% (n=50); Skor value ≥ 2 +88,1%, naik 82% (n=87); Skor value ≥ 3 +82,1%, naik 95% (n=41). Kejadiannya ngumpul di segelintir bear market, jadi n efektifnya jauh lebih kecil dari yang tertulis.

### Jam siklus (konteks, n=4)

Puncak = close tertinggi dalam 2 tahun setelah halving. Dasar = close terendah sesudah puncak itu sampai halving berikutnya.

| Halving | Puncak | Hari ke puncak | Dasar | Hari puncak → dasar | Turun |
| --- | --- | ---: | --- | ---: | ---: |
| 2012-11-28 | 2013-12-04 ($1.135) | 371 | 2015-01-14 ($175,64) | 406 | 85% |
| 2016-07-09 | 2017-12-16 ($19.103) | 525 | 2018-12-15 ($3.212) | 364 | 83% |
| 2020-05-11 | 2021-11-08 ($67.526) | 546 | 2022-11-21 ($15.781) | 378 | 77% |
| 2024-04-20 | 2025-10-06 ($124.659) | 534 | 2026-06-30 ($58.625), sejauh ini | 267 | 53% |

Sekarang hari ke-952 sejak halving, hari ke-418 sejak puncak. Tiga siklus sebelumnya dasarnya jatuh 364–406 hari setelah puncak, turunnya 77%–85%. Tiga titik data bukan hukum alam: turunnya tiap siklus juga makin dangkal.

## HYPE

**Sampel kecil.** HYPE baru ada sehari-hari sejak akhir 2024. n di bawah puluhan itu ilustrasi, bukan bukti. Jangan disamain sama tabel BTC.

Hari dengan close di bawah $60: 574 dari 723 hari. Hari-hari itu tranche-nya 0, jadi nggak masuk baris v2.

Hari tranche naik (pengali ≥ 1,5x, artinya close ≥ $60 dan drawdown sudah masuk): 18 hari, 2026-11-10 sampai 2026-11-28. Kalau rentangnya lebih pendek dari 90 hari, median 90H v2 memang kosong. Bukan datanya ilang.

Harga 2024-12-05 → 2026-11-28 (724 hari). Funding 2024-12-05 → 2026-11-28 (724 hari). F&G 3219 hari. ETF 0 hari.

### v2 vs baseline vs v1

| Sinyal | n | Menang 90H | Median 90H | Baseline 90H | Selisih | n 2018–21 | Median 2018–21 | n 2022+ | Median 2022+ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline, beli tiap 14 hari | 46 | 65,2% | +27,8% | +27,8% | 0,0% | 0 | — | 46 | +27,8% |
| v1 skor ≥ 3 | 5† | 80,0% | +34,9% | +27,8% | +7,1% | 0 | — | 5† | +34,9% |
| Drawdown dari ATH > 25% | 30 | 70,0% | +42,4% | +27,8% | +14,6% | 0 | — | 30 | +42,4% |
| v2 tranche ≥ 1,5x | 0 | — | — | +27,8% | — | 0 | — | 0 | — |
| v2 tranche 2x | 0 | — | — | +27,8% | — | 0 | — | 0 | — |

### Bacaan

Sampel kecil. Baseline 90H +27,8% dari n=46. v2 ≥ 1,5x n=0, v2 2x n=0. DCA v2 kelipatan 0,87x dari modal Rp 86,2jt, DCA 1x 2,04x dari modal Rp 390jt. 1x ikut beli waktu harga di bawah $60; v2 nggak.

### Komponen, biar kelihatan yang mana yang sebenarnya kerja

| Sinyal | n | Menang 90H | Median 90H | Baseline 90H | Selisih | n 2018–21 | Median 2018–21 | n 2022+ | Median 2022+ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v1 skor ≥ 3 | 5† | 80,0% | +34,9% | +27,8% | +7,1% | 0 | — | 5† | +34,9% |
| F&G < 20 sendirian | 13† | 92,3% | +39,9% | +27,8% | +12,0% | 0 | — | 13† | +39,9% |
| Harga di bawah 200DMA | 11† | 63,6% | +41,8% | +27,8% | +14,0% | 0 | — | 11† | +41,8% |
| Drawdown dari ATH > 25% | 30 | 70,0% | +42,4% | +27,8% | +14,6% | 0 | — | 30 | +42,4% |
| Drawdown dari ATH ≥ 50% | 9† | 100,0% | +94,0% | +27,8% | +66,2% | 0 | — | 9† | +94,0% |
| Funding rata-rata 7H < 0 | 3† | 66,7% | +62,9% | +27,8% | +35,1% | 0 | — | 3† | +62,9% |
| F&G < 20 dan ETF 5H keluar $500jt–$1M | 0 | — | — | +27,8% | — | 0 | — | 0 | — |
| ETF 5H keluar ≥ $1M | 0 | — | — | +27,8% | — | 0 | — | 0 | — |

### Median 30H dan 180H

| Sinyal | n 90H | Median 30H | Median 90H | Median 180H |
| --- | ---: | ---: | ---: | ---: |
| Baseline, beli tiap 14 hari | 46 | +8,6% | +27,8% | +70,4% |
| v1 skor ≥ 3 | 5† | +3,0% | +34,9% | +77,5% |
| F&G < 20 sendirian | 13† | +3,0% | +39,9% | +124,5% |
| Harga di bawah 200DMA | 11† | +9,0% | +41,8% | +112,7% |
| Drawdown dari ATH > 25% | 30 | +13,3% | +42,4% | +102,5% |
| Funding rata-rata 7H < 0 | 3† | +16,1% | +62,9% | +113,1% |
| F&G < 20 dan ETF 5H keluar $500jt–$1M | 0 | — | — | — |
| ETF 5H keluar ≥ $1M | 0 | — | — | — |
| v2 tranche ≥ 1,5x | 0 | — | — | — |
| v2 tranche 2x | 0 | — | — | — |

### Tes acak

Null-nya: ambil sejumlah tanggal yang sama dari jadwal beli-buta 14 hari, ulang 1.000 kali, seed 42. p = seberapa sering median acakan itu sama atau lebih tinggi dari sinyal asli. p gede = sinyalnya nggak beda dari beli buta. Return 90 hari masih saling tumpuk, jadi p ini kasar.

| Sinyal | Potongan | n | Median 90H | p |
| --- | --- | ---: | ---: | ---: |
| v2 tranche ≥ 1,5x | semua | 0 | — | — |
| v2 tranche ≥ 1,5x | 2022+ | 0 | — | — |
| v2 tranche 2x | semua | 0 | — | — |
| v2 tranche 2x | 2022+ | 0 | — | — |
| v1 skor ≥ 3 | semua | 5 | +34,9% | 0,280 |
| v1 skor ≥ 3 | 2022+ | 5 | +34,9% | 0,280 |
| Drawdown dari ATH > 25% | semua | 30 | +42,4% | 0,000 |
| Drawdown dari ATH > 25% | 2022+ | 30 | +42,4% | 0,000 |

### Simulasi DCA 14 hari

Tiap titik grid, beli pengali × Rp 7,5jt. Pembandingnya beli 1x terus, termasuk hari HYPE di bawah $60. Kelipatan = nilai akhir ÷ modal yang benar-benar kepake. Ini yang adil, soalnya 2x otomatis naro duit lebih banyak.

| | v2 | DCA 1x |
| --- | ---: | ---: |
| Keputusan grid | 52 | 52 |
| Tranche nol | 41 | 0 |
| Modal | Rp 86,25jt | Rp 390jt |
| Koin | 66,411046 | 706,5367 |
| Harga rata-rata | Rp 1,3jt | Rp 551.988 |
| Nilai akhir | Rp 74,66jt | Rp 794,3jt |
| Kelipatan modal | 0,87x | 2,04x |

Angka HYPE di atas tetap sampel kecil. Invalidation bikin banyak tranche nol kalau harganya di bawah $60.

## Lapisan Reversal HYPE: bukti empiris (MAE vs MFE & probabilitas pantulan)

**Sampel kecil (~2 tahun).** Angka HYPE adalah ilustrasi awal, bukan bukti multi-siklus.

Horizon utama **90H**. **Prob. Reversal** = persentase kejadian yang sempat memantul ≥ +25% dalam 90 hari (diukur sampai high harian). **MAE** = median penurunan terdalam *setelah* beli (diukur sampai low harian — makin kecil makin aman dari pisau jatuh). **MFE** = median puncak pantulan. **Asimetri** = MFE ÷ |MAE| (makin tinggi makin bagus).

| Sinyal | n 90H | Menang 90H | Reversal ≥25% | Median 90H | MAE 90H | MAE p90 | MFE 90H | Asimetri |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline, beli tiap 14 hari | 46 | 65,2% | 76,1% | +27,8% | -19,3% | -51,8% | +48,3% | 2,49x |
| Drawdown ≥ 25% (inti v2) | 30 | 70,0% | 73,3% | +42,4% | -17,0% | -54,0% | +80,2% | 4,72x |
| Drawdown ≥ 50% | 9† | 100,0% | 100,0% | +94,0% | -20,5% | -39,5% | +118,1% | 5,76x |
| Mayer < 0,85 atau P/E ≤ persentil 25 | 8† | 75,0% | 75,0% | +41,5% | -17,9% | -39,6% | +62,8% | 3,50x |
| DD ≥ 25% + Kompresi Volatilitas (< 0,75x) | 8† | 87,5% | 87,5% | +61,6% | -9,9% | -59,8% | +90,0% | 9,06x |
| DD ≥ 25% + Reclaim 20DMA | 6† | 83,3% | 83,3% | +88,4% | -13,4% | -59,8% | +99,8% | 7,44x |
| Value struktural ≥ 2 + Kompresi Vol / Reclaim 20DMA | 5† | 100,0% | 100,0% | +102,4% | -11,7% | -40,4% | +115,8% | 9,88x |
| Skor Reversal ≥ 2 | 19† | 78,9% | 78,9% | +50,3% | -19,6% | -59,8% | +74,6% | 3,81x |
| Skor Reversal ≥ 3 | 8† | 100,0% | 100,0% | +75,0% | -12,9% | -40,4% | +100,4% | 7,81x |
| Jebakan TA: Daily RSI(14) < 30 | 3† | 100,0% | 100,0% | +68,2% | -31,7% | -39,5% | +72,3% | 2,28x |
| Jebakan TA: Bullish RSI Divergence (di DD ≥ 25%) | 7† | 85,7% | 100,0% | +60,3% | -25,5% | -43,9% | +81,3% | 3,19x |

### Bacaan reversal

Baseline 90H: median +27,8%, MAE -19,3%, asimetri 2,49x. Skor Reversal ≥ 3 (n=8†): median +75,0%, menang 100%, MAE -12,9%, asimetri 7,81x. Tetap ingat: sampel HYPE baru ~2 tahun.

### Uji acak sinyal reversal (return & pengurangan MAE)

| Sinyal | Potongan | n | Median | p (return) | MAE | p (MAE lebih kecil) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Skor Reversal ≥ 3 | semua | 8 | +75,0% | 0,000 | -12,9% | 0,098 |
| Value struktural ≥ 2 + Kompresi Vol / Reclaim 20DMA | semua | 5 | +102,4% | 0,001 | -11,7% | 0,133 |

## Lapisan siklus HYPE: buktinya

**Sampel kecil, satu siklus.** Harga 2024-12-05 → 2026-11-27. Market cap cuma 365 hari terakhir, jadi P/E baru punya persentil belakangan ini. Semua angka di bagian ini ilustrasi, bukan bukti.

### Sinyal jual: sesudah nyala, harganya ke mana

Buat sinyal jual, yang bagus itu median yang LEBIH RENDAH dari baseline. Titik terendah/tertinggi = median dari harga paling rendah/tinggi dalam 90 hari sesudah sinyal, dibanding harga pas sinyal.

| Sinyal | Kejadian | n 90H | Median 90H | Median 180H | Median 365H | Naik di 90H | Titik terendah 90H | Titik tertinggi 90H |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline, tiap 14 hari | 52 | 46 | +27,8% | +70,4% | +75,6% | 65,2% | -15,1% | +45,3% |
| Mayer ≥ 1,5 | 16 | 13† | +6,6% | -32,0% | +77,1% | 53,8% | -22,0% | +31,9% |
| Mayer ≥ 2,0 | 1 | 1† | +15,7% | -11,9% | — | 100,0% | -27,6% | +17,5% |
| P/E ≥ persentil 85 riwayatnya | 6 | 6† | +30,2% | -4,2% | — | 100,0% | -17,7% | +50,8% |
| Funding 30H ≥ 30% setahun | 7 | 7† | -26,4% | +60,0% | +12,5% | 28,6% | -50,6% | +17,3% |
| F&G rata-rata 30H ≥ 75 | 3 | 3† | -37,5% | +60,1% | +6,0% | 33,3% | -49,3% | +28,6% |
| Tes doang: close < 200DMA, ATH ≤ 365 hari lalu | 12 | 11† | +41,8% | +112,7% | +114,8% | 63,6% | -19,2% | +52,3% |
| Skor panas ≥ 2 (jual 5%) | 7 | 7† | +8,1% | +60,1% | +1,6% | 57,1% | -22,0% | +31,4% |
| Skor panas ≥ 4 (jual 10%) | 0 | 0 | — | — | — | — | — | — |
| Skor panas ≥ 6 (jual 20%) | 0 | 0 | — | — | — | — | — | — |

Baseline 90H median +27,8% (n=46). Skor panas ≥ 2 (jual 5%): median +8,1% (n=7), di bawah baseline. Harganya masih lebih tinggi 90 hari kemudian di 57% kejadian, dan di jalan sempat naik median +31,4% dan turun median -22,0%. Skor panas ≥ 4 (jual 10%): belum pernah punya kejadian dengan return 90H. Skor panas ≥ 6 (jual 20%): belum pernah punya kejadian dengan return 90H.

Sepanjang riwayatnya, skor panas paling tinggi 3 (2026-05-31, harga $72,05). Di hari ATH (2026-09-22, $97,27) skornya 1. Artinya puncak terakhir itu 'dingin': indikatornya nggak pernah panas, dan lapisan ini NGGAK nangkap puncaknya. Yang ketangkap cuma reli-reli sebelumnya (lihat tabel episode). Kandidat buat puncak dingin, jual pas tren patah (close < 200DMA dalam setahun dari ATH), gue tes tapi nggak gue masukin skor: median 90H sesudahnya +41,8% (n=11), di atas baseline +27,8%. Itu bukan sinyal jual, dan dia tabrakan sama v2 yang justru nambah beli di drawdown ≥ 25%.

### Episode jual di simulasi

Tanggal jual yang berdekatan (jarak ≤ 60 hari) digabung. Kolom sesudahnya dibanding harga jual rata-rata episode itu.

| Episode | Kali jual | Porsi terbesar | Harga jual rata-rata | 365H kemudian | Terendah 365H | Tertinggi 365H |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2024-12-19 | 1 | 5% | $24,96 | -0,4% | -58,9% | +134,9% |
| 2026-06-04 → 2026-06-18 | 2 | 5% | $66,39 | — | — | — |

### Simulasi: tahan terus vs tangga jual

DCA rata $100 tiap 14 hari, dalam USD. Kelipatan = (nilai koin + kas) ÷ modal. Versi ketiga beliin lagi 12,5% dari kas tiap tanggal tranche selama drawdown ≥ 50%. Nggak ada pajak, fee, atau bunga kas.

| Mulai | Strategi | Kelipatan modal | Drawdown terdalam | Kali jual | Harga jual rata-rata | Sisa kas (% nilai akhir) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2024-12-05 | Tahan terus | 1,92x | 53% | 0 | — | 0% |
| 2024-12-05 | Tangga jual, kas didiemin | 1,92x | 53% | 3 | $64,63 | 9% |
| 2024-12-05 | Tangga jual, kas dibeliin lagi pas drawdown ≥ 50% | 1,93x | 53% | 3 | $64,64 | 9% |

Mulai 2024-12-05: tahan 1,92x, tangga jual 1,92x, tangga jual + beli lagi 1,93x. Drawdown terdalam 53% / 53% / 53%. Jual terus kasnya didiemin ngalahin tahan-terus di 1 dari 1 titik mulai. Jual terus dibeliin lagi pas drawdown dalam ngalahin di 1 dari 1. Satu titik mulai, satu siklus: ini ilustrasi mekanismenya doang.

### Sisi beli: sinyal value, riwayat panjang

Di sini yang bagus median yang LEBIH TINGGI dari baseline. Ini konteks buat tranche v2, bukan pengali baru.

| Sinyal | Kejadian | n 90H | Median 90H | Median 180H | Median 365H | Naik di 90H | Titik terendah 90H | Titik tertinggi 90H |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline, tiap 14 hari | 52 | 46 | +27,8% | +70,4% | +75,6% | 65,2% | -15,1% | +45,3% |
| Drawdown ≥ 25% (inti v2) | 32 | 30 | +42,4% | +102,5% | +91,3% | 70,0% | -14,7% | +75,9% |
| Drawdown ≥ 50% | 9 | 9† | +94,0% | +191,3% | +179,5% | 100,0% | -12,4% | +112,8% |
| Mayer < 0,8 | 7 | 7† | +45,7% | +138,8% | +110,3% | 100,0% | -17,3% | +65,9% |
| Harga di bawah 200WMA | 0 | 0 | — | — | — | — | — | — |
| MVRV < 1 | 0 | 0 | — | — | — | — | — | — |
| Skor value ≥ 2 | 6 | 6† | +50,9% | +166,0% | — | 100,0% | -10,5% | +65,4% |
| Skor value ≥ 3 | 0 | 0 | — | — | — | — | — | — |

Baseline 90H median +27,8%, naik 65% (n=46). Drawdown ≥ 25% (inti v2) +42,4%, naik 70% (n=30); Drawdown ≥ 50% +94,0%, naik 100% (n=9); Skor value ≥ 2 +50,9%, naik 100% (n=6). Kejadiannya ngumpul di segelintir bear market, jadi n efektifnya jauh lebih kecil dari yang tertulis.

## Catatan data

- Harga BTC harian (+OHLCV): 3391 bar dari data-api.binance.vision (api.binance.com kena HTTP 451 di region mesin ini, jadi yang kepake mirror data publiknya).
- Funding BTC: 7488 print Binance (arsip bulanan, unduh 2 bulan baru/terakhir, cache 81 bulan, kosong 1) sampai 2026-10-31, ditambah 84 print OKX buat nutup bulan yang arsipnya belum terbit. REST futures Binance (fapi) 451.
- HYPE: 724 candle harian + 48 print funding dari Hyperliquid. OI HYPE hari ini 18458256 koin (~$1,149,321,783).
- Fear & Greed alternative.me: 3219 hari.
- ETF BTC dari Farside langsung (https://farside.co.uk/bitcoin-etf-flow-all-data/): 739 hari.
- Suplai stablecoin DefiLlama: 3287 hari. Ini konteks, bukan komponen skor.
- USD/IDR Yahoo: 2428 hari, buat ngubah tranche ke koin.
- Dominasi BTC CoinGecko hari ini 57.79%. Riwayat dominasi butuh API pro, jadi cuma snapshot.
- OI BTC dari OKX (bukan Binance — endpoint OI futures-nya 451): 1064 hari. OI nggak masuk skor.
- CoinMetrics community: 5977 hari harga BTC (dari 2010) + 5977 hari MVRV, terakhir 2026-11-27. Cuma dipakai lapisan siklus, skor v2 nggak nyentuh ini.
- Market cap HYPE CoinGecko gagal (HTTP Error 429: Too Many Requests); P/E HYPE kosong.
- Fundamental HYPE: 705 hari pendapatan holder + 705 hari fee (DefiLlama), 0 hari market cap (CoinGecko gratis cuma kasih 365 hari).

## Bukan saran investasi

Ini catatan DCA gue sendiri. Sampelnya terbatas, return 90 hari masih saling tumpuk, dan ETF cuma ada sejak 2024. Jangan naikkin tranche cuma karena satu sel di tabel hijau. Sisi jual lebih tipis lagi buktinya: empat puncak siklus, dan indikatornya dipilih orang justru karena cocok sama puncak-puncak itu.
