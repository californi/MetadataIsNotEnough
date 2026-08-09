#!/usr/bin/env python3
"""Reproduce the camera-ready pre-execution indicator tables.

The script reads the retained ``test_cases.json`` files and their paired
Kubernetes manifests. It treats each top-level JSON object as one validation
file and each ``steps[*].cli_command`` value as one command unit. No command is
executed or repaired.

Outputs are deterministic and use only the Python standard library:

* ``analysis/command_evidence.csv``: one row per command unit;
* ``analysis/comparison_summary.csv``: counts and rates per comparison; and
* ``analysis/summary.json``: corpus totals and audit-rule descriptions.

Use ``--check`` to require exact agreement with the VEM 2026 camera-ready
tables. A mismatch exits with a non-zero status.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Iterable


EXPECTED_COMPARISONS = {
    "v1_vs_v2_1": (3, 18, 12, 2, 0, 12),
    "v1_vs_v2_2": (5, 26, 19, 0, 0, 20),
    "v1_vs_v2_3": (2, 14, 12, 4, 0, 12),
    "v1_vs_v2_4": (3, 16, 16, 0, 9, 16),
    "v1_vs_v2_5": (3, 15, 12, 1, 0, 12),
    "v1_vs_v2_6": (3, 12, 8, 0, 0, 8),
    "v1_vs_v2_7": (3, 14, 11, 0, 0, 11),
    "v1_vs_v2_8": (5, 26, 20, 0, 1, 21),
    "v1_vs_v2_9": (3, 17, 16, 1, 0, 15),
    "v1_vs_v2_10": (4, 20, 12, 0, 1, 16),
}

EXPECTED_TOTALS = {
    "deployment_versions": 11,
    "comparisons": 10,
    "validation_files": 34,
    "command_units": 178,
    "kubectl_tags": 136,
    "curl_echo_tags": 44,
    "declared_resource_refs": 138,
    "placeholder_commands": 8,
    "undeclared_resource_refs": 11,
    "explicit_default_namespace": 143,
}

MANIFEST_NAME_RE = re.compile(r"^  name:\s*['\"]?([^'\"#\s]+)")
APP_LABEL_RE = re.compile(r"^\s+app:\s*['\"]?([^'\"#\s]+)")
FINSIM_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])finsim-[A-Za-z0-9_.-]+")
PLACEHOLDER_RE = re.compile(r"<[^>\n]+>|\byour_app\b")
DEFAULT_NAMESPACE_RE = re.compile(
    r"(?:^|\s)(?:-n\s+default|--namespace(?:=|\s+)default)(?:\s|$)"
)
KUBECTL_PRIMARY_RE = re.compile(r"^\s*kubectl\b")
APP_PRIMARY_RE = re.compile(r"^\s*(?:curl|echo)\b")
APP_ANYWHERE_RE = re.compile(r"\b(?:curl|echo)\b")

EVIDENCE_FIELDS = [
    "comparison",
    "validation_file_index",
    "test_id",
    "step_index",
    "step_number",
    "command",
    "declared_resource_reference",
    "matched_declared_names",
    "placeholder_persistence",
    "placeholder_triggers",
    "undeclared_resource_reference",
    "undeclared_candidates",
    "explicit_default_namespace",
    "kubectl_tag",
    "curl_echo_tag",
]

SUMMARY_FIELDS = [
    "comparison",
    "validation_files",
    "command_units",
    "declared_resource_refs",
    "declared_rate_pct",
    "placeholder_commands",
    "placeholder_rate_pct",
    "undeclared_resource_refs",
    "undeclared_rate_pct",
    "explicit_default_namespace",
    "default_namespace_rate_pct",
    "kubectl_tags",
    "curl_echo_tags",
]


def comparison_number(path: Path) -> int:
    return int(path.name.rsplit("_", 1)[1])


def unique(values: Iterable[str]) -> list[str]:
    return sorted(set(values))


def load_declared_names(comparison_dir: Path) -> list[str]:
    """Read resource names and ``app`` label values from paired manifests.

    The retained YAML files use the same simple indentation for top-level
    ``metadata.name`` and ``app`` label values. Reading these lexical fields
    directly keeps the audit independent of a YAML parser and mirrors the
    paper's pre-execution, text-oriented checks.
    """

    names: set[str] = set()
    manifest_paths = sorted((comparison_dir / "artifacts").glob("*.yaml"))
    if len(manifest_paths) != 2:
        raise ValueError(
            f"Expected two paired manifests in {comparison_dir / 'artifacts'}"
        )

    for manifest_path in manifest_paths:
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            for pattern in (MANIFEST_NAME_RE, APP_LABEL_RE):
                match = pattern.match(line)
                if match:
                    names.add(match.group(1).rstrip(".,;:"))

    if not names:
        raise ValueError(f"No declared names found in {comparison_dir}")
    return sorted(names, key=lambda value: (-len(value), value))


def load_validation_files(comparison_dir: Path) -> list[dict[str, Any]]:
    path = comparison_dir / "test_cases.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise TypeError(f"Expected a JSON list in {path}")
    return data


def matched_declared_names(command: str, declared_names: list[str]) -> list[str]:
    """Return declared names occurring in the command text.

    Substring matching is intentional. It allows a command to retain a valid
    component-level link (for example, ``finsim-web``) while also containing a
    longer, undeclared identifier. The indicators are therefore non-exclusive.
    """

    return [name for name in declared_names if name in command]


def placeholder_triggers(command: str) -> list[str]:
    return unique(match.group(0) for match in PLACEHOLDER_RE.finditer(command))


def undeclared_candidates(command: str, declared_names: list[str]) -> list[str]:
    """Return FinSim-like names absent from the paired manifests.

    Shell variables and YAML filenames are excluded, matching the camera-ready
    definition. An undeclared longer identifier can coexist with a declared
    component prefix in the same command.
    """

    candidates: list[str] = []
    declared = set(declared_names)
    for match in FINSIM_TOKEN_RE.finditer(command):
        candidate = match.group(0).rstrip(".,;:")
        prefix = command[max(0, match.start() - 2) : match.start()]
        suffix = command[match.end() : match.end() + 2]

        if prefix.endswith("$") or prefix.endswith("${"):
            continue
        if suffix.startswith("="):
            continue
        if candidate.endswith((".yaml", ".yml", "-pod", "_pod")):
            continue
        if candidate not in declared:
            candidates.append(candidate)

    return unique(candidates)


def classify_command(
    comparison: str,
    validation_file_index: int,
    validation_file: dict[str, Any],
    step_index: int,
    step: dict[str, Any],
    declared_names: list[str],
) -> dict[str, Any]:
    command = step.get("cli_command")
    if not isinstance(command, str) or not command.strip():
        raise ValueError(
            f"Missing cli_command in {comparison}, file {validation_file_index}, "
            f"step {step_index}"
        )

    declared_matches = matched_declared_names(command, declared_names)
    placeholders = placeholder_triggers(command)
    undeclared = undeclared_candidates(command, declared_names)
    kubectl_tag = bool(KUBECTL_PRIMARY_RE.search(command))
    curl_echo_tag = bool(APP_PRIMARY_RE.search(command)) or (
        kubectl_tag and bool(APP_ANYWHERE_RE.search(command))
    )

    return {
        "comparison": comparison,
        "validation_file_index": validation_file_index,
        "test_id": validation_file.get("test_id", ""),
        "step_index": step_index,
        "step_number": step.get("step_number", step_index),
        "command": command,
        "declared_resource_reference": int(bool(declared_matches)),
        "matched_declared_names": "|".join(declared_matches),
        "placeholder_persistence": int(bool(placeholders)),
        "placeholder_triggers": "|".join(placeholders),
        "undeclared_resource_reference": int(bool(undeclared)),
        "undeclared_candidates": "|".join(undeclared),
        "explicit_default_namespace": int(bool(DEFAULT_NAMESPACE_RE.search(command))),
        "kubectl_tag": int(kubectl_tag),
        "curl_echo_tag": int(curl_echo_tag),
    }


def extract(repo_root: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    experiments_dir = repo_root / "experiments_data" / "experiments"
    comparison_dirs = sorted(
        experiments_dir.glob("v1_vs_v2_*"), key=comparison_number
    )
    if len(comparison_dirs) != 10:
        raise ValueError(f"Expected 10 comparisons in {experiments_dir}")

    evidence: list[dict[str, Any]] = []
    comparison_file_counts: dict[str, int] = {}

    for comparison_dir in comparison_dirs:
        comparison = comparison_dir.name
        declared_names = load_declared_names(comparison_dir)
        validation_files = load_validation_files(comparison_dir)
        comparison_file_counts[comparison] = len(validation_files)

        for file_index, validation_file in enumerate(validation_files, start=1):
            steps = validation_file.get("steps", [])
            if not isinstance(steps, list):
                raise TypeError(f"Expected steps list in {comparison}, file {file_index}")
            for step_index, step in enumerate(steps, start=1):
                evidence.append(
                    classify_command(
                        comparison,
                        file_index,
                        validation_file,
                        step_index,
                        step,
                        declared_names,
                    )
                )

    summaries: list[dict[str, Any]] = []
    for comparison_dir in comparison_dirs:
        comparison = comparison_dir.name
        rows = [row for row in evidence if row["comparison"] == comparison]
        command_units = len(rows)

        def count(field: str) -> int:
            return sum(int(row[field]) for row in rows)

        def rate(value: int) -> float:
            percentage = Decimal(100 * value) / Decimal(command_units)
            return float(percentage.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

        declared = count("declared_resource_reference")
        placeholders = count("placeholder_persistence")
        undeclared = count("undeclared_resource_reference")
        default_namespace = count("explicit_default_namespace")
        summaries.append(
            {
                "comparison": comparison,
                "validation_files": comparison_file_counts[comparison],
                "command_units": command_units,
                "declared_resource_refs": declared,
                "declared_rate_pct": rate(declared),
                "placeholder_commands": placeholders,
                "placeholder_rate_pct": rate(placeholders),
                "undeclared_resource_refs": undeclared,
                "undeclared_rate_pct": rate(undeclared),
                "explicit_default_namespace": default_namespace,
                "default_namespace_rate_pct": rate(default_namespace),
                "kubectl_tags": count("kubectl_tag"),
                "curl_echo_tags": count("curl_echo_tag"),
            }
        )

    return evidence, summaries


def totals_from(
    evidence: list[dict[str, Any]], summaries: list[dict[str, Any]]
) -> dict[str, int]:
    totals = Counter()
    totals["deployment_versions"] = 11
    totals["comparisons"] = len(summaries)
    totals["validation_files"] = sum(row["validation_files"] for row in summaries)
    totals["command_units"] = len(evidence)
    totals["kubectl_tags"] = sum(row["kubectl_tag"] for row in evidence)
    totals["curl_echo_tags"] = sum(row["curl_echo_tag"] for row in evidence)
    totals["declared_resource_refs"] = sum(
        row["declared_resource_reference"] for row in evidence
    )
    totals["placeholder_commands"] = sum(
        row["placeholder_persistence"] for row in evidence
    )
    totals["undeclared_resource_refs"] = sum(
        row["undeclared_resource_reference"] for row in evidence
    )
    totals["explicit_default_namespace"] = sum(
        row["explicit_default_namespace"] for row in evidence
    )
    return dict(totals)


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_outputs(
    output_dir: Path,
    evidence: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
    totals: dict[str, int],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / "command_evidence.csv", evidence, EVIDENCE_FIELDS)
    write_csv(output_dir / "comparison_summary.csv", summaries, SUMMARY_FIELDS)

    summary = {
        "study": {
            "paper_title": (
                "Metadata Is Not Enough: Characterizing Pre-Execution Issues in "
                "Mixtral-Generated Kubernetes Validation Commands"
            ),
            "venue": "VEM 2026",
            "analysis_scope": "descriptive pre-execution audit",
        },
        "units": {
            "validation_file": "one retained top-level generated artifact",
            "command_unit": "one steps[*].cli_command value",
        },
        "rules": {
            "declared_resource_reference": (
                "command contains a metadata.name or app-label value from the paired manifests"
            ),
            "placeholder_persistence": (
                "command contains an angle-bracket marker or the token your_app"
            ),
            "undeclared_resource_reference": (
                "command contains a FinSim-like identifier absent from the paired manifests, "
                "excluding shell variables and YAML filenames"
            ),
            "explicit_default_namespace": (
                "command contains -n default or --namespace default"
            ),
            "kubectl_tag": "the primary command begins with kubectl",
            "curl_echo_tag": (
                "the primary command begins with curl/echo, or a kubectl-primary command "
                "invokes curl/echo"
            ),
        },
        "totals": totals,
        "comparisons": summaries,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def check_alignment(
    summaries: list[dict[str, Any]], totals: dict[str, int]
) -> list[str]:
    errors: list[str] = []
    actual_comparisons = {
        row["comparison"]: (
            row["validation_files"],
            row["command_units"],
            row["declared_resource_refs"],
            row["placeholder_commands"],
            row["undeclared_resource_refs"],
            row["explicit_default_namespace"],
        )
        for row in summaries
    }

    for comparison, expected in EXPECTED_COMPARISONS.items():
        actual = actual_comparisons.get(comparison)
        if actual != expected:
            errors.append(f"{comparison}: expected {expected}, found {actual}")

    for key, expected in EXPECTED_TOTALS.items():
        actual = totals.get(key)
        if actual != expected:
            errors.append(f"total {key}: expected {expected}, found {actual}")
    return errors


def parse_args() -> argparse.Namespace:
    default_repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=default_repo_root,
        help="Repository root (default: inferred from this script)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory (default: <repo-root>/analysis)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail unless all camera-ready counts are reproduced exactly",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = args.repo_root.resolve()
    output_dir = (args.output_dir or repo_root / "analysis").resolve()

    evidence, summaries = extract(repo_root)
    totals = totals_from(evidence, summaries)
    write_outputs(output_dir, evidence, summaries, totals)

    if args.check:
        errors = check_alignment(summaries, totals)
        if errors:
            print("[FAIL] Camera-ready alignment check failed:")
            for error in errors:
                print(f"  - {error}")
            return 1
        print("[OK] All camera-ready counts reproduced exactly.")

    print(f"[OK] Wrote {len(evidence)} command rows to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
