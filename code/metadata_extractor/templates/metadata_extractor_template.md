# Metadata Extractor Prompt Template

## SYSTEM CONTEXT

Components: {% if components %}{% for comp in components %}{{ comp.get('name', comp) if comp is mapping else comp }}{% if not loop.last %}, {% endif %}{% endfor %}{% else %}None{% endif %}
Interfaces: {% if interfaces %}{% for iface in interfaces %}{{ iface.get('name', iface) if iface is mapping else iface }}{% if not loop.last %}, {% endif %}{% endfor %}{% else %}None{% endif %}
Endpoints: {% if endpoints %}{% for ep in endpoints %}{{ ep.get('path', ep) if ep is mapping else ep }}{% if not loop.last %}, {% endif %}{% endfor %}{% else %}None{% endif %}

## INFRASTRUCTURE

Resources: {% if resources %}{% for res in resources %}{{ res.get('component', res.get('type', res)) if res is mapping else res }}{% if not loop.last %}, {% endif %}{% endfor %}{% else %}None{% endif %}
Replicas: {% if replicas %}{% for rep in replicas %}{{ rep.get('component', rep) if rep is mapping else rep }}: {{ rep.get('replicas', rep.get('count', rep)) if rep is mapping else rep }}{% if not loop.last %}, {% endif %}{% endfor %}{% else %}None{% endif %}

## CHANGES ANALYSIS

Summary: {{ change_summary }}
Number of changes detected: {{ changes_count }}
Complexity level: {{ complexity_level }}
Change types: {{ change_types }}

## VALIDATION OBJECTIVES

Consider the following when generating validation ideas:
- Number of changes: {{ changes_count }} changes detected
- Complexity: {{ complexity_level }} complexity level
- Change types: {{ change_types }}
- Coverage requirement: Comprehensive coverage of all detected changes

## TASK

From the context above, recommend VALIDATION TYPES and list concrete VALIDATION IDEAS.
Generate as many validation ideas as necessary to comprehensively cover the detected changes.
The number of validation ideas should be proportional to:
- The number of changes ({{ changes_count }} changes)
- The complexity level ({{ complexity_level }})
- The types of changes ({{ change_types }})

Generate sufficient validation ideas to ensure comprehensive exploratory coverage.
