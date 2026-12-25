## Goal
- A missing path fails only its own `read_multiple_files` entry.

## Priority
Medium

## Scope
- **In-Scope**: `read_single_file` stat handling and a test.
- **Out-of-Scope**: Single-file read errors.
- **Dependencies**: N/A: none

## Background
`read_multiple_files` documents that it continues when individual errors occur.

## Problem
`read_single_file` (`read_business.py`) calls `target.stat()` outside any `try`, and `_resolve_safe` does not require existence. Reproduced on 20261225: paths `[<root>/a, <root>/ghost]` raised `FileNotFoundError`. `test_read_multiple_with_errors` passes only because its missing path is outside the allowed directories.

## Reason for Change
Callers lose every successful result because of one absent file.

## Implementation Intent
Catch `OSError` from `stat()` and return it in `FileResult.error`.

## Requirements
- `REQ-001`: A `stat()` failure is reported in the entry and the batch continues.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/file/read_business.py` | Modify `read_single_file` to capture `stat()` errors. | The call is outside any `try`. | REQ-001 / AC-1 | `read_business.py` `read_single_file` `size = target.stat().st_size` (checked in Step 3) | `tests/mcp_servers/file/test_read_service.py` | Verified |
| `tests/mcp_servers/file/test_read_service.py` | Modify: add a missing-inside-root batch test. | The existing test misses this case. | REQ-001 / AC-1 | `tests/mcp_servers/file/test_read_service.py` `test_read_multiple_with_errors` (checked in Step 3) | itself | Verified |

### Direct route details
- `scripts/mcp_servers/file/read_business.py`: location: `read_single_file`; method: wrap `target.stat()` in `try/except OSError` returning `FileResult(error=str(e))`; validation: uv run pytest tests/mcp_servers/file -q
- `tests/mcp_servers/file/test_read_service.py`: location: batch tests; method: existing plus missing inside the root returns two results; validation: uv run pytest tests/mcp_servers/file -q

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/file/common.py` | `_resolve_safe` does not require existence | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `[existing, missing-inside-root]` returns content and an error.

## Tests
- Batch test (REQ-001).

## Documentation Impact
N/A: the documented behaviour already matches.

## Assumptions
- `read_single_file` serves only the batch tool.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None | N/A | N/A: none open | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/file/read_business.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/file/test_read_service.py` | Modify | Low | N/A | N/A | None |

## Design
- Catch at the `stat()` call, as read errors are captured.

## Implementation steps
1. **Phase 1: Test and fix**
   - [ ] Add the failing test to `tests/mcp_servers/file/test_read_service.py` (REQ-001).
   - [ ] Update `scripts/mcp_servers/file/read_business.py` (REQ-001).
   - [ ] Run the validation gates.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/file/test_read_service.py` | Unit | `uv run pytest tests/mcp_servers/file -q` | Pass | N/A: baseline not run at plan time |

## Risks
- **Risk**: The entry error text holds the resolved path. → **Mitigation**: Other captured `OSError` texts already do.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Test and fix | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210915_readbatch001_report-a-missing-file.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-212127
- **Evidence revision**: a24402ff86df8229bf0fcb6d113a9ca19a8f6256
- **Related target files**: `scripts/mcp_servers/file/read_business.py`, `tests/mcp_servers/file/test_read_service.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/file/read_business.py` | 1 | AC-1 | `tests/mcp_servers/file/test_read_service.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/file/test_read_service.py` | 1 | AC-1 | `tests/mcp_servers/file/test_read_service.py` | Confirmed by repository evidence |
