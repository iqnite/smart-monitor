#!/bin/bash
set -euo pipefail

SCRIPT_PATH="$(realpath "$0")"
APP_PATH="$(dirname "$SCRIPT_PATH")/.."
RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
PID_FILE="$RUNTIME_DIR/smartmonitor.pid"

cd "$APP_PATH"
# {CDTOAPP}

git fetch --all --prune --quiet
git pull --ff-only --quiet
.venv/bin/pip install -r requirements.txt --quiet

if [ -f "$PID_FILE" ]; then
    TARGET_PID="$(cat "$PID_FILE")"
    if [ -n "$TARGET_PID" ] && kill -0 "$TARGET_PID" 2>/dev/null && \
       tr '\0' ' ' < "/proc/$TARGET_PID/cmdline" 2>/dev/null | grep -qF "main.pyw"; then
        kill -TERM "$TARGET_PID"

        for _ in {1..10}; do
            kill -0 "$TARGET_PID" 2>/dev/null || break
            sleep 0.5
        done
    fi
fi
