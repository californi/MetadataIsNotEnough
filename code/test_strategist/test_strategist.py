from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List, Optional
import json
from datetime import datetime
from jinja2 import Template
import os
import shutil
import logging

logger = logging.getLogger(__name__)


@dataclass
class TestObjective:
    """Test objective category"""
    category: str
    description: str
    priority: str = "medium"


def load_metadata_extractor_output(metadata_path: str) -> Dict[str, Any]:
    """
    Load metadata extractor output.
    
    Args:
        metadata_path: Path to metadata.json
        
    Returns:
        Metadata dictionary
    """
    with open(metadata_path, 'r') as f:
        metadata = json.load(f)
    return metadata


def choose_test_objectives(metadata: Dict[str, Any]) -> List[TestObjective]:
    """
    Choose test objectives/categories based on metadata.
    
    Args:
        metadata: Metadata extractor output
        
    Returns:
        List of test objectives
    """
    objectives = []
    
    # Check for API changes
    changes = metadata.get('changes', {})
    if changes.get('summary', []):
        objectives.append(TestObjective(
            category="API Contract",
            description="Test API contract changes and new endpoints",
            priority="high"
        ))
    
    # Check for infrastructure changes
    infra = metadata.get('infrastructure', {})
    replicas = infra.get('replicas', [])
    for replica_info in replicas:
        if replica_info.get('replicas', 1) > 1:
            objectives.append(TestObjective(
                category="Functional",
                description="Test functionality across multiple replicas",
                priority="high"
            ))
    
    # Check for resource changes
    resources = infra.get('resources', [])
    if resources:
        objectives.append(TestObjective(
            category="Performance Smoke",
            description="Basic performance smoke tests",
            priority="medium"
        ))
    
    # Default objectives
    if not objectives:
        objectives.append(TestObjective(
            category="Functional",
            description="Basic functional testing",
            priority="high"
        ))
    
    return objectives


def render_test_strategist_prompt(
    metadata: Dict[str, Any],
    objectives: List[TestObjective],
    metadata_extractor_output: Optional[str],
    template_path: str
) -> str:
    """
    Render test strategist prompt using Jinja2 template.
    
    Args:
        metadata: Metadata extractor output
        objectives: Test objectives
        metadata_extractor_output: Optional metadata extractor LLM output
        template_path: Path to Jinja2 template
        
    Returns:
        Rendered prompt string
    """
    with open(template_path, 'r') as f:
        template_content = f.read()
    
    template = Template(template_content)
    
    # Format recommendations
    recommendations = []
    for obj in objectives:
        recommendations.append({
            'category': obj.category,
            'description': obj.description,
            'priority': obj.priority
        })
    
    rendered = template.render(
        recommendations=recommendations,
        metadata=metadata,
        metadata_extractor_output=metadata_extractor_output or "No metadata extractor output provided"
    )
    
    return rendered


def save_test_strategist_output(prompt: str, output_dir: Path, 
                                version_comparison: Optional[str] = None):
    """
    Save test strategist prompt to file in organized experiment structure.
    
    Args:
        prompt: Rendered prompt
        output_dir: Legacy output directory (for backward compatibility)
        version_comparison: Optional version comparison (e.g., 'v1_vs_v2_1')
    """
    import sys
    from pathlib import Path as PathType
    sys.path.insert(0, str(PathType(__file__).parent.parent))
    from utils.experiment_paths import (
        get_experiment_base_path, 
        get_prompts_dir,
        ensure_experiment_structure
    )
    
    experiment_base = get_experiment_base_path(version_comparison=version_comparison)
    ensure_experiment_structure(experiment_base)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    prompts_dir = get_prompts_dir(experiment_base)
    
    # Backup and remove old test strategist prompts (keep only latest)
    old_files = list(prompts_dir.glob('*_test_strategist.md'))
    if old_files:
        # Create backup directory with timestamp
        backup_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_base = Path('backup') / 'old_executions' / experiment_base.name
        backup_dir = backup_base / backup_timestamp / 'prompts'
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        for old_file in old_files:
            try:
                # Copy to backup
                backup_path = backup_dir / old_file.name
                shutil.copy2(old_file, backup_path)
                # Remove original
                old_file.unlink()
            except Exception as e:
                logger.warning(f"Error backing up {old_file.name}: {e}")
    
    prompt_path = prompts_dir / f'{timestamp}_test_strategist.md'
    with open(prompt_path, 'w') as f:
        f.write(prompt)
    
    # Also save the filled prompt as a natural language file (main prompt)
    main_prompt_path = prompts_dir / 'test_strategist_prompt.md'
    with open(main_prompt_path, 'w') as f:
        f.write(prompt)
    
    # Ensure template is in code directory
    code_template_dir = Path(__file__).parent / 'templates'
    code_template_dir.mkdir(exist_ok=True)
    template_dest = code_template_dir / 'test_strategist_template.md'
    
    # Get template from experiment_v2 or create default
    exp_v2_template = Path('experiment_v2/test_strategist/templates/test_strategist_template.md')
    if exp_v2_template.exists() and not template_dest.exists():
        shutil.copy2(exp_v2_template, template_dest)
    elif not template_dest.exists():
        # Create default template
        with open(template_dest, 'w') as f:
            f.write("""# Test Strategist Prompt Template

## GIVEN RECOMMENDATIONS

{{ metadata_extractor_output }}

## METADATA

{{ metadata }}

## OBJECTIVES

{% for obj in recommendations %}
- **{{ obj.category }}**: {{ obj.description }} (Priority: {{ obj.priority }})
{% endfor %}

## TASK

Based on the recommendations above and the metadata provided, derive a compact TEST PLAN.
For each test: goal, preconditions, steps, oracle.

Output as JSON list with fields [id, goal, steps, oracle].
""")
    
    return prompt_path


if __name__ == '__main__':
    import sys
    
    # Load environment variables from .env if available
    try:
        from load_env import load_env_file
        load_env_file()
    except ImportError:
        pass
    
    # Default paths used by the replication package
    experiment_version = os.getenv('EXPERIMENT_VERSION', 'v2_1')
    version_comparison = experiment_version if experiment_version.startswith('v1_vs_') else f'v1_vs_{experiment_version}'
    metadata_path = Path('experiments_data/experiments') / version_comparison / 'generated_metadata' / 'metadata.json'
    template_path = Path('code/test_strategist/templates/test_strategist_template.md')
    output_dir = Path('experiments_data/experiments') / version_comparison / 'generated_prompts'

    if not metadata_path.exists():
        raise FileNotFoundError(f"Metadata file not found: {metadata_path}")
    
    # Load metadata extractor output
    metadata = load_metadata_extractor_output(str(metadata_path))
    
    # Choose objectives
    objectives = choose_test_objectives(metadata)
    
    # Render prompt
    prompt = render_test_strategist_prompt(
        metadata,
        objectives,
        metadata_extractor_output=None,
        template_path=str(template_path)
    )
    
    # Save output
    prompt_path = save_test_strategist_output(prompt, output_dir, version_comparison=version_comparison)
    
    print(f"[OK] Test strategist prompt saved to: {prompt_path}")

