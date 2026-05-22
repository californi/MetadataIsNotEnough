# Test Strategist Prompt Template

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
