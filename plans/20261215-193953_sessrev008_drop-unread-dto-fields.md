## Goal
- Delete the two write-only session-pipeline DTO fields - `SessionRestoreResult.n_messages` (identical in construction to `fetched`) and `SessionTransitionSnapshot.correlation_id` (never read; `_rollback()` recomputes the correlation from the restored identity) - with their construction sites and docstring sentence; replace the tests that assert the removed equality with `fetched` assertions rather than dropping coverage; drop "correlation id" from the snapshot prose list in `agent_04_01`; and re-verify the generated index - so `SessionTransitionSnapshot` describes exactly what `_capture()` captures and `_rollback()` restores, and the restore DTO has one name per count.

## Priority
Low

## Scope
- **In-Scope**: `scripts/agent/services/models.py` (`SessionRestoreResult.n_messages` field + docstring sentence); `scripts/agent/services/session_restore.py` (the `n_messages=len(messages)` construction arg); `scripts/agent/services/session_transition.py` (`correlation_id` field `:63` + `_capture()` assignment `:75`); `tests/agent/test_session_restore.py` (assertions at `:70`, `:166-170` (test renamed), `:573` (line removed, coverage preserved by the tuple assertion on the preceding line)); `tests/agent/commands/test_agent_cmd_session.py` (the `n_messages=9` construction kwarg at `:390-392` - a target row the Issue omitted, added by verification); `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` (`:44` prose list item "correlation id"); `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (regeneration check of rows `:214`, `:245`).
- **Out-of-Scope**: every `n_messages` of the export API - `ExportResult.n_messages` (`scripts/agent/services/models.py:362`), `OutputPort.write_file(content, path, n_messages)` (`scripts/agent/commands/output_port.py:99`, `:224`), `CliView.write_file` (`scripts/agent/cli_view.py:241`) and `export_formatter.write_export(..., n_messages, ...)` - a separate live API the name collides with; they must not be renamed (verification's name-collision caution). `AgentSession.record_memory_finalized(session_id, n_messages)` (`scripts/agent/session.py:140-142`) - unrelated live API. Previously-kept orphan fields (`SessionPersistenceSnapshot.history` and `turn_id`, memory-finalization state - `implementations/done/20261204-233016_63_scripts_agent_session_persister.py.md`); `SessionStatsSnapshot`'s field set (owned by the Frozen `sessrev007` Plan); adding fields to the transition snapshot; `scripts/agent/commands/cmd_session.py` (its `_load_session` already prints only `session_id`, `fetched`, `synthesized`, `dropped`, `restored` - stays byte-identical; Issue target list corrected by verification).
- **Dependencies**:
  - **Depends on**: `plans/20261215-193200_sessrev007_reset-all-session-counters.md` | `scripts/agent/services/session_transition.py` (`SessionTransitionSnapshot` rows `:55-64`, `:70-81`), `tests/agent/services/test_session_transition.py`: verification's dependency correction - `sessrev006` touches `session_transition.py` only at the import line and does **not** rework the snapshot's stats fields; the real same-file contention is `sessrev007` (its `reset_session()` rework of the stats set and its AC-2 snapshot-subset test live in the same dataclass). Order decided here: 006 -> 007 -> this deletion, so the cleanup lands on the dataclass's final shape rather than shifting 007's pinned evidence rows (the alternative "delete first" was rejected: 007 is already Frozen with `:55-64`/`:70-81` pinned and its regression tests assert against the reworked snapshot).
  - **Depends on**: `plans/20261215-190403_sessrev004_type-list-sessions-rows.md` | `tests/agent/commands/test_agent_cmd_session.py`: 004 converts the session-list dict fixtures to `SessionRow` DTOs around `:400`, adjacent to this Plan's fixture edit at `:390-392` (verification: the file is already a shared row of `sessrev003`'s patch repoints and `sessrev004`'s DTO work) - 004 lands first so the two edits to adjacent hunks are sequential, not concurrent.

## Background
- `SessionRestoreResult` (`scripts/agent/services/models.py:128-142`): docstring ends "``n_messages`` mirrors ``fetched``." (`:133-134`), field `n_messages: int` at `:138`. Constructed exactly once at `scripts/agent/services/session_restore.py:247-254` with `n_messages=len(messages)` and `fetched=len(messages)` - identical expressions, so "duplicates by definition" is exact. Production reads: `cmd_session.py::_load_session` prints only `session_id`, `fetched`, `synthesized`, `dropped`, `restored` (`:548-550`); `rg n_messages scripts/` shows no production read outside the construction (the remaining hits are the export API and `session.py` - Out-of-Scope).
- `correlation_id` (`scripts/agent/services/session_transition.py`): field `:63`, assigned in `_capture()` `:75` (`None if session_id is None else str(session_id)`), read nowhere - `_rollback()` (`:197-208`) restores history, `undo_floor`, identity and all `stats` fields, then calls `_refresh_correlation()` (`:80-83`), which recomputes from the live session via `refresh_session_correlation()`. No test references `SessionTransitionSnapshot` directly (constructed only inside `_capture()`), so the transition-side deletion needs no test rewrite.
- Test sites: `tests/agent/test_session_restore.py` - `assert state.result.n_messages == 1` (`:70`), `test_n_messages_reflects_fetched_count` asserting `state.result.n_messages == 5` (`:166-170`), and `assert r.n_messages == r.fetched` (`:573`) inside `test_plain_rows_are_fetched_and_restored_only`, whose preceding line already asserts `(fetched, synthesized, dropped, restored) == (4, 0, 0, 4)`. Total 4 `n_messages` occurrences (verified count). `tests/agent/commands/test_agent_cmd_session.py:390-392` constructs `SessionRestoreResult(session_id=7, n_messages=9, fetched=9, synthesized=2, dropped=1, restored=10)` - removing the field breaks this test with an unexpected-keyword error unless updated in the same commit (verification's omission finding).
- Docs: `agent_04_01:44` lists the snapshotted fields in prose as "id, generation, history, undo boundary, correlation id, and statistics" - "correlation id" must be dropped (verification: the only real doc row). `agent_14` renders both dataclasses at `:214` (`SessionRestoreResult` - "Result of restoring a session from the database.") and `:245` (`SessionTransitionSnapshot` - "Immutable copy of every field a transition commit changes.") - first-line docstrings that this Plan does not change; `agent_13` has no rows for either. The only `docs/` hit for the name `n_messages` is the unrelated `write_export` row at `agent_14:184` (verification resolved the Issue's Unresolved Question: no documentation cites the DTO field).
- Baselines (`uv run pytest --collect-only` at HEAD `e18fd3440`): `tests/agent/test_session_restore.py` 31, `tests/agent/services/test_session_transition.py` 19 (21 after the `sessrev007` Plan executes), `tests/agent/commands/test_agent_cmd_session.py` 84; 134 collected together. This Plan adds and removes no tests (one test renamed), so counts are unchanged at execution; re-captured then.

## Problem
Two DTO fields exist that production code writes but never reads: `n_messages` is a second name for `fetched` (its only test asserts the two stay equal), and `correlation_id` sits in a snapshot that `_rollback()` never puts back - the reader must recompute it from the restored identity. Both make the snapshot/DTO models disagree with what the code actually restores and consume, and they mislead the generated index into presenting them as part of the session contract.

## Reason for Change
The transition snapshot and the restore result are the interfaces the session work builds on - `sessrev006`/`sessrev007` are actively reworking the same dataclass. Removing fields that only their own tests read makes "what a transition snapshots" mean exactly what `_rollback()` restores, and removes a duplicated count name before the reset-semantics change forces it to be maintained twice.

## Implementation Intent
A snapshot type's fields are the set the rollback restores; a result DTO's fields are the set a caller consumes. Delete both fields, their construction arguments, and the docstring sentence; replace the equality-only test assertions with `fetched` assertions so count coverage survives the rename-free deletion; leave every other count and the rollback order untouched.

## Requirements
- `REQ-001`: `scripts/agent/services/models.py`: delete the `n_messages: int` field (`:138`) and the docstring sentence "``n_messages`` mirrors ``fetched``." (`:133-134`); the remaining docstring sentences (`fetched`/`synthesized`/`dropped`/`restored`) stay verbatim; `ExportResult` (`:362`) and everything else in the file are untouched. `scripts/agent/services/session_restore.py`: delete the `n_messages=len(messages)` argument (`:249`); the `fetched=len(messages)` line stays (no rename - Issue AI Implementation Instruction: "do not rename or repurpose").
- `REQ-002`: `scripts/agent/services/session_transition.py`: delete the `correlation_id: str | None` field (`:63`) and the `correlation_id=None if session_id is None else str(session_id)` assignment in `_capture()` (`:75`). `_capture()`'s remaining arguments, `_rollback()` (`:197-208`) and its restore order (history, `undo_floor`, identity, stats loop, `_refresh_correlation()`) stay byte-identical (Constraint bullet 2). The class docstring "Immutable copy of every field a transition commit changes." stays verbatim - after the deletion it agrees with `_rollback()` exactly (Acceptance Criteria 4).
- `REQ-003`: test replacement (not deletion) in `tests/agent/test_session_restore.py`: `:70` becomes `assert state.result.fetched == 1`; `test_n_messages_reflects_fetched_count` (`:166-170`) is renamed (proposed: `test_fetched_reflects_message_count`) and its assertion becomes `assert state.result.fetched == 5`; `:573` is deleted as a line because the preceding tuple assertion `assert (r.fetched, r.synthesized, r.dropped, r.restored) == (4, 0, 0, 4)` already pins `fetched` (verification: coverage preserved by the existing value). No assertion comparing two names for the same count remains (Acceptance Criteria 3); test count unchanged (31). `tests/agent/commands/test_agent_cmd_session.py:390-392`: remove the `n_messages=9` kwarg; the remaining construction args and the test's assertions stay byte-identical (84 unchanged).
- `REQ-004`: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:44`: drop "correlation id," from the prose list "id, generation, history, undo boundary, correlation id, and statistics"; no field tables added (Issue Documentation Impact: "Do not add field tables").
- `REQ-005`: regenerated-index verification: run `uv run python tools/generate_reference_table.py --manifests` and review - `agent_14:214`/`:245` render class first-line docstrings that this Plan does not change and dataclass fields are not manifest entries, so the expected result is a no-op diff; if the manifest pipeline emits any change to those rows it is reviewed and recorded. `agent_14:184` (`write_export` row) and `agent_13` are untouched. Then `--check` green (Acceptance Criteria/Testing Expectations bullet 3).
- `REQ-006`: name-collision safety: the export API keeps its own `n_messages` - `ExportResult.n_messages` (`models.py:362`), `OutputPort.write_file`/`CliOutputPort.write_file` (`output_port.py:99`, `:224`), `CliView.write_file` (`cli_view.py:241`), `export_formatter.write_export(...)`, `AgentSession.record_memory_finalized` (`session.py:140-142`) - all byte-identical (verification's caution; Acceptance Criteria 5 below).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/models.py` | Modify: delete `SessionRestoreResult.n_messages` field and the "mirrors fetched" docstring sentence | The field is a second name for `fetched`, read by no production code | REQ-001 | `scripts/agent/services/models.py:133-134`, `:138` | `tests/agent/test_session_restore.py` | Pending |
| `scripts/agent/services/session_restore.py` | Modify: delete the `n_messages=len(messages)` construction arg | Construction site of the removed field | REQ-001 | `scripts/agent/services/session_restore.py:249` (`fetched=len(messages)` at `:250` stays) | `tests/agent/test_session_restore.py` | Pending |
| `scripts/agent/services/session_transition.py` | Modify: delete `correlation_id` field and its `_capture()` assignment | `_rollback()` never reads it; the correlation is recomputed from the restored identity | REQ-002 | `scripts/agent/services/session_transition.py:63`, `:75`, `:197-208` (rollback, byte-identical) | `tests/agent/services/test_session_transition.py` | Pending |
| `tests/agent/test_session_restore.py` | Modify: replace the three `n_messages` assertions with `fetched` (one test renamed); test count unchanged | The assertions must keep count coverage after the field deletion (Constraint bullet 1) | REQ-003 | `tests/agent/test_session_restore.py:70`, `:166-170`, `:573` | itself | Pending |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: remove the `n_messages=9` kwarg from the `SessionRestoreResult` construction | Field deletion breaks this construction (unexpected keyword) - Issue target list omission found by verification | REQ-003 | `tests/agent/commands/test_agent_cmd_session.py:390-392` | itself | Pending |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify: drop "correlation id," from the `:44` snapshot prose list | Docs must describe what the snapshot actually restores | REQ-004 | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:44` | docs gates | Pending |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Regenerate (tool-owned, expected no-op): rows `:214`/`:245` render unchanged first-line docstrings | Issue Required Changes bullet 4 / Testing Expectations bullet 3 | REQ-005 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md:214`, `:245` | docs gates | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/cmd_session.py` | The DTO's production consumer (`_load_session` prints at `:548-550`) - confirms it reads only `fetched`/`synthesized`/`dropped`/`restored` and stays byte-identical despite the Issue's target list | REQ-001, Out-of-Scope |
| `scripts/agent/services/models.py` (`ExportResult`, `:362`) | The live export-API `n_messages` that must not be renamed (name-collision caution) | REQ-006 |
| `scripts/agent/commands/output_port.py`, `scripts/agent/cli_view.py` | `write_file(content, path, n_messages)` export seam (`:99`/`:224`, `:241`) - byte-identical proof targets | REQ-006 |
| `scripts/agent/session.py` | `record_memory_finalized(session_id, n_messages)` (`:140-142`) - unrelated live API sharing the name | REQ-006 |
| `plans/20261215-193200_sessrev007_reset-all-session-counters.md` | Declared predecessor: reworks `RuntimeStats` reset and pins `SessionTransitionSnapshot` rows `:55-64`/`:70-81` before this deletion | Dependencies, REQ-002 |
| `plans/20261215-190403_sessrev004_type-list-sessions-rows.md` | Declared predecessor on the adjacent fixture rows of `tests/agent/commands/test_agent_cmd_session.py` | Dependencies, REQ-003 |
| `implementations/done/20261204-233016_63_scripts_agent_session_persister.py.md` | Records the keep decision for the orphan fields this Plan must not touch (Issue Out-of-Scope) | Out-of-Scope |

## Acceptance Criteria
- AC-1 (REQ-001): `rg -n "n_messages" scripts/agent/services/` hits only the export API (`ExportResult`, export construction sites) - no `SessionRestoreResult` field, no construction arg; `rg "mirrors" scripts/agent/services/models.py` no longer contains the sentence for this class.
- AC-2 (REQ-002): `rg -n "correlation_id" scripts/agent/services/session_transition.py` reports no matches for the snapshot field or its assignment (the `_refresh_correlation()` wrapper name contains "correlation", not `correlation_id`, and stays); `git diff` shows `_rollback()` and the `_capture()` remaining args unchanged; the class docstring is byte-identical and now exactly describes what `_capture()` captures and `_rollback()` restores.
- AC-3 (REQ-003): `rg -n "n_messages" tests/agent/test_session_restore.py tests/agent/commands/test_agent_cmd_session.py` reports no matches; no assertion in `test_session_restore.py` compares two names for the same count; both suites collect 31 and 84 unchanged; `test_plain_rows_are_fetched_and_restored_only` still asserts the four-count tuple.
- AC-4 (REQ-004, REQ-005): `agent_04_01:44` lists "id, generation, history, undo boundary, and statistics" (no "correlation id"); `uv run python tools/generate_reference_table.py --manifests` produces a reviewed diff (expected empty for the two rows) and `--check` is green; `agent_13` and `agent_14:184` absent from the diff.
- AC-5 (REQ-006): `git diff -- scripts/agent/services/models.py` shows no change to `ExportResult`; `output_port.py`, `cli_view.py`, `export_formatter`, `session.py` are absent from the diff entirely.
- AC-6 (all): `uv run pytest tests/agent/test_session_restore.py tests/agent/services/test_session_transition.py tests/agent/commands/test_agent_cmd_session.py -q` unchanged in outcome (Testing Expectations bullet 1); `uv run mypy scripts/agent` green (it catches any surviving read of a removed field - Testing Expectations bullet 2); `uv run pytest tests/agent -q` and full `uv run pytest` pass at execution-time baselines; `uv run python tools/run_validation_gates.py --full` green.

## Tests
- No test added or removed: three assertion replacements in `tests/agent/test_session_restore.py` (one test renamed, count identical) and one kwarg removal in `tests/agent/commands/test_agent_cmd_session.py`. Collections at execution (after 007/004 land): `test_session_restore.py` 31, `test_session_transition.py` 21 (post-007), `test_agent_cmd_session.py` 84 - unchanged by this Plan; re-captured.
- Behavior locks (byte-identical): `_rollback()` and its restore order; `_capture()`'s remaining fields; the four-count tuple assertions in `test_session_restore.py` (`:572`) and every other `fetched`/`synthesized`/`dropped`/`restored` pin; `_load_session`'s success message (`cmd_session.py:548-550`); the export API's `n_messages` sites.
- Static: `uv run mypy scripts/agent` - a surviving read of a removed field must fail before the deletion is considered done; `uv run ruff check scripts/agent`.
- Mutation guard (manual, report-only): after merging, a scratch check that assigning `n_messages=` or `correlation_id=` to either dataclass raises `TypeError` (frozen/undefined fields) - recorded, not committed as a test.

## Documentation Impact
Required: `agent_04_01` (`:44` prose list loses "correlation id"; the same section also carries the Frozen `sessrev006`/`sessrev007` sentences - adjacent additions, no conflict); `agent_14` regeneration check (expected no-op - first-line docstrings unchanged, dataclass fields are not manifest entries; any emitted diff is reviewed and recorded). Not cited anywhere else: verification resolved the Issue's Unresolved Question - no documentation page cites `SessionRestoreResult.n_messages` (the only `docs/` hit for the name is the unrelated `write_export` row `agent_14:184`), and no page needs a "messages restored" rename.

## Assumptions
- Execution-order decision (verification's dependency correction, recommendation adopted): the Issue names `sessrev006` as blocker, but verification proved `006` only repoints the import line; the plan declares the real same-file predecessor as the Frozen `sessrev007` Plan, with `sessrev006` satisfied transitively (007 depends on 006). Order chosen: 006 -> 007 -> 008 (cleanup after the stats rework lands), rejecting the verification's alternative "delete first" because 007 is already Frozen with the snapshot rows `:55-64`/`:70-81` pinned as evidence and its regression tests assert against the reworked dataclass; a pre-007 deletion would silently shift 007's pinned rows.
- `test_agent_cmd_session.py` sequencing: 004's `SessionRow` fixture conversions (around `:400`) land before this Plan's `:390-392` kwarg removal (declared `Depends on`); 003's patch repoints in the same file are unaffected (this Plan touches no import or patch line).
- Test rename (`test_n_messages_reflects_fetched_count` -> `test_fetched_reflects_message_count`) is coverage-preserving, not coverage-dropping (Constraint bullet 1): the assertion body changes from `n_messages == 5` to `fetched == 5` on the same fixture. If a tool pins the old test name (none found in repo), the rename is reverted and only the body changed - recorded in the report.
- Step 8b overlap judgment (sequencing): `tools/finalize_plan.py --stage post-freeze` reported 7 overlaps, all judged non-conflicting sequencing: `scripts/agent/services/session_transition.py` (Frozen `sessrev006` owns the import line `:29`; 008 deletes the snapshot rows `:63`/`:75` - disjoint rows; `sessrev007` targets no row in this file - its snapshot work is reference/evidence only) and `scripts/agent/services/models.py` + `scripts/agent/services/session_restore.py` (with Frozen `sessrev009` - its lazy-import recheck rows; 008 edits the `SessionRestoreResult` dataclass rows `:133-134`/`:138` and the construction arg at `:249`: disjoint); `tests/agent/commands/test_agent_cmd_session.py` (with Frozen `sessrev009`/`sessrev011`/`sessrev003`/`sessrev004` - patch repoints, title and DTO rows; 008 edits the `:390-392` construction kwarg; 004 declared as the adjacent-hunk predecessor, others disjoint rows); `tests/agent/test_session_restore.py` (with Frozen `sessrev013`/`sessrev003` - schema-fixture and import-repoint rows vs 008's assertion rows at `:70`/`:166-170`/`:573`); `docs/23_agent/agent_04_01_...` (with Frozen `sessrev010`/`sessrev011`/`sessrev006`/`sessrev007` - 008 drops one item from the `:44` prose list, the others target their own sections); `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (with Frozen `sessrev006` - tool-owned regeneration rows `:50-51` vs 008's expected no-op check of `:214`/`:245`; each regeneration reflects the code state at its own execution). The declared predecessor chain is 006 -> 007 -> 008 (plus 004 on the shared test file); each lands in its own commit.
- `SessionRestoreResult` docstring after deletion still names all four remaining counts; the Issue's Required Changes bullet 3 ("update the two dataclass docstrings") is satisfied for `SessionRestoreResult` (sentence deleted) and requires no edit for `SessionTransitionSnapshot` (its generic docstring is already what AC-2 proves true) - recorded as a verification-confirmed deviation.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The then-current line numbers of `session_transition.py:55-83`/`:197-208` and `test_agent_cmd_session.py:390-392` after the 007/004 predecessors land | Predecessors not yet executed | Re-read all four code/test files at execution start (declared Dependencies); evidence rows cite HEAD line numbers | False |
| UNK-02 | Whether `generate_reference_table.py --manifests` emits any diff for the two dataclass rows (manifest entries record class signatures/first-line docstrings; this Plan changes neither, but predecessor edits may have shifted the manifest) | Manifest diff not inspectable pre-execution | Gate step reviews the regeneration diff row-by-row and reports unrelated churn rather than hiding it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/models.py` | Modify | Medium: shared DTO module; the deleted field touches every SessionRestoreResult consumer's type | 11 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/session_restore.py` | Modify | Medium: construction site on the session-load path | 1 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/services/session_transition.py` | Modify | Medium: the transition snapshot dataclass itself changes shape | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_restore.py` | Modify | Low: three assertion replacements, no count change | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low: one construction kwarg removed | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low: one prose list item dropped | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low: tool-owned regeneration (expected no-op) | 30 | High (100% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A**. It is a behavior-preserving deletion of two fields with mechanical test-assertion replacement, zero behavior change, zero test-count delta, and mypy as a static completeness net for the consumer sweep. Path B was rejected: no semantics change, no persisted-format change, no API rename - the Issue's own instruction is "Delete only the two fields and their construction/assertions".

**Design decision 1 (delete, not keep-and-document).**
- **Decision**: delete both fields, as the Issue frames the alternative as "or state why each must stay" - no reason to stay was found: `n_messages` duplicates `fetched` by identical expression, and `correlation_id` is recomputed by the only consumer path.
- **Alternatives considered**: keep `correlation_id` and add a rollback assertion for it (rejected - the recomputation via `_refresh_correlation()` is the design: after identity restore, `refresh_session_correlation()` re-derives from the live session, which is also what the startup path does; snapshotting the id would invite restoring a stale id); keep `n_messages` as the public name and drop `fetched` (rejected - `fetched` is the printed/production name; renaming was explicitly forbidden by the Issue's instruction).
- **Compatibility impact**: internal DTOs only - both dataclasses are in-repo (no external importers found: `rg` census shows construction/read sites only in `scripts/agent/services/`, `cmd_session.py`, and tests); no persisted format changes.

**Design decision 2 (replace assertions in place; rename one test).**
- **Decision**: the three `test_session_restore.py` sites keep asserting the same counts through `fetched`; `:573` is deleted because its value is already pinned one line above; the equality-only test keeps its fixture and gains a name that no longer references the dead field.
- **Alternatives considered**: delete `test_n_messages_reflects_fetched_count` outright (rejected - Constraint bullet 1 requires replacing, not dropping, count coverage); keep the test name (rejected - a test named for a deleted field is stale documentation, and the repo has no test-name registry - verified no pins).
- **Compatibility impact**: zero - collections identical (31/84).

**Consumer scan.** `SessionRestoreResult`: constructed at `session_restore.py:247-254`; consumed at `cmd_session.py:_load_session` (reads four other counts); test constructions at `test_agent_cmd_session.py:390-392` (the one kwarg site) and read sites in `test_session_restore.py` (four `n_messages` occurrences, all replaced); `SessionRestoreResult` is also carried in `RestoredSessionState.result` (`session_restore.py:256-258`) and typed in `session_transition.py`'s load flow via `restore_session()` - type-level only, field reads unaffected. `SessionTransitionSnapshot`: constructed only in `_capture()`, consumed only in `_commit`/`_rollback` (no field-by-field read of `correlation_id` anywhere, no test references - verified). Name-collision surface (export API) enumerated in REQ-006. Manifest surface: two `agent_14` rows (expected no-op).

**Predictable fallout check.** mypy: every construction site updated in the same commit; a missed read fails statically (Testing Expectations bullet 2) - the sweep is therefore mechanically complete. ruff: nothing new. `test_docstrings`: docstring sentence removal does not add baseline entries. Manifest pipeline: expected `--check` no-op (UNK-02). Whole-suite delta: zero.

**Architecture analysis.** The change strengthens the snapshot invariant ("fields == what rollback restores") that `sessrev007` is reworking in the same dataclass: after 007 (reset covers all `RuntimeStats` fields, rollback loops `dataclasses.fields`) and 008 (no unread `correlation_id`), `SessionTransitionSnapshot` has exactly five fields, each captured, committed, and restored. The restore DTO regains one-name-per-count, which is what `/clear` and `/session load` messaging depends on.

**Historical analysis.** The orphan-field keep decision (`implementations/done/20261204-233016_63_scripts_agent_session_persister.py.md`) shows this repository has previously chosen to keep some unread fields deliberately - this Plan's deletions are the two fields that keep record does not cover, verified by reading that document. Churn/bus factor recorded by `tools/fill_affected_areas.py`.

**Validation quality baseline.** The `n_messages`-`fetched` equality is today pinned only by tests (`:573`, `:166-170`); after the deletion the single `fetched` value needs no equality pin at all, and the surviving four-count tuples (`:572` and siblings) carry the coverage. `correlation_id` was pinned by nothing - its deletion is guarded by mypy and the unchanged `_rollback()` order tests (`test_session_transition.py` failure-restore tests at `:229`, `:276`).

**Operational dependency inspection.** `deploy/deploy.sh` rsyncs `scripts/` and `docs/`; no new file, no config key, no migration; internal DTO fields only. No operator-visible behavior change (the `/session load` message is unchanged - it never printed `n_messages`).

**Persisted schema check**: N/A. No stored format or table change.

## Implementation steps
1. [ ] Confirm the declared predecessors landed (007, 004; 006 transitively); re-read `models.py`, `session_restore.py`, `session_transition.py`, `cmd_session.py:548-550`, both test files at the then-current tree (UNK-01); re-capture the `## Tests` baselines.
2. [ ] Delete the two fields, their construction sites, and the docstring sentence; update the three `test_session_restore.py` assertions (rename `test_n_messages_reflects_fetched_count`) and the `test_agent_cmd_session.py` kwarg in the same commit (REQ-001, REQ-002, REQ-003). Run `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`, and the three behavior suites (identical outcomes).
3. [ ] Edit `agent_04_01:44` (drop "correlation id,"); run `uv run python tools/generate_reference_table.py --manifests`, review the diff row-by-row (expected empty for `:214`/`:245`), then `--check`; run `uv run python tools/check_docs_quality.py`. (REQ-004, REQ-005)
4. [ ] Run the AC greps (`n_messages`/`correlation_id` sweeps), the AC-5 absent-file diff check, the mutation guard scratch check (report-only), `uv run pytest tests/agent -q`, full `uv run pytest`, and `uv run python tools/run_validation_gates.py --full`. Report the five-field snapshot and the two-count-name outcome. (AC-1..AC-6)

### Release units
**Unit**: field deletions with their construction and test sites | **Phases**: 1, 2 | **Reason**: a deleted dataclass field with a surviving construction kwarg is a `TypeError` at import/test time; the two fields, their assignments, and all five test sites are one atomic commit.
**Unit**: docs and index | **Phases**: 3, 4 | **Reason**: the prose list and the generated index describe the shipped shape; gates close the Plan.

## Validation plan
| Target | What to Run | Expected Result |
|---|---|---|
| Field gone (restore DTO) | `rg -n "n_messages" scripts/agent/services/ tests/agent/test_session_restore.py tests/agent/commands/test_agent_cmd_session.py` | Only export-API hits in `scripts/agent/services/models.py` (`ExportResult`); no DTO field, no kwarg, no assertion |
| Field gone (snapshot) | `rg -n "correlation_id" scripts/agent/services/session_transition.py` | No match |
| Rollback intact | `git diff -- scripts/agent/services/session_transition.py` | Two deletions only (`:63`, `:75` equivalents); `_rollback()` byte-identical |
| Behavior suites | `uv run pytest tests/agent/test_session_restore.py tests/agent/services/test_session_transition.py tests/agent/commands/test_agent_cmd_session.py -q` (before and after) | Identical outcomes, identical counts (31 / post-007 count / 84) |
| Static | `uv run mypy scripts/agent`, `uv run ruff check scripts/agent` | Green |
| Export API untouched | `git diff -- scripts/agent/commands/output_port.py scripts/agent/cli_view.py scripts/agent/session.py` plus `git diff -- scripts/agent/services/models.py` review | Export rows unchanged; models.py diff limited to `SessionRestoreResult` |
| Docs | `uv run python tools/check_docs_quality.py`; `uv run python tools/generate_reference_table.py --manifests` then `--check` | Green; regeneration diff reviewed, expected empty for the two rows |
| Whole suite | `uv run pytest tests/agent -q`, full `uv run pytest`, `uv run python tools/run_validation_gates.py --full` | Execution-time baselines, all green, zero delta |

## Risks
- **Risk**: a surviving construction or read of a deleted field outside the census (e.g. a dynamically-constructed `SessionRestoreResult(**kwargs)`). **Mitigation**: mypy is the completeness net for static sites; the execution sweep re-runs `rg n_messages` / `rg correlation_id` across `scripts/` and `tests/` (AC-1/AC-2), and a dynamic dict-splat construction would fail the pinned suites.
- **Risk**: predecessor drift in `session_transition.py` or `test_agent_cmd_session.py` (007/004 land with different row shapes than pinned). **Mitigation**: step 1 re-reads every shared file at execution; the declared `Depends on` rows pin the order; AC-2's diff review catches cross-contamination.
- **Risk**: the test rename breaks an external runner that pins the test name. **Mitigation**: verified no in-repo pins; if an owner surfaces one, the rename is reverted to a body-only edit (Assumptions row).
- **Residual**: none - both questions in the Issue (doc citation, keep-or-delete) are resolved by verification and recorded here.

## Execution Status
**Status**: Not started

### Execution Status
| Phase | Task | Status | Notes |
|---|---|---|---|
| 1 | Confirm predecessors landed; re-read files; re-capture baselines | Pending | - |
| 2 | Delete fields and construction sites; replace test assertions; run suites | Pending | - |
| 3 | Docs edit, regeneration review, docs gates | Pending | - |
| 4 | AC greps, diff checks, full gates, report | Pending | - |

### Blocker Log
| Date | Blocker | Impact | Resolution / Status |
|---|---|---|---|
| - | None recorded | - | - |

### Work Items Created
| Item | Type | Purpose | Source | Status |
|---|---|---|---|---|
| None | - | The Issue's single "Needs confirmation" (external citation of `n_messages`) was resolved by verification: no documentation cites it | Issue Unresolved Questions, verification | Not created - resolved |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-111832_sessrev008_drop-unread-dto-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-193953
- **Evidence revision**: e18fd344008ca18b8eae989dfe809b1ca66fe823 - the 40-hex HEAD at which the evidence was verified
- **Related target files**: `scripts/agent/services/models.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/services/session_transition.py`, `tests/agent/test_session_restore.py`, `tests/agent/commands/test_agent_cmd_session.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
- **Source verification**: the Issue's `## Adversarial Verification (2026-12-15)` confirmed both fields write-only with exact construction/read censuses, added the missing `test_agent_cmd_session.py:390-392` target row, enumerated the export-API name collisions to protect, resolved the doc-citation question (only the unrelated `agent_14:184` row), pinned the four `test_session_restore.py` sites and the `agent_04_01:44` prose row, and corrected the dependency from `sessrev006` to `sessrev007` with the sequencing requirement this Plan adopts

- Finding: two DTO fields (`SessionRestoreResult.n_messages`, `SessionTransitionSnapshot.correlation_id`) are written but never read by production code - the first duplicates `fetched` by identical expression, the second is recomputed by every consumer - fixed by deleting both with their construction sites, replacing the equality-only test assertions with `fetched` coverage, and dropping "correlation id" from the snapshot docs list.
- Evidence: `scripts/agent/services/models.py:133-134`, `:138`, `scripts/agent/services/session_restore.py:247-254`, `scripts/agent/services/session_transition.py:63`, `:75`, `:80-83`, `:197-208`, `scripts/agent/commands/cmd_session.py:548-550`, `tests/agent/test_session_restore.py:70`, `:166-170`, `:572-573`, `tests/agent/commands/test_agent_cmd_session.py:390-392`, `scripts/agent/services/models.py:362` (export collision, untouched), `scripts/agent/commands/output_port.py:99`, `:224`, `scripts/agent/cli_view.py:241`, `scripts/agent/session.py:140-142`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:44`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md:184`, `:214`, `:245`, `implementations/done/20261204-233016_63_scripts_agent_session_persister.py.md`; collected-count baselines recorded in `## Tests`
- Related done work: `plans/20261215-193200_sessrev007_reset-all-session-counters.md` (declared same-file predecessor via `sessrev006`), `plans/20261215-190403_sessrev004_type-list-sessions-rows.md` (declared predecessor on the shared test file).
- Related open issues: the later `sessrev012` Plan shares `scripts/agent/services/session_transition.py` (its import-block row `:29-34`) with this Plan's snapshot rows; 008 lands first and 012 records the sequencing.
