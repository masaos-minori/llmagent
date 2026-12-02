# Implementation Procedure: scripts/eventbus/retention.py

## Goal
- Add `get_latest_available_seq` (new) as the read-path counterpart of `get_earliest_available_seq`, so the documented upper bound of the retained history is produced by code (REQ-001, read-path bound getter). Companion test row 3 adds the bounds tests.

## Scope
**Release unit**: read-path change and its generated reference outputs

## Assumptions
- Evidence re-verified 2026-12-02 against the Plan's recorded revision `f7f7fcce38266111dfb769029b691db3ca98057f`. `check_evidence_freshness.py` reports only the source Issue as changed, so the target-file claims were taken as verified; the corrected Plan lines (row 1 gate wording, row 7 symbol citation at line 70, row 12 `tools/` gate) were re-checked against current source.
- `latest_available_seq` (new) is a read-path value, not persisted state, so `scripts/eventbus/schema.sql` keeps its five `retention_state` columns, the schema fingerprint does not move, and no archive-and-recreate is triggered (Plan Assumptions; `rules/persisted-schema-change.md`).
- `grep` confirms no `latest_available_seq` (new) match under `scripts/`; the claim is a tree-wide search, so it was verified in full rather than by the unchanged-since skip.
- The module is 11361 B, under the 24576 B `scripts/` module-size gate (`rules/tool-gates.md` row 21), so no split is required.

## Design decisions
- The getter lives in `scripts/eventbus/retention.py`, the module that already owns the retention read path (`get_earliest_available_seq` at `scripts/eventbus/retention.py:129`), so the layer responsibility and the import graph do not change.
- The value is computed from `events` with `MAX(seq)` on the read path; no new state, no new table, no write.

## Alternatives considered
- Persist the upper bound as a sixth `retention_state` column: rejected, it is derivable from `events` and would be a persisted-schema change with the exact-fingerprint archive-and-recreate consequence on the production `eventbus.sqlite`.

## Implementation
### Target file
`scripts/eventbus/retention.py`

### Procedure
- Add `get_latest_available_seq(conn) -> int` (new) next to `get_earliest_available_seq`, reading `MAX(seq)` over the rows still present in `events`.

### Method
- Follow the existing read-path getter style in the same module: one `conn.execute` with no parameters, one `fetchone`, and an explicit `int()` conversion of the aggregate so the return type is `int` (mypy reports `MAX(seq)` as `int | None`, so the empty-store case must be handled explicitly rather than by returning the row value directly).
- Read-only query, no transaction, no write, no call to `run_with_db_lock` from inside the module: the caller owns the lock acquisition.

### Details
- Empty-store return value: `0`, matching the documented no-purge state used by `get_earliest_available_seq` (`scripts/eventbus/retention.py:135`), so an empty store and a never-purged store report the same value.
- Module docstring: Step 3a correction (2026-12-03): the module docstring has no bullet that states the retained-history bounds; its four bullets cover participants, eligibility, the purge unit, and the task. Add a new bounds bullet stating both bounds, in the same one-clause style, and keep the existing `ADR-006` marker in place (row 1 of the Plan does not change the invariant mapping; `tools/check_adr_reference.py` requires the `# ADR-NNN` comment only when the ADR matrix cites the file directly, and ADR-006's row cites tests, not this file).
- English docstring, line length at most 88 characters (`rules/coding.md`).

### Companion test files
N/A: the test file named in this row's Related Tests is its own Plan row (row 3), so it is not a companion
here; procedure 03 covers it. Its bounds tests are what execute this getter for the 90% diff-scoped coverage
gate.

## Compatibility considerations
- New public symbol: `tests/tools/test_generate_reference_table.py` and the guarded block in `docs/24_eventbus/eventbus_08_reference_api.md` list `scripts/eventbus/retention.py` symbols, so rows 8 and 9 must be regenerated after this change; `uv run python tools/generate_reference_table.py --check --type eventbus` fails until they are (release unit reason).
- `tests/eventbus/test_eventbus_replay_floor.py` seeds `retention_state` directly and asserts the floor only, so it is not affected.
- `tools/check_db_separation.py`'s table inventory is unchanged because no table is added.

## Security considerations
- Read-only aggregate query over one table; no new input, no dynamic SQL, no credential or path handling. `uv run bandit -c pyproject.toml` reports no finding in this file today.

## Rollback considerations
- Single-commit additive change: revert the commit. No persisted state, so no data migration or database rewrite is involved in the rollback.

## Validation plan
- `uv run pytest tests/eventbus/test_eventbus_retention.py -q` — bounds tests pass and the reported value is `MAX(seq)` (AC-001).
- `rules/toolchain.md` sections 1-9 in order: ruff format/check, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (the getter's `MAX(seq)` result must be typed without a suppression; `warn_unused_ignores` is on), `PYTHONPATH=scripts uv run lint-imports` (9 contracts kept), ast-grep patterns, bandit, targeted pytest plus `uv run python tools/check_test_taxonomy.py`, diff-scoped coverage with `--fail-under=90`, pre-commit, diff review.
- `uv run python tools/check_module_size.py` after the change: the file stays under 24576 B.
- `uv run vulture scripts/eventbus/ --min-confidence 80`: the new public function is reached through `scripts/eventbus/health_route.py` (row 2), so it must not report the new symbol as unused.

## Completion criteria
- `get_latest_available_seq` (new) returns the highest `seq` still in `events` in an automated test, including the empty-store case, and the value moves only when a purge removes the highest retained Event.
- The diff-scoped coverage for this file is at or above the 90% threshold, which requires the new function to be executed by the new tests.

## Out of Scope
- Exposing the value through any response body: the HTTP 410 body is pinned as exactly three keys by `docs/24_eventbus/eventbus_11_replay_endpoint.md` (Plan row 7, REQ-005; the exposure point is row 2's `/health` snapshot).
- Any DDL change, schema-fingerprint move, archive-and-recreate, or the registry-model items recorded as Plan Unknowns (UNK-02, UNK-03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `get_latest_available_seq` (new) as the read-path `MAX(seq)` getter | Completed | 20261203-001000 | 20261203-002200 | Plan Phase 1; REQ-001; Files: scripts/eventbus/retention.py; getter added after get_earliest_available_seq plus the new bounds docstring bullet (Step 3a correction) |
| 2 | Add the bounds tests in the companion `tests/eventbus/test_eventbus_retention.py` | Completed | 20261203-002300 | 20261203-003100 | Plan Phase 2; REQ-003; companion row 3; Executed through procedure 03 in the same batch; the bounds tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-002300 | 20261203-003755 | includes the test-taxonomy gate and the 90% diff-cover gate; end-of-batch run: full suite 2383 passed (16 skipped, missing optional deps), diff-cover 100%; ruff, mypy, lint-imports, bandit, module-size, taxonomy gates pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261203-002200 | 20261203-002200 | module docstring only; the pins and generated blocks are rows 6-9, run after rows 1-2; bounds bullet added in the same change; the pins are procedures 06/08/09 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker. No blocking Unknown in the Plan; the owner decisions are out of scope for this row | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no standalone Unknown or Risk issue file is filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (read-path bound getter)
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-215952_amem004_eventbus-retention-registry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-223503
- **Related target files**: `scripts/eventbus/retention.py`, `tests/eventbus/test_eventbus_retention.py`
