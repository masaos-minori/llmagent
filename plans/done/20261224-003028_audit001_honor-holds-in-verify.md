## Goal
- Single-stream verify reports a held gap as `protected_gap`, the same as full verify.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply before audit004, which edits `retention.py`.

## Background
- `AuditWriterServer._execute` calls `verify_stream` without `covered`; only `verify_all` computes hold coverage.
- `covered_by_hold` in `integrity.py` and `_covered_by_hold` in `retention.py` have the same body.

## Problem
The reason label differs between full and single-stream verify.

## Reason for Change
It is an audit reporting defect found during review.

## Implementation Intent
Let `verify_stream` read hold scopes itself and keep one hold-coverage function in `retention.py`.

## Requirements
- `REQ-001`: `verify_stream` determines hold coverage itself and has no `covered` parameter.
- `REQ-002`: One hold-coverage function exists, shared by purge and verification.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/retention.py` | Modify: replace `_covered_by_hold` with a public `scope_covers(scopes, stream_id)` and use it in `run_purge`. | `integrity` already imports `retention`, so the shared function lives here without a cycle. | REQ-002; AC-2 | `_covered_by_hold`, `covered_by_hold` parameter of `protected_row` (checked in Step 2) | `tests/audit_store/test_retention.py` | Verified |
| `scripts/audit_store/integrity.py` | Modify: delete `covered_by_hold` and the `covered` parameter, and have `verify_stream` and `verify_recent` call `retention.scope_covers` on the hold rows. | `_execute` calls `verify_stream` without `covered`. | REQ-001, REQ-002; AC-1, AC-2 | `rg 'verify_stream' scripts tests` (checked in Step 2) | `tests/audit_store/test_integrity.py` | Verified |
| `tests/audit_store/test_integrity.py` | Modify: add a held-stream gap case that goes through `verify_stream`. | No test exercises hold labelling on the single-stream path. | REQ-001; AC-1 | `mod.verify_stream` helper in the test (checked in Step 2) | `tests/audit_store/test_integrity.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/writer_server.py` | The caller of `verify_stream` | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A held stream with a gap reports `protected_gap` from both `verify_stream` and `verify_all`.
- `AC-2` (`REQ-002`): `rg 'def .*covered_by_hold' scripts/audit_store` returns no duplicate definition.

## Tests
- Held-stream case through `verify_stream`; existing `test_integrity.py` and `test_retention.py`.

## Documentation Impact
N/A: no document states the single-stream label.

## Assumptions
- ADR-018 invariants are unaffected because nothing writes.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/retention.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/audit_store/integrity.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/audit_store/test_integrity.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`verify_stream` runs the fixed `_SELECT_HOLD_SCOPES` statement and passes the result to `retention.scope_covers`; `verify_all` no longer computes coverage itself. Gap detection is unchanged.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001, REQ-002; `scripts/audit_store/retention.py`, `scripts/audit_store/integrity.py`, `tests/audit_store/test_integrity.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/audit_store/test_integrity.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: The hold table is read once per stream in `verify_all` → **Mitigation**: The table holds few rows and the statement is fixed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-022117 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004245_01_scripts_audit_store_retention.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004245_02_scripts_audit_store_integrity.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235643_audit001_honor-holds-in-verify.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003028
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/audit_store/retention.py`, `scripts/audit_store/integrity.py`, `tests/audit_store/test_integrity.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes | `scripts/audit_store/retention.py` | 1 | AC-2 | `tests/audit_store/test_retention.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/integrity.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_integrity.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/integrity.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_integrity.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_integrity.py` | 1 | AC-1 | `tests/audit_store/test_integrity.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004245 -->
