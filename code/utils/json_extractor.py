"""
Helper function to extract and clean JSON from LLM responses
"""
import json
import re
from typing import Optional, Union, Dict, Any, List


def extract_json_from_llm_response(content: str) -> Optional[Union[Dict[str, Any], List[Dict[str, Any]]]]:
    """
    Extract JSON from LLM response, handling markdown code blocks and trailing commas.
    
    Args:
        content: LLM response content
        
    Returns:
        Parsed JSON or None if unable to parse
    """
    if not content:
        return None
    
    # Try to extract JSON from markdown code block
    json_content = content
    
    # Remove markdown code blocks
    if '```json' in json_content:
        start = json_content.find('```json') + 7
        end = json_content.find('```', start)
        if end > start:
            json_content = json_content[start:end].strip()
    elif '```' in json_content:
        start = json_content.find('```') + 3
        end = json_content.find('```', start)
        if end > start:
            json_content = json_content[start:end].strip()
    
    # Find first { or [ and last } or ]
    json_start = len(json_content)
    if '{' in json_content:
        json_start = min(json_start, json_content.find('{'))
    if '[' in json_content:
        json_start = min(json_start, json_content.find('['))
    
    json_end = 0
    if '}' in json_content:
        json_end = max(json_end, json_content.rfind('}') + 1)
    if ']' in json_content:
        json_end = max(json_end, json_content.rfind(']') + 1)
    
    if json_start < len(json_content) and json_end > json_start:
        json_content = json_content[json_start:json_end]
    elif json_start < len(json_content):
        # If end not found, try to the end
        json_content = json_content[json_start:]
    
    # Remove unnecessary escapes that can cause problems
    json_content = json_content.replace('\\_', '_').replace('\\-', '-')
    
    # Try to fix common invalid escapes
    # Invalid escapes like \' should be removed or corrected
    json_content = re.sub(r'\\(?![nrtbf"\\/])', '', json_content)  # Remove invalid escapes, keep valid ones
    
    # Try to complete incomplete JSON (if ends with comma)
    json_content = json_content.rstrip()
    if json_content.endswith(','):
        json_content = json_content[:-1]
    
    # If JSON seems incomplete (truncated), try to close open structures
    # First, check if it's an array
    if json_content.strip().startswith('['):
        open_brackets = json_content.count('[') - json_content.count(']')
        open_braces = json_content.count('{') - json_content.count('}')
        
        # If there are open objects inside array, close first
        if open_braces > 0:
            json_content += '}' * open_braces
        
        # Close open arrays
        if open_brackets > 0:
            json_content += ']' * open_brackets
        elif not json_content.strip().endswith(']'):
            # If started with [ but doesn't have ], add it
            json_content += ']'
    
    # If it's an object and doesn't end with }, try to close
    elif json_content.strip().startswith('{') and not json_content.strip().endswith('}'):
        open_braces = json_content.count('{') - json_content.count('}')
        if open_braces > 0:
            json_content += '}' * open_braces
    
    # Remove trailing commas before attempting to parse
    json_content = re.sub(r',(\s*[}\]])', r'\1', json_content)
    json_content = json_content.rstrip()
    if json_content.endswith(','):
        json_content = json_content[:-1]
    
    # Try to parse JSON
    try:
        return json.loads(json_content)
    except json.JSONDecodeError as e:
        # Try to fix common problems
        # Remove comments (not allowed in standard JSON)
        json_content = re.sub(r'//.*?$', '', json_content, flags=re.MULTILINE)
        json_content = re.sub(r'/\*.*?\*/', '', json_content, flags=re.DOTALL)
        
        # Try to complete truncated JSON more aggressively
        json_content_stripped = json_content.rstrip()
        
        # If ends with comma, remove it
        if json_content_stripped.endswith(','):
            json_content_stripped = json_content_stripped[:-1].rstrip()
        
        # Count open structures
        open_braces = json_content_stripped.count('{') - json_content_stripped.count('}')
        open_brackets = json_content_stripped.count('[') - json_content_stripped.count(']')
        open_strings = json_content_stripped.count('"') % 2  # Unclosed strings
        
        # If there are unclosed strings, try to close them
        if open_strings:
            # Remove last incomplete string if possible
            last_quote = json_content_stripped.rfind('"')
            if last_quote > 0:
                # Check if it's start or end of string
                before = json_content_stripped[:last_quote]
                escaped = before.count('\\') % 2 == 1 if before else False
                if not escaped:
                    # It's start of string, remove it
                    json_content_stripped = json_content_stripped[:last_quote].rstrip()
                    # Remove trailing comma if present
                    if json_content_stripped.endswith(','):
                        json_content_stripped = json_content_stripped[:-1].rstrip()
        
        # Try to close open structures
        completion = ''
        
        # Close objects first (if inside array)
        if open_braces > 0:
            completion += '}' * open_braces
        
        # Close arrays after
        if open_brackets > 0:
            completion += ']' * open_brackets
        
        json_content_stripped += completion
        
        # Try to parse completed JSON
        try:
            return json.loads(json_content_stripped)
        except json.JSONDecodeError:
            pass
        
        # Try again with cleaned original content
        try:
            return json.loads(json_content)
        except json.JSONDecodeError:
            # Last attempt: try to fix trailing commas more aggressively
            json_content = re.sub(r',+(\s*[}\]])', r'\1', json_content)
            try:
                return json.loads(json_content)
            except json.JSONDecodeError:
                # If still fails, return None
                return None
