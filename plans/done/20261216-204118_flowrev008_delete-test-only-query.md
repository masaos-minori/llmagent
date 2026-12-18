## Goal
- Delete the test-only function `pending_tool_calls()` from `scripts/agent/workflow/tool_call_state_ops.py`, retarget its 17 test call sites onto a test-local helper that no longer passes `store._db`, and let the generator drop its entry from the agent API manifest and the generated reference table.

## Priority
Medium

## Scope
- **In-Scope**: Delete `pending_tool_calls()` and its docstring from `tool_call_state_ops.py`. Add one test-local helper per test file and retarget the 16 call sites in `tests/agent/workflow/test_workflow_state_store.py` and the 1 call site in `tests/agent/workflow/test_workflow_engine.py` without weakening any assertion. Regenerate `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` through `tools/generate_reference_table.py` so the entry disappears.
- **Out-of-Scope**: Deleting `get_tool_call_state()` or any `StateStore` facade method; adding a production "list pending tool calls" read to `StateStore`; changing `classify_stale_pending()`, `reconstruct_replay_directives()`, `get_tool_call_state()` or `record_tool_call()` behavior; changing the `tool_call_state` state vocabulary or dropping the `idx_tool_call_state_task_state` index in `scripts/db/schema_sql.py`; typing `_row_to_state()`; the no-auto-retry filter duplication; other `store._db` usages in the two test files.
- **Dependencies**: The Issue builds on the closed `wfaudit009` issue (it removed the facade copy; this Plan completes the ops-level half). Sequencing: the flowrev006 (no-retry rule once), flowrev013 (type tool-state rows) and flowrev019 (avoid stale-scan requery) work items also edit `tool_call_state_ops.py` and the same two test files, so land one at a time; this Plan lands first of that group. No hard ordering on any Plan that already exists: the flowrev001, flowrev002, flowrev003, flowrev004 and flowrev007 Plans are compatible overlaps (see Assumptions).

## Background
- `scripts/agent/workflow/tool_call_state_ops.py` defines `def pending_tool_calls(db: SQLiteHelper, task_id: str) -> list[ToolCallState]` at line 124. Its docstring says "Test-only helper: exercised by the workflow state-store tests" and names `classify_stale_pending` as the turn-entry stale-detection entry point.
- `rg "pending_tool_calls" scripts` returns only the definition; `StateStore` has no such method. `rg "pending_tool_calls" tests` returns 17 call sites, all of the form `tool_call_state_ops.pending_tool_calls(store._db, task.task_id)`: 1 in `tests/agent/workflow/test_workflow_engine.py` (line 896) and 16 in `tests/agent/workflow/test_workflow_state_store.py` (lines 887, 893, 911, 922, 927, 960, 963, 974, 990, 1024, 1048, 1056, 1072, 1074, 1076, 1215). Confirmed by the consumer scan (`tools/scan_change_consumers.py --seed pending_tool_calls`).
- The function is published as documented API: `registry/manifests/agent_api.yaml` lines 2485-2489 register it (`kind: function`, summary "Return the task's pending tool-call rows, oldest first.") and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` line 292 renders that row. The Issue cites lines 2514-2518 and 295; the current lines are 2485-2489 and 292 (verified 2026-12-16 at this HEAD; the numbers drift as sibling Plans regenerate the files, so the steps cite the entry by name).
- Selection rule of the generator (resolves the Issue's second open question): `tools/generate_reference_table.py` `_extract_public_top_level_symbols()` (line 322) lists every top-level class or function whose name does not start with an underscore, in every module whose file name does not start with an underscore (line 361). The test-only function is therefore listed because it is public by name, not through a deliberate policy; the entry disappears when the function is deleted. `uv run python tools/generate_reference_table.py --check` reports "No drift found" at this HEAD.
- `StateStore.get_connection()` (`scripts/agent/workflow/state_store.py` line 69) is the documented public accessor of the store's `SQLiteHelper`; `get_tool_call_state(db, idempotency_key)` (`tool_call_state_ops.py` line 289) returns one `ToolCallState` by key and is used by `classify_stale_pending()` and by tests.

## Problem
- A function documented as "test-only" appears in the generated public API reference, so a reader looking for a production read of pending tool calls is pointed at an entry no production code uses. The real entry point, `classify_stale_pending()`, does different work: it classifies stale rows and writes `interrupted` or `outcome_unknown`.
- 17 test assertions reach into the private attribute `store._db` to call it, which pins the connection ownership shape of `StateStore` to these tests.
- A query whose contract is "rows still in `pending`" has no production meaning once the classification pass has run, and it drifts further from the domain each time dispatch states are added (`dispatch_starting`, `dispatched`, `response_received`).

## Reason for Change
- The closed `wfaudit009` issue set the rule "for each test-only helper decide: production-consume or delete" with deletion as the default, and removed the facade copy. Its constraint "keep the ops-level query functions (used by the engine) intact" assumed the ops-level function is engine-used; it is not (the engine path is `classify_stale_pending` and `reconstruct_replay_directives`). This Plan completes the remaining half.

## Implementation Intent
- Delete the function; do not add a replacement production method. Each test file gets a small module-level helper `_pending_rows(store, task_id)` that selects the task's `pending` idempotency keys oldest first through `store.get_connection()` and maps each key through the existing production reader `tool_call_state_ops.get_tool_call_state()`, so every retargeted assertion still observes rows as `ToolCallState` objects built by the production row mapper. Assertions that already read through `classify_stale_pending()` keep doing so. Regenerate the manifest and the reference table instead of editing them.

## Requirements
- `REQ-001`: `pending_tool_calls()` and its docstring are deleted from `scripts/agent/workflow/tool_call_state_ops.py`; `get_tool_call_state()`, `classify_stale_pending()`, `reconstruct_replay_directives()`, `record_tool_call()`, `finalize_tool_call()` and `_row_to_state()` are unchanged, and the `idx_tool_call_state_task_state` index in `scripts/db/schema_sql.py` stays.
- `REQ-002`: The 16 call sites in `tests/agent/workflow/test_workflow_state_store.py` call a module-level test-local helper `_pending_rows(store, task_id)` instead of `tool_call_state_ops.pending_tool_calls(store._db, ...)`; the helper reads through `store.get_connection()` and maps rows with `tool_call_state_ops.get_tool_call_state()`; each test keeps the same scenario and the same asserted property (row count, `created_at` ordering, per-field values, `updated_at` bump, task isolation, args hash).
- `REQ-003`: The 1 call site in `tests/agent/workflow/test_workflow_engine.py` (`test_fresh_pending_is_not_listed`) uses an equivalent file-local helper and keeps its `== 1` assertion; neither test file imports the helper from the other.
- `REQ-004`: The `pending_tool_calls` entry is removed from `registry/manifests/agent_api.yaml` and the corresponding row from `docs/23_agent/agent_14_reference-api-subpackages-generated.md` by running `uv run python tools/generate_reference_table.py --manifests --type agent` (no hand edit), and `uv run python tools/generate_reference_table.py --check` reports no drift.
- `REQ-005`: No replacement production read is introduced: `StateStore` and every file under `scripts/` gain no symbol that lists pending tool-call rows, and `rg "pending_tool_calls" scripts tests docs registry` returns no match.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/workflow/test_workflow_state_store.py` | Add the module-level helper `_pending_rows(store, task_id)` (SELECT of `idempotency_key` from `tool_call_state` where `task_id` matches and `state='pending'`, `ORDER BY created_at ASC`, through `store.get_connection().fetchall`, each key mapped through `tool_call_state_ops.get_tool_call_state`) and replace the 16 `tool_call_state_ops.pending_tool_calls(store._db, ...)` calls in `TestToolCallStateOps` with it | The 16 sites must stop passing `store._db` and must survive the function deletion without weakening any assertion | REQ-002, REQ-005, AC-1, AC-2 | 16 call sites at lines 887, 893, 911, 922, 927, 960, 963, 974, 990, 1024, 1048, 1056, 1072, 1074, 1076, 1215 in `TestToolCallStateOps` (line 874); `tool_call_state_ops` already imported at line 19; fixture `store` at line 76 is untyped; `StateStore.get_connection()` at `scripts/agent/workflow/state_store.py:69` (checked in Step 3) | itself | Verified |
| `tests/agent/workflow/test_workflow_engine.py` | Add a file-local helper with the same query and mapping and replace the single call at line 896 in `test_fresh_pending_is_not_listed` | The engine test reaches into `store._db` for the same removed function | REQ-003, REQ-005, AC-1, AC-2 | One call site at `tests/agent/workflow/test_workflow_engine.py:896` in `test_fresh_pending_is_not_listed` (line 889); `tool_call_state_ops` imported at line 15; existing file-local helpers `_attempt_lease_rows`, `_attempt_count` at lines 97-140 show the convention (checked in Step 3) | itself | Verified |
| `scripts/agent/workflow/tool_call_state_ops.py` | Delete `pending_tool_calls()` (def at line 124 through its `return` at line 135) including its docstring and the `idx_tool_call_state_task_state` rationale it holds | The function has no caller in `scripts/` and its own docstring says test-only | REQ-001, REQ-005, AC-1, AC-3 | `rg "pending_tool_calls" scripts` returns only the definition at line 124; `StateStore` has no such method (`state_store.py` defs at lines 141-192 delegate only to record, finalize, classify and reconstruct); `get_tool_call_state` at line 289 is used by `classify_stale_pending`; the index is defined at `scripts/db/schema_sql.py:260`; 12540 B file size, radon `pending_tool_calls` A (2) (checked in Step 3) | `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/test_mcp_call_recovery.py` | Verified |
| `registry/manifests/agent_api.yaml` | Regenerate with `uv run python tools/generate_reference_table.py --manifests --type agent` so the `pending_tool_calls` entry (lines 2485-2489: `kind: function`, `name`, `signature`, `summary`) disappears; no hand edit | The manifest registers the deleted function as documented API | REQ-004, AC-4 | Entry at `registry/manifests/agent_api.yaml:2485-2489`; generator selection rule at `tools/generate_reference_table.py:322-363` lists every public top-level symbol, so regeneration drops it; `--check` reports "No drift found" at this HEAD (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Re-render the guarded block from the manifest in the same regeneration so row 292 for `pending_tool_calls` disappears; no prose edit | The generated reference table renders the deleted entry | REQ-004, AC-4 | Row at `docs/23_agent/agent_14_reference-api-subpackages-generated.md:292`; the file is a guarded generated block (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/state_store.py` | Confirms `StateStore` has no pending-listing method and exposes `get_connection()` (line 69) as the public accessor used by the helper | REQ-002, REQ-005 |
| `scripts/db/schema_sql.py` | Holds the `tool_call_state` DDL and `idx_tool_call_state_task_state` (line 260), which must stay | REQ-001 |
| `tools/generate_reference_table.py` | Defines the public-symbol selection rule (lines 322-363) and the `--manifests` and `--check` modes | REQ-004 |
| `tests/agent/test_mcp_call_recovery.py` | Uses `get_tool_call_state`; must stay green and unmodified | REQ-001 |
| `tests/agent/workflow/test_workflow_status_vocabulary.py` | Imports `tool_call_state_ops`; must stay green and unmodified | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002, REQ-003, REQ-005): `rg "pending_tool_calls" scripts tests docs registry` returns no match, and no assertion in the two test files passes `store._db` to a pending-row query.
- `AC-2` (REQ-002, REQ-003): `tests/agent/workflow/test_workflow_state_store.py` and `tests/agent/workflow/test_workflow_engine.py` pass with the same test functions over the same scenarios, the same number of assertions per retargeted test (17 retargeted expressions in total: 16 and 1), and each test asserts the property it asserted before (row count, `created_at` ordering, field values, `updated_at` bump, task isolation, args hash).
- `AC-3` (REQ-001): `uv run pytest tests/agent/workflow` and `uv run pytest tests/agent` pass; `get_tool_call_state()`, `classify_stale_pending()`, `reconstruct_replay_directives()` and `record_tool_call()` behave as before and `idx_tool_call_state_task_state` remains in `scripts/db/schema_sql.py`.
- `AC-4` (REQ-004): `uv run python tools/generate_reference_table.py --check` reports no drift, and `registry/manifests/agent_api.yaml` and the generated doc contain no `pending_tool_calls` entry.
- `AC-5` (REQ-005): `StateStore` and `scripts/` define no new symbol that lists pending tool-call rows (`git diff` of `scripts/` is a pure deletion).

## Tests
- `REQ-002`: run `uv run pytest tests/agent/workflow/test_workflow_state_store.py` after the helper swap while the function still exists, then again after the deletion.
- `REQ-003`: run `uv run pytest tests/agent/workflow/test_workflow_engine.py` likewise.
- `REQ-001`: run `uv run pytest tests/agent/workflow` then `uv run pytest tests/agent`; run `uv run mypy scripts/agent/workflow` and `uv run ruff check scripts/agent/workflow tests/agent/workflow`.
- `REQ-004`: run `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_contract_drift.py`.
- Mutation check (`REQ-002`): make the `pending` classification in `classify_stale_pending()` skip a row and confirm `test_classify_stale_pending_only_expired_rows_and_idempotent` and `test_finalize_scoped_key_leaves_other_task_row_pending` fail; these observe the production read directly (`store.classify_stale_pending(...)` results) next to the retargeted helper reads.
- No new test is added: the 17 retargeted sites keep the coverage the function had.

## Documentation Impact
- Update required, generated only (`REQ-004`): the agent subpackage reference table `docs/23_agent/agent_14_reference-api-subpackages-generated.md` is re-rendered from `registry/manifests/agent_api.yaml` by `tools/generate_reference_table.py`. The agent chapters of `docs/23_agent/` and the schema reference in `docs/41_db/` contain no narrative sentence describing "pending tool-call rows" as an inspectable query (consumer scan: the only doc hits are the generated row and an unrelated ADR test citation), so no prose edit is planned. `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` line 373 documents the index only and stays correct.

## Assumptions
- The owner wants no production "list pending tool calls" read. The Issue's AI Implementation Instruction defaults to deletion and the closed `wfaudit009` issue sets deletion as the default posture; no document or Plan states a need for such a read. Falsifiable: if an owner statement or a Plan names a diagnostics or `/debug` consumer of a pending-row read, this Plan is superseded by a `StateStore` facade method instead.
- Inclusion of the function in the manifest is generator behavior by construction (every public top-level symbol), not a deliberate policy to list test helpers. Falsifiable: `uv run python tools/generate_reference_table.py --manifests --type agent` after the deletion removes the entry and `--check` is clean; if the entry remains, the selection rule differs from `tools/generate_reference_table.py:322-363` and the manifest row needs a hand edit.
- A test-local helper that queries through `store.get_connection()` is preferred over a new facade method (the Issue's AI instruction). `get_connection()` is the documented public accessor, so the retargeted tests no longer touch the private `_db`. Falsifiable: a reviewer finds that `get_connection()` is itself deprecated or planned for removal; the Related file `scripts/agent/workflow/state_store.py` shows it is current and used by `tests/agent/workflow/test_adapter_store_ownership.py`.
- The helper maps every selected key through `get_tool_call_state()` rather than through the private `_row_to_state()`, so a later typing change to `_row_to_state` (flowrev013) is exercised through production code and does not require a test edit.
- Each helper reproduces the original SQL ordering `ORDER BY created_at ASC` verbatim; the ordering and tie behavior of the retargeted assertions are unchanged.
- Overlap judgment with existing Plans, all compatible and order-independent: the flowrev001, flowrev002, flowrev004 and flowrev007 Plans edit other regions of `tests/agent/workflow/test_workflow_state_store.py` or `tests/agent/workflow/test_workflow_engine.py` (import lines, lease tests, and one added test), none of which touches `TestToolCallStateOps` pending assertions; the flowrev003 Plan edits the `finalize_tool_call` guard in `tool_call_state_ops.py` (lines 113-116), the adjacent function above the deleted one, so the two hunks do not overlap but line numbers shift; the flowrev001 and flowrev002 Plans regenerate `registry/manifests/agent_api.yaml` and the generated doc, and regeneration is deterministic from source, so whichever lands last yields the same result. Implementation steps cite symbols and entries by name, not by line, for that reason. Falsifiable: `uv run python tools/check_plan_target_overlaps.py --plan` after the freeze lists the overlapping Plans and a textual conflict appears when two of them are applied in sequence.
- The diff-cover baseline is not run because the planned `scripts/` diff is deletion-only (no added line for `diff-cover` to measure); the threshold of `rules/toolchain.md` section 7 (`--fail-under=90`) still applies at implementation and is expected to pass unchanged.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner plans a production read of pending tool-call rows (diagnostics) | No document or Plan states such a need; the default in Assumptions is deletion | Owner confirmation at implementation review; if confirmed, supersede this Plan with a `StateStore` facade method | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/workflow/test_workflow_state_store.py` | Modify | Low: tests only | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_engine.py` | Modify | Low: tests only | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/tool_call_state_ops.py` | Modify | Low: no caller in `scripts/`; 17 test sites retargeted in the same change | 7 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low: generated file, one entry removed | 53 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low: generated file, one row removed | 32 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B classification: five target rows (more than 3 files). Architecture, dependency and operational inspection found nothing beyond the Issue: the function has one definition, 17 test call sites and two generated mentions; there is no importer chain to change (`tool_call_state_ops` stays imported by the tests for `get_tool_call_state`, `_resolved_target` and the other still-used members). `lint-imports` is unaffected by a deletion; no process, port or lock is involved; no dependency upgrade.
- Decision (alternatives): (a) delete and retarget onto a test-local helper (chosen, per the Issue's AI instruction); (b) add `StateStore.pending_tool_calls()` as a facade method (rejected: re-creates the method `wfaudit009` removed and makes a test-only read a production contract); (c) retarget onto `reconstruct_replay_directives()` (rejected: it selects `state='interrupted'` and `retry_class='retryable'`, so it cannot observe `pending` rows). Compatibility impact: none for production; the only external-facing change is one removed row in the generated reference.
- Helper shape: query `SELECT idempotency_key FROM tool_call_state WHERE task_id=? AND state='pending' ORDER BY created_at ASC` through `store.get_connection().fetchall(...)`, then return `[tool_call_state_ops.get_tool_call_state(conn, r["idempotency_key"]) for r in rows]` with a `None` guard. The store's row factory is `sqlite3.Row` (`state_store.py:61`, `row_factory=True`), so `r["idempotency_key"]` works. The helper is duplicated once in each test file (about 10 lines) rather than shared through a conftest or an import between test modules.
- Consumer scan (`uv run python tools/scan_change_consumers.py --seed pending_tool_calls`): target rows are the 17 test sites in the two test files, the manifest entry and the generated doc row; reference rows are `tests/agent/test_mcp_call_recovery.py`, `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/integration/test_call_state_crash_injection_across_processes.py` and `tests/integration/test_call_state_matrix_across_processes.py` (they import `tool_call_state_ops` or `ToolCallState` but call neither the function); not affected: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:187` (the candidate cites an unrelated test node, not the function), and `tests/db/test_schema_validation_per_database.py` plus `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` (they pin the index, which stays).
- Predictable fallout check: module size: `tool_call_state_ops.py` shrinks (12540 B, far below the 32768 B gate), the two test files grow by about 10 lines each and are not under `scripts/` or `tools/`; skill size: not affected (no covered instruction file edited); pinned counts: not affected (no test pins the number of manifest entries for this file; `--check` covers the generated pair); tool inventory: not affected (no `tools/*.py` change); generated blocks: affected and handled by the `--manifests --type agent` regeneration in Phase 4.
- Validation quality baseline: `radon cc scripts/agent/workflow/tool_call_state_ops.py -s` gives `pending_tool_calls` A (2), `classify_stale_pending` B (9), no function above B; `vulture scripts/ --min-confidence 80` reports nothing in the target file (three pre-existing findings in `scripts/rag/`); `bandit -r scripts/ -c pyproject.toml` reports no medium or high finding attributable to the target file (8 medium and 34 high-confidence findings repo-wide are pre-existing). Persisted schema check: not affected, no DDL, schema version or migration changes.

## Implementation steps
1. **Phase 1: Retarget the state-store tests (function still present, independently green)**
   - [ ] Add the module-level helper `_pending_rows(store, task_id)` and replace the 16 call sites in `tests/agent/workflow/test_workflow_state_store.py`, one test at a time, keeping every assertion (REQ-002, REQ-005; `tests/agent/workflow/test_workflow_state_store.py`).
   - [ ] Run `uv run pytest tests/agent/workflow/test_workflow_state_store.py` and `uv run ruff check tests/agent/workflow` (REQ-002).
2. **Phase 2: Retarget the engine test (independently green)**
   - [ ] Add the file-local helper and replace the call at the `test_fresh_pending_is_not_listed` site in `tests/agent/workflow/test_workflow_engine.py` (REQ-003, REQ-005; `tests/agent/workflow/test_workflow_engine.py`).
   - [ ] Run `uv run pytest tests/agent/workflow/test_workflow_engine.py` (REQ-003).
3. **Phase 3: Delete the function**
   - [ ] Delete `pending_tool_calls()` and its docstring from `scripts/agent/workflow/tool_call_state_ops.py`; touch nothing else in the file (REQ-001, REQ-005; `scripts/agent/workflow/tool_call_state_ops.py`).
   - [ ] Run `uv run pytest tests/agent/workflow`, `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow tests/agent/workflow` (REQ-001).
4. **Phase 4: Regenerate the manifest and the reference table**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests --type agent`; confirm the diff of `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` removes only the `pending_tool_calls` entry and row, then run `uv run python tools/generate_reference_table.py --check` (REQ-004; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`).
5. **Phase 5: Deployment and verification**
   - [ ] Run `uv run pytest tests/agent`, `rg "pending_tool_calls" scripts tests docs registry` (expect no match), `uv run python tools/check_contract_drift.py` and `uv run python tools/run_validation_gates.py` (REQ-001, REQ-004, REQ-005; `scripts/agent/workflow/tool_call_state_ops.py`).
   - [ ] Deploy hand-off: `scripts/` changes, so deployment follows `skills/deploy/SKILL.md`; its prerequisite is that the change is committed and pushed first, and deploying is the user's decision (approval gate) (REQ-001; `scripts/agent/workflow/tool_call_state_ops.py`).

### Release units
**Unit**: delete-and-regenerate | **Phases**: 3, 4 | **Reason**: after Phase 3 deletes the function, `tools/generate_reference_table.py --check` (a pre-commit gate and a `repo_scan` test) reports manifest drift until Phase 4 regenerates the pair, so the two phases cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_engine.py` | Unit: retargeted tests before and after the deletion | `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_workflow_engine.py` | Pass, same scenarios and assertion counts |
| `scripts/agent/workflow/tool_call_state_ops.py` | Unit and package suites, then agent suite | `uv run pytest tests/agent/workflow` then `uv run pytest tests/agent` | Pass |
| `scripts/agent/workflow/tool_call_state_ops.py` | Mutation check on `classify_stale_pending()` | Make the pending classification skip a row, run `uv run pytest tests/agent/workflow/test_workflow_state_store.py`, then revert | The classify tests fail; reverted tree passes |
| `scripts/agent/workflow/tool_call_state_ops.py`, `tests/agent/workflow/test_workflow_state_store.py` | Static: type and lint | `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow tests/agent/workflow`, `uv run ruff format --check tests/agent/workflow` | No finding |
| `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Generated-reference drift and contract drift | `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_contract_drift.py` | No drift found |
| Whole change | Residual-reference scan and gates | `rg "pending_tool_calls" scripts tests docs registry`, `uv run python tools/run_validation_gates.py` | No match; gates pass |
| `scripts/agent/workflow/tool_call_state_ops.py` | Diff coverage (deletion-only diff) | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Threshold 90 met (no added lines to measure) |

## Risks
- **Risk**: A retargeted assertion is weakened (for example a row-count check becomes a presence check) so coverage drops → **Mitigation**: retarget one site at a time with the helper returning the same `ToolCallState` list and the same ordering SQL; AC-2 requires the same asserted property per test, and the mutation check confirms the classify tests still fail on a skipped row.
- **Risk**: The helper's `store.get_connection()` or `get_tool_call_state()` use hides a behavior difference from the old `store._db` call (row factory, uncommitted reads) → **Mitigation**: `get_connection()` returns the same `SQLiteHelper` instance as `_db` (pinned by `TestStateStoreGetConnection` in `tests/agent/workflow/test_workflow_state_store.py`), and the old function also used `fetchall` plus `_row_to_state` on that connection.
- **Risk**: Sibling work items that edit `tool_call_state_ops.py` and the same test files (flowrev006, flowrev013, flowrev019, and the existing flowrev003 Plan) conflict textually or break a cited line number → **Mitigation**: land one at a time with this Plan first of its group; steps cite symbols and entries by name; adjacent hunks (the `finalize_tool_call` guard) do not overlap the deleted function.
- **Risk**: Regeneration of the manifest and doc by a sibling Plan lands between Phase 3 and Phase 4 and shifts line numbers → **Mitigation**: regeneration is deterministic from source and the steps cite the entry by name; re-run `--check` after rebasing.
- **Risk**: A later need for a production pending read makes the deletion wasteful → **Mitigation**: UNK-01 is recorded as a falsifiable assumption; reintroducing a documented `StateStore` method is a small, separate change.
- **Risk**: Blast radius of the symbol is low (rg shows 17 references in 2 test files and none in `scripts/`; below the 10-file and 20-reference thresholds of `rules/toolchain.md`) → **Mitigation**: none beyond the targeted-then-package-then-agent test order in the Validation plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the 16 state-store test sites to the test-local `_pending_rows` helper in `tests/agent/workflow/test_workflow_state_store.py` | Completed | — | 20261218-165510 |  |
| 2 | Retarget the engine test site in `tests/agent/workflow/test_workflow_engine.py` | Completed | — | 20261218-165510 |  |
| 3 | Delete `pending_tool_calls()` from `scripts/agent/workflow/tool_call_state_ops.py` | Completed | — | 20261218-165510 | Release unit with step 4 |
| 4 | Regenerate `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Completed | — | 20261218-165510 | Release unit with step 3 |
| 5 | Final verification and deploy hand-off to `skills/deploy/SKILL.md` | In Progress | 20261218-170941 | — | Implementation and verification complete; deploy hand-off awaits owner confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-192406_03_scripts_agent_workflow_tool_call_state_ops.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261217-192406_04_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261217-192406_05_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135108_flowrev008_delete-test-only-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-204118
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_engine.py`, `scripts/agent/workflow/tool_call_state_ops.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (delete the function); `tool_call_state_ops.py:124-135` | `scripts/agent/workflow/tool_call_state_ops.py` | Phase 3 | AC-1, AC-3 | `uv run pytest tests/agent/workflow`, mypy, ruff | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (retarget sites), Constraints (coverage must not drop); 16 sites in the state-store test | `tests/agent/workflow/test_workflow_state_store.py` | Phase 1 | AC-1, AC-2 | `uv run pytest tests/agent/workflow/test_workflow_state_store.py`, mutation check | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (retarget sites); engine test line 896 | `tests/agent/workflow/test_workflow_engine.py` | Phase 2 | AC-1, AC-2 | `uv run pytest tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (remove manifest entry, regenerate), Documentation Impact; manifest lines 2485-2489 | `registry/manifests/agent_api.yaml` | Phase 4 | AC-4 | `uv run python tools/generate_reference_table.py --check` | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact; generated doc line 292 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Phase 4 | AC-4 | `uv run python tools/generate_reference_table.py --check` | Confirmed by repository evidence |
| REQ-005 | Issue AI Implementation Instruction (no new facade method), Constraints | `scripts/agent/workflow/tool_call_state_ops.py` | Phase 3, Phase 5 | AC-1, AC-5 | `rg "pending_tool_calls" scripts tests docs registry` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-192406 -->
