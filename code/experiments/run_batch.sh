#!/bin/bash
set -euo pipefail

# Run batch experiments with different versions
# Usage: ./run_batch.sh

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
    
    export EXPERIMENT_VERSION=$version
    export SEED=${SEED:-1}
    
    python -m metadata_extractor.metadata_extractor
    python -m test_strategist.test_strategist
    python -m prompt_generator.prompt_generator
    
    echo "[INFO] Completed run for $version"
    echo ""
done

echo "[INFO] Aggregating metrics..."
python -m experiments.collect_metrics --aggregate || true

echo "[OK] Batch completed."
echo "[OK] Results saved to: experiments_data/experiments/v1_vs_v2_x/ for each version"
