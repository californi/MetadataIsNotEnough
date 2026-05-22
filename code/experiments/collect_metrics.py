#!/usr/bin/env python3
"""
Auxiliary smoke-check metrics for local repository inspection.

These values are not used as evidence in the paper and should not be
interpreted as test coverage, fault-detection, execution-success, or
validation-effectiveness measurements.
"""
import json
import os
import argparse
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime


def collect_coverage_proxy(metadata_path: Path) -> Dict[str, Any]:
    """Calculate a lightweight structural proxy for local inspection only."""
    with open(metadata_path, 'r') as f:
        metadata = json.load(f)
    
    changes = metadata.get('changes', {})
    endpoints = metadata.get('architecture', {}).get('endpoints', [])
    
    # Coverage proxy: how many changes are covered by tests
    total_changes = len(changes.get('summary', []))
    endpoints_count = len(endpoints)
    
    return {
        'total_changes': total_changes,
        'endpoints_covered': endpoints_count,
        'coverage_proxy': endpoints_count / max(total_changes, 1)
    }


def calculate_cost(tokens_used: int, model: str = "mock") -> float:
    """Calculate estimated cost (mock returns 0)"""
    if model.startswith('mock'):
        return 0.0
    
    # Real API cost estimation is outside the scope of this replication package.
    return 0.0


def calculate_relevance(tests: List[Dict[str, Any]], changes: Dict[str, Any]) -> float:
    """Calculate a lightweight relevance proxy for local inspection only."""
    if not tests:
        return 0.0
    
    # Simple relevance: tests exist for changes
    change_summary = changes.get('summary', [])
    return min(len(tests) / max(len(change_summary), 1), 1.0)


def collect_last_run_metrics(output_dir: Path = None) -> Dict[str, Any]:
    """Collect lightweight metrics from the latest generated validation artifacts."""
    experiment_version = os.getenv('EXPERIMENT_VERSION', 'v2_1')
    version_comparison = experiment_version if experiment_version.startswith('v1_vs_') else f'v1_vs_{experiment_version}'
    experiment_base = Path('experiments_data/experiments') / version_comparison

    response_path = experiment_base / 'test_cases.json'
    if not response_path.exists():
        return {
            'error': f'No generated validation artifact file found: {response_path}',
            'timestamp': datetime.now().isoformat()
        }

    with open(response_path, 'r') as f:
        response_data = json.load(f)

    metadata_path = experiment_base / 'generated_metadata' / 'metadata.json'
    metadata = {}
    if metadata_path.exists():
        with open(metadata_path, 'r') as f:
            metadata = json.load(f)

    tests = response_data if isinstance(response_data, list) else [response_data]

    metrics = {
        'timestamp': datetime.now().isoformat(),
        'run_id': version_comparison,
        'artifact_file': str(response_path),
        'coverage': collect_coverage_proxy(metadata_path) if metadata else {},
        'cost': calculate_cost(len(str(response_data).split())),
        'relevance': calculate_relevance(tests, metadata.get('changes', {})),
        'test_count': len(tests)
    }

    return metrics


def aggregate_metrics(output_dir: Path = Path('logs')) -> Dict[str, Any]:
    """Aggregate metrics across multiple runs"""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    metrics_file = output_dir / 'metrics.json'
    
    if not metrics_file.exists():
        return {
            'error': 'No metrics file found',
            'timestamp': datetime.now().isoformat()
        }
    
    with open(metrics_file, 'r') as f:
        all_metrics = json.load(f)
    
    if isinstance(all_metrics, list):
        # Aggregate
        total_runs = len(all_metrics)
        avg_coverage = sum(m.get('coverage', {}).get('coverage_proxy', 0) for m in all_metrics) / max(total_runs, 1)
        avg_relevance = sum(m.get('relevance', 0) for m in all_metrics) / max(total_runs, 1)
        total_cost = sum(m.get('cost', 0) for m in all_metrics)
        total_tests = sum(m.get('test_count', 0) for m in all_metrics)
        
        return {
            'timestamp': datetime.now().isoformat(),
            'total_runs': total_runs,
            'average_coverage': avg_coverage,
            'average_relevance': avg_relevance,
            'total_cost': total_cost,
            'total_tests': total_tests
        }
    else:
        return all_metrics


def main():
    parser = argparse.ArgumentParser(description='Collect experiment metrics')
    parser.add_argument('--last-run', action='store_true', help='Collect metrics from last run')
    parser.add_argument('--aggregate', action='store_true', help='Aggregate metrics across runs')
    parser.add_argument('--output', type=str, default='logs/metrics.json', help='Output file path')
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    if args.aggregate:
        metrics = aggregate_metrics()
    else:
        metrics = collect_last_run_metrics()
    
    # Save metrics
    with open(output_path, 'w') as f:
        json.dump(metrics, f, indent=2, default=str)
    
    print(f"[OK] Metrics saved to: {output_path}")
    print(json.dumps(metrics, indent=2, default=str))


if __name__ == '__main__':
    main()



