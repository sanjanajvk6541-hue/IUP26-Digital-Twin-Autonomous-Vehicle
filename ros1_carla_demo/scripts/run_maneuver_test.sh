#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEMO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

source "${DEMO_DIR}/set_env.sh"

echo "=== Launching Digital Twin Logger (30s) ==="
python3 "${SCRIPT_DIR}/digital_twin_logger.py" --duration 30.0 --rate 20.0 > /tmp/dt_logger.log 2>&1 &
LOGGER_PID=$!

sleep 2

echo "=== Launching Maneuver Executor ==="
python3 "${SCRIPT_DIR}/maneuver_executor.py" --json-out "${DEMO_DIR}/reports/maneuver_results.json"

echo "=== Waiting for Logger to finish export ==="
wait $LOGGER_PID || true
echo "=== Maneuver and Logger Test Finished ==="
