# Camera-Ready Pre-Execution Audit

This directory contains the deterministic evidence used to reproduce the
descriptive indicator tables in the VEM 2026 camera-ready paper.

No Kubernetes cluster, `kubectl` binary, generated command, or HTTP request is
executed. The audit reads retained command text and paired manifests only.

## Files

- `command_evidence.csv`: one row for each of the 178 step-level command units,
  including the original command text, matched manifest names, placeholder
  triggers, undeclared FinSim-like names, namespace binding, and command tags.
- `comparison_summary.csv`: the per-comparison counts and rates reported in the
  paper.
- `summary.json`: machine-readable rules, corpus totals, and comparison
  summaries.

## Reproduce the Tables

Run from the repository root:

```bash
python3 code/analysis/extract_pre_execution_indicators.py --check
```

The command rewrites all three files deterministically and exits with a nonzero
status if any camera-ready count is not reproduced exactly.

## Units and Indicators

- A **validation file** is one retained top-level object in a comparison's
  `test_cases.json` file.
- A **command unit** is one `steps[*].cli_command` value.
- A **declared resource reference** records a lexical link to a
  `metadata.name` or `app` label value in the paired manifests.
- **Placeholder persistence** records an angle-bracket implementation marker
  or `your_app` token.
- An **undeclared resource reference** records a FinSim-like name absent from
  the paired manifests after shell variables and YAML filenames are excluded.
- **Explicit default-namespace binding** records `-n default` or
  `--namespace default` in the command text.

The indicators are not mutually exclusive. For example, a command can contain
a declared component prefix and a longer undeclared resource name. Absence of a
flag does not establish executability, semantic correctness, validation
effectiveness, or fault detection.

## Expected Totals

| Corpus element | Camera-ready value |
|---|---:|
| Deployment versions | 11 |
| Evolution comparisons | 10 |
| Validation files | 34 |
| CLI command units | 178 |
| `kubectl` tags | 136 (76.4%) |
| `curl`/`echo` tags | 44 (24.7%) |
| Declared-resource references | 138 (77.5%) |
| Placeholder-bearing commands | 8 (4.5%) |
| Undeclared-resource references | 11 (6.2%) |
| Explicit `-n default` bindings | 143 (80.3%) |

Generic-prompt examples under `experiments_data/baselines/` are not inputs to
these quantitative totals.
