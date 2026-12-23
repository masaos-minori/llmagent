## Goal
`SessionMessageRepository.save_many` no longer exists and no comment names it (REQ-002, REQ-003).

## Scope
**Release unit**: write-path removal
- In scope: `scripts/agent/session_message_repo.py`.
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
`scripts/agent/session_message_repo.py`

### Procedure
Delete `save_many` and reword the two mentions.

### Method
`Edit` of the file.

### Details
- `replace_messages`: the comment `matching save_many's guard ("nothing persisted" contract)` becomes `matching the "nothing persisted" contract of the other writers`.
- `save_phase_grouped` docstring: replace `Unlike :meth:`save_many` (implicit autocommit per call), this runs` by `This runs`.
- Row construction stays in `_build_message_rows` (single owner).
- Removed repository cases and their replacements: `test_save_many_increments_no_session_counter` -> `test_save_increments_no_session_counter`; `test_strict_mode_save_many_raises_on_no_session` -> `test_strict_mode_save_raises_on_no_session`. All other `save_many` cases (multiple rows, invalid roles, empty list, no session no-op, tool-call serialization, DB exception, all-invalid, None content, strict-mode None content, invalid-role counter, row counts, and the seeding calls) are renamed and run on `save_phase_grouped`.

### Companion test files
- `tests/agent/test_session_message_repo.py`
  - Procedure: Port the repository cases: `TestSaveMany` becomes cases on `save_phase_grouped` (multiple, invalid roles, no session, empty, tool-call serialization, DB exception, all invalid); the three no-session and strict-mode `save_many` cases are removed because `save` has the same cases (`test_save_increments_no_session_counter`, `test_strict_mode_save_raises_on_no_session`); the none-content, seeding, and row-count cases are ported to `save_phase_grouped`. List of replaced cases is in Details.
  - Validation: `uv run pytest tests/agent/test_session_message_repo.py`: pass.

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261223-003102_sessref003_remove-unused-save-many.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014640_sessref003_remove-unused-save-many.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-114000
- **Related target files**: `scripts/agent/session_message_repo.py`, `tests/agent/test_session_message_repo.py`
