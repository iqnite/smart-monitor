#!/bin/bash
set -u

RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
PID_FILE="$RUNTIME_DIR/smartmonitor.pid"

cd "$(dirname "$0")/.." || exit 1

while true; do
    .venv/bin/python3 main.pyw &
    APP_PID=$!
    echo $APP_PID > "$PID_FILE"
    wait "$APP_PID"
    EXIT_CODE=$?
    rm -f "$PID_FILE"
    if [ "$EXIT_CODE" -eq 137 ]; then
        break
    fi
    sleep 1
done
