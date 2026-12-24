## Goal
- Remove `ETagManager.resolve_incoming()`, which production never calls, without changing the freshness decision.

## Priority
Low

## Scope
- **In-Scope**: The method, the private helper only it uses, their tests, and their description.
- **Out-of-Scope**: The freshness decision, the single-read design, and persisted values.
- **Dependencies**: N/A: none

## Background
The commit path stopped calling the method because the call ran after the stored row was deleted and had no effect.

## Problem
The method has no production caller, yet tests and a document describe it, the latter as keeping stored validators.

## Reason for Change
Tested and documented code that production never runs suggests a freshness rule that does not exist.

## Implementation Intent
Delete the method and keep the staleness guard used by the commit path and the pre-check.

## Requirements
- `REQ-001`: `ETagManager` no longer has `resolve_incoming()` or `_incoming_decision()`, and no docstring names them.
- `REQ-002`: `is_stale_incoming()` keeps its behavior, and tests keep covering invalid timestamps, the absence of writes, and read counts.
- `REQ-003`: The supporting-components document describes only the remaining behavior.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | Modify `ETagManager`: delete the two methods and update the class and `is_stale_incoming` docstrings. | Dead code. | REQ-001 / AC-1, AC-3 | `scripts/rag/ingestion/etag_manager.py` line 65 `def resolve_incoming`, line 134 `def _incoming_decision`; `rg` finds no production caller (checked in Step 3) | `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `tests/rag/ingestion/test_ingester_etag_guard.py` | Modify the guard tests: remove return-value tests and retarget what only they cover. | They call the removed method. | REQ-002 / AC-2 | `tests/rag/ingestion/test_ingester_etag_guard.py` line 153 `test_stale_incoming_keeps_stored_values`, line 243 `resolve_incoming(*args)` (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify the read-count tests to use `is_stale_incoming` and delete the deleted-row test. | They call the removed method. | REQ-002 / AC-2 | `tests/rag/ingestion/test_ingestion_freshness.py` line 771 `test_resolve_incoming_cannot_see_a_deleted_stored_row`, line 1102 `TestFreshnessReadCounts` (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify the `ETagManager` paragraph and the both-validators-absent bullet. | They describe the removed method. | REQ-003 / AC-1 | `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` lines 31 and 53, `resolve_incoming()` (checked in Step 3) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | The production caller of `is_stale_incoming()`. | REQ-002 |
| `scripts/rag/ingestion/document_manager.py` | Uses `read_stored_freshness` and `StoredFreshness`, which stay. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-003`): `rg -n "resolve_incoming|_incoming_decision" scripts tests docs` returns no match.
- `AC-2` (`REQ-002`): `uv run pytest tests/rag/ingestion` passes, with invalid-timestamp, no-write, and read-count cases on `is_stale_incoming()`.
- `AC-3` (`REQ-001`): `uv run mypy --no-namespace-packages`, `uv run ruff check scripts/ tests/`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
Remove the tests that only assert return values of the removed method. Keep the existing `is_stale_incoming()` error cases and drop duplicates. Retarget the stale, fresh, missing-row, and malformed-input read counts; with both validators absent, assert zero reads (REQ-002).

## Documentation Impact
`docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`: the freshness paragraph and edge-case bullet (REQ-003).

## Assumptions
- No caller outside this repository imports the method.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | Modify | Low | 4 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester_etag_guard.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: more than three files and a removed public method. Consumer scan (`uv run python tools/scan_change_consumers.py --seed resolve_incoming`) lists only the four target files. `rag_02_05` mentions the shared reader, not the method: not affected. `read_stored_freshness`, `StoredFreshness`, `_parse_incoming`, and `_is_stale_update` stay. Module size shrinks. No schema, service, or port is involved, so the persisted-schema and process checks do not apply. Import contracts are unchanged.

## Implementation steps
1. **Phase 1: Remove the methods and update tests**
   - [ ] Delete the two methods and update the docstrings (REQ-001; `scripts/rag/ingestion/etag_manager.py`).
   - [ ] Remove and retarget tests (REQ-002; `tests/rag/ingestion/test_ingester_etag_guard.py`).
   - [ ] Retarget the read-count tests and delete the deleted-row test (REQ-002; `tests/rag/ingestion/test_ingestion_freshness.py`).
2. **Phase 2: Update the document**
   - [ ] Rewrite the two passages (REQ-003; `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`).
3. **Phase 3: Verify and hand off deployment**
   - [ ] Run the commands of the Validation plan (REQ-001, REQ-002, REQ-003; `scripts/rag/ingestion/etag_manager.py`, `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (REQ-001; `scripts/rag/ingestion/etag_manager.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed sources and documents | Static | `rg -n "resolve_incoming|_incoming_decision" scripts tests docs` | No match | Matches in the four targets (fails before the change) |
| `tests/rag/ingestion` | Unit | `uv run pytest tests/rag/ingestion -n logical` | Pass | 676 passed |
| type check | Static | `uv run mypy --no-namespace-packages` | Pass | No issues in 686 source files |
| lint | Static | `uv run ruff check scripts/ tests/` | Pass | All checks passed |
| changed lines | Coverage | `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | At least 90% | No lines in the diff at plan time |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | No gates selected on a clean tree |

## Risks
- **Risk**: Removing tests loses coverage of the guard → **Mitigation**: Keep or retarget every case that exercises shared code.
- **Risk**: A caller reaches the method by a dynamic name → **Mitigation**: Repeat the search before deleting; the consumer scan is text only.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Remove the methods and update tests | Completed | — | 20261224-163711 |  |
| 2 | Update the document | Completed | — | 20261224-163711 |  |
| 3 | Verify and hand off deployment | Completed | — | 20261224-171401 | Validation passed; CI run 51540528695 on 7355dcf73 passed; deployment handed off to the user, not performed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|---|---|---|---|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---|---|---|---|---|---|
| implementations/20261224-160758_01_scripts_rag_ingestion_etag_manager.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261224-160758_04_docs_21_rag_rag_02_06_ingestion_pipeline-supporting-components.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-154127_etag001_remove-unused-resolve-incoming.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-155327
- **Evidence revision**: ef8ec08b39cfd9cc49a6fab06043f2f641c70fff
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`, `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem | `scripts/rag/ingestion/etag_manager.py` | 1, 3 | AC-1, AC-3 | `tests/rag/ingestion/test_ingester_etag_guard.py`, `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `tests/rag/ingestion/test_ingester_etag_guard.py` | 1, 3 | AC-2 | `tests/rag/ingestion/test_ingester_etag_guard.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `tests/rag/ingestion/test_ingestion_freshness.py` | 1, 3 | AC-2 | `tests/rag/ingestion/test_ingestion_freshness.py` | Confirmed by repository evidence |
| REQ-003 | Documentation Impact | `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | 2, 3 | AC-1 | `rg` search of AC-1 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-160758 -->
