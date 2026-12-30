"""Read-only, 0-RPC cross-terminal harness untuk Mac mini Andreas.

Membaca file data lokal (SQLite read-only & JSON/JSONL) dari ekosistem terminal lain
bila terpasang di Mac mini — tanpa pernah memanggil RPC berbayar atau menulis ke DB lain:
  0. LP-Terminal          (data/journal.jsonl, data/activity_log.jsonl, data/<chain>/) [PRIMARY]
  1. dlmm-flip-terminal   (data/review.json, pnl_log.jsonl, flips.jsonl, rpc_usage.jsonl, config.json)
  2. rh_wallet_finder     (data/wallets.db — open positions & 7d/30d PnL wallet LP lu)
  3. rh_terminal          (data/rpc_budget.json, activity_log.jsonl)
  4. elysium-wallet-finder(data/wallets.db — open positions & 7d/30d PnL wallet LP lu)
  5. elysium_terminal     (data/rpc_budget.json, activity_log.jsonl)
  6. fund                 (fund.db — cek porsi sleeve LP Aktif vs hard cap IPS 5–10%)
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path

from .desk_jobs import bounded


def _first_existing(paths: list[str | None]) -> Path | None:
    for raw in paths:
        if not raw:
            continue
        p = Path(raw).expanduser()
        if p.exists():
            return p
    return None


def _tail_jsonl(path: Path, limit: int = 200) -> list[dict]:
    if not path.is_file():
        return []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    out: list[dict] = []
    for line in lines[-limit:]:
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                out.append(obj)
        except ValueError:
            continue
    return out


def _read_json(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def _read_evm_wallet_finder_db(db_path: Path, evm_wallet: str = "") -> dict:
    """Read-only summary from rh_wallet_finder or elysium-wallet-finder wallets.db."""
    now = time.time()
    info: dict = {
        "connected": True,
        "path": str(db_path),
        "age_min": max(0, int((now - db_path.stat().st_mtime) / 60)),
    }
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        try:
            info["wallets_indexed"] = int(conn.execute("SELECT COUNT(*) FROM wallets").fetchone()[0])
        except Exception:
            pass
        try:
            row = conn.execute("SELECT MAX(open_ts) AS mx FROM positions").fetchone()
            if row and row["mx"]:
                info["last_pos_age_min"] = max(0, int((now - float(row["mx"])) / 60))
        except Exception:
            pass

        owner = (evm_wallet or "").strip().lower()
        if owner:
            info["wallet_tracked"] = owner[:6] + "…" + owner[-4:]
            try:
                open_rows = conn.execute(
                    "SELECT COUNT(*) AS n, COALESCE(SUM(now_usd), 0) AS val, COALESCE(SUM(fee_usd), 0) AS fees, "
                    "COALESCE(SUM(pnl_usd), 0) AS pnl FROM positions "
                    "WHERE LOWER(owner)=? AND (close_ts IS NULL OR close_ts=0) AND valued=1",
                    (owner,),
                ).fetchone()
                if open_rows:
                    info["open_count"] = int(open_rows["n"] or 0)
                    info["open_value_usd"] = round(float(open_rows["val"] or 0), 2)
                    info["open_fee_usd"] = round(float(open_rows["fees"] or 0), 2)
                    info["open_pnl_usd"] = round(float(open_rows["pnl"] or 0), 2)

                since_7d = int(now - 7 * 86400)
                c7 = conn.execute(
                    "SELECT COUNT(*) AS n, SUM(CASE WHEN pnl_usd > 0 THEN 1 ELSE 0 END) AS wins, "
                    "COALESCE(SUM(fee_usd), 0) AS fees, COALESCE(SUM(pnl_usd), 0) AS pnl "
                    "FROM positions WHERE LOWER(owner)=? AND close_ts >= ? AND valued=1",
                    (owner, since_7d),
                ).fetchone()
                if c7:
                    n7 = int(c7["n"] or 0)
                    info["closed_7d"] = n7
                    info["win_rate_7d"] = round((int(c7["wins"] or 0) / n7) * 100.0, 1) if n7 > 0 else None
                    info["fee_7d_usd"] = round(float(c7["fees"] or 0), 2)
                    info["pnl_7d_usd"] = round(float(c7["pnl"] or 0), 2)
            except Exception:
                pass
    finally:
        conn.close()
    return info


def _parse_ts(val) -> float:
    """Parse Unix epoch (sec or ms) OR ISO-8601 timestamp string safely to epoch seconds."""
    if val is None or val == "":
        return 0.0
    if isinstance(val, (int, float)):
        v = float(val)
        return v / 1000.0 if v > 10_000_000_000 else v
    s = str(val).strip()
    if not s:
        return 0.0
    try:
        v = float(s)
        return v / 1000.0 if v > 10_000_000_000 else v
    except ValueError:
        pass
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt.timestamp()
    except Exception:
        return 0.0


def _read_evm_terminal_dir(data_dir: Path) -> dict:
    """Read-only ops telemetry from rh_terminal/data or elysium_terminal/data."""
    now = time.time()
    out: dict = {"connected": True, "path": str(data_dir)}
    budget = _read_json(data_dir / "rpc_budget.json")
    if budget:
        used = budget.get("used") or budget.get("alchemy_today") or budget.get("count")
        cap = budget.get("cap") or budget.get("daily_cap") or 1500
        if used is not None:
            try:
                out["rpc_used"] = int(used)
                out["rpc_cap"] = int(cap)
                out["rpc_pct"] = round((int(used) / max(1, int(cap))) * 100.0, 1)
            except (TypeError, ValueError):
                pass

    acts = _tail_jsonl(data_dir / "activity_log.jsonl", limit=60)
    if acts:
        recent_24h = [a for a in acts if _parse_ts(a.get("ts") or a.get("t") or a.get("time")) >= now - 86400]
        ok_cnt = sum(1 for a in recent_24h if a.get("ok") is True or a.get("status") in ("ok", "confirmed", "success"))
        fail_cnt = sum(1 for a in recent_24h if a.get("ok") is False or a.get("status") in ("error", "failed", "reverted"))
        out["tx_24h"] = len(recent_24h)
        out["tx_ok_24h"] = ok_cnt
        out["tx_fail_24h"] = fail_cnt
    return out


def _read_dlmm_terminal_dir(data_dir: Path) -> dict:
    """Read-only PnL, flips, and RPC health from dlmm-flip-terminal/dlmm_terminal/data."""
    now = time.time()
    out: dict = {
        "connected": True,
        "path": str(data_dir),
        "age_min": max(0, int((now - data_dir.stat().st_mtime) / 60)),
    }
    rev = _read_json(data_dir / "review.json")
    if rev:
        out["review_days"] = rev.get("days")
        entries = rev.get("entries") or []
        if entries:
            out["ladders_n"] = len(entries)
            pnl_sol = sum(float(e.get("pnlSol") or e.get("netPnlSol") or 0.0) for e in entries)
            fee_sol = sum(float(e.get("feeSol") or e.get("feesSol") or 0.0) for e in entries)
            wins = sum(1 for e in entries if float(e.get("pnlSol") or e.get("netPnlSol") or 0.0) > 0)
            out["pnl_sol"] = round(pnl_sol, 2)
            out["fee_sol"] = round(fee_sol, 2)
            out["win_rate"] = round((wins / len(entries)) * 100.0, 1)
        elif isinstance(rev.get("summary"), dict):
            s = rev["summary"]
            out["ladders_n"] = s.get("count") or s.get("ladders")
            out["pnl_sol"] = s.get("pnlSol")
            out["win_rate"] = s.get("winRate")

    flips = _tail_jsonl(data_dir / "flips.jsonl", limit=100)
    if flips:
        flips_24h = [f for f in flips if _parse_ts(f.get("ts") or f.get("t") or f.get("time")) >= now - 86400]
        out["flips_24h"] = len(flips_24h)

    rpc_logs = _tail_jsonl(data_dir / "rpc_usage.jsonl", limit=300)
    if rpc_logs:
        rpc_24h = [r for r in rpc_logs if _parse_ts(r.get("ts") or r.get("t") or r.get("time")) >= now - 86400]
        out["helius_calls_24h"] = sum(int(r.get("calls") or r.get("n") or 1) for r in rpc_24h)

    # Read config.json bankroll if sibling exists
    cfg_path = data_dir.parent / "config.json"
    dcfg = _read_json(cfg_path)
    if dcfg and isinstance(dcfg.get("position"), dict):
        out["bankroll_sol"] = dcfg["position"].get("bankrollSol")
        out["default_size_sol"] = dcfg["position"].get("defaultSizeSol")
    return out


def _read_fund_db(db_path: Path) -> dict:
    """Read-only IPS sleeve check from Capstone1/fund (percentages only, no raw Rp leaked)."""
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        fx_row = conn.execute("SELECT usd_idr FROM fx ORDER BY day DESC LIMIT 1").fetchone()
        usd_idr = float(fx_row["usd_idr"]) if fx_row else 16500.0

        rows = conn.execute(
            """
            SELECT a.id, a.kind, a.currency, a.sleeve, b.amount
            FROM accounts a
            JOIN balances b ON b.account_id = a.id
            WHERE a.archived = 0
              AND b.day = (SELECT MAX(b2.day) FROM balances b2 WHERE b2.account_id = a.id)
            """
        ).fetchall()
        sleeve_totals: dict[int, float] = {}
        net_worth = 0.0
        for r in rows:
            amt_idr = float(r["amount"] or 0.0) * (usd_idr if r["currency"] == "USD" else 1.0)
            if r["kind"] == "debt":
                amt_idr = -abs(amt_idr)
            net_worth += amt_idr
            sl = int(r["sleeve"])
            sleeve_totals[sl] = sleeve_totals.get(sl, 0.0) + amt_idr

        if net_worth <= 0:
            return {"connected": True, "path": str(db_path), "has_balances": False}

        crypto_core_pct = round((sleeve_totals.get(2, 0.0) / net_worth) * 100.0, 1)
        active_lp_pct = round((sleeve_totals.get(4, 0.0) / net_worth) * 100.0, 1)
        safety_pct = round((sleeve_totals.get(0, 0.0) / net_worth) * 100.0, 1)
        stable_pct = round((sleeve_totals.get(3, 0.0) / net_worth) * 100.0, 1)

        ips_status = "OVER CAP (>10%)" if active_lp_pct > 10.0 else ("NEAR CAP (8–10%)" if active_lp_pct >= 8.0 else "AMAN (≤10%)")
        return {
            "connected": True,
            "path": str(db_path),
            "has_balances": True,
            "crypto_core_pct": crypto_core_pct,
            "active_lp_pct": active_lp_pct,
            "safety_pct": safety_pct,
            "stable_pct": stable_pct,
            "ips_lp_status": ips_status,
            "ips_over_cap": active_lp_pct > 10.0,
        }
    except Exception:
        return {"connected": True, "path": str(db_path), "has_balances": False}
    finally:
        conn.close()


def _resolve_db_override(raw: str | None, db_name: str = "wallets.db") -> Path | None:
    """Resolve explicit user path (accepts either the .db file or its parent repo/data folder)."""
    if not raw or not str(raw).strip():
        return None
    p = Path(str(raw).strip()).expanduser()
    if p.is_file():
        return p
    if p.is_dir():
        for sub in (p / db_name, p / "data" / db_name):
            if sub.is_file():
                return sub
    return None


# macOS nahan akses ke folder ini sampai ada yang klik Allow di layar Mac-nya. Selama itu panggilannya nyangkut.
_GUARDED = ("Desktop", "Documents")
_SKIP_HOME = {"Library", "Downloads", "Movies", "Music", "Pictures", "Public", "Applications", *_GUARDED}
_blocked: set[str] = set()


def _reachable(root: Path) -> bool:
    if root.name not in _GUARDED:
        return True
    try:
        bounded(("folder", str(root)), lambda: next(os.scandir(root), None),
                0.05 if root.name in _blocked else 1.5)  # Yang sudah ketahuan ditahan nggak ditunggu lagi.
        _blocked.discard(root.name)
        return True
    except (OSError, TimeoutError):
        _blocked.add(root.name)
        return False


def _glob(root: Path, pat: str):
    """Seperti root.glob, tapi dari home nggak masuk folder sistem dan folder yang butuh izin."""
    if root != Path.home() or not pat.startswith("*/"):
        yield from root.glob(pat)
        return
    for child in root.iterdir():
        if child.name not in _SKIP_HOME and not child.name.startswith(".") and child.is_dir():
            yield from child.glob(pat[2:])


def _find_matching_file(
    roots: list[Path],
    rel_patterns: list[str],
    include_keywords: tuple[str, ...],
    exclude_keywords: tuple[str, ...] = (),
) -> Path | None:
    """Fast bounded glob across common macOS folders; picks most recently updated match."""
    matches: list[Path] = []
    seen: set[str] = set()
    for root in roots:
        if not root.is_dir() or not _reachable(root):
            continue
        for pat in rel_patterns:
            try:
                for cand in _glob(root, pat):
                    if not cand.is_file():
                        continue
                    s = str(cand).lower()
                    if any(skip in s for skip in ("/node_modules/", "/.git/", "/.venv/", "/venv/", "/library/")):
                        continue
                    if not any(kw in s for kw in include_keywords):
                        continue
                    if exclude_keywords and any(ex in s for ex in exclude_keywords):
                        continue
                    key = str(cand.resolve())
                    if key not in seen:
                        seen.add(key)
                        matches.append(cand)
            except OSError:
                continue
    if not matches:
        return None
    # Prefer non-empty DBs, then most recently updated
    matches.sort(key=lambda p: (1 if p.stat().st_size > 0 else 0, p.stat().st_mtime), reverse=True)
    return matches[0]


def _find_matching_dir(
    roots: list[Path],
    rel_patterns: list[str],
    include_keywords: tuple[str, ...],
    exclude_keywords: tuple[str, ...] = (),
) -> Path | None:
    matches: list[Path] = []
    for root in roots:
        if not root.is_dir() or not _reachable(root):
            continue
        for pat in rel_patterns:
            try:
                for cand in _glob(root, pat):
                    if not cand.is_dir():
                        continue
                    s = str(cand).lower()
                    if any(skip in s for skip in ("/node_modules/", "/.git/", "/.venv/", "/venv/", "/library/")):
                        continue
                    if not any(kw in s for kw in include_keywords):
                        continue
                    if exclude_keywords and any(ex in s for ex in exclude_keywords):
                        continue
                    matches.append(cand)
            except OSError:
                continue
    if not matches:
        return None
    matches.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return matches[0]


def _read_lp_terminal_dir(data_dir: Path, days: int = 30) -> dict:
    """Read-only multi-chain journal & activity telemetry from unified LP-Terminal/data."""
    now = time.time()
    out: dict = {
        "connected": True,
        "path": str(data_dir),
        "age_min": max(0, int((now - data_dir.stat().st_mtime) / 60)),
        "window_days": days,
    }

    # 1. Unified multi-chain trade journal (data/journal.jsonl)
    j_path = data_dir / "journal.jsonl"
    if j_path.is_file():
        rows: list[dict] = []
        try:
            for ln in j_path.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    obj = json.loads(ln)
                    if isinstance(obj, dict):
                        rows.append(obj)
                except ValueError:
                    continue
        except OSError:
            rows = []

        cut = now - days * 86400
        valid_all = [r for r in rows if r.get("pnlUsd") is not None or r.get("pnlPct") is not None]
        valid_win = [r for r in valid_all if _parse_ts(r.get("ts")) >= cut]

        out["all_time_n"] = len(valid_all)
        out["all_time_pnl_usd"] = round(sum(float(r.get("pnlUsd") or 0.0) for r in valid_all), 2)
        out["n_30d"] = len(valid_win)
        out["pnl_30d_usd"] = round(sum(float(r.get("pnlUsd") or 0.0) for r in valid_win), 2)
        out["deposit_30d_usd"] = round(sum(float(r.get("depositUsd") or 0.0) for r in valid_win), 2)

        wins_30d = sum(
            1 for r in valid_win
            if float(r.get("pnlUsd") if r.get("pnlUsd") is not None else (r.get("pnlPct") or 0.0)) > 0
        )
        out["win_rate_30d"] = round((wins_30d / len(valid_win)) * 100.0, 1) if valid_win else None
        pcts = [float(r["pnlPct"]) for r in valid_win if r.get("pnlPct") is not None]
        out["avg_pct_30d"] = round(sum(pcts) / len(pcts), 2) if pcts else None

        by_chain: dict[str, dict] = {}
        seen_chains = list(dict.fromkeys(
            ["elysium", "rh", "solana", "bnb"] + [
                str(r.get("chain") or "").strip().lower()
                for r in valid_win
                if str(r.get("chain") or "").strip()
            ]
        ))
        for ch in seen_chains:
            ch_rows = [r for r in valid_win if str(r.get("chain") or "").strip().lower() == ch]
            if not ch_rows:
                continue
            ch_wins = sum(
                1 for r in ch_rows
                if float(r.get("pnlUsd") if r.get("pnlUsd") is not None else (r.get("pnlPct") or 0.0)) > 0
            )
            by_chain[ch] = {
                "n": len(ch_rows),
                "pnl_usd": round(sum(float(r.get("pnlUsd") or 0.0) for r in ch_rows), 2),
                "deposit_usd": round(sum(float(r.get("depositUsd") or 0.0) for r in ch_rows), 2),
                "win_rate": round((ch_wins / len(ch_rows)) * 100.0, 1),
            }
        out["chains"] = by_chain
        from cryptomonitor.desk_framework import compute_lp_expectancy
        out["expectancy"] = compute_lp_expectancy(valid_win)

    # 2. Unified live activity log (data/activity_log.jsonl)
    acts = _tail_jsonl(data_dir / "activity_log.jsonl", limit=120)
    if acts:
        recent_all = [
            a for a in acts
            if _parse_ts(a.get("endedAt") or a.get("startedAt") or a.get("ts") or a.get("time")) >= now - 86400
        ]
        sim_24h = [a for a in recent_all if a.get("status") == "simulated"]
        recent_24h = [a for a in recent_all if a.get("status") != "simulated"]
        ok_cnt = sum(1 for a in recent_24h if a.get("status") in ("ok", "done", "confirmed", "success") or a.get("ok") is True)
        fail_cnt = sum(1 for a in recent_24h if a.get("status") in ("failed", "error", "reverted") or a.get("ok") is False)
        running_cnt = sum(1 for a in acts if a.get("status") == "running" and a.get("practice") is not True)
        out["tx_24h"] = len(recent_24h)
        out["tx_ok_24h"] = ok_cnt
        out["tx_fail_24h"] = fail_cnt
        out["tx_simulated_24h"] = len(sim_24h)
        out["running_now"] = running_cnt

    # 3. Optional per-chain RPC budget/usage overlays under data/<chain>/
    rpc_summary: dict[str, dict] = {}
    chain_dirs = list(dict.fromkeys(
        ["elysium", "rh", "solana", "bnb"] + [
            p.name.lower() for p in sorted(data_dir.iterdir())
            if p.is_dir() and (p / "rpc_budget.json").is_file()
        ]
    ))
    for ch in chain_dirs:
        ch_dir = data_dir / ch
        if not ch_dir.is_dir():
            continue
        budget = _read_json(ch_dir / "rpc_budget.json")
        if budget:
            used = budget.get("used") or budget.get("alchemy_today") or budget.get("count")
            cap = budget.get("cap") or budget.get("daily_cap") or 1500
            if used is not None:
                try:
                    rpc_summary[ch] = {
                        "rpc_used": int(used),
                        "rpc_cap": int(cap),
                        "rpc_pct": round((int(used) / max(1, int(cap))) * 100.0, 1),
                    }
                except (TypeError, ValueError):
                    pass
    if rpc_summary:
        out["rpc"] = rpc_summary

    return out


def _compute_lp_alpha(lp_term: dict, rh: dict, elysium: dict, dlmm: dict, settings: dict) -> dict:
    """Estimate 30D LP Net Alpha (gross LP PnL minus monthly RPC/power infra cost)."""
    try:
        infra_cost_usd = max(0.0, float(settings.get("lp_monthly_infra_usd") or 0.0))
    except (TypeError, ValueError):
        infra_cost_usd = 0.0

    source = "none"
    gross_usd: float | None = None
    trades_n = 0

    if lp_term.get("connected") and lp_term.get("n_30d", 0) > 0:
        source = "lp_terminal_journal_30d"
        gross_usd = float(lp_term.get("pnl_30d_usd") or 0.0)
        trades_n = int(lp_term.get("n_30d") or 0)
    else:
        # Fallback to 7d wallet finder PnL if LP-Terminal journal is empty/unconnected
        parts = []
        for obj in (rh, elysium):
            if obj.get("connected") and obj.get("pnl_7d_usd") is not None:
                parts.append(float(obj["pnl_7d_usd"]))
                trades_n += int(obj.get("closed_7d") or 0)
        if parts:
            source = "wallet_finder_7d_fallback"
            gross_usd = round(sum(parts), 2)

    if gross_usd is None:
        out = {
            "available": False,
            "source": source,
            "est_infra_cost_30d_usd": round(infra_cost_usd, 2),
        }
        if lp_term.get("expectancy"):
            out["expectancy"] = lp_term["expectancy"]
        return out

    # Pro-rate infra cost if source is only 7d fallback
    cost_applied = round(infra_cost_usd * (7.0 / 30.0), 2) if source == "wallet_finder_7d_fallback" else round(infra_cost_usd, 2)
    net_usd = round(gross_usd - cost_applied, 2)
    if net_usd > 25.0:
        verdict = "POSITIVE ALPHA"
    elif net_usd < -25.0:
        verdict = "NEGATIVE ALPHA"
    else:
        verdict = "BREAKEVEN"

    out = {
        "available": True,
        "source": source,
        "trades_n": trades_n,
        "gross_pnl_usd": round(gross_usd, 2),
        "est_infra_cost_usd": cost_applied,
        "net_alpha_usd": net_usd,
        "verdict": verdict,
    }
    if lp_term.get("expectancy"):
        out["expectancy"] = lp_term["expectancy"]
    return out


def _resolve_lp_terminal_dir(raw: str | None) -> Path | None:
    """Resolve explicit LP-Terminal repo or data directory path."""
    if not raw or not str(raw).strip():
        return None
    p = Path(str(raw).strip()).expanduser()
    if p.is_dir():
        if (p / "data").is_dir() and not (p / "journal.jsonl").is_file():
            return p / "data"
        return p
    return None


def discover_paths(settings: dict) -> dict[str, Path | None]:
    """Auto-discover local Mac mini sibling terminal databases and data directories."""
    home = Path.home()
    scan_roots = [
        home / "Projects/src",
        home / "Projects",
        home / "Desktop",
        home / "Documents",
        home / "Code",
        home / "dev",
        home,
    ]
    db_pats = ["*/data/wallets.db", "*/*/data/wallets.db", "*/wallets.db", "*/*/wallets.db"]
    dir_pats = ["*/data", "*/*/data"]

    lp_term_dir = (
        _resolve_lp_terminal_dir(settings.get("lp_terminal_dir"))
        or _first_existing([
            str(home / "Projects/src/LP-Terminal/data"),
            str(home / "Projects/LP-Terminal/data"),
            str(home / "LP-Terminal/data"),
            str(home / "Projects/src/lp-terminal/data"),
        ])
        or _find_matching_dir(scan_roots, dir_pats, include_keywords=("lp-terminal", "lp_terminal"))
    )

    rh_db = (
        _resolve_db_override(settings.get("rh_wallet_db"), "wallets.db")
        or _first_existing([
            str(home / "Projects/src/Capstone1/rh_wallet_finder/data/wallets.db"),
            str(home / "Projects/src/rh_wallet_finder/data/wallets.db"),
            str(home / "Projects/src/rh-wallet-finder/data/wallets.db"),
            str(home / "Projects/Capstone1/rh_wallet_finder/data/wallets.db"),
            str(home / "Projects/rh_wallet_finder/data/wallets.db"),
            str(home / "Capstone1/rh_wallet_finder/data/wallets.db"),
            str(home / "rh_wallet_finder/data/wallets.db"),
        ])
        or _find_matching_file(
            scan_roots,
            db_pats,
            include_keywords=("rh_wallet", "rh-wallet", "robinhood", "rhwf"),
            exclude_keywords=("elysium",),
        )
    )

    ely_db = (
        _resolve_db_override(settings.get("elysium_wallet_db"), "wallets.db")
        or _first_existing([
            str(home / "Projects/src/elysium-wallet-finder/data/wallets.db"),
            str(home / "Projects/src/elysium_wallet_finder/data/wallets.db"),
            str(home / "Projects/elysium-wallet-finder/data/wallets.db"),
            str(home / "elysium-wallet-finder/data/wallets.db"),
        ])
        or _find_matching_file(
            scan_roots,
            db_pats,
            include_keywords=("elysium",),
            exclude_keywords=("rh_wallet", "robinhood"),
        )
    )

    rh_term = (
        _first_existing([
            settings.get("rh_terminal_dir"),
            str(lp_term_dir / "rh") if lp_term_dir and (lp_term_dir / "rh").is_dir() else None,
            str(home / "Projects/src/Capstone1/rh_terminal/data"),
            str(home / "Projects/src/rh_terminal/data"),
            str(home / "Projects/rh_terminal/data"),
            str(home / "Capstone1/rh_terminal/data"),
        ])
        or _find_matching_dir(scan_roots, dir_pats, include_keywords=("rh_terminal", "rh-terminal"), exclude_keywords=("elysium",))
    )

    ely_term = (
        _first_existing([
            settings.get("elysium_terminal_dir"),
            str(lp_term_dir / "elysium") if lp_term_dir and (lp_term_dir / "elysium").is_dir() else None,
            str(home / "Projects/src/Capstone1/elysium_terminal/data"),
            str(home / "Projects/src/elysium_terminal/data"),
            str(home / "Projects/elysium_terminal/data"),
            str(home / "Capstone1/elysium_terminal/data"),
        ])
        or _find_matching_dir(scan_roots, dir_pats, include_keywords=("elysium_terminal", "elysium-terminal"))
    )

    dlmm_dir = (
        _first_existing([
            settings.get("dlmm_data_dir"),
            str(lp_term_dir / "solana") if lp_term_dir and (lp_term_dir / "solana").is_dir() else None,
            str(home / "Projects/src/dlmm-flip-terminal/dlmm_terminal/data"),
            str(home / "Projects/dlmm-flip-terminal/dlmm_terminal/data"),
            str(home / "dlmm-flip-terminal/dlmm_terminal/data"),
        ])
        or _find_matching_dir(scan_roots, ["*/dlmm_terminal/data", "*/*/dlmm_terminal/data"], include_keywords=("dlmm",))
    )

    fund_db = (
        _resolve_db_override(settings.get("fund_db"), "fund.db")
        or _first_existing([
            str(home / "Projects/fund/fund.db"),
            str(home / "Projects/src/fund/fund.db"),
            str(home / "Projects/src/Capstone1/fund/fund.db"),
            str(home / "Capstone1/fund/fund.db"),
        ])
        or _find_matching_file(scan_roots, ["*/fund.db", "*/*/fund.db", "*/data/fund.db"], include_keywords=("fund",))
    )

    return {
        "lp_terminal_dir": lp_term_dir,
        "rh_wallet_db": rh_db,
        "rh_terminal_dir": rh_term,
        "elysium_wallet_db": ely_db,
        "elysium_terminal_dir": ely_term,
        "dlmm_data_dir": dlmm_dir,
        "fund_db": fund_db,
    }


def _safe_read(fn, *args, fallback: dict | None = None) -> dict:
    try:
        return fn(*args)
    except Exception as exc:
        out = dict(fallback or {"connected": False})
        out["error"] = f"{type(exc).__name__}: {exc}"
        return out


def read_all_terminals(settings: dict) -> dict:
    """Discover and read all sibling Mac mini terminal databases/logs (0 RPC, read-only)."""
    evm_wallet = settings.get("evm_lp_wallet", "")
    paths = discover_paths(settings)
    lp_term_dir = paths["lp_terminal_dir"]
    rh_db = paths["rh_wallet_db"]
    rh_term_dir = paths["rh_terminal_dir"]
    ely_db = paths["elysium_wallet_db"]
    ely_term_dir = paths["elysium_terminal_dir"]
    dlmm_dir = paths["dlmm_data_dir"]
    fund_db = paths["fund_db"]

    lp_term_info = _safe_read(_read_lp_terminal_dir, lp_term_dir) if lp_term_dir else {"connected": False}

    rh_info = _safe_read(_read_evm_wallet_finder_db, rh_db, evm_wallet) if rh_db else {"connected": False}
    if rh_term_dir:
        rh_info["terminal"] = _safe_read(_read_evm_terminal_dir, rh_term_dir)

    ely_info = _safe_read(_read_evm_wallet_finder_db, ely_db, evm_wallet) if ely_db else {"connected": False}
    if ely_term_dir:
        ely_info["terminal"] = _safe_read(_read_evm_terminal_dir, ely_term_dir)

    dlmm_info = _safe_read(_read_dlmm_terminal_dir, dlmm_dir) if dlmm_dir else {"connected": False}
    fund_info = _safe_read(_read_fund_db, fund_db) if fund_db else {"connected": False}

    lp_alpha = _compute_lp_alpha(lp_term_info, rh_info, ely_info, dlmm_info, settings)

    connected_count = sum(
        1 for x in (lp_term_info, rh_info, ely_info, dlmm_info, fund_info) if x.get("connected")
    )
    return {
        "connected_count": connected_count,
        "blocked": sorted(_blocked),
        "lp_terminal": lp_term_info,
        "lp_alpha": lp_alpha,
        "rh": rh_info,
        "elysium": ely_info,
        "dlmm": dlmm_info,
        "fund": fund_info,
    }


def read_1bin_farmer(data_dir: Path | None = None) -> dict:
    """Aggregate local farmer telemetry without returning task contents."""
    root = data_dir or Path(__file__).resolve().parents[2] / "solana-1bin-farmer/data"
    result = dict(
        available=False,
        tasks=None,
        active=None,
        requires_attention=None,
        attention_count=None,
        journal_at=None,
        tape_count=None,
    )

    def attention(row):
        return (
            row.get("requires_attention") is True
            or str(row.get("status")).lower() == "requires_attention"
        )

    try:
        with (root / "farmer_tasks.json").open("rb") as f:
            rows = json.loads(f.read(2_000_000))
        if isinstance(rows, dict):
            rows = rows.get("tasks", rows)
        if isinstance(rows, dict):
            rows = list(rows.values())
        if isinstance(rows, list) and all(isinstance(r, dict) for r in rows):
            count = sum(map(attention, rows))
            result.update(
                available=True,
                tasks=len(rows),
                active=sum(
                    str(r.get("status", r.get("state"))).lower()
                    in ("active", "running", "open")
                    for r in rows
                ),
                attention_count=count,
                requires_attention=bool(count),
            )
    except (OSError, ValueError, RecursionError):
        pass
    try:
        with (root / "journal.jsonl").open("rb") as f:
            f.seek(max(0, f.seek(0, 2) - 131072))
            for line in reversed(f.readlines()):
                try:
                    entry = json.loads(line)
                    if not isinstance(entry, dict):
                        continue
                    ts = int(
                        _parse_ts(
                            entry.get("ts") or entry.get("timestamp") or entry.get("at")
                        )
                    )
                    if attention(entry):
                        result.update(available=True, requires_attention=True)
                    if ts > 0:
                        result.update(available=True, journal_at=ts)
                        break
                except (ValueError, OverflowError, RecursionError):
                    continue
    except OSError:
        pass
    try:
        result.update(
            available=True,
            tape_count=sum(
                p.is_file() and not p.is_symlink() for p in (root / "tape").iterdir()
            ),
        )
    except OSError:
        pass
    return result
