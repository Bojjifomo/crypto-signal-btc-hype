# AGENTS.md — AGY Office Auto-Pilot & Ecosystem Source of Truth

> Shared operating rules for all AI coding agents (Antigravity / Claude / Codex) working in **`Bojjifomo/crypto-signal-btc-hype`**.  
> Source of Truth: `Bojjifomo/agy-office` (`rules/AGENTS.md`) & `ECOSYSTEM.md`.

---

## 1. AGY Office Auto-Pilot Rules

1. **Map Before Reading (`CODEBASE_MAP.md` First)**
   - Always read `CODEBASE_MAP.md` before scanning the repository.
   - Open **only the 1–5 exact target files** needed for the task. Never bulk-read unrelated directories.
   - Refresh `CODEBASE_MAP.md` via `/office-map` after adding, renaming, or removing modules.
2. **Right-Sized Delegation & Minimal Context**
   - Match effort and model tier to task complexity: quick lookups/reads → `flash`, standard features/fixes → default/balanced, deep architecture/multi-file refactors → `pro`.
   - For multi-step or risky changes, follow **Plan → Verify/Approval → Implement → Review → Summarize**.
   - Keep subagent prompts targeted with exact file paths from `CODEBASE_MAP.md`.
3. **Locked Strategy & Verification Guardrails**
   - **LOCKED**: Never modify the locked v2 DCA rules in `config.toml` (`tests/test_signals.py::test_rules_locked` MUST pass).
   - Run `pytest -q` and validate `<script>` JS syntax in `cryptomonitor/briefing_ui.py` before committing.
   - All external data fetchers (Yahoo, DeFiLlama, RSS, RPC) MUST be **stdlib-only, 0-API-key where possible, and fail-open** with short timeouts.

---

## 2. Safety, Secrets & Data Isolation

- **Zero Secrets in Git / Chat / Logs**: Never commit `.env`, `TG_BOT_TOKEN`, `TG_CHAT_ID`, Helius/Alchemy RPC URLs with API keys, or local SQLite DBs (`data/monitor.db`).
- **Read-Only Cross-Terminal Bridges**: `terminal_bridge.py` reads `LP-Terminal`, `wallets.db`, and `fund.db` **strictly read-only** — never mutate another repo's database from here.
- **No Unsolicited Destructive Git Actions**: Never force-push `main`, and preserve existing comments/docstrings unrelated to the change.

---

## 3. Ecosystem Source of Truth (10 Active vs 20 Legacy Repos)

**HARD RULE: NEVER add features to any LEGACY / ARCHIVE repo.** Always edit the active Source of Truth repo below.

### Active Production Repos (10)
| # | Repo | Role | Mac mini Port |
| :-: | :--- | :--- | :--- |
| 1 | `Bojjifomo/LP-Terminal` | **Unified 4-Chain LP Execution** (Elysium, RH, Solana DLMM, BNB) | `8899` |
| 2 | `Bojjifomo/crypto-signal-btc-hype` | **Morning & LP Desk** (DCA BTC/HYPE v2, IHSG Watch, LP Pulse, Bond Regime, Venue Safety) | `8800` |
| 3 | `Bojjifomo/rh-wallet-finder` | **Robinhood Chain LP Wallet Indexer & Strategy DNA** (`wallets.db`) | Streamlit (`8501`) |
| 4 | `Bojjifomo/elysium-wallet-finder` | **Elysium LP Wallet Indexer & Strategy DNA** (`wallets.db`) | Streamlit (`8502`) |
| 5 | `Bojjifomo/personal-finance` | **Saku Daily Spending PWA** (iPhone OCR, `saku.db`) | Tailscale Serve |
| 6 | `Bojjifomo/fund` *(private)* | **Net Worth & IPS Guardrail** (`fund.db`, LP cap ≤ 10%) | `7799` |
| 7 | `Bojjifomo/Higround` | **Higround Coffee Finance/Ops & Run Club** | Vercel / CLI |
| 8 | `Bojjifomo/higround-rnd` | **Higround R&D Menu, HPP/COGS & Viral Radar** | CLI / Scheduled |
| 9 | `Bojjifomo/mac-terminal` | **Mac mini Remote & 1-Tap Ops Deck (`/ops`)** | `8765` |
| 10 | `Bojjifomo/agy-office` *(private)* | **AGY Office Rules, Skills & Orchestration** | Plugin / MCP |

### Legacy / Archive Repos (20 — DO NOT EDIT)
- **Origin Monorepo (1)**: `Capstone1`
- **Replaced LP Terminals (5)**: `rh-terminal`, `dlmm-terminal`, `elysium-terminal`, `dlmm-flip-terminal`, `lp-webrh`
- **Replaced Watchers & Research Bots (6)**: `lp_exit_watcher`, `Fault-LP-Detector`, `rh-lp-analyzer`, `rh-smart-lp-finder`, `lp-call-bot`, `orchestrator`
- **Replaced Agent Office v1 (1)**: `agent-office`
- **Inactive / Archived Experiments (7)**: `Capstone-2`, `Capstone-3`, `capstone-tiga`, `Capstone-tigaa`, `allthestuffs`, `bey--tracker`, `Airdrop-Tracker`
