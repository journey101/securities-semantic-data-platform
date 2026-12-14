#!/usr/bin/env bash
# 전체 재현. 같은 동작: python run_all.py (Windows) / python3 run_all.py (macOS·Linux)
set -euo pipefail
cd "$(dirname "$0")"
exec python3 run_all.py "$@"
