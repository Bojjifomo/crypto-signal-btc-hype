# Widget iPhone — LP Desk Vital & AGY Office

Dua widget home/lock screen (app **Scriptable**, gratis), datanya dari Morning Desk di Mac mini (`:8800`).
Widget cuma **baca**: nggak ada tombol trade, key tetap di Mac.

| Widget | Isi | Feed |
| --- | --- | --- |
| **LP Desk Vital** | Morning Card (BTC/HYPE/SOL, guard HYPE, F&G, DCA, makro) + Catalyst & Signal (USD red, earnings, katalis manual, Bottom Outlier, Airdrop Radar, ETF) + IHSG Watch (skor re-entry, USD/IDR, asing, MSCI, bank) + LP α & IPS | `/api/widget/desk` |
| **AGY Office** | Session agent jalan / perlu dicek, context max %, subagent, tool diblok, token & tool hari ini, TASKS.md | `/api/widget/agy` |

## 1. Mac mini

1. `git pull` di `crypto-signal-btc-hype`, restart briefing server (launchd / `Buka Briefing.command`).
2. Pastikan server bisa dijangkau dari HP: launchd (`deploy/install_briefing_launchd.sh`) sudah bind
   `0.0.0.0:8800`, atau pakai `tailscale serve`. Jangan buka port ke internet.
3. **AGY Office**: di repo `agy-office` → `git pull && npm run build && sh scripts/install.sh`. Hook-nya
   otomatis nulis `~/.gemini/config/plugin-data/agy-office/widget.json` tiap turn agent selesai
   (dan maksimal tiap 60 detik selama tool jalan). Buat isi awal: `node dist/widget.mjs`.
   Lokasi lain? Set `AGY_WIDGET_JSON` (env) atau setting `agy_widget_json` di desk.
4. Cek di Safari HP: `http://<mac-mini>:8800/api/widget/desk` dan `/api/widget/agy` harus keluar JSON.

## 2. iPhone (dua-duanya)

1. Install **Scriptable**. Taruh `LP Desk Vital.js` dan `AGY Office.js` di **iCloud Drive › Scriptable**
   (atau Scriptable → **+** → paste isinya, kasih nama yang sama).
2. Ganti `SITE` di baris atas tiap script ke alamat Mac mini lewat Tailscale (contoh
   `http://mac-mini.tail1234.ts.net:8800`). ▶ buat nyoba.
3. Home screen: tahan → **+** → Scriptable → pilih ukuran → **Edit Widget** → Script.

### Parameter widget (Edit Widget → Parameter)

| Script | Ukuran | Parameter | Hasil |
| --- | --- | --- | --- |
| LP Desk Vital | Medium | *(kosong)* | Vital: coin cards (EV/guard/mult) + makro + IHSG + Venue Safety |
| | Medium | `morning` | Action Banner + coin cards detail (Z1 DCA & PI) + makro/10Y |
| | Medium | `catalyst` | 3 katalis terdekat + sinyal Bottom/Airdrop/ETF |
| | Medium | `ihsg` | IHSG hero + bar skor + USD/IDR + Big-4 bank |
| | Medium | `safety` | Venue Safety (HyperLend · Kamino · Bybit TVL/1D/Z + USDC Peg) |
| | Medium | `lp` | LP Expectancy/Payoff/Trap + IPS Cap bar + Bond/3-Chain Pulse |
| | Large | — | Executive Desk lengkap (Action Banner, 3 coin cards, 2-col split, Safety & LP) |
| | Lock Circular | *(kosong)* / `ihsg` / `safety` / `lp` | Guard HYPE / skor IHSG / Venue Safety / IPS LP % |
| AGY Office | Small/Medium/Large/Lock | — | Makin besar makin banyak session |

**Saran 2 iPhone**: iPhone "Desk" di charger (StandBy) → Smart Stack isi LP Desk Vital Large + Medium
`catalyst` + Medium `ihsg` + AGY Office Medium. iPhone harian → Lock Screen: Rectangular LP Desk,
Circular guard HYPE, Circular AGY ctx.

Pojok kanan atas = umur data. Kuning / ⚠︎ = Mac nggak kejangkau (widget pakai cache terakhir) atau
snapshot desk lebih tua dari 7 jam. Tap LP Desk = buka briefing lengkap.
