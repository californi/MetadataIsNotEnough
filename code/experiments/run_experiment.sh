#!/bin/bash
set -euo pipefail

# Run single experiment pipeline.
# Usage from the repository root:
#   MOCK_MODE=true EXPERIMENT_VERSION=v2_1 bash ./code/experiments/run_experiment.sh
#
# If this file has executable permission, it can also be executed as:
#   MOCK_MODE=true EXPERIMENT_VERSION=v2_1 ./code/experiments/run_experiment.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$REPO_ROOT"
export PYTHONPATH="$REPO_ROOT/code:${PYTHONPATH:-}"

EXPERIMENT_VERSION=${EXPERIMENT_VERSION:-v2_1}
export EXPERIMENT_VERSION

echo "[INFO] Starting experiment run for version: $EXPERIMENT_VERSION"
echo "[INFO] Experiment will be saved to: experiments_data/experiments/v1_vs_${EXPERIMENT_VERSION}/"

echo "[INFO] Running metadata extractor..."
python -m metadata_extractor.metadata_extractor

echo "[INFO] Running validation strategist..."
python -m test_strategist.test_strategist

echo "[INFO] Generating validation prompts and artifacts..."
python -m prompt_generator.prompt_generator

echo "[OK] Experiment completed."
echo "[OK] Results saved to: experiments_data/experiments/v1_vs_${EXPERIMENT_VERSION}/"
