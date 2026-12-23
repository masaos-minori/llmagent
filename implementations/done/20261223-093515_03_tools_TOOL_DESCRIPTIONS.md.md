## Goal
- Implement REQ-004: describe the new check in the checker's row.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tools/TOOL_DESCRIPTIONS.md`.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Other gov Plans edit other lines of the same files; re-read each target right before editing.
- The wfflow001 Plan edits another tool's row.

## Design decisions
- Change only what the Requirement names; English only.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`
### Procedure
- Edit the `check_needs_confirmation_inventory.py` row that lists what it checks.
### Method
- Edit in place.
### Details
- Add: warns, without changing the exit status, when an open entry's `Line Number` is not a non-blank line of its cited section.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new failure; `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `check_needs_confirmation_inventory.py` show no new finding against a baseline taken before the edit.

## Completion criteria
- `uv run python tools/check_tool_descriptions_sync.py` passes.

## Out of Scope
- Fixing inventory values, other checkers, the exit-status contract, and `check_stale_resolved_markers`' flat lookup.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass; gate on gov003 satisfied in this batch, Gated marker cleared |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass; gate on gov003 satisfied in this batch, Gated marker cleared |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261223-003420_gov006_nc-line-number-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-072931_gov006_nc-line-number-validation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093515
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
