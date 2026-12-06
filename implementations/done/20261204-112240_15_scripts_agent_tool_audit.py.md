## Goal

Replace the silent skips with the explicit failure state and route emission through the client.

## Scope
**Release unit**: C Agent emitters

Phase 5 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 15): Modify: the four remaining silent-skip branches become the explicit failure state, the non-mandatory branch is aligned with it, and emission goes through the client.

## Assumptions

- Owner decision of 2026-12-04 (option C): a READ tool is not an audit-required operation; the READ `tool_exec` best-effort path stays (counted and reported, never a denial) and is the only approved silent-skip exception.

## Design decisions

- A skipped emission is indistinguishable from success, so each skip guard becomes the caller-visible unavailable state.

## Alternatives considered

N/A: keeping the silent skip is the state the issue names as defective.

## Implementation
### Target file
`scripts/agent/tool_audit.py`

### Procedure
Convert the skip guards at lines 133, 172, 197, 329 (re-measured 2026-12-04) to the explicit failure state, align the non-mandatory branch under the mandatory-path guard (return at 264), and emit through the client.

### Method
Raise the typed unavailable state at each guard, following the `AuditUnavailableError` precedent at line 260; keep the READ `tool_exec` path counted and reported.

### Details
`_MANDATORY_AUDIT_OP_TYPES` (lines 37-44) defines the mandatory path; the counted-failure source must stay reconciled with the fail-closed decision (REQ-011 is asserted in `scripts/agent/orchestrator.py`, Plan row 18).

### Companion test files
- `tests/agent/test_tool_audit.py`
  - Procedure: Assert the explicit failure state at each of the five sites instead of absence; keep the existing `pytest.raises` assertions for the mandatory path.
  - Validation: `uv run pytest tests/agent/test_tool_audit.py -q`; Baseline (2026-12-04): the file passes, assertion counts are not reproducible from retained evidence, so use the per-file total as the baseline.

## Compatibility considerations

126 internal importers; the failure state becomes visible to every caller of `audit_tool_exec`.

## Security considerations

Fail-closed per ADR-018 INV-04: no silent drop of audit evidence.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_tool_audit.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

No silent skip remains outside the approved READ `tool_exec` exception, and the state is asserted at each site.

## Out of Scope

The ADR-018 definition of audit-required operations (Plan row 60) and the health wording (Plan row 61).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/tool_audit.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_tool_audit.py: 65 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-002 (failure and unavailability states), REQ-003 (retention of `outcome_unknown`), REQ-005 (one record shape)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/tool_audit.py`, `tests/agent/test_tool_audit.py`
