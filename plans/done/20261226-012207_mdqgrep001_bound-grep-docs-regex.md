## Goal
- A grep_docs match is bounded by a deadline and does not block the server.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: `search_docs` cancellation and grep regex semantics.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
A backtracking pattern runs on the event loop thread with no bound.

## Reason for Change
See the source Issue.

## Implementation Intent
Run the matching in a forked worker process that is killed on the deadline.

## Requirements
- `REQ-001`: A backtracking pattern returns the `timeout` code within the configured bound.
- `REQ-002`: The event loop serves other requests during the match.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/db_grep.py` | Modify the file to run matching in a killable forked worker. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/mcp_servers/mdq/db_grep.py` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify the file to call the bounded grep with `search_timeout_sec`. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/mcp_servers/mdq/mdq_service.py` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | Verified |
| `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | Create the new file to cover the deadline, loop responsiveness, and result parity. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/mcp_servers/mdq/` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify the file to state the grep bound and the `timeout` code. | REQ-001 requires it. | REQ-001 / AC-1 | `docs/22_mcp/mcp_04_04_mdq.md` (checked in Step 2) | N/A: documentation | Verified |
| `config/mdq_mcp_server.toml` | Modify the file to state in the comment that `search_timeout_sec` also bounds grep. | REQ-001 requires it. | REQ-001 / AC-1 | `config/mdq_mcp_server.toml` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `deploy/build_binaries.sh` | mdq ships as a Nuitka binary, so no `python -m` child is possible. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A backtracking pattern returns the `timeout` code within the configured bound.
- `AC-2` (`REQ-002`): The event loop serves other requests during the match.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.
- `REQ-002`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.

## Documentation Impact
Grep time bound and `timeout`.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/db_grep.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | Create | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify | Low | N/A | N/A | not applicable |
| `config/mdq_mcp_server.toml` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: B.
- Owner decision (recommended option): a forked worker process, not an RE2 engine, so the `re` semantics stay and no dependency is added; fork also works in the compiled binary, where `sys.executable -m` does not.
- Owner decision: the bound is the existing `search_timeout_sec`; a new required key would break deployed configurations.
- Concurrent grep workers are capped at the per-server concurrency convention.

## Implementation steps
1. **Phase 1**
   - [x] Change `scripts/mcp_servers/mdq/db_grep.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [x] Change `scripts/mcp_servers/mdq/mdq_service.py` (REQ-001, REQ-002).
3. **Phase 3**
   - [x] Change `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` (REQ-001, REQ-002).
4. **Phase 4**
   - [x] Change `docs/22_mcp/mcp_04_04_mdq.md` (REQ-001).
5. **Phase 5**
   - [x] Change `config/mdq_mcp_server.toml` (REQ-001).
6. **Phase 6**
   - [x] Run the validation plan (`REQ-001`, `REQ-002`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/mdq -q -n logical` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: Forking a multithreaded process can deadlock the child on an inherited lock. → **Mitigation**: The child takes no database or log call, and the deadline kills a stuck child, so the worst case is one reported timeout.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed |  |  |  |
| 2 | Phase 2 | Completed |  |  |  |
| 3 | Phase 3 | Completed |  |  |  |
| 4 | Phase 4 | Completed |  |  |  |
| 5 | Phase 5 | Completed |  |  |  |
| 6 | Phase 6 | Completed |  |  |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-010724_mdqgrep001_bound-grep-docs-regex.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-012207
- **Related target files**: `scripts/mcp_servers/mdq/db_grep.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/test_mdq_grep_timeout.py`, `docs/22_mcp/mcp_04_04_mdq.md`, `config/mdq_mcp_server.toml`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/db_grep.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/mdq/db_grep.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/mdq_service.py` | 2 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/mdq/mdq_service.py` | 2 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_04_04_mdq.md` | 4 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `config/mdq_mcp_server.toml` | 5 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-012214 -->
