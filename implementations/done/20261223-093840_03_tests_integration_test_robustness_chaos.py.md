## Goal
- The chaos section header names transport error injection instead of the deleted class (REQ-002 no script, test, tool baseline, or registry file names the module or the class).

## Scope
**Release unit**: removal
- In-Scope: one comment header line.
- Out-of-Scope: the chaos cases themselves.

## Assumptions
- The section injects transport errors directly and never used the class (Plan Reference Files).

## Design decisions
- Rename the comment only; case behavior and names of cases stay (REQ-002).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`tests/integration/test_robustness_chaos.py`

### Procedure
1. Change the section 3B header comment from naming the deleted class to naming transport error injection.

### Method
- Comment edit on the header line `# 3B. ErrorInjectionService Chaos`.

### Details
- Land with document 01: before deletion the class exists and the header is merely stale; after deletion an unrenamed header would name a missing class.

## Compatibility considerations
- N/A: comment text only.

## Security considerations
- N/A: test comment only.

## Rollback considerations
- N/A: revert with the release unit.

## Validation plan
- `uv run pytest tests/integration/test_robustness_chaos.py`
- `uv run rg -w ErrorInjectionService scripts tests tools registry docs` must print nothing after all documents of this plan set land (Plan AC-2).

## Completion criteria
- The module no longer names the deleted class and its 19 chaos cases pass.

## Out of Scope
- Chaos scenarios and fixtures.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the section 3B header comment | Completed | 20261223-121321 | 20261223-121345 | Drift: 'its 19 chaos cases' - the chaos module alone has 14 cases; 19 was chaos 14 + deleted unit test 5 in the plan baseline. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-121321 | 20261223-121321 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-002437_replref003_dead-error-injection-service.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015524_replref003_dead-error-injection-service.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093840
- **Related target files**: `tests/integration/test_robustness_chaos.py`
