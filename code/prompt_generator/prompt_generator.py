from pathlib import Path
from typing import Dict, Any, List, Optional
import json
from datetime import datetime
from jinja2 import Template
import sys
import re
import logging
import os
import shutil

from llm_service import create_client

# Import helper function to extract JSON
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.json_extractor import extract_json_from_llm_response

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_test_strategist_output(test_strategist_prompt_path: Optional[str] = None) -> str:
    """
    Load the most recent test strategist prompt or use provided path.
    
    Args:
        test_strategist_prompt_path: Optional path to specific test strategist prompt
        
    Returns:
        Test strategist prompt content
    """
    if test_strategist_prompt_path:
        prompt_path = Path(test_strategist_prompt_path)
    else:
        experiment_version = os.getenv('EXPERIMENT_VERSION', 'v2_1')
        version_comparison = experiment_version if experiment_version.startswith('v1_vs_') else f'v1_vs_{experiment_version}'
        prompts_dir = Path('experiments_data/experiments') / version_comparison / 'generated_prompts'
        main_prompt = prompts_dir / 'test_strategist_prompt.md'
        if main_prompt.exists():
            prompt_path = main_prompt
        else:
            # Find most recent test strategist prompt
            test_strategist_prompts = list(prompts_dir.glob('*_test_strategist.md'))
            if not test_strategist_prompts:
                raise FileNotFoundError(f"No test strategist prompts found in {prompts_dir}")
            prompt_path = max(test_strategist_prompts, key=lambda p: p.stat().st_mtime)
    
    with open(prompt_path, 'r') as f:
        return f.read()


def load_metadata_extractor_output(metadata_path: str = 'data/derived/metadata.json') -> Dict[str, Any]:
    """Load metadata extractor output"""
    with open(metadata_path, 'r') as f:
        return json.load(f)


def generate_test_prompts(
    test_strategist_prompt: str,
    metadata: Dict[str, Any],
    llm_client=None
) -> List[Dict[str, Any]]:
    """
    Generate test prompts using LLM based on test strategist output and metadata.
    
    Args:
        test_strategist_prompt: Test strategist prompt content
        metadata: Metadata extractor output
        llm_client: LLM client instance (creates mock if None)
        
    Returns:
        List of generated test prompts
    """
    if llm_client is None:
        llm_client = create_client()
    
    # Calculate explicit metrics
    changes = metadata.get('changes', {})
    changes_count = (
        len(changes.get('added', [])) +
        len(changes.get('removed', [])) +
        len(changes.get('modified', []))
    )
    
    change_types = []
    if changes.get('added'):
        change_types.append(f"{len(changes['added'])} added")
    if changes.get('removed'):
        change_types.append(f"{len(changes['removed'])} removed")
    if changes.get('modified'):
        change_types.append(f"{len(changes['modified'])} modified")
    
    # Determine complexity
    if changes_count == 0:
        complexity_level = "None"
    elif changes_count <= 2:
        complexity_level = "Low"
    elif changes_count <= 5:
        complexity_level = "Medium"
    else:
        complexity_level = "High"
    
    # Extract test objectives from test strategist output
    objectives_text = ""
    if "OBJECTIVES" in test_strategist_prompt or "recommendations" in test_strategist_prompt.lower():
        objectives_text = "See test strategist recommendations above"
    
    # Create prompt for test generation
    test_prompt = f"""
Based on the following test plan recommendations and system metadata, generate specific test prompts.

TEST STRATEGIST OUTPUT:
{test_strategist_prompt}

SYSTEM METADATA:
- Architecture: {json.dumps(metadata.get('architecture', {}), indent=2)}
- Changes: {json.dumps(changes, indent=2)}

CHANGES ANALYSIS:
- Number of changes detected: {changes_count}
- Complexity level: {complexity_level}
- Change types: {', '.join(change_types) if change_types else 'None'}
- Changes summary: {'; '.join(changes.get('summary', []))}

TEST OBJECTIVES:
{objectives_text or 'See test strategist recommendations in TEST STRATEGIST OUTPUT'}

COVERAGE REQUIREMENT:
- Comprehensive coverage of all {changes_count} detected changes
- Coverage should match complexity level ({complexity_level})
- Cover all change types: {', '.join(change_types) if change_types else 'None'}

TASK: Generate specific, actionable validation prompts that can be used to generate Kubernetes validation artifacts.
Each prompt should be clear, inspectable, and focused on validating the changes detected.

GENERATION GUIDELINES:
- Number of changes: {changes_count} → Generate appropriate number of prompts
- Complexity level: {complexity_level} → Adjust prompt detail accordingly
- Change types: {', '.join(change_types) if change_types else 'None'} → Cover each type
- Coverage: Comprehensive → Ensure all changes are covered

Generate as many prompts as necessary based on the analysis above.

Output as JSON list with fields: [test_id, prompt_text, test_type, priority]
"""
    
    # Generate using LLM
    response = llm_client.generate(test_prompt)
    content = response.get('content', '[]')
    
    # Parse JSON response - NO FALLBACK, only LLM response
    # Try to extract JSON from response
    if content.strip().startswith('```'):
        # Remove markdown code blocks
        parts = content.split('```')
        for part in parts:
            if part.strip().startswith('json'):
                content = part[4:].strip()
            elif part.strip().startswith('{') or part.strip().startswith('['):
                content = part.strip()
                break
    
    # Try to find JSON array/object in content
    json_start = content.find('[')
    json_obj_start = content.find('{')
    
    if json_start != -1 and (json_obj_start == -1 or json_start < json_obj_start):
        # Extract array starting from first [
        content = content[json_start:]
        # Find matching closing bracket
        bracket_count = 0
        for i, char in enumerate(content):
            if char == '[':
                bracket_count += 1
            elif char == ']':
                bracket_count -= 1
                if bracket_count == 0:
                    content = content[:i+1]
                    break
    elif json_obj_start != -1:
        # Extract object starting from first {
        content = content[json_obj_start:]
        # Find matching closing brace
        brace_count = 0
        for i, char in enumerate(content):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    content = content[:i+1]
                    break
    
    # Parse JSON using helper function that handles trailing commas
    parsed = extract_json_from_llm_response(content)
    
    if parsed is None:
        raise ValueError(f"LLM did not return valid JSON. Content received: {content[:500]}")
    
    if not isinstance(parsed, list):
        parsed = [parsed]
    
    test_prompts = parsed
    
    return test_prompts


def generate_test_cases(
    test_prompts: List[Dict[str, Any]],
    metadata: Dict[str, Any],
    llm_client=None
) -> List[Dict[str, Any]]:
    """
    Generate validation artifacts from validation prompts using the LLM client.
    
    Args:
        test_prompts: List of test prompts
        metadata: Metadata extractor output
        llm_client: LLM client instance (creates mock if None)
        
    Returns:
        List of generated validation artifacts
    """
    if llm_client is None:
        llm_client = create_client()
    
    def extract_cli_commands_from_response(prompt_text: str, content: str) -> List[str]:
        """Extract CLI commands from LLM response using regex"""
        cli_commands = []
        
        # Patterns to find CLI commands
        patterns = [
            r'`([^`]+)`',  # Commands between backticks
            r'kubectl\s+[^\n]+',  # kubectl commands
            r'curl\s+[^\n]+',  # curl commands
            r'python[23]?\s+[^\n]+',  # python commands
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content, re.MULTILINE)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                cmd = match.strip()
                # Filter commands that are too short or invalid
                if len(cmd) > 10 and not cmd.startswith('echo') and cmd not in cli_commands:
                    cli_commands.append(cmd)
        
        return cli_commands[:5]  # Limit to 5 commands
    
    test_cases = []
    
    for prompt_info in test_prompts:
        prompt_text = prompt_info.get('prompt_text', '')
        test_type = prompt_info.get('test_type', 'Functional')
        
        # Extract component names and endpoints for CLI command generation
        components = []
        endpoints = []
        if 'architecture' in metadata:
            components = [c.get('name', '') for c in metadata['architecture'].get('components', [])]
            endpoints = [e.get('path', '') for e in metadata['architecture'].get('endpoints', [])]
        
        # Create detailed test case prompt
        test_case_prompt = f"""
Generate a detailed test case based on this test prompt:

TEST PROMPT: {prompt_text}
TEST TYPE: {test_type}

SYSTEM CONTEXT:
{json.dumps(metadata, indent=2)}

COMPONENTS AVAILABLE: {', '.join(set(components)) if components else 'N/A'}
ENDPOINTS AVAILABLE: {', '.join(set(endpoints)) if endpoints else 'N/A'}

TASK: Generate a complete test case with:
- test_id: Unique identifier
- name: Descriptive name
- goal: What is being tested
- preconditions: What must be true before test
- steps: Detailed test steps (EACH STEP MUST INCLUDE EXECUTABLE CLI COMMANDS - THIS IS MANDATORY)
- expected_result: What should happen
- oracle: How to verify success
- cli_commands: Array of executable CLI commands that can be run to execute this test (MANDATORY FIELD)

CRITICAL REQUIREMENT: EVERY step in the "steps" array MUST have a "cli_command" field with an executable command.
DO NOT generate steps without CLI commands. If you cannot determine the CLI command, use the component names and endpoints from SYSTEM CONTEXT to construct appropriate commands.

IMPORTANT: For Kubernetes/Infrastructure tests, include actual CLI commands:
- kubectl commands (get, describe, exec, logs, port-forward, etc.)
- curl commands for API testing
- Commands to check pod status, deployments, services
- Commands to verify configurations, secrets, configmaps
- Commands to test endpoints and validate responses

EXAMPLE CLI COMMANDS FORMAT:
- "kubectl get deployment <deployment-name> -n <namespace>"
- "kubectl get pods -l app=<app-label> -n <namespace>"
- "kubectl port-forward service/<service-name> <local-port>:<target-port> -n <namespace>"
- "curl -X GET http://localhost:<port>/<endpoint> -H 'Content-Type: application/json'"
- "kubectl exec -it <pod-name> -n <namespace> -- <command>"
- "kubectl logs <pod-name> -n <namespace> --tail=100"

For each step in the test, include the exact CLI command that should be executed.
Commands should be specific to the components and endpoints mentioned in SYSTEM CONTEXT.

Output as JSON object with structure:
{{
  "test_id": "...",
  "name": "...",
  "goal": "...",
  "preconditions": [...],
  "steps": [
    {{
      "step_number": 1,
      "description": "Check deployment status",
      "cli_command": "kubectl get deployment <deployment-name> -n default",
      "expected_output": "Deployment shows Running status"
    }},
    {{
      "step_number": 2,
      "description": "Verify pods are running",
      "cli_command": "kubectl get pods -l app=<app-label> -n default",
      "expected_output": "All pods show Running status"
    }}
  ],
  "expected_result": "...",
  "oracle": "...",
  "cli_commands": [
    "kubectl get deployment <deployment-name> -n default",
    "kubectl get pods -l app=<app-label> -n default"
  ]
}}

REMEMBER: Every step MUST have a "cli_command" field. Use the actual component names from COMPONENTS AVAILABLE.
If testing API endpoints, use curl commands with the endpoints from ENDPOINTS AVAILABLE.
Do NOT create steps without cli_command - this is mandatory.
"""
        
        # Generate test case
        response = llm_client.generate(test_case_prompt)
        content = response.get('content', '{}')
        
        # Parse JSON response - NO FALLBACK, only LLM response
        # Try to extract JSON from response
        original_content = content
        
        if content.strip().startswith('```'):
            parts = content.split('```')
            for part in parts:
                if part.strip().startswith('json'):
                    content = part[4:].strip()
                elif part.strip().startswith('{') or part.strip().startswith('['):
                    content = part.strip()
                    break
        
        # Try to find JSON object in content
        json_start = content.find('{')
        if json_start != -1:
            # Extract object starting from first {
            content = content[json_start:]
            # If complete closure not found, use all available content
            # (extract_json_from_llm_response will attempt to complete)
            # But first try to find closure
            brace_count = 0
            json_end = len(content)
            for i, char in enumerate(content):
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        json_end = i + 1
                        break
            
            # Use content up to where closure was found, or all if not found
            content = content[:json_end]
        
        # Parse JSON using helper function that handles trailing commas and truncated JSON
        parsed = extract_json_from_llm_response(content)
        
        # If failed and we have original content, try with complete content
        if parsed is None and original_content != content:
            parsed = extract_json_from_llm_response(original_content)
        
        # If still failed, try to extract JSON partially (last attempt)
        if parsed is None:
            # Try to extract known fields even if JSON is incomplete
            logger.warning(f"JSON may be truncated, attempting to extract known fields...")
            partial_json = {}
            
            # Try to extract common fields even if JSON is incomplete
            if '"test_id"' in content:
                test_id_match = re.search(r'"test_id"\s*:\s*"([^"]+)"', content)
                if test_id_match:
                    partial_json['test_id'] = test_id_match.group(1)
            
            if '"name"' in content:
                name_match = re.search(r'"name"\s*:\s*"([^"]+)"', content)
                if name_match:
                    partial_json['name'] = name_match.group(1)
            
            if '"goal"' in content:
                goal_match = re.search(r'"goal"\s*:\s*"([^"]+)"', content)
                if goal_match:
                    partial_json['goal'] = goal_match.group(1)
            
            # If extracted some fields but no valid CLI commands, FAIL
            # DO NOT create fallback - LLM must generate valid commands
            if partial_json:
                # Try to extract CLI commands from content even if JSON is truncated
                cli_commands_found = []
                # Search for CLI command patterns in original content
                cli_patterns = [
                    r'"cli_command"\s*:\s*"([^"]+)"',
                    r'"cli_command"\s*:\s*\'([^\']+)\'',
                    r'cli_command["\']?\s*[:=]\s*["\']([^"\']+)["\']',
                ]
                
                for pattern in cli_patterns:
                    matches = re.findall(pattern, original_content)
                    if matches:
                        cli_commands_found.extend(matches)
                
                # If found valid CLI commands (not echo), use them
                valid_cli_commands = [cmd for cmd in cli_commands_found if not cmd.strip().startswith('echo')]
                
                if valid_cli_commands:
                    # Create steps with found commands
                    steps = []
                    for i, cmd in enumerate(valid_cli_commands[:5], 1):  # Limit to 5 commands
                        steps.append({
                            'step_number': i,
                            'description': f'Step {i} extracted from LLM response',
                            'cli_command': cmd,
                            'expected_output': 'N/A'
                        })
                    
                    partial_json['steps'] = steps
                    partial_json['cli_commands'] = valid_cli_commands[:5]
                    partial_json['_truncated'] = True
                    parsed = partial_json
                    logger.warning(f"✅ Created partial test case by extracting CLI commands from LLM response: {partial_json.get('test_id', 'unknown')}")
                else:
                    # If no valid commands found, FAIL
                    logger.error(f"❌ JSON truncated and unable to extract valid CLI commands from LLM response")
                    logger.error(f"Content received: {original_content[:1000]}")
                    raise ValueError(f"LLM did not return valid JSON with CLI commands. JSON truncated and no valid commands found. Content: {content[:500]}")
        
        if parsed is None:
            raise ValueError(f"LLM did not return valid JSON for test case. Content: {content[:500]}")
        
        # Handle both dict and list responses
        if isinstance(parsed, list):
            test_case = parsed[0] if parsed else {}
        else:
            test_case = parsed
        
        # Ensure it's a dict - raise error if not (NO FALLBACK)
        if not isinstance(test_case, dict):
            raise ValueError(f"LLM returned invalid structure: {type(test_case)}")
        
        # Handle nested test_case structure
        actual_test_case = test_case.get('test_case', test_case)
        
        # Verify CLI commands are present in LLM response
        has_cli_in_steps = False
        if 'steps' in actual_test_case:
            if isinstance(actual_test_case['steps'], list):
                for step in actual_test_case['steps']:
                    if isinstance(step, dict) and 'cli_command' in step:
                        has_cli_in_steps = True
                        break
        
        # If CLI commands missing, try to extract from original response or skip
        if not has_cli_in_steps and 'cli_commands' not in actual_test_case:
            # Try to extract CLI commands from original response
            logger.warning(f"⚠️ Test without CLI commands: '{prompt_text[:100]}...', attempting to extract from response...")
            cli_commands = extract_cli_commands_from_response(prompt_text, original_content)
            
            if cli_commands:
                # Add extracted CLI commands
                if 'steps' not in actual_test_case:
                    actual_test_case['steps'] = []
                for i, cmd in enumerate(cli_commands[:5], 1):
                    if i <= len(actual_test_case['steps']):
                        actual_test_case['steps'][i-1]['cli_command'] = cmd
                    else:
                        actual_test_case['steps'].append({
                            'step_number': i,
                            'description': f'Step {i} extracted from LLM response',
                            'cli_command': cmd,
                            'expected_output': 'N/A'
                        })
                actual_test_case['cli_commands'] = cli_commands[:5]
                logger.info(f"✅ Extracted CLI commands added to test")
            else:
                # If unable to extract, skip test but continue
                logger.error(f"❌ Unable to extract CLI commands, skipping test: '{prompt_text[:100]}...'")
                continue  # Skip this test but continue with others
        
        # Preserve original structure if nested
        if 'test_case' in test_case:
            test_case['test_case'] = actual_test_case
            test_case['source_prompt'] = prompt_text
            test_case['test_type'] = test_type
            test_cases.append(test_case)
        else:
            actual_test_case['source_prompt'] = prompt_text
            actual_test_case['test_type'] = test_type
            test_cases.append(actual_test_case)
    
    return test_cases


def save_test_prompts(prompts: List[Dict[str, Any]], output_dir: Path,
                     version_comparison: Optional[str] = None,
                     metadata: Optional[Dict[str, Any]] = None):
    """
    Save generated test prompts in organized experiment structure.
    
    Args:
        prompts: List of test prompts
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
    
    # Backup and remove old test prompts (keep only latest)
    old_prompt_files = list(prompts_dir.glob('*_test_prompts.json'))
    if old_prompt_files:
        # Create backup directory with timestamp
        backup_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_base = Path('backup') / 'old_executions' / experiment_base.name
        backup_dir = backup_base / backup_timestamp / 'prompts'
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        for old_file in old_prompt_files:
            try:
                # Copy to backup
                backup_path = backup_dir / old_file.name
                shutil.copy2(old_file, backup_path)
                # Remove original
                old_file.unlink()
                logger.info(f"Backed up and removed old test prompts: {old_file.name}")
            except Exception as e:
                logger.warning(f"Error backing up {old_file.name}: {e}")
    
    prompts_path = prompts_dir / f'{timestamp}_test_prompts.json'
    with open(prompts_path, 'w') as f:
        json.dump(prompts, f, indent=2)
    
    # Also save a natural language version showing what was used to generate validation prompts
    # This documents the prompt generation process
    try:
        test_strategist_output = load_test_strategist_output()
        
        if test_strategist_output:
            metadata_section = ""
            if metadata:
                metadata_section = f"""
## System Metadata

{json.dumps(metadata, indent=2)}"""
            prompt_generation_doc = f"""# Test Prompts Generation Prompt

This document shows the natural language prompt that was used to generate the validation prompts in `{prompts_path.name}`.

## Test Strategist Output

{test_strategist_output}{metadata_section}

## Generation Instructions

Based on the validation strategist recommendations and system metadata above, generate specific, actionable validation prompts that can be used to generate Kubernetes validation artifacts.

Each prompt should be:
- Clear and inspectable
- Focused on validating the changes detected
- Include test_id, prompt_text, test_type, and priority

Output format: JSON list with fields [test_id, prompt_text, test_type, priority]
"""
            main_prompt_path = prompts_dir / 'test_prompts_generation_prompt.md'
            with open(main_prompt_path, 'w') as f:
                f.write(prompt_generation_doc)
    except Exception as e:
        logger.warning(f"Could not create prompt generation documentation: {e}")
    
    return prompts_path


def save_test_cases(test_cases: List[Dict[str, Any]], output_dir: Path,
                   version_comparison: Optional[str] = None,
                   metadata: Optional[Dict[str, Any]] = None):
    """
    Save generated validation artifacts in the organized experiment structure.
    
    Args:
        test_cases: List of generated validation artifacts; variable name retained for backward compatibility
        output_dir: Legacy output directory (for backward compatibility)
        version_comparison: Optional version comparison (e.g., 'v1_vs_v2_1')
    """
    import sys
    from pathlib import Path as PathType
    sys.path.insert(0, str(PathType(__file__).parent.parent))
    from utils.experiment_paths import (
        get_experiment_base_path, 
        get_test_cases_path,
        get_prompts_dir,
        ensure_experiment_structure
    )
    
    experiment_base = get_experiment_base_path(version_comparison=version_comparison)
    ensure_experiment_structure(experiment_base)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Backup and remove old timestamped test case files (keep only latest)
    old_test_case_files = [f for f in experiment_base.glob('*_test_cases.json') 
                           if f.name != 'test_cases.json']
    if old_test_case_files:
        # Create backup directory with timestamp (in backup/old_executions/, not local)
        backup_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_base = Path('backup') / 'old_executions' / experiment_base.name
        backup_dir = backup_base / backup_timestamp
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        for old_file in old_test_case_files:
            try:
                # Copy to backup (in backup/old_executions/, not local)
                backup_path = backup_dir / old_file.name
                shutil.copy2(old_file, backup_path)
                # Remove original (no local backup files)
                old_file.unlink()
                logger.info(f"Backed up to {backup_path} and removed old test case: {old_file.name}")
            except Exception as e:
                logger.warning(f"Error backing up {old_file.name}: {e}")
    
    # Validate generated artifacts have CLI commands before saving
    validated_test_cases = []
    for tc in test_cases:
        if isinstance(tc, dict):
            # Ensure CLI commands are present
            has_cli = False
            
            # Check steps for cli_command
            steps = tc.get('steps', [])
            if isinstance(steps, list):
                for step in steps:
                    if isinstance(step, dict) and 'cli_command' in step:
                        has_cli = True
                        break
            
            # Check cli_commands array
            if 'cli_commands' in tc and isinstance(tc.get('cli_commands'), list) and len(tc['cli_commands']) > 0:
                has_cli = True
            
            # Only include generated artifacts with CLI commands
            if has_cli:
                validated_test_cases.append(tc)
            else:
                logger.warning(f"Generated artifact '{tc.get('test_id', 'unknown')}' has no CLI commands, skipping")
    
    if not validated_test_cases:
        logger.warning(f"No generated artifacts with CLI commands to save for {version_comparison}")
        # Still save empty array to maintain structure
        validated_test_cases = []
    
    # Save timestamped version
    timestamped_path = get_test_cases_path(experiment_base, timestamp=timestamp)
    with open(timestamped_path, 'w') as f:
        json.dump(validated_test_cases, f, indent=2)
    
    # Also save as main test_cases.json (always save, even if empty)
    main_path = get_test_cases_path(experiment_base)
    with open(main_path, 'w') as f:
        json.dump(validated_test_cases, f, indent=2)
    
    # Save a natural language document explaining the validation artifact generation process
    try:
        # Load test prompts from the saved file
        prompts_dir = get_prompts_dir(experiment_base)
        test_prompts_files = list(prompts_dir.glob('*_test_prompts.json'))
        test_prompts = None
        if test_prompts_files:
            with open(test_prompts_files[0], 'r') as f:
                test_prompts = json.load(f)
        
        if test_prompts:
            test_case_generation_doc = f"""# Validation Artifact Generation Process

This document explains how the validation artifacts in `test_cases.json` were generated. The filename is retained for compatibility with the original pipeline.

## Validation Prompts Used

The following validation prompts were used to generate the validation artifacts:

{json.dumps(test_prompts, indent=2)}

## System Metadata

{json.dumps(metadata, indent=2)}

## Generation Instructions

For each test prompt above, generate a detailed test case with:
- test_id: Unique identifier
- name: Descriptive name
- goal: What is being tested
- preconditions: What must be true before test
- steps: Detailed test steps (EACH STEP MUST INCLUDE EXECUTABLE CLI COMMANDS)
- expected_result: What should happen
- oracle: How to verify success
- cli_commands: Array of executable CLI commands

CRITICAL: Every step MUST have a "cli_command" field with an executable command.
"""
            doc_path = prompts_dir / 'test_cases_generation_prompt.md'
            with open(doc_path, 'w') as f:
                f.write(test_case_generation_doc)
    except Exception as e:
        logger.warning(f"Could not create validation artifact generation documentation: {e}")
    
    return main_path


if __name__ == '__main__':
    import sys
    
    # Load environment variables from .env if available
    try:
        from load_env import load_env_file
        load_env_file()
    except ImportError:
        pass
    
    # Default paths used by the replication package
    import os
    experiment_version = os.getenv('EXPERIMENT_VERSION', 'v2_1')
    version_comparison = experiment_version if experiment_version.startswith('v1_vs_') else f'v1_vs_{experiment_version}'
    experiment_base = Path('experiments_data/experiments') / version_comparison
    metadata_path = experiment_base / 'generated_metadata' / 'metadata.json'
    prompts_output_dir = experiment_base / 'generated_prompts'
    tests_output_dir = experiment_base

    if not metadata_path.exists():
        raise FileNotFoundError(f"Metadata file not found: {metadata_path}")
    
    # Load inputs
    test_strategist_prompt = load_test_strategist_output()
    metadata = load_metadata_extractor_output(str(metadata_path))
    
    # Initialize LLM client
    llm_client = create_client()
    
    # Generate validation prompts
    print("[INFO] Generating validation prompts...")
    test_prompts = generate_test_prompts(test_strategist_prompt, metadata, llm_client)
    prompts_path = save_test_prompts(test_prompts, prompts_output_dir, 
                                   version_comparison=version_comparison,
                                   metadata=metadata)
    print(f"[OK] Validation prompts saved to: {prompts_path}")
    
    # Generate validation artifacts
    print("[INFO] Generating validation artifacts...")
    test_cases = generate_test_cases(test_prompts, metadata, llm_client)
    cases_path = save_test_cases(test_cases, tests_output_dir, 
                                version_comparison=version_comparison,
                                metadata=metadata)
    print(f"[OK] Validation artifacts saved to: {cases_path}")
    
    print(f"\n[OK] Generated {len(test_prompts)} prompts and {len(test_cases)} validation artifacts")

