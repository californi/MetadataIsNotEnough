# Test Strategist Prompt Template

## GIVEN RECOMMENDATIONS

# Metadata Extractor Prompt Template

## SYSTEM CONTEXT

Components: finsim-transaction-v1, finsim-web-v1, finsim-django-v1, finsim-transaction-v2-3, finsim-web-v2-3, finsim-django-v2-3
Interfaces: None
Endpoints: None

## INFRASTRUCTURE

Resources: {'component': 'finsim-transaction-v1', 'container': 'transaction-service', 'cpu_request': None, 'memory_request': None, 'version': 'current'}, {'component': 'finsim-web-v1', 'container': 'web-frontend', 'cpu_request': None, 'memory_request': None, 'version': 'current'}, {'component': 'finsim-django-v1', 'container': 'django-backend', 'cpu_request': None, 'memory_request': None, 'version': 'current'}, {'component': 'finsim-transaction-v2-3', 'container': 'transaction-service', 'cpu_request': None, 'memory_request': None, 'version': 'new'}, {'component': 'finsim-web-v2-3', 'container': 'web-frontend', 'cpu_request': None, 'memory_request': None, 'version': 'new'}, {'component': 'finsim-django-v2-3', 'container': 'django-backend', 'cpu_request': None, 'memory_request': None, 'version': 'new'}
Replicas: {'component': 'finsim-transaction-v1', 'replicas': 1, 'version': 'current'}, {'component': 'finsim-web-v1', 'replicas': 1, 'version': 'current'}, {'component': 'finsim-django-v1', 'replicas': 1, 'version': 'current'}, {'component': 'finsim-transaction-v2-3', 'replicas': 1, 'version': 'new'}, {'component': 'finsim-web-v2-3', 'replicas': 1, 'version': 'new'}, {'component': 'finsim-django-v2-3', 'replicas': 1, 'version': 'new'}

## CHANGES ANALYSIS

Summary: No changes detected
Number of changes detected: 9
Complexity level: High
Change types: 5 added, 4 removed

## TEST OBJECTIVES

Consider the following when generating test ideas:
- Number of changes: 9 changes detected
- Complexity: High complexity level
- Change types: 5 added, 4 removed
- Coverage requirement: Comprehensive coverage of all detected changes

## TASK

From the context above, recommend TEST TYPES and list concrete TEST IDEAS.
Generate as many test ideas as necessary to comprehensively cover the detected changes.
The number of test ideas should be proportional to:
- The number of changes (9 changes)
- The complexity level (High)
- The types of changes (5 added, 4 removed)

Generate sufficient test ideas to ensure comprehensive coverage.

## METADATA

{
  "timestamp": "",
  "architecture": {
    "components": [
      {
        "name": "finsim-transaction-v1",
        "type": "Deployment",
        "version": "current"
      },
      {
        "name": "finsim-web-v1",
        "type": "Deployment",
        "version": "current"
      },
      {
        "name": "finsim-django-v1",
        "type": "Deployment",
        "version": "current"
      },
      {
        "name": "finsim-transaction-v2-3",
        "type": "Deployment",
        "version": "new"
      },
      {
        "name": "finsim-web-v2-3",
        "type": "Deployment",
        "version": "new"
      },
      {
        "name": "finsim-django-v2-3",
        "type": "Deployment",
        "version": "new"
      }
    ],
    "interfaces": [],
    "endpoints": []
  },
  "infrastructure": {
    "resources": [
      {
        "component": "finsim-transaction-v1",
        "container": "transaction-service",
        "cpu_request": null,
        "memory_request": null,
        "version": "current"
      },
      {
        "component": "finsim-web-v1",
        "container": "web-frontend",
        "cpu_request": null,
        "memory_request": null,
        "version": "current"
      },
      {
        "component": "finsim-django-v1",
        "container": "django-backend",
        "cpu_request": null,
        "memory_request": null,
        "version": "current"
      },
      {
        "component": "finsim-transaction-v2-3",
        "container": "transaction-service",
        "cpu_request": null,
        "memory_request": null,
        "version": "new"
      },
      {
        "component": "finsim-web-v2-3",
        "container": "web-frontend",
        "cpu_request": null,
        "memory_request": null,
        "version": "new"
      },
      {
        "component": "finsim-django-v2-3",
        "container": "django-backend",
        "cpu_request": null,
        "memory_request": null,
        "version": "new"
      }
    ],
    "replicas": [
      {
        "component": "finsim-transaction-v1",
        "replicas": 1,
        "version": "current"
      },
      {
        "component": "finsim-web-v1",
        "replicas": 1,
        "version": "current"
      },
      {
        "component": "finsim-django-v1",
        "replicas": 1,
        "version": "current"
      },
      {
        "component": "finsim-transaction-v2-3",
        "replicas": 1,
        "version": "new"
      },
      {
        "component": "finsim-web-v2-3",
        "replicas": 1,
        "version": "new"
      },
      {
        "component": "finsim-django-v2-3",
        "replicas": 1,
        "version": "new"
      }
    ],
    "limits": [
      {
        "component": "finsim-transaction-v1",
        "container": "transaction-service",
        "cpu_limit": null,
        "memory_limit": null,
        "version": "current"
      },
      {
        "component": "finsim-web-v1",
        "container": "web-frontend",
        "cpu_limit": null,
        "memory_limit": null,
        "version": "current"
      },
      {
        "component": "finsim-django-v1",
        "container": "django-backend",
        "cpu_limit": null,
        "memory_limit": null,
        "version": "current"
      },
      {
        "component": "finsim-transaction-v2-3",
        "container": "transaction-service",
        "cpu_limit": null,
        "memory_limit": null,
        "version": "new"
      },
      {
        "component": "finsim-web-v2-3",
        "container": "web-frontend",
        "cpu_limit": null,
        "memory_limit": null,
        "version": "new"
      },
      {
        "component": "finsim-django-v2-3",
        "container": "django-backend",
        "cpu_limit": null,
        "memory_limit": null,
        "version": "new"
      }
    ]
  },
  "changes": {
    "added": [
      "finsim-v2-3.yaml_1",
      "finsim-v2-3.yaml_2",
      "finsim-v2-3.yaml_0",
      "finsim-v2-3.yaml_4",
      "finsim-v2-3.yaml_3"
    ],
    "removed": [
      "finsim-v1.yaml_1",
      "finsim-v1.yaml_2",
      "finsim-v1.yaml_0",
      "finsim-v1.yaml_3"
    ],
    "modified": [],
    "summary": []
  }
}

## OBJECTIVES


- **Functional**: Test basic functionality and API endpoints (Priority: high)

- **Integration**: Test newly added components and features (Priority: high)

- **Cleanup**: Verify removed components are properly cleaned up (Priority: low)


## TASK

Based on the recommendations above and the metadata provided, derive a compact TEST PLAN.
For each test: goal, preconditions, steps, oracle.

Output as JSON list with fields [id, goal, steps, oracle].