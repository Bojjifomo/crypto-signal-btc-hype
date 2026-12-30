# CODEBASE_MAP — `Bojjifomo/crypto-signal-btc-hype`

> Generated via `/office-map` on 2026-12-15 01:46 UTC · **48 files** (20,746 lines).  
> Morning & LP Desk (DCA BTC/HYPE v2 locked, IHSG Watch, LP Pulse, Bond Regime, Bottom Outlier, Airdrop Radar, port 8800).  
> **Minimal-Context Rule**: Read this map first and open ONLY the 1–5 target files needed.

## `(root)`

| File | Lines | Purpose | Primary Exports / Symbols |
| :--- | ---: | :--- | :--- |
| `ECOSYSTEM.md` | 71 | Bojjifomo Ecosystem Registry (Single Source of Truth) | – |
| `README.md` | 220 | Monitor sinyal beli & jual BTC & HYPE | – |
| `config.toml` | 263 | Aturan v2 dikunci SEBELUM backtest dijalankan ulang (17 Nov 2026). | – |
| `dashboard.html` | 738 | – | – |
| `pyproject.toml` | 3 | TOML config | – |
| `report.md` | 682 | Laporan sinyal beli & jual — BTC & HYPE | – |
| `run.sh` | 5 | usr/bin/env bash | – |

## `cryptomonitor`

| File | Lines | Purpose | Primary Exports / Symbols |
| :--- | ---: | :--- | :--- |
| `cryptomonitor/__init__.py` | 3 | Monitor sinyal beli BTC & HYPE plus backtest skor DCA. | – |
| `cryptomonitor/__main__.py` | 154 | CLI: python -m cryptomonitor fetch\|backtest\|score\|zones\|all\|serve\|briefing | `main` |
| `cryptomonitor/airdrop_radar.py` | 272 | 5-Factor 'Next Meteora S1' Airdrop Alpha Radar (stdlib only, 0 API keys). | `score_airdrop_candidate`, `fetch_airdrop_radar` |
| `cryptomonitor/asym.py` | 224 | ASIM: ukuran beli, batas rugi, target, dan pantauan taruhan BTC, HYPE, NVDA. | `band`, `first_hit`, `rates`, `quote`, `where`, `save`, `basis`, `settle`, `check`, `told`, `message`, `build`, `as_text` |
| `cryptomonitor/backtest.py` | 459 | Event study dengan dedupe 14 hari, plus DCA dan tes acak. | `parse_start`, `make_grid`, `cooldown_events`, `forward_return`, `summarize`, `predicates`, `shuffle_test`, `simulate_dca` |
| `cryptomonitor/bottom_outlier.py` | 244 | Potential Bottom & Statistical Outlier DCA Engine (stdlib only, 0 API keys). | `compute_rsi`, `detect_bullish_divergence`, `compute_zscore`, `evaluate_bottom_outlier`, `simulate_average_down` |
| `cryptomonitor/briefing_alerts.py` | 305 | Harness #1: Telegram Morning / 6-Hour Digest & Smart Deduplicated Alert Engine. | `init_alert_db`, `evaluate_alert_triggers`, `send_telegram_message`, `run_alert_check` |
| `cryptomonitor/briefing_conclusions.py` | 515 | Deterministic 'Analisa & Konklusi Desk' engine (V3 — Chart-First DCA Zones, News Sentiment, NVDA & 3-Chain LP) | `synthesize_conclusions`, `format_cli_digest` |
| `cryptomonitor/briefing_data.py` | 2425 | Engine data live & analitik untuk Always-On Briefing & 3-Chain LP Desk. | `init_briefing_db`, `get_settings`, `save_settings`, `list_catalysts`, `add_catalyst`, `delete_catalyst`, `week_range_label`, `next_moon_events` |
| `cryptomonitor/briefing_ihsg.py` | 633 | IHSG (IDX Composite) Exit & Re-Entry Watch Desk — 0 API key, stdlib only. | `fetch_usdidr_tv`, `classify_foreign_flow_news`, `next_msci_review_window`, `evaluate_ihsg_reentry`, `fetch_ihsg_desk` |
| `cryptomonitor/briefing_macro.py` | 288 | Macro Scenario Playbook (Forex Factory -> Dampak ke Crypto) & Live News Sentiment Engine. | `macro_crypto_scenario`, `score_headline_sentiment`, `fetch_asset_news` |
| `cryptomonitor/briefing_server.py` | 540 | Always-on local HTTP server (stdlib only) untuk Briefing & 3-Chain LP Desk di Mac mini. | `BriefingState`, `make_handler`, `write_static_briefing`, `run_server` |
| `cryptomonitor/briefing_ui.py` | 1904 | Halaman utama `/`: desk editorial per tab (Holdings, IHSG, Makro, ETF, LP, stress test) dengan bagian The Wire tertanam. | `render_briefing_html` |
| `cryptomonitor/cycle.py` | 432 | Lapisan siklus: kapan pasar "panas" (mulai jual bertahap) dan kapan "murah". | `CyclePoint`, `Heat`, `Value`, `rolling_mean`, `trailing_percentile`, `build_cycle`, `blowoff`, `sell_fraction_for` |
| `cryptomonitor/cycle_backtest.py` | 328 | Backtest lapisan siklus: event study sinyal jual/value + simulasi tangga jual. | `sell_predicates`, `value_predicates`, `primary_horizon`, `event_rows`, `simulate_ladder`, `sell_episodes`, `analyze_cycle` |
| `cryptomonitor/cycle_report.py` | 489 | Bagian laporan buat lapisan siklus: zona hari ini, peta harga, bukti backtest. | `heat_max`, `summary_lines`, `live_lines`, `rules_lines`, `asset_lines` |
| `cryptomonitor/dashboard.py` | 943 | dashboard.html: workstation analisa reversal, zona beli konfluensi, dan DCA BTC & HYPE. | `render_dashboard` |
| `cryptomonitor/desk_framework.py` | 315 | Top 1% Investor Desk Guardrails (stdlib only, 0 API keys). | `evaluate_bond_regime`, `fetch_bond_regime`, `recovery_math`, `compute_lp_expectancy`, `evaluate_volatility_triage` |
| `cryptomonitor/engine.py` | 297 | Rangkai DB → skor hari ini + backtest + laporan. | `long_prices`, `build_cycle_bundle`, `build_reversal_bundle`, `build_bundle`, `publish`, `print_zones` |
| `cryptomonitor/fetch.py` | 593 | Tarik data publik. Satu sumber gagal nggak menggagalkan yang lain. | `fetch_btc_prices`, `fetch_btc_funding`, `fetch_hype`, `fetch_fear_greed`, `fetch_etf`, `fetch_stables`, `fetch_fx`, `fetch_context` |
| `cryptomonitor/lib.py` | 438 | HTTP, SQLite, tanggal, dan format angka Indonesia (titik ribuan, koma desimal, jt/M). | `repo_root`, `load_config`, `today_utc`, `utc_date_from_ms`, `utc_date_from_s`, `parse_iso`, `http_bytes`, `http_json` |
| `cryptomonitor/lp_pulse.py` | 1553 | 3-Chain LP Pulse Census Engine (Liquid Fleet style) for Elysium, Robinhood Chain, and Solana. | `b58encode`, `b58decode`, `init_lp_pulse_db`, `discover_helius_rpc`, `discover_solana_lps_via_helius`, `sync_solana_census`, `compute_evm_lp_pulse`, `compute_solana_lp_pulse` |
| `cryptomonitor/lp_pulse_ui.py` | 642 | Dedicated `/lp-pulse` Dark Editorial Poster UI (Liquid Fleet aesthetic) for Solana, Elysium & Robinhood Chain. | `render_lp_pulse_html` |
| `cryptomonitor/parse.py` | 229 | Parser murni. Nggak nyentuh jaringan, biar gampang dites. | `parse_flow_cell`, `parse_farside_date`, `parse_farside_html`, `parse_etf_csv`, `parse_binance_funding_csv`, `parse_binance_funding_zip`, `parse_binance_klines`, `parse_binance_klines_ohlcv` |
| `cryptomonitor/report.py` | 543 | Laporan bahasa santai. Angka pakai titik ribuan, koma desimal, jt/M. | `render`, `console_summary`, `render_live_plain` |
| `cryptomonitor/reversal.py` | 819 | Lapisan reversal & zona beli terbaik (v4): analisa kesiapan reversal dan peta konfluensi support. | `ReversalPoint`, `ReversalScore`, `Anchor`, `EntryZone`, `DcaLeg`, `DcaPlan`, `compute_rsi`, `compute_weekly_rsi` |
| `cryptomonitor/reversal_backtest.py` | 333 | Backtest lapisan reversal: probabilitas pantulan (MFE >= target), sisa risiko turun (MAE), | `reversal_predicates`, `summarize_reversal`, `reversal_shuffle_test`, `analyze_reversal` |
| `cryptomonitor/reversal_report.py` | 296 | Bagian laporan & ringkasan terminal buat lapisan reversal dan peta zona beli terbaik. | `live_lines`, `rules_lines`, `backtest_lines`, `console_zones` |
| `cryptomonitor/signals.py` | 220 | Skor beli. | `Feature`, `Score`, `funding_window`, `etf_window`, `build_features`, `etf_capitulation`, `is_invalidated`, `multiplier_for` |
| `cryptomonitor/widget_feed.py` | 431 | Slim JSON feeds for the iPhone widgets: LP Desk Vital (`/api/widget/desk`) & AGY Office bridge (`/api/widget/agy`). | `build_desk_widget`, `agy_widget_path`, `read_agy_widget` |
| `cryptomonitor/radar_wire.py` | 1267 | Feed publik The Wire: fetch, cache `radar.db`, snapshot `/api/wire`. | `WireState`, `snapshot`, `desk_data`, `hub` |
| `cryptomonitor/wire_desk.py` | 593 | Analisa & harness The Wire: pendorong makro, tindakan, bacaan silang, cek kualitas data, probe layanan. | `build_hub`, `drivers`, `actions`, `cross_reads`, `checks`, `probe_services` |
| `cryptomonitor/wire_ui.py` | 731 | Bagian The Wire yang ditanam ke `briefing_ui.py`: CSS, chart, analisa, berita, kalkulator, sistem, palet perintah. | `HUB_CSS`, `CHART_JS`, `HUB_JS`, `TABS` |
| `cryptomonitor/desk_jobs.py` | 50 | Jalankan kerjaan yang bisa nyangkut di thread sendiri dengan batas waktu; kerjaan yang sama nggak dobel. | `start`, `result`, `bounded` |
| `cryptomonitor/macro.py` | 323 | FED, YLD, CORR: Polymarket + kontrak Fed Funds, kurva US Treasury, korelasi harian. Jaringan & cache lewat `terminal.py`. | `fed`, `yields`, `corr`, `as_text`, `SCREENS` |
| `cryptomonitor/portfolio.py` | 354 | PORT: wallet Hyperliquid read-only + catatan manual, P&L, risiko, bacaan. Alamat cuma di SQLite lokal. | `build`, `update`, `combine`, `as_text` |
| `cryptomonitor/flows.py` | 552 | FLOW dan RRG: suplai stablecoin, ETF BTC, CFTC, unit ETF State Street, kekuatan relatif dalam skor z, plus uji ke belakang. | `flow`, `rrg`, `backtest`, `history`, `as_text`, `SCREENS` |
| `cryptomonitor/simulate.py` | 245 | SIM: PORT plus isian lokal digerakkan pakai beta terukur atau kejadian asli. | `build`, `save`, `beta`, `episodes`, `lp_value` |
| `cryptomonitor/lp_hodl.py` | 299 | LPH: fee, rugi harga, dan LP vs HODL per posisi tertutup, dari Meteora dan database wallet finder. | `build`, `score`, `meteora_position`, `evm_position`, `sureness` |
| `cryptomonitor/terminal_lab_ui.py` | 158 | Tampilan FLOW, RRG, SIM, LPH dan ringkasan aliran dana di Hari Ini. Disisipin ke `TERM_JS`. | `LAB_CSS`, `LAB_JS` |
| `cryptomonitor/terminal.py` | 706 | Data tab Terminal on-demand (candle, order book, funding, OI, opsi, likuidasi) dengan cache TTL. Dipakai `/api/term/*` dan CLI `term`. | `screen`, `tick`, `as_text`, `check`, `cache` |
| `cryptomonitor/terminal_ui.py` | 439 | Tampilan tab Terminal: baris perintah, layar aset, PORT, FUND, OPT, LIQ, FED, YLD, CORR, CARI. | `TERM_CSS`, `TERM_TAB`, `TERM_JS` |
| `cryptomonitor/static/lightweight-charts.js` | 7 | Library chart TradingView 5.4.0 (Apache-2.0), jangan diedit. | – |
| `cryptomonitor/terminal_bridge.py` | 801 | Read-only, 0-RPC cross-terminal harness untuk Mac mini Andreas. | `discover_paths`, `read_all_terminals` |

## `deploy`

| File | Lines | Purpose | Primary Exports / Symbols |
| :--- | ---: | :--- | :--- |
| `deploy/install_briefing_launchd.sh` | 86 | usr/bin/env bash | – |
| `deploy/install_launchd.sh` | 85 | usr/bin/env bash | – |

## `tests`

| File | Lines | Purpose | Primary Exports / Symbols |
| :--- | ---: | :--- | :--- |
| `tests/test_asym.py` | 114 | Tes ASIM: batas rugi, zona, pemecahan saham, pantauan, dan simpanan. | `offline`, `feed`, `test_first_hit_counts_the_stop_first_and_the_gap`, `test_bands`, `test_shipped_rates_are_complete`, `test_zone_uses_highest_close_and_splits_after_the_study`, `test_settle_ignores_the_entry_day_and_follows_splits`, `test_watch_reports_once_after_it_was_sent`, `test_dead_source_keeps_bets_running`, `test_save_rejects_bad_input`, `test_screen_and_text` |
| `tests/test_bottom_and_airdrop.py` | 113 | Unit & integration tests for bottom_outlier.py and airdrop_radar.py. | `test_rsi_divergence_and_zscore`, `test_bottom_outlier_vs_falling_knife`, `test_simulate_average_down`, `test_airdrop_radar_scoring_and_discovery` |
| `tests/test_briefing.py` | 414 | Offline unit tests untuk Always-On Briefing & 3-Chain LP Desk. | `test_moon_and_week_label`, `test_us_market_session_states`, `test_fee_parsing_and_il_breakeven`, `test_realized_vol_ann`, `test_dlmm_nov2026_rules`, `test_catalysts_and_settings_crud`, `test_terminal_bridge_and_conclusions`, `test_v3_macro_scenarios_news_zones_and_alerts` |
| `tests/test_cycle.py` | 258 | Tes lapisan siklus. Nggak ada jaringan. | `test_cycle_rules_locked`, `test_rolling_mean`, `test_trailing_percentile_uses_only_the_past`, `test_trailing_percentile_window_drops_old_values`, `test_heat_tiers_and_ladder`, `test_blowoff_any_classic_trigger`, `test_heat_gated_when_v2_core_is_on`, `test_missing_data_never_adds_heat` |
| `tests/test_desk_framework.py` | 175 | Unit & integration tests for cryptomonitor.desk_framework and Morning Desk integrations. | `test_bond_regime_classifications`, `test_fetch_bond_regime_fail_open_and_normalizes`, `test_recovery_math_and_lp_expectancy`, `test_volatility_triage_triggers_and_questions`, `test_integrations_terminal_bridge_alerts_and_cli_digest` |
| `tests/test_ihsg.py` | 152 | Unit tests for the IHSG Exit & Re-Entry Watch Desk, Foreign Flow classifier, and V4 improvements. | `test_foreign_flow_news_classifier`, `test_ihsg_reentry_scoring_all_regimes`, `test_ihsg_zones_msci_schedule_alerts_and_ui`, `test_terminal_bridge_iso_timestamps` |
| `tests/test_lp_pulse.py` | 273 | Unit tests for the 3-Chain LP Pulse Census Engine (Elysium, Robinhood Chain & Solana Helius+Meteora). | `test_base58_roundtrip_and_gpa_owner_extract`, `test_discover_helius_rpc_reads_only_rpc_url`, `test_evm_lp_pulse_census_from_wallets_db`, `test_solana_position_classifier_and_census`, `test_lp_pulse_http_routes_and_secret_redaction`, `test_discover_paths_smart_scan_and_dir_override` |
| `tests/test_parse.py` | 41 | Parser Farside / CSV / funding. Nggak ada jaringan. | `test_farside_html_total_column_is_millions`, `test_etf_csv_is_already_usd`, `test_binance_funding_csv_skips_header`, `test_binance_kline_date_is_utc` |
| `tests/test_reversal.py` | 266 | Tes lapisan reversal & zona beli (v4). Nggak nyentuh jaringan. | `test_reversal_rules_locked`, `test_indicators_have_no_lookahead`, `test_btc_reversal_score_and_phases`, `test_exhaustion_is_gated_by_drawdown_core`, `test_hype_reversal_score_uses_mayer_and_pe`, `test_entry_zones_and_dca_plan_hype_invalidation`, `test_volume_support_nodes_finds_heavy_shelf`, `test_analyze_reversal_computes_mae_mfe_and_bounce` |
| `tests/test_signals.py` | 330 | Tes logika sinyal. Nggak ada jaringan. | `test_rules_locked`, `test_v2_drawdown_is_the_core_and_sma_is_ignored`, `test_fear_alone_adds_nothing`, `test_funding_only_confirms_a_drawdown`, `test_etf_combo_band_and_capitulation`, `test_v1_needs_all_three_and_v2_does_not_use_sma`, `test_hype_invalidation_zeros_tranche_only_below_60`, `test_etf_lag_ignores_same_day_print` |
| `tests/test_radar_wire.py` | 591 | Kontrak feed & route The Wire. | – |
| `tests/test_desk_resilience.py` | 150 | Sumber nyangkut, folder ditahan macOS, hitungan error, NaN, retry (offline). | – |
| `tests/test_flows.py` | 114 | Aliran dana, uji statistik, dan RRG (offline). | – |
| `tests/test_simulate.py` | 86 | Beta, nilai LP, likuidasi, rupiah, dan kejadian asli (offline). | – |
| `tests/test_lp_hodl.py` | 91 | Hitungan LP vs HODL, dua sumbernya, dan CLI (offline). | – |
| `tests/test_macro.py` | 126 | Hitungan FED, YLD, CORR, dan sumber yang mati (offline). | – |
| `tests/test_portfolio.py` | 166 | Hitungan nilai, P&L, catatan manual, dan keamanan route PORT (offline). | – |
| `tests/test_terminal.py` | 220 | Hitungan, cache, route, dan CLI tab Terminal (offline). | – |
| `tests/test_wire_desk.py` | 225 | Analisa, harness, dan route halaman utama. | – |
| `tests/fixtures/farside_snippet.html` | 18 | – | – |

## `ios`

| File | Lines | Purpose | Primary Exports / Symbols |
| :--- | ---: | :--- | :--- |
| `ios/README.md` | 60 | Panduan install widget iPhone (Scriptable) | – |
| `ios/LP Desk Vital.js` | 726 | Scriptable widget: Morning Card + Catalyst & Signal + IHSG Watch (small/medium/large/lock) | – |
| `ios/AGY Office.js` | 223 | Scriptable widget: agent sessions, context %, blocked tools, TASKS.md | – |
| `tests/test_widget_feed.py` | 172 | Widget feed unit + HTTP route tests | – |
