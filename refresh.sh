#!/usr/bin/env bash
# Stop any running SleepyPresentations server and start a fresh one with the latest code.
set -euo pipefail
cd "$(dirname "$0")"
PORT="${PORT:-5050}"

pids=$(lsof -ti tcp:"$PORT" || true)
if [ -n "$pids" ]; then
  echo "Stopping server on :$PORT ($pids)"
  kill $pids 2>/dev/null || true
  sleep 1
  pids=$(lsof -ti tcp:"$PORT" || true)
  [ -n "$pids" ] && kill -9 $pids 2>/dev/null || true
fi

find . -path ./.venv -prune -o -name __pycache__ -type d -print -exec rm -rf {} + >/dev/null

[ -d .venv ] && source .venv/bin/activate
echo "Starting on http://localhost:$PORT"
exec python app.py
