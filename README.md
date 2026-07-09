# Metadata Is Not Enough: Kubernetes Validation Artifact Replication Package

This repository contains the implementation and replication artifacts for the VEM 2026 submission **"Metadata Is Not Enough: Characterizing Failure Modes in LLM-Generated Kubernetes Validation Artifacts"**.

The repository is intended to support double-blind review, open-science inspection, and exploratory reproducibility for the 14th Workshop on Software Visualization, Evolution and Maintenance (VEM 2026). It includes Kubernetes deployment artifacts, extracted metadata examples, prompt templates, generated prompts, generated validation artifacts, generic-prompt contrastive examples, and scripts used to execute the exploratory pipeline.

## VEM 2026 Review Scope

This package is prepared for anonymous review at VEM 2026. It follows the paper's framing as a pre-execution grounding audit of LLM-generated Kubernetes validation artifacts, not as a runtime test-effectiveness benchmark.

The package supports inspection of:

- the Kubernetes manifests used as input deployment artifacts;
- the metadata extracted from baseline and evolved deployment versions;
- the metadata-grounded prompts used to generate validation artifacts;
- the generated CLI-oriented validation artifacts;
- the lightweight operational indicators reported in the paper; and
- the representative generic-prompt examples used only as contrastive material.

No author-identifying information is intentionally included in this repository.

## Scope and Terminology

The paper refers to the generated outputs as **validation artifacts**, **CLI-oriented validation artifacts**, **Kubernetes inspection commands**, or **runtime-oriented verification procedures**. Some implementation files still use the historical name `test_cases.json` for compatibility with the original pipeline. In this repository, `test_cases.json` should be interpreted as the structured JSON file containing generated validation artifacts, including `kubectl` and `curl` commands, preconditions, execution steps, and expected observations.

All credentials, secrets, tokens, service names, and application identifiers included in the artifacts are synthetic and used only for exploratory validation scenarios.

Some examples in the paper are simplified representative artifacts used for presentation clarity. The complete replication package contains the generated artifacts for the Finsim Kubernetes deployment scenarios used in the exploratory analysis, as well as a small generic-prompt contrastive examples directory with representative generic examples discussed in the paper.

## Overview

The pipeline generates Kubernetes validation artifacts by:

1. loading baseline and evolved Kubernetes artifacts;
2. extracting architecture, infrastructure, and change metadata;
3. generating metadata-grounded prompts from templates;
4. using an LLM or deterministic mock mode to generate CLI-oriented validation artifacts;
5. storing generated prompts, metadata, and validation artifacts for inspection.

The exploratory package contains 11 deployment versions: one baseline version (`v1`) and ten evolved versions (`v2_1` to `v2_10`). These correspond to the 10 comparison scenarios reported in the paper (`v1_vs_v2_1` to `v1_vs_v2_10`).

## Repository Structure

```text
anonymous-k8s-llm-study/
├── code/                          # Source code
│   ├── metadata_extractor/         # Metadata extraction module
│   ├── test_strategist/            # Strategy/prompt planning module
│   ├── prompt_generator/           # Prompt and validation artifact generation
│   ├── llm_service/                # Hugging Face / mock LLM integration
│   ├── utils/                      # Path and JSON utilities
│   └── experiments/                # Experiment execution scripts
├── experiments_data/               # Experimental data and generated artifacts
│   ├── baselines/                  # Generic-prompt contrastive examples
│   ├── data/                       # Input Kubernetes artifacts
│   │   └── artifacts/              # v1 and v2_x YAML artifacts
│   └── experiments/                # Generated experiment outputs
│       └── v1_vs_v2_x/             # Per-version comparison directories
│           ├── artifacts/          # YAML files used in the comparison
│           ├── generated_metadata/ # Extracted metadata
│           ├── generated_prompts/  # Filled templates and generated prompts
│           └── test_cases.json     # Generated validation artifacts
└── README.md
```

## Pipeline Architecture

The system follows the exploratory workflow described in the paper.

### Stage 1: Artifact Analysis

- **Input**: baseline artifact (`v1.yaml`) and evolved artifact (`v2_x.yaml`).
- **Process**: load and parse Kubernetes YAML manifests.
- **Output**: structured artifact representations.

### Stage 2: Artifact Preprocessing

- **Input**: raw YAML artifacts.
- **Process**: normalize artifacts into a consistent format.
- **Output**: preprocessed artifact data with component specifications.

### Stage 3: Metadata Extraction

The metadata extraction module identifies:

- Kubernetes resources, including Deployments, Services, ConfigMaps, and Secrets;
- resource relationships, ports, replicas, and container information;
- configuration and environment-variable changes;
- security-related modifications;
- deployment evolution characteristics.

**Output**:

- `generated_metadata/metadata.json` with architecture, infrastructure, and change metadata;
- `generated_prompts/metadata_extractor_prompt.md` with the filled metadata extraction prompt.

### Stage 4: Prompt Construction

The prompt construction stage creates metadata-grounded prompts from the extracted deployment information.

**Output**:

- `generated_prompts/test_strategist_prompt.md` with the filled strategy prompt;
- `{timestamp}_test_prompts.json` with generated prompt objects.

### Stage 5: Validation Artifact Generation

The generation stage creates structured validation artifacts. Each artifact may contain:

- validation goal;
- preconditions;
- step-by-step instructions;
- CLI commands such as `kubectl` and `curl`;
- expected observations or oracles.

**Output**:

- `test_cases.json`, which stores the generated validation artifacts in JSON format.

## Generic Prompt Contrastive Examples

The paper discusses metadata-grounded prompts and generic prompts without deployment-specific metadata. Representative generic prompts and generated artifacts are available in:

```text
experiments_data/baselines/generic_prompts/
```

These examples intentionally omit namespaces, service names, deployment identifiers, security changes, and runtime adaptation context. They are included as contrastive examples of prompt underspecification. They are not used as a balanced quantitative benchmark, and the numerical claims in the paper are scoped to the metadata-grounded artifact corpus.

## Key Components

### Metadata Extractor (`code/metadata_extractor/metadata_extractor.py`)

Extracts metadata from Kubernetes artifacts.

Main functions include:

- `load_artifacts(path_current, path_new)`;
- `preprocess(artifacts)`;
- `identify_architecture(preprocessed)`;
- `identify_infrastructure(preprocessed)`;
- `identify_changes(preprocessed)`;
- `calculate_change_complexity(changes)`;
- `build_metadata_json(architecture, infrastructure, changes)`;
- `render_metadata_extractor_prompt(metadata, template_path)`;
- `save_outputs(metadata, prompt, output_dir, ...)`.

### Test Strategist (`code/test_strategist/test_strategist.py`)

Builds validation objectives from extracted metadata and renders the strategy prompt used to guide generation.

Main functions include:

- `load_metadata_extractor_output(metadata_path)`;
- `choose_test_objectives(metadata)`;
- `render_test_strategist_prompt(metadata, objectives, metadata_extractor_output, template_path)`;
- `save_test_strategist_output(prompt, output_dir, version_comparison)`.

### Prompt Generator (`code/prompt_generator/prompt_generator.py`)

Generates prompt objects and structured validation artifacts using the LLM client.

Main functions include:

- `generate_test_prompts(test_strategist_prompt, metadata, llm_client)`;
- `generate_test_cases(test_prompts, metadata, llm_client)`;
- `save_test_prompts(prompts, output_dir, version_comparison, metadata)`;
- `save_test_cases(test_cases, output_dir, version_comparison, metadata)`.

### LLM Service (`code/llm_service/client.py`)

Provides an abstraction for deterministic mock generation and Hugging Face inference.

Configuration:

- `HF_API_TOKEN`: Hugging Face API token, required only when `MOCK_MODE=false`.
- `MOCK_MODE`: set to `true` for deterministic mock mode or `false` for real LLM inference. The default is `true`.
- `HF_MODEL`: Hugging Face model name. The default model is `mistralai/Mixtral-8x7B-Instruct-v0.1`.

The paper reports the use of Mixtral-8x7B-Instruct-v0.1. Mock mode is included only to support deterministic local inspection without external API access.

## Experiment Structure

Each version comparison directory follows this structure:

```text
v1_vs_v2_x/
├── artifacts/
│   ├── v1.yaml
│   └── v2_x.yaml
├── generated_metadata/
│   └── metadata.json
├── generated_prompts/
│   ├── metadata_extractor_prompt.md
│   ├── test_strategist_prompt.md
│   └── {timestamp}_test_prompts.json
└── test_cases.json
```

## Validation Artifact Format

The generated JSON file follows the structure below:

```json
{
  "test_id": "unique-validation-id",
  "name": "Descriptive validation name",
  "goal": "What is being inspected or validated",
  "preconditions": [
    "Kubernetes cluster is available",
    "Application resources are deployed"
  ],
  "steps": [
    {
      "step_number": 1,
      "description": "Step description",
      "cli_command": "kubectl get deployment <name> -n default",
      "expected_output": "Expected observation"
    }
  ],
  "expected_result": "Expected validation outcome",
  "oracle": "How to interpret success or failure",
  "cli_commands": [
    "kubectl get deployment ...",
    "curl -X GET http://..."
  ]
}
```

## Running Experiments

Install dependencies first:

```bash
cd anonymous-k8s-llm-study/code
pip install -r requirements.txt
```

Return to the repository root before running the scripts:

```bash
cd ..
```

### Single Experiment

```bash
MOCK_MODE=true EXPERIMENT_VERSION=v2_1 bash ./code/experiments/run_experiment.sh
```

The script executes the pipeline for one comparison and stores outputs under:

```text
experiments_data/experiments/v1_vs_v2_1/
```

### Batch Experiments

```bash
MOCK_MODE=true bash ./code/experiments/run_batch.sh
```

This executes the pipeline for all evolved versions (`v2_1` through `v2_10`).

### Python Usage

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path('code').absolute()))

from metadata_extractor.metadata_extractor import (
    load_artifacts, preprocess, identify_architecture,
    identify_infrastructure, identify_changes, build_metadata_json
)
from test_strategist.test_strategist import (
    choose_test_objectives, render_test_strategist_prompt
)
from prompt_generator.prompt_generator import (
    generate_test_prompts, generate_test_cases
)
from llm_service.client import LLMClient

artifacts = load_artifacts(
    'experiments_data/data/artifacts/v1/finsim-v1.yaml',
    'experiments_data/data/artifacts/v2_1/finsim-v2-1.yaml'
)
preprocessed = preprocess(artifacts)
architecture = identify_architecture(preprocessed)
infrastructure = identify_infrastructure(preprocessed)
changes = identify_changes(preprocessed)
metadata = build_metadata_json(architecture, infrastructure, changes)

test_objectives = choose_test_objectives(metadata)
strategy_prompt = render_test_strategist_prompt(
    metadata=metadata,
    objectives=test_objectives,
    metadata_extractor_output=None,
    template_path='code/test_strategist/templates/test_strategist_template.md'
)

llm_client = LLMClient()
test_prompts = generate_test_prompts(strategy_prompt, metadata, llm_client)
test_cases = generate_test_cases(test_prompts, metadata, llm_client)
```

## Configuration

Main dependencies:

- `huggingface_hub` for Hugging Face inference;
- `jinja2` for prompt-template rendering;
- `pyyaml` for Kubernetes YAML parsing;
- `python-dotenv` for optional environment-variable configuration.

Default configuration file:

```text
code/experiments/configs/default.yaml
```

## Included Experimental Data

The repository includes generated outputs for 10 version comparisons:

| Version comparison | Main scenario focus | Representative components |
|---|---|---|
| `v1_vs_v2_1` | deployment adaptation | `finsim-django-v2-1` |
| `v1_vs_v2_2` | secret handling adaptation | `finsim-django-v2-2` |
| `v1_vs_v2_3` | configuration/security adaptation | `finsim-web-v2-3`, `finsim-django-v2-3` |
| `v1_vs_v2_4` | token/session handling adaptation | `finsim-web-v2-4`, `finsim-django-v2-4` |
| `v1_vs_v2_5` | functional/deployment adaptation | multiple components |
| `v1_vs_v2_6` | security/deployment adaptation | `finsim-django-v2-6` |
| `v1_vs_v2_7` | configuration/resource adaptation | multiple components |
| `v1_vs_v2_8` | integration/security adaptation | multiple components |
| `v1_vs_v2_9` | security/configuration adaptation | multiple components |
| `v1_vs_v2_10` | validation/security adaptation | multiple components |

Each comparison includes:

- input Kubernetes artifacts;
- extracted metadata;
- generated prompts;
- generated validation artifacts with CLI commands.

## Consistency with the VEM 2026 Paper

The repository supports the exploratory workflow reported in the VEM 2026 submission:

- **11 deployment versions**: `v1` plus `v2_1` to `v2_10`.
- **Metadata extraction**: stored in each `generated_metadata/metadata.json` file.
- **Prompt construction**: stored in `generated_prompts/`.
- **Generated validation artifacts**: stored in `test_cases.json` for each comparison.
- **Generic-prompt contrastive examples**: stored in `experiments_data/baselines/generic_prompts/`.
- **Qualitative inspection material**: prompts, metadata, generated artifacts, and contrastive examples are available for external review.

The package does not claim to provide a fully automated test-effectiveness evaluation. The generated artifacts were inspected using pre-execution grounding indicators: declared resource references, placeholder persistence, undeclared resource references, explicit default-namespace binding, and command type.

## Auxiliary Scripts and Metrics

The experiment scripts execute the exploratory generation pipeline and regenerate metadata, prompts, and validation artifacts. The optional `collect_metrics.py` helper is kept only for lightweight local inspection and smoke checking. Its auxiliary values are not part of the analyses reported in the paper and should not be interpreted as coverage, test effectiveness, fault-detection, or execution-success measurements.

## Notes on Secrets and Credentials

The Kubernetes artifacts intentionally include synthetic secret-like values to support security-oriented deployment evolution scenarios. These values are not real credentials and should not be used in production.

## Citation

Citation information will be added after the review process.
