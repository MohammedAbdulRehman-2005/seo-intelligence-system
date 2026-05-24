#!/usr/bin/env bash

# Exit immediately if a command exits with a non-zero status
set -euo pipefail

echo "=========================================="
echo "Starting SEO Intelligence System ML Training"
echo "=========================================="

# Always run from backend root (/app in container) so relative paths resolve correctly.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${APP_ROOT}"

run_command() {
    local label="$1"
    shift

    echo ""
    echo "------------------------------------------"
    echo ">> STARTING: ${label}"
    echo ">> TIME: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "------------------------------------------"

    "$@"

    echo "------------------------------------------"
    echo "OK COMPLETED: ${label}"
    echo "OK TIME: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "------------------------------------------"
}

# Train all core models in one validated Python entrypoint.
run_command "train_all_models.py" python "scripts/train_all_models.py"

# Optionally seed baseline records after model training.
if [ "${SEED_COMPETITORS_AFTER_TRAINING:-0}" = "1" ]; then
    run_command "seed_competitors.py" python "scripts/seed_competitors.py"
else
    echo ""
    echo "Skipping competitor seed step (set SEED_COMPETITORS_AFTER_TRAINING=1 to enable)."
fi

echo ""
echo "=========================================="
echo "ALL PIPELINES EXECUTED SUCCESSFULLY"
echo "=========================================="
