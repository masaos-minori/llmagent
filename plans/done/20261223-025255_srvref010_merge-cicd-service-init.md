## Goal
- Move `build_service` of cicd-mcp into its only production importer and delete the one-function factory module.

## Priority
Low

## Scope
- **In-Scope**: Moving `build_service` into `cicd_server.py`, logging its warning through the server logger, deleting `cicd_service_init.py`, repointing the lifecycle tests and removing one docstring baseline row.
- **Out-of-Scope**: Behavior changes in the factory, the credential module (which the merge leaves with one production importer and which may be re-evaluated separately), other ADR-019 candidates, and editing the dated ADR-019 inventory.
- **Dependencies**: Runs after the srvref007 and srvref008 Plans, which edit the same module and test file. The srvref002 Plan changes other lines of the same module and is compatible in either order.
  - **Depends on**: plans/20261223-024733_srvref007_cicd-lifespan-client-cleanup.md | phase all | it restructures the lifespan and adds lifecycle tests
  - **Depends on**: plans/20261223-024752_srvref008_cicd-posture-backend-branch.md | phase all | it edits the posture builder in the same module

## Background
ADR-019 lists `scripts/mcp_servers/cicd/cicd_service_init.py` as a candidate and requires an owner decision for each candidate before a merge. The module holds `build_service`, a module logger and one warning.

## Problem
A module with one function and one production importer adds a file and an import without separating a responsibility: the server already owns the client, the credential resolution and the service instance.

## Reason for Change
The owner asked for small-file merge proposals, and the candidate needs a final decision.

## Implementation Intent
Move the function unchanged except for the logger it writes to, then delete the source module.

## Requirements
- `REQ-001`: `build_service(cfg, http)` is defined in `cicd_server.py` with the same signature, backend construction and returned object, and `cicd_service_init.py` no longer exists.
- `REQ-002`: The missing-credential warning is emitted with the same message text through the server's `logger`.
- `REQ-003`: No reference to the removed module remains in `scripts/`, `tests/` or `tools/`, and the docstring baseline row for it is removed.
- `REQ-004`: The import layer contracts and the module size limit still pass, and published tool schemas are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Modify: import `build_service` from `cicd_server`, capture the warning on the server logger, and correct the module docstring. | It imports the removed module, and `caplog` does not see records of a logger with `propagate=False`. | REQ-001, REQ-002 / AC-1, AC-2 | `from mcp_servers.cicd.cicd_service_init import build_service` and `test_missing_credential_keeps_the_rate_limit_warning` asserting `caplog.text` (checked in Step 2) | itself | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify: define `build_service` in the server module, import `CiBackend` there, and drop the import of the factory module. | It is the only production importer. | REQ-001, REQ-002, REQ-004 / AC-1, AC-2, AC-4 | `from mcp_servers.cicd.cicd_service_init import build_service` and `_service = build_service(_cfg, _http_client)` (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_service_init.py` | Delete the module. | Its only content moves to the server. | REQ-001 / AC-1 | The module defines only a `logger` and `def build_service(` (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the row of the deleted module. | A baseline row for a missing file is stale. | REQ-003 / AC-3 | Row `mcp_servers/cicd/cicd_service_init.py` with `missing separator` (checked in Step 2) | N/A: the checker is the test | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | The candidate rule and the per-candidate approval gate. | REQ-001 |
| `scripts/mcp_servers/cicd/cicd_credential.py` | The resolver that the moved function calls and the server already imports. | REQ-001 |
| `scripts/shared/logger.py` | `Logger` configures `propagate=False`, which drives the test change. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n cicd_service_init scripts tests tools` prints nothing and the lifecycle tests pass with `build_service` imported from the server module.
- `AC-2` (REQ-002): The warning test captures the message from the server logger when no credential resolves.
- `AC-3` (REQ-003): `tools/check_docstrings.py` passes and the baseline has no row for the removed path.
- `AC-4` (REQ-004): `lint-imports` reports 10 contracts kept, `tools/check_module_size.py` passes, and the cicd tool schema tests pass.

## Tests
- The existing lifecycle tests cover client injection, the credential choice and the warning; only their import and log capture change (REQ-001, REQ-002).
- No new test: the move adds no behavior (REQ-004).

## Documentation Impact
N/A: no document outside the dated ADR-019 inventory cites the module (checked with `rg` over `docs/`); the inventory row stays as a dated record (REQ-003).

## Assumptions
- The srvref007 Plan's new tests reach `build_service` through the server module's name, which keeps working after the move.
- The overlap with the srvref002 Plan is compatible: it replaces key and file-name literals, this Plan adds a function.
- The overlaps on the docstring baseline with the replref003, mcpcallref003 and srvref005 Plans are compatible: each removes different rows.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Medium | 13 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_service_init.py` | Delete | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low | 22 | High (100% single author) | not applicable (not rsynced) |

## Design
### Owner decision: merge approval for this ADR-019 candidate
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge; (B) reject it and keep the factory module.
- Choice: A, approve.
- Reason: the module is one composition function for a server that already owns the client, the credential resolver call and the service instance, so the separate file separates no responsibility. The merged module stays far below the 32768 B gate (about 22 KB). The warning moves from an unconfigured logger to the server's log file, which is where the server's other messages go. Cost: one test import and one log capture change.
- Rejected option B: it keeps a seam that only tests use, and the same seam remains available as a function of the server module.

### Change
`build_service` is placed above `_lifespan`. The function-local import of the composite backend stays as it is. The module logger of the factory is not moved; the warning uses the server `logger`.

### Analysis
Import graph (checked in Step 3): one production importer, no cycle. Consumer scan (`rg`, checked in Step 3): importers are the server and the lifecycle test; `registry/` and `docs/` outside ADR-019 have no row for the module: not affected. No symbol is renamed. Fallout check: the server module grows by about 1 KB; no inventory or pinned count changes.

## Implementation steps
1. **Phase 1: Move the factory and delete the module**
   - [ ] Re-run `tools/scan_import_graph.py` and `lint-imports` before the change, as ADR-019 requires (REQ-004; `scripts/mcp_servers/cicd/cicd_server.py`).
   - [ ] Change the import and the capture in `tests/mcp_servers/cicd/test_cicd_lifecycle.py` (REQ-001, REQ-002).
   - [ ] Move the function into `scripts/mcp_servers/cicd/cicd_server.py` (REQ-001, REQ-002).
   - [ ] Delete `scripts/mcp_servers/cicd/cicd_service_init.py` (REQ-001).
   - [ ] Remove the row from `tools/check_docstrings_baseline.txt` (REQ-003).
2. **Phase 2: Verification**
   - [ ] Run the Validation plan for `scripts/mcp_servers/cicd/cicd_server.py` (REQ-004).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/mcp_servers/cicd/cicd_server.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: factory-move | **Phases**: 1, 2 | **Reason**: the test import breaks until the move lands

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/cicd` | Unit | `uv run pytest tests/mcp_servers/cicd` | All pass | 375 passed |
| `scripts/` | Size | `uv run python tools/check_module_size.py` | Pass | Pass |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A patch target or an import of the old module is missed. → **Mitigation**: Search `scripts/`, `tests/` and `tools/` for the module name (AC-1) and run the mock patch target gate.
- **Risk**: The srvref007 Plan lands later than assumed. → **Mitigation**: The `Depends on` bullet orders this Plan after it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move build_service | Completed | — | 20261223-161942 |  |
| 2 | Verify and hand off | Completed | — | 20261223-161942 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-161638_1_tests_mcp_servers_cicd_test_cicd_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-161638_2_scripts_mcp_servers_cicd_cicd_server.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261223-161638_3_scripts_mcp_servers_cicd_cicd_service_init.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-161638_4_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004355_srvref010_merge-cicd-service-init.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-025255
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/mcp_servers/cicd/test_cicd_lifecycle.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/cicd/cicd_service_init.py`, `tools/check_docstrings_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-002 | Issue Constraints | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/mcp_servers/cicd/cicd_server.py` | 1, 2 | AC-1, AC-2, AC-4 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-002 | Issue Constraints | `scripts/mcp_servers/cicd/cicd_server.py` | 1, 2 | AC-1, AC-2, AC-4 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria | `scripts/mcp_servers/cicd/cicd_server.py` | 1, 2 | AC-1, AC-2, AC-4 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/mcp_servers/cicd/cicd_service_init.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-003 | Issue Acceptance Criteria | `tools/check_docstrings_baseline.txt` | 1 | AC-3 | `tools/check_docstrings.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-161638 -->
