## Goal
- Make each File Tool request model the single validation authority over direct `POST /v1/call_tool`: validate the whole argument object through a shared tool-name-to-request-model registry in the common pre-dispatch path before the route handler, then bring the security, routing, schema-export, and File server documentation into agreement with the tested wire contract.

## Priority
High

## Scope
- **In-Scope**: the shared name-to-request-model registry for File Tools; wire-level `model_validate(args)` in `CallToolRequest.validate_args()`, the shared validation step each File server route handler runs before the dispatch call; the validated argument data handed to handlers as a validated dump written back to the request; direct-HTTP contract tests for every File Tool including nested unknown fields; the documentation update describing the final enforcement boundary.
- **Out-of-Scope**: regenerating or modifying the combined `22_mcp_all` document; non-File MCP servers' request validation; changes to approval, dedup, or audit behavior beyond ordering validation first (per the Issue).
- **Dependencies**: none blocking; this Plan runs first of the File MCP set. Serialization note only: Plan `filemcp002`, Plan `filemcp004`, and Plan `filemcp005` edit the same File server catalog documents (`docs/22_mcp/mcp_04_01_*` and `docs/22_mcp/mcp_04_02_*`), so their document edits must be serialized or rebased; this Plan does not wait for them.
  - **Depends on**: N/A: none; the sibling File MCP Plans (filemcp002, filemcp004, filemcp005) share target documentation files only, and the serial cycle order (this Plan first) resolves that.

## Background
Evidence verified against current source on 2026-12-03 (Step 2):

- `StrictRequestModel` (`extra="forbid"`) and `build_input_schema()` exist in `scripts/mcp_servers/request_contract.py` (lines 34, 44); every File request model derives from it (8 request models in `read_models.py` serving 9 tool names — `list_directory` and `list_directory_with_sizes` share `ListDirectoryRequest`; 4 request models plus `EditOperation` in `write_models.py`; 2 in `delete_models.py`).
- `CallToolRequest.args` in `scripts/mcp_servers/models.py` is an untyped `dict[str, Any]` (line 35); `validate_args()` (line 46) calls `validate_tool_args()` in `scripts/mcp_servers/tool_validators.py` (line 43), which runs only handwritten per-tool validators — registered: `git_commit`, `git_push`, `trigger_workflow`, `shell_run`; no File tool is registered.
- The File service handlers build request models from selected keys (for example `path=args["path"]`, `dry_run=args.get("dry_run", False)` in `read_service.py`, `write_service.py`, `delete_service.py`), so an unknown top-level key never reaches `model_validate()` and is silently ignored. `tests/mcp_servers/file/test_file_schema_consistency.py` states this in its own docstring: the wire path cannot carry the strict-base assertion; rejection is asserted only at the model boundary.
- Nested unknown fields: nested models such as `EditOperation` are strict, and a nested dict passed through unchanged is rejected at model construction; no direct-HTTP test proves it today (`tests/mcp_servers/file/test_call_tool_validation.py` covers only the disabled-tool gate and validator behavior; verified 2026-12-03).
- `docs/91_security/security_02_high-risk-tool-common-policy.md` "Argument validation" (lines 83-90) attributes schema validation of all tool arguments to the Agent-side `agent/tool_arg_validator.py::validate_tool_arguments()`, which rejects extra fields against `inputSchema` — that path is the Agent preparation path, not the direct MCP HTTP path; for File tools the two paths disagree, so the section overstates wire-level enforcement at the MCP server boundary.
- Existing tests pin the single schema source (`test_file_schema_consistency.py` Group 1) but the wire contract itself is unpinned for File tools.
- Step 3a correction (2026-12-03): `validate_args()` is not invoked at request parse time; `models.py` (lines 46-53) states Pydantic does not call it automatically. It is called explicitly inside each file server's route handler, after the tool-enable gate and before execution-context extraction and the dispatch call (`scripts/mcp_servers/file/read_server.py:185`, `scripts/mcp_servers/file/write_server.py:223`, `scripts/mcp_servers/file/delete_server.py:244`). Its `ValueError` is caught by the handler and answered as `CallToolResponse` with `is_error=True` and result `Validation error: {e}` (e.g. `scripts/mcp_servers/file/read_server.py:186-187`); this is the wire failure shape, not FastAPI request-validation (HTTP 422). Dedup acquisition happens inside the dispatch call (`scripts/mcp_servers/dispatch.py` `_acquire_dedup`), so the validator runs before it.

## Problem
A caller using the direct HTTP route can send arguments the discovery schema forbids and still get a successful call, so the documented and discovered contract differs from the wire contract, and unvalidated keys bypass the point where approval, durable dedup acquisition, and service execution should be gated by a full validation. The security documentation currently describes stricter behavior than the MCP servers actually enforce.

## Reason for Change
Security-relevant: the write and delete tools accept inputs the schema says are rejected. Code and documentation must be fixed together to avoid an intermediate state where they disagree. Priority High: public API behavior of write and delete tools.

## Implementation Intent
Make each File Tool request model the single validation authority for discovery and execution. Validate the entire argument object in `CallToolRequest.validate_args()`, which each File server route handler calls before the dispatch call that acquires durable dedup, so a rejected call never reaches dedup acquisition or a service handler, and hand handlers the validated data (a validated dump written back to the request, so services need no change). Keep handwritten validators only for constraints a request model cannot express. Preserve existing valid calls and dry-run behavior. Then describe one uniform contract across discovery, Agent preparation, and direct HTTP calls without weakening authorization, approval, dedup, or fail-closed behavior.

## Requirements
- `REQ-001`: A shared File Tool name-to-request-model registry exists, and the common pre-dispatch validation path runs `model_validate(args)` for every File Tool, rejecting unknown top-level and nested arguments over direct HTTP.
- `REQ-002`: Validation failure for a File Tool occurs before durable dedup acquisition and before the service handler runs: each route handler calls `req.validate_args()` before the dispatch call in which dedup acquisition happens (`scripts/mcp_servers/file/read_server.py:185`, `scripts/mcp_servers/file/write_server.py:223`, `scripts/mcp_servers/file/delete_server.py:244`, `scripts/mcp_servers/dispatch.py` `_acquire_dedup`; checked in Step 3a), and validation remains before Agent-side approval in the Agent path (`scripts/agent/tool_preparation.py` runs `validate_tool_arguments()` before `run_approval_checks()`).
- `REQ-003`: Handlers receive validated model data — the validated dump is written back to the request `args` so the service layer sees exactly the validated contract.
- `REQ-004`: Existing valid File calls, defaults, and dry-run behavior are unchanged; non-File servers are unaffected.
- `REQ-005`: Direct-HTTP contract tests cover every File Tool, including nested unknown fields, and prove a rejected call does not reach dedup acquisition or the service handlers.
- `REQ-006`: The high-risk security policy, dispatch and routing, schema-export policy, and the two File server catalog documents describe the actual enforcement boundary and failure behavior, not behavior that tests cannot prove.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b, 2026-12-03: all 13 rows `Verified`; `finalize_plan.py` pre-freeze checks passed; every row exists, requires modification, carries evidence from Step 2/3, and links to a Plan requirement).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/tool_validators.py` | Modify | Add model-based validator support to the shared registry (a name-to-request-model lookup plus a registration helper) so File tools can be validated through their request models on `POST /v1/call_tool` | REQ-001, AC-1, AC-2 | Registry runs only handwritten validators; registered tools are `git_commit`, `git_push`, `trigger_workflow`, `shell_run` (`tool_validators.py:76-101`); no File tool registered; unregistered names are skipped (checked in Step 2) | `tests/mcp_servers/test_mcp_tool_validators.py` | Verified |
| `scripts/mcp_servers/file/read_tools.py` | Modify | Register the 9 File read tool names against their request models at module import, reusing the mapping the schema export already has | REQ-001, AC-1, AC-4 | `TOOL_LIST` has 9 entries (`read_tools.py:38-184`) built from 8 request models via `build_input_schema()`: `list_directory` and `list_directory_with_sizes` share `ListDirectoryRequest` (checked in Step 3a) | `tests/mcp_servers/file/test_call_tool_validation.py` | Verified |
| `scripts/mcp_servers/file/write_tools.py` | Modify | Register the 4 File write tool names against their request models, including the nested `EditOperation` definition | REQ-001, AC-1, AC-4 | `TOOL_LIST` has 4 entries (`scripts/mcp_servers/file/write_tools.py:28-84`) built from `write_models.py` models via `build_input_schema()`; `EditOperation` is a `StrictRequestModel` (`scripts/mcp_servers/file/write_models.py:79`) reached through `EditFileRequest.edits` (line 97) (checked in Step 3a) | `tests/mcp_servers/file/test_call_tool_validation.py` | Verified |
| `scripts/mcp_servers/file/delete_tools.py` | Modify | Register the 2 File delete tool names against their request models | REQ-001, AC-1, AC-4 | `TOOL_LIST` schemas derived from `delete_models.py` models via `build_input_schema()` (checked in Step 2) | `tests/mcp_servers/file/test_call_tool_validation.py` | Verified |
| `scripts/mcp_servers/models.py` | Modify | In `CallToolRequest.validate_args()`, run the registered model validator over the whole `args` dict and write the validated dump back to the request, so the route handler receives validated data | REQ-001, REQ-002, REQ-003, AC-2, AC-3 | `args` is `dict[str, Any]` (`scripts/mcp_servers/models.py:35`); `validate_args()` (`scripts/mcp_servers/models.py:46-53`) states explicitly that Pydantic does not call it and that it must be called before dispatching — each file server handler calls it itself (`scripts/mcp_servers/file/read_server.py:185`, `scripts/mcp_servers/file/write_server.py:223`, `scripts/mcp_servers/file/delete_server.py:244`), before the dispatch call, so the registered validator still runs before dedup acquisition (checked in Step 3a) | `tests/mcp_servers/test_models.py`, `tests/mcp_servers/test_mcp_tool_validators.py` | Verified |
| `tests/mcp_servers/test_mcp_tool_validators.py` | Modify | Add registry unit tests for the model-based validator path (lookup, registration, unregistered-tool skip preserved) | REQ-001, AC-1, AC-4 | Existing module calls `validate_tool_args()` directly, including `shell_run` cases (checked in Step 3, consumer scan) | `tests/mcp_servers/test_mcp_tool_validators.py` | Verified |
| `tests/mcp_servers/file/test_call_tool_validation.py` | Modify | Add direct-HTTP tests: unknown top-level and nested arguments rejected for every File Tool across the three file servers; a rejected call reaches neither dedup acquisition nor the service handlers | REQ-005, AC-1, AC-3, AC-5 | Module currently covers only the disabled-tool gate and validator behavior; no wire-level unknown-field test exists in `tests/mcp_servers/file/` (checked in Step 2) | `tests/mcp_servers/file/test_call_tool_validation.py` | Verified |
| `tests/mcp_servers/file/test_file_schema_consistency.py` | Modify | Update the Group 2 note: once wire-level validation is registered, the wire path can carry the strict-base assertion, and the stale "ignored at runtime" statement must be corrected | REQ-001, REQ-006, AC-6 | The docstring (lines 12-16) records the current wire-path gap as fact (checked in Step 2) | `tests/mcp_servers/file/test_file_schema_consistency.py` | Verified |
| `docs/91_security/security_02_high-risk-tool-common-policy.md` | Modify | Clarify the Argument validation boundary: Agent-side preparation validates against `inputSchema`; direct HTTP validation runs through the registered request-model validators; the section must not attribute wire-level enforcement to the Agent path alone | REQ-006, AC-6 | Lines 83-90 attribute all argument validation to `agent/tool_arg_validator.py::validate_tool_arguments()`; that path is Agent-side only (checked in Step 2) | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | Verified |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | Describe the validation order on the shared execution path: request-model validation runs in the route handler, before the dispatch call, so it precedes dedup acquisition and handler execution | REQ-002, REQ-006, AC-3 | Each file server handler calls `req.validate_args()` explicitly before calling the dispatch function (`scripts/mcp_servers/file/read_server.py:185`, `scripts/mcp_servers/file/write_server.py:223`, `scripts/mcp_servers/file/delete_server.py:244`); dedup acquisition happens inside the dispatch path (`scripts/mcp_servers/dispatch.py` `_acquire_dedup`), so validation precedes it. `tests/mcp_servers/test_mcp_dispatch.py` proves the durable-ledger refusal today (checked in Step 3a) | `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Modify | State that discovery, Agent preparation, and direct HTTP execution share one request model per File Tool, and name the failure behavior at the boundary | REQ-001, REQ-006, AC-4 | The document states the export contract without naming its source; the derivation from request models via `build_input_schema()` is a code fact (`scripts/mcp_servers/file/read_tools.py` header and imports, checked in Step 3a). The plan adds the enforcement point | `tests/mcp_servers/file/test_file_schema_consistency.py` | Verified |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify | State the enforcement boundary for the file-read-mcp input contract (validated through the registered request-model validator, not only at model construction) | REQ-001, REQ-006, AC-1, AC-6 | The file-read-mcp section (lines 68-79) states model-level validation only; the "unknown arguments are rejected" claim at line 64 belongs to the web-search-mcp section (`browser_fetch`), not to file-read-mcp, where no wire-level claim exists today (checked in Step 3a) | `tests/mcp_servers/file/test_call_tool_validation.py` | Verified |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | State the same boundary for file-write-mcp and file-delete-mcp, including nested argument rejection | REQ-001, REQ-006, AC-1, AC-6 | The file-write and file-delete sections describe guards without the wire-level contract claim; the plan adds the enforcement description (checked in Step 2) | `tests/mcp_servers/file/test_call_tool_validation.py` | Verified |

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
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/request_contract.py` | Defines `StrictRequestModel` and `build_input_schema()`; the plan must not change the shared base or the schema generator | REQ-001 |
| `scripts/mcp_servers/dispatch.py` | Establishes the pre-dispatch order (dedup acquisition, handler dispatch) that validation must precede | REQ-002, AC-3 |
| `scripts/agent/tool_arg_validator.py` | Agent-side path that already rejects extra fields against `inputSchema`; the documentation must describe it as preparation-side, not wire-side, enforcement | REQ-006 |
| `scripts/agent/tool_preparation.py` | Direct Agent caller; confirms preparation-path behavior stays unchanged for valid calls | REQ-004 |
| `scripts/shared/runtime_tool.py`, `scripts/shared/runtime_tool_registry.py` | Direct callers named by the Issue; confirm no tool-metadata change is needed | REQ-004 |
| `scripts/mcp_servers/file/read_service.py`, `scripts/mcp_servers/file/write_service.py`, `scripts/mcp_servers/file/delete_service.py` | Handler key-selection pattern; must keep working against the validated dump without modification | REQ-003 |
| `tests/mcp_servers/test_request_contract.py` | Existing unit-level strict-base coverage; the plan adds wire-level tests elsewhere, not here | REQ-001 |
| `.importlinter` | Confirms the registration direction (file tool modules → `tool_validators`) keeps every contract KEPT | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): Unknown top-level and nested arguments are rejected over direct HTTP for every File Tool (all three servers).
- AC-2 (REQ-001): Existing request-model constraints (bounds, patterns, required fields) are enforced over direct HTTP, not only at model construction.
- AC-3 (REQ-002): A rejected File call never reaches dedup acquisition or a service handler; proven by a test asserting no dedup row and no service-handler execution. The server-level `mcp_tool_exec` rejection record that `write_server.py` and `delete_server.py` emit on the validation-error branch is still expected (recorded as fact, not a failure); `read_server.py` emits no audit record at all.
- AC-4 (REQ-004): `/v1/tools`, Agent preparation, and direct MCP execution use the same request model; existing valid calls and dry-run behavior are unchanged.
- AC-5 (REQ-005): New direct-HTTP tests exist for every File Tool, including at least one nested unknown-field case (`edit_file` operation item).
- AC-6 (REQ-006): The documentation no longer claims behavior that differs from the tested wire contract; `check_docs_quality.py` and `check_docs_consistency.py --domain mcp` pass.

## Tests
- REQ-001/AC-1: wire-level unknown top-level field tests per File tool family (read, write, delete) via `TestClient` on `POST /v1/call_tool`.
- REQ-001/AC-1: nested unknown-field test for `edit_file` `operations` items and `read_multiple_files` list entries (where the model carries nested definitions).
- REQ-002/AC-3: test asserting a rejected call produces no dedup ledger row and no `mcp_tool_exec` audit record, i.e., the handler was not reached.
- REQ-004/AC-4: existing valid-call and dry-run regression cases stay green; unregistered tools keep the skip behavior.
- REQ-005/AC-5: focused File MCP tests run first, then the schema consistency tests, ruff, mypy, Markdown lint, internal-link checks, and `uv run python tools/check_docs_consistency.py --domain mcp`.

## Documentation Impact
Documentation must be updated (REQ-006). Per `docs/00_index.md` Document References by Task, the MCP server spec task scope and the security policy are the reference scopes for these edits; the modified documents are Implementation Target Files rows 9-13 (the high-risk common policy, dispatch and routing, schema-export policy, and the two File server catalog documents). State the enforcement boundary and failure behavior; do not duplicate field tables (per `skills/DESIGN.md` Docs content policy).

## Assumptions
- Request-model validation in `CallToolRequest.validate_args()` satisfies the ordering constraint "before approval, dedup acquisition, and handler execution" because each file server route handler calls it explicitly before the dispatch call, and dedup acquisition happens inside the dispatch path (verified in Step 3a: `scripts/mcp_servers/file/read_server.py:185`, `scripts/mcp_servers/dispatch.py` `_acquire_dedup`). Pydantic does not invoke `validate_args()` at request-parse time (`scripts/mcp_servers/models.py:47-51`).
- Writing the validated dump back to `args` is an "equivalent validated dump" for the handlers, so the service files need no modification; handler key selection continues to work against the validated mapping.
- The error shape for a wire-level model failure is the existing handler-level shape: the handler catches the `ValueError` from `validate_args()` and answers `CallToolResponse` with `is_error=True` and result `Validation error: {e}` (`scripts/mcp_servers/file/read_server.py:186-187`). It is not the FastAPI request-validation error (HTTP 422), because FastAPI never runs the model validator. Recorded as a tested assertion in Phase 4.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether nested unknown fields are rejected over HTTP today | No direct-HTTP test proved it | Resolved in Step 3: nested strict models such as `EditOperation` reject unknown fields when the nested dict is passed through unchanged at model construction, but this happens inside the service layer, not before dedup acquisition; Phase 4 tests pin the wire-level behavior after REQ-001 lands | False |
| UNK-02 | The exact overstated sentence in the high-risk policy | — | Resolved in Step 2: `docs/91_security/security_02_high-risk-tool-common-policy.md` lines 83-90 attribute all argument validation to the Agent-side `validate_tool_arguments()`; accurate for the Agent path, overstated for the direct MCP HTTP boundary; row 9 corrects the scope | False |
| UNK-03 | The exact location of the shared File `call_tool()` implementation | — | Resolved in Step 3: there is no single shared implementation; each file server defines its own `call_tool` route (`read_server.py`, `write_server.py`, `delete_server.py`), and the common pre-dispatch hook is `CallToolRequest.validate_args()` in `scripts/mcp_servers/models.py` | False |
| UNK-04 | `pyan3` produced no call-graph edges in this environment (tool anomaly; `--root` and `--dependency` runs both returned nothing) | Call graph cross-check | Rely on `grimp` + `networkx` results and the consumer scan instead; no impact on the plan | False |
| UNK-05 | Sibling File MCP document issues (filemcp002, filemcp004, filemcp005) are open in `issues/` and edit the same catalog documents | — | Serialization only, not blocking for this Plan: this Plan runs first; the shared rows are the same Documentation class and are executed sequentially per the memo order | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/tool_validators.py` | Modify | Medium | 0 | High (90% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/read_tools.py` | Modify | Low | 2 | High (90% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_tools.py` | Modify | Medium | 2 | High (89% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_tools.py` | Modify | Medium | 2 | High (89% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/models.py` | Modify | High | 3 | High (90% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_tool_validators.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_call_tool_validation.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_schema_consistency.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/91_security/security_02_high-risk-tool-common-policy.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |

## Design
Grounded in the Path B analyses of Step 5.

- Architecture (grimp + `lint-imports`): `mcp_servers.models` fan-in is 27 modules, `mcp_servers.tool_validators` fan-in is 1 (`models` only) with fan-out 0, and `mcp_servers.request_contract` fan-in is 20 with fan-out 0. No import cycle involves `tool_validators`; all 10 import-linter contracts are KEPT. Decision: keep `tool_validators.py` a leaf (it must not import per-server model modules; `models` depends on it, and a reverse import would invert the documented one-way direction `models → tool_validators`). Registration therefore flows upward: each File `*_tools.py` module registers its name-to-model mapping into the shared registry at import time. New edges `mcp_servers.file.*_tools → mcp_servers.tool_validators` add no cycle.
- Consumer scan (`tools/scan_change_consumers.py --seed validate_tool_args`, `--seed CallToolRequest`):
  - `tests/agent/test_orchestrator.py:3360` asserts `mcp_servers.tool_validators` is not imported by the agent — not affected: the plan adds no agent-side import of it.
  - Testmon candidates for `validate_tool_args` (`tests/mcp_servers/test_mcp_tool_validators.py`, `tests/mcp_servers/file/test_call_tool_validation.py`, `tests/mcp_servers/file/test_file_server_audit_records.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/test_write_dangerous_audit.py`) — not affected for non-File tools because unregistered tool names keep the skip behavior (REQ-004).
  - `CallToolRequest` consumers are the per-server modules plus 22 test files; only the File-tool branch changes behavior, so they are recorded as not affected except rows 5, 6, 7.
- Predictable fallout check: no test pins a fixed File tool schema size or count (search of `tests/mcp_servers/file/` for pinned `len()`/schema-shape counts found only the single-source consistency assertion, which stays green); the route inventory helper (`tests/mcp_servers/_route_inventory.py`) asserts only the single `POST /v1/call_tool` route and is unaffected; module sizes stay below the 32768 B gate (largest target, `models.py`, 9.3 KB); the combined `22_mcp_all` generated block is out of scope.
- Historical analysis (`tools/fill_affected_areas.py`, 30d and full history): full-history churn is `models.py` 19 commits, `tool_validators.py` 14, `request_contract.py` 1, `test_call_tool_validation.py` 6; the shared validation path is historically the higher-churn area, which is why blast radius is High for `models.py`.
- Operational dependency inspection (`pip-audit`): no advisory on `pydantic` or `fastapi` themselves (`pydantic-settings 2.14.1` is the only related finding, unrelated to this plan's path); no dependency change is required.
- Validation quality baseline: `radon cc` — `models.py` max A(3), `request_contract.py` has B(10) (`_strip_presentation_fields`), all File tool modules A(1); `vulture --min-confidence 80` and `bandit -r scripts/` report no findings in the target files; coverage baseline `uv run python -m coverage report` total 95% with the target modules at 100% (models 97%, tool_validators 100%); diff-cover must stay at or above the `rules/toolchain.md` section 7 threshold of 90 for the implementation diff. `pyan3` recorded as an anomaly (UNK-04).
- Failure behavior: a model failure raised from `validate_args()` keeps the existing handler-level shape — the handler catches `ValueError` and answers `CallToolResponse` with `is_error=True` and result `Validation error: {e}` (`scripts/mcp_servers/file/read_server.py:186-187`). Because the handler calls `validate_args()` before the dispatch call, the rejection precedes dedup acquisition and the service handler (AC-3). The documentation describes this boundary, not code listings.
- Nested fields: `EditOperation` and other nested strict models are rejected at model construction today, but only inside the service layer; after registration the whole dict is validated in `validate_args()` before the dispatch call, making nested rejection uniform across all File tools (UNK-01).

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

1. **Phase 1: Shared registry extension**
   - [ ] Add the model-based validator path to the shared registry (lookup plus registration helper) in `scripts/mcp_servers/tool_validators.py` (REQ-001; row 1).
2. **Phase 2: File tool registrations**
   - [ ] Register the name-to-request-model mapping at import time for the File read tools in `scripts/mcp_servers/file/read_tools.py` (REQ-001; row 2).
   - [ ] Register the mapping for the File write tools in `scripts/mcp_servers/file/write_tools.py` (REQ-001; row 3).
   - [ ] Register the mapping for the File delete tools in `scripts/mcp_servers/file/delete_tools.py` (REQ-001; row 4).
3. **Phase 3: Validated data to handlers**
   - [ ] Run the registered validator over the whole `args` in `scripts/mcp_servers/models.py` and write the validated dump back to the request so the route handler receives validated data at the point where it already calls `validate_args()` (REQ-001, REQ-002, REQ-003; row 5).
4. **Phase 4: Tests**
   - [ ] Registry unit tests (lookup, registration, unregistered-tool skip) in `tests/mcp_servers/test_mcp_tool_validators.py` (REQ-001, REQ-004; row 6).
   - [ ] Direct-HTTP unknown top-level and nested-field tests for every File Tool on the three file servers, plus a test proving a rejected call reaches neither dedup acquisition nor the service handlers, in `tests/mcp_servers/file/test_call_tool_validation.py` (REQ-002, REQ-005; row 7).
   - [ ] Correct the stale wire-path note in `tests/mcp_servers/file/test_file_schema_consistency.py` (REQ-001, REQ-006; row 8).
5. **Phase 5: Documentation**
   - [ ] Correct the Argument validation boundary in `docs/91_security/security_02_high-risk-tool-common-policy.md` (REQ-006; row 9).
   - [ ] State the validation order — `validate_args()` in the route handler, before the dispatch call that acquires durable dedup — in `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` (REQ-002, REQ-006; row 10).
   - [ ] State the one-contract rule and failure behavior in `docs/22_mcp/mcp_07_tool_schema_export_policy.md` (REQ-006; row 11).
   - [ ] Update the file-read-mcp input contract in `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (REQ-006; row 12).
   - [ ] Update the file-write-mcp and file-delete-mcp contract descriptions in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (REQ-006; row 13).
6. **Phase 6: Validation and deployment**
   - [ ] Run the full validation sequence for rows 1-8: ruff, mypy, bandit, `lint-imports`, the focused File MCP tests first, then `tests/mcp_servers/test_mcp_tool_validators.py`, the full suite, and diff-cover at the `rules/toolchain.md` section 7 threshold (all REQs); run `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain mcp` for rows 9-13.
   - [ ] Deployment is a hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); after deploy, restart the three file MCP server processes and confirm `POST /v1/call_tool` rejects an unknown top-level argument (rows 1-5; REQ-001).

### Release units
**Unit**: registry helper and its registrations | **Phases**: 1, 2 | **Reason**: Phase 2 registrations call the helper introduced in Phase 1, so Phase 2 alone cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/tool_validators.py` | Unit | `uv run pytest tests/mcp_servers/test_mcp_tool_validators.py` | Model-based path executes for registered File tools; unregistered tools keep skipping |
| `scripts/mcp_servers/models.py` | Integration (route handler validation call) | `uv run pytest tests/mcp_servers/test_models.py` | Validated dump written back; invalid File requests rejected in the handler before the dispatch call, so before dedup acquisition |
| `scripts/mcp_servers/file/read_tools.py`, `scripts/mcp_servers/file/write_tools.py`, `scripts/mcp_servers/file/delete_tools.py` | Integration | `uv run pytest tests/mcp_servers/file/` | Unknown top-level and nested args rejected over direct HTTP for every File Tool |
| `tests/mcp_servers/file/test_call_tool_validation.py` | Integration | `uv run pytest -m "not repo_scan" tests/mcp_servers/file/test_call_tool_validation.py` then full `uv run pytest` | New wire-level tests pass; existing gate tests stay green |
| `tests/mcp_servers/file/test_file_schema_consistency.py` | Unit | `uv run pytest tests/mcp_servers/file/test_file_schema_consistency.py` | Single-source assertion passes; stale note corrected |
| Full diff | Static + coverage | `uv run python tools/run_validation_gates.py` (full mode); `uv run diff-cover coverage.xml --compare-branch=master` | All gates pass; diff coverage at or above 90 |
| `docs/*.md` rows | Consistency | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | Pass; internal links resolve |

## Risks
- **Risk**: `scripts/mcp_servers/models.py` has 27 importers and the request-validation shape change applies to File tools only, but the write and delete servers' observable error behavior for invalid arguments changes → **Mitigation**: blast radius measured before the change per `rules/toolchain.md` (grimp fan-in 27; `validate_tool_args` testmon candidates are 7 test files, below the ~10-file rule-of-thumb threshold); only registered File tools change, and Phase 4 pins the new behavior with tests before Phase 5 docs land.
- **Risk**: writing the validated dump back to `req.args` changes the dedup identity for calls that omit optional arguments, because the dispatch hash is computed from `args` after write-back (`scripts/mcp_servers/dispatch.py:457` `_normalize_args_hash`), while the Agent-side grant and audit hash are computed from the raw arguments at preparation (`scripts/agent/tool_preparation.py:105` `_canonical_args_hash`); a call that omits a defaulted field hashes differently after the change → **Mitigation**: the two hashes are already different computations and are never compared with each other, so the change is confined to the MCP-side ledger key. Phase 4 must assert the post-write-back hash for one defaulted call, and the dispatch documentation must state that the MCP ledger key is the validated-dump hash, not the raw-args hash. Needs an owner decision if ledger-key identity must stay byte-identical across the change.
- **Risk**: registration happens at module import, so a server that imports `*_tools.py` lazily could validate before registration exists → **Mitigation**: each file server imports its tool module at startup (verified in Step 2 for `read_server.py` via `read_tools.py`); the lookup falls back to the existing skip behavior for unregistered names, so a missing registration degrades to today's behavior rather than an error.
- **Risk**: shared documentation files (`docs/22_mcp/mcp_04_01_*`, `docs/22_mcp/mcp_04_02_*`) are also target files of the sibling Plans `filemcp002`, `filemcp004`, `filemcp005` → **Mitigation**: serial processing in memo order (this Plan first); rebase on conflict; same Documentation class per file.
- **Risk**: the wire-level failure shape is the handler-level `is_error` result produced by `validate_args()`'s `ValueError` handler, not the FastAPI request-validation error; some readers may expect a 422 → **Mitigation**: recorded as an Assumption (Step 3a); Phase 4 asserts the `Validation error: {e}` result shape explicitly, and the documentation rows state that shape.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Shared registry extension in `scripts/mcp_servers/tool_validators.py` | Completed | — | 20261203-182626 |  |
| 2 | File tool name-to-model registrations in rows 2-4 | Completed | — | 20261203-182626 |  |
| 3 | Validated-dump write-back in `scripts/mcp_servers/models.py` | Completed | — | 20261203-182626 |  |
| 4 | Tests: rows 6-8 | Completed | — | 20261203-182626 |  |
| 5 | Documentation: rows 9-13 | Completed | — | 20261203-182626 |  |
| 6 | Validation sequence and deploy hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261203-164631_01_scripts_mcp_servers_tool_validators.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261203-164631_02_scripts_mcp_servers_file_read_tools.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-164631_03_scripts_mcp_servers_file_write_tools.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-164631_04_scripts_mcp_servers_file_delete_tools.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261203-164631_05_scripts_mcp_servers_models.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261203-164631_06_tests_mcp_servers_test_mcp_tool_validators.py.md | 4,6 | Procedure | Completed | — | — |
| implementations/20261203-164631_07_tests_mcp_servers_file_test_call_tool_validation.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261203-164631_08_tests_mcp_servers_file_test_file_schema_consistency.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261203-164631_09_docs_91_security_security_02_high-risk-tool-common-policy.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-164631_10_docs_22_mcp_mcp_03_01_dispatch-and-routing.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-164631_11_docs_22_mcp_mcp_07_tool_schema_export_policy.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-164631_12_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261203-164631_13_docs_22_mcp_mcp_04_02_file-write-file-delete-shell.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261130-093453_filemcp001_file-tool-request-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261203-154409
- **Evidence revision**: 2043c2f0953e2a466750abec2dbdd15fb9b48bee — recorded with `tools/check_evidence_freshness.py record` at 2026-12-03
- **Related target files**: `scripts/mcp_servers/tool_validators.py`, `scripts/mcp_servers/file/read_tools.py`, `scripts/mcp_servers/file/write_tools.py`, `scripts/mcp_servers/file/delete_tools.py`, `scripts/mcp_servers/models.py`, `tests/mcp_servers/test_mcp_tool_validators.py`, `tests/mcp_servers/file/test_call_tool_validation.py`, `tests/mcp_servers/file/test_file_schema_consistency.py`, `docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background / Required Changes | `scripts/mcp_servers/tool_validators.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_mcp_tool_validators.py` | Confirmed by repository evidence |
| REQ-001 | Background (schemas generated from models) | `scripts/mcp_servers/file/read_tools.py` | 2 | AC-1, AC-4 | `tests/mcp_servers/file/test_call_tool_validation.py` | Confirmed by repository evidence |
| REQ-001 | Background (`EditOperation` strict nested model) | `scripts/mcp_servers/file/write_tools.py` | 2 | AC-1, AC-4 | `tests/mcp_servers/file/test_call_tool_validation.py` | Confirmed by repository evidence |
| REQ-001 | Background | `scripts/mcp_servers/file/delete_tools.py` | 2 | AC-1, AC-4 | `tests/mcp_servers/file/test_call_tool_validation.py` | Confirmed by repository evidence |
| REQ-001 | Background / Problem | `scripts/mcp_servers/models.py` | 3 | AC-2, AC-3 | `tests/mcp_servers/test_models.py`, `tests/mcp_servers/test_mcp_tool_validators.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (rejection before approval, dedup, handler); Step 3a call-site check | `scripts/mcp_servers/models.py` | 3 | AC-3 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (hand handlers validated data) | `scripts/mcp_servers/models.py` | 3 | AC-4 | `tests/mcp_servers/test_models.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes (registry) | `tests/mcp_servers/test_mcp_tool_validators.py` | 4 | AC-1, AC-4 | `tests/mcp_servers/test_mcp_tool_validators.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (direct-HTTP tests incl. nested) | `tests/mcp_servers/file/test_call_tool_validation.py` | 4 | AC-1, AC-3, AC-5 | `tests/mcp_servers/file/test_call_tool_validation.py` | Confirmed by repository evidence |
| REQ-001 | Background (`test_file_schema_consistency.py` docstring gap note) | `tests/mcp_servers/file/test_file_schema_consistency.py` | 4 | AC-6 | `tests/mcp_servers/file/test_file_schema_consistency.py` | Confirmed by repository evidence |
| REQ-006 | Unresolved Questions (overstated sentence) | `docs/91_security/security_02_high-risk-tool-common-policy.md` | 5 | AC-6 | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-002 | Required Changes (dispatch and routing) | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | 5 | AC-3 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-006 | Documentation Impact | `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | 5 | AC-4 | `tests/mcp_servers/file/test_file_schema_consistency.py` | Confirmed by repository evidence |
| REQ-001 | Background (docs claim unknown arguments rejected) | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 5 | AC-1, AC-6 | `tests/mcp_servers/file/test_call_tool_validation.py` | Confirmed by repository evidence |
| REQ-001 | Background | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 5 | AC-1, AC-6 | `tests/mcp_servers/file/test_call_tool_validation.py` | Confirmed by repository evidence |
| REQ-004 | Constraints (valid calls and dry-run unchanged) | all code rows | 1, 2, 3 | AC-4 | Full suite via `uv run pytest` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261203-164631 -->
