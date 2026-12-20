## Goal
- Register the Git and web-search request models with the shared tool-argument registry, so a
  direct `POST /v1/call_tool` call rejects undeclared and mistyped arguments at the boundary
  instead of letting them reach the handler. Make `web_search_server.py` actually run that
  boundary check (today it never calls it), keep every delivered rejection outcome the existing
  suites pin, and restate the docs so the published schema and the enforced contract agree.

## Priority
Medium

## Scope
- **In-Scope**: registration of the ten Git request models and the two web-search request models;
  the missing boundary validation call in web-search-mcp; the git-mcp validation rejection text
  that carries the registered `validation_error` code; the three Git live-call tests that send an
  undeclared `dry_run` to `git_pull`; the shared-registry unit test whose `git_push` arguments omit
  a field the registered model requires; the web-search audit re-pins that query normalization and the
  new boundary rejection force; two new rejection-shape test modules; the `RepoPathMixin` docstring; the four stale doc
  statements the Issue lists plus the shared security-policy claim.
- **Out-of-Scope**: registering models for `mdq-mcp`, `shell-mcp`, `cicd-mcp`, `github-mcp`, or
  `rag-pipeline-mcp`; any change to `_ACCEPTED_REMOTE_SCHEMES` or other Git security policy; any
  change to the published `inputSchema` content; agent-side (`tools/`) behavior; `RepositoryState`
  payload validation (no request model carries it — see Design).
- **Dependencies**: the filemcp001 registration precedent and the gitreview007 row-8 doc
  correction, by id only; no ordering dependency on another Plan or Issue.
  - **Depends on**: none. The precedent plans are already in `plans/done/`; this Plan reuses their
    pattern, it does not wait for them.

## Background
`scripts/mcp_servers/tool_validators.py` exposes `register_validator` (handwritten) and
`register_model_validator` (model-based, added by the filemcp001 plan). At HEAD
`register_model_validator` is called only from `scripts/mcp_servers/file/read_tools.py:224`,
`scripts/mcp_servers/file/delete_tools.py:81`, and `scripts/mcp_servers/file/write_tools.py:121`.
Git registers only two handwritten validators (`git_commit`, `git_push` at
`scripts/mcp_servers/tool_validators.py:113,121`); no Git or web-search model is registered.
`docs/22_mcp/mcp_04_05_git.md:33,57` was corrected during gitreview007 row 8 to state the gap as
delivered behavior, while other docs still promise model-level rejection at the boundary.

## Problem
- `scripts/mcp_servers/git/git_server.py` calls `req.validate_args()` at `:422`, but no Git model
  is registered, so the call is a no-op for every Git tool except the two handwritten validators:
  an argument not declared in the model (e.g. `dry_run` sent to `git_pull`, which declares
  `preview_capability: none` at `scripts/mcp_servers/git/git_tools.py:190`) is ignored. The
  Stage-5 dry-run denial the compliance tests pin comes from the write pipeline, not from argument
  validation.
- `scripts/mcp_servers/web_search/web_search_server.py::call_tool` (`:336`) never calls
  `req.validate_args()` at all. Verified by probe: registering `SearchRequest` and
  `BrowserFetchRequest` changed no web-search test outcome — all 397 tests in
  `tests/mcp_servers/web_search/` stayed green with the registration injected. Registration alone
  is inert on this server; the boundary call is the missing half.
- `scripts/mcp_servers/web_search/web_search_service.py:90,193` construct
  `SearchRequest`/`BrowserFetchRequest` from explicit kwargs, so `extra="forbid"` only guards the
  kwargs mapping, not the incoming argument object.
- `scripts/mcp_servers/git/git_models.py::RepoPathMixin` (`:246`) claims in its docstring that the
  published schema and the handler enforce the same field set; the handler never instantiates the
  model, so the claim is false at the boundary.

## Reason for Change
The docs now carry both claims: `docs/22_mcp/mcp_04_05_git.md` states the gap, and
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md:64,97` plus
`docs/91_security/security_02_high-risk-tool-common-policy.md:88-93` promise registry-enforced
validation on the direct HTTP path. One of them must be retired. Enforcing is the security-side
answer for a write-capable server, and it is the same closure filemcp001 delivered for the File
servers.

## Implementation Intent
- Add an import-time `register_model_validator(tool_name, Model)` loop to `git_tools.py` and
  `web_search_tools.py`, in the shape `scripts/mcp_servers/file/read_tools.py:224` already uses.
- Add the boundary call `req.validate_args()` to `web_search_server.py::call_tool`, in the position
  and shape `scripts/mcp_servers/git/git_server.py:421-425` already uses: after the tool-availability gate, before the
  execution-context, dedup, and dispatch path, emitting `outcome="rejected"` with
  `error_code="validation_error"` and exactly one audit record.
- Keep the two handwritten Git validators, and render the git-mcp validation rejection text through
  the shared `_rejection_text()` helper so the response carries the registered code token the
  compliance suite reads.
- Correct the two Git live-call tests that send `dry_run` to `git_pull` by removing the undeclared
  argument from the call, not by loosening a model, and re-pin the web-search audit detail the
  validated-args write-back changes.
- Restate the affected doc statements as the enforced contract.

## Requirements
- `REQ-001`: the ten Git request models (`GitStatusRequest` .. `GitPushRequest`) are registered
  under their tool names at import time from `scripts/mcp_servers/git/git_tools.py`.
- `REQ-002`: `SearchRequest` and `BrowserFetchRequest` are registered under `search_web` and
  `browser_fetch` at import time from `scripts/mcp_servers/web_search/web_search_tools.py`.
- `REQ-003`: `scripts/mcp_servers/web_search/web_search_server.py::call_tool` runs
  `req.validate_args()` before the execution-context, dedup, and dispatch path, and a failed call
  returns `is_error: true` with HTTP 200, one audit record with `outcome="rejected"` and
  `error_code="validation_error"`, and no health or metrics movement.
- `REQ-004`: the git-mcp argument-validation rejection renders the registered `validation_error`
  code through `_rejection_text()`, so the rejection text keeps the `<code>: <detail>` contract the
  compliance suite's `reported_codes()` (`tests/mcp_servers/git/test_git_security_compliance.py:99`)
  reads.
- `REQ-005`: the handwritten `git_commit` and `git_push` validators keep their current behavior;
  a tool carrying both a handwritten validator and a registered model rejects the same calls it
  rejects today.
- `REQ-006`: every currently green Git and web-search test stays green; a test that relied on
  undeclared arguments being ignored is fixed by correcting the call it makes.
- `REQ-007`: `docs/22_mcp/mcp_04_05_git.md:33,57` and
  `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:64,97` describe the registered-model
  contract that now holds, and `docs/91_security/security_02_high-risk-tool-common-policy.md`
  names the servers whose route handlers run the registry check.
- `REQ-008`: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:50,58` describe the git-mcp
  `target_id`/`canonical_target` as the `path_identifier()` identity.
- `REQ-009`: the `RepoPathMixin` docstring in `scripts/mcp_servers/git/git_models.py` describes the
  boundary behavior the registration actually delivers.

## Implementation Target Files
**Freeze status**: Frozen (`rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze) — Initial validation ran on every row at Step 8b; the pre-freeze checks
(`tools/finalize_plan.py --apply`) and the overlap report
(`tools/check_plan_target_overlaps.py`: no overlap with another Frozen Plan) passed.)
Amended 2026-12-13 (fallout): added tests/mcp_servers/test_write_dangerous_audit.py — keeps the git case green after row 1 registration, the shared _prepare_server argument dict carried remote, which GitCheckoutRequest does not declare so the boundary refuses the call
Amended 2026-12-14 (fallout): added tests/mcp_servers/web_search/test_web_search_models.py — restore the real config-backed module state after the bounds test, the restore reload ran while ConfigLoader.load was still patched and left max_results_limit 9 on the module object, which made the new wire test read a bound the boundary does not validate against

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Modify | add the import-time `register_model_validator` loop for the ten Git request models | REQ-001, AC-1 | `scripts/mcp_servers/file/read_tools.py:224` precedent; no Git model registered today | `tests/mcp_servers/git/test_git_call_tool_validation.py`, `tests/mcp_servers/git/test_tools_endpoint.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify | render the argument-validation rejection through `_rejection_text()` so the code token reaches the response and the audit record keeps its shape | REQ-004, AC-2 | `scripts/mcp_servers/git/git_server.py:421-425` returns `f"Validation error: {exc}"`; the probe made `test_pull_implicit_target_denied` fail on `reported_codes()` | `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_mcp_git.py` | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | remove the undeclared `dry_run` argument from the three `git_pull` live-call tests and keep their denial codes pinned at the stage that produced them | REQ-006, AC-4 | HEAD re-probe (a pytest plugin injecting the ten registrations, no repository file modified): `test_pull_protected_branch_denied` (`:1891`) and `test_pull_implicit_target_denied` (`:2123`) are the only two Git failures; `test_pull_non_protected_branch_allowed` (`:1938`) stays green but asserts only the absence of `protected_branch_denied`, so it stops exercising the allow path until its `dry_run` is removed too | `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |
| `tests/mcp_servers/git/test_git_call_tool_validation.py` | Create | rejection-shape coverage for one Git read tool and one Git write tool: unknown field, mistyped field, no subprocess, one audit record | REQ-001, REQ-004, REQ-005, AC-2 | the file does not exist at HEAD (`ls tests/mcp_servers/git/`); `tests/mcp_servers/file/test_call_tool_validation.py` is the established shape for the File servers | `tests/mcp_servers/git/test_git_call_tool_validation.py` (this row) | Verified |
| `scripts/mcp_servers/git/git_models.py` | Modify | restate what `RepoPathMixin` enforces once its models are registered at the boundary; docstring text only, no field or model change | REQ-009, AC-5 | `scripts/mcp_servers/git/git_models.py:246-251` claims handler-side enforcement that does not exist today | `tests/mcp_servers/git/test_git_models.py` | Verified |
| `scripts/mcp_servers/web_search/web_search_tools.py` | Modify | add the import-time `register_model_validator` calls for `search_web` and `browser_fetch` | REQ-002, AC-1 | `scripts/mcp_servers/web_search/web_search_tools.py:24,46` already build both `inputSchema` values from the models | `tests/mcp_servers/web_search/test_web_search_tool_schema.py` | Verified |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | add the `req.validate_args()` boundary call with a `rejected`/`validation_error` emission, before the execution-context and dispatch path | REQ-003, AC-3 | `scripts/mcp_servers/web_search/web_search_server.py:336-376` never calls `validate_args()`; probe: registration alone left all 397 web-search tests green | `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py`, `tests/mcp_servers/web_search/test_web_search_health.py` | Verified |
| `tests/mcp_servers/web_search/test_web_search_audit.py` | Modify | re-pin `query_len` to the value the validated-args write-back produces, and re-pin the empty-query case's audit outcome from `error` to `rejected` now that the boundary refuses that call | REQ-003, REQ-006, AC-4 | HEAD probe with rows 6-7 applied (`uv run pytest tests/mcp_servers/web_search -q -p no:randomly`: 2 failures in 397): `test_audit_success_target_is_a_hash_and_detail_has_no_query_text` (`:176`) records `query_len` 6 because `SearchRequest` normalizes `"Python "` to `"Python"` and `CallToolRequest.validate_args()` writes the dump back to `req.args` (`scripts/mcp_servers/models.py:47-59`); `test_audit_emitted_on_validation_error` (`:213`) records `rejected` instead of `error` because the empty query is refused at the boundary instead of inside the service | `itself` | Verified |
| `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` | Create | rejection-shape coverage for `search_web` and `browser_fetch`: unknown field, mistyped field, config-bound violation, one audit record, health counters unmoved | REQ-002, REQ-003, AC-3 | the file does not exist at HEAD (`ls tests/mcp_servers/web_search/`); `scripts/mcp_servers/web_search/web_search_models.py:279-341` declares the bounds the boundary will now enforce | `itself` | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | restate `:33` and `:57` as the registered-model contract instead of the gap | REQ-007, AC-5 | `docs/22_mcp/mcp_04_05_git.md:57` states "no request model is registered for a Git tool" | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_quality.py` | Verified |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify | restate `:64` and `:97` so the claim cites the registered validator on `/v1/call_tool` | REQ-007, AC-5 | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:64` promises "unknown arguments are rejected" that the boundary does not perform today | `uv run pytest tests/mcp_servers/web_search/test_web_search_tool_schema.py -q`, `uv run python tools/check_docs_consistency.py --domain mcp` | Verified |
| `docs/91_security/security_02_high-risk-tool-common-policy.md` | Modify | scope the Direct HTTP path claim to the servers whose route handlers run the registry check, and record that web-search now runs it | REQ-007, AC-5 | `docs/91_security/security_02_high-risk-tool-common-policy.md:88-93` claims the registry runs in the route handler for every MCP server; `grep -ln validate_args scripts/mcp_servers/` lists only the file and git servers at HEAD | `uv run python tools/check_docs_quality.py`, `uv run pytest tests/docs -q` | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | correct the git-mcp `target_id` and `canonical_target` rows to the `path_identifier()` identity | REQ-008, AC-5 | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:50,58` versus `scripts/mcp_servers/audit.py::path_identifier()` and `docs/22_mcp/mcp_04_05_git.md:156` | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python .github/run_cited_adr_tests.py` | Verified |
| `tests/mcp_servers/test_mcp_tool_validators.py` | Modify | add the `branch` value `GitPushRequest` requires to `TestGitPushValidator::test_valid_args_pass`, and pin that `git_commit` and `git_push` keep their handwritten rejection text when the models are registered alongside them | REQ-005, REQ-006 | HEAD re-probe: `TestGitPushValidator::test_valid_args_pass` (`:157`) fails with `model GitPushRequest: invalid fields: branch` (`scripts/mcp_servers/git/git_models.py:354-362`) once `git_push` is registered; it was not in the original probe's `tests/mcp_servers/git/` scope | `itself` | Verified |
| `tests/mcp_servers/test_write_dangerous_audit.py` | Modify (fallout) | keeps the git case green after row 1 registration, the shared _prepare_server argument dict carried remote, which GitCheckoutRequest does not declare so the boundary refuses the call | REQ-001 / AC-1, AC-2 | GitCheckoutRequest in scripts/mcp_servers/git/git_models.py declares no remote field, while GitPullRequest and GitPushRequest default it to origin | itself, 14 passed | Verified |
| `tests/mcp_servers/web_search/test_web_search_models.py` | Modify (fallout) | restore the real config-backed module state after the bounds test, the restore reload ran while ConfigLoader.load was still patched and left max_results_limit 9 on the module object, which made the new wire test read a bound the boundary does not validate against | REQ-006 / AC-4 | the class registered at import time by web_search_tools.py is what tool_validators validates against, so a module reload under a patched loader cannot change the enforced bound | itself and `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py`, 76 passed in the previously failing order | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/tool_validators.py` | the registry, `register_model_validator`, and `validate_tool_args`, which returns `model.model_validate(args).model_dump()`; its dispatch logic is not modified | REQ-001, REQ-002 |
| `scripts/mcp_servers/models.py` | `CallToolRequest.validate_args()` writes the validated dump back to `self.args` (`:47-59`), which is why registration injects model defaults into what handlers and audit builders read | REQ-003, REQ-006 |
| `scripts/mcp_servers/git/git_models.py` | the ten request models and their bounds (`:270-362`); `GitPullRequest` (`:347`) has no `dry_run` field and requires `branch` | REQ-001, REQ-009 |
| `scripts/mcp_servers/web_search/web_search_models.py` | `SearchRequest` (`:279`, config-derived `max_results` bounds, `query` normalization) and `BrowserFetchRequest` (`:324`) | REQ-002, REQ-003 |
| `scripts/mcp_servers/file/read_tools.py` | the registration loop shape to copy (`:224`) | REQ-001, REQ-002 |
| `scripts/mcp_servers/file/read_server.py` | the boundary-call and rejection shape the File servers deliver (`:185`) | REQ-003 |
| `tests/mcp_servers/file/test_call_tool_validation.py` | the established rejection-shape test module to mirror | REQ-001, REQ-002, REQ-003 |
| `scripts/mcp_servers/execution_context.py` | `extract_execution_context` runs after the boundary check, and `resolve_execution_mode` reads `dry_run` from the validated arguments | REQ-003, REQ-006 |
| `scripts/shared/execution_mode.py` | a tool without a declared preview capability treats `dry_run` as an ordinary argument (`:27-41`) | REQ-006 |
| `scripts/mcp_servers/audit.py` | `path_identifier()` (`:127`) is the identity the docs must describe | REQ-008 |
| `docs/22_mcp/mcp_04_05_git.md` | row 156 states the identity `:33,57` must be reconciled with | REQ-007, REQ-008 |
| `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md` | the precedent plan for registration and rejection shape | REQ-001, REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `grep -n "register_model_validator(" scripts/` reports the three File
  servers plus `scripts/mcp_servers/git/git_tools.py` and
  `scripts/mcp_servers/web_search/web_search_tools.py`, and the Git loop covers all ten tool names
  in `scripts/mcp_servers/git/git_tools.py`'s `TOOL_LIST`.
- `AC-2` (REQ-001, REQ-004): a direct `POST /v1/call_tool` call of `git_pull` carrying `dry_run`
  returns `is_error: true` with HTTP 200, the response text carries the `validation_error` code
  token, exactly one audit record is written with `outcome="rejected"` and
  `error_code="validation_error"`, and no git subprocess runs.
- `AC-3` (REQ-002, REQ-003): an undeclared or mistyped argument on `search_web` or `browser_fetch`
  returns the same rejection shape through the web-search route, with one `rejected` audit record
  and no change to the health or metrics counters.
- `AC-4` (REQ-005, REQ-006): `tests/mcp_servers/git/` and `tests/mcp_servers/web_search/` are green
  ordered and shuffled, and the full suite reports no new failure against
  `tools/known_test_failures_baseline.txt`.
- `AC-5` (REQ-007, REQ-008, REQ-009): the four doc statements list in Scope match the enforced
  behavior at HEAD, and `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`, and `uv run pytest tests/docs` pass.

## Tests
- `REQ-001`, `REQ-004`: new `tests/mcp_servers/git/test_git_call_tool_validation.py` asserting, per
  `tests/mcp_servers/file/test_call_tool_validation.py`: an unknown field on `git_status` (read) is
  rejected; an unknown field and a mistyped `message` on `git_commit` (write) are rejected; a
  rejected call reaches neither the dedup ledger nor the service handler and still writes one audit
  record.
- `REQ-002`, `REQ-003`: new `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` asserting
  an unknown field on `search_web` and on `browser_fetch` is rejected with `is_error: true`, a
  `max_results` value above the configured bound is rejected at the boundary, and health/metrics
  counters do not move for a rejected call.
- `REQ-006`: regression over `tests/mcp_servers/git/`, `tests/mcp_servers/web_search/`, and
  `tests/mcp_servers/test_mcp_tool_validators.py`, ordered and shuffled; the three `git_pull`
  live-call tests keep their original denial codes after their arguments are corrected, so the
  Stage-5 denial coverage is not lost, and `tests/mcp_servers/web_search/test_web_search_audit.py`
  re-pins the two audit expectations the boundary changes (`query_len`, and the `rejected` outcome
  of an empty-query call) rather than deleting either assertion.
- `REQ-005`: a pin that `git_commit` and `git_push` rejections from the handwritten validators keep
  their current result text and codes when the models are also registered.
- Full CI: `uv run pytest tests/ -n logical -m "not repo_scan"` with
  `tools/compare_test_baseline.py`.

## Documentation Impact
Yes. `docs/22_mcp/mcp_04_05_git.md` (input contract and audit sections),
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (web-search input contract),
`docs/91_security/security_02_high-risk-tool-common-policy.md` (Direct HTTP path claim), and
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (git-mcp target identity) must be updated;
driven by `REQ-007` and `REQ-008`. Target docs are the ones `docs/00_index.md`'s
"Document References by Task" table names for the MCP server contract and audit-error tasks.

## Assumptions
- `register_model_validator` keeps its current signature and `validate_tool_args` keeps its
  field-name-only message (measured: `model GitPullRequest: invalid fields: dry_run`, no value
  echo), so no change to `scripts/mcp_servers/tool_validators.py` is needed.
- The validated-args write-back (`scripts/mcp_servers/models.py:57-59`) is the intended contract
  for every registered server, as filemcp001 delivered for the File servers.
- `git_pull` keeps `preview_capability: none` and `GitPullRequest` keeps no `dry_run` field; the
  Issue's example call (`dry_run` on `git_pull`) is an invalid call, not a feature request.
- The compiled service binaries `/opt/llm/bin/mcp_git` and `/opt/llm/bin/mcp_web_search` (see
  `deploy/build_binaries.sh`, `tools/manage_binaries.py`) are rebuilt and the services restarted
  after the change; no config toml changes are involved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `shell-mcp` and `cicd-mcp` should also run the boundary call: their handwritten validators `shell_run` and `trigger_workflow` are registered (`scripts/mcp_servers/tool_validators.py:129,138`) but `grep -ln validate_args scripts/mcp_servers/` shows no route handler in those servers calls it | No measurement of shell-mcp or cicd-mcp call sites beyond the grep | Resolve after this Plan lands: file a follow-up Issue for the inert-registry finding; out of this Plan's scope | False |
| UNK-02 | Whether the web-search audit `query_len`/`max_results` details should report the caller's raw value or the normalized validated value once the boundary runs | No product decision recorded; probe shows the dump normalizes (`"Python "` to `"Python"`, `max_results` default `5`) | Resolved with the recommended option at procedure-generation time: pin the normalized value (the value the provider actually receives), which is what `tests/mcp_servers/web_search/test_web_search_audit.py:176` then records as `query_len` 6 | False |
| UNK-03 | Whether the injected model defaults (`dry_run=False`, `max_entries`, `remote="origin"`, `ref="HEAD"`, `branch=""`) must appear in the audit `details_json` for Git write tools | Current Git audit details carry condition snapshots only | Resolved with the recommended option at procedure-generation time: no Git audit detail changes — the write-back normalizes no `repo_path` value (`RepoPathMixin` declares no normalizer, `scripts/mcp_servers/git/git_models.py:246-256`) and Git `details_json` carries condition snapshots, not arguments | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Modify | Medium: changes delivered argument validation for all ten Git tools | 4 | High (90% single author) | none for `deploy/deploy.sh` (rsynced); rebuild `mcp_git` and restart port 8014 |
| `scripts/mcp_servers/git/git_server.py` | Modify | Medium: one response-text branch in the write-capable route handler; size headroom 6221 B under the 32768 B gate | 10 | High (97% single author) | none for `deploy/deploy.sh` (rsynced); rebuild `mcp_git` and restart port 8014 |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Low: three live-call tests | 12 | High (100% single author) | none |
| `tests/mcp_servers/git/test_git_call_tool_validation.py` | Create | Low: new coverage | N/A (new) | N/A (new) | none |
| `scripts/mcp_servers/git/git_models.py` | Modify | Low: docstring only | 5 | High (95% single author) | none for `deploy/deploy.sh` (rsynced); rebuild `mcp_git` |
| `scripts/mcp_servers/web_search/web_search_tools.py` | Modify | Medium: registration for both web-search tools | 2 | High (90% single author) | none for `deploy/deploy.sh` (rsynced); rebuild `mcp_web_search` and restart port 8004 |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | High: new boundary branch in a route handler with audit, health, and metrics wiring; size headroom 11839 B | 6 | High (96% single author) | none for `deploy/deploy.sh` (rsynced); rebuild `mcp_web_search` and restart port 8004 |
| `tests/mcp_servers/web_search/test_web_search_audit.py` | Modify | Low: detail pins | 2 | High (100% single author) | none |
| `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` | Create | Low: new coverage | N/A (new) | N/A (new) | none |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Low: documentation | 14 | High (100% single author) | docs sync only |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify | Low: documentation | 13 | High (100% single author) | docs sync only |
| `docs/91_security/security_02_high-risk-tool-common-policy.md` | Modify | Low: documentation | 4 | High (100% single author) | docs sync only |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low: documentation | 20 | High (100% single author) | docs sync only |
| `tests/mcp_servers/test_mcp_tool_validators.py` | Modify | Low: one unit-test argument set and two pins | 3 | High (100% single author) | none |
| `tests/mcp_servers/test_write_dangerous_audit.py` | Modify | Low, one test module | N/A | N/A | none |
| `tests/mcp_servers/web_search/test_web_search_models.py` | Modify | Low, one test module in the same worker | N/A | N/A | none |

## Design
Grounded in the Step 5 analyses (architecture, dependency, historical, operational) and two
read-only probe runs that injected the proposed registration without modifying any repository file.

- Architecture. `lint-imports` reports 10 contracts kept at HEAD, and the change adds no new
  import edge: `git_tools.py` already imports the ten models from `git_models.py`, and
  `web_search_tools.py` already imports both web-search models to build the `inputSchema` values.
  `web_search_server.py` needs no new import for the boundary call, because it already imports
  `CallToolRequest` from `mcp_servers.models`. Registration flows upward from each server's
  `*_tools.py`, which is the constraint the `register_model_validator` docstring states
  (`scripts/mcp_servers/tool_validators.py:52-59`): the registry never imports a per-server model
  module. `scripts/mcp_servers/tool_validators.py` itself is not a target row — no mechanism change.
- Contract decision (correction to the Issue's Implementation Intent). Registering the web-search
  models is necessary but not sufficient: the probe (both models registered, no boundary call) left
  all 397 web-search tests green. `web_search_server.py::call_tool` must call `req.validate_args()`
  for the Issue's AC-3 to be reachable. Row 7 carries that call, and the measured blast radius of
  rows 6 and 7 together is 2 failures in 397 (HEAD probe, both rows applied in the working tree and
  then reverted): the `query_len` pin and the audit outcome of an empty-query call, both in
  `tests/mcp_servers/web_search/test_web_search_audit.py` and both carried by row 8.
- Measured Git blast radius. With the ten models registered through the probe, 2 of 581
  `tests/mcp_servers/git/` tests fail, both in
  `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization`:
  `test_pull_protected_branch_denied` (it sends `dry_run: False` to `git_pull`, which
  `GitPullRequest` at `scripts/mcp_servers/git/git_models.py:347` does not declare, so the call is
  now rejected before the protected-branch check) and `test_pull_implicit_target_denied` (it
  expects the `validation_error` code token in the result text, but
  `scripts/mcp_servers/git/git_server.py:425` renders `f"Validation error: {exc}"`, whose tokens do
  not include `validation_error`). Rows 2 and 3 are the pair that closes this: the rejection text
  goes through `_rejection_text("validation_error", ...)`, and the two tests drop the undeclared
  argument and keep their original denial codes. A re-probe at HEAD (plugin injection over
  `tests/mcp_servers/git/`, `tests/mcp_servers/web_search/`, and
  `tests/mcp_servers/test_mcp_tool_validators.py`: 3 failures in 1002 tests) adds a third
  failure the first probe did not cover:
  `tests/mcp_servers/test_mcp_tool_validators.py::TestGitPushValidator::test_valid_args_pass`
  calls `validate_tool_args("git_push", {"repo_path": "/repo", "remote": "origin"})` and now
  raises for the missing `branch`, so that file is row 14. The re-probe also shows a third
  `git_pull` live-call test, `test_pull_non_protected_branch_allowed` (`:1938`), keeps sending
  the undeclared `dry_run`: it stays green only because it asserts the absence of
  `protected_branch_denied`, which a validation rejection also satisfies, so it no longer covers
  the allow path and row 3 corrects it as well.
- Defaults and normalization reach the handler. `CallToolRequest.validate_args()` writes the
  validated dump back (`scripts/mcp_servers/models.py:57-59`). Probe results: `git_commit` args
  gain `dry_run: False`; `search_web` args gain `max_results` (the configured default) and the
  query is trimmed (`"Python "` to `"Python"`, so the audit `query_len` for that call becomes 6);
  `browser_fetch` args gain `max_response_kb: None`. `resolve_execution_mode`
  (`scripts/shared/execution_mode.py:27-41`) then sees the injected `dry_run` value on the four
  tools that declare `preview_capability: "dry_run"` (`git_add`, `git_commit`, `git_checkout`,
  `git_push`) and returns `applied` for `dry_run=False`, which is the current behavior.
- Bounds move to the boundary for web-search. `SearchRequest.max_results` bounds are read from the
  module config singleton at import time, so a caller value above the bound is now rejected before
  dispatch instead of inside `web_search_service.py`. The rejection outcome must stay
  `rejected`/`validation_error` with no health or metrics movement, which is what
  `tests/mcp_servers/web_search/test_web_search_health.py::TestRejectionsLeaveHealthUnchanged`
  already pins for service-level rejections and what row 9 re-pins at the boundary.
- Not affected. `scripts/mcp_servers/mdq/`, `scripts/mcp_servers/shell/`, `scripts/mcp_servers/
  cicd/`, `scripts/mcp_servers/github/`, and `scripts/mcp_servers/rag_pipeline/` keep their current
  validation paths (mdq validates inside its handler). `scripts/mcp_servers/execution_context.py`,
  `scripts/shared/execution_mode.py`, `scripts/mcp_servers/dispatch.py`, and
  `scripts/mcp_servers/audit.py` are not modified; the Git audit identity (`path_identifier()`) is
  unchanged, only its documentation is corrected. `RepositoryStateMixin` (`scripts/mcp_servers/
  git/git_models.py:259`) is defined but used by no model, and `RepositoryState` is a frozen
  dataclass (`scripts/mcp_servers/git/repository_state.py:42`), not a pydantic model: the Issue's
  second Unresolved Question has no boundary payload to validate at HEAD, so it is closed as moot
  rather than carried as scope.
- Validation quality baseline (Step 5): `radon cc` over the four source targets reports every
  `git_models.py` symbol at A and `web_search_server.py::call_tool` as the highest-complexity
  symbol (B, score 8); row 7 adds one branch to that function, so the Plan records B(8) as the
  baseline to compare against after the change. `vulture --min-confidence 80` reported no finding
  and `bandit -c pyproject.toml` reported no finding on these files. The diff-cover baseline is
  `N/A: no changed lines before implementation`; the implementation diff must reach the 90%
  threshold of `rules/toolchain.md` section 7.
- Operational dependency. git-mcp is configured at `http://127.0.0.1:8014` and web-search-mcp at
  `http://127.0.0.1:8004` (`config/agent.toml` `[mcp_servers.git]`, `[mcp_servers.web_search]`);
  neither listens at analysis time (`ss -ltnp 'sport >= :8000 and sport <= :8010'` reported only
  8006). Both run as compiled binaries (`/opt/llm/bin/mcp_git`, `/opt/llm/bin/mcp_web_search`,
  whose `.build-info.json` records the source module), so delivery requires a rebuild through
  `deploy/build_binaries.sh`/`tools/manage_binaries.py` and a service restart, not only the
  `rsync` of `scripts/`.
- No release unit is declared: each Phase lands as a whole and passes the validation gates on its
  own. The Git registration row would leave tests red on its own, so rows 1-5 and 14 are one
  commit,
  and the web-search registration row is inert without the boundary call, so rows 6-9 are one
  commit.

## Implementation steps
1. **Phase 1: Git boundary (rows 1-5, 14)**
   - [ ] Add the import-time `register_model_validator` loop for the ten Git tool names and models
      (REQ-001; `scripts/mcp_servers/git/git_tools.py`)
   - [ ] Render the argument-validation rejection through `_rejection_text("validation_error", ...)`
      while keeping the existing detail text (REQ-004; `scripts/mcp_servers/git/git_server.py`)
   - [ ] Remove the undeclared `dry_run` argument from the three `git_pull` live-call tests and keep
      their `protected_branch_denied` / `validation_error` codes pinned (REQ-006;
      `tests/mcp_servers/git/test_git_security_compliance.py`)
   - [ ] Add the `branch` value the registered `GitPushRequest` requires to the registry unit test,
      and pin the handwritten `git_commit`/`git_push` rejection texts (REQ-005, REQ-006;
      `tests/mcp_servers/test_mcp_tool_validators.py`, row 14)
   - [ ] Add the rejection-shape module for one Git read tool and one Git write tool, including the
      handwritten-validator pins (REQ-001, REQ-004, REQ-005;
      `tests/mcp_servers/git/test_git_call_tool_validation.py`)
   - [ ] Restate the `RepoPathMixin` docstring as enforced boundary behavior (REQ-009;
      `scripts/mcp_servers/git/git_models.py`)
   - [ ] Modify (fallout) (REQ-001; `tests/mcp_servers/test_write_dangerous_audit.py`) — amendment 2026-12-13
2. **Phase 2: web-search boundary (rows 6-9)**
   - [ ] Register `search_web` and `browser_fetch` with their request models (REQ-002;
      `scripts/mcp_servers/web_search/web_search_tools.py`)
   - [ ] Add the `req.validate_args()` call after the availability gate and before
      `extract_execution_context`, emitting `outcome="rejected"`, `error_code="validation_error"`,
      and one audit record from the existing guard (REQ-003;
      `scripts/mcp_servers/web_search/web_search_server.py`)
   - [ ] Re-pin the `search_web` audit `query_len` and `max_results` details to the validated-args
      values and keep the no-query-text redaction assertion (REQ-003, REQ-006;
      `tests/mcp_servers/web_search/test_web_search_audit.py`)
   - [ ] Add the rejection-shape module for `search_web` and `browser_fetch`, including the
      health/metrics-unchanged assertion and the config-bound case (REQ-002, REQ-003;
      `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py`)
   - [ ] Modify (fallout) (REQ-006; `tests/mcp_servers/web_search/test_web_search_models.py`) — amendment 2026-12-14
3. **Phase 3: documentation (rows 10-13)**
   - [ ] Restate the Git input-contract sections as the registered-model contract (REQ-007;
      `docs/22_mcp/mcp_04_05_git.md`)
   - [ ] Restate the web-search input-contract claims to cite the registered validator (REQ-007;
      `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`)
   - [ ] Scope the Direct HTTP path claim to the servers that run the registry check and record
      that web-search now runs it (REQ-007;
      `docs/91_security/security_02_high-risk-tool-common-policy.md`)
   - [ ] Correct the git-mcp `target_id`/`canonical_target` rows to the `path_identifier()`
      identity (REQ-008; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`)
4. **Phase 4: deployment and verification (no target row)**
   - [ ] Rebuild `mcp_git` and `mcp_web_search` and restart ports 8014 and 8004, then confirm a
      `dry_run`-carrying `git_pull` call and an unknown-field `search_web` call are rejected with
      `validation_error` against the running services (REQ-001, REQ-002, REQ-003)
   - [ ] Run the full validation sequence and the baseline comparison (REQ-006; see
      `Validation plan`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Integration | `uv run pytest tests/mcp_servers/git -n logical -m "not repo_scan"` | all Git tests green after rows 1-4 land (probe measured 2 reds before row 2 and row 3 land) |
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py tests/mcp_servers/git/test_mcp_git.py` | rejection text carries `validation_error`; one audit record per rejected call |
| `tests/mcp_servers/test_mcp_tool_validators.py` | Unit | `uv run pytest tests/mcp_servers/test_mcp_tool_validators.py -q` | all green once row 14 corrects the `git_push` case |
| `scripts/mcp_servers/web_search/web_search_server.py` | Integration | `uv run pytest tests/mcp_servers/web_search -n logical` | 397+ tests green; rejected call leaves health and metrics counters unchanged |
| `tests/mcp_servers/git/test_git_call_tool_validation.py`, `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_call_tool_validation.py tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` | new rejection-shape coverage passes, ordered and shuffled |
| whole diff | Static | `uv run ruff format --check <changed files>`, `uv run ruff check <changed files>`, `uv run mypy --no-namespace-packages scripts/ tests/ tools`, `uv run lint-imports`, `uv run bandit -q -c pyproject.toml scripts/` | no new finding; 10 import contracts kept |
| whole diff | Coverage | `uv run pytest tests/ -n logical --cov=scripts`; `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | new boundary branches covered; threshold met |
| whole suite | Regression | `uv run pytest tests/ -n logical -m "not repo_scan"` then `uv run python tools/compare_test_baseline.py` | no new failure outside `tools/known_test_failures_baseline.txt` |
| docs rows | Consistency | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run pytest tests/docs` | pass |
| whole change | Gate entry point | `uv run python tools/run_validation_gates.py` | all applicable gates pass |
| deployment | Service | `bash deploy/deploy.sh`, `bash deploy/build_binaries.sh`, `bash deploy/setup_services.sh`, then a live `POST /v1/call_tool` probe on 8014 and 8004 | rebuilt binaries report the rejections |

## Risks
- **Risk**: the validated-args write-back injects model defaults (`dry_run=False`, `max_entries`,
  `remote="origin"`, `ref="HEAD"`, `branch=""`, `max_response_kb=None`) into what handlers and audit
  builders read → **Mitigation**: Phase 1 and Phase 2 pin the post-validation argument set and the
  audit record shape for one read and one write tool of each server before any other change lands.
- **Risk**: query normalization changes the web-search audit `query_len` value that
  `tests/mcp_servers/web_search/test_web_search_audit.py:176` pins → **Mitigation**: re-pin
  deliberately in row 8 to the normalized value the provider receives, and keep the redaction
  assertion that no query text appears in the record.
- **Risk**: a web-search call the service rejected today (`query: ""`) is refused at the boundary
  instead, so its audit `outcome` moves from `error` to `rejected` → **Mitigation**: row 8 re-pins
  `tests/mcp_servers/web_search/test_web_search_audit.py::TestAuditAlwaysFires::test_audit_emitted_on_validation_error`
  deliberately to the `rejected` outcome the boundary produces, which is the outcome
  `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` already records for a call refused before
  execution (git-mcp records the same `rejected`/`validation_error` pair today), and the
  `error_code` stays `validation_error`.
- **Risk**: `SearchRequest` config-derived bounds move rejection from the service to the boundary,
  which could move a health or metrics counter that a rejection must not move → **Mitigation**: row
  9 asserts the counters are unchanged for a boundary rejection, mirroring
  `tests/mcp_servers/web_search/test_web_search_health.py::TestRejectionsLeaveHealthUnchanged`.
- **Risk**: changing the git-mcp rejection text could break a client or test that matches the
  current `Validation error: ` prefix → **Mitigation**: keep the detail text and add the code token
  through `_rejection_text()`; grep the suite for the prefix before landing, and run the whole Git
  module suite (581 tests) ordered and shuffled.
- **Risk**: correcting the three `git_pull` tests could silently drop Stage-5 denial coverage →
  **Mitigation**: each test keeps asserting its original denial code (`protected_branch_denied`,
  `validation_error`) after the undeclared argument is removed, so the pipeline denial is still
  exercised, and `test_pull_non_protected_branch_allowed` still reaches the dispatch path.
- **Risk**: `web_search_server.py::call_tool` is already the highest-complexity symbol in the
  module (radon B, 8) and row 7 adds a branch → **Mitigation**: reuse the existing guard and
  rejection helper rather than a new helper; re-run `radon cc` after the change and record the
  score; do not extract the dispatch classification in this Plan.
- **Risk**: the shared security-policy doc overstates registry coverage for the servers this Plan
  does not touch (`shell-mcp`, `cicd-mcp`, `github-mcp`, `mdq-mcp`, `rag-pipeline-mcp`) →
  **Mitigation**: row 12 scopes the claim to the servers whose route handlers run
  `validate_args()`, and UNK-01 records the inert-registry finding as a follow-up Issue.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Git boundary (rows 1-5, 14) | Completed | — | 20261213-233539 | row 4 module created as `tests/mcp_servers/git/test_git_call_tool_validation.py`. The frozen path `test_call_tool_validation.py` collides with `tests/mcp_servers/file/test_call_tool_validation.py` because `tests/mcp_servers/` is not a package, so pytest resolves both to one module name and collection fails; the basename was made unique. Steps 1-3, 5, and 6 completed per member, procedures archived. Fallout amendment 2026-12-13, class fallout, tests/mcp_servers/test_write_dangerous_audit.py, recorded for the git case that row 1 registration breaks. |
| 2 | Phase 2: web-search boundary (rows 6-9) | Completed | 20261214-003618 | 20261214-003618 | Post-batch fix. The first end-of-batch full run failed `TestWebSearchCallToolUnknownField.test_max_results_above_the_configured_limit` with HTTP 502, meaning the boundary accepted the value and a provider was reached. The cause is the restore reload in `tests/mcp_servers/web_search/test_web_search_models.py`, which ran while ConfigLoader.load was still monkeypatched and left max_results_limit 9 on the module object for the rest of the worker, while tool_validators still validates against the class registered at first import, so the bound the test read was not the bound the boundary enforced. Fixed the restore order there, recorded as the fallout amendment 2026-12-14, and added a dispatch stub to `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` so a wrongly accepted call fails as an assertion instead of a real provider call. Green alone (6 passed), in the previously failing order (76 passed), and across tests/mcp_servers/web_search ordered and shuffled (403 passed). Re-run full suite 19775 passed / 10 skipped, no failures, so the earlier unattributed `test_b04_concurrent_writes_no_corruption` did not recur. |
| 3 | Phase 3: documentation (rows 10-13) | Completed | — | 20261213-233539 | Steps 1-3, 5, and 6 completed per member, procedures archived. End-of-batch full suite 19636 passed / 1 skipped, diff-cover 100 percent on the 12 changed scripts lines. The first full run reported one unattributed failure, tests/integration/test_session_sqlite.py::test_b04_concurrent_writes_no_corruption, load-dependent flaky and not in tools/known_test_failures_baseline.txt, green in two later runs, no rollback. |
| 4 | Phase 4: deployment and verification | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| WI-001 | 4 | Follow-up Issue (recommended) | Proposed | repo owner | — |
| implementations/20261213-193355_01_scripts_mcp_servers_git_git_tools.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-193355_02_scripts_mcp_servers_git_git_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-193355_03_tests_mcp_servers_git_test_git_security_compliance.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-193355_05_scripts_mcp_servers_git_git_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-193355_06_scripts_mcp_servers_web_search_web_search_tools.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-193355_07_scripts_mcp_servers_web_search_web_search_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-193355_08_tests_mcp_servers_web_search_test_web_search_audit.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-193355_10_docs_22_mcp_mcp_04_05_git.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-193355_11_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-193355_12_docs_91_security_security_02_high-risk-tool-common-policy.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-193355_13_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-193355_14_tests_mcp_servers_test_mcp_tool_validators.py.md | 1 | Procedure | Completed | — | — |

WI-001 is the UNK-01 recommendation: file a separate Issue for the inert registry entries
`shell_run` and `trigger_workflow`, whose servers never call `req.validate_args()`. It is proposed,
not created by this Plan.

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-144240
- **Evidence revision**: 4895d1cd23e5299222abb3d803e410f764ffb2ec
- **Related target files**: `scripts/mcp_servers/git/git_tools.py`, `scripts/mcp_servers/git/git_server.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_git_call_tool_validation.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/web_search/web_search_tools.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `tests/mcp_servers/web_search/test_web_search_audit.py`, `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, `docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `tests/mcp_servers/test_mcp_tool_validators.py`, `tests/mcp_servers/test_write_dangerous_audit.py`, `tests/mcp_servers/web_search/test_web_search_models.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` row 1 and `Implementation Intent` row 1; probe registration run over `tests/mcp_servers/git/` | `scripts/mcp_servers/git/git_tools.py` | 1 | AC-1 | `tests/mcp_servers/git/test_git_call_tool_validation.py`, `tests/mcp_servers/git/test_tools_endpoint.py` | Explicit in issue |
| REQ-004 | Probe failure of `test_pull_implicit_target_denied`; `scripts/mcp_servers/git/git_server.py:421-425` renders no code token | `scripts/mcp_servers/git/git_server.py` | 1 | AC-2 | `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_mcp_git.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Constraints` row 3 and `Acceptance Criteria` row 4 | `tests/mcp_servers/git/test_git_security_compliance.py` | 1 | AC-4 | `tests/mcp_servers/git/test_git_security_compliance.py` | Explicit in issue |
| REQ-001 | Issue `Required Changes` row 1 and `Implementation Intent` row 1; probe registration run over `tests/mcp_servers/git/` | `tests/mcp_servers/git/test_git_call_tool_validation.py` | 1 | AC-2 | `tests/mcp_servers/git/test_git_call_tool_validation.py` | Explicit in issue |
| REQ-004 | Probe failure of `test_pull_implicit_target_denied`; `scripts/mcp_servers/git/git_server.py:421-425` renders no code token | `tests/mcp_servers/git/test_git_call_tool_validation.py` | 1 | AC-2 | `tests/mcp_servers/git/test_git_call_tool_validation.py` | Derived from confirmed evidence |
| REQ-005 | Issue `Constraints` row 2; `scripts/mcp_servers/tool_validators.py:113,121` | `tests/mcp_servers/git/test_git_call_tool_validation.py` | 1 | AC-2 | `tests/mcp_servers/git/test_git_call_tool_validation.py` | Explicit in issue |
| REQ-005 | HEAD re-probe: `TestGitPushValidator::test_valid_args_pass` raises once `git_push` is registered | `tests/mcp_servers/test_mcp_tool_validators.py` | 1 | AC-4 | `tests/mcp_servers/test_mcp_tool_validators.py` | Derived from confirmed evidence |
| REQ-006 | HEAD re-probe: the same unit test is currently green only because no Git model is registered | `tests/mcp_servers/test_mcp_tool_validators.py` | 1 | AC-4 | `tests/mcp_servers/test_mcp_tool_validators.py` | Derived from confirmed evidence |
| REQ-009 | Issue `Required Changes` row 7; `scripts/mcp_servers/git/git_models.py:246-251` | `scripts/mcp_servers/git/git_models.py` | 1 | AC-5 | `tests/mcp_servers/git/test_git_models.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` row 2; probe showing registration is inert without a boundary call | `scripts/mcp_servers/web_search/web_search_tools.py` | 2 | AC-1 | `tests/mcp_servers/web_search/test_web_search_tool_schema.py` | Confirmed by repository evidence |
| REQ-003 | Plan verification correction: `scripts/mcp_servers/web_search/web_search_server.py:336-376` never calls `validate_args()`; Issue `Acceptance Criteria` row 3 | `scripts/mcp_servers/web_search/web_search_server.py` | 2 | AC-3 | `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py`, `tests/mcp_servers/web_search/test_web_search_health.py` | Derived from confirmed evidence |
| REQ-003 | Plan verification correction: `scripts/mcp_servers/web_search/web_search_server.py:336-376` never calls `validate_args()`; Issue `Acceptance Criteria` row 3 | `tests/mcp_servers/web_search/test_web_search_audit.py` | 2 | AC-4 | `tests/mcp_servers/web_search/test_web_search_audit.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Constraints` row 3 and `Acceptance Criteria` row 4 | `tests/mcp_servers/web_search/test_web_search_audit.py` | 2 | AC-4 | `tests/mcp_servers/web_search/test_web_search_audit.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` row 2; probe showing registration is inert without a boundary call | `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` | 2 | AC-3 | `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` | Confirmed by repository evidence |
| REQ-003 | Plan verification correction: `scripts/mcp_servers/web_search/web_search_server.py:336-376` never calls `validate_args()`; Issue `Acceptance Criteria` row 3 | `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` | 2 | AC-3 | `tests/mcp_servers/web_search/test_web_search_call_tool_validation.py` | Derived from confirmed evidence |
| REQ-007 | Issue `Required Changes` rows 3-4; `docs/91_security/security_02_high-risk-tool-common-policy.md:88-93` measured against `grep -ln validate_args scripts/mcp_servers/` | `docs/22_mcp/mcp_04_05_git.md` | 3 | AC-5 | `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` rows 3-4; `docs/91_security/security_02_high-risk-tool-common-policy.md:88-93` measured against `grep -ln validate_args scripts/mcp_servers/` | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 3 | AC-5 | `tests/mcp_servers/web_search/test_web_search_tool_schema.py` | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` rows 3-4; `docs/91_security/security_02_high-risk-tool-common-policy.md:88-93` measured against `grep -ln validate_args scripts/mcp_servers/` | `docs/91_security/security_02_high-risk-tool-common-policy.md` | 3 | AC-5 | `uv run python tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-008 | Issue `Required Changes` row 5; `scripts/mcp_servers/audit.py::path_identifier()` and `docs/22_mcp/mcp_04_05_git.md:156` | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 3 | AC-5 | `uv run python .github/run_cited_adr_tests.py` | Explicit in issue |
| REQ-001 | Amendment 2026-12-13: keeps the git case green after row 1 registration, the shared _prepare_server argument dict carried remote, which GitCheckoutRequest does not declare so the boundary refuses the call | tests/mcp_servers/test_write_dangerous_audit.py | Phase 1 | AC-1, AC-2 | itself, 14 passed | Confirmed by repository evidence |
| REQ-006 | Amendment 2026-12-14: restore the real config-backed module state after the bounds test, the restore reload ran while ConfigLoader.load was still patched and left max_results_limit 9 on the module object, which made the new wire test read a bound the boundary does not validate against | tests/mcp_servers/web_search/test_web_search_models.py | Phase 2 | AC-4 | itself and tests/mcp_servers/web_search/test_web_search_call_tool_validation.py, 76 passed in the previously failing order | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-193355 -->
