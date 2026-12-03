## Goal

Create the contract test module for the retention engine: eligibility, protection precedence, recurrence extension, relation protection, fail-closed types, batch bounds, and post-run consistency (REQ-003 to REQ-010, REQ-015; AC-02, AC-03, AC-04, AC-05, AC-10).

## Scope
**Release unit**: evidence and governance

## Assumptions

- The module is new, and `tests/db` is outside the classified areas (`tests/agent`, `tests/shared`), so it is checked only because it carries a marker; the marker must be registered in `pyproject.toml`, which `contract` already is (`pyproject.toml:149-155`).
- `pytestmark = pytest.mark.contract` requires a requirement citation in the module source; the citation form used here is the Accepted ADR path `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (`tools/check_test_taxonomy.py:28-34`).
- The schema fixture follows `tests/db/test_session_consistency.py`: a real in-memory `sqlite3.Connection`, a `_FakeSQLiteHelper` wrapper, and the schema derived from `build_session_schema_sql` with `vec0` replaced by plain stand-ins, with the shared fingerprint gate that raises on DDL drift.

## Design decisions

- One test class per concern group, matching the existing `tests/db` structure, so each requirement has a named place in the module rather than one long test.
- Post-run consistency is asserted through the existing oracle `scripts/db/session_consistency.py:102-170` and `is_consistent()` (`scripts/db/session_consistency.py:362`), not by a new count helper, so the FTS, Vector, and relation orphan checks are the same ones the product uses.

## Alternatives considered

- Asserting deletion counts only: rejected, the plan's acceptance criteria are about which rows survive protection, so the tests must assert the surviving set, not only the deleted count.

## Implementation
### Target file
`tests/db/test_episodic_retention.py` (new)

### Procedure
- Module docstring naming the module, the contracts under test with their requirement numbers, and the ADR path citation.
- `pytestmark = pytest.mark.contract`, the in-memory helper and fixture schema, then one class per concern group.
- Cases: eligibility per event type period; state precedence; importance protection at and above the threshold; relation protection through `EXISTS`; fail-closed on a type absent from the mapping; batch bound and per-cycle bound; interrupted run reports no verification; post-run consistency with no orphan rows.

### Method

- Fixtures carry the schema and helper; each case inserts rows through the fixture schema and asserts the surviving ids, so protection decisions are visible as row sets rather than as counters.
- Bound cases assert that a run stops at the bound and reports the count, and that it does not continue past it.

### Details

- The citation must appear in the module source text, not only in the docstring wording, since the checker reads the module text (`tools/check_test_taxonomy.py:30-34`).
- `tests/db/test_db_public_api.py:38-63` is the generic `__all__` check that pairs with Plan row 8; it is not extended here, because the engine's exported names are asserted there.
- Test files in `tests/` are not subject to the module-size gate (`rules/tool-gates.md:21` applies to `scripts/**` and `tools/**`).
- Adversarial verification finding (2026-12-03): `diff-cover --fail-under=90` passes at exactly 90% for this change set. The uncovered executable lines in the engine are the per-cycle bound branch (`scripts/db/episodic_retention.py:186-187`, `remaining <= 0`), so the branch that reports a bounded run is asserted only through the batch cases, not through a case that reaches the bound. The service's interrupted and failure branches (`scripts/agent/services/db_maintenance_service.py:189-190, 193-196, 202-205, 208`) and the `importance_threshold > 1.0` validator raise (`scripts/agent/services/config_validators.py:330`) are also uncovered, and no test module exists for `DbMaintenanceService`. Maintainer decision (2026-12-03): the gate is satisfied at 90% and no additional cases are added in this plan; the gaps are reported, not closed.

## Compatibility considerations

- The new module is additive; no existing `tests/db` module changes.

## Security considerations

N/A: test assertions only; the engine runs against an in-memory connection, never the deployed database.

## Rollback considerations

N/A: remove the new file.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Engine contract tests | `uv run pytest tests/db/test_episodic_retention.py` | Pass |
| Taxonomy classification | `uv run python tools/check_test_taxonomy.py` | Pass as `contract` with the ADR citation |
| Toolchain gates | ruff, mypy, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |
| ADR invariant resolution | `uv run python tools/check_adr_invariant_matrix.py`, `uv run python .github/run_cited_adr_tests.py` | INV-21 resolves to this module after Plan row 1 updates the coverage statement |

## Completion criteria

Every listed concern has a passing case, the module is classified `contract` with the ADR citation, and the post-run consistency assertions report no FTS, Vector, or relation orphan.

## Out of Scope

- The engine itself (Plan row 7) and its public export (Plan row 8).
- Legal hold and backup state as eligibility inputs (REQ-015 is asserted only as a documentation claim here).
- The ADR coverage statement and the governance entries, which are Plan rows 1 and 28.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tests/db/test_episodic_retention.py` (new) with the fixture schema and the concern-group classes | Completed | — | 20261203-132803 | Plan Phase 4; runs after the engine (Plan row 7) Step 1 executed. New file tests/db/test_episodic_retention.py, created in procedure 07 cycle as the same change set and verified against this spec. The module docstring names the module, the requirement numbers, and the ADR path, pytestmark is contract, the fixture is a real in-memory connection behind the helper wrapper with the schema derived from build_session_schema_sql and plain stand-ins for the vec0 virtual tables, and there is one class per concern group: eligibility by event type period, protection precedence, relation protection, fail-closed unmapped types, batch and per-cycle bounds, post-run consistency. Protection decisions are asserted as the surviving row set. The post-run assertions use the existing oracle check_session_consistency and is_consistent rather than a new count helper. |
| 2 | Run the module test and the taxonomy checker | Completed | — | 20261203-132803 | Citation must be in the module text Step 2 executed: uv run pytest tests/db/test_episodic_retention.py = 24 passed, check_test_taxonomy.py reports no findings with the module classified contract through the ADR path citation in the module text, ruff format and check pass, mypy primary scope Success (682 files), lint-imports 9 kept 0 broken. Failure log: the first module called the schema fallback before its definition and asserted the report fields by the short names fts_orphan_count, vec_orphan_count, and relation_orphan_count, which are not the dataclass field names, corrected to canonical_fts_orphan_count, canonical_vec_orphan_count, and canonical_relation_orphan_count. A relation case also first assumed the referring row could be deleted while its relation protects both participants, which the predicate does not allow. |
| 3 | Confirm INV-21 resolves to this module | Completed | 20261203-144755 | 20261203-144755 | Re-run 2026-12-03 after Plan rows 1, 26, and 27 landed in the same change set. check_adr_invariant_matrix reports no issues and run_cited_adr_tests passes all 129 cited tests, so INV-21 now resolves to this module through the index row. The citation-count pin in tests/test_run_cited_adr_tests.py was raised from 125 to 129, which the module asserts, and the 11 tests in that module pass. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` to `REQ-010`, `REQ-015` (the engine's contract tests)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `tests/db/test_episodic_retention.py` (new)
