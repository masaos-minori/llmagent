# DLQ artifact reconciliation, ACK/NACK recovery, and legacy requeue removal

## Goal
- Make every promoted DLQ event reconstructible from SQLite even after it was requeued, prove by tests that a promotion failure after a committed NACK is recovered by the background sweep/outbox re-drive without duplicate counts or artifacts, and remove the legacy `archive_dlq_record` move-to-`requeued/` API that contradicts the approved lineage model.

## Priority
High

## Scope
- **In-Scope**: drop the `redelivered_from` exclusion from the reconciliation selection; add the rebuild-after-requeue regression; add post-NACK promotion-failure recovery tests (both failure windows, restart and idempotent-retry scenarios); delete `archive_dlq_record` and its stale docstring narratives; regenerate the API manifest and generated reference through their generator; align the DLQ operations, DLQ endpoint, delivery-semantics, and ACK/NACK endpoint documentation pages.
- **Out-of-Scope**: changing the approved ADR-006 lineage contract or the per-consumer promotion predicate (ADR-006 INV-13); retention, archive, and WAL behavior (the separate retention issue); hand-editing `docs/24_eventbus/eventbus_08_reference_api.md`; changing the NACK route's current response behavior (the recovery proof asserts existing behavior, it does not redesign the error path).
- **Dependencies**: Blocks the EventBus documentation reconciliation task (evbc005, "Documentation and ADR reconciliation for the EventBus reference"); its plan must be generated after this Plan so it reads the final DLQ behavior. No upstream dependency; the ADR-006 lineage contract was verified first (Step 2) and is not changed here.

## Background
- The three review items (EVB-H01, EVB-M01, EVB-M02) share the DLQ and delivery transaction boundary and the same test files, so one batch avoids repeatedly editing `scripts/eventbus/dlq.py` and the DLQ tests.
- The approved lineage model (ADR-006 Decision Detail 19; `docs/24_eventbus/eventbus_04_dlq_endpoint.md:54`) keeps the source event in the DLQ after a requeue: `scripts/eventbus/dlq_repo.py:41-120` (`redeliver_event`) inserts a child row with `redelivered_from` and changes only the database; `requeued/` is never written by the service.
- The reconciliation selection (`scripts/eventbus/dlq.py:224`) still excludes a source event once a `redelivered_from` child exists. That clause was added in commit `e858a38f3` under the earlier ebdlqrecon002 assumption (archived plan `plans/done/20261028-231610_ebdlqrecon002_rebuild-missing-dlq-files.md:80,88,129`) that a requeue moved the DLQ file into `requeued/`. Under the current DB-only requeue, a requeued source event whose derived JSON is lost is never rebuilt, contradicting `docs/24_eventbus/eventbus_03_dlq_operations.md` ("Missing Files ... rebuilds the lost file from the SQLite row").
- `archive_dlq_record` (`scripts/eventbus/dlq.py:536-557`) still exists in source and in the generated manifest (`registry/manifests/eventbus_api.yaml:319-321`); a repo-wide and `/opt/llm`-deployed-tree caller scan found no production caller (only its own definition, `dlq.py:210` and `dlq.py:302` docstrings, the generated manifest/reference row, and one test docstring). vulture flags it only at 60 % confidence, so the deletion rests on the caller scan, not the heuristic.
- NACK and promotion are separate commits: `nack_event` commits in its own transaction (`scripts/eventbus/delivery_repo.py:37-244`, commit at `:244`); promotion commits later in the DLQ promotion path (`scripts/eventbus/dlq.py:113-181`); a promotion failure propagates from `_nack_and_promote` (`scripts/eventbus/ack_route.py:169-215`) as a server error while the NACK stays committed. Self-heal exists through `_dlq_loop` (`scripts/eventbus/app.py`: `sweep_orphans` → `process_outbox` → `reconcile_missing_dlq_files`) but is proven only at module level (`tests/eventbus/test_eventbus_dlq.py:690-767`), never through the NACK route.

## Problem
- A requeued source event does not get its derived DLQ artifact rebuilt after the original JSON is lost, leaving the SQLite source of truth and the derived artifact out of step (real gap, confirmed against code and docs).
- The post-commit promotion-failure window after a NACK is not proven by any test through the NACK route; the recovery claim is currently backed only by a module-level test.
- The legacy `archive_dlq_record` API contradicts the current lineage model and misleads implementers; its removal was pending a completed caller inventory, which Step 2/5 now provides.

## Reason for Change
The three gaps sit in the same code and test files; the stale legacy API and the stale reconcile exclusion are live contradictions of the approved artifact-reconstruction contract. Fixing them together avoids repeated edits to `scripts/eventbus/dlq.py` and the DLQ tests. No time-critical trigger beyond that.

## Implementation Intent
Keep SQLite as the sole source of truth and preserve idempotent, report-only artifact reconstruction. Widen the reconcile selection by removing only the exclusion that conflicts with the lineage contract; prove the split-transaction recovery with injected-failure tests against the existing behavior (no route redesign); delete only compatibility-only code after the completed caller analysis, regenerating (not hand-editing) the generated API surface.

## Requirements
- `REQ-001` (EVB-H01): Remove only the `AND NOT EXISTS (SELECT 1 FROM events d WHERE d.redelivered_from = e.event_id)` clause (`scripts/eventbus/dlq.py:224`) from the reconciliation selection, and rewrite the surrounding docstring/comment that still assumes the legacy move-to-`requeued/` behavior; do not modify source-event state, the requeue transaction, or the child-selection boundary (`dlq_at IS NOT NULL` keeps requeued descendants out of scope).
- `REQ-002` (EVB-H01 regression): Add tests that promote, materialize, requeue, delete the original JSON, reconcile, and compare canonical bytes; assert lineage is unchanged, repeated reconciliation is a no-op, and existing orphan/mismatch/concurrency coverage still passes.
- `REQ-003` (EVB-M01): Add tests that inject a promotion failure immediately after a successful NACK commit — both windows (failure before the outbox insert, repaired by `sweep_orphans`; failure after the outbox insert, repaired by `process_outbox` re-drive) — run one background cycle, and assert exactly one promotion, one outbox row, one artifact, and that a repeated attempt key or a restart never increments the failure count or duplicates artifacts.
- `REQ-004` (EVB-M01 docs): Document the NACK/promotion transaction boundary and the error classification (server error after a committed NACK; recovery by the background sweep) on the ACK/NACK endpoint page, consistent with `docs/24_eventbus/eventbus_03_dlq_operations.md`.
- `REQ-005` (EVB-M02): Delete `archive_dlq_record` (`scripts/eventbus/dlq.py:536-557`) and update the `dlq.py` docstrings that reference it (`:210`, `:302`), retaining the current artifact-preservation behavior (subdirectory files are still outside the orphan scan; nothing is deleted automatically).
- `REQ-006` (EVB-M02 tests): Replace the stale test narrative that describes the archive API (`tests/eventbus/test_eventbus_dlq.py:1246-1256` docstring) with current lineage behavior, keeping the useful subdirectory-not-orphaned assertion, and pin the removal with a module-level check that the symbol no longer exists.
- `REQ-007` (EVB-M02 generated surface): Remove the `archive_dlq_record` entry from `registry/manifests/eventbus_api.yaml:319-321` and the generated reference row by regenerating both through `tools/generate_reference_table.py`; never hand-edit the generated block.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/dlq.py` | DLQ promotion, reconciliation, legacy archive API | Remove the `redelivered_from` exclusion from the reconcile selection and rewrite its docstring/comment; delete `archive_dlq_record` and its docstring references | REQ-001, REQ-005 / AC-1, AC-4 | exclusion clause at line 224; reconcile docstring lines 204-218; `_count_orphan_dlq_files` docstring line 302; `archive_dlq_record` lines 536-557 (checked in Step 2) | `tests/eventbus/test_eventbus_dlq.py`, `tests/eventbus/test_eventbus_ack_nack.py` | Verified |
| `tests/eventbus/test_eventbus_dlq.py` | DLQ reconciliation and lineage tests | Add the rebuild-after-requeue regression and the removal pin; rewrite the stale archive-API docstring | REQ-002, REQ-006 / AC-1, AC-2, AC-4 | reconcile test block lines 960-1256; `test_reconcile_audit_note_requeued_subdirectory_not_orphaned` lines 1246-1256 docstring names `archive_dlq_record`; module-level self-heal test lines 690-767 (checked in Step 2) | self | Verified |
| `tests/eventbus/test_eventbus_ack_nack.py` | NACK route behavior tests | Add the two promotion-failure-window tests plus restart and repeated-attempt-key scenarios | REQ-003 / AC-3 | 818-line file contains no promotion-failure-after-NACK test (Step 2 scan); route promotion call at `scripts/eventbus/ack_route.py:205-210` | self | Verified |
| `registry/manifests/eventbus_api.yaml` | Generated API manifest | Regenerate so the `archive_dlq_record` entry disappears; gate `generate_reference_table.py --check` | REQ-007 / AC-5 | entry lines 319-321 (checked in Step 2) | CI gate `tools/generate_reference_table.py --check` | Verified |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Generated API reference | Regenerate the `AUTO-GENERATED` block through the generator (remove the `archive_dlq_record` row) | REQ-007 / AC-5 | generated row line 109 (checked in Step 2) | CI gate `tools/generate_reference_table.py --check` | Verified |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | DLQ operations documentation | Make explicit that the missing-file rebuild covers every promoted event (`dlq_at IS NOT NULL`), including requeued source events | REQ-001 / AC-1 | "Missing Files" and "Artifact lifecycle" sections describe rebuild from SQLite without the requeue exclusion wording (checked in Step 5) | `tools/check_docs_consistency.py --domain eventbus` | Verified |
| `docs/24_eventbus/eventbus_04_dlq_endpoint.md` | DLQ endpoint documentation | Extend the requeue "Files" bullet: a source file lost after requeue is rebuilt by reconciliation from SQLite | REQ-001 / AC-1 | requeue Files bullet line 54 (checked in Step 2) | `tools/check_docs_consistency.py --domain eventbus` | Verified |
| `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` | Delivery-semantics documentation | State in the artifact-lifecycle bullet that reconciliation covers requeued source events | REQ-001 / AC-1 | artifact-lifecycle bullet line 195 (checked in Step 5) | `tools/check_docs_consistency.py --domain eventbus` | Verified |
| `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md` | ACK/NACK endpoint documentation | Add the NACK/promotion transaction boundary and error classification: NACK commits in its own transaction; a post-commit promotion failure is a server error with the NACK state kept and repaired by the background sweep; a repeated attempt key stays a no-op during recovery | REQ-003, REQ-004 / AC-3, AC-5 | NACK tables and the promotion note ("a NACK never fails on a DLQ file write") lines 40-80 do not classify the post-commit promotion-failure server error (checked in Step 5) | `tools/check_docs_consistency.py --domain eventbus` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/ack_route.py` | `_nack_and_promote` (`:169-215`) is the committed-NACK-then-promote call path the failure-injection tests target; its current response behavior is asserted, not changed | REQ-003 |
| `scripts/eventbus/delivery_repo.py` | `nack_event` (`:37-244`) commits the NACK in its own transaction (`:244`); the tests assert this boundary | REQ-003 |
| `scripts/eventbus/dlq_repo.py` | `redeliver_event` (`:41-120`) is the DB-only requeue; `insert_outbox_row` (`:129-139`) and `done_outbox_event_ids` (`:209`) define the re-drive semantics the tests assert | REQ-001, REQ-003 |
| `scripts/eventbus/app.py` | `_dlq_loop` order (`sweep_orphans` → `process_outbox` → `reconcile_missing_dlq_files`, imports at `:39-43`) is the recovery path the tests exercise | REQ-002, REQ-003 |
| `tests/eventbus/test_eventbus_dlq_outbox.py` | Existing outbox/reconcile coverage (`:201-250` interrupted-tmp rebuild, `:609-638`) must be extended without duplication | REQ-002, REQ-003 |
| `tests/eventbus/test_eventbus_dlq_promotion.py` | Requeue lineage tests (`:230-261`) pin the lineage behavior this Plan preserves | REQ-001, REQ-002 |
| `tests/eventbus/test_eventbus_requeue_edge_cases.py` | Requeue edge semantics (double-requeue 409, `sweep_orphans` usage `:254-309`) must keep passing | REQ-001 |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | The approved lineage/artifact contract (Decision Detail 15 at `:87`, Detail 19) that this Plan implements and must not change | REQ-001, Constraint |
| `plans/done/20261028-231610_ebdlqrecon002_rebuild-missing-dlq-files.md` | Historical origin of the exclusion clause (`:80`, `:88`, `:129`): its rationale assumed the requeue moved the file to `requeued/` | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): A requeued source event's artifact is rebuilt from SQLite with byte-identical canonical content (compared through the existing canonicalization) without changing SQLite lineage: the source keeps `dlq_at`, the child keeps `redelivered_from`, and requeued descendants stay out of the rebuild selection.
- `AC-2` (REQ-002): Reconciliation stays idempotent (an existing file is never rewritten; a second pass reports `rebuilt: 0`), mismatched and orphan files stay report-only, and the existing concurrency test still passes.
- `AC-3` (REQ-003): For both injected failure windows, one background cycle produces exactly one promotion, one `dlq_outbox` row, and one artifact; a repeated attempt key, a restart, or a repeated cycle never increments `consumer_delivery_failure_count` and never duplicates outbox rows or artifacts.
- `AC-4` (REQ-005, REQ-006): No archive move-to-`requeued/` code path remains in `scripts/eventbus`; a test pins that `archive_dlq_record` no longer exists on the module; current requeue, audit, and reconciliation tests still pass.
- `AC-5` (REQ-004, REQ-007): The manifest and generated reference no longer list `archive_dlq_record` and `tools/generate_reference_table.py --check` passes; the ACK/NACK endpoint page documents the transaction boundary and error classification; `tools/check_docs_consistency.py --domain eventbus` and `tools/check_compat_shims.py` pass.

## Tests
- `REQ-001/REQ-002`: new regression in `tests/eventbus/test_eventbus_dlq.py` — promote (sweep), file exists, `POST /dlq/{event_id}/requeue` (200), delete the source JSON, `reconcile_missing_dlq_files` reports `rebuilt: 1`, the rebuilt bytes equal the canonical record rebuilt from the DB row; lineage rows unchanged; second reconcile reports `rebuilt: 0`; `tests/eventbus/test_eventbus_dlq_promotion.py` and `tests/eventbus/test_eventbus_requeue_edge_cases.py` keep passing unchanged.
- `REQ-003`: new tests in `tests/eventbus/test_eventbus_ack_nack.py` — (a) monkeypatch the DLQ promotion entry point to raise immediately after the committed NACK: the route surfaces a server error, `consumer_delivery_failure_count` equals `max_retry` exactly once, `dlq_at` is still NULL and no outbox row exists; then one background cycle (`sweep_orphans` + `process_outbox`) promotes exactly once with one `done` outbox row and one artifact file. (b) same injection at the artifact-write step after the outbox insert: a `pending` row survives and `process_outbox` re-drives it to one `done` row and one artifact. (c) after (a), a repeat NACK with the same idempotency key is a no-op (count unchanged, 200) and a reopen-and-sweep restart cycle still produces exactly one promotion; a further cycle adds nothing.
- `REQ-005/REQ-006`: module-level assertion that `eventbus.dlq` no longer exposes `archive_dlq_record`; rewritten docstring on the subdirectory-not-orphaned test with its assertion kept.
- Suite gates: `uv run pytest tests/eventbus -q`; then the full `uv run python tools/run_validation_gates.py` (after `git add -N` for new files), which includes the diff-cover 90 % gate and the reference/compat/doc checkers named in the Validation plan.

## Documentation Impact
The `docs/00_index.md` "Document References by Task" mapping for EventBus DLQ/delivery work points to the eventbus documentation domain pages named in rows 6-9 of the frozen table (DLQ operations, DLQ endpoint, offsets/delivery semantics, ACK/NACK endpoints), and the generated reference (row 5) is regenerated via its generator, not edited. Requirements REQ-001, REQ-004, and REQ-007 drive the updates.

## Assumptions
- The current response behavior on a post-commit promotion failure (server error from the NACK route) is acceptable as-is: REQ-003 proves recovery of that state, and REQ-004 documents it; no route error-handling redesign is in scope.
- `scripts/eventbus/ack_route.py`, `scripts/eventbus/delivery_repo.py`, `tests/eventbus/test_eventbus_dlq_outbox.py`, and `tests/eventbus/test_eventbus_dlq_promotion.py` appear in the Issue's Target Files or Areas but need no modification: the Step 2/3 consumer and test scans show the recovery behavior they would carry is already implemented and pinned, so they become read-only Reference Files.
- The operational inspection found no live consumer of the production EventBus database: nothing listens on port 8015, `fuser /opt/llm/db/eventbus.sqlite` reports no holder, and the only running `python -m eventbus.app` process is a leftover test spawn whose open fds point to deleted pytest tmp databases. `/opt/llm/deadletter/` contains no files (no legacy `requeued/` artifacts). No service coordination is required during development; the deployed copy under `/opt/llm/scripts/eventbus/dlq.py` (which still defines `archive_dlq_record`) is refreshed only by the deploy handoff.
- Deploy is a user decision after the change is committed and pushed (`skills/deploy/SKILL.md` approval gate).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any operator script outside the repository calls `archive_dlq_record` (it is a Python API, not an HTTP endpoint; repo-wide and `/opt/llm` scans found no caller) | Scripts or notebooks not versioned in the repository or deployed tree | Caller scan completed in Step 2/Step 5 with zero production hits; deletion is revertable via git; operator confirms before deploy | False |
| UNK-02 | Whether any other stale test narrative describes the old `requeued/` directory (the Issue's claim; a `tests/` search found only the one docstring at `tests/eventbus/test_eventbus_dlq.py:1249` and no assertion on a `requeued/` path) | None in-repo; the remaining check is confirming during Phase 3 editing that no other wording carries the old narrative | Handled inside Phase 3 (`REQ-006`): rewrite the found docstring and keep the subdirectory assertion | False |
| UNK-03 | Whether the later documentation-reconciliation task (evbc005) will re-edit the same `docs/24_eventbus/` pages this Plan updates | That Plan does not exist yet (this Plan blocks it) | Its cycle runs after this Plan lands and reads the final text; overlap is handled by its own duplicate-plan check | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/dlq.py` | Modify | High | 2 | High (96% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_dlq.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_ack_nack.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/eventbus_api.yaml` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_04_dlq_endpoint.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- **Reconcile selection (REQ-001)**: the rebuild loop is driven by `dlq_at IS NOT NULL` plus a missing/mismatched top-level `{event_id}.json`; removing the `NOT EXISTS ... redelivered_from` clause restores the documented contract (ADR-006 Detail 15: DLQ JSON files are derived artifacts reconstructible from SQLite). Children of a requeue are ordinary delivery rows with `dlq_at IS NULL`, so they stay out of the selection without a new predicate. Rebuild remains idempotent (never rewrites an existing file), mismatch stays report-only, and no SQLite state is written by reconciliation. No schema change: the persisted-schema checklist is `N/A` because only the SELECT predicate and dead code change.
- **Legacy removal (REQ-005)**: `archive_dlq_record` is a standalone exported function with zero production callers (repo-wide `rg` plus `/opt/llm` scan; production importers of `eventbus.dlq` are `app.py:39-43` and `ack_route.py:208` only, per `tools/scan_change_consumers.py --seed archive_dlq_record`, whose candidates were all test files). Deleting it removes the only code path that could ever write `requeued/`; the orphan-scan subdirectory exclusion behavior is retained (documented without naming the deleted function). `tools/compat_exceptions.toml` needs no entry (the API is being removed for good, not shimmed).
- **Failure-window recovery (REQ-003)**: the two windows map to the two existing repair paths — a failure before the outbox insert is repaired by `sweep_orphans` re-evaluating `is_promotable` on the committed NACK state; a failure after the outbox insert is repaired by `process_outbox` re-driving the `pending` row (idempotent completion: byte-identical artifacts are not rewritten). Tests inject failures at the promotion entry point and at the artifact-write step; neither asserts a new response shape.
- **Predictable fallout** (Path B scan): `registry/manifests/eventbus_api.yaml` and the `AUTO-GENERATED` block of `docs/24_eventbus/eventbus_08_reference_api.md` must be regenerated in the same release unit as the deletion, or the CI gate `tools/generate_reference_table.py --check` fails; `tools/check_compat_shims.py --check-removed-names --check-doc-symbols` treats any surviving backticked `archive_dlq_record` reference outside historical archives as a finding — the only current doc occurrence is the generated row itself. No test pins the eventbus manifest entry count. `scripts/eventbus/dlq.py` is 20589 B, under the 32768 B module-size gate (no split obligation). Radon: `reconcile_missing_dlq_files` B(8) and `_existing_file_mismatches` B(9) — dropping one `NOT EXISTS` clause does not raise complexity; `archive_dlq_record` deletion lowers the module total. vulture (min-confidence 80) already reports nothing for `scripts/eventbus` after this deletion. `lint-imports`: 10 contracts kept, 0 broken, unchanged (no import edges change).
- **Validation baseline** (recorded before implementation): full suite `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` → 19106 passed, 1 skipped in 267 s; `uv run coverage xml` then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` → clean baseline (no diff). Known flaky test to re-run, not chase: `tests/mcp_servers/shell/test_shell_outcome_mapping.py::TestLeakCheck::test_no_process_pipe_or_task_remains_after_one_call`.
- **ADR and scope**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` is read-only here; the change implements its existing Detail 15/19 contract rather than amending it.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

1. **Phase 1: Reconcile requeued source events**
   - [ ] Delete the `AND NOT EXISTS (SELECT 1 FROM events d WHERE d.redelivered_from = e.event_id)` clause from the reconcile selection and update the reconcile docstring/comment wording that assumes the legacy behavior (REQ-001; `scripts/eventbus/dlq.py`)
   - [ ] Add the promote → materialize → requeue → delete-source-JSON → reconcile → canonical-bytes regression, the lineage-unchanged assertions, the second-pass no-op assertion, and confirm the descendant rows are never rebuilt (REQ-002; `tests/eventbus/test_eventbus_dlq.py`)
2. **Phase 2: Prove post-NACK promotion-failure recovery**
   - [ ] Add the two injected-failure-window tests (promotion entry point, artifact-write step), the one-cycle repair assertions (exactly one promotion, one outbox row, one artifact), and the restart plus repeated-attempt-key no-count scenarios (REQ-003; `tests/eventbus/test_eventbus_ack_nack.py`)
3. **Phase 3: Remove the legacy archive API**
   - [ ] Delete `archive_dlq_record` and rewrite the `dlq.py` docstrings that name it so the subdirectory-exclusion behavior is described without the removed symbol (REQ-005; `scripts/eventbus/dlq.py`)
   - [ ] Rewrite the stale archive-API test docstring, keep the subdirectory-not-orphaned assertion, and pin the symbol's removal at module level (REQ-006; `tests/eventbus/test_eventbus_dlq.py`)
4. **Phase 4: Regenerate the generated API surface**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests` and `--type eventbus` so the `archive_dlq_record` entry and generated row disappear, then `--check` (REQ-007; `registry/manifests/eventbus_api.yaml`, `docs/24_eventbus/eventbus_08_reference_api.md`)
5. **Phase 5: Align the documentation pages**
   - [ ] State that the missing-file rebuild covers every promoted event including requeued source events (REQ-001; `docs/24_eventbus/eventbus_03_dlq_operations.md`, `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`)
   - [ ] Extend the requeue "Files" bullet with the post-requeue rebuild behavior (REQ-001; `docs/24_eventbus/eventbus_04_dlq_endpoint.md`)
   - [ ] Add the NACK transaction boundary and error classification (committed NACK, server error on post-commit promotion failure, sweep repair, repeated attempt key stays a no-op) (REQ-003, REQ-004; `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md`)
6. **Phase 6: Verification and deploy hand-off**
   - [ ] Run `uv run pytest tests/eventbus -q`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py` (includes diff-cover ≥ 90 %, `tools/generate_reference_table.py --check`, `tools/check_compat_shims.py`, `tools/check_docs_consistency.py --domain eventbus`); record commands and exit codes in the implementation report (all Requirements)
   - [ ] Hand off deploy to `skills/deploy/SKILL.md`: prerequisite is this change committed and pushed; deploying (rsync of `scripts/`, regenerated manifests/docs, and the EventBus service restart against `/opt/llm/db/eventbus.sqlite`) is the user's decision (all Requirements)

### Release units
**Unit**: Legacy API removal with generated surface | **Phases**: 3, 4 | **Reason**: deleting the exported `archive_dlq_record` makes `tools/generate_reference_table.py --check` and `tools/check_compat_shims.py --check-removed-names` fail until the Phase 4 regeneration lands; neither phase passes the gate suite alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/eventbus/dlq.py` | Unit (module-level reconcile + promotion tests, injected write failures) | `uv run pytest tests/eventbus/test_eventbus_dlq.py tests/eventbus/test_eventbus_ack_nack.py tests/eventbus/test_eventbus_dlq_outbox.py tests/eventbus/test_eventbus_dlq_promotion.py tests/eventbus/test_eventbus_requeue_edge_cases.py -q` | New regressions pass; all pre-existing reconcile/requeue/lineage tests pass unchanged |
| `tests/eventbus/test_eventbus_dlq.py` | Unit | `uv run pytest tests/eventbus -q` | Green; removal pin passes |
| `tests/eventbus/test_eventbus_ack_nack.py` | Unit (route-level with monkeypatched failure, TestClient) | `uv run pytest tests/eventbus/test_eventbus_ack_nack.py -q` | One promotion, one outbox row, one artifact; no count or artifact duplication |
| `registry/manifests/eventbus_api.yaml` | Generated-file check | `uv run python tools/generate_reference_table.py --manifests --check` | Manifest no longer contains `archive_dlq_record`; check exits 0 |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Generated-file check | `uv run python tools/generate_reference_table.py --type eventbus` then `--check` | Generated row removed; check exits 0 |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | Doc consistency | `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; wording matches implemented selection |
| `docs/24_eventbus/eventbus_04_dlq_endpoint.md` | Doc consistency | `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0 |
| `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` | Doc consistency | `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0 |
| `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md` | Doc consistency | `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; error classification documented |
| whole diff | Coverage gate | `uv run python tools/run_validation_gates.py --full` | diff-cover ≥ 90 %; all gates exit 0 |

## Risks
- **Risk**: removing the exclusion makes reconciliation rebuild a source artifact an operator had deliberately moved under the retired legacy archive flow → **Mitigation**: reconciliation only writes when the top-level `{event_id}.json` is absent, never rewrites or deletes, subdirectory files stay outside the scan, and the behavior is stated on the DLQ operations page; `/opt/llm/deadletter/` currently holds no files (inspected).
- **Risk**: forgetting the regeneration steps breaks the CI reference gate after the deletion → **Mitigation**: Phase 3+4 declared as a release unit; the regeneration and `--check` commands are explicit checklist items and gate entries in the Validation plan.
- **Risk**: the deployed tree keeps a stale copy that still defines `archive_dlq_record` until deploy → **Mitigation**: Phase 6 deploy hand-off (rsync + `DEPLOYED_REV` verification) after commit and push; deploy is gated on user approval.
- **Risk**: injected-failure route tests become flaky under `pytest -n logical` → **Mitigation**: each test uses its own `tmp_path` DB and `monkeypatch` (the existing suite pattern at `tests/eventbus/test_eventbus_dlq.py:1056-1116`), with no timing assumptions; the known shell leak-check flake is re-run once before being reported.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Reconcile requeued source events | Completed | — | 20261211-103904 |  |
| 2 | Phase 2: Prove post-NACK promotion-failure recovery | Completed | — | 20261211-103904 |  |
| 3 | Phase 3: Remove the legacy archive API | Completed | — | 20261211-103904 |  |
| 4 | Phase 4: Regenerate the generated API surface | Completed | — | 20261211-103904 |  |
| 5 | Phase 5: Align the documentation pages | Completed | — | 20261211-105033 |  |
| 6 | Phase 6: Verification and deploy hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-090036_01_scripts_eventbus_dlq.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261211-090036_04_registry_manifests_eventbus_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-090036_05_docs_24_eventbus_eventbus_08_reference_api.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-090036_06_docs_24_eventbus_eventbus_03_dlq_operations.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-090036_07_docs_24_eventbus_eventbus_04_dlq_endpoint.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-090036_08_docs_24_eventbus_eventbus_05_dlq_offsets_and_delivery_semantics.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-090036_09_docs_24_eventbus_eventbus_12_ack_nack_endpoints.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-074655
- **Evidence revision**: e0993f03d6b0dd8488dc510afa5ba502f96147c3
- **Related target files**: scripts/eventbus/dlq.py, tests/eventbus/test_eventbus_dlq.py, tests/eventbus/test_eventbus_ack_nack.py, registry/manifests/eventbus_api.yaml, docs/24_eventbus/eventbus_08_reference_api.md, docs/24_eventbus/eventbus_03_dlq_operations.md, docs/24_eventbus/eventbus_04_dlq_endpoint.md, docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md, docs/24_eventbus/eventbus_12_ack_nack_endpoints.md

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (EVB-H01); `scripts/eventbus/dlq.py:224` clause | `scripts/eventbus/dlq.py` | 1 | AC-1 | Validation plan row 1 (reconcile regressions) | Confirmed by repository evidence |
| REQ-002 | Required Changes (EVB-H01); test gap at `tests/eventbus/test_eventbus_dlq.py:960-1256` | `tests/eventbus/test_eventbus_dlq.py` | 1 | AC-1, AC-2 | New promote/requeue/delete/reconcile regression in `tests/eventbus/test_eventbus_dlq.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (EVB-M01); `scripts/eventbus/ack_route.py:205-210`, `scripts/eventbus/delivery_repo.py:244` | `tests/eventbus/test_eventbus_ack_nack.py` | 2 | AC-3 | Injected-failure-window, restart, and repeated-attempt-key tests in `tests/eventbus/test_eventbus_ack_nack.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (EVB-M01); `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md:40-80` gap | `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md` | 5 | AC-3, AC-5 | `tools/check_docs_consistency.py --domain eventbus` | Confirmed by repository evidence |
| REQ-005 | Required Changes (EVB-M02); `scripts/eventbus/dlq.py:536-557`, `:210`, `:302` | `scripts/eventbus/dlq.py` | 3 | AC-4 | Module-level symbol-removal pin in `tests/eventbus/test_eventbus_dlq.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes (EVB-M02) and Unresolved Questions; `tests/eventbus/test_eventbus_dlq.py:1246-1256` docstring | `tests/eventbus/test_eventbus_dlq.py` | 3 | AC-4 | Rewritten subdirectory-not-orphaned test in `tests/eventbus/test_eventbus_dlq.py` | Derived from confirmed evidence |
| REQ-007 | Required Changes (EVB-M02); `registry/manifests/eventbus_api.yaml:319-321`, `docs/24_eventbus/eventbus_08_reference_api.md:109` | `registry/manifests/eventbus_api.yaml` | 4 | AC-5 | `uv run python tools/generate_reference_table.py --manifests --check` | Confirmed by repository evidence |
| REQ-007 | Required Changes (EVB-M02); generated reference row | `docs/24_eventbus/eventbus_08_reference_api.md` | 4 | AC-5 | `uv run python tools/generate_reference_table.py --type eventbus` then `--check` | Confirmed by repository evidence |
| REQ-001 | Required Changes (EVB-H01); DLQ operations wording | `docs/24_eventbus/eventbus_03_dlq_operations.md` | 5 | AC-1 | `tools/check_docs_consistency.py --domain eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes (EVB-H01); `docs/24_eventbus/eventbus_04_dlq_endpoint.md:54` | `docs/24_eventbus/eventbus_04_dlq_endpoint.md` | 5 | AC-1 | `tools/check_docs_consistency.py --domain eventbus` | Confirmed by repository evidence |
| REQ-001 | Required Changes (EVB-H01); `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md:195` | `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` | 5 | AC-1 | `tools/check_docs_consistency.py --domain eventbus` | Confirmed by repository evidence |
| REQ-003 | Required Changes (EVB-M01); endpoint error classification | `docs/24_eventbus/eventbus_12_ack_nack_endpoints.md` | 5 | AC-3, AC-5 | `tools/check_docs_consistency.py --domain eventbus` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-090036 -->
