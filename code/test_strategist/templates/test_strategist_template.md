# Validation Strategist Prompt Template

## GIVEN RECOMMENDATIONS

{{ metadata_extractor_output }}

## METADATA

{{ metadata }}

## OBJECTIVES

{% for obj in recommendations %}
- **{{ obj.category }}**: {{ obj.description }} (Priority: {{ obj.priority }})
{% endfor %}

## TASK

Based on the recommendations above and the metadata provided, derive a compact VALIDATION PLAN.
For each validation artifact: goal, preconditions, steps, CLI commands, and oracle.

Output as JSON list with fields [id, goal, steps, cli_commands, oracle].
