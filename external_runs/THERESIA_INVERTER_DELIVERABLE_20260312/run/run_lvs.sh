#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

if ! command -v calibre >/dev/null 2>&1; then
  echo "ERROR: calibre not found in PATH"
  exit 1
fi

[[ -f calibre_lvs_inverter.rule ]] || ./prepare_rules.sh
calibre -lvs calibre_lvs_inverter.rule | tee calibre_lvs_run.log
