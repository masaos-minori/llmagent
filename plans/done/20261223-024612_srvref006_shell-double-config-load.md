## Goal
- shell-mcp loads `shell_mcp_server.toml` once at import and builds the enforced policy from the same object as the posture and health views.

## Priority
Low

## Scope
- **In-Scope**: `build_shell_policy(cfg)` in `shell_models.py`, its use in `shell_server.py`, deletion of `load_shell_policy`, and the tests.
- **Out-of-Scope**: Sandbox and allowlist behavior, config keys and defaults.
- **Dependencies**: The srvref001 and srvref002 Issues edit `shell_server.py` too and are planned after this one.

## Background
`shell_server` calls `ShellConfig.load()` and then `load_shell_policy()`, which loads the file again.

## Problem
The posture and health views come from one load and the enforced policy from another, so they can describe different file contents.

## Reason for Change
One load removes that inconsistency and the second parse.

## Implementation Intent
Build the policy from the already loaded config.

## Requirements
- `REQ-001`: `build_shell_policy(cfg: ShellConfig) -> ShellPolicy` returns the same field values that `load_shell_policy` returns for the same config, and `load_shell_policy` is deleted.
- `REQ-002`: `shell_server` calls it with its own `_cfg`, so importing the server loads the config file once.
- `REQ-003`: A missing or invalid config still fails at import.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify: retarget the policy test to `build_shell_policy` and add a test that counts one `ShellConfig.load` call while `shell_server` is imported in a fresh interpreter. | The test imports the function being deleted and no test counts loads. | REQ-001, REQ-002 / AC-1, AC-2 | `load_shell_policy,` import and `class TestLoadShellPolicy` (checked in Step 2) | itself | Verified |
| `scripts/mcp_servers/shell/shell_models.py` | Modify: replace `load_shell_policy()` with `build_shell_policy(cfg)`. | The function loads the file a second time. | REQ-001 / AC-2, AC-3 | `def load_shell_policy` calls `ShellConfig.load()` (checked in Step 2) | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify: import `build_shell_policy` and build the service from `build_shell_policy(_cfg)`. | It triggers the second load. | REQ-002, REQ-003 / AC-1, AC-4 | `_cfg: ShellConfig = ShellConfig.load()` followed by `_service: ShellService = build_service(load_shell_policy())` (checked in Step 2) | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/shell/shell_service.py` | `build_service(policy)` consumes the policy. | REQ-002 |
| `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Exercises the imported server and replaces `_cfg`. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-002): Importing `shell_server` calls `ShellConfig.load` once.
- `AC-2` (REQ-001): The retargeted policy test passes with the same expected values.
- `AC-3` (REQ-001): `rg -nw load_shell_policy scripts tests docs` returns nothing.
- `AC-4` (REQ-003): `uv run pytest tests/mcp_servers tests/shared` passes, and the server still calls `ShellConfig.load()` without a handler around it.

## Tests
- `REQ-001`: the retargeted policy test builds from a config object with no load patch.
- `REQ-002`: a subprocess test that wraps `ShellConfig.load` with a counter and replaces `shell_service.build_service` before importing `shell_server`, so that hosts without `firejail` can run it.

## Documentation Impact
N/A: `mcp_04_02` names `ShellConfig` as the owner of the defaults, which stays.

## Assumptions
- No caller of `load_shell_policy` exists outside the repository.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/shell/test_shell_mcp_service.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_models.py` | Modify | Medium | 4 | High (89% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Medium | 16 | High (97% single author) | not applicable (rsynced) |

## Design
Path B: a public function is replaced. Alternative rejected: keeping `load_shell_policy` as a wrapper, because it would have no production caller.

Consumer scan (`rg`, checked in Step 3): `shell_server.py` and `test_shell_mcp_service.py` only (target rows). Fallout check: `shell_models.py` 24105 B and `shell_server.py` 19280 B stay under the size limit; no inventory or count changes. Plan-time probe (checked in Step 3): importing the server with `build_service` stubbed counts two `ShellConfig.load` calls.

## Implementation steps
1. **Phase 1: Update the tests**
   - [ ] Change `tests/mcp_servers/shell/test_shell_mcp_service.py` (REQ-001, REQ-002).
2. **Phase 2: Replace the builder**
   - [ ] Replace the function in `scripts/mcp_servers/shell/shell_models.py` (REQ-001).
   - [ ] Change the import and construction in `scripts/mcp_servers/shell/shell_server.py` (REQ-002, REQ-003).
3. **Phase 3: Verification**
   - [ ] Run the Validation plan for `scripts/mcp_servers/shell/shell_server.py` (REQ-003).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/mcp_servers/shell/shell_server.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: policy-builder | **Phases**: 1, 2 | **Reason**: the retargeted tests fail until the function exists

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/shell/shell_server.py` | Unit | load-count probe in a fresh interpreter | One load | Two loads |
| Shell policy search | Static | AC-3 `rg` | No match | Matches (definition, server, test) |
| MCP and shared tests | Unit | `uv run pytest tests/mcp_servers tests/shared -q -n auto` | Pass | Pass (part of the full run: 20564 passed, 14 skipped) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A policy field is mapped differently. → **Mitigation**: The body is kept line by line and the retargeted test asserts the values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget and add tests | Completed | — | 20261223-160528 |  |
| 2 | Add build_shell_policy | Completed | — | 20261223-160528 |  |
| 3 | Run the checks | Completed | — | 20261223-160528 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-160405_2_scripts_mcp_servers_shell_shell_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-160405_3_scripts_mcp_servers_shell_shell_server.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004351_srvref006_shell-double-config-load.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-024612
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/mcp_servers/shell/test_shell_mcp_service.py`, `scripts/mcp_servers/shell/shell_models.py`, `scripts/mcp_servers/shell/shell_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Acceptance Criteria | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `tests/mcp_servers/shell/test_shell_mcp_service.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Explicit in issue |
| REQ-001 | Issue Acceptance Criteria | `scripts/mcp_servers/shell/shell_models.py` | 2 | AC-2, AC-3 | `tests/mcp_servers/shell/test_shell_mcp_service.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/shell/shell_server.py` | 2, 3 | AC-1, AC-4 | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `scripts/mcp_servers/shell/shell_server.py` | 2, 3 | AC-1, AC-4 | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-160405 -->
