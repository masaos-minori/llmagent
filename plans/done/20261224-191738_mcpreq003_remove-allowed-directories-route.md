## Goal
- The file-read server no longer exposes resolved allowlist paths.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: Other routes and the `allowed_dirs` configuration.
- **Dependencies**: N/A: none

## Background
`GET /list_allowed_directories` was kept pending a maintainer decision; the owner instruction to delete unneeded features decides it (recommended option).

## Problem
The route returns resolved allowlist paths and has no production caller.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Delete the route, its approval entry, and its documentation.

## Requirements
- `REQ-001`: The route does not exist on the file-read server.
- `REQ-002`: The route inventory test and documents match.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/file/read_server.py` | Delete the `/list_allowed_directories` route | No caller and it discloses paths | REQ-001 | `@app.get("/list_allowed_directories")` and its module docstring line (checked in Step 3) | `tests/mcp_servers/test_route_inventory.py` | Verified |
| `tests/mcp_servers/test_route_inventory.py` | Modify the approved route set | It approves the removed route | REQ-002 | `_READ_APPROVED` contains the path (checked in Step 3) | `itself` | Verified |
| `tests/mcp_servers/_route_inventory.py` | Modify the docstring example | It names a route that no longer exists | REQ-002 | docstring cites `read_server.py`'s `/list_allowed_directories` (checked in Step 3) | N/A | Verified |
| `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | Modify the diagnostics paragraph | It describes the removed route | REQ-002 | sentence about the file-read server's extra diagnostic (checked in Step 3) | N/A | Verified |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify by removing the endpoint bullet | It describes the removed route | REQ-002 | bullet `GET /list_allowed_directories` is an auxiliary endpoint (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/_route_inventory.py` | Comment naming the route | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n list_allowed_directories scripts docs` finds nothing.
- `AC-2` (`REQ-002`): Route inventory tests pass.

## Tests
- `REQ-001`: `_READ_APPROVED` lists only `/health` and `/v1/tools`.
- `REQ-002`: The inventory checker self-test keeps a rejected `/v1/` route.

## Documentation Impact
Update `mcp_02_01` and `mcp_04_01`.

## Assumptions
- No consumer outside this repository uses the removed or moved names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/file/read_server.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `tests/mcp_servers/test_route_inventory.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/_route_inventory.py` | Modify | Low | N/A | N/A | None |
| `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | Modify | Low | N/A | N/A | None |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify | Low | N/A | N/A | None |

## Design
The self-test in `test_route_inventory.py` adds its own `/v1/list_allowed_directories` to a scratch app; only its name is incidental and it stays valid.

## Implementation steps
1. **Phase 1: Route**
   - [ ] Delete the `/list_allowed_directories` route (`scripts/mcp_servers/file/read_server.py`; REQ-001)
2. **Phase 2: Tests**
   - [ ] Modify the approved route set (`tests/mcp_servers/test_route_inventory.py`; REQ-002)
   - [ ] Modify the docstring example (`tests/mcp_servers/_route_inventory.py`; REQ-002)
3. **Phase 3: Documents**
   - [ ] Modify the diagnostics paragraph (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md`; REQ-002)
   - [ ] Modify by removing the endpoint bullet (`docs/22_mcp/mcp_04_01_web-search-file-read-github.md`; REQ-002)
4. **Phase 4: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
**Unit**: route-removal | **Phases**: 1, 2 | **Reason**: the inventory test approves the route

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/mcp_servers/test_route_inventory.py tests/mcp_servers/file -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: An external operator script calls the route → **Mitigation**: the change is reported to the owner; the route was never an MCP tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Route | Pending | — | — | |
| 2 | Tests | Pending | — | — | |
| 3 | Documents | Pending | — | — | |
| 4 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192218_01_scripts_mcp_servers_file_read_server.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192218_02_tests_mcp_servers_test_route_inventory.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192218_03_tests_mcp_servers__route_inventory.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192218_04_docs_22_mcp_mcp_02_01_endpoints-and-transport.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192218_05_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191430_mcpreq003_remove-allowed-directories-route.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191738
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/mcp_servers/file/read_server.py`, `tests/mcp_servers/test_route_inventory.py`, `tests/mcp_servers/_route_inventory.py`, `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/file/read_server.py` | 1 | AC-1 | `tests/mcp_servers/test_route_inventory.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/test_route_inventory.py` | 2 | AC-2 | `tests/mcp_servers/test_route_inventory.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/_route_inventory.py` | 2 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` | 3 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 3 | AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192218 -->
