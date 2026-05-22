#!/bin/bash
set -euo pipefail

# Run batch experiments with all evolved deployment versions.
# Usage from the repository root:
#   MOCK_MODE=true bash ./code/experiments/run_batch.sh
#
# If this file has executable permission, it can also be executed as:
#   MOCK_MODE=true ./code/experiments/run_batch.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$REPO_ROOT"
export PYTHONPATH="$REPO_ROOT/code:${PYTHONPATH:-}"

echo "[INFO] Starting batch experiment run..."

VERSIONS=("v2_1" "v2_2" "v2_3" "v2_4" "v2_5" "v2_6" "v2_7" "v2_8" "v2_9" "v2_10")

for version in "${VERSIONS[@]}"; do
    echo "[INFO] ========================================"
    echo "[INFO] Running experiment for: $version"
    echo "[INFO] ========================================"

    export EXPERIMENT_VERSION="$version"
    export SEED=${SEED:-1}

    python -m metadata_extractor.metadata_extractor
    python -m test_strategist.test_strategist
    python -m prompt_generator.prompt_generator

    echo "[INFO] Completed run for $version"
    echo ""
done

echo "[OK] Batch completed."
echo "[OK] Results saved to: experiments_data/experiments/v1_vs_v2_x/ for each version"
