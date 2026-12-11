## Goal
Make a requeued source event's DLQ artifact rebuildable from SQLite (`REQ-001`: drop the reconcile selection's `redelivered_from` exclusion) and remove the legacy archive API (`REQ-005`: delete `archive_dlq_record` and its docstring references), including the companion test coverage for the rebuild regression (`REQ-002`), the post-NACK promotion-failure recovery proof (`REQ-003`), and the removal pin (`REQ-006`).

## Scope
**Release unit**: Legacy API removal with generated surface

The `archive_dlq_record` deletion (Plan Phase 3) breaks `tools/generate_reference_table.py --check` and `tools/check_compat_shims.py --check-removed-names` until the seq 04 and seq 05 regenerations (Plan Phase 4) land; these documents must be executed as one release unit. The `REQ-001` clause removal and the companion-test additions can land in an earlier commit than the deletion.

## Assumptions
- Evidence was verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this document's cited files unchanged, so the cited `scripts/eventbus/dlq.py` lines are current.
- `archive_dlq_record` has zero production callers: repo-wide and `/opt/llm` caller scans completed in the Plan's Steps 2/5 (`tools/scan_change_consumers.py --seed archive_dlq_record` candidates were all test files). Deletion is revertable via git (Plan UNK-01, non-blocking).
- The current NACK-route response on a post-commit promotion failure (server error) is acceptable as-is; the companion tests assert existing behavior, they do not redesign the error path (Plan Assumptions).
- Plan UNK-02: during editing, confirm no other wording in `scripts/eventbus/dlq.py` or the companion tests still narrates the retired `requeued/` move; the current scan shows the only occurrences are `dlq.py:209-210`, `dlq.py:302`, and the `tests/eventbus/test_eventbus_dlq.py:1249` docstring, all in this document's scope.
- `import os` (`scripts/eventbus/dlq.py:6`) stays used after the deletion: `os.replace` remains at `dlq.py:349` (atomic artifact write); no import removal is needed.

## Design decisions
- SQLite stays the sole source of truth: the rebuild selection is `e.dlq_at IS NOT NULL` plus a missing/mismatched top-level `{event_id}.json`. Deleting only the `NOT EXISTS ... redelivered_from` clause restores the ADR-006 Detail 15/19 contract without a new predicate, because requeued child rows are ordinary delivery rows with `dlq_at IS NULL` and stay out of the selection.
- Delete `archive_dlq_record` outright rather than shim it: it contradicts the approved lineage model, the caller inventory is complete, and `tools/compat_exceptions.toml` needs no entry (removal for good, not a shim).
- Recovery proof stays behavior-asserting: injected failures at the two promotion windows map to the two existing repair paths (`sweep_orphans` re-evaluates `is_promotable`; `process_outbox` re-drives the `pending` outbox row); no new response shape is asserted.

## Alternatives considered
- Keep the exclusion and add a requeue-aware rebuild branch: rejected — the exclusion is the only element contradicting the lineage contract, and requeued descendants are already excluded by `dlq_at IS NOT NULL`.
- Deprecate `archive_dlq_record` behind a compat shim: rejected — zero callers (scan evidence) and the API's `requeued/` move contradicts the DB-only requeue model.

## Implementation
### Target file
`scripts/eventbus/dlq.py`

### Procedure
1. Plan Phase 1 (`REQ-001`): delete the line `AND NOT EXISTS (SELECT 1 FROM events d WHERE d.redelivered_from = e.event_id)` from the `reconcile_missing_dlq_files` SELECT (clause at `dlq.py:224`); rewrite the `reconcile_missing_dlq_files` docstring passage at `dlq.py:209-210` so the orphan-classification text describes the subdirectory exclusion without naming `archive_dlq_record` or asserting the retired `requeued/` flow.
2. Plan Phase 3 (`REQ-005`): delete the whole `archive_dlq_record` function (`dlq.py:536-557`); keep the `_count_orphan_dlq_files` docstring behavior statement at `dlq.py:302` ("the `requeued/` subdirectory is not scanned") but state it as a scan-boundary fact, not as behavior of the deleted function.

### Method
- One-line SQL deletion inside the existing constant-string SELECT (the `# nosec B608` comment stays valid: fragment unchanged in nature, values parameterized).
- Docstring rewording and a whole-function deletion; no signature, import, or call-graph change (no production caller exists).
- Run the eventbus test battery before the commit; commit the deletion together with the seq 04 and seq 05 regenerations (release unit).

### Details
- After the change the selection ends at `WHERE e.dlq_at IS NOT NULL` (the `dlq_at IS NOT NULL` boundary keeps requeued descendants out; idempotence is unchanged: `dst.exists()` never rewrites, mismatch stays report-only, reconciliation writes no SQLite state).
- `reconcile_missing_dlq_files` stays B(8) (one clause removed, none added); module size 20589 B drops further under the 32768 B gate; `lint-imports` edges are unchanged.
- `dlq.py:210` currently reads "(the requeued/ subdirectory used by archive_dlq_record is not scanned)"; after the change it must not name the removed symbol (a surviving backticked reference is a `tools/check_compat_shims.py --check-doc-symbols` finding outside historical archives).

### Companion test files
- `tests/eventbus/test_eventbus_dlq.py`
  - Procedure: add the promote (sweep) → materialize → `POST /dlq/{event_id}/requeue` → delete source JSON → `reconcile_missing_dlq_files` (`rebuilt: 1`) → canonical-bytes-equal regression with lineage-unchanged and second-pass `rebuilt: 0` assertions (`REQ-002`); rewrite the `test_reconcile_audit_note_requeued_subdirectory_not_orphaned` docstring at `:1246-1256` to current lineage wording while keeping its subdirectory-not-orphaned assertion; add a module-level pin (new) asserting `eventbus.dlq` no longer exposes `archive_dlq_record` (`REQ-006`).
  - Validation: `uv run pytest tests/eventbus/test_eventbus_dlq.py -q` (the removal pin and the regression pass; existing reconcile/requeue/lineage tests pass unchanged).
- `tests/eventbus/test_eventbus_ack_nack.py`
  - Procedure: add the injected promotion-failure tests through the NACK route — window (a) failure before the outbox insert, repaired by `sweep_orphans` in one background cycle; window (b) failure at the artifact-write step after the outbox insert, re-driven by `process_outbox` — asserting exactly one promotion, one `dlq_outbox` row, one artifact, and that a repeated attempt key, a restart, or a repeated cycle never increments `consumer_delivery_failure_count` or duplicates rows/artifacts (`REQ-003`); follow the `tests/eventbus/test_eventbus_dlq.py:1056-1116` own-`tmp_path` + `monkeypatch` pattern with no timing assumptions.
  - Validation: `uv run pytest tests/eventbus/test_eventbus_ack_nack.py -q` (all scenarios pass deterministically under `pytest -n logical`).

## Compatibility considerations
- The deletion breaks `tools/generate_reference_table.py --check` and `tools/check_compat_shims.py --check-removed-names` until the seq 04 (`registry/manifests/eventbus_api.yaml`) and seq 05 (`docs/24_eventbus/eventbus_08_reference_api.md`) regenerations land — the declared release unit; do not hand-edit either generated surface.
- No test pins the eventbus manifest entry count; no `tools/compat_exceptions.toml` entry is needed.
- The deployed `/opt/llm/scripts/eventbus/dlq.py` keeps the stale definition until the deploy hand-off (Plan Phase 6); deploy remains a user decision after commit and push.

## Security considerations
- No new attack surface: reconciliation still only writes derived `{event_id}.json` artifacts atomically under `deadletter_dir`, never rewrites or deletes, and writes no SQLite state; the existing parameterized-SQL `# nosec B608` justification remains accurate.

## Rollback considerations
- Single-commit revert restores the clause and the function; the Plan's residual risk (an unversioned operator script calling `archive_dlq_record`) is mitigated by the zero-caller scan and operator confirmation before deploy (Plan UNK-01).

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run pytest tests/eventbus/test_eventbus_dlq.py tests/eventbus/test_eventbus_ack_nack.py tests/eventbus/test_eventbus_dlq_outbox.py tests/eventbus/test_eventbus_dlq_promotion.py tests/eventbus/test_eventbus_requeue_edge_cases.py -q` | New regressions pass; all pre-existing reconcile/requeue/lineage tests pass unchanged |
| `uv run ruff format --check scripts/eventbus/dlq.py tests/eventbus/test_eventbus_dlq.py tests/eventbus/test_eventbus_ack_nack.py` and `uv run ruff check` (same files) | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass; the reference-drift gate only after seq 04 and seq 05 land (same release unit) |
| `uv run python tools/check_compat_shims.py` | Exit 0 once no surviving `archive_dlq_record` reference remains outside historical archives |

## Completion criteria
- The reconcile SELECT no longer contains the `redelivered_from` exclusion and a requeued source event's deleted artifact is rebuilt byte-identically with lineage rows unchanged (`AC-1`, `AC-2`).
- `archive_dlq_record` no longer exists in `scripts/eventbus`, no in-file wording still narrates the `requeued/` move as current behavior, and the module-level removal pin passes (`AC-4`).

## Out of Scope
- Regenerating `registry/manifests/eventbus_api.yaml` and `docs/24_eventbus/eventbus_08_reference_api.md` (covered by the seq 04 and seq 05 documents).
- Any further `tests/eventbus/test_eventbus_ack_nack.py` changes beyond the Companion test files section of this document (the REQ-003 recovery tests are companions of this document; the frozen Plan table's rows 2 and 3 are covered here, not by separate documents).
- Documentation page wording (seq 06-09 documents) and `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` (read-only).
- Any change to `scripts/eventbus/ack_route.py`, `scripts/eventbus/delivery_repo.py`, or the NACK route's response behavior; retention, archive, and WAL behavior (separate Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit `scripts/eventbus/dlq.py` per Procedure 1 (REQ-001 clause + docstring) | Completed | 20261211-101753 | 20261211-101753 | Lands with Plan Phase 1 Files: scripts/eventbus/dlq.py |
| 2 | Edit `scripts/eventbus/dlq.py` per Procedure 2 (delete `archive_dlq_record`, reword docstrings) (REQ-005) | Completed | 20261211-101753 | 20261211-101753 | Commit together with seq 04 and seq 05 (release unit) archive_dlq_record deleted; docstrings reworded; os import still used (dlq.py:347,349,352) |
| 3 | Add companion tests per Companion test files (REQ-002, REQ-003, REQ-006) | Completed | 20261211-101753 | 20261211-102928 | REQ-003 companion lands with Plan Phase 2 REQ-002 regression, REQ-006 pin, REQ-003 windows (a)/(b) added; targeted battery 100 passed; ruff+mypy clean |
| 4 | Run the Validation plan batteries and gates | Completed | 20261211-102928 | 20261211-103839 | Reference-drift gate requires seq 04 and seq 05 landed check_compat_shims (+--check-removed-names) exit 0; generate_reference_table --check reports manifest DRIFT until seq 04/05 regenerate (declared release unit) end-of-unit run: 19124 passed 1 skipped; diff-cover no coverable changed lines; fast gates Pass |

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
- **Requirement ID**: `REQ-001` (reconcile requeued source events) and `REQ-005` (legacy archive API removal); companions cover `REQ-002`, `REQ-003`, `REQ-006`
- **Source issue**: `issues/20261209-110028_evbc001_dlq-reconcile-ack-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-074655_evbc001_dlq-reconcile-ack-recovery.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-090036
- **Related target files**: `scripts/eventbus/dlq.py`, `tests/eventbus/test_eventbus_dlq.py`, `tests/eventbus/test_eventbus_ack_nack.py`
