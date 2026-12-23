## Goal
- `check_rag_consistency` receives the two large collector results as frozen dataclasses with default values, with an unchanged report.

## Priority
Low

## Scope
- **In-Scope**: Result dataclasses for `_collect_basic_counts` and `_collect_affected_identifiers`, their use in `check_rag_consistency`, and a characterization test.
- **Out-of-Scope**: Probe SQL, severity rules, `RagConsistencyReport` fields, `_collect_document_checks` (three values), and `session_consistency`.
- **Dependencies**: Runs after the dbref007 Plan.
  - **Depends on**: plans/20261223-022912_dbref007_canonical-ddl-selection.md | phase all | both edit `scripts/db/rag_consistency_queries.py`

## Background
`_collect_basic_counts` returns six integers and `_collect_affected_identifiers` eight identifier tuples; each has one caller and no test imports them.

## Problem
`check_rag_consistency` pre-initializes eight variables with `(None,) * 8` and unpacks positionally; neighbors share a type, so a swapped order would type-check.

## Reason for Change
The function is long and every new counter adds to three parallel lists.

## Implementation Intent
Return frozen dataclasses with default values and copy their fields into the report.

## Requirements
- `REQ-001`: A characterization test pins the counts and affected identifiers of a database with several anomalies before the change.
- `REQ-002`: `_collect_basic_counts` returns `BasicCounts` and `_collect_affected_identifiers` returns `AffectedIdentifiers`, both frozen with zero or `None` defaults, and `check_rag_consistency` copies fields by name.
- `REQ-003`: Report fields, finding order, separate exception guards and unverified-on-error behavior are unchanged; both modules stay under the size limit.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/db/test_rag_consistency.py` | Modify: add a characterization test asserting every basic count and affected-identifier field for a database with several distinct anomalies. | No single case pins all fields copied from the two collectors. | REQ-001 / AC-1 | Assertions on `affected_*` cover only some fields; `TestCollectionFailureDiagnostics` covers the guards (checked in Step 3) | itself | Verified |
| `scripts/db/rag_consistency_queries.py` | Modify: define `BasicCounts` and `AffectedIdentifiers` and return them from the two collectors. | Positional results. | REQ-002 / AC-2, AC-3 | `def _collect_basic_counts` returns six ints; `def _collect_affected_identifiers` returns an eight-element tuple (checked in Step 2) | `tests/db/test_rag_consistency.py` | Verified |
| `scripts/db/rag_consistency.py` | Modify: initialize the two results with their defaults, assign inside the existing `try` blocks and copy fields by name into the report. | Removes positional unpacking. | REQ-002, REQ-003 / AC-2, AC-3 | `(None,) * 8` pre-initialization and both unpackings in `check_rag_consistency` (checked in Step 2) | `tests/db/test_rag_consistency.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/models.py` | `RagConsistencyReport` field names that the results feed. | REQ-003 |
| `scripts/db/session_consistency.py` | Has its own same-named `_collect_basic_counts`, not affected. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): The new test passes before and after the change.
- `AC-2` (REQ-002): `rg -n 'None,\) \* 8' scripts/db/rag_consistency.py` returns nothing, and no unpacking of more than three values remains in `check_rag_consistency`.
- `AC-3` (REQ-003): `uv run pytest tests/db` passes with no existing assertion changed.

## Tests
- `REQ-001`: one new case asserting `chunks`, `fts`, `vec`, `orphan_vec_count`, `fts_gap`, `fts_orphan_count` and the eight `affected_*` fields.
- `REQ-003`: existing `TestCollectionFailureDiagnostics` and probe-error cases.

## Documentation Impact
N/A: no documentation change is expected

## Assumptions
- The dataclasses live in `rag_consistency_queries.py`, next to the collectors that build them.
- `url_level_mismatches` stays a separate argument; `AffectedIdentifiers.affected_url_mismatches` keeps the current first-five rule.
- Overlap judgment: the dbref007 Plan also targets `rag_consistency_queries.py`; sequencing dependency, it changes only the DDL selection.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/db/test_rag_consistency.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/db/rag_consistency_queries.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/db/rag_consistency.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A: private functions of one module family, three files, no public interface change. Scan: the two collectors have one caller each (`rg`, checked in Step 2). Field names equal the `RagConsistencyReport` affected-field names, so the copy is by name. Size: 24488 B and 13909 B against 32768 B.

## Implementation steps
1. **Phase 1: Pin the behavior**
   - [ ] Add the test to `tests/db/test_rag_consistency.py` and run it on the unchanged code (REQ-001).
2. **Phase 2: Introduce the result types**
   - [ ] Change `scripts/db/rag_consistency_queries.py` (REQ-002).
   - [ ] Change `scripts/db/rag_consistency.py` (REQ-002, REQ-003).
3. **Phase 3: Verification**
   - [ ] Run the Validation plan for `scripts/db/rag_consistency.py` (REQ-003).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/rag_consistency.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: result-types | **Phases**: 2 | **Reason**: the collectors and their caller change together

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/rag_consistency.py` | Static | AC-2 `rg` | No match | 1 match (the line to remove) |
| `tests/db` | Unit | `uv run pytest tests/db -q` | Pass | 769 passed (`tests/db` with the two capacity test modules) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A field is copied to the wrong report attribute. → **Mitigation**: Characterization test with distinct values, and copy by identical names.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add characterization test | Completed | — | 20261223-165538 |  |
| 2 | Add dataclasses and use them | Completed | — | 20261223-165538 |  |
| 3 | Run the checks | Completed | — | 20261223-165538 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-163954_01_tests_db_test_rag_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-163954_02_scripts_db_rag_consistency_queries.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163954_03_scripts_db_rag_consistency.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004412_dbref013_rag-consistency-result-types.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-022957
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/db/test_rag_consistency.py`, `scripts/db/rag_consistency_queries.py`, `scripts/db/rag_consistency.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Constraints | `tests/db/test_rag_consistency.py` | 1 | AC-1 | `tests/db/test_rag_consistency.py` | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes | `scripts/db/rag_consistency_queries.py` | 2 | AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes | `scripts/db/rag_consistency.py` | 2, 3 | AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints | `scripts/db/rag_consistency.py` | 2, 3 | AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-163954 -->
