"""3-Chain LP Pulse Census Engine (Liquid Fleet style) for Elysium, Robinhood Chain, and Solana.

Data architecture:
- Elysium (99901) & Robinhood Chain (4663):
    Direct read-only SQLite census from local Mac mini `wallets.db`
    (`elysium-wallet-finder/data/wallets.db`, `rh_wallet_finder/data/wallets.db`).
    0 extra RPC calls; filters out launch lockers (`launch=0`) and atomic bots.
- Solana (Meteora DLMM):
    Option B Full-Chain Public Census via Helius RPC + Meteora Data API (0-RPC PnL)
    + optional Dune Analytics hook + automatic benchmark/self wallet fallback:
      1. Stage 1 (0 Helius RPC): Top active SOL-sided pools from `dlmm.datapi.meteora.ag/pools`.
      2. Stage 2 (Helius RPC, CU-capped): Discover real public LP wallets via
         `getProgramAccounts` (dataSlice offset 40, len 32 = owner pubkey only, ~10 CU/pool)
         + Helius Enhanced Transactions (`/v0/addresses/{pool}/transactions`) when an API key is present.
      3. Stage 3 (0 Helius RPC): Hydrate exact open/closed positions & PnL via
         `dlmm.datapi.meteora.ag/portfolio` & `/positions/{pool}/pnl` into local SQLite
         (`lp_pulse_solana_positions`) for fast 24H/7D census aggregation.
"""

from __future__ import annotations

import base64
import json
import math
import os
import sqlite3
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from cryptomonitor.briefing_data import get_settings, init_briefing_db
from cryptomonitor.lib import connect
from cryptomonitor.terminal_bridge import discover_paths

SOL_MINT = "So11111111111111111111111111111111111111112"
METEORA_DLMM_PROGRAM = "LBUZKhRxPF3XUpBCjp4YzTKgLccjZhTSDM9YuVaPwxo"
METEORA_DATAPI_DEFAULT = "https://dlmm.datapi.meteora.ag"
DEFAULT_BENCHMARK_WALLET = "WKX8JSQ7K4XNPHN24MjrDCi8fRVTr4KFkh4aa3TZmpt"
DEFAULT_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"

_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_MAP = {c: i for i, c in enumerate(_B58_ALPHABET)}


def b58encode(data: bytes) -> str:
    """Pure-stdlib Base58 encoder for 32-byte Solana public keys."""
    if not data:
        return ""
    num = int.from_bytes(data, "big")
    out: list[str] = []
    while num > 0:
        num, rem = divmod(num, 58)
        out.append(_B58_ALPHABET[rem])
    pad = 0
    for b in data:
        if b == 0:
            pad += 1
        else:
            break
    return ("1" * pad) + "".join(reversed(out))


def b58decode(text: str) -> bytes:
    """Pure-stdlib Base58 decoder."""
    if not text:
        return b""
    num = 0
    for ch in text:
        if ch not in _B58_MAP:
            raise ValueError(f"Invalid base58 character: {ch!r}")
        num = num * 58 + _B58_MAP[ch]
    raw = num.to_bytes((num.bit_length() + 7) // 8, "big") if num > 0 else b""
    pad = 0
    for ch in text:
        if ch == "1":
            pad += 1
        else:
            break
    return (b"\x00" * pad) + raw


def init_lp_pulse_db(conn: sqlite3.Connection) -> None:
    """Create SQLite tables for the 3-Chain LP Pulse census cache."""
    init_briefing_db(conn)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS lp_pulse_solana_wallets (
            wallet TEXT PRIMARY KEY,
            source TEXT NOT NULL DEFAULT 'helius',
            first_seen INTEGER NOT NULL,
            last_seen INTEGER NOT NULL,
            last_synced INTEGER NOT NULL DEFAULT 0,
            positions_found INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_lpp_sol_w_sync ON lp_pulse_solana_wallets(last_synced);

        CREATE TABLE IF NOT EXISTS lp_pulse_solana_positions (
            position_address TEXT PRIMARY KEY,
            wallet TEXT NOT NULL,
            pool_address TEXT NOT NULL,
            pool_name TEXT NOT NULL DEFAULT '',
            bin_step INTEGER DEFAULT 0,
            base_fee_pct REAL DEFAULT 0,
            pool_created_ts INTEGER DEFAULT 0,
            open_ts INTEGER NOT NULL,
            close_ts INTEGER DEFAULT 0,
            is_closed INTEGER NOT NULL DEFAULT 0,
            sol_sided INTEGER NOT NULL DEFAULT 1,
            setup_type TEXT NOT NULL DEFAULT 'SOL-Only',
            deposit_sol REAL DEFAULT 0,
            deposit_usd REAL DEFAULT 0,
            pnl_sol REAL DEFAULT 0,
            pnl_usd REAL DEFAULT 0,
            pnl_pct REAL DEFAULT 0,
            depth_pct REAL DEFAULT 0,
            min_price REAL DEFAULT 0,
            max_price REAL DEFAULT 0,
            updated_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_lpp_sol_pos_open ON lp_pulse_solana_positions(open_ts);
        CREATE INDEX IF NOT EXISTS idx_lpp_sol_pos_close ON lp_pulse_solana_positions(close_ts);
        CREATE INDEX IF NOT EXISTS idx_lpp_sol_pos_pool ON lp_pulse_solana_positions(pool_address);
        CREATE INDEX IF NOT EXISTS idx_lpp_sol_pos_wallet ON lp_pulse_solana_positions(wallet, pool_address, open_ts);

        CREATE TABLE IF NOT EXISTS lp_pulse_meta (
            k TEXT PRIMARY KEY,
            v TEXT NOT NULL
        );
        """
    )
    conn.commit()


def _meta_get(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT v FROM lp_pulse_meta WHERE k = ?", (key,)).fetchone()
    return str(row[0]) if row else default


def _meta_set(conn: sqlite3.Connection, key: str, val: str) -> None:
    conn.execute(
        "INSERT INTO lp_pulse_meta(k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
        (key, val),
    )


def _http_json(
    url: str,
    *,
    method: str = "GET",
    payload: dict | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 15.0,
) -> Any:
    hdrs = {"User-Agent": DEFAULT_UA, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _read_env_key_only(env_path: Path, key_name: str) -> str:
    """Safely read ONLY one specific public/RPC key from an .env file (never touches private keys)."""
    if not env_path.exists() or not env_path.is_file():
        return ""
    try:
        for raw in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == key_name:
                return v.strip().strip('"').strip("'")
    except OSError:
        return ""
    return ""


def discover_helius_rpc(settings: dict[str, str], cfg: dict) -> dict[str, Any]:
    """Resolve Helius/Solana RPC URL from Settings -> env -> dlmm-flip-terminal/.env (read-only).

    Never reads DLMM_PRIVATE_KEY. Returns dict with url, api_key, source, and masked_label.
    """
    candidates: list[tuple[str, str]] = []
    if settings.get("helius_rpc_url"):
        candidates.append(("settings", settings["helius_rpc_url"].strip()))
    if os.environ.get("HELIUS_RPC_URL"):
        candidates.append(("env:HELIUS_RPC_URL", os.environ["HELIUS_RPC_URL"].strip()))
    if os.environ.get("SOLANA_RPC_URL"):
        candidates.append(("env:SOLANA_RPC_URL", os.environ["SOLANA_RPC_URL"].strip()))
    if os.environ.get("HELIUS_API_KEY"):
        k = os.environ["HELIUS_API_KEY"].strip()
        candidates.append(("env:HELIUS_API_KEY", f"https://mainnet.helius-rpc.com/?api-key={k}"))

    # Auto-detect SOLANA_RPC_URL from local Mac mini dlmm-flip-terminal/.env
    paths = discover_paths(settings)
    dlmm_data = paths.get("dlmm_data_dir")
    env_candidates = []
    if dlmm_data:
        env_candidates.append(Path(dlmm_data).parent / ".env")
    home = Path.home()
    for p in (
        home / "Projects/src/dlmm-flip-terminal/dlmm_terminal/.env",
        home / "dlmm-flip-terminal/dlmm_terminal/.env",
    ):
        if p not in env_candidates:
            env_candidates.append(p)
    for ep in env_candidates:
        val = _read_env_key_only(ep, "SOLANA_RPC_URL")
        if val:
            candidates.append((f"dlmm/.env", val))
            break

    for src, raw_url in candidates:
        if not raw_url:
            continue
        url = raw_url
        if "://" not in url and len(url) >= 20:
            url = f"https://mainnet.helius-rpc.com/?api-key={url}"
        parsed = urllib.parse.urlparse(url)
        qs = urllib.parse.parse_qs(parsed.query)
        api_key = (qs.get("api-key") or qs.get("api_key") or [""])[0]
        is_helius = "helius" in (parsed.netloc or "").lower()
        host_label = parsed.netloc or "rpc"
        masked = f"{'Helius RPC' if is_helius else host_label} ({src})"
        return {
            "configured": True,
            "url": url,
            "api_key": api_key,
            "is_helius": is_helius,
            "source": src,
            "masked_label": masked,
        }

    return {
        "configured": False,
        "url": "",
        "api_key": "",
        "is_helius": False,
        "source": "none",
        "masked_label": "Belum dikonfigurasi (pakai Meteora 0-RPC fallback)",
    }


def _extract_owners_from_gpa(rpc_result: list[dict]) -> list[str]:
    """Decode 32-byte Solana owner pubkeys from Helius getProgramAccounts dataSlice results."""
    owners: list[str] = []
    seen: set[str] = set()
    for item in rpc_result or []:
        acc = item.get("account") or {}
        data = acc.get("data")
        raw_b64 = data[0] if isinstance(data, list) and data else (data if isinstance(data, str) else "")
        if not raw_b64:
            continue
        try:
            raw = base64.b64decode(raw_b64)
            if len(raw) == 32:
                pk = b58encode(raw)
                if pk and pk not in seen:
                    seen.add(pk)
                    owners.append(pk)
        except Exception:
            continue
    return owners


def discover_solana_lps_via_helius(
    rpc_info: dict[str, Any],
    pool_addresses: list[str],
    *,
    program_id: str = METEORA_DLMM_PROGRAM,
    tx_limit: int = 45,
) -> dict[str, Any]:
    """Discover real active public LP wallet addresses on top Meteora DLMM pools using Helius RPC.

    Budget-conscious design:
      - 1x `getProgramAccounts` (memcmp lbPair @ offset 8, dataSlice owner @ offset 40 len 32)
        per pool (~10 CU) -> catches all currently open LP wallets on that pool.
      - Optional 1x Helius Enhanced Transactions `/v0/addresses/{pool}/transactions` per pool
        -> catches recently closed & reopened LP wallets too.
    """
    if not rpc_info.get("configured") or not rpc_info.get("url"):
        return {"wallets": [], "helius_calls": 0, "est_cu": 0, "errors": []}

    rpc_url = rpc_info["url"]
    api_key = rpc_info.get("api_key", "")
    is_helius = bool(rpc_info.get("is_helius"))

    discovered: list[str] = []
    seen: set[str] = set()
    calls = 0
    est_cu = 0
    errors: list[str] = []

    for pool_addr in pool_addresses:
        # 1) getProgramAccounts for open PositionV2 owners (offset 8 = lbPair, offset 40 = owner)
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getProgramAccounts",
            "params": [
                program_id,
                {
                    "encoding": "base64",
                    "dataSlice": {"offset": 40, "length": 32},
                    "filters": [{"memcmp": {"offset": 8, "bytes": pool_addr}}],
                },
            ],
        }
        try:
            res = _http_json(rpc_url, method="POST", payload=payload, timeout=14.0)
            calls += 1
            est_cu += 10
            if isinstance(res, dict) and isinstance(res.get("result"), list):
                for pk in _extract_owners_from_gpa(res["result"]):
                    if pk not in seen:
                        seen.add(pk)
                        discovered.append(pk)
        except Exception as exc:
            errors.append(f"gPA {pool_addr[:6]}: {exc}")

        # 2) Helius Enhanced Transactions for recent ADD/REMOVE liquidity feePayers
        if is_helius and api_key:
            enh_url = (
                f"https://api.helius.xyz/v0/addresses/{pool_addr}/transactions"
                f"?api-key={urllib.parse.quote(api_key)}&limit={min(100, max(10, int(tx_limit)))}"
            )
            try:
                txs = _http_json(enh_url, timeout=12.0)
                calls += 1
                est_cu += 100
                if isinstance(txs, list):
                    for tx in txs:
                        ttype = str(tx.get("type") or "").upper()
                        src = str(tx.get("source") or "").upper()
                        if (
                            "LIQUIDITY" in ttype
                            or "METEORA" in src
                            or "DLMM" in ttype
                            or ttype in ("ADD_LIQUIDITY", "REMOVE_LIQUIDITY", "UNKNOWN")
                        ):
                            fp = str(tx.get("feePayer") or "").strip()
                            if 32 <= len(fp) <= 44 and fp not in seen:
                                seen.add(fp)
                                discovered.append(fp)
            except Exception as exc:
                errors.append(f"enh {pool_addr[:6]}: {exc}")

    return {
        "wallets": discovered,
        "helius_calls": calls,
        "est_cu": est_cu,
        "errors": errors[:5],
    }


def _fetch_top_meteora_pools(base_url: str, limit: int = 12) -> list[dict[str, Any]]:
    """Fetch top active SOL-sided DLMM pools from Meteora Data API (0 Helius RPC)."""
    q = urllib.parse.urlencode(
        {
            "filter_by": f"tvl>=5000 && volume_24h>=50000 && (token_x={SOL_MINT} || token_y={SOL_MINT})",
            "sort_by": "fee_tvl_ratio_24h:desc",
            "page": 1,
            "page_size": max(20, limit * 2),
        }
    )
    data = _http_json(f"{base_url.rstrip('/')}/pools?{q}", timeout=15.0)
    rows = data.get("data", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
    out = []
    for p in rows:
        addr = p.get("address")
        if not addr:
            continue
        pc = p.get("pool_config") or {}
        bs = int(pc.get("bin_step") or 0)
        if bs < 10 or bs > 250:
            continue
        out.append(p)
        if len(out) >= limit:
            break
    return out


def _classify_solana_position(pos: dict, pool_meta: dict) -> dict[str, Any] | None:
    """Parse one Meteora `/positions/{pool}/pnl` row into our unified census schema."""
    addr = str(pos.get("positionAddress") or "").strip()
    if not addr:
        return None
    open_ts = int(pos.get("createdAt") or 0)
    if open_ts <= 0:
        return None
    is_closed = 1 if pos.get("isClosed") else 0
    close_ts = int(pos.get("closedAt") or 0) if is_closed else 0

    tx_mint = str(pool_meta.get("tokenXMint") or "")
    ty_mint = str(pool_meta.get("tokenYMint") or "")
    if tx_mint != SOL_MINT and ty_mint != SOL_MINT:
        return None
    sol_side = "y" if ty_mint == SOL_MINT else "x"

    deps = pos.get("allTimeDeposits") or {}
    dep_x_sol = float(((deps.get("tokenX") or {}).get("amountSol")) or 0.0)
    dep_y_sol = float(((deps.get("tokenY") or {}).get("amountSol")) or 0.0)
    dep_tot = deps.get("total") or {}
    dep_sol = float(dep_tot.get("sol") or (dep_x_sol + dep_y_sol) or 0.0)
    dep_usd = float(dep_tot.get("usd") or 0.0)

    sol_dep = dep_y_sol if sol_side == "y" else dep_x_sol
    tok_dep = dep_x_sol if sol_side == "y" else dep_y_sol
    if sol_dep > 0 and tok_dep <= sol_dep * 0.05:
        setup_type = "SOL-Only"
    elif tok_dep > 0 and sol_dep <= tok_dep * 0.05:
        setup_type = "Token-Only"
    elif sol_dep > 0 and tok_dep > 0:
        setup_type = "2-Sided"
    else:
        setup_type = "Other"

    min_px = float(pos.get("minPrice") or 0.0)
    max_px = float(pos.get("maxPrice") or 0.0)
    depth_pct = 0.0
    if min_px > 0 and max_px > min_px:
        # For SOL-sided DLMM below price, depth below top of range = (1 - min/max)*100
        depth_pct = round(max(0.0, min(99.5, (1.0 - (min_px / max_px)) * 100.0)), 2)

    pnl_sol = float(pos.get("pnlSol") or 0.0)
    pnl_usd = float(pos.get("pnlUsd") or 0.0)
    pnl_pct = float(pos.get("pnlSolPctChange") or pos.get("pnlPctChange") or 0.0)

    tx_sym = str(pool_meta.get("tokenX") or "TOK")
    ty_sym = str(pool_meta.get("tokenY") or "SOL")
    pool_name = f"{tx_sym}-{ty_sym}" if ty_sym == "SOL" else f"{ty_sym}-{tx_sym}"

    return {
        "position_address": addr,
        "pool_address": str(pool_meta.get("poolAddress") or ""),
        "pool_name": pool_name,
        "bin_step": int(float(pool_meta.get("binStep") or 0)),
        "base_fee_pct": float(pool_meta.get("baseFee") or 0.0),
        "open_ts": open_ts,
        "close_ts": close_ts,
        "is_closed": is_closed,
        "sol_sided": 1 if setup_type in ("SOL-Only", "2-Sided") else 0,
        "setup_type": setup_type,
        "deposit_sol": round(dep_sol, 4),
        "deposit_usd": round(dep_usd, 2),
        "pnl_sol": round(pnl_sol, 5),
        "pnl_usd": round(pnl_usd, 2),
        "pnl_pct": round(pnl_pct, 3),
        "depth_pct": depth_pct,
        "min_price": min_px,
        "max_price": max_px,
    }


def _hydrate_wallet_meteora(
    conn: sqlite3.Connection,
    wallet: str,
    base_url: str,
    since_ts: int,
    *,
    max_pools: int = 12,
    pool_created_map: dict[str, int] | None = None,
) -> int:
    """Pull a wallet's recent closed + open DLMM positions via Meteora Data API (0 Helius RPC)."""
    now_i = int(time.time())
    pf = _http_json(
        f"{base_url.rstrip('/')}/portfolio?user={urllib.parse.quote(wallet)}&page=1&page_size={max_pools}",
        timeout=15.0,
    )
    pools = pf.get("pools", []) if isinstance(pf, dict) else []
    saved = 0
    for pm in pools[:max_pools]:
        paddr = str(pm.get("poolAddress") or "").strip()
        if not paddr:
            continue
        tx_mint = str(pm.get("tokenXMint") or "")
        ty_mint = str(pm.get("tokenYMint") or "")
        if tx_mint != SOL_MINT and ty_mint != SOL_MINT:
            continue

        p_created = int((pool_created_map or {}).get(paddr, 0))
        for status in ("closed", "open"):
            try:
                pnl_res = _http_json(
                    f"{base_url.rstrip('/')}/positions/{paddr}/pnl"
                    f"?user={urllib.parse.quote(wallet)}&status={status}&page=1&page_size=50",
                    timeout=15.0,
                )
            except Exception:
                continue
            for raw_pos in (pnl_res.get("positions") or []):
                row = _classify_solana_position(raw_pos, pm)
                if not row:
                    continue
                if row["open_ts"] < since_ts and (not row["close_ts"] or row["close_ts"] < since_ts):
                    continue
                conn.execute(
                    """
                    INSERT INTO lp_pulse_solana_positions(
                        position_address, wallet, pool_address, pool_name, bin_step, base_fee_pct,
                        pool_created_ts, open_ts, close_ts, is_closed, sol_sided, setup_type,
                        deposit_sol, deposit_usd, pnl_sol, pnl_usd, pnl_pct, depth_pct,
                        min_price, max_price, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(position_address) DO UPDATE SET
                        close_ts=excluded.close_ts,
                        is_closed=excluded.is_closed,
                        pnl_sol=excluded.pnl_sol,
                        pnl_usd=excluded.pnl_usd,
                        pnl_pct=excluded.pnl_pct,
                        pool_created_ts=CASE WHEN excluded.pool_created_ts > 0 THEN excluded.pool_created_ts ELSE lp_pulse_solana_positions.pool_created_ts END,
                        updated_at=excluded.updated_at
                    """,
                    (
                        row["position_address"],
                        wallet,
                        row["pool_address"],
                        row["pool_name"],
                        row["bin_step"],
                        row["base_fee_pct"],
                        p_created,
                        row["open_ts"],
                        row["close_ts"],
                        row["is_closed"],
                        row["sol_sided"],
                        row["setup_type"],
                        row["deposit_sol"],
                        row["deposit_usd"],
                        row["pnl_sol"],
                        row["pnl_usd"],
                        row["pnl_pct"],
                        row["depth_pct"],
                        row["min_price"],
                        row["max_price"],
                        now_i,
                    ),
                )
                saved += 1
    conn.execute(
        """
        INSERT INTO lp_pulse_solana_wallets(wallet, source, first_seen, last_seen, last_synced, positions_found)
        VALUES (?, 'meteora', ?, ?, ?, ?)
        ON CONFLICT(wallet) DO UPDATE SET
            last_seen=excluded.last_seen,
            last_synced=excluded.last_synced,
            positions_found=excluded.positions_found
        """,
        (wallet, now_i, now_i, now_i, saved),
    )
    conn.commit()
    return saved


def _ingest_dune_census(conn: sqlite3.Connection, settings: dict[str, str]) -> dict[str, Any]:
    """Optional Dune Analytics API hook if user configures dune_api_key + dune_query_id."""
    api_key = (settings.get("dune_api_key") or os.environ.get("DUNE_API_KEY") or "").strip()
    query_id = (settings.get("dune_query_id") or os.environ.get("DUNE_QUERY_ID") or "").strip()
    if not api_key or not query_id or not query_id.isdigit():
        return {"used": False, "rows": 0}
    url = f"https://api.dune.com/api/v1/query/{query_id}/results?limit=5000"
    try:
        res = _http_json(url, headers={"X-Dune-API-Key": api_key}, timeout=20.0)
        rows = ((res.get("result") or {}).get("rows")) or []
        now_i = int(time.time())
        ingested = 0
        for r in rows:
            pos_id = str(r.get("position_address") or r.get("pos_id") or "").strip()
            wallet = str(r.get("wallet") or r.get("owner") or "").strip()
            pool_addr = str(r.get("pool_address") or r.get("pool") or "").strip()
            open_ts = int(r.get("open_ts") or 0)
            if not pos_id or not wallet or not pool_addr or open_ts <= 0:
                continue
            close_ts = int(r.get("close_ts") or 0)
            conn.execute(
                """
                INSERT INTO lp_pulse_solana_positions(
                    position_address, wallet, pool_address, pool_name, bin_step, base_fee_pct,
                    pool_created_ts, open_ts, close_ts, is_closed, sol_sided, setup_type,
                    deposit_sol, deposit_usd, pnl_sol, pnl_usd, pnl_pct, depth_pct,
                    min_price, max_price, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(position_address) DO UPDATE SET
                    close_ts=excluded.close_ts, is_closed=excluded.is_closed,
                    pnl_sol=excluded.pnl_sol, pnl_usd=excluded.pnl_usd,
                    pnl_pct=excluded.pnl_pct, updated_at=excluded.updated_at
                """,
                (
                    pos_id,
                    wallet,
                    pool_addr,
                    str(r.get("pool_name") or pool_addr[:8]),
                    int(r.get("bin_step") or 0),
                    float(r.get("base_fee_pct") or 0.0),
                    int(r.get("pool_created_ts") or 0),
                    open_ts,
                    close_ts,
                    1 if close_ts > 0 else 0,
                    int(r.get("sol_sided") if r.get("sol_sided") is not None else 1),
                    str(r.get("setup_type") or "SOL-Only"),
                    float(r.get("deposit_sol") or 0.0),
                    float(r.get("deposit_usd") or 0.0),
                    float(r.get("pnl_sol") or 0.0),
                    float(r.get("pnl_usd") or 0.0),
                    float(r.get("pnl_pct") or 0.0),
                    float(r.get("depth_pct") or 0.0),
                    float(r.get("min_price") or 0.0),
                    float(r.get("max_price") or 0.0),
                    now_i,
                ),
            )
            ingested += 1
        conn.commit()
        return {"used": True, "rows": ingested}
    except Exception as exc:
        return {"used": True, "rows": 0, "error": str(exc)}


def sync_solana_census(
    conn: sqlite3.Connection,
    settings: dict[str, str],
    cfg: dict,
    *,
    force: bool = False,
) -> dict[str, Any]:
    """Incremental Solana LP Census sync (Helius RPC discovery + Meteora Data API PnL + optional Dune)."""
    init_lp_pulse_db(conn)
    lcfg = cfg.get("lp_pulse", {})
    ttl = int(lcfg.get("sync_ttl_sec", 21600))
    now_i = int(time.time())
    last_sync = int(_meta_get(conn, "solana_last_sync", "0") or 0)

    if not force and (now_i - last_sync) < ttl:
        prev = _meta_get(conn, "solana_last_sync_summary", "{}")
        try:
            summary = json.loads(prev)
        except Exception:
            summary = {}
        summary["cached"] = True
        return summary

    base_url = str(lcfg.get("meteora_datapi_base", METEORA_DATAPI_DEFAULT))
    max_pools = int(lcfg.get("helius_max_pools_per_sync", 12))
    max_wallets = int(lcfg.get("helius_max_wallets_per_sync", 55))
    tx_limit = int(lcfg.get("helius_tx_limit_per_pool", 45))
    lookback_days = int(lcfg.get("solana_lookback_days", 10))
    since_ts = now_i - lookback_days * 86400

    # 1. Optional Dune hook
    dune_res = _ingest_dune_census(conn, settings)

    # 2. Fetch top active SOL pools (0 Helius RPC)
    top_pools: list[dict] = []
    pool_created_map: dict[str, int] = {}
    try:
        top_pools = _fetch_top_meteora_pools(base_url, limit=max_pools)
        for p in top_pools:
            paddr = str(p.get("address") or "")
            ca = p.get("created_at")
            if paddr and isinstance(ca, (int, float)) and ca > 1_000_000_000:
                pool_created_map[paddr] = int(ca / 1000 if ca > 10_000_000_000 else ca)
    except Exception:
        pass

    # 3. Helius RPC public LP wallet discovery (Opsi B!)
    rpc_info = discover_helius_rpc(settings, cfg)
    helius_res = {"wallets": [], "helius_calls": 0, "est_cu": 0, "errors": []}
    if rpc_info["configured"] and top_pools:
        helius_res = discover_solana_lps_via_helius(
            rpc_info,
            [str(p["address"]) for p in top_pools if p.get("address")],
            program_id=str(lcfg.get("meteora_program_id", METEORA_DLMM_PROGRAM)),
            tx_limit=tx_limit,
        )
        for w in helius_res["wallets"]:
            conn.execute(
                """
                INSERT INTO lp_pulse_solana_wallets(wallet, source, first_seen, last_seen, last_synced)
                VALUES (?, 'helius', ?, ?, 0)
                ON CONFLICT(wallet) DO UPDATE SET last_seen=excluded.last_seen
                """,
                (w, now_i, now_i),
            )
        conn.commit()

    # 4. Always seed user's DLMM wallet + benchmark wallet + custom fleet watchlist
    seed_wallets: list[str] = []
    if settings.get("dlmm_wallet"):
        seed_wallets.append(settings["dlmm_wallet"].strip())
    bench = str(lcfg.get("benchmark_wallet", DEFAULT_BENCHMARK_WALLET)).strip()
    if bench:
        seed_wallets.append(bench)
    raw_fleet = settings.get("solana_fleet_wallets", "")
    for item in raw_fleet.replace("\n", ",").split(","):
        w = item.strip()
        if 32 <= len(w) <= 44:
            seed_wallets.append(w)

    for w in seed_wallets:
        conn.execute(
            """
            INSERT INTO lp_pulse_solana_wallets(wallet, source, first_seen, last_seen, last_synced)
            VALUES (?, 'seed', ?, ?, 0)
            ON CONFLICT(wallet) DO UPDATE SET last_seen=excluded.last_seen
            """,
            (w, now_i, now_i),
        )
    conn.commit()

    # 5. Pick rotating batch of wallets to hydrate via Meteora Data API (0 Helius RPC)
    batch_rows = conn.execute(
        """
        SELECT wallet FROM lp_pulse_solana_wallets
        ORDER BY
            CASE WHEN source = 'seed' THEN 0 ELSE 1 END,
            last_synced ASC,
            last_seen DESC
        LIMIT ?
        """,
        (max_wallets,),
    ).fetchall()
    wallets_to_sync = [r[0] for r in batch_rows]

    hydrated_wallets = 0
    saved_positions = 0
    for w in wallets_to_sync:
        try:
            cnt = _hydrate_wallet_meteora(
                conn,
                w,
                base_url,
                since_ts,
                max_pools=8 if len(wallets_to_sync) > 10 else 15,
                pool_created_map=pool_created_map,
            )
            hydrated_wallets += 1
            saved_positions += cnt
        except Exception:
            continue

    total_wallets = conn.execute("SELECT COUNT(*) FROM lp_pulse_solana_wallets").fetchone()[0]
    total_pos = conn.execute("SELECT COUNT(*) FROM lp_pulse_solana_positions").fetchone()[0]
    summary = {
        "cached": False,
        "synced_at": now_i,
        "rpc_configured": rpc_info["configured"],
        "rpc_label": rpc_info["masked_label"],
        "helius_calls": helius_res["helius_calls"],
        "helius_est_cu": helius_res["est_cu"],
        "helius_discovered": len(helius_res["wallets"]),
        "dune_used": dune_res.get("used", False),
        "dune_rows": dune_res.get("rows", 0),
        "hydrated_wallets": hydrated_wallets,
        "saved_positions": saved_positions,
        "total_census_wallets": total_wallets,
        "total_census_positions": total_pos,
    }
    _meta_set(conn, "solana_last_sync", str(now_i))
    _meta_set(conn, "solana_last_sync_summary", json.dumps(summary))
    conn.commit()
    return summary


# ---------------------------------------------------------------------------
# Unified Liquid-Fleet-Grade Census Aggregator (EVM + Solana)
# ---------------------------------------------------------------------------


def _fmt_duration(sec: float | None) -> str:
    if sec is None or sec <= 0:
        return "–"
    if sec < 60:
        return f"{int(round(sec))} sec"
    mins = sec / 60.0
    if mins < 120:
        return f"{int(round(mins))} min"
    hrs = mins / 60.0
    if hrs < 48:
        return f"{hrs:.1f} h"
    return f"{hrs / 24.0:.1f} d"


def _fmt_count(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1_000:.1f}K"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def _fmt_vol(val: float, unit: str) -> str:
    if unit == "SOL":
        if val >= 1000:
            return f"{val / 1000.0:.1f}K SOL"
        return f"{val:.1f} SOL"
    if val >= 1_000_000:
        return f"${val / 1_000_000:.1f}M"
    if val >= 1_000:
        return f"${val / 1_000:.1f}K"
    return f"${val:.0f}"


def _median_safe(vals: list[float]) -> float | None:
    clean = [v for v in vals if v is not None and not math.isnan(v) and not math.isinf(v)]
    if not clean:
        return None
    return float(statistics.median(clean))


def _reopened_within_2m_pct(positions: list[dict[str, Any]], start_ts: int, end_ts: int) -> float | None:
    """Share of closed positions in [start_ts, end_ts] whose owner reopened same pool within 120s."""
    by_key: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for p in positions:
        by_key.setdefault((p["wallet"], p["pool_address"]), []).append(p)

    closed_in_win = 0
    reopened = 0
    for grp in by_key.values():
        grp.sort(key=lambda x: x["open_ts"])
        opens = [x["open_ts"] for x in grp]
        for idx, p in enumerate(grp):
            cts = p.get("close_ts") or 0
            if not (start_ts <= cts <= end_ts):
                continue
            closed_in_win += 1
            # Check if any subsequent position opened within [-5s, +120s] of close_ts
            for o in opens[idx + 1 :]:
                if o - cts > 120:
                    break
                if -5 <= (o - cts) <= 120:
                    reopened += 1
                    break
    if closed_in_win == 0:
        return None
    return round((reopened / closed_in_win) * 100.0, 1)


def _aggregate_census(
    positions: list[dict[str, Any]],
    *,
    chain_key: str,
    chain_name: str,
    subtitle_unit: str,
    size_unit: str,
    range_title: str,
    range_noun: str,
    window_hours: int,
    now_ts: int,
    tz_offset_hours: int = 7,
    fault_lp_url: str = "http://localhost:8505",
    min_human_hold_sec: int = 10,
    source_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute all 3 Liquid Fleet LP Pulse panels from a unified list of normalized positions."""
    win_s = window_hours * 3600
    cur_start = now_ts - win_s
    prev_start = now_ts - 2 * win_s

    # Filter out obvious atomic arb/jito spam (< min_human_hold_sec)
    human = [
        p
        for p in positions
        if not p["is_closed"] or (p["close_ts"] - p["open_ts"]) >= min_human_hold_sec
    ]

    opened_cur = [p for p in human if cur_start <= p["open_ts"] <= now_ts]
    opened_prev = [p for p in human if prev_start <= p["open_ts"] < cur_start]
    closed_cur = [p for p in human if p["is_closed"] and cur_start <= p["close_ts"] <= now_ts]
    closed_prev = [p for p in human if p["is_closed"] and prev_start <= p["close_ts"] < cur_start]

    # Active LPs in current & prev window
    active_lps_cur = len({p["wallet"] for p in opened_cur} | {p["wallet"] for p in closed_cur})
    active_lps_prev = len({p["wallet"] for p in opened_prev} | {p["wallet"] for p in closed_prev})

    opened_n = len(opened_cur)
    opened_prev_n = len(opened_prev)
    opened_delta_pct = (
        round(((opened_n - opened_prev_n) / opened_prev_n) * 100.0, 1) if opened_prev_n > 0 else None
    )

    # Closed green & median gain
    priced_cur = [p for p in closed_cur if p.get("valued", True)]
    priced_prev = [p for p in closed_prev if p.get("valued", True)]
    green_cur = (
        round(sum(1 for p in priced_cur if p["pnl_pct"] > 0) / len(priced_cur) * 100.0, 1)
        if priced_cur
        else None
    )
    green_prev = (
        round(sum(1 for p in priced_prev if p["pnl_pct"] > 0) / len(priced_prev) * 100.0, 1)
        if priced_prev
        else None
    )
    med_gain_cur = _median_safe([p["pnl_pct"] for p in priced_cur])
    med_gain_prev = _median_safe([p["pnl_pct"] for p in priced_prev])

    med_hold_cur = _median_safe([p["close_ts"] - p["open_ts"] for p in closed_cur if p["close_ts"] > p["open_ts"]])
    med_hold_prev = _median_safe([p["close_ts"] - p["open_ts"] for p in closed_prev if p["close_ts"] > p["open_ts"]])

    reopen_cur = _reopened_within_2m_pct(human, cur_start, now_ts)
    reopen_prev = _reopened_within_2m_pct(human, prev_start, cur_start)

    # HOW THEY SET UP
    setup_counts: dict[str, int] = {}
    setup_base = opened_cur or human
    for p in setup_base:
        st = p.get("setup_type") or "Other"
        setup_counts[st] = setup_counts.get(st, 0) + 1
    tot_setup = max(1, sum(setup_counts.values()))
    palette = ["#4F8BFF", "#22C58B", "#F0B956", "#64748B", "#A78BFA"]
    setup_segments = []
    for idx, (label, cnt) in enumerate(sorted(setup_counts.items(), key=lambda kv: -kv[1])[:4]):
        setup_segments.append(
            {
                "label": label,
                "pct": round(cnt / tot_setup * 100.0, 1),
                "color": palette[idx % len(palette)],
            }
        )

    med_size_val = _median_safe([p["size_val"] for p in setup_base if (p.get("size_val") or 0) > 0])
    med_range_val = _median_safe([p["range_pct"] for p in setup_base if (p.get("range_pct") or 0) > 0])

    # HOLD TIME PAYS (5 exact Liquid Fleet buckets)
    hold_defs = [
        ("< 30 min", 0, 1800),
        ("30 min to 2 h", 1800, 7200),
        ("2 to 12 h", 7200, 43200),
        ("12 to 24 h", 43200, 86400),
        ("over 1 day", 86400, 10**12),
    ]
    hold_pool = priced_cur if len(priced_cur) >= 5 else [p for p in human if p["is_closed"] and p.get("valued", True)]
    hold_total = max(1, len(hold_pool))
    hold_buckets = []
    for lbl, lo, hi in hold_defs:
        grp = [p for p in hold_pool if lo <= (p["close_ts"] - p["open_ts"]) < hi]
        g_pct = round(sum(1 for p in grp if p["pnl_pct"] > 0) / len(grp) * 100.0, 1) if grp else None
        m_pct = _median_safe([p["pnl_pct"] for p in grp])
        hold_buckets.append(
            {
                "label": lbl,
                "count": len(grp),
                "share_pct": round(len(grp) / hold_total * 100.0, 1),
                "green_pct": g_pct,
                "median_gain_pct": round(m_pct, 2) if m_pct is not None else None,
            }
        )

    # RANGE DEPTH / WIDTH PAYS (5 exact Liquid Fleet buckets)
    range_defs = [
        ("under 20%", 0.0, 20.0),
        ("20 to 45%", 20.0, 45.0),
        ("45 to 55%", 45.0, 55.0),
        ("55 to 80%", 55.0, 80.0),
        ("80% or more", 80.0, 10**9),
    ]
    cur_r_base = [p for p in opened_cur if (p.get("range_pct") or 0) > 0]
    prev_r_base = [p for p in opened_prev if (p.get("range_pct") or 0) > 0]
    closed_r_base = [p for p in hold_pool if (p.get("range_pct") or 0) > 0]
    cur_r_tot = max(1, len(cur_r_base))
    prev_r_tot = max(1, len(prev_r_base))

    range_buckets = []
    for lbl, lo, hi in range_defs:
        o_cur = [p for p in cur_r_base if lo <= p["range_pct"] < hi]
        o_prev = [p for p in prev_r_base if lo <= p["range_pct"] < hi]
        c_grp = [p for p in closed_r_base if lo <= p["range_pct"] < hi]
        opens_pct = round(len(o_cur) / cur_r_tot * 100.0, 1) if cur_r_base else 0.0
        prev_opens_pct = round(len(o_prev) / prev_r_tot * 100.0, 1) if prev_r_base else opens_pct
        delta_pts = round(opens_pct - prev_opens_pct, 1) if prev_r_base else 0.0
        g_pct = round(sum(1 for p in c_grp if p["pnl_pct"] > 0) / len(c_grp) * 100.0, 1) if c_grp else None
        m_pct = _median_safe([p["pnl_pct"] for p in c_grp])
        range_buckets.append(
            {
                "label": lbl,
                "count": len(o_cur),
                "closed_count": len(c_grp),
                "opens_pct": opens_pct,
                "prev_opens_pct": prev_opens_pct,
                "delta_pts": delta_pts,
                "green_pct": g_pct,
                "median_gain_pct": round(m_pct, 2) if m_pct is not None else None,
            }
        )

    # Golden headline insight (Liquid Fleet bottom-center callout)
    valid_r = [b for b in range_buckets if b["green_pct"] is not None and b["closed_count"] >= 2]
    valid_h = [b for b in hold_buckets if b["green_pct"] is not None and b["count"] >= 2]
    gold_insight = "Belum cukup posisi closed untuk membandingkan efektivitas range & durasi hold."
    if len(valid_r) >= 2:
        best_r = max(valid_r, key=lambda b: (b["green_pct"], b["median_gain_pct"] or 0))
        worst_r = min(valid_r, key=lambda b: (b["green_pct"], b["median_gain_pct"] or 0))
        if best_r["label"] != worst_r["label"]:
            gold_insight = (
                f"Range {best_r['label']} {range_noun} closed green {best_r['green_pct']:.0f}% "
                f"(median {best_r['median_gain_pct']:+.2f}%), sementara {worst_r['label']} hanya {worst_r['green_pct']:.0f}%."
            )
    elif len(valid_h) >= 2:
        best_h = max(valid_h, key=lambda b: (b["green_pct"], b["median_gain_pct"] or 0))
        worst_h = min(valid_h, key=lambda b: (b["green_pct"], b["median_gain_pct"] or 0))
        gold_insight = (
            f"Durasi hold {best_h['label']} closed green {best_h['green_pct']:.0f}% "
            f"(median {best_h['median_gain_pct']:+.2f}%), sedangkan {worst_h['label']} hanya {worst_h['green_pct']:.0f}%."
        )

    # MOST OPENED POOLS (Top 5 ranked by unique LPs who opened in current window)
    pool_agg: dict[str, dict[str, Any]] = {}
    pool_src = opened_cur if opened_cur else human
    for p in pool_src:
        pa = p["pool_address"]
        rec = pool_agg.get(pa)
        if not rec:
            rec = {
                "address": pa,
                "name": p["pool_name"],
                "lps": set(),
                "opens": 0,
                "vol": 0.0,
                "badge_1": p.get("badge_1", ""),
                "badge_2": p.get("badge_2", ""),
                "pool_created_ts": p.get("pool_created_ts") or p["open_ts"],
                "base_ca": p.get("base_ca", ""),
            }
            pool_agg[pa] = rec
        rec["lps"].add(p["wallet"])
        rec["opens"] += 1
        rec["vol"] += float(p.get("size_val") or 0.0)
        if p.get("pool_created_ts") and p["pool_created_ts"] < rec["pool_created_ts"]:
            rec["pool_created_ts"] = p["pool_created_ts"]

    ranked_pools = sorted(
        pool_agg.values(),
        key=lambda r: (-len(r["lps"]), -r["opens"], -r["vol"]),
    )[:5]
    max_lps = max([len(r["lps"]) for r in ranked_pools], default=1)
    max_opens = max([r["opens"] for r in ranked_pools], default=1)
    most_opened_pools = []
    for r in ranked_pools:
        age_days = max(0.1, (now_ts - (r["pool_created_ts"] or now_ts)) / 86400.0)
        lp_cnt = len(r["lps"])
        bar_pct = (
            round((lp_cnt / max(1, max_lps)) * 100.0, 1)
            if max_lps > 1
            else round((r["opens"] / max(1, max_opens)) * 100.0, 1)
        )
        if chain_key == "solana":
            open_url = f"https://app.meteora.ag/dlmm/{r['address']}"
            audit_url = f"https://dexscreener.com/solana/{r['address']}"
        else:
            gt_net = "robinhood" if chain_key == "rh" else "elysium"
            open_url = f"https://www.geckoterminal.com/{gt_net}/pools/{r['address']}"
            ca = r["base_ca"] or r["address"]
            audit_url = f"{fault_lp_url.rstrip('/')}/?ca={ca}&chain={chain_key}"
        most_opened_pools.append(
            {
                "name": r["name"],
                "address": r["address"],
                "lp_count": lp_cnt,
                "open_count": r["opens"],
                "vol_label": _fmt_vol(r["vol"], size_unit),
                "badge_1": r["badge_1"],
                "badge_2": r["badge_2"],
                "age_label": f"{age_days:.1f} d old",
                "bar_pct": bar_pct,
                "open_url": open_url,
                "audit_url": audit_url,
            }
        )

    # POSITIONS OPENED · LAST 5 DAYS
    tz = timezone(timedelta(hours=tz_offset_hours))
    now_dt = datetime.fromtimestamp(now_ts, tz=tz)
    today_start = now_dt.replace(hour=0, minute=0, second=0, microsecond=0)
    last_5_days = []
    day_counts: list[tuple[str, int, bool]] = []
    for offset in range(4, -1, -1):
        d0 = today_start - timedelta(days=offset)
        d1 = d0 + timedelta(days=1)
        ts0, ts1 = int(d0.timestamp()), int(d1.timestamp())
        cnt = sum(1 for p in human if ts0 <= p["open_ts"] < ts1)
        day_counts.append((d0.strftime("%d %b"), cnt, offset == 0))
    max_day = max([c for _, c, _ in day_counts], default=1)
    for lbl, cnt, is_today in day_counts:
        last_5_days.append(
            {
                "label": lbl,
                "count": cnt,
                "count_label": _fmt_count(cnt),
                "bar_pct": round(max(6.0, (cnt / max(1, max_day)) * 100.0), 1) if cnt > 0 else 4.0,
                "is_today": is_today,
            }
        )

    # Actionable Indonesian execution notes
    brief_notes: list[str] = []
    if valid_h:
        bh = max(valid_h, key=lambda b: (b["median_gain_pct"] or -999, b["green_pct"] or 0))
        brief_notes.append(
            f"Sweet spot hold {chain_name}: {bh['label']} ({bh['green_pct']:.0f}% green, median {bh['median_gain_pct']:+.2f}%)."
        )
    if valid_r:
        br = max(valid_r, key=lambda b: (b["green_pct"] or 0, b["median_gain_pct"] or -999))
        brief_notes.append(
            f"Zona range paling aman: {br['label']} ({br['green_pct']:.0f}% closed green) — hindari over-tight range saat volatilitas tinggi."
        )
    if most_opened_pools:
        top1 = most_opened_pools[0]
        brief_notes.append(
            f"Pool paling ramai diserbu LP: {top1['name']} ({top1['lp_count']} LP · {top1['vol_label']} · {top1['age_label']})."
        )
    if not brief_notes:
        brief_notes.append(f"Belum ada histori posisi lokal untuk {chain_name} pada jendela {window_hours} jam.")

    dt_end = datetime.fromtimestamp(now_ts, tz=tz)
    dt_start = datetime.fromtimestamp(cur_start, tz=tz)
    window_span = f"{dt_start.strftime('%b %-d %H:%M')} → {dt_end.strftime('%b %-d %H:%M')} WIB"

    return {
        "chain_key": chain_key,
        "chain_name": chain_name,
        "available": len(human) > 0,
        "window_hours": window_hours,
        "date_badge": dt_end.strftime("%b %-d"),
        "window_span": window_span,
        "subtitle": f"What {active_lps_cur:,} {subtitle_unit} did in {window_hours} hours",
        "range_title": range_title,
        "activity": {
            "positions_opened": opened_n,
            "positions_opened_label": _fmt_count(opened_n),
            "opened_prev": opened_prev_n,
            "opened_delta_pct": opened_delta_pct,
            "active_lps": active_lps_cur,
            "active_lps_prev": active_lps_prev,
            "closed": len(closed_cur),
            "closed_label": _fmt_count(len(closed_cur)),
            "closed_prev": len(closed_prev),
            "closed_prev_label": _fmt_count(len(closed_prev)),
            "closed_green_pct": green_cur,
            "closed_green_prev": green_prev,
            "median_gain_pct": round(med_gain_cur, 2) if med_gain_cur is not None else None,
            "median_gain_prev": round(med_gain_prev, 2) if med_gain_prev is not None else None,
            "median_hold_label": _fmt_duration(med_hold_cur),
            "median_hold_prev_label": _fmt_duration(med_hold_prev),
            "reopened_2m_pct": reopen_cur,
            "reopened_2m_prev_pct": reopen_prev,
        },
        "setup": {
            "segments": setup_segments,
            "median_size_label": (
                f"{med_size_val:.2f} SOL median size"
                if (size_unit == "SOL" and med_size_val is not None)
                else (
                    f"{_fmt_vol(med_size_val, 'USD')} median size"
                    if med_size_val is not None
                    else "–"
                )
            ),
            "median_range_label": (
                f"-{med_range_val:.0f}% median depth"
                if (chain_key == "solana" and med_range_val is not None)
                else (
                    f"{med_range_val:.0f}% median width"
                    if med_range_val is not None
                    else "–"
                )
            ),
        },
        "hold_time_pays": hold_buckets,
        "range_pays": range_buckets,
        "gold_insight": gold_insight,
        "most_opened_pools": most_opened_pools,
        "last_5_days": last_5_days,
        "indonesian_brief": brief_notes,
        "source_meta": source_meta or {},
    }


def _tick_width_pct(tl: int | None, tu: int | None) -> float:
    """Convert Uniswap v3/v4 tick bounds into percentage range width."""
    if tl is None or tu is None:
        return 0.0
    diff = abs(int(tu) - int(tl))
    if diff <= 0:
        return 0.0
    if diff >= 120_000:
        return 999.0  # Full-range / very wide
    try:
        return round((math.pow(1.0001, diff) - 1.0) * 100.0, 2)
    except OverflowError:
        return 999.0


def compute_evm_lp_pulse(
    wallets_db_path: Path | None,
    chain_key: str,
    *,
    window_hours: int = 24,
    now_ts: int | None = None,
    tz_offset_hours: int = 7,
    fault_lp_url: str = "http://localhost:8505",
    min_human_hold_sec: int = 10,
) -> dict[str, Any]:
    """Read-only SQLite census directly from local Mac mini `wallets.db` (RH Chain or Elysium)."""
    now_i = int(now_ts or time.time())
    chain_name = "Elysium" if chain_key == "elysium" else "Robinhood Chain"
    subtitle_unit = "Elysium LPs" if chain_key == "elysium" else "Robinhood Chain LPs"

    if not wallets_db_path or not wallets_db_path.exists():
        return _aggregate_census(
            [],
            chain_key=chain_key,
            chain_name=chain_name,
            subtitle_unit=subtitle_unit,
            size_unit="USD",
            range_title="RANGE WIDTH (TICK SPAN)",
            range_noun="tick width",
            window_hours=window_hours,
            now_ts=now_i,
            tz_offset_hours=tz_offset_hours,
            fault_lp_url=fault_lp_url,
            source_meta={
                "mode": "LOCAL_WALLETS_DB",
                "connected": False,
                "note": f"wallets.db {chain_name} belum ditemukan di mesin ini — otomatis terhubung di Mac mini (0 RPC).",
            },
        )

    uri = f"file:{wallets_db_path}?mode=ro"
    con = sqlite3.connect(uri, uri=True, timeout=5.0)
    con.row_factory = sqlite3.Row
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(positions)").fetchall()}
        has_launch = "launch" in cols
        has_venue = "venue" in cols

        # Pool & token lookup maps
        tok_sym: dict[str, str] = {}
        try:
            for tr in con.execute("SELECT addr, symbol FROM tokens").fetchall():
                if tr["addr"] and tr["symbol"]:
                    tok_sym[str(tr["addr"]).lower()] = str(tr["symbol"])
        except sqlite3.Error:
            pass

        pool_info: dict[str, dict[str, Any]] = {}
        try:
            pcols = {r[1] for r in con.execute("PRAGMA table_info(pools)").fetchall()}
            sel_v = "venue" if "venue" in pcols else "'v4' AS venue"
            for pr in con.execute(f"SELECT id, c0, c1, fee, {sel_v} FROM pools").fetchall():
                pid = str(pr["id"])
                s0 = tok_sym.get(str(pr["c0"] or "").lower(), str(pr["c0"] or "")[:6])
                s1 = tok_sym.get(str(pr["c1"] or "").lower(), str(pr["c1"] or "")[:6])
                fee_raw = float(pr["fee"] or 0.0)
                fee_pct = fee_raw / 10000.0 if fee_raw > 10 else fee_raw
                pool_info[pid] = {
                    "name": f"{s0}/{s1}",
                    "fee_pct": round(fee_pct, 3),
                    "venue": str(pr["venue"] or "v4"),
                    "base_ca": str(pr["c0"] or ""),
                }
        except sqlite3.Error:
            pass

        # Earliest open_ts per pool for pool age
        pool_age_map: dict[str, int] = {}
        try:
            for ar in con.execute("SELECT pool, MIN(open_ts) AS first_ts FROM positions GROUP BY pool").fetchall():
                if ar["pool"] and ar["first_ts"]:
                    pool_age_map[str(ar["pool"])] = int(ar["first_ts"])
        except sqlite3.Error:
            pass

        lookback_s = max(window_hours * 2, 168) * 3600 + 86400
        cutoff = now_i - lookback_s
        where_launch = "AND COALESCE(launch, 0) = 0" if has_launch else ""
        sel_venue = "COALESCE(venue, 'v4') AS venue" if has_venue else "'v4' AS venue"

        rows = con.execute(
            f"""
            SELECT owner, pool, tl, tu, open_ts, close_ts, valued,
                   dep_usd, pnl_usd, cost_usd, eth_pair, single, {sel_venue}
            FROM positions
            WHERE (open_ts >= ? OR close_ts >= ?) {where_launch}
            """,
            (cutoff, cutoff),
        ).fetchall()

        positions: list[dict[str, Any]] = []
        for r in rows:
            ots = int(r["open_ts"] or 0)
            if ots <= 0:
                continue
            cts = int(r["close_ts"] or 0)
            is_closed = cts > 0
            cost = float(r["cost_usd"] or r["dep_usd"] or 0.0)
            pnl = float(r["pnl_usd"] or 0.0)
            pnl_pct = (pnl / cost * 100.0) if (cost > 0 and r["valued"]) else 0.0
            single = int(r["single"] or 0)
            eth_pair = int(r["eth_pair"] or 0)
            pair_lbl = ("HYPE" if chain_key == "elysium" else "ETH") if eth_pair else ("USDC" if chain_key == "elysium" else "USDG")
            setup_type = f"1-Sided {pair_lbl}" if single else f"2-Sided {pair_lbl}"

            pid = str(r["pool"] or "")
            pm = pool_info.get(pid) or {}
            venue_str = str(pm.get("venue") or r["venue"] or "v4")
            venue_badge = "Uni v4" if "v4" in venue_str.lower() else ("Uni v3" if "v3" in venue_str.lower() else venue_str[:8])
            fee_pct = pm.get("fee_pct", 0.0)

            positions.append(
                {
                    "wallet": str(r["owner"] or "").lower(),
                    "pool_address": pid,
                    "pool_name": pm.get("name") or pid[:10],
                    "base_ca": pm.get("base_ca") or pid,
                    "open_ts": ots,
                    "close_ts": cts,
                    "is_closed": is_closed,
                    "valued": bool(r["valued"]),
                    "pnl_pct": round(pnl_pct, 3),
                    "size_val": float(r["dep_usd"] or cost or 0.0),
                    "range_pct": _tick_width_pct(r["tl"], r["tu"]),
                    "setup_type": setup_type,
                    "badge_1": venue_badge,
                    "badge_2": f"{fee_pct:g}% fee" if fee_pct > 0 else "dynamic fee",
                    "pool_created_ts": pool_age_map.get(pid, ots),
                }
            )
    finally:
        con.close()

    return _aggregate_census(
        positions,
        chain_key=chain_key,
        chain_name=chain_name,
        subtitle_unit=subtitle_unit,
        size_unit="USD",
        range_title="RANGE WIDTH (TICK SPAN)",
        range_noun="tick width",
        window_hours=window_hours,
        now_ts=now_i,
        tz_offset_hours=tz_offset_hours,
        fault_lp_url=fault_lp_url,
        min_human_hold_sec=min_human_hold_sec,
        source_meta={
            "mode": "LOCAL_WALLETS_DB",
            "connected": True,
            "db_path": str(wallets_db_path),
            "rows_scanned": len(positions),
            "note": f"Full on-chain census dari {wallets_db_path.name} (0 RPC tambahan).",
        },
    )


def compute_solana_lp_pulse(
    conn: sqlite3.Connection,
    *,
    window_hours: int = 24,
    now_ts: int | None = None,
    tz_offset_hours: int = 7,
    min_human_hold_sec: int = 10,
    sync_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute Liquid Fleet style LP Pulse from cached Solana Meteora DLMM census table."""
    init_lp_pulse_db(conn)
    now_i = int(now_ts or time.time())
    lookback_s = max(window_hours * 2, 168) * 3600 + 86400
    cutoff = now_i - lookback_s

    rows = conn.execute(
        """
        SELECT position_address, wallet, pool_address, pool_name, bin_step, base_fee_pct,
               pool_created_ts, open_ts, close_ts, is_closed, sol_sided, setup_type,
               deposit_sol, pnl_pct, depth_pct
        FROM lp_pulse_solana_positions
        WHERE (open_ts >= ? OR close_ts >= ?) AND sol_sided = 1
        """,
        (cutoff, cutoff),
    ).fetchall()

    positions: list[dict[str, Any]] = []
    for r in rows:
        positions.append(
            {
                "wallet": str(r[1]),
                "pool_address": str(r[2]),
                "pool_name": str(r[3] or str(r[2])[:8]),
                "open_ts": int(r[7] or 0),
                "close_ts": int(r[8] or 0),
                "is_closed": bool(r[9]),
                "valued": True,
                "setup_type": str(r[11] or "SOL-Only"),
                "size_val": float(r[12] or 0.0),
                "pnl_pct": float(r[13] or 0.0),
                "range_pct": float(r[14] or 0.0),
                "badge_1": f"bin {int(r[4] or 0)}" if r[4] else "DLMM",
                "badge_2": f"{float(r[5] or 0):g}% fee" if r[5] else "fee",
                "pool_created_ts": int(r[6] or r[7] or now_i),
            }
        )

    sm = sync_summary or {}
    mode = "DUNE_FULL_CHAIN" if sm.get("dune_used") and sm.get("dune_rows", 0) > 0 else (
        "HELIUS_PUBLIC_CENSUS" if sm.get("rpc_configured") else "METEORA_SEED_FALLBACK"
    )
    return _aggregate_census(
        positions,
        chain_key="solana",
        chain_name="Solana",
        subtitle_unit="SOL-sided LPs",
        size_unit="SOL",
        range_title="RANGE DEPTH BELOW PRICE",
        range_noun="below price",
        window_hours=window_hours,
        now_ts=now_i,
        tz_offset_hours=tz_offset_hours,
        min_human_hold_sec=min_human_hold_sec,
        source_meta={
            "mode": mode,
            "connected": len(positions) > 0,
            "rpc_configured": bool(sm.get("rpc_configured")),
            "rpc_label": sm.get("rpc_label", "Meteora 0-RPC"),
            "helius_calls": sm.get("helius_calls", 0),
            "helius_est_cu": sm.get("helius_est_cu", 0),
            "total_census_wallets": sm.get("total_census_wallets", 0),
            "total_census_positions": sm.get("total_census_positions", len(positions)),
            "note": (
                f"Helius RPC discovery ({sm.get('helius_calls', 0)} calls / ~{sm.get('helius_est_cu', 0)} CU) + Meteora Data API PnL."
                if sm.get("rpc_configured")
                else "Isi Helius RPC URL di ⚙ Settings (atau auto-baca dlmm-flip-terminal/.env di Mac mini) untuk ekspansi ke full-chain public census."
            ),
        },
    )


def build_lp_pulse_snapshot(
    db_path: Path,
    cfg: dict,
    *,
    window_hours: int = 24,
    force_sync: bool = False,
) -> dict[str, Any]:
    """Build complete 3-Chain LP Pulse snapshot (Solana + Elysium + RH Chain)."""
    bcfg = cfg.get("briefing", {})
    lcfg = cfg.get("lp_pulse", {})
    tz_off = int(bcfg.get("tz_offset_hours", 7))
    tz_lbl = str(bcfg.get("tz_label", "WIB"))
    min_hold = int(lcfg.get("min_human_hold_sec", 10))
    win_h = 168 if int(window_hours) >= 168 else 24

    conn = connect(db_path)
    try:
        init_lp_pulse_db(conn)
        settings = get_settings(conn, cfg)
        fault_url = settings.get("fault_lp_url") or str(bcfg.get("fault_lp_url", "http://localhost:8505"))
        paths = discover_paths(settings)

        # Sync Solana census (cached 6h unless force_sync)
        sol_sync = sync_solana_census(conn, settings, cfg, force=force_sync)

        now_ts = int(time.time())
        solana = compute_solana_lp_pulse(
            conn,
            window_hours=win_h,
            now_ts=now_ts,
            tz_offset_hours=tz_off,
            min_human_hold_sec=min_hold,
            sync_summary=sol_sync,
        )
        elysium = compute_evm_lp_pulse(
            paths.get("elysium_wallet_db"),
            "elysium",
            window_hours=win_h,
            now_ts=now_ts,
            tz_offset_hours=tz_off,
            fault_lp_url=fault_url,
            min_human_hold_sec=min_hold,
        )
        rh = compute_evm_lp_pulse(
            paths.get("rh_wallet_db"),
            "rh",
            window_hours=win_h,
            now_ts=now_ts,
            tz_offset_hours=tz_off,
            fault_lp_url=fault_url,
            min_human_hold_sec=min_hold,
        )
    finally:
        conn.close()

    tz = timezone(timedelta(hours=tz_off))
    gen_local = datetime.fromtimestamp(now_ts, tz=tz).strftime(f"%a %d %b %Y · %H:%M {tz_lbl}")
    rpc_info = discover_helius_rpc(settings, cfg)

    return {
        "generated_at": now_ts,
        "generated_local": gen_local,
        "window_hours": win_h,
        "chains": {
            "solana": solana,
            "elysium": elysium,
            "rh": rh,
        },
        "helius": {
            "configured": rpc_info["configured"],
            "label": rpc_info["masked_label"],
            "calls_last_sync": sol_sync.get("helius_calls", 0),
            "est_cu_last_sync": sol_sync.get("helius_est_cu", 0),
        },
        "settings": {
            "desk_brand": settings.get("desk_brand") or "BOJJIFOMO",
            "helius_configured": rpc_info["configured"],
            "helius_label": rpc_info["masked_label"],
            "solana_fleet_wallets": settings.get("solana_fleet_wallets", ""),
            "dune_query_id": settings.get("dune_query_id", ""),
            "elysium_wallet_db": settings.get("elysium_wallet_db", ""),
            "rh_wallet_db": settings.get("rh_wallet_db", ""),
        },
    }


def format_lp_pulse_cli(snap: dict[str, Any]) -> str:
    """Compact plain-text 3-Chain LP Pulse summary for CLI & 6H Telegram digest."""
    lines = [
        f"LP PULSE ({snap.get('window_hours', 24)}H) · {snap.get('generated_local', '')}",
        "-" * 54,
    ]
    for key in ("elysium", "rh", "solana"):
        c = (snap.get("chains") or {}).get(key) or {}
        act = c.get("activity") or {}
        if not c.get("available"):
            lines.append(f"[{c.get('chain_name', key).upper()}] belum ada data lokal ({(c.get('source_meta') or {}).get('note', '')})")
            continue
        gr = f"{act['closed_green_pct']:.0f}%" if act.get("closed_green_pct") is not None else "–"
        mg = f"{act['median_gain_pct']:+.2f}%" if act.get("median_gain_pct") is not None else "–"
        top_p = (c.get("most_opened_pools") or [{}])[0].get("name", "–")
        lines.append(
            f"[{c['chain_name'].upper()}] {act['positions_opened_label']} opens · {act['active_lps']} LPs · "
            f"{gr} green (med {mg}) · hold {act['median_hold_label']} · top: {top_p}"
        )
        if c.get("gold_insight"):
            lines.append(f"  ↳ {c['gold_insight']}")
    return "\n".join(lines)
