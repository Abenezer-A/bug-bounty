#!/usr/bin/env bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "[*] Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

PORT="${PORT:-8080}"
HOST="${HOST:-0.0.0.0}"

echo "=========================================================="
echo " Starting BountyRadar - Bug Bounty Aggregator & Scraper"
echo " Web UI:      http://localhost:${PORT}"
echo " Swagger API: http://localhost:${PORT}/docs"
echo "=========================================================="

python3 -m uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
