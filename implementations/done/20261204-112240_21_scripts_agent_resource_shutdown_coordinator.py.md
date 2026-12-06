## Goal

Make the shutdown flush report completion or an explicit refusal.

## Scope
**Release unit**: C Agent emitters

Phase 5 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 21): Modify: the shutdown flush completes or is refused explicitly.

## Assumptions

- `SHARED-009`: with no runtime Writer the flush completion is a stand-in decision until that entry resolves.

## Design decisions

- A silent failure at process end is the state the issue names; the flush must return a state the caller can observe.

## Alternatives considered

N/A: keeping a silent flush is the defect.

## Implementation
### Target file
`scripts/agent/resource_shutdown_coordinator.py`

### Procedure
Make the shutdown flush complete explicitly or refuse explicitly.

### Method
Return or raise the typed unavailable state from the flush path instead of logging and continuing.

### Details
Module size: 24618 B, 8150 B headroom under the 32768 B gate (re-measured 2026-12-04 at HEAD); run `uv run python tools/check_module_size.py` after the change (UNK-04); no grandfathered baseline entry remains for this file.



## Compatibility considerations

Shutdown path; no cross-layer signature change expected.

## Security considerations

Fail-closed: a process must not end with an unreported audit failure.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_resource_shutdown_coordinator.py -q`.
- `uv run python tools/check_module_size.py`: the file stays under the gate.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/agent/test_resource_shutdown_coordinator.py` — Assert the flush reports completion and an explicit refusal. Run `uv run pytest tests/agent/test_resource_shutdown_coordinator.py -q`.

## Completion criteria

The flush outcome is observable and asserted; the module-size gate still passes.

## Out of Scope

A module split, which needs owner confirmation if the gate is crossed (UNK-04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/resource_shutdown_coordinator.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_resource_shutdown_coordinator.py: 37 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the module-size gate | Completed | 20261206-091113 | 20261206-091113 | gates pass; full suite 17941 passed, 4 skipped; diff-cover 94% of 400 changed lines, above the 90 gate |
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
- **Requirement ID**: REQ-012 (shutdown flush completes or is refused explicitly, no silent failure at process end)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/resource_shutdown_coordinator.py`
