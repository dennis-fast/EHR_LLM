#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3.12}"

cd "$SCRIPT_DIR"
exec "$PYTHON_BIN" -m src.start_task --config configs/start_task.yaml --auto-controller
