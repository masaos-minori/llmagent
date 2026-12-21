## Goal
- Remove the Weekly execution claim for the two retention sweeps from the `scripts/db/maintenance.py` module-docstring cadence table, so the table matches the caller inventory (REQ-002, cadence table without an automation claim).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: docstring lines `:16` and `:17` of the "Typical maintenance schedule" table (`:12`-`:19`); no executable line changes.
- Plan: `plans/20261221-135112_dbrev003_archive-cleanup-doc-contradiction.md`, row 3.
- `docs/00_index.md` task-scope mapping: N/A, this is the code-side document of the same change and no `docs/` file is edited by this procedure.

## Assumptions
- The caller premise holds at HEAD (re-verified 2026-12-21 with `rg` over `scripts/ deploy config tools init.d`): both sweeps appear only as definitions (`scripts/db/maintenance.py:562`, `scripts/db/artifact_retention.py:299`), `scripts/db/__init__.py` re-exports, and `tests/db/test_db_maintenance.py`; `scripts/agent/services/db_maintenance_service.py` calls `checkpoint_wal`, `vacuum_db`, `purge_old_sessions`, `run_retention`, and `recover_corruption` and references neither sweep.
- The `vacuum_db` and `purge_old_sessions` rows (`:14`, `:15`) keep their Weekly framing because those functions have real invocation paths through the command layer (Plan Assumptions).
- The dbreview008 decision (WI-008-1, `plans/done/20261115-054021_dbreview008_artifact-retention-gaps.md:225`) keeps scheduling operator-side; this change rewords claims, not sweep behavior.

## Design decisions
- State the cadence as an operator-scheduled suggestion, not as a schedule the module runs, so the docstring stops asserting automation that no caller provides (REQ-002).
- Keep the two-column shape of the table with the label column padded to its current width, so the reworded rows stay aligned with the unchanged rows.

## Alternatives considered
- N/A: the wiring alternative is the Plan's rejected route (UNK-01 resolved as docs-only).

## Implementation
### Target file
`scripts/db/maintenance.py`

### Procedure
- Reword `:16` and `:17` from `Weekly                : purge_corrupt_archives(cfg, db_cfg)` and `Weekly                : purge_archive_artifacts()` to an operator-scheduled label (for example `Operator-scheduled    : ...`), so the table reads as a suggested operator cadence. Keep the function calls, their arguments, the comment on `:18`, and the order of the table unchanged.
- Do not change `:14` or `:15`; do not change any executable line.

### Method
- English prose, one claim per line; keep the module docstring header path `scripts/db/maintenance.py` (`:2`) as written.

### Details
- No test pins the cadence-table text: `rg` for cadence claims in `tests/` reports no hits at HEAD (the Plan recorded only unrelated tool tests at planning).
- Re-run the two host measurements recorded in the Plan (user crontab, systemd timers, cron directories, and the configured archive directory `config/agent.toml:24`) at implementation time before finalizing the wording, per the Plan's Risk mitigation.
- `tests/db/test_db_maintenance.py` is the Plan row's Related Tests reference, not a companion: it is not a row of the Plan's Implementation Target Files, so it is not modified by this procedure. The tests pin sweep behavior, not the docstring.

## Compatibility considerations
- N/A: docstring text only; no public contract, schema, or behavior change.

## Security considerations
- N/A: no security-relevant change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/db/test_db_maintenance.py -q` — green.
- `uv run python tools/check_docstrings.py` — Pass (docstring format after touching `scripts/`).
- `uv run python tools/check_module_size.py` — Pass (`scripts/db/maintenance.py` is 29581 B, under the 32768 B gate).
- `uv run python tools/run_validation_gates.py` — Pass; `diff-cover` is skipped for this Plan's own diff because the change has no executable changed lines (`rules/toolchain.md` section 7 coverage rule).

## Completion criteria
- The cadence table either matches a real invocation path or carries no weekly-execution claim for an uncalled function, the `vacuum_db` and `purge_old_sessions` rows are unchanged, and the companion tests stay green (AC-002).

## Out of Scope
- Wiring the sweeps into the maintenance job framework, any scheduler, or cron (rejected route, Plan UNK-01); sweep implementations, their six config keys, the `*_corrupt_*` exclusion rule, and the never-delete-the-newest protection; `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` (Plan rows 1 and 2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-071946 | 20261222-071946 | Files: scripts/db/maintenance.py (docstring lines :16/:17 label reworded to Operator-scheduled, table shape and alignment kept, :14/:15 untouched, no executable line changed). Host measurements re-run at implementation: user crontab has no entry, no matching systemd timers or cron directories, config/agent.toml:24 archive dir confirmed; caller inventory re-verified |
| 2 | Confirm `tests/db/test_db_maintenance.py` stays green (no new tests per Validation plan) | Completed | 20261222-071946 | 20261222-071946 | 135 passed; file unchanged |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-071946 | 20261222-071946 | check_docstrings Pass; check_module_size Pass; ruff Pass; awaiting end-of-batch full suite |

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
- **Requirement ID**: `REQ-002` (cadence table without an automation claim for uncalled functions)
- **Source issue**: `issues/20261221-055131_dbrev003_archive-cleanup-doc-contradiction.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135112_dbrev003_archive-cleanup-doc-contradiction.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-202023
- **Related target files**: `scripts/db/maintenance.py`, `tests/db/test_db_maintenance.py`
