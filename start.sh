#!/usr/bin/env bash
set -e

SCHEMATIC="${1:-}"
QUESTION="${2:-}"

if [ -z "$SCHEMATIC" ]; then
    echo "Usage: $0 <schematic.kicad_sch> [question]"
    echo ""
    echo "Start opencode server (if not already running) and launch SchemAI."
    exit 1
fi

if ! curl -sf http://localhost:4096/global/health > /dev/null 2>&1; then
    echo "Starting opencode server on port 4096..."
    opencode serve --port 4096 &
    OPENCODE_PID=$!
    echo "Waiting for server..."
    for i in $(seq 1 10); do
        if curl -sf http://localhost:4096/global/health > /dev/null 2>&1; then
            echo "Server ready."
            break
        fi
        sleep 1
    done
else
    echo "opencode server already running on port 4096."
    OPENCODE_PID=""
fi

python3 main.py "$SCHEMATIC" $QUESTION

if [ -n "$OPENCODE_PID" ]; then
    echo "Stopping opencode server (PID $OPENCODE_PID)..."
    kill "$OPENCODE_PID" 2>/dev/null || true
fi
