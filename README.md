# Metadata Is Not Enough: VEM 2026 Replication Package

This repository accompanies the VEM 2026 camera-ready paper **"Metadata Is Not Enough: Characterizing Pre-Execution Issues in Mixtral-Generated Kubernetes Validation Commands."**

It supports open-science inspection and exploratory reproducibility for the 14th Workshop on Software Visualization, Evolution and Maintenance (VEM 2026). The package includes prepared Kubernetes manifests, extracted metadata, filled prompt templates, retained Mixtral-generated validation artifacts, qualitative generic-prompt examples, the generation pipeline, and the deterministic command-level evidence used in the paper.

## Paper and Authors

- Bento Rafael Siqueira, Federal University of Lavras — `bento.siqueira@ufla.br`
- Samira Santos da Silva, Federal University of Lavras — `samirasilva@ufla.br`
- Johnatan Alves Oliveira, Federal University of Lavras — `johnatan.oliveira@ufla.br`
- Juka Gonçalves, Federal University of Lavras — `juka.goncalves@estudante.ufla.br`
- Maria Júlia Pedroso Pimenta, Federal University of Lavras — `maria.pimenta3@estudante.ufla.br`
- Fabiano Cutigi Ferrari, Federal University of São Carlos — `fcferrari@ufscar.br`

## Camera-Ready Scope

The paper reports a descriptive pre-execution audit of Mixtral-generated Kubernetes validation commands. It is not a runtime test-effectiveness benchmark and does not claim that metadata grounding outperforms generic prompting.

The package supports inspection of:

- the Kubernetes manifests used as input deployment artifacts;
- the metadata extracted from baseline and evolved deployment versions;
- the metadata-grounded prompts used to generate validation artifacts;
- the generated CLI-oriented validation artifacts;
- the lightweight operational indicators reported in the paper; and
- the representative generic-prompt examples used only as contrastive material; and
- the deterministic indicator extractor and per-command evidence table supporting the camera-ready counts.

The three research questions concern declared-resource references (RQ1), selected pre-execution issues and environment bindings (RQ2), and how those indicators vary across deployment-evolution comparisons (RQ3).

## Camera-Ready Results at a Glance

The quantitative corpus contains 34 retained validation files and 178 step-level CLI command units from 10 FinSim evolution comparisons.

| Indicator | Count | Rate |
|---|---:|---:|
| Commands with a declared-resource reference | 138 | 77.5% |
| Commands tagged with `kubectl` | 136 | 76.4% |
| Commands tagged with `curl`/`echo` | 44 | 24.7% |
| Commands with unresolved placeholders | 8 | 4.5% |
| Commands with undeclared-resource references | 11 | 6.2% |
| Commands with explicit `-n default` | 143 | 80.3% |

Nine of the 11 undeclared-reference occurrences are concentrated in `v1_vs_v2_4`. The default namespace is correct for the inspected manifests, so explicit `-n default` is treated as a concrete environment binding rather than an error. Because no generated command was executed, these values do not establish executability, validation effectiveness, or fault detection.

## Scope and Terminology

The paper refers to the generated outputs as **validation artifacts**, **CLI-oriented validation artifacts**, **Kubernetes inspection commands**, or **runtime-oriented verification procedures**. Some implementation files still use the historical name `test_cases.json` for compatibility with the original pipeline. In this repository, `test_cases.json` should be interpreted as the structured JSON file containing generated validation artifacts, including `kubectl` and `curl` commands, preconditions, execution steps, and expected observations.

All credentials, secrets, tokens, service names, and application identifiers included in the artifacts are synthetic and used only for exploratory validation scenarios.

Some examples in the paper are simplified representative artifacts used for presentation clarity. The complete replication package contains the generated artifacts for the FinSim Kubernetes deployment scenarios used in the exploratory analysis, as well as a small generic-prompt contrastive examples directory with representative generic examples discussed in the paper.

## Overview

The pipeline generates Kubernetes validation artifacts by:

1. loading baseline and evolved Kubernetes artifacts;
2. extracting architecture, infrastructure, and change metadata;
3. generating metadata-grounded prompts from templates;
4. using an LLM or deterministic mock mode to generate CLI-oriented validation artifacts;
5. storing generated prompts, metadata, and validation artifacts for inspection.

The exploratory package contains 11 deployment versions: one baseline version (`v1`) and ten evolved versions (`v2_1` to `v2_10`). These correspond to the 10 comparison scenarios reported in the paper (`v1_vs_v2_1` to `v1_vs_v2_10`).

FinSim is a financial microservice application maintained by Carnegie Mellon University's Software Engineering Institute. The study prepared Kubernetes manifests from source snapshot [`4d7b10838a982d72e4cec74db7ddc5da98681350`](https://github.com/cmu-sei/finsim/tree/4d7b10838a982d72e4cec74db7ddc5da98681350).

## Repository Structure

```text
metadata-is-not-enough-vem2026/
├── analysis/                       # Camera-ready evidence and summary tables
│   ├── command_evidence.csv        # One row per command unit
│   ├── comparison_summary.csv      # Counts/rates per comparison
│   ├── summary.json                # Machine-readable totals and rules
│   └── README.md                   # Audit scope and reproduction notes
├── code/                           # Source code
│   ├── analysis/                   # Deterministic indicator extractor
│   ├── metadata_extractor/         # Metadata extraction module
│   ├── test_strategist/            # Strategy/prompt planning module
│   ├── prompt_generator/           # Prompt and validation artifact generation
│   ├── llm_service/                # Hugging Face / mock LLM integration
│   ├── utils/                      # Path and JSON utilities
│   └── experiments/                # Experiment execution scripts
├── experiments_data/               # Experimental data and generated artifacts
│   ├── baselines/                  # Qualitative generic-prompt examples
│   ├── data/artifacts/             # v1 and v2_x Kubernetes manifests
│   └── experiments/v1_vs_v2_x/     # Retained comparison outputs
│       ├── artifacts/              # Paired YAML files
│       ├── generated_metadata/     # Extracted metadata
│       ├── generated_prompts/      # Filled templates and generated prompts
│       └── test_cases.json         # Retained validation artifacts
├── CITATION.cff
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

### Stage 6: Camera-Ready Pre-Execution Audit

The deterministic audit script reads each retained `steps[*].cli_command`, compares lexical resource references with the paired manifests, and records placeholder persistence, undeclared FinSim-like names, explicit namespace binding, and command tags. It does not execute or repair commands.

**Command**:

```bash
python3 code/analysis/extract_pre_execution_indicators.py --check
```

**Output**:

- `analysis/command_evidence.csv` with one row per command unit;
- `analysis/comparison_summary.csv` with the paper's per-comparison table; and
- `analysis/summary.json` with machine-readable rules and totals.

The `--check` option exits with a nonzero status if any camera-ready count is not reproduced exactly.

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

The paper reports the use of Mixtral-8x7B-Instruct-v0.1 through the Hugging Face inference API with temperature 0.7, maximum output length 2,000 tokens, and recorded seeds 1, 2, and 3. Mock mode is included only to support deterministic local inspection without external API access; it is not an evaluation of model quality.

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

## Reproducing the Camera-Ready Artifact

### Verify the Reported Tables

The camera-ready audit uses only the Python standard library:

```bash
python3 code/analysis/extract_pre_execution_indicators.py --check
```

A successful run prints:

```text
[OK] All camera-ready counts reproduced exactly.
[OK] Wrote 178 command rows to .../analysis
```

### Regenerate Pipeline Outputs

Create an isolated environment and install the generation-pipeline dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r code/requirements.txt
```

Mock mode is intended for deterministic smoke checking of the pipeline. It does not recreate the retained Mixtral corpus or evaluate model quality. Running with `MOCK_MODE=false` requires a Hugging Face token and may produce different model outputs as hosted inference services evolve.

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

This executes the pipeline for all evolved versions (`v2_1` through `v2_10`). Use a copy of the repository if you want to preserve the retained camera-ready outputs unchanged.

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
- `pyyaml` for Kubernetes YAML parsing.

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

## Alignment with the Camera-Ready Paper

The retained data and deterministic audit reproduce the paper's per-comparison table:

| Comparison | Files | Commands | Declared n (%) | Placeholder n (%) | Undeclared n (%) | `-n default` n (%) |
|---|---:|---:|---:|---:|---:|---:|
| `v1_vs_v2_1` | 3 | 18 | 12 (66.7) | 2 (11.1) | 0 (0.0) | 12 (66.7) |
| `v1_vs_v2_2` | 5 | 26 | 19 (73.1) | 0 (0.0) | 0 (0.0) | 20 (76.9) |
| `v1_vs_v2_3` | 2 | 14 | 12 (85.7) | 4 (28.6) | 0 (0.0) | 12 (85.7) |
| `v1_vs_v2_4` | 3 | 16 | 16 (100.0) | 0 (0.0) | 9 (56.3) | 16 (100.0) |
| `v1_vs_v2_5` | 3 | 15 | 12 (80.0) | 1 (6.7) | 0 (0.0) | 12 (80.0) |
| `v1_vs_v2_6` | 3 | 12 | 8 (66.7) | 0 (0.0) | 0 (0.0) | 8 (66.7) |
| `v1_vs_v2_7` | 3 | 14 | 11 (78.6) | 0 (0.0) | 0 (0.0) | 11 (78.6) |
| `v1_vs_v2_8` | 5 | 26 | 20 (76.9) | 0 (0.0) | 1 (3.8) | 21 (80.8) |
| `v1_vs_v2_9` | 3 | 17 | 16 (94.1) | 1 (5.9) | 0 (0.0) | 15 (88.2) |
| `v1_vs_v2_10` | 4 | 20 | 12 (60.0) | 0 (0.0) | 1 (5.0) | 16 (80.0) |
| **Total** | **34** | **178** | **138 (77.5)** | **8 (4.5)** | **11 (6.2)** | **143 (80.3)** |

Traceability links each table row to:

1. the paired manifests under `experiments_data/experiments/<comparison>/artifacts/`;
2. extracted metadata and filled prompts under the same comparison directory;
3. the original command in `test_cases.json`; and
4. the matched name or trigger recorded in `analysis/command_evidence.csv`.

The generic-prompt examples are qualitative contrastive material only. They are not a quota-balanced baseline and are not included in the quantitative table.

## Auxiliary Scripts and Metrics

The experiment scripts execute the exploratory generation pipeline and regenerate metadata, prompts, and validation artifacts. The optional `collect_metrics.py` helper is kept only for lightweight local inspection and smoke checking. Its auxiliary values are not part of the analyses reported in the paper and should not be interpreted as coverage, test effectiveness, fault-detection, or execution-success measurements.

## Notes on Secrets and Credentials

The Kubernetes artifacts intentionally include synthetic secret-like values to support security-oriented deployment evolution scenarios. These values are not real credentials and should not be used in production.

## Citation

Until proceedings metadata and a DOI are available, cite the camera-ready paper as:

```bibtex
@inproceedings{siqueira2026metadata,
  title     = {Metadata Is Not Enough: Characterizing Pre-Execution Issues in
               Mixtral-Generated Kubernetes Validation Commands},
  author    = {Siqueira, Bento Rafael and Silva, Samira Santos da and
               Oliveira, Johnatan Alves and Gonçalves, Juka and
               Pimenta, Maria Júlia Pedroso and Ferrari, Fabiano Cutigi},
  booktitle = {Proceedings of the 14th Workshop on Software Visualization,
               Evolution and Maintenance (VEM 2026)},
  year      = {2026},
  address   = {São Paulo, SP, Brazil}
}
```

Machine-readable metadata is provided in `CITATION.cff`. Add the proceedings DOI to both citation records when it becomes available.
