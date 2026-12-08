#!/bin/bash
cd "$(dirname "$0")/.." || exit 1
while true; do
    .venv/bin/python3 main.pyw
    EXIT_CODE=$?
    if [ "$EXIT_CODE" -eq 137 ]; then
        break
    fi
    sleep 1
done
