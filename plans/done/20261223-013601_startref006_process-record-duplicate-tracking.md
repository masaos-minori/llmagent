## Goal
- The stderr log handle of an MCP subprocess has one owner, and `ManagedProcessRecord` has no unused member.

## Priority
Low

## Scope
- **In-Scope**: Remove the record's `stderr_log` field and `confirmed` property; update fixtures, docstrings, and the two documents.
- **Out-of-Scope**: Stderr rotation; `TerminationOutcome.confirmed`; `ProcessInfoSnapshot.stderr_log`.
- **Dependencies**: Follows the stderr rotation Plan (startref002), which edits the same manager and launcher.
  - **Depends on**: plans/20261223-013528_startref002_stderr-log-rotation-unwired.md | phase all | the Issue orders rotation first; same launcher, manager, and test module

## Background
The record docstring says the record replaced the parallel tracking dicts, but the manager and launcher still share `_stderr_files`.

## Problem
The handle is stored in `_stderr_files` and in `record.stderr_log`; no production code reads the latter. `ManagedProcessRecord.confirmed` has no reader.

## Reason for Change
Two owners make close and leak reasoning harder, and the docstring overstates what the record owns.

## Implementation Intent
Keep `_stderr_files` as the single owner, because the handle exists before the record does and every close path already uses the dict.

## Requirements
- `REQ-001`: `ManagedProcessRecord` has no `stderr_log` field; `_stderr_files` is the only holder of the handle.
- `REQ-002`: `ManagedProcessRecord.confirmed` is removed and the docstrings describe the remaining members.
- `REQ-003`: Every spawn-failure path still closes the handle.
- `REQ-004`: Test fixtures build the record without the removed argument, and handle-closure assertions stay.
- `REQ-005`: The two documents no longer say the record holds the handle or the log path.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_process_record.py` | Modify the record: delete the `stderr_log` field and the `confirmed` property and correct the docstrings. | The field is written and never read; the property has no reader. | `REQ-001`, `REQ-002` / `AC-1` | `scripts/agent/http_lifecycle_process_record.py` `stderr_log: IO[bytes] \| None`, `def confirmed(self)` (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle_subprocess_launcher.py` | Modify both `ManagedProcessRecord(...)` calls to stop passing the handle. | The field no longer exists. | `REQ-001`, `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/http_lifecycle_subprocess_launcher.py` `stderr_log=stderr_fh,` twice; `self._stderr_files[server_key] = stderr_fh` (checked in Step 2) | `tests/agent/test_http_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle.py` | Modify the `_raise_startup_failure_unconfirmed` docstring to say the manager keeps the stderr handle. | It lists the handle as a record member. | `REQ-002` / `AC-3` | `scripts/agent/http_lifecycle.py` `record (process, pgid, stderr-log handle) is retained` (checked in Step 2) | `tests/agent/test_http_lifecycle.py` | Verified |
| `tests/agent/test_lifecycle.py` | Modify the record fixture to drop `stderr_log=None`. | The constructor no longer accepts it. | `REQ-004` / `AC-2` | `tests/agent/test_lifecycle.py` one `ManagedProcessRecord(` call passing `stderr_log=None` (checked in Step 2) | itself | Verified |
| `tests/agent/test_http_lifecycle.py` | Modify the record fixture to drop `stderr_log=None`. | The constructor no longer accepts it. | `REQ-004` / `AC-2` | `tests/agent/test_http_lifecycle.py` one `ManagedProcessRecord(` call passing `stderr_log=None` (checked in Step 2) | itself | Verified |
| `tests/agent/test_http_lifecycle_integration.py` | Modify the record fixture to drop `stderr_log=None`. | The constructor no longer accepts it. | `REQ-004` / `AC-2` | `tests/agent/test_http_lifecycle_integration.py` one `ManagedProcessRecord(` call passing `stderr_log=None` (checked in Step 2) | itself | Verified |
| `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Modify the record fixture to drop `stderr_log=None`. | The constructor no longer accepts it. | `REQ-004` / `AC-2` | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` one `ManagedProcessRecord(` call passing `stderr_log=None` (checked in Step 2) | itself | Verified |
| `tests/agent/test_startup_mcp_starter.py` | Modify the record fixture to drop `stderr_log=None`. | The constructor no longer accepts it. | `REQ-004` / `AC-2` | `tests/agent/test_startup_mcp_starter.py` one `ManagedProcessRecord(` call passing `stderr_log=None` (checked in Step 2) | itself | Verified |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify the record fixture to drop `stderr_log=None`. | The constructor no longer accepts it. | `REQ-004` / `AC-2` | `tests/agent/test_startup_mcp_lifecycle.py` one `ManagedProcessRecord(` call passing `stderr_log=None` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify the process ownership paragraph: the record does not hold the stderr handle or path. | It states that the record holds both. | `REQ-005` / `AC-3` | `docs/23_agent/agent_02_runtime-architecture.md` `The record holds the internal stderr log path` (checked in Step 2) | `N/A: documentation` | Verified |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify the "Process Ownership" note to drop the handle from the record members and name the manager as its owner. | It lists the stderr-log handle as a record member. | `REQ-005` / `AC-3` | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` `the process handle, pid, pgid, stderr-log handle` (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/http_lifecycle_stderr_log_manager.py` | Owns the log path; changed by the rotation Plan. | `REQ-005` |
| `scripts/agent/http_lifecycle_shutdown_coordinator.py` | Uses the records and reads no removed member. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `rg` finds no `stderr_log=` on a record construction and no `def confirmed` in the record module.
- `AC-2` (`REQ-003`, `REQ-004`): Lifecycle and starter tests pass with the handle-closure assertions unchanged.
- `AC-3` (`REQ-001`, `REQ-005`): Both documents name the manager as the owner; documentation gates pass.

## Tests
- `REQ-003`: Existing `_stderr_files` closure assertions for each spawn-failure path.
- `REQ-004`: Fixture updates in six test modules.
- `REQ-005`: Documentation gates.

## Documentation Impact
Update the process ownership text in `docs/23_agent/agent_02_runtime-architecture.md` and `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` (`REQ-005`), in English. The generated API reference lists only the class summary, which does not change.

## Assumptions
- The overlap with the rotation Plan on the launcher, manager, document, and lifecycle test is sequential, not contradictory.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_process_record.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_subprocess_launcher.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle.py` | Modify | Low | 8 | High (97% single author) | not applicable (rsynced) |
| `tests/agent/test_lifecycle.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_integration.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_starter.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: more than three files.
- Option chosen: the dict stays owner. The alternative (record owns after a launcher-local pre-record window) moves closing into several paths for no gain.
- Consumer scan (`rg`): no reader of `record.stderr_log` or `record.confirmed` in `scripts/` or `tests/`; six test modules construct the record (the Issue names five; `test_startup_mcp_lifecycle.py` is the sixth).
- Predictable fallout check: files shrink; the generated `agent_api` entry keeps its summary.

## Implementation steps
1. **Phase 1: Record and launcher**
   - [ ] Delete the field and property and correct docstrings (`REQ-001`, `REQ-002`; `scripts/agent/http_lifecycle_process_record.py`).
   - [ ] Remove the arguments (`REQ-001`, `REQ-003`; `scripts/agent/http_lifecycle_subprocess_launcher.py`).
   - [ ] Correct the docstring (`REQ-002`; `scripts/agent/http_lifecycle.py`).
2. **Phase 2: Test fixtures**
   - [ ] Remove the fixture argument (`REQ-004`; `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_http_lifecycle_shutdown_coordinator.py`, `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py`).
3. **Phase 3: Documentation**
   - [ ] Update both paragraphs (`REQ-005`; `docs/23_agent/agent_02_runtime-architecture.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-003`; `tests/agent/test_lifecycle.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/http_lifecycle_process_record.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Lifecycle and starter | Unit / Integration | `uv run pytest tests/agent/test_http_lifecycle*.py tests/agent/test_lifecycle.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py` | All pass | Pass (519 passed, factory module included) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A reader of the removed members appears through parallel work. → **Mitigation**: Re-run the `rg` search and `mypy` first; stop if a production reader exists.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the field and property | Completed | — | 20261223-131156 |  |
| 2 | Update record construction | Completed | — | 20261223-131156 |  |
| 3 | Correct ownership text | Completed | — | 20261223-131156 |  |
| 4 | Validate and hand off | Completed | — | 20261223-131156 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-124043_01_scripts_agent_http_lifecycle_process_record.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-124043_02_scripts_agent_http_lifecycle_subprocess_launcher.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-124043_03_scripts_agent_http_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-124043_05_tests_agent_test_http_lifecycle.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124043_06_tests_agent_test_http_lifecycle_integration.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124043_07_tests_agent_test_http_lifecycle_shutdown_coordinator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124043_08_tests_agent_test_startup_mcp_starter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124043_09_tests_agent_test_startup_mcp_lifecycle.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124043_10_docs_23_agent_agent_02_runtime-architecture.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-124043_11_docs_22_mcp_mcp_03_04_tool-call-tracing-and-lifecycle.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002426_startref006_process-record-duplicate-tracking.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013601
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/http_lifecycle_process_record.py`, `scripts/agent/http_lifecycle_subprocess_launcher.py`, `scripts/agent/http_lifecycle.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_http_lifecycle_shutdown_coordinator.py`, `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `docs/23_agent/agent_02_runtime-architecture.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_process_record.py` | 1, 4 | AC-1 | Search and `mypy` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle_process_record.py` | 1, 4 | AC-1 | Search and `mypy` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle_subprocess_launcher.py` | 1 | AC-1, AC-2 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/http_lifecycle_subprocess_launcher.py` | 1 | AC-1, AC-2 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle.py` | 1 | AC-3 | `tests/agent/test_http_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria | `tests/agent/test_lifecycle.py` | 2, 4 | AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria | `tests/agent/test_http_lifecycle.py` | 2 | AC-2 | `tests/agent/test_http_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria | `tests/agent/test_http_lifecycle_integration.py` | 2 | AC-2 | `tests/agent/test_http_lifecycle_integration.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | 2 | AC-2 | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria | `tests/agent/test_startup_mcp_starter.py` | 2 | AC-2 | `tests/agent/test_startup_mcp_starter.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria | `tests/agent/test_startup_mcp_lifecycle.py` | 2 | AC-2 | `tests/agent/test_startup_mcp_lifecycle.py` | Confirmed by repository evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_02_runtime-architecture.md` | 3 | AC-3 | Documentation gates | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | 3 | AC-3 | Documentation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-124043 -->
