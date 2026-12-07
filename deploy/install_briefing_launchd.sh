#!/usr/bin/env bash
# Pasang Always-On Briefing & 3-Chain LP Desk sebagai launchd service 24/7 di Mac mini.
# Pakai:   ./deploy/install_briefing_launchd.sh            pasang + langsung hidup
#          ./deploy/install_briefing_launchd.sh --remove   copot
# Opsi:    HOST=0.0.0.0 PORT=8895 ./deploy/install_briefing_launchd.sh
set -euo pipefail

LABEL="local.cryptomonitor.briefing"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8895}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
DOMAIN="gui/$(id -u)"

if [[ "${1:-}" == "--remove" ]]; then
  launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
  rm -f "$PLIST"
  echo "dicopot: $LABEL"
  exit 0
fi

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
  echo "Nggak nemu Python 3.11+. Install dulu: brew install python@3.13" >&2
  exit 1
fi

LOGS="$REPO/logs"
mkdir -p "$LOGS" "$(dirname "$PLIST")"

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PY</string>
    <string>-m</string>
    <string>cryptomonitor</string>
    <string>serve</string>
    <string>--host</string>
    <string>$HOST</string>
    <string>--port</string>
    <string>$PORT</string>
  </array>
  <key>WorkingDirectory</key><string>$REPO</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$LOGS/briefing.log</string>
  <key>StandardErrorPath</key><string>$LOGS/briefing.log</string>
  <key>ProcessType</key><string>Interactive</string>
</dict>
</plist>
PLIST

if [[ "${DRY_RUN:-}" == "1" ]]; then
  echo "DRY_RUN: plist ditulis ke $PLIST, launchctl dilewati"
  exit 0
fi

plutil -lint "$PLIST" >/dev/null
launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
launchctl bootstrap "$DOMAIN" "$PLIST"
launchctl enable "$DOMAIN/$LABEL"
launchctl kickstart -k "$DOMAIN/$LABEL"

cat <<MSG
Terpasang (24/7 KeepAlive · Auto-Update tiap 6 jam): $LABEL
  python   : $PY
  repo     : $REPO
  url lokal: http://localhost:$PORT
  bind     : $HOST:$PORT (bisa dibuka dari iPhone lewat Tailscale!)
  sync     : otomatis tiap 6 jam (+ kirim alert Telegram bila TG_BOT_TOKEN & TG_CHAT_ID diisi di ⚙ Settings)
  log      : $LOGS/briefing.log
Cek status : launchctl print $DOMAIN/$LABEL | head -20
MSG
