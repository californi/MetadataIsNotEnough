"""
Utility functions for determining experiment paths based on version comparison.
Ensures all outputs are saved in the organized structure: experiments/v1_vs_v2_x/
"""

from pathlib import Path
from typing import Optional
import re
import os


def detect_version_from_artifact_path(artifact_path: str) -> Optional[str]:
    """
    Detect version from artifact file path.
    
    Args:
        artifact_path: Path to artifact file (e.g., 'data/artifacts/v2_1/finsim-v2-1.yaml')
        
    Returns:
        Version string (e.g., 'v2_1') or None
    """
    # Try to extract version from path
    patterns = [
        r'v2_(\d+)',  # v2_1, v2_10, etc.
        r'v(\d+)_(\d+)',  # v1_0, v2_1, etc.
        r'finsim-v(\d+)-(\d+)',  # finsim-v2-1.yaml
    ]
    
    for pattern in patterns:
        match = re.search(pattern, artifact_path)
        if match:
            if len(match.groups()) == 1:
                return f"v2_{match.group(1)}"
            elif len(match.groups()) == 2:
                return f"v2_{match.group(2)}"
    
    return None


def get_experiment_base_path(version_comparison: Optional[str] = None, 
                             current_artifact: Optional[str] = None,
                             new_artifact: Optional[str] = None,
                             base_dir: Optional[Path] = None) -> Path:
    """
    Get the base path for experiment outputs based on version comparison.
    
    Args:
        version_comparison: Explicit version comparison (e.g., 'v1_vs_v2_1')
        current_artifact: Path to current/baseline artifact
        new_artifact: Path to new/evolved artifact
        base_dir: Base directory for experiments (default: 'experiments_data/experiments')
        
    Returns:
        Path to experiment directory (e.g., 'experiments_data/experiments/v1_vs_v2_1/')
    """
    # Determine base directory
    if base_dir is None:
        # Try to detect from current working directory or script location
        cwd = Path.cwd()
        
        # Default repository layout used by the replication package.
        if 'experiment_v2' in str(cwd):
            base_dir = Path('experiments')
        else:
            base_dir = Path('experiments_data/experiments')
    
    # If explicit version comparison provided, use it
    if version_comparison:
        return base_dir / version_comparison
    
    # Try to detect from artifact paths
    if new_artifact:
        v2_version = detect_version_from_artifact_path(new_artifact)
        if v2_version:
            return base_dir / f'v1_vs_{v2_version}'
    
    if current_artifact:
        v1_version = detect_version_from_artifact_path(current_artifact)
        if v1_version and v1_version == 'v1':
            # Try to get v2 from new_artifact
            if new_artifact:
                v2_version = detect_version_from_artifact_path(new_artifact)
                if v2_version:
                    return base_dir / f'v1_vs_{v2_version}'
    
    # Fallback: use environment variable or default
    exp_version = os.getenv('EXPERIMENT_VERSION', None)
    if exp_version:
        return base_dir / f'v1_vs_{exp_version}'
    
    # Default fallback
    return base_dir / 'v1_vs_v2_1'


def get_metadata_path(experiment_base: Path) -> Path:
    """Get path for metadata.json"""
    return experiment_base / 'generated_metadata' / 'metadata.json'


def get_prompts_dir(experiment_base: Path) -> Path:
    """Get directory for prompts"""
    return experiment_base / 'generated_prompts'


def get_test_cases_path(experiment_base: Path, timestamp: Optional[str] = None) -> Path:
    """
    Get path for generated validation artifacts.
    
    Args:
        experiment_base: Base experiment path
        timestamp: Optional timestamp for versioned file
        
    Returns:
        Path to test_cases.json (legacy filename for generated validation artifacts)
    """
    if timestamp:
        return experiment_base / f'{timestamp}_test_cases.json'
    return experiment_base / 'test_cases.json'


def ensure_experiment_structure(experiment_base: Path):
    """Ensure all required directories exist"""
    (experiment_base / 'artifacts').mkdir(parents=True, exist_ok=True)
    (experiment_base / 'generated_metadata').mkdir(parents=True, exist_ok=True)
    (experiment_base / 'generated_prompts').mkdir(parents=True, exist_ok=True)

