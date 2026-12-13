## Goal

Register `SearchRequest` and `BrowserFetchRequest` under their `TOOL_LIST` names at module import, so
the two web-search tools have a request model in the shared registry that the boundary can run
(REQ-002, AC-1).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 6-9 land as one commit (the Plan's commit grouping, not a declared release unit).

- Registration only: the `TOOL_LIST` entries and their `inputSchema` values are not changed.

## Assumptions

- `register_model_validator(name, model)` keeps its current signature
  (`scripts/mcp_servers/tool_validators.py:52-59`); the registry is not modified (Plan Assumptions).
- `web_search_server.py` imports `TOOL_LIST` from this module
  (`scripts/mcp_servers/web_search/web_search_server.py:68`), so import-time registration completes
  before the first request is served.
- The two models are already imported here to build the published schemas
  (`scripts/mcp_servers/web_search/web_search_tools.py:13-16`, used at `:24` and `:46`), so the
  registration reads the same mapping the schema is generated from.
- Registration alone is necessary but not sufficient: the Plan's probe (both models registered, no
  boundary call) left all 397 web-search tests green, so row 7 (`web_search_server.py`) is what makes
  the registry run (Plan Design).

## Design decisions

- Register from this module, the same place `scripts/mcp_servers/file/read_tools.py:209-224` does, so
  schema source and validation source are one name-to-model table (Plan Design, architecture bullet).

## Alternatives considered

- Registering inside `web_search_server.py`: rejected, it separates the registered model from the
  `build_input_schema()` call that publishes it and duplicates the mapping.

## Implementation
### Target file
`scripts/mcp_servers/web_search/web_search_tools.py`

### Procedure

- Add `register_model_validator` to the import group (`scripts/mcp_servers/web_search/web_search_tools.py:11-16`).
- Add a module-level `_MODELS` mapping `{"search_web": SearchRequest, "browser_fetch":
  BrowserFetchRequest}` after `TOOL_LIST` ends (`:61`), and register every entry with
  `register_model_validator(name, model)` at import time.

### Method

- Mirror the shape `scripts/mcp_servers/file/read_tools.py:209-224` uses (`_MODELS` then a `for
  _name, _model in _MODELS.items():` loop), so the three File servers and this file read alike.
- Import contract: this file already imports `mcp_servers.request_contract` and
  `mcp_servers.web_search.web_search_models`; the new edge is
  `mcp_servers.web_search.web_search_tools -> mcp_servers.tool_validators`, which
  `read_tools.py:33` already carries, so `uv run lint-imports` needs no contract change.

### Details

- The declared bounds the registry will enforce are `query` (`min_length=1`, `max_length=500`, trimmed
  and control-character-checked), `max_results` (`ge=1`, `le=_cfg.max_results_limit`), `url`
  (`min_length=1`), and `max_response_kb` (`ge=1`, `le=HARD_BROWSER_MAX_RESPONSE_KB`) —
  `scripts/mcp_servers/web_search/web_search_models.py:279-341`.
- `SearchRequest.normalize_query` (`scripts/mcp_servers/web_search/web_search_models.py:296-305`)
  returns the trimmed query, and `CallToolRequest.validate_args()` writes the validated dump back to
  `req.args` (`scripts/mcp_servers/models.py:57-59`): that write-back is what row 8 re-pins.

## Compatibility considerations

- `tests/mcp_servers/web_search/test_web_search_tool_schema.py` compares the published schema with the
  models; registration changes no schema, so it stays green.
- Registration is inert until row 7 calls `validate_args()`, so this row alone changes no response
  (measured: 397 web-search tests green with only the registration applied).
- `search_web` and `browser_fetch` have no handwritten validators in
  `scripts/mcp_servers/tool_validators.py`, so no existing rejection text changes form.

## Security considerations

- Makes `StrictRequestModel`'s unknown-field rejection effective on the wire for a network-facing
  server: an undeclared argument can no longer reach the fetch or search handler.
- Rejection text names fields only (`scripts/mcp_servers/tool_validators.py:83-85`), so a query or URL
  value is not echoed.

## Rollback considerations

- Revert the commit: registration is additive (one import, one table, one loop) and no stored state
  depends on it.

## Validation plan

- `uv run pytest tests/mcp_servers/web_search -n logical` — green with row 7 and row 8 landed (Plan
  Validation plan).
- `grep -n "register_model_validator(" scripts/mcp_servers/web_search/web_search_tools.py` reports the
  import and the loop (AC-1).
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/ tools`,
  `uv run lint-imports` (10 contracts kept), `uv run bandit -q -c pyproject.toml scripts/`.

## Completion criteria

- Both web-search tool names resolve in the shared registry to the model their `inputSchema` was
  generated from, and `tests/mcp_servers/web_search/test_call_tool_validation.py` (row 9) proves the
  boundary refuses an undeclared argument (AC-1, AC-3).

## Out of Scope

- The `validate_args()` boundary call (row 7), the two audit re-pins (row 8), the new rejection-shape
  module (row 9), and the documentation rows (10-13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and the `_MODELS` table with the import-time registration loop | Completed | 20261213-233447 | 20261213-233447 | Files: `scripts/mcp_servers/web_search/web_search_tools.py`. Added the `BaseModel` and `register_model_validator` imports, the `_MODELS` table for `search_web` and `browser_fetch`, and the import-time loop, following the shape `scripts/mcp_servers/file/read_tools.py` establishes. |
| 2 | Add or update tests per Validation plan | N/A | — | — | rows 8 and 9 own the tests |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-233447 | 20261213-233447 | ruff format and check, mypy, lint-imports, bandit, pre-commit green. Registration alone moves no test, the boundary call of row 7 does. Full suite 19636 passed / 1 skipped, diff-cover 100 percent on the changed scripts lines. |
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
- **Requirement ID**: `REQ-002` (register the web-search request models), `AC-1`
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `scripts/mcp_servers/web_search/web_search_tools.py`
