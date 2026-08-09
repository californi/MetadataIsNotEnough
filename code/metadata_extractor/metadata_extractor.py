from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List, Optional
import yaml
import json
from datetime import datetime
import hashlib
import re
import shutil
import os
import logging

logger = logging.getLogger(__name__)


@dataclass
class ArtifactSet:
    """Container for current and new artifacts"""
    current: Dict[str, Any]
    new: Dict[str, Any]
    
    def __post_init__(self):
        self.timestamp = datetime.now().isoformat()


def load_artifacts(path_current: str, path_new: str) -> Dict[str, Any]:
    """
    Load artifacts from current and new paths.
    
    Args:
        path_current: Path to current version artifacts
        path_new: Path to new version artifacts
        
    Returns:
        Dictionary with 'current' and 'new' keys containing loaded artifacts
    """
    artifacts = {}
    
    # Load current artifacts
    current_path = Path(path_current)
    current_artifacts = {}
    
    if current_path.is_dir():
        for file_path in current_path.glob("*.yaml"):
            with open(file_path, 'r') as f:
                # Load all documents (support multiple documents separated by ---)
                documents = list(yaml.safe_load_all(f))
                if len(documents) == 1:
                    current_artifacts[file_path.name] = documents[0]
                else:
                    # Multiple documents: store as list
                    current_artifacts[file_path.name] = documents
    elif current_path.is_file():
        with open(current_path, 'r') as f:
            documents = list(yaml.safe_load_all(f))
            if len(documents) == 1:
                current_artifacts[current_path.name] = documents[0]
            else:
                current_artifacts[current_path.name] = documents
    
    # Load new artifacts
    new_path = Path(path_new)
    new_artifacts = {}
    
    if new_path.is_dir():
        for file_path in new_path.glob("*.yaml"):
            with open(file_path, 'r') as f:
                # Load all documents (support multiple documents separated by ---)
                documents = list(yaml.safe_load_all(f))
                if len(documents) == 1:
                    new_artifacts[file_path.name] = documents[0]
                else:
                    # Multiple documents: store as list
                    new_artifacts[file_path.name] = documents
    elif new_path.is_file():
        with open(new_path, 'r') as f:
            documents = list(yaml.safe_load_all(f))
            if len(documents) == 1:
                new_artifacts[new_path.name] = documents[0]
            else:
                new_artifacts[new_path.name] = documents
    
    artifacts['current'] = current_artifacts
    artifacts['new'] = new_artifacts
    
    return artifacts


def preprocess(artifacts: Dict[str, Any]) -> Dict[str, Any]:
    """
    Preprocess artifacts: normalize, extract basic metadata.
    
    Args:
        artifacts: Dictionary with 'current' and 'new' artifacts
        
    Returns:
        Preprocessed artifacts dictionary
    """
    preprocessed = {
        'current': {},
        'new': {},
        'types': {}
    }
    
    for version in ['current', 'new']:
        for filename, content in artifacts[version].items():
            # Handle multiple documents (list) or single document
            if isinstance(content, list):
                # Multiple documents: process each one
                for idx, doc in enumerate(content):
                    doc_key = f"{filename}_{idx}" if len(content) > 1 else filename
                    resource_type = doc.get('kind', 'Unknown')
                    preprocessed['types'][doc_key] = resource_type
                    
                    metadata = doc.get('metadata', {})
                    spec = doc.get('spec', {})
                    
                    preprocessed[version][doc_key] = {
                        'original': doc,
                        'metadata': metadata,
                        'spec': spec,
                        'type': resource_type
                    }
            else:
                # Single document
                resource_type = content.get('kind', 'Unknown')
                preprocessed['types'][filename] = resource_type
                
                # Extract basic metadata
                metadata = content.get('metadata', {})
                spec = content.get('spec', {})
                
                preprocessed[version][filename] = {
                    'original': content,
                    'metadata': metadata,
                    'spec': spec,
                    'type': resource_type
                }
    
    return preprocessed


def identify_architecture(preprocessed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Identify architecture components, interfaces, endpoints.
    Extracts from OpenAPI specs and Kubernetes resources.
    
    Args:
        preprocessed: Preprocessed artifacts dictionary
        
    Returns:
        Architecture metadata dictionary
    """
    arch = {
        'components': [],
        'interfaces': [],
        'endpoints': []
    }
    
    # Extract from OpenAPI specs
    for version in ['current', 'new']:
        for filename, data in preprocessed[version].items():
            if 'openapi' in filename.lower():
                content = data['original']
                if 'paths' in content:
                    for path, methods in content['paths'].items():
                        arch['endpoints'].append({
                            'path': path,
                            'methods': list(methods.keys()),
                            'version': version
                        })
                        arch['interfaces'].append({
                            'type': 'REST',
                            'path': path,
                            'version': version
                        })
    
    # Extract from Kubernetes Deployments
    for version in ['current', 'new']:
        for filename, data in preprocessed[version].items():
            if 'deployment' in filename.lower() or data['type'] == 'Deployment':
                metadata = data['metadata']
                arch['components'].append({
                    'name': metadata.get('name', 'unknown'),
                    'type': 'Deployment',
                    'version': version
                })
    
    # Remove duplicates
    arch['components'] = list({json.dumps(c, sort_keys=True): c for c in arch['components']}.values())
    arch['endpoints'] = list({json.dumps(e, sort_keys=True): e for e in arch['endpoints']}.values())
    
    return arch


def identify_infrastructure(preprocessed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Identify infrastructure: resources, replicas, limits.
    Extracts from Kubernetes manifests.
    
    Args:
        preprocessed: Preprocessed artifacts dictionary
        
    Returns:
        Infrastructure metadata dictionary
    """
    infra = {
        'resources': [],
        'replicas': [],
        'limits': []
    }
    
    for version in ['current', 'new']:
        for filename, data in preprocessed[version].items():
            if 'deployment' in filename.lower() or data['type'] == 'Deployment':
                spec = data['spec']
                template_spec = spec.get('template', {}).get('spec', {})
                containers = template_spec.get('containers', [])
                
                replicas = spec.get('replicas', 1)
                infra['replicas'].append({
                    'component': data['metadata'].get('name', 'unknown'),
                    'replicas': replicas,
                    'version': version
                })
                
                for container in containers:
                    resources = container.get('resources', {})
                    limits = resources.get('limits', {})
                    requests = resources.get('requests', {})
                    
                    infra['resources'].append({
                        'component': data['metadata'].get('name', 'unknown'),
                        'container': container.get('name', 'unknown'),
                        'cpu_request': requests.get('cpu'),
                        'memory_request': requests.get('memory'),
                        'version': version
                    })
                    
                    infra['limits'].append({
                        'component': data['metadata'].get('name', 'unknown'),
                        'container': container.get('name', 'unknown'),
                        'cpu_limit': limits.get('cpu'),
                        'memory_limit': limits.get('memory'),
                        'version': version
                    })
    
    return infra


def identify_changes(preprocessed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Identify changes between current and new versions.
    
    Args:
        preprocessed: Preprocessed artifacts dictionary
        
    Returns:
        Changes metadata dictionary
    """
    changes = {
        'added': [],
        'removed': [],
        'modified': [],
        'summary': []
    }
    
    current_files = set(preprocessed['current'].keys())
    new_files = set(preprocessed['new'].keys())
    
    # Files added/removed
    changes['added'] = list(new_files - current_files)
    changes['removed'] = list(current_files - new_files)
    
    # Files modified
    common_files = current_files & new_files
    for filename in common_files:
        current_content = preprocessed['current'][filename]
        new_content = preprocessed['new'][filename]
        
        if current_content != new_content:
            changes['modified'].append(filename)
            
            # Specific changes
            if 'deployment' in filename.lower():
                current_replicas = current_content['spec'].get('replicas', 1)
                new_replicas = new_content['spec'].get('replicas', 1)
                if current_replicas != new_replicas:
                    changes['summary'].append(
                        f"Replicas changed: {current_replicas} → {new_replicas}"
                    )
                
                # Check resource changes
                current_containers = current_content['spec'].get('template', {}).get('spec', {}).get('containers', [])
                new_containers = new_content['spec'].get('template', {}).get('spec', {}).get('containers', [])
                
                if current_containers and new_containers:
                    current_resources = current_containers[0].get('resources', {})
                    new_resources = new_containers[0].get('resources', {})
                    
                    current_memory = current_resources.get('limits', {}).get('memory')
                    new_memory = new_resources.get('limits', {}).get('memory')
                    if current_memory != new_memory:
                        changes['summary'].append(
                            f"Memory limit changed: {current_memory} → {new_memory}"
                        )
            
            # OpenAPI changes
            if 'openapi' in filename.lower():
                current_paths = set(current_content.get('paths', {}).keys())
                new_paths = set(new_content.get('paths', {}).keys())
                
                added_paths = new_paths - current_paths
                if added_paths:
                    changes['summary'].append(
                        f"New API endpoints added: {', '.join(added_paths)}"
                    )
    
    return changes


def build_metadata_json(arch: Dict[str, Any], infra: Dict[str, Any], changes: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build complete metadata JSON from architecture, infrastructure, and changes.
    
    Args:
        arch: Architecture metadata
        infra: Infrastructure metadata
        changes: Changes metadata
        
    Returns:
        Complete metadata dictionary
    """
    metadata = {
        'timestamp': datetime.now().isoformat(),
        'architecture': arch,
        'infrastructure': infra,
        'changes': changes
    }
    
    return metadata


def calculate_change_complexity(changes: Dict[str, Any]) -> str:
    """Calculate complexity level based on changes"""
    added = len(changes.get('added', []))
    removed = len(changes.get('removed', []))
    modified = len(changes.get('modified', []))
    summary_count = len(changes.get('summary', []))
    
    total_changes = added + removed + modified
    
    if total_changes == 0:
        return "None"
    elif total_changes <= 2:
        return "Low"
    elif total_changes <= 5:
        return "Medium"
    else:
        return "High"


def render_metadata_extractor_prompt(metadata: Dict[str, Any], template_path: str) -> str:
    """
    Render metadata extractor prompt using Jinja2 template.
    
    Args:
        metadata: Metadata dictionary
        template_path: Path to Jinja2 template
        
    Returns:
        Rendered prompt string
    """
    from jinja2 import Template
    
    with open(template_path, 'r') as f:
        template_content = f.read()
    
    template = Template(template_content)
    
    # Prepare template variables
    components = metadata['architecture'].get('components', [])
    interfaces = metadata['architecture'].get('interfaces', [])
    endpoints = metadata['architecture'].get('endpoints', [])
    
    resources = metadata['infrastructure'].get('resources', [])
    replicas = metadata['infrastructure'].get('replicas', [])
    
    changes = metadata['changes']
    change_summary = '; '.join(changes.get('summary', []))
    
    # Calculate explicit metrics
    changes_count = (
        len(changes.get('added', [])) +
        len(changes.get('removed', [])) +
        len(changes.get('modified', []))
    )
    
    complexity_level = calculate_change_complexity(changes)
    
    change_types = []
    if changes.get('added'):
        change_types.append(f"{len(changes['added'])} added")
    if changes.get('removed'):
        change_types.append(f"{len(changes['removed'])} removed")
    if changes.get('modified'):
        change_types.append(f"{len(changes['modified'])} modified")
    
    rendered = template.render(
        components=components,
        interfaces=interfaces,
        endpoints=endpoints,
        resources=resources,
        replicas=replicas,
        change_summary=change_summary,
        changes_count=changes_count,
        complexity_level=complexity_level,
        change_types=', '.join(change_types) if change_types else 'None'
    )
    
    return rendered


def save_outputs(metadata: Dict[str, Any], prompt: str, output_dir: Path, 
                 current_artifact: Optional[str] = None, 
                 new_artifact: Optional[str] = None):
    """
    Save metadata and prompt to files in organized experiment structure.
    
    Args:
        metadata: Metadata dictionary
        prompt: Rendered prompt
        output_dir: Legacy output directory (for backward compatibility)
        current_artifact: Path to current/baseline artifact (for version detection)
        new_artifact: Path to new/evolved artifact (for version detection)
    """
    # Determine experiment base path
    import sys
    from pathlib import Path as PathType
    sys.path.insert(0, str(PathType(__file__).parent.parent))
    from utils.experiment_paths import (
        get_experiment_base_path, 
        get_metadata_path, 
        get_prompts_dir,
        ensure_experiment_structure
    )
    
    experiment_base = get_experiment_base_path(
        current_artifact=current_artifact,
        new_artifact=new_artifact
    )
    ensure_experiment_structure(experiment_base)
    
    # Copy artifacts to experiment directory if not already present
    artifacts_dir = experiment_base / 'artifacts'
    if current_artifact and Path(current_artifact).exists():
        v1_dest = artifacts_dir / 'v1.yaml'
        if not v1_dest.exists():
            # Try to find v1 artifact
            current_path = Path(current_artifact)
            if current_path.is_file():
                shutil.copy2(current_path, v1_dest)
            elif current_path.is_dir():
                v1_files = list(current_path.glob('*.yaml'))
                if v1_files:
                    shutil.copy2(v1_files[0], v1_dest)
    
    if new_artifact and Path(new_artifact).exists():
        # Detect v2 version from path
        v2_version = None
        for pattern in [r'v2_(\d+)', r'finsim-v2-(\d+)']:
            match = re.search(pattern, new_artifact)
            if match:
                v2_version = f"v2_{match.group(1)}"
                break
        
        if v2_version:
            v2_dest = artifacts_dir / f'{v2_version}.yaml'
            if not v2_dest.exists():
                new_path = Path(new_artifact)
                if new_path.is_file():
                    shutil.copy2(new_path, v2_dest)
                elif new_path.is_dir():
                    v2_files = list(new_path.glob('*.yaml'))
                    if v2_files:
                        shutil.copy2(v2_files[0], v2_dest)
    
    # Save metadata (ensure directory exists)
    # Use get_metadata_path which returns the correct path with generated_metadata/
    metadata_path = get_metadata_path(experiment_base)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2, default=str)
    
    # Save prompt
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    prompts_dir = get_prompts_dir(experiment_base)
    
    # Backup and remove old metadata extractor prompts (keep only latest)
    old_files = list(prompts_dir.glob('*_metadata_extractor.md'))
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
    
    prompt_path = prompts_dir / f'{timestamp}_metadata_extractor.md'
    with open(prompt_path, 'w') as f:
        f.write(prompt)
    
    # Also save the filled prompt as a natural language file (main prompt)
    main_prompt_path = prompts_dir / 'metadata_extractor_prompt.md'
    with open(main_prompt_path, 'w') as f:
        f.write(prompt)
    
    # Ensure template is in code directory
    code_template_dir = Path(__file__).parent / 'templates'
    code_template_dir.mkdir(exist_ok=True)
    template_dest = code_template_dir / 'metadata_extractor_template.md'
    
    # Get template path from default or use the one in code
    default_template = code_template_dir / 'metadata_extractor_template.md'
    if default_template.exists():
        # Template already in code, use it
        pass
    else:
        # Try to find template from experiment_v2 or create default
        exp_v2_template = Path('experiment_v2/metadata_extractor/templates/metadata_extractor_template.md')
        if exp_v2_template.exists():
            shutil.copy2(exp_v2_template, template_dest)
        else:
            # Create default template if doesn't exist
            if not template_dest.exists():
                with open(template_dest, 'w') as f:
                    f.write("""# Metadata Extractor Prompt Template

## SYSTEM CONTEXT

Components: {{ components }}
Interfaces: {{ interfaces }}
Endpoints: {{ endpoints }}

## INFRASTRUCTURE

Resources: {{ resources }}
Replicas: {{ replicas }}

## CHANGES ANALYSIS

Summary: {{ change_summary }}
Number of changes detected: {{ changes_count }}
Complexity level: {{ complexity_level }}
Change types: {{ change_types }}

## TEST OBJECTIVES

Consider the following when generating test ideas:
- Number of changes: {{ changes_count }} changes detected
- Complexity: {{ complexity_level }} complexity level
- Change types: {{ change_types }}
- Coverage requirement: Comprehensive coverage of all detected changes

## TASK

From the context above, recommend TEST TYPES and list concrete TEST IDEAS.
Generate as many test ideas as necessary to comprehensively cover the detected changes.
The number of test ideas should be proportional to:
- The number of changes ({{ changes_count }} changes)
- The complexity level ({{ complexity_level }})
- The types of changes ({{ change_types }})

Generate sufficient test ideas to ensure comprehensive coverage.
""")
    
    return metadata_path, prompt_path


if __name__ == '__main__':
    import sys
    
    # Load environment variables from .env if available
    try:
        from load_env import load_env_file
        load_env_file()
    except ImportError:
        pass
    
    # Default paths used by the replication package.
    # EXPERIMENT_VERSION should be one of v2_1, ..., v2_10.
    experiment_version = os.getenv('EXPERIMENT_VERSION', 'v2_1')
    current_path = Path('experiments_data/data/artifacts/v1/finsim-v1.yaml')
    new_path = Path(
        f"experiments_data/data/artifacts/{experiment_version}/"
        f"finsim-{experiment_version.replace('_', '-')}.yaml"
    )
    template_path = Path('code/metadata_extractor/templates/metadata_extractor_template.md')
    output_dir = Path('experiments_data/data/derived')

    if not current_path.exists():
        raise FileNotFoundError(f"Baseline artifact not found: {current_path}")
    if not new_path.exists():
        raise FileNotFoundError(f"Evolved artifact not found: {new_path}")
    
    # Load artifacts
    artifacts = load_artifacts(str(current_path), str(new_path))
    
    # Preprocess
    preprocessed = preprocess(artifacts)
    
    # Identify components
    architecture = identify_architecture(preprocessed)
    infrastructure = identify_infrastructure(preprocessed)
    changes = identify_changes(preprocessed)
    
    # Build metadata
    metadata = build_metadata_json(architecture, infrastructure, changes)
    
    # Render prompt
    prompt = render_metadata_extractor_prompt(metadata, str(template_path))
    
    # Save outputs
    metadata_path, prompt_path = save_outputs(metadata, prompt, output_dir, current_artifact=str(current_path), new_artifact=str(new_path))
    
    print(f"[OK] Metadata saved to: {metadata_path}")
    print(f"[OK] Prompt saved to: {prompt_path}")
