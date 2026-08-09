# Generic Prompt Contrastive Examples

This directory contains representative generic prompts and generated artifacts used as qualitative contrastive examples in the VEM 2026 camera-ready paper **"Metadata Is Not Enough: Characterizing Pre-Execution Issues in Mixtral-Generated Kubernetes Validation Commands."**

These prompts intentionally omit deployment-specific metadata such as namespaces, service names, deployment identifiers, security changes, and runtime adaptation context. They document how underspecified prompts can lead to generalized Kubernetes assumptions, default namespace usage, placeholder persistence, and limited deployment contextualization.

The examples in this directory are representative contrastive artifacts. They are not a complete execution benchmark, a quota-balanced quantitative baseline, or inputs to the numerical indicators reported in the paper. All camera-ready counts are derived from the metadata-grounded corpus under `experiments_data/experiments/` by `code/analysis/extract_pre_execution_indicators.py`.
