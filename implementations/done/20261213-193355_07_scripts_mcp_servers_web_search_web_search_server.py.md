## Goal

Call `req.validate_args()` in web-search-mcp's `call_tool()` before the execution-context and dispatch
path, so a registered web-search request model actually runs on `POST /v1/call_tool` and the call it
refuses is audited once as `rejected`/`validation_error` (REQ-003, AC-3).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 6-9 land as one commit (the Plan's commit grouping, not a declared release unit).

- One guard block inside `call_tool()`; the availability gate, the dispatch call, the error
  classification, and the single `finally` emission are not changed.

## Assumptions

- Row 6 (`scripts/mcp_servers/web_search/web_search_tools.py`) lands in the same commit; without a
  registered model `validate_args()` is a no-op and this row changes nothing (Plan Design).
- The measured blast radius of rows 6 and 7 together is 2 failures in 397 web-search tests, both
  detail/outcome pins in `tests/mcp_servers/web_search/test_web_search_audit.py`, carried by row 8
  (HEAD probe with both rows applied, then reverted).
- `CallToolRequest.validate_args()` raises `ValueError` and writes the validated dump back to
  `req.args` (`scripts/mcp_servers/models.py:47-59`), so the handler reads validated, coerced values
  from that point on.
- Every outcome, including a disabled tool, is audited exactly once through one `AuditEmission`
  emitted from `finally` (`scripts/mcp_servers/web_search/web_search_server.py:346-349`), so the new
  branch needs no emission of its own.

## Design decisions

- Place the guard after the disabled-tool branch and before `extract_execution_context()`
  (`scripts/mcp_servers/web_search/web_search_server.py:369`): a malformed call is refused before a
  context is built and before any provider is reached, matching the ordering git-mcp already uses
  (`scripts/mcp_servers/git/git_server.py:421-425`).
- Report the rejection with the module's existing prose form `Validation error: {exc}` rather than a
  `<code>: <detail>` rendering: the code-token contract (`REQ-004`) is a git-mcp contract and this
  module renders every rejection in prose today (`Tool disabled: ` at `:368`, `Validation error: ` at
  `:383`), so introducing a helper here would be a second contract change outside the Plan's scope.
- Set `outcome = "rejected"`, not `"error"`: the call is refused before its work runs, which is the
  outcome the audit document records for such a call
  (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`: `"rejected"` is produced for a call refused
  before execution), and it is what this handler already records for a disabled tool at `:365`.

## Alternatives considered

- Reusing the `except ExecutionContextError` branch (`scripts/mcp_servers/web_search/web_search_server.py:376-383`)
  by letting model errors propagate: rejected, that branch records `outcome = "error"`, and a model
  rejection is a refusal before execution, not a failure after it.
- Validating inside `_dispatch_web_tool` (`scripts/mcp_servers/web_search/web_search_server.py:182`):
  rejected, dispatch is shared with the in-process `WebSearchMCPServer.dispatch()` path
  (`scripts/mcp_servers/web_search/web_search_server.py:438-445`) and would validate twice or in the
  wrong place; the boundary is where the audit record and the rejection identity belong.
- Returning HTTP 422: rejected, the delivered contract for a rejected call is `is_error: true` with
  HTTP 200, which `tests/mcp_servers/web_search/test_web_search_audit.py` asserts.

## Implementation
### Target file
`scripts/mcp_servers/web_search/web_search_server.py`

### Procedure

- In `call_tool()`, after the disabled-tool return (`scripts/mcp_servers/web_search/web_search_server.py:368`)
  and before `exec_ctx = extract_execution_context(...)` (`:369`), add a `try: req.validate_args()`
  guard that on `ValueError` sets `outcome = "rejected"`, `error_code = "validation_error"`, sets
  `latency_ms`, and returns `CallToolResponse(result=f"Validation error: {exc}", is_error=True)`.

### Method

- Use the same `latency_ms = (time.perf_counter() - t0) * 1000` form the neighbouring branches use, so
  the `finally` block records a latency for the refused call the way it does for a disabled tool.
- No new import: `CallToolResponse`, `time`, and `outcome`/`error_code` are already in this scope.
- Do not call `health.record_*` or `metrics.record_*` here: health and metrics are owned by
  `service.search_web()`/`service.fetch_browser()` (`scripts/mcp_servers/web_search/web_search_server.py:341-345`),
  and a refused call must not move a provider's counters.

### Details

- `_build_audit_target_and_details(req.name, req.args, latency_ms)` (`:244-305`) runs on the validated
  `req.args`, so the `search_web` `query_len` detail becomes the length of the normalized query
  (row 8 re-pins it) and the `browser_fetch` target stays the redacted-URL hash.
- The service-side validation path is unchanged: `_classify_dispatch_error` still maps a
  `"Validation error: "` prefix to `validation_error` (`:189-210`, the prefix match at `:203`), so a
  call the model accepts but the service refuses (`ftp://` URLs, non-allowlisted hosts) keeps its
  current `error`/`validation_error` record.
- `SearchRequest` bounds are config-derived (`max_results` `ge=1 le=_cfg.max_results_limit`,
  `scripts/mcp_servers/web_search/web_search_models.py:289-293`): a caller value outside the ceiling
  is now refused at the boundary instead of being clamped by the service.

### Companion test files
- `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` (new)
  - Procedure: create the module in the shape of `tests/mcp_servers/file/test_call_tool_validation.py`, posting through `POST /v1/call_tool` with `tests/mcp_servers/_auth_headers.py::MCP_TEST_AUTH_HEADERS` and a `TestClient` over `mcp_servers.web_search.web_search_server.app`, with the `audit_stub` pattern from `tests/mcp_servers/web_search/test_web_search_audit.py`: one unknown top-level field on `search_web` and one on `browser_fetch`, each sent as the minimal valid argument set plus that one key; one mistyped `max_results` on `search_web`; one `max_results` above `max_results_limit` (the config-bound case); and one ordering case that spies on `mcp_servers.web_search.web_search_server._dispatch_web_tool` and asserts it is never called for a rejected call.
  - Procedure: assert `is_error=True` with HTTP 200, that the result text names the request model and the offending field (`model SearchRequest: invalid fields: bogus_key`, `scripts/mcp_servers/tool_validators.py:83-85`) with no query or URL value echoed, that exactly one audit record carries `outcome="rejected"` and `error_code="validation_error"`, and that the `/health` and metrics counters the `tests/mcp_servers/web_search/test_web_search_health.py` fixtures read are unmoved by a rejected call.
  - Validation: `uv run pytest tests/mcp_servers/web_search/test_web_search_call_tool_validation.py -q`, run both in the default random order and with `-p no:randomly` (Plan Validation plan).

## Compatibility considerations

- Two web-search test expectations move (measured 2 failures in 397 at HEAD with rows 6-7 applied):
  `test_audit_success_target_is_a_hash_and_detail_has_no_query_text` (`tests/mcp_servers/web_search/test_web_search_audit.py:149`)
  and `test_audit_emitted_on_validation_error` (`:204`); both are re-pinned deliberately by row 8 in
  the same commit, so this row is not landed alone.
- `test_audit_emitted_on_validation_error` in the `browser_fetch` class (`:346`) stays green:
  `ftp://example.com/` satisfies the model (`url` declares only `min_length=1`,
  `scripts/mcp_servers/web_search/web_search_models.py:328-331`) and is still refused by the service.
- `tests/mcp_servers/web_search/test_web_search_tool_schema.py` and the `/v1/tools` payload are
  unchanged: this row adds no schema change.

## Security considerations

- Fail-closed for a network-facing server: an undeclared or mistyped argument can no longer reach the
  search or fetch handler, and a size bound (`max_response_kb`, `max_results`) is enforced before any
  outbound request is made.
- The rejection text carries field names only, so a query or URL is never echoed back.

## Rollback considerations

- N/A: revert the commit; the new branch stores nothing and the audit record keeps its shape.

## Validation plan

- `uv run pytest tests/mcp_servers/web_search -n logical` ordered and shuffled: green once rows 8 and
  9 land (Plan Validation plan).
- `uv run pytest tests/mcp_servers/web_search/test_web_search_health.py -q` — provider health and
  metric counters unmoved by a rejected call (Plan Validation plan).
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/ tools`
  (the new branch is typed `CallToolResponse`), `uv run bandit -q -c pyproject.toml scripts/`.
- `radon cc scripts/mcp_servers/web_search/web_search_server.py` — one branch added to `call_tool()`;
  report the new value against the recorded complexity baseline in `rules/quality-gates.md`.

## Completion criteria

- A `POST /v1/call_tool` call that carries an undeclared argument to `search_web` or `browser_fetch`
  is refused with `is_error=True`, never reaches `_dispatch_web_tool`, and writes exactly one audit
  record with `outcome="rejected"` and `error_code="validation_error"` (AC-3).

## Out of Scope

- The registration itself (row 6), the two audit re-pins (row 8), the git rows (1-5, 14), and the
  documentation rows (10-13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `req.validate_args()` guard with the `rejected`/`validation_error` assignment | Completed | 20261213-233447 | 20261213-233447 | Files: `scripts/mcp_servers/web_search/web_search_server.py`. Added the `req.validate_args()` guard after the tool-disabled gate and before `extract_execution_context`, assigning `outcome` rejected and `error_code` validation_error so the existing `finally` guard writes exactly one audit record. Step 3b corrected the `rules/quality-gates.md` citation to `rules/toolchain-extras.md`; `call_tool()` is grade B (9), below the grade C threshold. |
| 2 | Add or update tests per Validation plan | N/A | — | — | rows 8 and 9 own the tests |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-233447 | 20261213-233447 | ruff format and check, mypy, lint-imports, bandit, pre-commit green. `tests/mcp_servers/web_search` green ordered and shuffled, `test_web_search_health.py` green. Full suite 19636 passed / 1 skipped, diff-cover 100 percent on the changed scripts lines. |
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
- **Requirement ID**: `REQ-003` (the web-search route handler runs the registered model), `AC-3`
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `scripts/mcp_servers/web_search/web_search_server.py`, `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py`
