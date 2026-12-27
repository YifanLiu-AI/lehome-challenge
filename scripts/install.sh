#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/../robotrace"
case "${1:-}" in
  "") uv sync --locked ;;
  --check) ;;
  *) echo "Usage: sh scripts/install.sh [--check]" >&2; exit 2 ;;
esac
uv run --locked python trace_plan.py check
printf '%s\n' 'Start with: cd robotrace && uv run --locked python trace_plan.py demo'
