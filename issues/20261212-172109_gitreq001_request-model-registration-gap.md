# Register the Git and web-search request models at the shared tool-argument boundary

## Priority
Medium

## Summary
The Git MCP and web-search MCP publish `inputSchema` values generated from strict request
models, but never register those models with the shared tool-argument validator, so undeclared
or mistyped arguments reach the handler and are silently ignored. Register the models the way
the File servers already do, and align the docs and the `RepoPathMixin` docstring with the
enforced behavior.

## Background
`scripts/mcp_servers/tool_validators.py` exposes two registration paths:
`register_validator` (handwritten) and `register_model_validator` (model-based, added by the
filemcp001 plan). At HEAD `register_model_validator` is called only from
`scripts/mcp_servers/file/read_tools.py:224`, `scripts/mcp_servers/file/delete_tools.py:81`, and
`scripts/mcp_servers/file/write_tools.py:121`. Git tools register only two handwritten
validators (`git_commit`, `git_push` at `scripts/mcp_servers/tool_validators.py:113,121`); no Git
or web-search model is registered at all.

This gap surfaced while implementing row 8 of
`plans/done/20261211-084333_gitreview007_git-tests-docs-sync.md`: the docs claimed a model-level
argument check that the delivered boundary does not perform, and the corrected wording now states
the gap explicitly (`docs/22_mcp/mcp_04_05_git.md:33,57`). Registering the models is production
scope outside that Plan's frozen target table, so it is filed here instead.

## Problem
- `scripts/mcp_servers/git/git_server.py` reads `req.args` directly; an argument not declared in
  the model (e.g. `dry_run` sent to `git_pull`, which declares `preview_capability: none`) is
  ignored, not rejected. The Stage-5 dry-run denial the tests pin comes from the pipeline, not
  from argument validation.
- `scripts/mcp_servers/git/git_models.py::RepoPathMixin` (`extra="forbid"`, REQ-004) claims the
  docstring effect "the published schema and the handler enforce the same set"; the handler never
  instantiates the model, so the claim is false at the boundary.
- `scripts/mcp_servers/web_search/web_search_service.py:90,193` construct
  `SearchRequest`/`BrowserFetchRequest` from explicit kwargs only, so undeclared arguments on a
  direct `POST /v1/call_tool` are ignored; `extra="forbid"` only guards the kwargs mapping.

## Reason for Change
`docs/22_mcp/mcp_04_05_git.md` now states the gap as delivered behavior; several other docs
still promise model-level rejection at the boundary. Either the enforcement or the docs are
wrong. Registering the models closes the security-relevant half (strict request contract on a
write-capable server) the same way filemcp001 closed it for the File servers.

## Implementation Intent
- Register each Git request model with `register_model_validator` from
  `scripts/mcp_servers/git/git_tools.py` (import-time, same loop shape as
  `scripts/mcp_servers/file/read_tools.py:224`), keeping the two handwritten validators where
  they add checks the model does not express.
- Register `SearchRequest` and `BrowserFetchRequest` from
  `scripts/mcp_servers/web_search/web_search_tools.py`.
- Keep the rejection shape consistent with the File tools: handler-level error result
  (`is_error: true`, HTTP 200), recorded as a `validation_error` audit/metrics outcome.
- After registration, re-verify the row-8 doc statements in `docs/22_mcp/mcp_04_05_git.md:33,57`
  and update them, and correct the stale claims listed under Required Changes.

## Target Files or Areas
- `scripts/mcp_servers/git/git_tools.py`
- `scripts/mcp_servers/web_search/web_search_tools.py`
- `scripts/mcp_servers/git/git_models.py` (docstring only)
- `scripts/mcp_servers/tool_validators.py` (registry consumers only; no new mechanism expected)
- `tests/mcp_servers/git/` (new rejection-shape tests)
- `tests/mcp_servers/web_search/` (new rejection-shape tests)
- `docs/22_mcp/mcp_04_05_git.md`
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

## Required Changes
- Register the 10 Git request models (`GitStatusRequest` .. `GitPushRequest`) under their tool
  names.
- Register `SearchRequest` and `BrowserFetchRequest` under `search_web` and `browser_fetch`.
- Add tests asserting an undeclared argument (e.g. `dry_run` on `git_pull`, an unknown field on
  `search_web`) is rejected with `is_error: true` and a `validation_error` audit record, and a
  mistyped declared argument is rejected with the model's validation message.
- Fix `docs/22_mcp/mcp_04_05_git.md:33,57`: the "no request model is registered for a Git tool"
  statements become false once registered; restate the enforced contract.
- Fix `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:50,58`: describe git-mcp
  `target_id`/`canonical_target` as the `path_identifier()` identity (root-relative identifier
  inside an authorized root, otherwise a 16-hex hash), matching
  `docs/22_mcp/mcp_04_05_git.md:156` and `scripts/mcp_servers/audit.py::path_identifier()`.
- Fix `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:64`: until registration lands the
  claim "unknown arguments are rejected" is boundary-false for direct `POST /v1/call_tool`;
  after registration it becomes true and should cite the registered validator (same wording
  pattern as `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:79` for the read File tools).
- Correct the `RepoPathMixin` docstring in `scripts/mcp_servers/git/git_models.py` to describe
  what the model enforces once registered.

## Constraints
- The registry never imports per-server model modules (`register_model_validator` docstring,
  `scripts/mcp_servers/tool_validators.py:52-59`); registration must flow upward from the
  server's `*_tools.py` module.
- The existing handwritten `git_commit`/`git_push` validators must keep their current behavior;
  model validation runs before or after them without changing the delivered rejection outcomes
  tests already pin.
- Registration changes delivered behavior of write-capable tools: every currently-passing Git or
  web-search test must stay green; a test that was relying on undeclared arguments being ignored
  must be fixed by correcting the call, not by loosening the model.
- `mdq-mcp` validates via `model_validate(args)` inside its handler
  (`scripts/mcp_servers/mdq/mdq_server.py`): do not re-route mdq through the shared registry as
  part of this issue unless a measured conflict appears.

## Acceptance Criteria
- `grep -n "register_model_validator(" scripts/` reports the three File servers plus
  `git_tools.py` and `web_search_tools.py`.
- A direct `POST /v1/call_tool` call of `git_pull` with `dry_run` set returns
  `is_error: true` with a `validation_error` outcome and one audit record; no subprocess runs.
- An undeclared argument on `search_web`/`browser_fetch` returns the same rejection shape.
- All previously green Git and web-search tests remain green; the full CI suite shows no new
  baseline-registered failures.
- The doc statements listed under Required Changes match the enforced behavior at HEAD, and
  `uv run python tools/check_docs_quality.py` and `uv run pytest tests/docs` pass.

## Testing Expectations
- New unit tests per server module asserting the rejection shape (unknown field, mistyped
  field) for at least one read tool and one write tool of each newly registered server.
- Regression run over `tests/mcp_servers/git/` and `tests/mcp_servers/web_search/` ordered and
  shuffled.
- Full CI suite (`uv run pytest -n logical -m "not repo_scan"`) with
  `tools/compare_test_baseline.py`; no new failures.

## Documentation Impact
- `docs/22_mcp/mcp_04_05_git.md`: restate the input-contract and audit sections after
  registration.
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`: correct the git-mcp `target_id` and
  `canonical_target` rows.
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`: correct the web-search input-contract
  claim.

## Out of Scope
- Registering mdq-mcp models in the shared registry.
- Any change to `_ACCEPTED_REMOTE_SCHEMES` or other Git security policy.
- Changing the published `inputSchema` content (schema generation already uses the models).
- Agent-side (`tools/`) behavior.

## Dependencies
- Precedent implementation: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
  and `implementations/done/20261203-164631_01_scripts_mcp_servers_tool_validators.py.md`
  define the registration pattern this issue extends.
- Filed from `plans/done/20261211-084333_gitreview007_git-tests-docs-sync.md` (row 8 findings);
  no dependency on its remaining rows.

## Unresolved Questions
- Whether the web-search docs claim (mcp_04_01:64) should be fixed by registering the models
  (recommended, same as Git) or by rewording the claim to "unknown arguments are ignored unless
  the handler reads them"; recommended: register, so discovery and enforcement agree.
- Whether `RepositoryStateMixin`-carrying write models should validate the carried
  `repository_state` payload shape at the boundary or keep it as an internal transport field.

## AI Implementation Instruction
Follow the filemcp001 registration pattern exactly: import-time
`register_model_validator(tool_name, Model)` calls from each server's `*_tools.py`; do not touch
`tool_validators.py` dispatch logic, do not add test-only seams, and keep the handwritten
`git_commit`/`git_push` validators intact. Update docs in the same cycle and run the docs quality
checker plus the affected test modules ordered and shuffled.

## Traceability
- **Workflow phase**: `python-code-review` finding during gitreview007 row 8 implementation
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: `implementations/20261211-131037_8_docs_22_mcp_mcp_04_05_git.md.md`
- **Generated at**: 20261212-172109
- **Related target files**: `scripts/mcp_servers/git/git_tools.py`, `scripts/mcp_servers/web_search/web_search_tools.py`, `scripts/mcp_servers/git/git_models.py`, `tests/mcp_servers/git/`, `tests/mcp_servers/web_search/`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
