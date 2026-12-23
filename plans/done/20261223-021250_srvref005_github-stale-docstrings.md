## Goal
- The `mcp_servers.github` package, server and tool-list docstrings name only files and routes that exist.

## Priority
Low

## Scope
- **In-Scope**: Module docstrings of `__init__.py`, `github_server.py` and `github_tools.py`, the one stale comment in `github_tools.py`, and their three rows in `tools/check_docstrings_baseline.txt`.
- **Out-of-Scope**: Code changes; other modules' docstrings and baseline rows (including `github_models.py`).
- **Dependencies**: The srvref004 lazy-import Plan edits `__init__.py` first. The closed srvref012 merge Issue means `github_tools.py` stays.
  - **Depends on**: plans/20261223-021216_srvref004_github-eager-init-import.md | phase all | both edit `scripts/mcp_servers/github/__init__.py`

## Background
- The layout blocks date from a `server_*.py` / `tools_*.py` split that no longer has those names.
- `tools/check_docstrings_baseline.txt` holds one `empty description` row for each of the three modules; a stale row fails the checker.

## Problem
- `github_server.py` lists five nonexistent `server*.py` files and about twenty `POST /<tool>` endpoints; only `GET /health`, `GET /v1/tools` and `POST /v1/call_tool` are registered.
- `github_tools.py` names `tools_*` domains plus a nonexistent combined `tools.py`, and its comment names `server.py` as the importer of `TOOL_LIST`.
- `__init__.py` lists shortened `service_*` names and a nonexistent `formatter`.

## Reason for Change
The docstrings send a reader to files and routes that do not exist.

## Implementation Intent
Drop the layout and endpoint blocks and keep a one-line description per module, so no list can drift again.

## Requirements
- `REQ-001`: The three module docstrings name no file or route that does not exist, and each starts with `scripts/{path} — {description}`.
- `REQ-002`: The `TOOL_LIST` comment in `github_tools.py` names `github_server.py`.
- `REQ-003`: The three `empty description` baseline rows are removed and `uv run python tools/check_docstrings.py` passes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/__init__.py` | Modify: replace the module docstring with a one-line description. | `service_init`, `service_business`, `service_dispatch` and `formatter` are not module names. | REQ-001 / AC-1 | Docstring `Sub-modules:` block; directory listing has `github_service_*.py` and no `formatter.py` (checked in Step 3). | `tests/mcp_servers/test_config_isolation_import.py` | Verified |
| `scripts/mcp_servers/github/github_server.py` | Modify: replace the module docstring, dropping the `Dependency direction`, `Split layout` and `Available endpoints` blocks. | They name nonexistent files and endpoints. | REQ-001 / AC-1, AC-2 | Routes are `@app.get("/health")`, `@app.get("/v1/tools")`, `@app.post("/v1/call_tool")` (checked in Step 3). | `tests/mcp_servers/github/test_github_server_endpoints.py` | Verified |
| `scripts/mcp_servers/github/github_tools.py` | Modify: replace the module docstring and correct the `TOOL_LIST` comment. | `tools.py` and `server.py` do not exist. | REQ-001, REQ-002 / AC-1, AC-3 | Docstring line `tools.py`; comment `# Canonical export — server.py imports TOOL_LIST.`; imports are `.tools_repository`, `.tools_file`, `.tools_issues`, `.tools_pull_requests` (checked in Step 3). | `tests/mcp_servers/github/test_github_tool_schema.py` | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the rows of the three fixed modules. | A stale baseline row fails the checker. | REQ-003 / AC-4 | Rows `mcp_servers/github/__init__.py`, `github_server.py`, `github_tools.py` with `empty description` (checked in Step 2). | N/A: the checker is the test | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_docstrings.py` | Defines the required `scripts/{path} — {description}` form and the single em-dash rule. | REQ-001, REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): Every file name and route left in the three docstrings exists.
- `AC-2` (REQ-001): `rg -n 'server_repository|server_file|server\.py|POST /' scripts/mcp_servers/github/github_server.py` shows no docstring match.
- `AC-3` (REQ-002): `rg -n 'tools\.py|server\.py' scripts/mcp_servers/github/github_tools.py` returns nothing.
- `AC-4` (REQ-003): `uv run python tools/check_docstrings.py` passes with the three rows removed.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`: `uv run python tools/check_docstrings.py`, `ruff`, and the existing github tests; no new test, since no behavior changes.

## Documentation Impact
N/A: no `docs/*.md` change; docstring and comment edits only.

## Assumptions
- Dropping the lists is preferred to correcting them: `ls` and the route decorators already state them.
- Each new description has no second em-dash, which the checker would report as `empty description`.
- Overlap judgments: the srvref004 lazy-import Plan is a sequencing dependency on `__init__.py`; replref003 and mcpcallref003 remove other rows of `tools/check_docstrings_baseline.txt` (compatible).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/github/__init__.py` | Modify | Low | 0 | Low (67% top author) | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_server.py` | Modify | Low | 14 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_tools.py` | Modify | Low | 0 | Low (67% top author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low | 22 | High (100% single author) | not applicable (not rsynced) |

## Design
Path B (four files). Architecture, dependency and operational analyses: no import, symbol or runtime change, so no caller is affected and `lint-imports` is unchanged (10 kept at plan time). Consumer scan: not affected, no symbol changes. Fallout check: files only shrink; the baseline shrinks by three rows, also edited by other Plans that remove different rows.

## Implementation steps
1. **Phase 1: Rewrite the docstrings and comment**
   - [ ] Replace the docstring in `scripts/mcp_servers/github/__init__.py` (REQ-001)
   - [ ] Replace the docstring in `scripts/mcp_servers/github/github_server.py` (REQ-001)
   - [ ] Replace the docstring and fix the comment in `scripts/mcp_servers/github/github_tools.py` (REQ-001, REQ-002)
2. **Phase 2: Shrink the baseline and verify**
   - [ ] Remove the three rows from `tools/check_docstrings_baseline.txt` (REQ-003)
   - [ ] Run `tools/check_docstrings.py`, `ruff`, `mypy`, the github tests and `tools/run_validation_gates.py` (REQ-003)
   - [ ] Hand off the deploy of the three `scripts/mcp_servers/github/` files to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-001)

### Release units
**Unit**: docstrings and baseline | **Phases**: 1, 2 | **Reason**: the checker fails on a stale baseline row until it is removed

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Three module docstrings | Checker | `uv run python tools/check_docstrings.py` | Passes | Pass (no new violations, 236 grandfathered) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |
| Acceptance `rg` check | Static | `rg -n 'server_repository\|server_file\|server\.py\|POST /' scripts/mcp_servers/github/github_server.py` | No match after the change | 26 matching lines before the change (fails as expected) |
| Acceptance `rg` check | Static | `rg -n 'tools\.py\|server\.py' scripts/mcp_servers/github/github_tools.py` | No match after the change | 3 matching lines before the change (fails as expected) |

## Risks
- **Risk**: The coverage step has no executable changed line → **Mitigation**: Record it as not applicable if `diff-cover` reports no lines.
- **Risk**: Another Plan changes the same baseline file → **Mitigation**: Remove only these three rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Docstring edits | Completed | — | 20261223-160141 |  |
| 2 | Baseline, gates, deploy hand-off | Completed | — | 20261223-160141 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-160004_1_scripts_mcp_servers_github___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-160004_2_scripts_mcp_servers_github_github_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-160004_3_scripts_mcp_servers_github_github_tools.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-160004_4_tools_check_docstrings_baseline.txt.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004350_srvref005_github-stale-docstrings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-021250
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/mcp_servers/github/__init__.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/github/github_tools.py`, `tools/check_docstrings_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: correct or remove each layout block | `scripts/mcp_servers/github/__init__.py` | 1 | AC-1 | `tests/mcp_servers/test_config_isolation_import.py` | Explicit in issue |
| REQ-001 | Required Changes: correct or remove each layout block | `scripts/mcp_servers/github/github_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Explicit in issue |
| REQ-001 | Required Changes: correct or remove each layout block | `scripts/mcp_servers/github/github_tools.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_tool_schema.py` | Explicit in issue |
| REQ-002 | Verification note on the comment's file names | `scripts/mcp_servers/github/github_tools.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_tool_schema.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes: baseline row | `tools/check_docstrings_baseline.txt` | 2 | AC-4 | docstring checker | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-160004 -->
