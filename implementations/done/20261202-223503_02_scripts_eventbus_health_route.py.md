# Implementation Procedure: scripts/eventbus/health_route.py

## Goal
- Report the read-path bound as the `latest_available_seq` key of the `/health` `retention` snapshot, read inside the existing single `run_with_db_lock` acquisition (REQ-002, snapshot reporting). Companion test row 4 asserts the key in the populated snapshot.

## Scope
**Release unit**: read-path change and its generated reference outputs

## Assumptions
- Evidence taken from the Plan's recorded revision `f7f7fcce38266111dfb769029b691db3ca98057f`; `check_evidence_freshness.py` reports this file unchanged since that revision. The snapshot block was read again here to confirm the insertion point (`scripts/eventbus/health_route.py:284-291`).
- The key is additive: the documented empty-when-retention-disabled or read-failed behavior is unchanged, so `body["retention"] == {}` stays true in the failure tests (`tests/eventbus/test_eventbus_health.py:823`).
- `retention_enabled` is false in `config/eventbus.toml`, the production default, so the key is absent in a live check with retention off. That is documented behavior, not a defect (Plan Risk 3).
- The file is 13642 B, under the 24576 B `scripts/` module-size gate (`rules/tool-gates.md` row 21).
- `get_latest_available_seq` (new) is produced by procedure 01 (`scripts/eventbus/retention.py`); this document resolves it from that earlier sibling and adds no new symbol of its own.

## Design decisions
- The value is read in the same `run_with_db_lock` acquisition that already builds `retention_read`, so no second acquisition and no additional lock-contention path is introduced (`query_duration_high` and `lock_wait_high` continue to measure the one acquisition).
- The key is placed adjacent to `earliest_available_seq` in the built dictionary, matching the order of the pinned key list in `docs/24_eventbus/eventbus_10_health_endpoint.md` (row 6).

## Alternatives considered
- A second `run_with_db_lock` acquisition for the upper bound: rejected, it adds contention and can report two different snapshots for one request, contradicting the request-local consistency rule in `docs/24_eventbus/eventbus_11_replay_endpoint.md`.
- Adding the value to the HTTP 410 body: rejected, that body is pinned as exactly three keys (Plan Design decision, UNK-04).

## Implementation
### Target file
`scripts/eventbus/health_route.py`

### Procedure
- Extend the `run_with_db_lock` lambda at `scripts/eventbus/health_route.py:271-275` so the single acquisition also reads the upper bound, and add the `latest_available_seq` key to `retention_info` at `scripts/eventbus/health_route.py:284-291`.

### Method
- Keep the acquisition shape as one lambda that returns the values the block already consumes; add the getter call inside the same lambda, so the read stays inside the lock and the `sqlite3.Error` handling path is unchanged.
- Add `get_latest_available_seq` (new) to the existing `from eventbus.retention import ...` line at `scripts/eventbus/health_route.py:17`, in ruff isort order (`count_blocked_events`, `get_latest_available_seq`, `get_retention_state`).

### Details
- The key is only added when `retention_read is not None`, so the disabled and read-failure paths continue to report the empty snapshot; no key is added with a null value.
- `radon cc` for `health_check` stays E (39): one dictionary entry adds no branch, so no new complexity baseline is needed.
- The import edge `eventbus.health_route` → `eventbus.retention` already exists, so `PYTHONPATH=scripts uv run lint-imports` keeps 9 contracts unchanged.

### Companion test files
N/A: the test file named in this row's Related Tests is its own Plan row (row 4), so it is not a companion
here, and it is also named by row 6, which makes it ineligible as a companion. Procedure 04 covers it.

## Compatibility considerations
- Consumers that read the snapshot key by key are unaffected. No test pins the populated key count, so no existing assertion is weakened (Plan Risk 1).
- `docs/24_eventbus/eventbus_10_health_endpoint.md` names this module as the owner of the `retention` snapshot schema; the pinned key list there is the contract text row 6 updates, and it must name the same key this change adds.
- `docs/00_governance/governance_04_documentation-checks.md` §Accepted Limits applies to the config-key and identifier matching used by `tools/check_docs_consistency.py --domain eventbus`.

## Security considerations
- Read-only aggregate read added to an existing monitoring path; no new input handling, no privilege change, no credential or path handling. `uv run bandit -c pyproject.toml` reports no finding in this file today.

## Rollback considerations
- Single-commit additive change: revert the commit. Removing the key restores the six-key snapshot the documentation pins, so the documentation row 6 and the generated blocks must be reverted together to keep `generate_reference_table.py --check` consistent.

## Validation plan
- `uv run pytest tests/eventbus/test_eventbus_health.py -q` — the populated snapshot reports the new key and the disabled/read-failure cases still report an empty snapshot (AC-002).
- `rules/toolchain.md` sections 1-9 in order, with the CI mypy invocation `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run bandit -q -r scripts/ -c pyproject.toml`, `uv run vulture scripts/eventbus/ --min-confidence 80`, and the diff-scoped coverage gate `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (current coverage 98% for this file).
- `uv run python tools/check_module_size.py` and `uv run python tools/check_docs_consistency.py --domain eventbus` after rows 1 and 6 are done, so the pinned key list and the implementation agree (AC-005).

## Completion criteria
- `/health` reports `latest_available_seq` in the `retention` snapshot when retention state is readable, and reports no key for a disabled retention task or a failed read (AC-002).
- The new key is executed by the new test, so the diff-scoped coverage for this file stays at or above 90%.

## Out of Scope
- Changing any other snapshot key, the signal thresholds, or the readiness semantics (`docs/24_eventbus/eventbus_07_configuration-and-operations.md` owns the retention threshold keys; no config key is added or changed).
- Reporting the value in the HTTP 410 body (UNK-04), and the `AAL-042` model items recorded as Plan Unknowns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the upper-bound read to the existing lock acquisition and the snapshot key | Completed | 20261203-003200 | 20261203-003400 | Plan Phase 1; REQ-002; runs after procedure 01; Files: scripts/eventbus/health_route.py; one key added to the existing single run_with_db_lock acquisition and latest_available_seq added to retention_info next to the floor; import extended in isort order |
| 2 | Add the populated-snapshot assertion in the companion `tests/eventbus/test_eventbus_health.py` | Completed | 20261203-003400 | 20261203-003600 | Plan Phase 2; REQ-003; companion row 4; Executed through procedure 04 in the same batch; the populated-snapshot assertion passes |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-003400 | 20261203-003755 | includes the test-taxonomy gate and the 90% diff-cover gate; end-of-batch run: full suite 2383 passed, diff-cover 100%; radon cc stays E (39); lint-imports keeps 9 contracts |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261203-003600 | 20261203-003755 | the pinned key list is row 6; run with rows 8-9 after rows 1-2; the pinned key list names the same key; procedure 06 updated it in the same batch |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker. No blocking Unknown in the Plan | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no standalone Unknown or Risk issue file is filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (report the bound through the `/health` retention snapshot)
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-215952_amem004_eventbus-retention-registry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-223503
- **Related target files**: `scripts/eventbus/health_route.py`, `tests/eventbus/test_eventbus_health.py`
