# Bojjifomo Ecosystem Registry (Single Source of Truth)

Dokumen ini adalah peta resmi seluruh ekosistem repo `Bojjifomo` (32 repo) di Mac mini & GitHub.
Tujuan utamanya: **mencegah split-brain** — supaya baik lu maupun agent AI (Antigravity / Claude) selalu mengedit repo yang benar dan tidak lagi menyentuh copy legacy.

> **Aturan Keras untuk Agent & Developer:**
> 1. **DILARANG** menambah fitur baru ke repo berstatus **LEGACY / ARCHIVE** (termasuk `Capstone1`, `rh-terminal`, `dlmm-terminal`, `elysium-terminal`, `dlmm-flip-terminal`).
> 2. Semua perubahan eksekusi LP lintas chain (Elysium, RH, Solana DLMM) hanya masuk ke **`LP-Terminal`**.
> 3. Semua perubahan morning desk, IHSG watch, DCA BTC/HYPE, LP Pulse, & cross-terminal bridge masuk ke **`crypto-signal-btc-hype`**.
> 4. Semua pengeluaran harian pribadi hanya diinput lewat **`personal-finance` (Saku)**; **`fund`** hanya membaca agregat bulanan untuk neraca & IPS.

---

## 1. Active Production Repos (Source of Truth)

| Domain | Repo Aktif (Source of Truth) | Port Mac mini | Lokasi Lokal Umum | Data / DB Utama | Peran |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **LP Execution (3-Chain)** | `Bojjifomo/LP-Terminal` | `8899` | `~/Projects/src/LP-Terminal` | `data/journal.jsonl`, `data/activity_log.jsonl`, `data/<chain>/` | Satu-satunya terminal eksekusi LP (Elysium, RH, Solana DLMM) |
| **Morning Desk & Signals** | `Bojjifomo/crypto-signal-btc-hype` | `8800` | `~/Projects/src/crypto-signal-btc-hype` | `data/monitor.db` (read-only ke `LP-Terminal`, `wallets.db`, `fund.db`) | DCA BTC/HYPE, IHSG Exit/Re-Entry, LP Pulse, Cross-Terminal Net Alpha |
| **Wallet Indexing (EVM)** | `Bojjifomo/rh-wallet-finder` & `Bojjifomo/elysium-wallet-finder` | Streamlit | `~/Projects/src/rh-wallet-finder`, `~/Projects/src/elysium-wallet-finder` | `data/wallets.db` | Indexer posisi LP on-chain (target ke depan: gabung 1 repo berparameter chain) |
| **Daily Spending (iPhone PWA)** | `Bojjifomo/personal-finance` (Saku) | Tailscale Serve | `~/Projects/src/personal-finance` | `data/saku.db` | Input harian, Apple Vision OCR struk/QRIS, anti-impulse coach |
| **Net Worth & IPS** | `Bojjifomo/fund` *(private)* | Local | `~/Projects/src/fund` | `fund.db` | Neraca total (IDR/USD), alokasi sleeve, IPS guardrail (LP ≤ 10%) |
| **Higround Finance & Ops** | `Bojjifomo/Higround` (`finance/`) | CLI / Scheduled | `~/Projects/src/Higround/finance` | Google Sheets (`ids.json` gitignored) | Laporan laba rugi bulanan, Purchasing Price-Drift Alert, Weekly Ops Brief |
| **Higround Run Club** | `Bojjifomo/Higround` (`run-club/`) | Next.js / Vercel | `~/Projects/src/Higround/run-club` | Supabase / Strava / Intervals.icu | Pixel-art game & komunitas lari + yoga |
| **Higround R&D Menu** | `Bojjifomo/higround-rnd` | CLI / Scheduled | `~/Projects/src/higround-rnd` | `sumber-google/*.csv`, `rnd/` | Resep, HPP/COGS snapshot, `weekly_viral_radar.py`, `publish_menu.py` |
| **Mac Remote & Ops Deck** | `Bojjifomo/mac-terminal` | `8765` (default) | `~/Projects/src/mac-terminal` | `ops_services.json` (opsional) | Remote layar/keyboard dari iPhone + **1-Tap Ops Deck (`/ops`)** |
| **Agent Orchestration** | `Bojjifomo/agy-office` *(private)* | MCP / Plugin | `~/Projects/src/agy-office` | — | Routing spesialis, codebase map, token/context monitor |
| **Telemetry (Opsional)** | `Bojjifomo/power-meter`, `Bojjifomo/rpc-monitor` *(private)* | Daemon | `~/Projects/src/power-meter`, `~/Projects/src/rpc-monitor` | Log lokal | Monitoring listrik Mac mini & kuota RPC |

---

## 2. Alur Data Lintas Sistem (Zero Double-Entry)

```text
[LP-Terminal :8899] ──(journal.jsonl + activity_log.jsonl)──► [crypto-signal-btc-hype :8800]
[rh / elysium wallets.db] ────────────(read-only SQLite)─────►         ▲
[personal-finance Saku] ──(export-fund-summary)──► [fund.db] ──────────┘ (IPS Cap ≤10%)

[Higround Purchasing Form] + [Menu Recipe & Cost] ──► [Higround/finance price_drift + weekly_brief]
                                                            ▲
[higround-rnd weekly_viral_radar.py] ───────────────────────┘ (Senin pagi via /schedule)

[mac-terminal /ops] ──► 1-Tap Git Pull, Launchd Restart, Copy Error Logs, SQLite Backup (Mac mini)
```

---

## 3. Legacy & Kandidat Archive GitHub (DILARANG EDIT)

Repo di bawah ini sudah tergantikan atau tidak aktif. Checklist sebelum klik **Archive** di GitHub Settings:

| Kelompok | Repo | Digantikan Oleh / Catatan |
| :--- | :--- | :--- |
| **Monorepo Asal** | `Capstone1` | Pindahkan diff PR #127 (`wallet-finder` & `orchestrator`) ke repo masing-masing, lalu **archive** |
| **Terminal LP Lama** | `rh-terminal`, `dlmm-terminal`, `elysium-terminal`, `dlmm-flip-terminal`, `lp-webrh` | Digantikan 100% oleh `LP-Terminal` (port `8899`) |
| **Watcher & Riset Lama** | `lp_exit_watcher`, `Fault-LP-Detector`, `rh-lp-analyzer`, `rh-smart-lp-finder`, `lp-call-bot`, `orchestrator` | Sudah terintegrasi ke `LP-Terminal` / `wallet-finder` / `briefing_server` |
| **Agent Office v1** | `agent-office` | Digantikan oleh `agy-office` (Antigravity 2.0 native plugin) |
| **Tidak Aktif / Arsip** | `Capstone-2`, `Capstone-3`, `capstone-tiga`, `Capstone-tigaa`, `allthestuffs`, `bey--tracker`, `Airdrop-Tracker` | Bisa langsung di-archive hari ini |

---

## 4. Konvensi Port Mac mini (Anti-Tabrakan)

| Port | Service |
| :--- | :--- |
| `8800` | `crypto-signal-btc-hype` (`briefing_server`) |
| `8899` | `LP-Terminal` (Unified 3-Chain LP) |
| `8765` | `mac-terminal` (Remote + `/ops` Deck) |
| `8787` | `rh-smart-lp-finder` (legacy, jika masih dipakai) |
| `8501` / `8502` | Wallet Finders (Streamlit) |
| Tailscale Serve (dedicated port) | `personal-finance` (Saku PWA — jangan timpa port 443) |
