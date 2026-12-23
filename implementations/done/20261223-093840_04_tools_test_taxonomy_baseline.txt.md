## Goal
- The test-taxonomy baseline no longer lists the deleted unit test (REQ-002 no tool baseline names the module or the class).

## Scope
**Release unit**: removal
- In-Scope: one baseline row deletion.
- Out-of-Scope: every other baseline row and the taxonomy checker itself.

## Assumptions
- The checker reports a baseline module that has become classified, and a row for a missing file is stale; removing the row is the required update (Plan row evidence, checked at plan Step 3).
- Overlaps on this baseline with other Plans are compatible: each Plan removes its own row (Plan Assumptions).

## Design decisions
- Delete the row outright; the file has no successor module to reclassify (REQ-002).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`tools/test_taxonomy_baseline.txt`

### Procedure
1. Delete the row `tests/agent/test_error_injection_service.py<TAB>issues/done/20261119-145310_cliplc012_characterization-test-split.md`.

### Method
- One-line deletion; the comment header and all other rows stay.

### Details
- Land with document 01: after the test file is deleted, the row would name a missing file; before deletion both states are consistent only within the same commit.

## Compatibility considerations
- N/A: baseline data file; `tools/check_test_taxonomy.py` reads it.

## Security considerations
- N/A: baseline data only.

## Rollback considerations
- N/A: revert with the release unit.

## Validation plan
- `uv run python tools/check_test_taxonomy.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `rg -w error_injection_service tools/test_taxonomy_baseline.txt` prints nothing and the taxonomy checker passes (Plan AC-2).

## Out of Scope
- Classifying other unclassified modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the baseline row of the deleted test | Completed | 20261223-121321 | 20261223-121321 | Land with document 01 |
| 2 | Run the taxonomy checker (`rules/tool-gates.md`) | Completed | 20261223-121321 | 20261223-121321 |  |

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
- **Related target files**: `tools/test_taxonomy_baseline.txt`
