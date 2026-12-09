#!/usr/bin/env bash
# Start one survey and independent confirmation using stability_v2.json.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"

if [[ $# -gt 0 ]]; then
    if [[ $# -eq 1 && ( "$1" == "--help" || "$1" == "-h" ) ]]; then
        cat <<'HELP'
Usage: bash experiments_v2/scripts/preflight_clean.sh

Runs one policy survey and independent stability confirmation.
Creates a new Run ID and records host telemetry.
Benchmark children receive OpenMP settings from the protocol.
Close unnecessary applications manually and connect AC power before starting.
HELP
        exit 0
    fi
    printf 'Unsupported arguments. Use --help.\n' >&2
    exit 2
fi

cd -- "$PROJECT_DIR"
printf 'Starting the policy survey and independent preflight confirmation.\n'
exec python3 "$SCRIPT_DIR/stability.py"
