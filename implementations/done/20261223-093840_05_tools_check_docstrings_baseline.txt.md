## Goal
- The docstring baseline no longer lists the deleted module (REQ-002 no tool baseline names the module or the class).

## Scope
**Release unit**: removal
- In-Scope: one baseline row deletion.
- Out-of-Scope: every other baseline row and the docstring checker itself.

## Assumptions
- A baseline row for a missing file is stale; removing it is the required update (Plan row evidence, checked at plan Step 3).
- Overlaps on this baseline with other Plans are compatible: each Plan removes its own row (Plan Assumptions).

## Design decisions
- Delete the row outright; the module has no successor whose docstring could inherit the entry (REQ-002).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure
1. Delete the row `agent/error_injection_service.py<TAB>missing separator`.

### Method
- One-line deletion; every other row stays.

### Details
- Land with document 01 in the same commit so the checker never sees a baseline row for a missing file or a missing file without its row.

## Compatibility considerations
- N/A: baseline data file; the docstring checker reads it.

## Security considerations
- N/A: baseline data only.

## Rollback considerations
- N/A: revert with the release unit.

## Validation plan
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `rg -w error_injection_service tools/check_docstrings_baseline.txt` prints nothing and the docstring gate passes (Plan AC-2).

## Out of Scope
- Fixing docstring findings of other modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the baseline row of the deleted module | Completed | 20261223-121321 | 20261223-121321 | Land with document 01 |
| 2 | Run the docstring gate (`rules/tool-gates.md`) | Completed | 20261223-121321 | 20261223-121321 |  |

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
- **Related target files**: `tools/check_docstrings_baseline.txt`
