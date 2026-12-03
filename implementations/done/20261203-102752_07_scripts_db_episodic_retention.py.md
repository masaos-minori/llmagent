## Goal

Create the Episodic retention engine: the eligibility decision, the protection precedence, the fail-closed rule for unmapped event types, and the bounded single-transaction delete across the canonical, FTS, and Vector rows (REQ-003 to REQ-010; AC-02, AC-03, AC-04, AC-05).

## Scope
**Release unit**: run path

## Assumptions

- The engine runs after the ADR-008 Approval Record entry exists (Plan row 1, Decision Detail 27): no delete-path code is written before that record.
- The engine receives plain typed values, never the agent config dataclass, because `db` must not import from `agent`, `mcp_servers`, or `rag` (`.importlinter:32-38`, contract `db-only-uses-shared`). The caller (Plan row 10) maps the `MemoryConfig` values into the engine's own typed input.
- Protection decisions are read from the row itself; there is no persisted retention table, so a run result is reported, not stored (REQ-011).
- Legal hold and backup state are not eligibility inputs in this plan (REQ-015 is out of scope here).

## Design decisions

- New module in `db/` rather than extending `scripts/db/maintenance.py`: that file is 23658 B against the 24576 B gate (`rules/tool-gates.md:21`), 918 B of headroom, so the engine cannot be added there. The sibling precedent is `scripts/db/artifact_retention.py`, which owns its sweeps as a separate module and reuses the shared guard helpers from `db.maintenance`.
- Eligibility is a single SELECT over `event_type`, `resolution_state`, `recurrence`, `importance`, and `event_time` with an `EXISTS` on `episodic_relations` (`scripts/db/schema_sql.py:149-173`), so the protection checks are one statement and the predicate uses the `event_time` index (`scripts/db/schema_sql.py:187`).
- Deletion is one transaction with `RETURNING` to collect the deleted ids, then the FTS and Vector deletes per id, following the bounded single-transaction pattern in `scripts/db/store_impl.py:177-213`; the relation rows are removed by the `ON DELETE CASCADE` on `episodic_relations` (`scripts/db/schema_sql.py:168-169`).
- The result is a frozen dataclass declared in this module, mirroring `scripts/db/store_protocols.py:145` (`MemoryDeleteResult`); the agent-side typed result (Plan row 9) maps from it rather than importing this module's type into `agent`.

## Alternatives considered

- Reusing `delete_memories_before` in `scripts/db/store_impl.py:177`: rejected, that helper is the legacy JSONL-era path keyed on `updated_at` and pinned, and it has no state, importance, relation, or recurrence rules; `increment_recurrence` (`scripts/agent/memory/write_ops.py:296-309`) does not update `updated_at`, so age through `updated_at` cannot express the policy.
- Deciding eligibility in the agent layer and only deleting in `db/`: rejected, it moves the policy out of the store that owns the canonical table and breaks the `db-only-uses-shared` boundary.

## Implementation
### Target file
`scripts/db/episodic_retention.py` (new)

### Procedure
- Module docstring naming the module and the requirements it owns, in the style of `scripts/db/artifact_retention.py:1-13`.
- A frozen input dataclass for the typed policy values (periods mapping, batch size, per-cycle bound, threshold, recurrence step) supplied by the caller.
- `select_deletable_events(db, policy)`: the eligibility SELECT that returns the candidate ids in the protection order.
- `run_retention(db, policy, *, stop)`: bounded batch, one transaction, canonical then FTS then Vector deletes, and the typed result.

### Method

- Protection precedence, in the order the Plan fixes: resolution state, then importance, then relation reference, then age. A row is deletable only when every protection rule fails to protect it.
- Fail-closed on unmapped types: an `event_type` with no entry in the periods mapping is never deletable, and the run reports it as blocked rather than treating it as protected-by-absence.
- Recurrence extends the period from `event_time` only for resolved events; unresolved and verified rows are decided by the state rule first.
- Bounds: at most `memory_episodic_retention_batch_size` (new) rows are selected per statement and at most `memory_episodic_retention_max_rows_per_cycle` (new) rows are deleted in one run; a run that hits the bound stops and reports the count, it does not continue.
- Cooperative cancellation: `stop` is checked between batches, and an interrupted run returns `interrupted=True` with no verification claim.

### Details

- `event_time` is the age clock (`scripts/db/schema_sql.py:163`); `created_at` is not used, because the policy is stated against the event time.
- `importance` is a `REAL` in the range 0.0 to 1.0 (`scripts/db/schema_sql.py:161`), so the threshold comparison is a plain float compare; the validator (Plan row 4) already rejects a threshold above 1.0.
- The FTS and Vector tables are virtual tables (`scripts/db/schema_sql.py:174-180`, `scripts/db/schema_sql.py:195-199`), so consistency after the run is confirmed by the existing oracle `scripts/db/session_consistency.py:102-170` rather than by a new count helper.
- English docstrings, line length at most 88, no new suppression (`rules/coding.md`), and the new file stays under the 24576 B module-size gate.

## Compatibility considerations

- The module is additive: no existing `db/` module changes except `scripts/db/__init__.py` (Plan row 8), which exports its public symbols.
- The legacy memory delete path and its fence tests remain untouched; `memory_retention_days` semantics are unaffected by this engine.

## Security considerations

- Delete is the destructive path: the engine is only reachable through a `CONFIRM` approval level operation (Plan rows 10, 11), and it never runs on its own initiative; no write access outside `session.sqlite` is used.

## Rollback considerations

- N/A: revert the commit. Deleted rows are not recoverable by the code, which is why the batch and cycle bounds and the protection order are asserted by tests before the run path is exercised.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Engine contract tests | `uv run pytest tests/db/test_episodic_retention.py` | Pass (Plan row 21, `pytestmark = pytest.mark.contract` with the ADR path citation) |
| Import contract | `uv run lint-imports` | `db-only-uses-shared` passes with no new contract change |
| Module size | `uv run python tools/check_module_size.py` | New file under 24576 B |
| Post-run consistency | `uv run pytest tests/db/test_episodic_retention.py` (consistency assertions against `scripts/db/session_consistency.py:102-170`) | No FTS, Vector, or relation orphan |
| Toolchain gates | ruff, mypy, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

Eligibility, protection precedence, recurrence extension, relation protection, fail-closed unmapped types, and the batch and cycle bounds each have a passing contract test, and a completed run leaves no orphan FTS, Vector, or relation rows.

## Out of Scope

- The job registration, approval profile, and command surface (Plan rows 10 to 15).
- Legal hold and backup state as eligibility inputs (REQ-015).
- Removal of the legacy memory model, which belongs to `amem008`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `scripts/db/episodic_retention.py` (new) with the typed input, eligibility SELECT, and bounded single-transaction delete | Completed | — | 20261203-130509 | Blocked by Plan row 1 step 1 (ADR-008 Approval Record, DD-27 gate) Blocker resolved and Step 1 executed: Plan row 1 step 1 wrote the ADR-008 Approval Record entry, which is the gate this row named. Changed file: scripts/db/episodic_retention.py (new, 8670 B, under the 24576 B gate) with the typed policy and result dataclasses, the one-statement protection predicate (state, importance, relation EXISTS, age with the period CASE that yields NULL for an unmapped type), select_deletable_events with the batch limit, count_blocked_events, and run_retention with the per-cycle bound, stop checked between batches, and one transaction per batch using RETURNING before the FTS and Vector deletes. |
| 2 | Add the contract tests in `tests/db/test_episodic_retention.py` (new, Plan row 21) | Completed | — | 20261203-130509 | Same change set as the engine Step 2 executed as the same change set: tests/db/test_episodic_retention.py (new, 24 cases, one class per concern group) asserts the surviving row sets rather than delete counts, uses the in-memory connection plus the helper wrapper and the schema derived from build_session_schema_sql with plain vec0 stand-ins, and asserts post-run consistency through the existing oracle. Plan row 21 owns this file; its cycle confirms the concern groups and the taxonomy classification, and records that the file was created here. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261203-130509 | Includes `lint-imports` and `check_module_size.py` Step 3 executed: ruff format and check pass; mypy primary scope Success (682 files); lint-imports 9 kept 0 broken with no contract change; check_module_size OK; check_test_taxonomy.py reports no findings (the module carries pytestmark contract and the Accepted ADR path citation); targeted pytest tests/db/test_episodic_retention.py = 24 passed. run_validation_gates.py reports one finding, detect_stale_references new_target_exists for scripts/db/episodic_retention.py, which is the expected result after Step 1 created the file this row declared new. Failure log: the first predicate added the recurrence step without multiplying it by recurrence, so REQ-006 period + recurrence x step was not expressed and the extension case failed; corrected in the predicate. The blocked count first used NOT (predicate), which drops rows whose predicate is NULL, and was changed to total minus the eligible count. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | ADR-008 Approval Record entry for the retention decisions must exist before delete-path code (Decision Detail 27) | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` to `REQ-010` (eligibility, protection precedence, relation protection, fail-closed types, bounded batch and cycle, single-transaction delete, public API, consistency)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/db/episodic_retention.py` (new)
