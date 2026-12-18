## Goal
- Make `scripts/agent/workflow/attempt_ops.py` the single module that writes the `attempts` table start and finish paths by moving `begin_stage_if_new()`, `_validate_lease_duration()` and `is_event_processed()` into it from `scripts/agent/workflow/idempotency_ops.py`, deleting `idempotency_ops.py`, and updating every code, test, generated and normative-doc reference to the deleted path, with no behavior change.

## Priority
Medium

## Scope
- **In-Scope**: move the three functions verbatim into `attempt_ops.py`; repoint `StateStore.begin_stage_if_new()` and its docstring; repoint five test files (imports, the string patch target, one stale comment); delete `idempotency_ops.py`; regenerate `registry/manifests/agent_api.yaml` and the generated block of `docs/23_agent/agent_14_reference-api-subpackages-generated.md`; update the ADR Implementation References entry and the two narrative sole-writer sentences.
- **Out-of-Scope**: the `artifact_ops.py` merge (flowrev001); the status-vocabulary guard duplication (flowrev003); the strict-int validator duplication (flowrev004); the ISO timestamp format consolidation (flowrev005); any change to lease duration configuration, lease margin or lease renewal; any schema or `scripts/db/schema_sql.py` change; any change to `WorkflowEngine`.
- **Dependencies**: This change relocates `lease_expires_from()` and its call site after the flowrev005 change has rewritten that function body, so it follows the flowrev005 plan (structured bullet below). The flowrev001 plan edits the same `state_store.py` import block, the same two test files and the same generated manifest; the overlap is compatible (see Assumptions), so no ordering is imposed. The wfaudit009 work named by the Issue is done and closed.
  - **Depends on**: plans/20261216-202059_flowrev005_own-iso-timestamp-format.md | phase 3 | flowrev005 phase 3 rewrites `lease_expires_from()` in `scripts/agent/workflow/attempt_ops.py` to call `format_iso_utc`; this plan then adds code beside it and moves its sole production caller into the same module, so the two edits must not be applied in the opposite order.

## Background
- `attempts` rows are written by two modules one import apart. `scripts/agent/workflow/attempt_ops.py` (2081 B) holds `get_owner_id()`, `lease_expires_from()` and `finish_attempt()`. `scripts/agent/workflow/idempotency_ops.py` (3954 B) holds `_validate_lease_duration()`, `is_event_processed()` and `begin_stage_if_new()`, and imports `get_owner_id` and `lease_expires_from` from `attempt_ops` (line 9). Both sizes are far below the 32768 B module gate (checked in Step 3).
- `begin_stage_if_new()` is the sole writer of running `attempts` rows (it also inserts the `processed_events` row in the same `begin_immediate()` transaction) and `finish_attempt()` is the sole writer that closes them. The production chain is `WorkflowEngine.run_stage` -> `StateStore.begin_stage_if_new()` -> `idempotency_ops.begin_stage_if_new()`; the engine imports neither ops module.
- Lease semantics are split three ways: `_validate_lease_duration()` (idempotency_ops), `lease_expires_from()` (attempt_ops) and `workflow_engine._LEASE_MARGIN_SEC`.
- Four documents pin the split: the ADR `adr_02_02_001` Implementation References (line 281), `docs/41_db/db_02_architecture_and_schema-schema-reference.md` (line 46), `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` (line 170), and the generated `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (lines 273-274), which is rendered from `registry/manifests/agent_api.yaml` (lines 2387, 2392).
- Corrected understanding from Step 3 (no discrepancy with the verified Issue): the live importers of `idempotency_ops` are `state_store.py` (import block line 21, docstring line 125, call line 130) and five test files (`test_workflow_state_store.py:22` plus the patch string at line 245, `test_workflow_engine.py:16`, `test_workflow_status_vocabulary.py:22` plus the comment at line 31, `test_workflow_stage_persistence.py:12`, `test_state_store.py:416`). `rg idempotency_ops` over `scripts`, `tests`, `docs`, `registry` and hidden config files finds nothing else live; the hits under `tools/check_archived_status_baseline.txt` and `.opencode/verification/` name archived procedure file names and a generated radon dump, not the module path, and are untouched.

## Problem
The split separates one table's lifecycle by accident of history: tracing "how does an attempt start, get a lease and end" needs two modules plus the engine, a lease-rule change must be applied in both in the right order, and `attempt_ops.py` is named like the attempt CRUD module while the attempt insert lives elsewhere. Four documents are pinned to the current split, so a later move of `begin_stage_if_new()` would silently invalidate them unless they change in the same change.

## Reason for Change
`wftaskapi001` consolidated the task-persistence side into `task_ops`. The attempt and lease side is the remaining half and carries the lease invariant documented in ADR `adr_02_02_001`.

## Implementation Intent
Move `begin_stage_if_new()`, `_validate_lease_duration()` and `is_event_processed()` from `idempotency_ops.py` into `attempt_ops.py`, delete `idempotency_ops.py`, and keep every function name, signature, return value and transaction behavior unchanged. `StateStore.begin_stage_if_new()` keeps its name and keeps delegating, now to one module. Update the docs that name the deleted path. The mirror move (lease helpers into `idempotency_ops.py`, delete `attempt_ops.py`) is the rejected alternative; only one module may remain.

## Requirements
- `REQ-001`: `scripts/agent/workflow/attempt_ops.py` defines `_validate_lease_duration()`, `is_event_processed()` and `begin_stage_if_new()` with the bodies, signatures, docstrings, return values and `begin_immediate()` transaction shape (no explicit `commit()`) that `idempotency_ops.py` has today, alongside `get_owner_id()`, `lease_expires_from()` and `finish_attempt()`; `begin_stage_if_new()` calls the two lease helpers as same-module names; the file gains only the `uuid` and `AttemptRecord` imports it needs.
- `REQ-002`: `StateStore.begin_stage_if_new()` in `scripts/agent/workflow/state_store.py` delegates to `attempt_ops.begin_stage_if_new` with unchanged arguments, `idempotency_ops` is removed from the `from agent.workflow import (...)` block, and the docstring says "Delegates to attempt_ops.begin_stage_if_new"; the `StateStore` public signatures and `WorkflowEngine` are untouched.
- `REQ-003`: The five test files that import the deleted module import the same names from `agent.workflow.attempt_ops` (merged into the existing `attempt_ops` import line where one exists), the string patch target at `tests/agent/workflow/test_workflow_state_store.py:245` becomes `agent.workflow.attempt_ops.get_owner_id`, and the comment at `tests/agent/workflow/test_workflow_status_vocabulary.py:31` names `attempt_ops` instead of `idempotency_ops`; no assertion changes.
- `REQ-004`: `scripts/agent/workflow/idempotency_ops.py` is deleted and `rg "idempotency_ops" scripts tests docs registry` returns no live reference.
- `REQ-005`: `registry/manifests/agent_api.yaml` is regenerated (not hand-edited) and the generated block of `docs/23_agent/agent_14_reference-api-subpackages-generated.md` is re-rendered so both list `is_event_processed` and `begin_stage_if_new` under `scripts/agent/workflow/attempt_ops.py` and no `idempotency_ops.py` entry remains.
- `REQ-006`: The ADR `adr_02_02_001` Implementation References entry, the `db_02` sole-writer sentence and the `agent_03_03` line 170 stamping sentence name `scripts/agent/workflow/attempt_ops.py` as the sole writer of `attempts` rows; no invariant text changes.
- `REQ-007`: No other behavior changes: `lease_expires_at` keeps the `Z` format, `owner_id` and `lease_expires_at` stay stamped in the same transaction as the insert, `finish_attempt()` keeps its status-vocabulary guard, and the lease and status tests, `tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports`, mypy, ruff and the ADR and reference gates stay green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/attempt_ops.py` | Move `_validate_lease_duration()`, `is_event_processed()` and `begin_stage_if_new()` in verbatim; add `import uuid` and `AttemptRecord` to the `agent.workflow.models` import; drop nothing | The module that owns `finish_attempt()` and the lease helpers must also own the attempt-start insert | REQ-001, REQ-007, AC-1, AC-2, AC-6 | `scripts/agent/workflow/attempt_ops.py:18-52` holds `get_owner_id`, `lease_expires_from`, `finish_attempt`; it already imports `SQLiteHelper`, `_now`, `parse_iso_utc` and `ATTEMPT_STATUSES`; the moved source is `scripts/agent/workflow/idempotency_ops.py:13-97`; 2081 B plus 3954 B stays under the 32768 B gate; radon cc grades A (checked in Step 3) | `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py` | Verified |
| `scripts/agent/workflow/state_store.py` | Remove `idempotency_ops` from the package import block; call `attempt_ops.begin_stage_if_new(...)` in `StateStore.begin_stage_if_new()`; rewrite the "Delegates to idempotency_ops" docstring | The facade is the only production entry point and must stop naming the deleted module | REQ-002, REQ-007, AC-2 | Import block lines 18-23 (`idempotency_ops` at line 21), docstring line 125, call line 130; `attempt_ops.finish_attempt` is already called at line 111 (checked in Step 3) | `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `tests/agent/workflow/test_workflow_state_store.py` | Replace `from agent.workflow.idempotency_ops import begin_stage_if_new, is_event_processed` with imports from `agent.workflow.attempt_ops` (merged with the existing `finish_attempt` import line); change the patch string at line 245 to `agent.workflow.attempt_ops.get_owner_id` | The file imports the module being deleted and patches `get_owner_id` in the module that defines the caller | REQ-003, AC-3 | Imports at lines 21-22; `patch("agent.workflow.idempotency_ops.get_owner_id", ...)` at line 245; after the move `begin_stage_if_new` resolves `get_owner_id` in `attempt_ops` globals, so the origin-module patch is correct (checked in Step 3) | itself | Verified |
| `tests/agent/workflow/test_workflow_engine.py` | Replace `from agent.workflow.idempotency_ops import is_event_processed` with `from agent.workflow.attempt_ops import is_event_processed` | The file imports the module being deleted | REQ-003, AC-3 | Import at line 16; `is_event_processed` used at line 168 (checked in Step 3) | itself | Verified |
| `tests/agent/workflow/test_state_store.py` | Change the function-local `from agent.workflow.idempotency_ops import begin_stage_if_new` at line 416 to `attempt_ops` | The test imports the module being deleted | REQ-003, AC-3 | Local import at line 416 inside `test_resumed_stage_reexecutes_after_recovery` (checked in Step 3) | itself | Verified |
| `tests/agent/workflow/test_workflow_status_vocabulary.py` | Replace the `idempotency_ops` import at line 22 with an `attempt_ops` import merged into line 21; update the comment at line 31 to name `attempt_ops` | The file imports the module being deleted and carries a stale writer-location comment | REQ-003, AC-3 | Imports at lines 21-22; comment "attempts: idempotency_ops INSERT running" at line 31 (checked in Step 3) | itself | Verified |
| `tests/agent/workflow/test_workflow_stage_persistence.py` | Replace the `idempotency_ops` import at line 12 with an `attempt_ops` import merged into line 11; keep every test including `test_begin_stage_if_new_idempotent` | The file imports the module being deleted; its test name is cited by the ADR index | REQ-003, AC-3 | Imports at lines 10-12; `test_begin_stage_if_new_idempotent` is cited by `docs/10_adr/adr_01_index.md:192` and the ADR test table (checked in Step 3) | itself | Verified |
| `scripts/agent/workflow/idempotency_ops.py` | Delete the module | Every function it holds now lives in `attempt_ops.py`, so the file would be dead code | REQ-004, AC-1 | 3954 B, three functions; its only importers are `state_store.py` and the five test files (consumer scan and `rg` in Step 3) | `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` | Verified |
| `registry/manifests/agent_api.yaml` | Regenerate with `uv run python tools/generate_reference_table.py --manifests --type agent` so the two `idempotency_ops.py` entries (lines 2387, 2392) become `attempt_ops.py` entries | The manifest is generated from live sources and drifts once the module moves | REQ-005, AC-4 | Entries for `is_event_processed` and `begin_stage_if_new` at lines 2387-2397 under `scripts/agent/workflow/idempotency_ops.py` (checked in Step 3) | N/A: generated file, validated by `tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Re-render the guarded block from the manifest in the same regeneration; no prose edit | The generated reference lists rows 273-274 under the deleted module | REQ-005, AC-4 | Rows at lines 273-274 name `scripts/agent/workflow/idempotency_ops.py` (checked in Step 3) | N/A: generated file, validated by `tools/generate_reference_table.py --check` | Verified |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | In Implementation References change the entry at line 281 to `scripts/agent/workflow/attempt_ops.py` with `begin_stage_if_new()`; change no invariant text and no test citation | The ADR names the deleted path as an implementation reference | REQ-006, AC-5 | Line 281 `scripts/agent/workflow/idempotency_ops.py` - `begin_stage_if_new()`; INV-08 (line 173) names only the function (checked in Step 3) | N/A: documentation, validated by `tools/check_adr_invariant_matrix.py`, `tools/check_adr_reference.py` and `tools/check_adr_structure.py` | Verified |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Change the sole-writer sentence at line 46 to name `agent/workflow/attempt_ops.py::begin_stage_if_new()` | The sentence names the deleted module as the sole writer of `attempts` rows | REQ-006, AC-5 | Line 46 `agent/workflow/idempotency_ops.py::begin_stage_if_new()` - the sole writer of `attempts` rows (checked in Step 3) | N/A: documentation, validated by the docs gates in the Validation plan | Verified |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Change the parenthetical path in the stamping sentence at line 170 to `scripts/agent/workflow/attempt_ops.py` | The sentence names the deleted module as the sole production writer | REQ-006, AC-5 | Line 170 `(scripts/agent/workflow/idempotency_ops.py)` (checked in Step 3) | N/A: documentation, validated by the docs gates in the Validation plan | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/workflow_engine.py` | Confirms the engine reaches both functions only through `StateStore` and supplies the lease duration (`_LEASE_MARGIN_SEC`), so it needs no edit | REQ-002, REQ-007 |
| `scripts/agent/workflow/models.py` | Defines `AttemptRecord` and `ATTEMPT_STATUSES`, the two names `attempt_ops.py` must import without a cycle | REQ-001 |
| `tests/agent/workflow/test_stale_recovery_lease.py` | Imports only `attempt_ops` (line 292) and holds the lease-format assertions used by the mutation check; needs no repoint | REQ-007 |
| `docs/10_adr/adr_01_index.md` | Cites `test_begin_stage_if_new_idempotent` (line 192), which must keep existing | REQ-003, REQ-006 |
| `.importlinter` | Import contracts the merged module must keep satisfying (no new cross-package import is added) | REQ-007 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-004): `attempt_ops.py` is the only module in `scripts/agent/workflow/` that writes the `attempts` start and finish paths, `idempotency_ops.py` does not exist, and `rg "idempotency_ops" scripts tests docs registry` returns no match.
- `AC-2` (REQ-001, REQ-002): `StateStore.begin_stage_if_new()` and `StateStore.finish_attempt()` keep their signatures and behavior, `WorkflowEngine` is unmodified, and `begin_stage_if_new()` keeps `begin_immediate()` and has no `commit()` call.
- `AC-3` (REQ-003): the five test files import from `agent.workflow.attempt_ops`, the patch target is `agent.workflow.attempt_ops.get_owner_id`, and `uv run python tools/check_mock_patch_targets.py` reports no finding.
- `AC-4` (REQ-005): `uv run python tools/generate_reference_table.py --check` reports no drift and the manifest and generated doc list the two functions under `attempt_ops.py`.
- `AC-5` (REQ-006): the three narrative docs name `attempt_ops.py` as the sole `attempts` writer and the ADR gates (`check_adr_invariant_matrix.py`, `check_adr_reference.py`, `check_adr_structure.py`, `check_adr_preservation.py`) pass.
- `AC-6` (REQ-007): `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports`, `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow` and `uv run pytest tests/agent` pass, and the mutation check fails as stated under Tests.

## Tests
- `TEST-1` (REQ-001, REQ-003, REQ-007): run `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_workflow_status_vocabulary.py` first (lease and status assertions), then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`. No new test is written: the move keeps every existing assertion, and the existing tests already cover lease stamping, the lease-duration rejection, duplicate-event rejection and the owner-id failure atomicity.
- `TEST-2` (REQ-007): mutation check. Temporarily make `lease_expires_from()` return the legacy `datetime('now')` format and confirm `tests/agent/workflow/test_stale_recovery_lease.py` fails; revert the mutation.
- `TEST-3` (REQ-003): mutation check for the patch target. Leave the patch string at `agent.workflow.idempotency_ops.get_owner_id` after the module is deleted and confirm the test at `test_workflow_state_store.py:245` errors; this proves the repointed target is the one that takes effect.

## Documentation Impact
Documentation update is required (REQ-005, REQ-006). The per-domain docs are located through `docs/00_index.md` "Document References by Task": the ADR `adr_02_02_001` (Implementation References entry only), the `db_02` schema reference (the lease sole-writer sentence) and `agent_03_03` (the stamping sentence at line 170) are edited by hand; `agent_14` is regenerated, not hand-edited. Edited docs require the docs gates in the Validation plan.

## Assumptions
- Adopted default (the Issue's Implementation Intent): the attempt-start path merges into `attempt_ops.py` and `idempotency_ops.py` is deleted, rather than the mirror move. Falsifiable: if the owner states that the idempotency check is a separate concern (the Issue's wontfix branch), this plan is withdrawn and the boundary is recorded in `agent_03_03` instead; the Issue found no doc or rule that records such a boundary today.
- The flowrev001 plan overlaps this plan on `scripts/agent/workflow/state_store.py` (the `from agent.workflow import (...)` block: it removes `artifact_ops` at line 19, this plan removes `idempotency_ops` at line 21; different symbols, different lines of the block), on `tests/agent/workflow/test_workflow_state_store.py` and `tests/agent/workflow/test_workflow_stage_persistence.py` (it edits the `artifact_ops` imports and artifact tests, this plan the `idempotency_ops` imports at lines 12 and 22 and the patch string), and on the generated `registry/manifests/agent_api.yaml` and `agent_14` block (regeneration is derived from live source, so either order converges). Judged compatible, no ordering imposed; the two edits only merge-conflict textually when adjacent import lines change, and the second to land re-reads the block.
- The flowrev005 plan also edits `scripts/agent/workflow/attempt_ops.py` and `scripts/agent/workflow/state_store.py`. Different regions: it rewrites the `lease_expires_from()` return and adds a `format_iso_utc` import in `attempt_ops.py` and rewrites `purge_finished_workflow_events()` in `state_store.py`. Compatible provided flowrev005 phase 3 lands first, which the `Depends on` bullet records; this plan does not change `lease_expires_from()`.
- Moving the functions into `attempt_ops.py` does not create an import cycle: `attempt_ops.py` already imports `agent.workflow.models` (`ATTEMPT_STATUSES`), and `AttemptRecord` is defined in the same module; the only importer of `attempt_ops` besides tests is `state_store.py`, and `attempt_ops` imports nothing from `state_store`.
- `deploy/` holds no reference to `agent.workflow.idempotency_ops` (surveyed 2026-12-16 per the Issue; the repository-wide `rg` in Step 3 found none outside the listed files), so no deploy script row is needed.
- The flowrev015 plan edits `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` at the `verify` stage-table row (line 110) and the turn-end ownership sentence (line 121); this plan edits only the stamping sentence at line 170. Disjoint lines and unrelated claims, so the overlap is compatible and no ordering is imposed.
- The flowrev007 plan edits `tests/agent/workflow/test_workflow_engine.py` by adding tracer and no-op span tests; this plan changes only the `is_event_processed` import at line 16. Disjoint regions, compatible, no ordering imposed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The flowrev001 plan (the Issue's sequencing dependency) is not yet Completed; its edits to the shared `state_store.py` import block, two shared test files and the generated manifest may land before or after this plan | Which plan lands first | plans/20261216-202422_flowrev001_merge-artifact-ops-module.md; judged compatible, the later implementer re-reads the import block and re-runs `uv run python tools/generate_reference_table.py --manifests --type agent` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/attempt_ops.py` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/state_store.py` | Modify | Medium | 6 | High (98% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_engine.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_state_store.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_status_vocabulary.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_stage_persistence.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/idempotency_ops.py` | Delete | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 53 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 32 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (13 target files, a module deletion, generated-reference change). Architecture: `attempt_ops` sits in `agent.workflow` and imports `db`, `shared` and `agent.workflow.models` only; the merge adds no new import edge and removes one intra-package edge (`idempotency_ops` -> `attempt_ops`), so the `.importlinter` contracts are unaffected. `lint-imports` is still run as validation.
- Decision: the surviving module is `attempt_ops.py` (alternatives: the mirror move into `idempotency_ops.py`, or keeping both). Rationale: `finish_attempt()` and the lease helpers already live there, `StateStore` already imports it, and the name matches the table it owns. Compatibility impact: the module path `agent.workflow.idempotency_ops` disappears; its only importers are the files in the target table, so nothing outside the repository changes, and the `StateStore` API is unchanged. `lease_expires_from()` is referenced after the move as a same-module name (flowrev005 will already have routed it through `format_iso_utc`).
- Consumer scan (`tools/scan_change_consumers.py --seed idempotency_ops` and `--seed begin_stage_if_new`): `scripts` candidates are `state_store.py` only (target row 2); `tests` candidates are the five files (target rows 3-7); `docs` candidates are the ADR, `db_02`, `agent_03_03` and `agent_14` (target rows 10-13 and the generated row 9); `adr_01_index.md:192` cites `test_begin_stage_if_new_idempotent` by test name only (not affected: the test keeps its name and file) and `adr_02_02_001:187` cites a `test_workflow_engine.py` node unrelated to the module path (not affected). The many `StateStore.begin_stage_if_new` mentions in `tests/agent/test_orchestrator.py`, `tests/agent/test_repl.py`, `tests/agent/test_session_persister.py` and others go through the `StateStore` facade, whose signature is unchanged (not affected). Testmon was used (`.testmondata` 3.1 days old).
- Predictable fallout: module size `attempt_ops.py` about 5.8 KB against 32768 B (not affected); skill size not applicable (no skill or rule file changes); pinned counts: no test pins the module count of `scripts/agent/workflow/` (not affected); tool inventory not applicable; generated blocks affected, covered by target rows 9 and 10; `tools/check_archived_status_baseline.txt` names an archived procedure file, not the module (not affected).
- The string patch at `test_workflow_state_store.py:245` patches the symbol in the module where `begin_stage_if_new` looks it up, so it must become the `attempt_ops` path; `tools/check_mock_patch_targets.py` is the gate for this class of mistake.
- Persisted schema: no schema, DDL or migration change (`rules/persisted-schema-change.md` does not apply).
- Phase order inside the plan keeps every phase testable: the functions are added to `attempt_ops.py` first while `idempotency_ops.py` still exists, callers and tests are repointed next, the module is deleted only once `rg` shows no importer, and docs are regenerated last.
- Validation baseline (Step 5): `radon cc` grades A for every function of both modules (highest `_validate_lease_duration` A (4)); `vulture scripts/agent/workflow --min-confidence 80` and `bandit -r scripts/agent/workflow -c pyproject.toml` report zero findings on the scanned scope. The diff-cover baseline is recorded by the implementation phase per `rules/toolchain.md` section 7 (the moved lines are exercised by existing tests); the change must reach the 90 percent diff-cover threshold, and because lines move without new logic it is expected to pass without new tests.

## Implementation steps
1. **Phase 1: Move the attempt-start path into the attempt module**
   - [ ] Add `_validate_lease_duration()`, `is_event_processed()` and `begin_stage_if_new()` verbatim to `scripts/agent/workflow/attempt_ops.py`, add `import uuid` and `AttemptRecord`, call the lease helpers as same-module names; `idempotency_ops.py` still exists (REQ-001, REQ-007; `scripts/agent/workflow/attempt_ops.py`).
2. **Phase 2: Repoint the facade**
   - [ ] Call `attempt_ops.begin_stage_if_new(...)`, drop `idempotency_ops` from the import block and rewrite the docstring (REQ-002; `scripts/agent/workflow/state_store.py`).
3. **Phase 3: Repoint the tests**
   - [ ] Repoint imports and the patch string (REQ-003; `tests/agent/workflow/test_workflow_state_store.py`).
   - [ ] Repoint the import (REQ-003; `tests/agent/workflow/test_workflow_engine.py`).
   - [ ] Repoint the local import (REQ-003; `tests/agent/workflow/test_state_store.py`).
   - [ ] Repoint the import and fix the comment (REQ-003; `tests/agent/workflow/test_workflow_status_vocabulary.py`).
   - [ ] Repoint the import (REQ-003; `tests/agent/workflow/test_workflow_stage_persistence.py`).
   - [ ] Run the lease and status tests first, then `uv run pytest tests/agent/workflow` (REQ-003, REQ-007).
4. **Phase 4: Delete the emptied module**
   - [ ] Delete the module after `rg "idempotency_ops" scripts tests` shows no importer left (REQ-004; `scripts/agent/workflow/idempotency_ops.py`).
5. **Phase 5: Regenerate the reference and update the normative docs**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests --type agent`, then `--check` (REQ-005; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`).
   - [ ] Update the three narrative path mentions (REQ-006; `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`).
6. **Phase 6: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands including the mutation check, `uv run python tools/run_validation_gates.py` and the docs gates (REQ-007; covers `scripts/agent/workflow/attempt_ops.py` and `scripts/agent/workflow/state_store.py`).
   - [ ] Deployment: `scripts/` changes, so hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (approval gate). No `config/` change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/state_store.py` | Unit: lease, status and persistence tests first, then the package, then the agent suite | `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_stale_recovery_lease.py tests/agent/workflow/test_workflow_status_vocabulary.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent` | All pass with no assertion edited |
| `scripts/agent/workflow/attempt_ops.py` | Mutation: legacy `datetime('now')` lease format | Edit `lease_expires_from()` temporarily, run `uv run pytest tests/agent/workflow/test_stale_recovery_lease.py` | The lease test fails; mutation reverted |
| `tests/agent/workflow/test_workflow_state_store.py` | Static: patch target gate | `uv run python tools/check_mock_patch_targets.py` | No finding |
| `scripts/agent/workflow/` | Static | `uv run ruff check scripts/agent/workflow tests/agent/workflow`, `uv run mypy scripts/agent/workflow`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports` | All clean, import contracts kept |
| `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Generated-reference drift | `uv run python tools/generate_reference_table.py --check` | `No drift found` |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | ADR gates | `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_preservation.py` | All pass; only the reference path changed |
| the three edited docs | Docs gates (`rules/tool-gates.md`) | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_japanese.py` | All pass |
| whole change | Aggregate gate | `git add -N` each new file, then `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` section 7 | Applicable gates pass; diff-cover at least 90 percent |
| whole change | Repository search | `rg "idempotency_ops" scripts tests docs registry` | No match |

## Risks
- **Risk**: A patch target left on the deleted module path makes the owner-id atomicity test error, or patches a symbol the code no longer looks up → **Mitigation**: the string at `test_workflow_state_store.py:245` is an explicit requirement (REQ-003), `tools/check_mock_patch_targets.py` and `TEST-3` check it.
- **Risk**: The move silently changes the transaction shape (an added `commit()`, or the lease stamp moved outside `begin_immediate()`) and breaks the ADR lease invariant → **Mitigation**: REQ-001 requires verbatim bodies; AC-2 states the no-`commit()` shape; the existing lease, atomicity and duplicate-event tests run first.
- **Risk**: The lease `Z` format regresses and `_classify_running_attempts()` stops parsing deadlines → **Mitigation**: `lease_expires_from()` is not edited here; `TEST-2` proves `test_stale_recovery_lease.py` detects a format change.
- **Risk**: The flowrev005 plan lands after this one and edits `lease_expires_from()` in a moved context, or the flowrev001 plan conflicts textually on the shared import block and test files → **Mitigation**: the structured `Depends on` bullet orders flowrev005 first; the flowrev001 overlap is compatible and the later implementer re-reads the import block (UNK-01).
- **Risk**: A regenerated manifest or `agent_14` block differs from a hand edit, or the generated block is edited by hand → **Mitigation**: both are regenerated only with `generate_reference_table.py` and verified with `--check` (AC-4).
- **Risk**: Editing the ADR trips the invariant or preservation gates → **Mitigation**: only the Implementation References path changes, no invariant or test-citation text; four ADR gates are in the Validation plan.
- **Risk**: A runbook or deploy script names the module path → **Mitigation**: `rg` over `scripts`, `tests`, `docs`, `registry` and hidden config files found none and `deploy/` was surveyed 2026-12-16; the production deploy is a separate user-approved hand-off.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the three functions into `scripts/agent/workflow/attempt_ops.py` | Completed | 20261218-131546 | 20261218-131546 | Three functions moved verbatim; flowrev005 precondition held before the move. |
| 2 | Repoint `StateStore.begin_stage_if_new()` in `scripts/agent/workflow/state_store.py` | Completed | 20261218-131546 | 20261218-131546 | Facade delegation and docstring repointed to attempt_ops. |
| 3 | Repoint the five test files and the patch string | Completed | 20261218-131546 | 20261218-131546 | Five test files and the patch string repointed; TEST-3 confirmed the repointed target is effective. |
| 4 | Delete `scripts/agent/workflow/idempotency_ops.py` | Completed | 20261218-131546 | 20261218-131546 | Module deleted after no importer remained; no live reference left in scripts or tests. |
| 5 | Regenerate the manifest and agent_14 block; update the ADR, db_02 and agent_03_03 path mentions | Completed | 20261218-131546 | 20261218-131546 | Manifest and agent_14 block regenerated (entries re-attributed); the three prose mentions now name attempt_ops.py. |
| 6 | Verification, mutation check, gates, and deployment hand-off | In Progress | 20261218-131546 | — | Verification complete: full validation gates pass, diff-cover threshold met, module size and lint-imports green. TEST-2 named the wrong file: test_stale_recovery_lease.py does not exercise lease_expires_from(), the failing tests are in test_workflow_state_store.py and test_workflow_engine.py; consider adding coverage there. Deployment hand-off is an approval gate and is not executed; awaiting owner decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-191856_01_scripts_agent_workflow_attempt_ops.py.md | 1,6 | Procedure | Completed | — | — |
| implementations/20261217-191856_02_scripts_agent_workflow_state_store.py.md | 2,6 | Procedure | Completed | — | — |
| implementations/20261217-191856_03_tests_agent_workflow_test_workflow_state_store.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-191856_06_tests_agent_workflow_test_workflow_status_vocabulary.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-191856_08_scripts_agent_workflow_idempotency_ops.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261217-191856_09_registry_manifests_agent_api.yaml.md | 5 | Procedure | Completed | — | — |
| implementations/20261217-191856_10_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261217-191856_11_docs_10_adr_adr_02_02_001_agent-workflow-engine-mandatory.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261217-191856_12_docs_41_db_db_02_architecture_and_schema-schema-reference.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261217-191856_13_docs_23_agent_agent_03_03_turn-processing-flow-workflow-engine.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-202745
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_stage_persistence.py`, `scripts/agent/workflow/idempotency_ops.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (relocate the start insert, lease validation and event check); Implementation Intent | `scripts/agent/workflow/attempt_ops.py` | 1, 6 | AC-1, AC-2, AC-6 | TEST-1, TEST-2: `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py` | Explicit in issue |
| REQ-007 | Issue Constraints; Acceptance Criteria 4; Testing Expectations | `scripts/agent/workflow/attempt_ops.py` | 1, 6 | AC-1, AC-2, AC-6 | TEST-1, TEST-2: `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (drop the module from the import block, update Delegates docstrings) | `scripts/agent/workflow/state_store.py` | 2, 6 | AC-2 | TEST-1, TEST-2: `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-007 | Issue Constraints; Acceptance Criteria 4; Testing Expectations | `scripts/agent/workflow/state_store.py` | 2, 6 | AC-2 | TEST-1, TEST-2: `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (repoint five test files, patch string, stale comment) | `tests/agent/workflow/test_workflow_state_store.py` | 3 | AC-3 | TEST-1, TEST-3: `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (repoint five test files, patch string, stale comment) | `tests/agent/workflow/test_workflow_engine.py` | 3 | AC-3 | TEST-1, TEST-3: `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (repoint five test files, patch string, stale comment) | `tests/agent/workflow/test_state_store.py` | 3 | AC-3 | TEST-1, TEST-3: `tests/agent/workflow/test_state_store.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (repoint five test files, patch string, stale comment) | `tests/agent/workflow/test_workflow_status_vocabulary.py` | 3 | AC-3 | TEST-1, TEST-3: `tests/agent/workflow/test_workflow_status_vocabulary.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (repoint five test files, patch string, stale comment) | `tests/agent/workflow/test_workflow_stage_persistence.py` | 3 | AC-3 | TEST-1, TEST-3: `tests/agent/workflow/test_workflow_stage_persistence.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (delete the emptied module); Acceptance Criteria 1 | `scripts/agent/workflow/idempotency_ops.py` | 4 | AC-1 | TEST-1: `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (regenerate the manifest); Documentation Impact | `registry/manifests/agent_api.yaml` | 5 | AC-4 | N/A: generated or documentation file, validated by the Validation plan gates (`generate_reference_table.py --check`, docs and ADR gates) | Confirmed by repository evidence |
| REQ-005 | Issue Required Changes (regenerate the manifest); Documentation Impact | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 5 | AC-4 | N/A: generated or documentation file, validated by the Validation plan gates (`generate_reference_table.py --check`, docs and ADR gates) | Confirmed by repository evidence |
| REQ-006 | Issue Required Changes (update ADR and narrative docs); Documentation Impact | `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | 5 | AC-5 | N/A: generated or documentation file, validated by the Validation plan gates (`generate_reference_table.py --check`, docs and ADR gates) | Confirmed by repository evidence |
| REQ-006 | Issue Required Changes (update ADR and narrative docs); Documentation Impact | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 5 | AC-5 | N/A: generated or documentation file, validated by the Validation plan gates (`generate_reference_table.py --check`, docs and ADR gates) | Confirmed by repository evidence |
| REQ-006 | Issue Required Changes (update ADR and narrative docs); Documentation Impact | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | 5 | AC-5 | N/A: generated or documentation file, validated by the Validation plan gates (`generate_reference_table.py --check`, docs and ADR gates) | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-191856 -->
