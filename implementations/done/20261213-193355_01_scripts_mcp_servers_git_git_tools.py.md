## Goal

Register the ten Git request models under their `TOOL_LIST` names at module import, so a direct
`POST /v1/call_tool` call runs model-level argument validation for the Git tools instead of letting
undeclared or mistyped arguments reach the handler (REQ-001, AC-1).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 1-5 and 14 land as one commit (the Plan's commit grouping, not a declared release unit).

- Registration only: the `TOOL_LIST` entries, their `inputSchema` values, and their static metadata
  are not changed.

## Assumptions

- `register_model_validator(name, model)` keeps its current signature
  (`scripts/mcp_servers/tool_validators.py:52-59`); the registry itself is not modified (Plan
  Assumptions).
- `git_server.py` imports `TOOL_LIST` from this module at startup
  (`scripts/mcp_servers/git/git_server.py:73`), so import-time registration completes before the
  first request is served.
- Each of the ten names maps to exactly one model, so the table is written per name rather than
  derived from class names.
- The handwritten `git_commit` and `git_push` validators stay registered
  (`scripts/mcp_servers/tool_validators.py:113,121`); a tool carrying both a handwritten validator
  and a model rejects the same calls it rejects today (REQ-005, pinned by row 14).
- Cross-plan overlap: none (`tools/check_plan_target_overlaps.py`: no overlap with another Frozen
  Plan).

## Design decisions

- Use the module-level name-to-model table plus an import-time `for` loop that
  `scripts/mcp_servers/file/read_tools.py:209-224` already establishes, so the schema source
  (`build_input_schema(model)`) and the validation source read one mapping.
- Register from this module, not from `git_server.py`: `register_model_validator`'s docstring states
  the registry never imports a per-server model module, and `web_search_tools.py` and
  `read_tools.py` both register from their own `*_tools.py` (Plan Design, architecture bullet).

## Alternatives considered

- Deriving the tool name from the model class name (`GitStatusRequest` -> `git_status`): rejected,
  the derivation is unenforced and a renamed model would silently register the wrong key.
- Registering inside `git_server.py`: rejected, it duplicates a mapping the schema already owns and
  moves it away from `build_input_schema()`.

## Implementation
### Target file
`scripts/mcp_servers/git/git_tools.py`

### Procedure

- Add a module-level `_MODELS` mapping covering the ten `TOOL_LIST` names (`git_status`, `git_log`,
  `git_diff`, `git_branch`, `git_show`, `git_add`, `git_commit`, `git_checkout`, `git_pull`,
  `git_push`) to their `GitStatusRequest` .. `GitPushRequest` models.
- Register every entry with `register_model_validator(name, model)` at import time.

### Method

- Add `register_model_validator` to the existing `mcp_servers.tool_validators` import group; the ten
  models are already imported here for `build_input_schema()`, so no model import changes and no new
  import contract appears beyond `mcp_servers.git.git_tools -> mcp_servers.tool_validators`.
- Place the mapping and the loop after `TOOL_LIST` is defined, so the new table sits beside the
  schema declarations it mirrors.

### Details

- `scripts/mcp_servers/git/git_models.py` is not changed by this document: `GitPullRequest`
  (`scripts/mcp_servers/git/git_models.py:347-350`) keeps no `dry_run` field and `git_pull` keeps
  `preview_capability: "none"` (`scripts/mcp_servers/git/git_tools.py:190`), so a `dry_run` sent to
  `git_pull` becomes a `validation_error` rejection (AC-2).
- The validated dump is written back to `req.args` by `CallToolRequest.validate_args()`
  (`scripts/mcp_servers/models.py:57-59`), so handlers now see model defaults
  (`dry_run=False`, `remote="origin"`, `ref="HEAD"`, `max_entries`); `resolve_execution_mode`
  (`scripts/shared/execution_mode.py:27-41`) reads the injected `dry_run=False` as `applied`, which
  is the current behavior (Plan Design).

### Companion test files
- `tests/mcp_servers/git/test_git_call_tool_validation.py` (new)
  - Procedure: create the module in the shape of `tests/mcp_servers/file/test_call_tool_validation.py`, posting through `POST /v1/call_tool` with `tests/mcp_servers/_auth_headers.py::MCP_TEST_AUTH_HEADERS` and a `TestClient` over `mcp_servers.git.git_server.app`: one unknown top-level field on `git_status` (read) and one on `git_commit` (write), each sent as the minimal valid argument set plus that one key so the rejection is attributable to the extra field alone; one mistyped `message` on `git_commit`; the `dry_run`-on-`git_pull` case of AC-2; and one ordering case asserting that a rejected call reaches neither the dedup ledger nor the service handler (`scripts/mcp_servers/dispatch.py`); assert `is_error=True` with HTTP 200 in every case, that the result text names the request model and the offending field name (`model GitPullRequest: invalid fields: dry_run`, `scripts/mcp_servers/tool_validators.py:83-85`) with no argument value echoed, that exactly one audit record carries `outcome="rejected"` and `error_code="validation_error"`, and that no `git` subprocess runs (spy on the `GitService` entry point, following the `mock_repo_state_snapshot_dynamic` pattern in `tests/mcp_servers/git/test_git_security_compliance.py`).
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_call_tool_validation.py -q`, run both in the default random order and with `-p no:randomly` (Plan Validation plan).

## Compatibility considerations

- `tests/mcp_servers/git/test_tools_endpoint.py` compares the published `inputSchema` with the models
  it is generated from; registration adds no schema change, so that comparison stays green.
- Two tests in `tests/mcp_servers/git/test_git_security_compliance.py` turn red the moment this row
  lands (measured 2 of 581 by the probe) and are repaired by rows 2-3 in the same commit, so this row
  is not landed alone.
- `scripts/mcp_servers/mdq/`, `shell/`, `cicd/`, `github/`, and `rag_pipeline/` keep their current
  validation paths: this document registers Git names only.

## Security considerations

- Makes the `extra="forbid"` contract (`RepoPathMixin`,
  `scripts/mcp_servers/git/git_models.py:246-256`) effective on the wire for a write-capable server:
  an undeclared argument can no longer reach the write pipeline, and `dry_run` cannot be smuggled
  into a tool that declares no preview capability.
- The rejection names field names only, never argument values, so the response cannot echo a secret.

## Rollback considerations

- Revert the commit: registration is additive (one import, one table, one loop) and no stored state
  depends on it.

## Validation plan

- `uv run pytest tests/mcp_servers/git -n logical -m "not repo_scan"` — all Git tests green once rows
  2, 3, and 14 land (Plan Validation plan).
- `uv run pytest tests/mcp_servers/git/test_git_call_tool_validation.py -q` (the companion module).
- `grep -n "register_model_validator(" scripts/` reports the three File servers plus this file, and
  the loop covers all ten `TOOL_LIST` names (AC-1).
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/ tools`,
  `uv run lint-imports` (10 contracts kept), `uv run bandit -q -c pyproject.toml scripts/`.

## Completion criteria

- Every one of the ten Git tool names resolves in the shared registry to the model its `inputSchema`
  was generated from, and an undeclared argument on `git_pull` is rejected at the boundary with the
  `validation_error` code while no `git` subprocess runs (AC-1, AC-2).

## Out of Scope

- The rejection text (row 2), the three `git_pull` live-call test corrections (row 3), the
  `RepoPathMixin` docstring (row 5), the web-search rows (6-9), and the documentation rows (10-13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `_MODELS` table and the import-time `register_model_validator` loop | Completed | 20261213-233447 | 20261213-233447 | Files: `scripts/mcp_servers/git/git_tools.py`. Added the `_MODELS` table for the ten names and the import-time `register_model_validator` loop. Step 3a verified every claim against current source, no correction needed. Moves 2 of 581 Git tests plus `TestGitPushValidator::test_valid_args_pass` and the git case of `tests/mcp_servers/test_write_dangerous_audit.py`. |
| 2 | Create `tests/mcp_servers/git/test_git_call_tool_validation.py` per the Companion test files section | Completed | 20261213-233447 | 20261213-233447 | Created `tests/mcp_servers/git/test_git_call_tool_validation.py` (5 tests, green in the default random order and with `-p no:randomly`). Basename made unique, `test_git_call_tool_validation.py` rather than the frozen `test_call_tool_validation.py`, because `tests/mcp_servers/` is not a package and both modules resolve to one module name at collection; the user chose the unique name and this document and the plan were updated (Step 3b). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-233447 | 20261213-233447 | ruff format and check, mypy, lint-imports, bandit, ast-grep, check_module_size, check_docstrings, check_test_taxonomy, pre-commit green. Full suite 19636 passed / 1 skipped, diff-cover 100 percent on the 12 changed scripts lines. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | docs are rows 10-13 |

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
- **Requirement ID**: `REQ-001` (register the ten Git request models), `AC-1`, `AC-2` (companion rejection-shape coverage)
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `scripts/mcp_servers/git/git_tools.py`, `tests/mcp_servers/git/test_git_call_tool_validation.py`
