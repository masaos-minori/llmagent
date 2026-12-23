## Goal
`TurnPersistence.save_many` no longer exists (REQ-002).

## Scope
**Release unit**: write-path removal
- In scope: `scripts/agent/turn_persistence.py`.
- Out of scope: Tool execution behavior and the behavior of `save`, `save_phase_grouped`, and `replace_messages`.

## Assumptions
- Plan order: sessref001 and sessref002 are implemented first; sessref004 follows and edits `replace_messages` conditions and the same repository tests only.
- `save_phase_grouped` has no strict-mode raise and no skip counter for a missing session, so those assertions move to `save` (production behavior of either method is unchanged).

## Design decisions
- Remove or port only what names `save_many`; no other statement changes.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`scripts/agent/turn_persistence.py`

### Procedure
Delete the `save_many` method of `TurnPersistence`.

### Method
`Edit` of the file.

### Details
The method calls `self.session.save_many` and has no production caller. Keep `save`, `save_phase_grouped`, `replace_messages`.

### Companion test files
- `tests/agent/test_turn_persistence.py`
  - Procedure: Port the boundary failure case (`await boundary.save_many([...])` with an injected failure) and the count case (`patch.object(..., "save_many", return_value=1)`) to `save_phase_grouped`; change `session.save_many(...) == 2` in the row-count case to `session.save_phase_grouped(...) == 2`.
  - Validation: `uv run pytest tests/agent/test_turn_persistence.py`: pass; each removed case is replaced by the same case on `save_phase_grouped`.

## Compatibility considerations
No production caller of `save_many` exists (`rg -n "save_many" scripts`: only the definitions and the empty-list call removed in row 1).

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent -k "not slow" -q -p no:randomly` for the touched modules: pass.
- `uv run mypy` on the touched files: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: no `save_many` in the module.

## Out of Scope
- Tool execution behavior and the behavior of `save`, `save_phase_grouped`, and `replace_messages`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-114809 | 20261223-114809 | Implemented; gates and tests/agent pass |
| 2 | Add or update tests per the companion test files | Completed | 20261223-114809 | 20261223-114809 | Implemented; gates and tests/agent pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-114809 | 20261223-114809 | Implemented; gates and tests/agent pass |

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
- **Source issue**: issues/20261223-003102_sessref003_remove-unused-save-many.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014640_sessref003_remove-unused-save-many.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-114000
- **Related target files**: `scripts/agent/turn_persistence.py`, `tests/agent/test_turn_persistence.py`
