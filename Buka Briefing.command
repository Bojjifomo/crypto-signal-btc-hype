#!/usr/bin/env bash
# Double-click launcher di Mac mini untuk menyalakan Always-On Briefing & 3-Chain LP Desk.
# Default buka http://localhost:8800 (port 8800 tidak bentrok dengan 8501/8502/8891).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO"

PY="${PYTHON:-}"
if [[ -z "$PY" ]]; then
  for cand in /opt/homebrew/bin/python3 /usr/local/bin/python3 "$(command -v python3 || true)"; do
    [[ -n "$cand" && -x "$cand" ]] || continue
    if "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
      PY="$cand"; break
    fi
  done
fi

if [[ -z "$PY" ]]; then
  echo "Python 3.11+ belum ketemu. Install dulu: brew install python@3.13"
  read -r -p "Tekan Enter untuk tutup..." _
  exit 1
fi

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8800}"

echo "Menyalakan Briefing & 3-Chain LP Desk ($PY)..."
echo "  Lokal     : http://localhost:$PORT"
echo "  Tailscale : http://$(hostname -s).local:$PORT (atau IP Tailscale Mac mini)"
echo "  Tekan Ctrl+C untuk mematikan."
echo ""

"$PY" -m cryptomonitor serve --host "$HOST" --port "$PORT" --open || {
  echo ""
  echo "Server berhenti dengan error."
  read -r -p "Tekan Enter untuk tutup..." _
}
