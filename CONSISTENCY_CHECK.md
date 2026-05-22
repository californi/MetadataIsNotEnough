# Consistency Check with the Paper

This package was reviewed for consistency with the paper "Exploring Metadata Grounding for LLM-Based Infrastructure-Aware Validation in Kubernetes".

## Included Materials

- 11 Kubernetes deployment versions: one baseline (`v1`) and ten evolved versions (`v2_1` to `v2_10`).
- 10 version-comparison directories (`v1_vs_v2_1` to `v1_vs_v2_10`).
- Extracted metadata files under `generated_metadata/metadata.json`.
- Prompt files under `generated_prompts/`.
- Generated validation artifacts stored as `test_cases.json` for compatibility with the original pipeline.
- Representative generic-prompt baseline examples under `experiments_data/baselines/generic_prompts/`.

## Alignment with the Paper

The repository supports the exploratory workflow described in the paper:

1. deployment metadata extraction from Kubernetes artifacts;
2. metadata-grounded prompt construction;
3. LLM-assisted generation of CLI-oriented validation artifacts;
4. qualitative inspection of generated artifacts.

The term `test_cases.json` is a legacy implementation name. In the context of the paper, these JSON files correspond to generated validation artifacts, including Kubernetes inspection commands and runtime-oriented validation procedures.

## Validation Notes

- JSON files were checked for syntactic validity.
- YAML files were checked as YAML streams, supporting Kubernetes multi-document manifests.
- Python source files were checked with `python -m compileall -q code`.
- A smoke execution was performed on a temporary copy using mock mode:

```bash
MOCK_MODE=true EXPERIMENT_VERSION=v2_1 bash ./code/experiments/run_experiment.sh
```

The smoke execution completed successfully and generated metadata, prompts, and validation artifacts.

## Double-Blind Notes

No direct author names, affiliations, institutional email addresses, local filesystem paths, `TODO`, `FIXME`, or paper-editing markers were found during the cleanup pass.
