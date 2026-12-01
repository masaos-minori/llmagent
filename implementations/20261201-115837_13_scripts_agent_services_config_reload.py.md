## Goal
Add the Repository Context step to the `/reload` commit order so an invalid source set rejects the whole
reload (REQ-004; Decision D3 reload model).

## Scope
- Add `repository_context` to the reloadable section paths and register one commit step for the snapshot
  swap.
- No change to `scripts/agent/services/config_reload_transaction.py`: the existing fixed commit order and
  rollback cover the new step.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The new section is hot-reloadable through its registry entries (row 3), so `registry_for("repository_context")`
  already classifies its keys; this module adds no classification logic of its own.
- The candidate snapshot is built during the candidate phase through the package public API (row 8); the
  commit step only swaps a candidate that already passed as a unit, so a failure before commit leaves live
  state untouched.
- `scripts/agent/services/config_outcome_classification.py` is a reference file.

## Design decisions
- The swap step is registered in the existing `SECTIONS` phase (`scripts/agent/services/config_reload_transaction.py:47`),
  the same phase the other section values use, so the fixed order and the reverse-order rollback are not
  redefined.
- Whole-reload rejection follows the documented commit order
  (`docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md:65`): any invalid source aborts before the
  commit phase, and the active snapshot keeps the snapshot it had.

## Alternatives considered
- A dedicated `CommitPhase` value for the snapshot. Rejected: the transaction module is not a target row,
  and the existing phase order already defines the behavior the issue requires.

## Implementation
### Target file
`scripts/agent/services/config_reload.py`

### Procedure
1. Add `repository_context` to the reloadable section paths at `scripts/agent/services/config_reload.py:105`.
2. In the prepare phase, register one reversible step for the snapshot swap through the package public
   API, carrying the previous snapshot as its undo snapshot.
3. Keep the candidate build in the candidate phase so a `ConfigReloadValidationError` from any invalid
   source aborts before any live mutation (the module's three-phase contract).

### Method
- Follow the module's existing prepare-a-step-per-change shape (`scripts/agent/services/config_reload.py:124`),
  so the new step is one more entry in the same loop rather than a special case.

### Details
- Module size stays under the 24576 B gate (16631 B now).
- A failed swap step triggers the existing reverse-order rollback; the active snapshot keeps the previous
  value.

## Compatibility considerations
- `tests/agent/services/test_config_reload.py` asserts classification per section (`tests/agent/services/test_config_reload.py:1010`)
  and is extended by row 20, not by this document.
- `tests/agent/services/test_config_reload_transaction.py` and `tests/agent/services/test_config_pending_state.py`
  assert the transaction behavior for the new step; neither is this row's companion because this row names
  two test files.

## Security considerations
- The reload report names the failing key, never a value (`skills/DESIGN.md` No secrets in output).

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/services/test_config_reload_transaction.py tests/agent/services/test_config_pending_state.py -v`
  (row 13's Related Tests; Validation plan row 7 full suite).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- A reload with an invalid source is rejected as a whole and the live snapshot is unchanged; a valid
  reload swaps the snapshot through the fixed commit order.

## Out of Scope
- Registry entries (row 3), loader validation stages (row 9), the diagnostics rows.
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the section path and the swap commit step | Pending | — | — | — |
| 2 | Tests: `tests/agent/services/test_config_reload_transaction.py`, `tests/agent/services/test_config_pending_state.py` | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/services/config_reload.py`
