## Goal
- The GitHub credential is resolved by one public function and passed to `build_service`, and no module imports a private name from `github_service_init`.

## Priority
Low

## Scope
- **In-Scope**: A public `resolve_github_token()` in `github_service_init.py`, a typed `build_service(cfg, token)`, the call in `github_server.py`, and the factory tests.
- **Out-of-Scope**: Authentication to the GitHub API, cicd credential handling, a config fallback, and the no-retry client construction.
- **Dependencies**: The srvref005 docstring Plan edits `github_server.py` too and is compatible. The srvref001, srvref002 and srvref011 Issues are planned after this one.

## Background
`github_service_init` reads `GITHUB_TOKEN` at import into `_GITHUB_TOKEN`, which `github_server` imports and uses for tool availability, capabilities and `/health`.

## Problem
A private name crosses module boundaries, the value is fixed at first import of the factory module, and `build_service(cfg)` is untyped and reads the global.

## Reason for Change
Health and availability depend on import order and tests depend on module internals.

## Implementation Intent
Add one public resolution function, call it once in `github_server`, keep the result there and pass it to the factory.

## Requirements
- `REQ-001`: `github_service_init` offers `resolve_github_token() -> str` returning `os.environ.get("GITHUB_TOKEN", "")` and holds no token global.
- `REQ-002`: `build_service(cfg: GitHubConfig, token: str)` is annotated and builds the client from the argument.
- `REQ-003`: `github_server` resolves the token once, keeps it in its own module variable `_GITHUB_TOKEN`, passes it to `build_service` and imports no private name from the factory module.
- `REQ-004`: Tool availability, capabilities and `/health` behave as before with and without a token, the client stays no-retry, and the token is never logged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_service_init.py` | Modify: replace `_GITHUB_TOKEN` with `resolve_github_token`, type `build_service` and take the token as a parameter, and update the module docstring. | The token is a private import-time global read by the factory. | REQ-001, REQ-002 / AC-1, AC-2 | `_GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")` and `def build_service(cfg):` (checked in Step 2) | `tests/mcp_servers/github/test_service_init.py` | Verified |
| `scripts/mcp_servers/github/github_server.py` | Modify: import `resolve_github_token`, assign its result to the module variable `_GITHUB_TOKEN` before the service is built, and call `build_service(_cfg, _GITHUB_TOKEN)`. | It imports the private global. | REQ-003, REQ-004 / AC-1, AC-3 | `from mcp_servers.github.github_service_init import _GITHUB_TOKEN, build_service`; `_service: GitHubService = build_service(_cfg)` (checked in Step 2) | `tests/mcp_servers/github/test_github_server_endpoints.py`, `tests/mcp_servers/github/test_github_health_posture.py` | Verified |
| `tests/mcp_servers/github/test_service_init.py` | Modify: replace the import-time global test with tests of `resolve_github_token`, and pass a token to `build_service`. | The test asserts `service_init._GITHUB_TOKEN` and calls the old signature. | REQ-001, REQ-002 / AC-2 | `assert service_init._GITHUB_TOKEN ==` and `service_init.build_service(cfg)` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/github/github_models_config.py` | `GitHubConfig`, the parameter type. | REQ-002 |
| `scripts/mcp_servers/github/github_service_dispatch.py` | `GitHubService` constructor that receives the client and config. | REQ-002 |
| `tests/mcp_servers/test_write_dangerous_audit.py` | Patches `github_server._GITHUB_TOKEN`, which keeps its name. | REQ-004 |
| `tests/mcp_servers/github/test_github_server_endpoints.py` | Patches the same server variable. | REQ-004 |
| `tests/mcp_servers/github/test_github_health_posture.py` | Patches the same server variable. | REQ-004 |
| `tests/mcp_servers/github/test_github_security_compliance.py` | Patches the same server variable. | REQ-004 |
| `tests/mcp_servers/github/test_github_write_outcomes.py` | Patches the server variable and calls `build_client`. | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-003): `rg -n 'github_service_init import .*\b_' scripts tests` returns nothing.
- `AC-2` (REQ-002): `build_service` has annotated parameters and return type, the built client uses the passed token, and `mypy` passes.
- `AC-3` (REQ-004): `uv run pytest tests/mcp_servers tests/shared` passes with no change to the server health and availability tests.
- `AC-4` (REQ-001): `github_service_init` defines `resolve_github_token`, holds no token global, and the factory tests of `resolve_github_token` pass.

## Tests
- `REQ-001`: `resolve_github_token` returns the environment value and an empty string when unset.
- `REQ-002`: the factory test passes a sentinel token and checks `result._gh.requester.auth`.
- `REQ-004`: existing health, availability and write-outcome tests unchanged.

## Documentation Impact
N/A: the documented source of the token does not change.

## Assumptions
- The token source stays the `GITHUB_TOKEN` environment variable only. This is an owner-level choice; options were (a) keep the environment variable, (b) add a config-file fallback like cicd, (c) move the token into the config file. (a) is chosen because the Issue recommends it, it changes no behavior and it adds no secret to a config file. It was adopted under the owner's written instruction in `memo-issue.md` to examine items that need confirmation and proceed with the recommendation; it is not an individually given approval.
- The server module keeps the variable name `_GITHUB_TOKEN`, so existing test patches of the server's own variable stay valid and only the factory test changes; the Issue's test update requirement is met by that one file.
- Overlap judgment: the srvref005 Plan changes only the docstring of `github_server.py`; compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_service_init.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_server.py` | Modify | Medium | 14 | High (97% single author) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_service_init.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: the signature of `build_service` changes. Decisions: the function lives in `github_service_init.py` rather than next to `GitHubConfig`, because the factory module already owns client construction and the config module reads no environment variable for it; the token is a function argument, not a `GitHubConfig` field, so it never enters the config view or a repr.

Consumer scan (`rg`, checked in Step 3): `build_service` of this package has one production caller (`github_server.py`, target) and one test caller (`test_service_init.py`, target); the same-named factories of other servers are unrelated: not affected. `_GITHUB_TOKEN` patches in the server tests are reference rows. Fallout check: `github_server.py` grows by about one line against 30002 B or more of headroom; no inventory or count changes.

## Implementation steps
1. **Phase 1: Change the factory**
   - [ ] Add `resolve_github_token` and change `build_service` in `scripts/mcp_servers/github/github_service_init.py` (REQ-001, REQ-002).
2. **Phase 2: Change the caller**
   - [ ] Change the import and the construction in `scripts/mcp_servers/github/github_server.py`, keeping the token assignment above the service construction (REQ-003, REQ-004).
3. **Phase 3: Update the tests**
   - [ ] Change `tests/mcp_servers/github/test_service_init.py` (REQ-001, REQ-002).
4. **Phase 4: Verification**
   - [ ] Run the Validation plan for `scripts/mcp_servers/github/github_server.py` (REQ-004).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/mcp_servers/github/github_server.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: token-resolution | **Phases**: 1, 2, 3 | **Reason**: the signature change breaks the caller and the test until all three land

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/github/` | Static | AC-1 `rg` | No match | 1 match (the server import) |
| MCP and shared tests | Unit | `uv run pytest tests/mcp_servers tests/shared -q -n auto` | Pass | Pass (part of the full run: 20564 passed, 14 skipped) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: The token is resolved after the service is built. → **Mitigation**: The factory takes it as a required argument, so the order is enforced by the code.
- **Risk**: A secret reaches a log. → **Mitigation**: No new log call; the existing warning names only the variable.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Public resolver and typed factory | Completed | — | 20261223-160345 |  |
| 2 | Resolve once in the server | Completed | — | 20261223-160345 |  |
| 3 | Update factory tests | Completed | — | 20261223-160345 |  |
| 4 | Run the checks | Completed | — | 20261223-160345 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-160203_1_scripts_mcp_servers_github_github_service_init.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-160203_2_scripts_mcp_servers_github_github_server.py.md | 2,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004348_srvref003_github-token-import-read.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-024539
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/mcp_servers/github/github_service_init.py`, `scripts/mcp_servers/github/github_server.py`, `tests/mcp_servers/github/test_service_init.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/mcp_servers/github/github_service_init.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/github/test_service_init.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/github/github_service_init.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/github/test_service_init.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `scripts/mcp_servers/github/github_server.py` | 2, 4 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_server_endpoints.py`, `tests/mcp_servers/github/test_github_health_posture.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/mcp_servers/github/github_server.py` | 2, 4 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_server_endpoints.py`, `tests/mcp_servers/github/test_github_health_posture.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `tests/mcp_servers/github/test_service_init.py` | 3 | AC-2 | `tests/mcp_servers/github/test_service_init.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `tests/mcp_servers/github/test_service_init.py` | 3 | AC-2 | `tests/mcp_servers/github/test_service_init.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-160203 -->
