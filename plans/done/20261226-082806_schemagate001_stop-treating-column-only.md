## Goal
- Refuse extra indexes, triggers, and `<table>_*` tables next to column-only canonical tables.

## Priority
Medium

## Scope
- **In-Scope**: virtual-entry classification and its tests.
- **Out-of-Scope**: DDL normalization; recreating stale databases.
- **Dependencies**: N/A: none

## Background
Found while verifying fptuple001.

## Problem
`schema_fingerprint._is_name_only` reads indexes, constraints, foreign keys, and triggers, not columns. A real table with none of those is classified as a virtual marker, so an extra index or trigger on it is accepted and live tables named `<table>_*` are dropped from the comparison as shadow tables. Column drift is still refused. Affected: `sessions` (session DB) and `store_meta`, `call_attempt_history` (dedup store). Reproduce: canonical `CREATE TABLE t(a TEXT);` accepts a live extra `t_extra` table and a trigger on `t`.

## Reason for Change
The gate is documented as refusing any deviation.

## Implementation Intent
Classify an entry as virtual only when it carries a definition string; entries and audit stamp bytes stay unchanged.

## Requirements
- `REQ-001`: an extra index, trigger, or `<table>_*` table next to a column-only canonical table is refused.
- `REQ-002`: no existing database accepted before is refused.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/schema_fingerprint.py` | Modify `_is_name_only`. | Empty slots are read as virtual. | REQ-001, REQ-002 | `_is_name_only` ignores columns | `tests/shared/test_schema_fingerprint.py` | Verified |
| `tests/shared/test_schema_fingerprint.py` | Add refusal tests. | The cases are untested. | REQ-001 | three cases accepted before the change | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_dedup_schema.py` | Holds the column-only `store_meta`. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the three extra objects are refused.
- `AC-2` (`REQ-002`): pass/refuse results on copies of `/opt/llm/db` are unchanged.

## Tests
Parametrized refusal test for index, trigger, and extra table (`REQ-001`); read-only check of database copies (`REQ-002`).

## Documentation Impact
N/A: the documented behaviour already says any deviation is refused.

## Assumptions
- The databases under `/opt/llm/db` are the existing databases that matter; no audit store database was found under `/opt/llm`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/schema_fingerprint.py` | Modify | Medium (all schema gates) | N/A | N/A | copied by deploy.sh; restart services |

## Design
Owner decision (2026-12-26): "ship it, since it adds no new refusals". Five existing databases are already refused by the current gate; the stricter gate changes no result.

`rules/persisted-schema-change.md`: items 1 and 3-7 do not apply (no DDL or data change); item 2 does not apply (canonical shape unchanged; only the comparison is stricter).

## Implementation steps
1. **Phase 1: Tests**
   - [x] Add failing refusal tests (REQ-001; `tests/shared/test_schema_fingerprint.py`).
2. **Phase 2: Fix**
   - [x] Update `_is_name_only` (REQ-001; `scripts/shared/schema_fingerprint.py`).
3. **Phase 3: Verification**
   - [x] Check database copies and run the gates (REQ-002; `scripts/shared/schema_fingerprint.py`).

### Release units
N/A: no release unit

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/shared/schema_fingerprint.py` | Unit | `uv run pytest tests/shared tests/db tests/deploy tests/audit_store` | pass | 3 new tests fail before the fix |

## Risks
- **Risk**: a database elsewhere with such an extra object is newly refused → **Mitigation**: the refusal message names the difference; archive and recreate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests | Completed | — | — |  |
| 2 | Fix | Completed | — | — |  |
| 3 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-082806_01_scripts_shared_schema_fingerprint.py.md | 1, 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-232357_schemagate001_stop-treating-column-only.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-082806
- **Evidence revision**: 7d65dff25e0926453a032ab3e8e7199e25b27737
- **Related target files**: `scripts/shared/schema_fingerprint.py`, `tests/shared/test_schema_fingerprint.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Acceptance Criteria | `scripts/shared/schema_fingerprint.py` | 2 | AC-1 | `tests/shared/test_schema_fingerprint.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/shared/test_schema_fingerprint.py` | 1 | AC-1 | `tests/shared/test_schema_fingerprint.py` | Explicit in issue |
| REQ-002 | Constraints | `scripts/shared/schema_fingerprint.py` | 3 | AC-2 | database copy check | Explicit in issue |


<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-082806 -->
