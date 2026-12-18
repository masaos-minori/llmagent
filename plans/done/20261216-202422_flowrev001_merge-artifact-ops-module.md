## Goal
- Delete the one-function module `scripts/agent/workflow/artifact_ops.py` by moving the `artifacts` INSERT into `StateStore.record_artifact()` in `scripts/agent/workflow/state_store.py`, with the public method signature, the `ArtifactRef` return value, the stored columns and the self-commit unchanged.

## Priority
Low

## Scope
- **In-Scope**: Inlining the insert, id generation, `created_at` stamp, commit and `ArtifactRef` construction into `StateStore.record_artifact()`; removing `artifact_ops` from the `state_store.py` import block; repointing every test use of `agent.workflow.artifact_ops.record_artifact` (in `tests/agent/workflow/test_workflow_stage_persistence.py` and `tests/agent/workflow/test_workflow_state_store.py`) to the facade; deleting `scripts/agent/workflow/artifact_ops.py`; regenerating `registry/manifests/agent_api.yaml` and the generated block of `docs/23_agent/agent_14_reference-api-subpackages-generated.md`.
- **Out-of-Scope**: Changing which stage writes artifacts or adding artifact reads; the `WorkflowEngine` call site (`scripts/agent/workflow/workflow_engine.py`); moving `ArtifactRef` out of `agent.workflow.models`; folding `attempt_ops.py` with `idempotency_ops.py` (flowrev002); splitting `state_store.py` or `workflow_engine.py`; the alternative of moving the function into `task_ops.py`.
- **Dependencies**: The Issue names flowrev002 (merge the attempt and lease operations; no plan yet at the time of writing, so named by id only) as editing the same `state_store.py` import block. The Issue states either landing order is acceptable, so this is a sequencing note, not a dependency: whichever lands second rebases its import-block edit onto the other. The flowrev005 plan (single ISO timestamp format owner) also edits `state_store.py`; the overlap is judged compatible in Assumptions.

## Background
- `scripts/agent/workflow/artifact_ops.py` (1016 B) holds one function, `record_artifact(db, task_id, stage_id, uri, workflow_id=None, attempt_number=None) -> ArtifactRef`: it builds `artifact_id = str(uuid.uuid4())`, stamps `created_at` with `shared.json_utils.now_iso`, INSERTs one row into `artifacts` (columns `artifact_id, task_id, stage_id, uri, created_at, workflow_id, attempt_number`), calls `db.commit()`, and returns `ArtifactRef(artifact_id, task_id, stage_id, uri, created_at)` (verified in Step 2 against the file).
- Production call graph has one path: `scripts/agent/workflow/workflow_engine.py:454` calls `self._store.record_artifact(...)`; `scripts/agent/workflow/state_store.py:19` imports `artifact_ops` and `StateStore.record_artifact()` (lines 193-212) delegates to it. `rg -n "artifact_ops|record_artifact" scripts` finds no other production site (checked in Step 3).
- `state_store.py` (19095 B) already imports `ArtifactRef` (line 24) and `now_iso as _now` (line 15, used at line 302), but not `uuid`; the inlined body needs `import uuid`. `tools/check_module_size.py` reports every `scripts/` module at most 32768 B, so absorbing roughly 0.6 KB stays far inside the gate.
- Corrected understanding (Step 2, verified against current tests): the test imports are in two files, and `tests/agent/workflow/test_workflow_state_store.py` uses the ops function in four places, not three: `test_record_artifact` (line 309), `test_store_facade_record_artifact_delegates` (lines 315-322, a facade-versus-ops comparison whose premise disappears), and `test_get_artifact_uris` (lines 372-373, which the Issue did not list; it seeds two rows through `record_artifact(store._db, ...)`). `tests/agent/workflow/test_workflow_stage_persistence.py` (lines 93-119) calls `record_artifact(db, ...)` on a bare in-memory `SQLiteHelper` fixture named `db`, so repointing it to the facade needs a `StateStore` fixture that file does not have today.
- `registry/manifests/agent_api.yaml:2365-2368` registers `scripts/agent/workflow/artifact_ops.py` / `record_artifact`; `docs/23_agent/agent_14_reference-api-subpackages-generated.md:269` renders it. `StateStore.record_artifact` itself is not a manifest entry (methods are not listed), so regeneration only removes the module row. `uv run python tools/generate_reference_table.py --check` reports `No drift found` before the change.
- `docs/10_adr/adr_01_index.md:192` cites `tests/agent/workflow/test_workflow_stage_persistence.py::test_begin_stage_if_new_idempotent`; that test is not touched, but the file must keep that test name.
- `rg "artifact_ops"` outside `issues/`, `plans/`, `implementations/` and `requires/done/` finds only `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `scripts/agent/workflow/artifact_ops.py`, `scripts/agent/workflow/state_store.py` and the two test files (checked in Step 3).
- `.importlinter` reports 10 contracts kept, 0 broken before the change; the new import (`uuid`) is stdlib.

## Problem
- A whole module serves one method of one class. The call chain is `WorkflowEngine` to `StateStore.record_artifact()` to `artifact_ops.record_artifact()`, so the module adds an import, a file and a second docstring without a boundary: both files know the `artifacts` table. Tests importing the private function also make the private module look like a public seam.

## Reason for Change
- `artifact_ops.py` is the only sub-2 KB single-function ops module in `scripts/agent/workflow/`, and `StateStore.record_artifact()` is its single production entry point, which makes this the cheapest moment to consolidate.

## Implementation Intent
- Move the body of `record_artifact()` into `StateStore.record_artifact()` as the facade's own implementation, using the store's `self._db`; delete `artifact_ops.py`; repoint the artifact tests to the facade; regenerate the reference manifest and doc block. Keep the insert columns, commit behavior and returned `ArtifactRef` fields identical. Default for the Issue's open question (layout convention): absorb into `state_store.py`, as the Issue's AI Implementation Instruction states.

## Requirements
- `REQ-001`: `StateStore.record_artifact()` in `scripts/agent/workflow/state_store.py` performs the `artifacts` INSERT itself (same seven columns, `uuid.uuid4()` id, `now_iso` stamp), commits on its own connection, and returns an `ArtifactRef` with the same five fields; its signature is unchanged and `artifact_ops` is no longer imported or mentioned.
- `REQ-002`: `tests/agent/workflow/test_workflow_stage_persistence.py` no longer imports `agent.workflow.artifact_ops`; its two artifact tests (`test_record_artifact_with_workflow_id_and_attempt`, `test_record_artifact_null_fields_by_default`) call `StateStore.record_artifact()` and assert the same stored `workflow_id` and `attempt_number` values; the file keeps `test_begin_stage_if_new_idempotent` (cited by an ADR index).
- `REQ-003`: `tests/agent/workflow/test_workflow_state_store.py` no longer imports `agent.workflow.artifact_ops`; `test_record_artifact` and `test_get_artifact_uris` call `store.record_artifact(...)`, and `test_store_facade_record_artifact_delegates` is folded into `test_record_artifact` (its facade-versus-ops premise is gone) while still asserting the returned `ArtifactRef`, the stored row, and `get_artifact_uris` visibility.
- `REQ-004`: `scripts/agent/workflow/artifact_ops.py` is deleted and `rg "artifact_ops" scripts tests docs registry` returns no live reference.
- `REQ-005`: `registry/manifests/agent_api.yaml` is regenerated so it carries no `artifact_ops.py` entry; it is not hand-edited.
- `REQ-006`: The generated block of `docs/23_agent/agent_14_reference-api-subpackages-generated.md` is re-rendered so the `artifact_ops.py` row disappears, and `uv run python tools/generate_reference_table.py --check` reports no drift.
- `REQ-007`: No other behavior changes: `WorkflowEngine`'s call site, `ArtifactRef` in `agent.workflow.models`, and the public `StateStore` surface stay as they are, and `tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports` (10 kept), mypy and ruff stay green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Inline the insert, uuid, `_now()` stamp, commit and `ArtifactRef` return into `StateStore.record_artifact()` using `self._db`; add `import uuid`; drop `artifact_ops` from the `from agent.workflow import (...)` block; replace the "Delegates to artifact_ops" docstring | The facade is the only production entry point and currently only forwards to the one-function module | REQ-001, REQ-007, AC-1, AC-2 | `StateStore.record_artifact()` at lines 193-212 delegates to `artifact_ops.record_artifact`; `artifact_ops` imported at line 19; `ArtifactRef` imported at line 24 and `_now` at line 15 (used at line 302); no `uuid` import; 19095 B against the 32768 B gate (checked in Step 3) | `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` | Verified |
| `tests/agent/workflow/test_workflow_stage_persistence.py` | Remove the `artifact_ops` import; add a local `store` fixture (tmp workflow DB via `create_workflow_schema` and a `DbConfig`, then `StateStore(db_config=...)`, closed on teardown); rewrite the two artifact tests to call `store.record_artifact(...)` and read rows through `store._db`; keep every other test | The tests import the private ops function; the file has only a raw in-memory `SQLiteHelper` fixture, so the facade needs its own fixture here | REQ-002, AC-3 | `from agent.workflow.artifact_ops import record_artifact` at line 10; tests at lines 93-119 call it with the `db` fixture (lines 16-22); `tests/agent/workflow/test_workflow_state_store.py:58-80` shows the `DbConfig` plus `create_workflow_schema` fixture pattern to mirror (checked in Step 3) | itself | Verified |
| `tests/agent/workflow/test_workflow_state_store.py` | Remove the `artifact_ops` import; call `store.record_artifact(...)` in `test_record_artifact` and `test_get_artifact_uris`; fold `test_store_facade_record_artifact_delegates` into `test_record_artifact` and delete it | The facade-versus-ops comparison has no ops function left to compare against, and two other tests seed rows through the ops function | REQ-003, AC-3 | Import at line 20; `test_record_artifact` at lines 307-313, `test_store_facade_record_artifact_delegates` at lines 315-322, `test_get_artifact_uris` seeds through `record_artifact(store._db, ...)` at lines 372-373 (checked in Step 3) | itself | Verified |
| `scripts/agent/workflow/artifact_ops.py` | Delete the module | Its only function is absorbed into the facade, so the file would be dead code | REQ-004, AC-1 | 1016 B, one function `record_artifact`; its only importers are `state_store.py:19` and the two test files (consumer scan and `rg` in Step 3) | `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` | Verified |
| `registry/manifests/agent_api.yaml` | Regenerate through `uv run python tools/generate_reference_table.py --manifests --type agent` so the `scripts/agent/workflow/artifact_ops.py` entry (lines 2365-2368) is removed | The manifest is generated from live sources and would drift once the module is deleted | REQ-005, AC-4 | Entry at lines 2365-2369; `generate_reference_table.py --check` reports `No drift found` today (checked in Step 3) | N/A: generated file, validated by `tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Re-render the guarded block from the manifest in the same regeneration so row 269 for `artifact_ops.py` disappears; no prose edit | The generated reference lists the deleted module | REQ-006, AC-4 | Row at line 269 names `scripts/agent/workflow/artifact_ops.py` and `record_artifact`; no narrative doc mentions `artifact_ops` (`rg` in Step 3) | N/A: generated file, validated by `tools/generate_reference_table.py --check` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/workflow_engine.py` | The call site at line 454 passes `workflow_id` and `attempt_number` by keyword and must not change | REQ-001, REQ-007 |
| `scripts/agent/workflow/models.py` | Defines `ArtifactRef`, whose fields the inlined return must reproduce | REQ-001 |
| `docs/10_adr/adr_01_index.md` | Line 192 cites `test_begin_stage_if_new_idempotent` in the stage persistence test file, so that test name must survive the edit | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-004): `scripts/agent/workflow/` contains no `artifact_ops.py`, and `rg "artifact_ops" scripts tests docs registry` returns no live reference; `StateStore.record_artifact()` is the only `artifacts` INSERT writer in `scripts/`.
- `AC-2` (REQ-001, REQ-007): `StateStore.record_artifact()` keeps its signature, inserts the same seven columns with the same `created_at` source, commits on its own, and returns `ArtifactRef` with the same five fields; `workflow_engine.py` is untouched.
- `AC-3` (REQ-002, REQ-003): `tests/agent/workflow/test_workflow_stage_persistence.py` and `tests/agent/workflow/test_workflow_state_store.py` pass against the facade method, with the artifact assertions (`workflow_id`, `attempt_number`, `uri`, `task_id`, `get_artifact_uris`) preserved.
- `AC-4` (REQ-005, REQ-006): `rg "artifact_ops" registry` returns no match after regeneration and `uv run python tools/generate_reference_table.py --check` reports no manifest or doc-block drift.
- `AC-5` (REQ-007): `uv run python tools/check_module_size.py` is green, `PYTHONPATH=scripts uv run lint-imports` keeps 10 contracts, and `uv run mypy scripts/agent/workflow` and `uv run ruff check scripts/agent/workflow` are clean.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`: run `uv run pytest tests/agent/workflow/test_workflow_stage_persistence.py tests/agent/workflow/test_workflow_state_store.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- `REQ-001`: mutation check, temporarily dropping `attempt_number` from the relocated insert must fail `test_record_artifact_with_workflow_id_and_attempt`; revert the mutation afterwards.
- `REQ-007`: the existing engine tests that exercise `record_artifact` through `WorkflowEngine` (`tests/agent/workflow/test_workflow_engine.py`) run unchanged under `uv run pytest tests/agent/workflow`.
- `REQ-007`: diff-cover per `rules/toolchain.md` section 7 (`--fail-under=90`); the changed `scripts/` lines are one method body already covered by the artifact tests.

## Documentation Impact
- Update required (REQ-005, REQ-006): regenerate the guarded block of `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (target doc from `docs/00_index.md` agent reference) through `uv run python tools/generate_reference_table.py --manifests --type agent`. No narrative doc describes `artifact_ops.py`, so no prose change is expected.

## Assumptions
- The Issue's open question (whether the one-module-per-table layout is a deliberate convention) is decided by the Issue's own default: its AI Implementation Instruction says to absorb the function into the facade. Falsifiable: if the owner states the layout is intentional, the Issue closes as wontfix and this Plan is superseded (see UNK-01).
- The absorbing destination is `state_store.py`, not `task_ops.py`; falsifiable by the Issue's Implementation Intent naming `task_ops.py` as an equally acceptable alternative, which this Plan does not take because the facade already owns the call path and `task_ops.py` would need a new function plus a re-export.
- The `test_workflow_stage_persistence.py` tests stay in that file and get a local `StateStore` fixture, rather than moving to `test_workflow_state_store.py`; falsifiable: either placement satisfies AC-3, and the procedure phase may choose the move if the fixture proves awkward, as long as `test_begin_stage_if_new_idempotent` stays.
- Overlap with the flowrev005 plan (single ISO timestamp format owner): compatible. That plan edits `purge_finished_workflow_events()` and the `shared.json_utils` import line (`from shared.json_utils import now_iso as _now` stays in both) in `state_store.py`; this Plan edits `StateStore.record_artifact()`, adds `import uuid` and removes `artifact_ops` from the `from agent.workflow import (...)` block. The regions are disjoint and `_now` stays imported for both. Falsifiable by a merge conflict at implementation time.
- The flowrev002 item edits the same `from agent.workflow import (...)` block (removing `attempt_ops` and `idempotency_ops`); per the Issue either order is fine and the later change rebases its import edit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner treats the one-module-per-workflow-table layout in `scripts/agent/workflow/` as intentional, which would close the Issue as wontfix | No doc or rule states such a convention; the Issue itself records it as Needs confirmation | The owner answers before the implementation procedure is executed; the default (absorb) stands until then | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Modify | Medium | 6 | High (98% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_stage_persistence.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/artifact_ops.py` | Delete | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 53 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 32 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (more than 3 target files). Architecture: `agent.workflow.state_store` already imports `shared` and `db` only; the change adds stdlib `uuid` and removes an intra-package import, so the import-linter contracts are unaffected (10 kept, 0 broken at planning time).
- Decision: the insert is inlined into the facade rather than moved to `task_ops.py`. Alternatives: (a) `task_ops.py` function plus facade forwarding keeps a seam but leaves one more forwarder and still needs the facade method; (b) wontfix on the owner's convention answer (UNK-01). Compatibility impact: none, signature and return value unchanged.
- Consumer scan (`tools/scan_change_consumers.py` for `artifact_ops` and `record_artifact`): `scripts/agent/workflow/state_store.py` (target row 1), `scripts/agent/workflow/workflow_engine.py:454` (not affected: calls the facade, signature unchanged; Reference Files), `tests/agent/workflow/test_workflow_stage_persistence.py` and `tests/agent/workflow/test_workflow_state_store.py` (target rows 2 and 3), `docs/23_agent/agent_14_reference-api-subpackages-generated.md:269` (target row 6), `registry/manifests/agent_api.yaml` (target row 5), `docs/10_adr/adr_01_index.md:190-249` and `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` test citations (not affected: they cite `test_begin_stage_if_new_idempotent` and engine and orchestrator tests that are not edited), `tests/agent/test_mcp_call_recovery.py` and `tests/agent/test_orchestrator.py` (not affected: they import `StateStore` only).
- Predictable fallout: module size, `state_store.py` 19095 B plus about 0.6 KB stays under 32768 B (not affected); skill size ceilings, not affected (no covered instruction file changes); pinned counts, `rg` over `tests/` finds no assertion on the `agent_api.yaml` entry count or the `artifact_ops` row (not affected); tool inventory, not affected (no `tools/*.py` change); generated blocks, `docs/23_agent/agent_14_reference-api-subpackages-generated.md` and `registry/manifests/agent_api.yaml` are target rows 5 and 6.
- Validation baseline (Step 5): `radon cc` rates `StateStore.record_artifact` A (1) and `artifact_ops.record_artifact` A (1); vulture at confidence 80 and bandit on the two files report no finding; the diff-cover threshold from `rules/toolchain.md` section 7 (90) applies to the changed lines. `radon`, `vulture`, `bandit` ran via `uv run` where not on PATH.
- Historical analysis: `state_store.py` has 6 commits in the 30-day window with one author holding 98 percent, and `artifact_ops.py` has none, so the facade is the churn-heavy file and a small localized edit is preferred.

## Implementation steps
1. **Phase 1: Absorb the function**
   - [ ] Inline the insert, `uuid`, `_now()` stamp, commit and `ArtifactRef` return into `StateStore.record_artifact()`, add `import uuid`, remove `artifact_ops` from the package import block, rewrite the docstring (REQ-001, REQ-007; `scripts/agent/workflow/state_store.py`). The tests still pass here because `artifact_ops.py` still exists until Phase 3.
2. **Phase 2: Repoint the tests**
   - [ ] Add a local `StateStore` fixture, remove the import and rewrite the two artifact tests to the facade (REQ-002; `tests/agent/workflow/test_workflow_stage_persistence.py`).
   - [ ] Remove the import, repoint `test_record_artifact` and `test_get_artifact_uris`, fold and delete `test_store_facade_record_artifact_delegates` (REQ-003; `tests/agent/workflow/test_workflow_state_store.py`).
3. **Phase 3: Delete the module**
   - [ ] Delete the module after `rg "artifact_ops" scripts tests` shows no importer left (REQ-004; `scripts/agent/workflow/artifact_ops.py`).
4. **Phase 4: Regenerate the reference**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests --type agent`, then `--check`, to drop the manifest entry and the doc row (REQ-005, REQ-006; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`).
5. **Phase 5: Deployment and verification**
   - [ ] Run the validation plan commands (REQ-007; `scripts/agent/workflow/state_store.py`); after the change is committed and pushed, hand off to `skills/deploy/SKILL.md`; deploying is the user's decision because that skill has an approval gate.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Unit: facade insert and return value | `uv run pytest tests/agent/workflow/test_workflow_stage_persistence.py tests/agent/workflow/test_workflow_state_store.py` | Artifact tests pass against the facade |
| `scripts/agent/workflow/state_store.py` | Mutation: drop `attempt_number` from the insert, revert after | `uv run pytest tests/agent/workflow/test_workflow_stage_persistence.py` | The `with_workflow_id_and_attempt` test fails under the mutation |
| `tests/agent/workflow/test_workflow_stage_persistence.py` | Unit and wider suite | `uv run pytest tests/agent/workflow` then `uv run pytest tests/agent` | No regression, including the engine tests |
| `scripts/agent/workflow/artifact_ops.py` | Static: no live reference | `rg "artifact_ops" scripts tests docs registry` | No match |
| `registry/manifests/agent_api.yaml` | Generated-drift check | `uv run python tools/generate_reference_table.py --check` | No drift found |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Generated-drift check | `uv run python tools/generate_reference_table.py --check` | No drift found |
| `scripts/agent/workflow/state_store.py` | Static checks | `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py` | Clean, 10 contracts kept, module size ok |
| `scripts/agent/workflow/state_store.py` | Diff coverage | `rules/toolchain.md` section 7 command sequence | At or above 90 percent on changed lines |

## Risks
- **Risk**: The stage-persistence tests lose their bare in-memory fixture path and a new `StateStore` fixture there diverges from the other file's pattern (likelihood low) → **Mitigation**: mirror the `DbConfig` plus `create_workflow_schema` fixture of `tests/agent/workflow/test_workflow_state_store.py`; the move-to-the-other-file option is recorded in Assumptions.
- **Risk**: An overlapping edit to the same `state_store.py` import block by the flowrev002 item or the flowrev005 item causes a merge conflict (likelihood medium) → **Mitigation**: the regions are disjoint apart from the import block; the Issue allows either order, and the later change rebases its import edit; re-read the block before editing.
- **Risk**: The inlined body drifts from the original (a dropped column or a missing commit) because the facade previously relied on an untested path for `created_at` (likelihood low) → **Mitigation**: the artifact tests assert stored `workflow_id` and `attempt_number`, and the mutation check proves they bite; the body is copied verbatim from `artifact_ops.py`.
- **Risk**: The owner confirms the layout is intentional (UNK-01) after implementation (likelihood low) → **Mitigation**: resolve UNK-01 before executing the procedure; the change is small and independently revertable per phase.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Absorb `record_artifact` into the `StateStore` facade method | Completed | 20261218-124605 | 20261218-124605 | Insert absorbed into the facade; mutation check observed failing then reverted. |
| 2 | Repoint both test files to the facade | Completed | 20261218-124605 | 20261218-124605 | Both test files repointed to the facade; 65 tests pass. |
| 3 | Delete `artifact_ops.py` | Completed | 20261218-124605 | 20261218-124605 | Module deleted with git rm after no importer remained. |
| 4 | Regenerate the manifest and the generated doc block | Completed | 20261218-124605 | 20261218-124605 | Manifest and generated doc block regenerated; --check reports no drift. |
| 5 | Run validation and hand off deployment | In Progress | 20261218-124605 | — | Verification complete: full validation gates pass, diff-cover 90 threshold met, module size and lint-imports green. Deployment hand-off is an approval gate and is not executed; awaiting owner decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-191817_01_scripts_agent_workflow_state_store.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261217-191817_02_tests_agent_workflow_test_workflow_stage_persistence.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-191817_03_tests_agent_workflow_test_workflow_state_store.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-191817_04_scripts_agent_workflow_artifact_ops.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-191817_05_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261217-191817_06_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135101_flowrev001_merge-artifact-ops-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-202422
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/workflow/state_store.py`, `tests/agent/workflow/test_workflow_stage_persistence.py`, `tests/agent/workflow/test_workflow_state_store.py`, `scripts/agent/workflow/artifact_ops.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes bullet 1; `scripts/agent/workflow/state_store.py:193-212` | `scripts/agent/workflow/state_store.py` | 1, 5 | AC-1, AC-2 | `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` | Explicit in issue |
| REQ-007 | Issue Constraints; Acceptance Criteria bullet 2 | `scripts/agent/workflow/state_store.py` | 1, 5 | AC-2, AC-5 | `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 3; `tests/agent/workflow/test_workflow_stage_persistence.py:93-119` | `tests/agent/workflow/test_workflow_stage_persistence.py` | 2 | AC-3 | `tests/agent/workflow/test_workflow_stage_persistence.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes bullet 3; `tests/agent/workflow/test_workflow_state_store.py:307-322,372-373` | `tests/agent/workflow/test_workflow_state_store.py` | 2 | AC-3 | `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes bullet 2; Acceptance Criteria bullet 1 | `scripts/agent/workflow/artifact_ops.py` | 3 | AC-1 | `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` | Explicit in issue |
| REQ-005 | Issue Required Changes bullet 4; `registry/manifests/agent_api.yaml:2365-2369` | `registry/manifests/agent_api.yaml` | 4 | AC-4 | `tools/generate_reference_table.py --check` (validation plan) | Explicit in issue |
| REQ-006 | Issue Documentation Impact; `docs/23_agent/agent_14_reference-api-subpackages-generated.md:269` | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 4 | AC-4 | `tools/generate_reference_table.py --check` (validation plan) | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-191817 -->
