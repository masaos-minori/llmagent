## Goal
Correct the comment on the two modes.

## Scope
**Release unit**: N/A: not part of a release unit
- `tools/_validation_gate_defs.py` only, for `REQ-003` of the Plan.

## Assumptions
- Overlapping frozen Plans edit other parts of the shared files (recorded in the Plan's Assumptions); re-read the file before editing.

## Design decisions
- Comment only.

## Alternatives considered
N/A: decided in the Plan's Design section

## Implementation
### Target file
`tools/_validation_gate_defs.py`
### Procedure
Edit the comment above `MODE_FAST`.
### Method
Reword the one comment line.
### Details
- Replace "fast mode runs only the routing selection" with a statement that fast mode runs the routing selection plus a toolchain gate that declares fast mode and patterns.

## Compatibility considerations
N/A: no public contract; a validation tool and its documents

## Security considerations
N/A: no runtime code, input, or secret is touched

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run ruff check tools/_validation_gate_defs.py`.

## Completion criteria
- The comment matches the selection rule.

## Out of Scope
- Every other file; the files under `scripts/`; the CI workflow.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-152107 | 20261226-152107 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-152107 | 20261226-152107 |  |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261226-113128_flowfix002_bandit-fast-gate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-145200_flowfix002_bandit-fast-gate.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-150252
- **Related target files**: `tools/_validation_gate_defs.py`
