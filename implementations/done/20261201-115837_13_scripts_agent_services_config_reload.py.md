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
   - Corrections (Step 3a, 2026-12-01, owner decision): the repository root passed to the loader has no
     resolver in the plan or this procedure, so `resolve_repo_root()` was added to
     `scripts/shared/runtime_paths.py` — the only module that already resolves repository-relative roots and
     the only place that handles the compiled-binary case (`__file__` cannot locate the root inside a Nuitka
     `--onefile` payload). The new function follows that module's existing precedence: argument >
     `LLMAGENT_REPO_ROOT` > compiled-adjacent install root > legacy repository root. The file is not a Plan
     target row, so this is recorded as a deviation rather than an unrelated change; rows 13 and 26 both call
     it through that single source. The reference-table gate must be regenerated once at batch end because
     the function is a new public symbol.
2. In the prepare phase, register one reversible step for the snapshot swap through the package public
   API, carrying the previous snapshot as its undo snapshot.
   - Corrections (Step 3a, 2026-12-01, owner decision): `PreparedStep` needs `service` and `field_paths` as
     well as `apply`, so both are taken from the section candidate this step belongs to
     (`service` = `repository_context`, `field_paths` = the changed `repository_context.*` keys), which is
     what keeps the reload report naming the key and never a value (REQ-011). The undo closes over the live
     `AppServices` store captured at the point of the swap, matching `apply_validated_section`'s rule that a
     rollback writes the same instance back (REQ-006). The store is reached through `ctx.services_required`,
     the module's existing accessor, because the snapshot store is optional on `AppServices` (row 10).
3. Keep the candidate build in the candidate phase so a `ConfigReloadValidationError` from any invalid
   source aborts before any live mutation (the module's three-phase contract).
   - Correction (Step 3a, 2026-12-01): the build runs only when the section candidate exists, i.e. only when
     the payload changed a repository_context field, so a no-change reload registers no swap step and stays
     `prepared`, like every other section. The package's `RepositoryContextError` is converted to
     `ConfigReloadValidationError` here, at the boundary, because the package defines its own type and must
     not import the services layer (Decision D1).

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
| 1 | Add the section path and the swap commit step | Completed | 20261201-160331 | 20261201-160331 | section path added; one swap step registered in SECTIONS with the section candidate's service and field_paths; root resolver added to shared/runtime_paths.py per owner decision |
| 2 | Tests: `tests/agent/services/test_config_reload_transaction.py`, `tests/agent/services/test_config_pending_state.py` | Completed | 20261201-180642 | 20261201-180642 | 23 failures all from row 28's unregistered accepted-key set; smoke confirmed swap, reverse-order rollback restores the previous snapshot, and whole-reload rejection before mutation Batch-end re-run 59 passed, 0 failed; the accepted-key red cleared by row 28. Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180656 | 20261201-180656 | fast gates pass except the stale-manifest gate; full sequence at batch end Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | — | — | N/A: no docs/ row in this Plan (amem009 owns it) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | Both test files fail at fixture setup: `build_agent_config` reports `Unknown config keys` for the `repository_context_*` keys because row 28 has not registered `RepositoryContextConfig` in the derived accepted-key set (`_get_valid_production_keys`). All 23 failures share this one cause, so none of them come from this row's change; behavior was confirmed by a targeted smoke run instead. Re-run at batch end after row 28 | No | — |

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
