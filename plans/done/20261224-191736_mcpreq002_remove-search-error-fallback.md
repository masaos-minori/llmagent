## Goal
- The web search audit error code comes from `error_type` alone.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: The audit emission structure.
- **Dependencies**: N/A: none

## Background
`web_search_server._classify_dispatch_error()` maps a `DispatchResult` error to an audit code.

## Problem
A text-prefix fallback for callers without `error_type` is unreachable from production.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Drop the `output` parameter and the prefix matching; a missing type maps to `dispatch_error`.

## Requirements
- `REQ-001`: The classifier takes only `error_type` and returns it when registered, `unexpected_error` when unregistered, `dispatch_error` when missing.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify `_classify_dispatch_error()` and its caller | The fallback serves no production caller | REQ-001 | `def _classify_dispatch_error(output: str, error_type: str | None)` (checked in Step 3) | `tests/mcp_servers/web_search/test_web_search_audit.py` | Verified |
| `tests/mcp_servers/web_search/test_web_search_audit.py` | Modify the classifier tests | They pin the removed prefix fallback | REQ-001 | calls `_classify_dispatch_error("Unknown tool: not_real", None)` (checked in Step 3) | `itself` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Sets `error_type` on every error result | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'startswith\("Unknown tool' scripts` finds nothing and audit tests pass.

## Tests
- `REQ-001`: Classifier tests for registered, unregistered, and missing types.

## Documentation Impact
N/A: no document describes the fallback.

## Assumptions
- No consumer outside this repository uses the removed or moved names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `tests/mcp_servers/web_search/test_web_search_audit.py` | Modify | Low | N/A | N/A | None |

## Design
Every error `DispatchResult` in `dispatch.py` and `dedup_gate.py` sets `error_type`; `mcpsrv001` later edits the same module and re-reads it.

## Implementation steps
1. **Phase 1: Classifier**
   - [ ] Modify `_classify_dispatch_error()` and its caller (`scripts/mcp_servers/web_search/web_search_server.py`; REQ-001)
2. **Phase 2: Tests**
   - [ ] Modify the classifier tests (`tests/mcp_servers/web_search/test_web_search_audit.py`; REQ-001)
3. **Phase 3: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
**Unit**: classifier-signature | **Phases**: 1, 2 | **Reason**: tests use the old signature

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/mcp_servers/web_search -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: An error result without `error_type` appears later → **Mitigation**: it is still audited as `dispatch_error`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Classifier | Pending | — | — | |
| 2 | Tests | Pending | — | — | |
| 3 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192215_01_scripts_mcp_servers_web_search_web_search_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192215_02_tests_mcp_servers_web_search_test_web_search_audit.py.md | 2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191429_mcpreq002_remove-search-error-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191736
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/mcp_servers/web_search/web_search_server.py`, `tests/mcp_servers/web_search/test_web_search_audit.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/web_search/web_search_server.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/web_search/test_web_search_audit.py` | 2 | AC-1 | `tests/mcp_servers/web_search/test_web_search_audit.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192215 -->
