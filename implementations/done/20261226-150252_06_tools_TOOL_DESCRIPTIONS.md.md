## Goal
Keep the two `run_validation_gates.py` rows accurate.

## Scope
**Release unit**: N/A: not part of a release unit
- `tools/TOOL_DESCRIPTIONS.md` only, for `REQ-003` of the Plan.

## Assumptions
- Overlapping frozen Plans edit other parts of the shared files (recorded in the Plan's Assumptions); re-read the file before editing.

## Design decisions
- Change only the clause that describes fast mode.

## Alternatives considered
N/A: decided in the Plan's Design section

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`
### Procedure
Edit both rows that name `run_validation_gates.py` in the description tables.
### Method
Extend the `(fast mode)` wording of each row.
### Details
- Each row that maps fast mode to the `rules/tool-gates.md` checkers gains: plus the `bandit` scan for `scripts/` Python changes.

## Compatibility considerations
N/A: no public contract; a validation tool and its documents

## Security considerations
N/A: no runtime code, input, or secret is touched

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/check_tool_descriptions_sync.py`.

## Completion criteria
- Both rows name the exception.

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
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
