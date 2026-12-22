## Goal
- Add a static check that every tool `inputSchema` in the MCP server tools modules is produced by `build_input_schema()`, with one dated exception record for the hand-written schemas of `rag_pipeline`, and mention the check in the Verification paragraph of `mcp_07`.

## Priority
Medium

## Scope
- **In-Scope**: one new test module in `tests/mcp_servers/` that parses the tools modules with `ast` and reports every `inputSchema` value that is not a `build_input_schema(...)` call; an exception record for `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` that reuses `ExceptionRecord`; unit tests on synthetic module source for the outcomes below; one sentence in the Verification paragraph of `docs/22_mcp/mcp_07_tool_schema_export_policy.md`.
- **Out-of-Scope**: any change to a `*_tools.py` module or any schema; migrating `rag_pipeline` (the `rag_pipeline` schema-models issue); requiring request models to extend `StrictRequestModel` (decided below); the Tool Entry Contract fields; where each server validates arguments.
- **Dependencies**: N/A: no Plan must land first. The `rag_pipeline` schema-models work removes the exception record added here, so it is sequenced after this Plan.

## Background
Verified at current source (Step 2).
- Operationally observed on 2026-12-22 by parsing every Python file under `scripts/mcp_servers` with `ast` and listing each `"inputSchema"` dictionary key: 60 entries in 12 files are `build_input_schema(...)` calls (cicd 4, file/delete 2, file/read 9, file/write 4, git 10, github tools_file 4, tools_issues 5, tools_pull_requests 6, tools_repository 6, mdq 7, shell 1, web_search 2) and 4 entries in `rag_pipeline_tools.py` are dictionary literals (`:17`, `:55`, `:89`, `:124`). No subscript assignment and no keyword argument named `inputSchema` exists (checked in Step 2).
- 14 modules define `TOOL_LIST`; `github_tools.py` only concatenates the four GitHub domain lists and carries no schema (checked in Step 2). The GitHub tools live in `tools_*.py`, not in `*_tools.py`, so the issue's phrase "every `*_tools.py` module" is too narrow; the scan must cover the files that define `TOOL_LIST` entries, which is `*_tools.py` and `tools_*.py` under `scripts/mcp_servers/*/` (checked in Step 2).
- The exception-record shape lives in `tests/mcp_servers/mdq/_boundary_ast.py:19-32` (`ExceptionRecord`: rule, module, reason, owner, expiry), and the policy (records, expiry, owner and missing-module checks) in `tests/mcp_servers/mdq/test_mdq_rag_boundary.py:77-170`. The issue's path `tests/mcp_servers/_boundary_ast.py` does not exist; `tests/mcp_servers/mdq/` has no `__init__.py` and the precedent imports the helper as `tests.mcp_servers.mdq._boundary_ast` (checked in Step 2).
- `tests/mcp_servers/test_tool_schema_contract.py` validates entries at runtime and keeps its own module list (`:45`); `tests/mcp_servers/test_mcp_tool_schema_exports.py:20` keeps another. Neither inspects how `inputSchema` was produced (checked in Step 2).
- Issue Unknown resolved, shell and cicd: both publish through `build_input_schema()`; `ShellRunRequest` extends plain `BaseModel` (`scripts/mcp_servers/shell/shell_models.py:445`), which `mcp_07` explicitly permits (`docs/22_mcp/mcp_07_tool_schema_export_policy.md:36`) (checked in Step 2).
- Issue Decision resolved, `StrictRequestModel`: not required. The git models are strict through `RepoPathMixin`'s `model_config = ConfigDict(extra="forbid")` (`scripts/mcp_servers/git/git_models.py:246-259`), not through `StrictRequestModel` (`scripts/mcp_servers/request_contract.py:34`), and the shell model is non-strict by design, so a base-class check would flag 10 git tools and the shell tool that are compliant. Strictness is a request-model contract, which `mcp_07` says it does not decide (checked in Step 2).
- Path A: 2 target rows.

## Problem
Nothing stops a new or edited tool from publishing a schema the server does not enforce. `rag_pipeline` already does: its four schemas are hand-written and one of them is pinned to service constants by a manual test (`tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py:12-21`).

## Reason for Change
`mcp_07` states the shared-source rule for every server, and the rule is enforced for the file tools only through `tests/mcp_servers/file/test_file_schema_consistency.py` Group 1. A repository-wide static check makes the rule true everywhere. It is not time-sensitive.

## Implementation Intent
- Decision: a new module `tests/mcp_servers/test_input_schema_source.py` beside `test_tool_schema_contract.py`, not an edit of it. That module is a parametrized runtime contract over an explicit module list; this check is a static scan over a directory, so they differ in input and in failure mode.
- The scan collects `scripts/mcp_servers/*/*_tools.py` and `scripts/mcp_servers/*/tools_*.py`, parses each with `ast`, and never imports a server module (issue constraint).
- Rule `input-schema-source`: for every dictionary key `"inputSchema"`, every subscript assignment to `["inputSchema"]`, and every keyword argument `inputSchema=`, the value must be a call whose callee is the name `build_input_schema` or an attribute ending in `build_input_schema`. Anything else (a dictionary literal, a variable, another helper call) is a finding naming the module and the line.
- The analysis is a pure function `find_violations(source, module)` over source text, so negative tests use synthetic source and the shipped scan calls the same function.
- One `ExceptionRecord` imported from `tests.mcp_servers.mdq._boundary_ast` covers `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`: rule `input-schema-source`, reason text naming the `rag_pipeline` schema-models work, owner and expiry following the mdq record convention.
- The record is satisfied only while the module still has a finding; a record for a module with no finding fails (AC-3), and so does an expired, owner-less, or missing-module record.
- Add one sentence to the Verification paragraph of `mcp_07` naming the check; do not copy the field list.

## Requirements
- `REQ-001`: Every `inputSchema` value in the scanned tools modules is a `build_input_schema()` call, or the module is covered by a valid exception record.
- `REQ-002`: The scan covers `*_tools.py` and `tools_*.py` and uses `ast` only; it imports no server module and changes no production file.
- `REQ-003`: The exception record for `rag_pipeline_tools.py` carries rule, module, reason, owner, and expiry; an expired record, an incomplete record, a missing-module record, and a record whose module has no finding each fail.
- `REQ-004`: A dictionary-literal `inputSchema` and a value built without `build_input_schema()` are each reported as a finding; negative tests use synthetic source.
- `REQ-005`: The Verification paragraph of `mcp_07` mentions the check without restating the tool field list.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/test_input_schema_source.py` | Create: new contract test with `find_violations`, the directory scan, the exception record, and the synthetic negative tests | New file: no test inspects how `inputSchema` is produced | REQ-001; REQ-002; REQ-003; REQ-004; AC-1; AC-2; AC-3; AC-4 | New file; literals at `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py:17,55,89,124`; record shape `tests/mcp_servers/mdq/_boundary_ast.py:19-32`; policy precedent `tests/mcp_servers/mdq/test_mdq_rag_boundary.py:77-170` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Modify: add one sentence to the Verification paragraph naming the check | The Verification paragraph names only the export check | REQ-005; AC-5 | Verification paragraph at `docs/22_mcp/mcp_07_tool_schema_export_policy.md:24-26`; rule at `:34` (checked in Step 2) | N/A: documentation-only row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/request_contract.py` | Defines `build_input_schema()`, the only accepted source | REQ-001 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` | The single current exception | REQ-003 |
| `tests/mcp_servers/mdq/_boundary_ast.py` | `ExceptionRecord` shape to import | REQ-003 |
| `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` | Record policy checks to mirror | REQ-003 |
| `tests/mcp_servers/test_tool_schema_contract.py` | Neighbour runtime contract; must stay green | REQ-001 |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Verification paragraph and the shared-source rule | REQ-005 |

## Acceptance Criteria
- AC-1 (REQ-001): the check passes on the current tree with exactly one exception record, for `rag_pipeline_tools.py`.
- AC-2 (REQ-004): it fails for synthetic source with a dictionary-literal `inputSchema`, and for synthetic source that assigns the value from anything other than `build_input_schema()`, in any module without a record.
- AC-3 (REQ-003): it fails for an expired record, an incomplete record, a record naming a missing module, and a record naming a module that has no finding.
- AC-4 (REQ-002): the test imports no server module, and `git diff --stat -- scripts config` is empty.
- AC-5 (REQ-005): the Verification paragraph names the check once and does not restate the tool field list.

## Tests
- REQ-001, REQ-002, REQ-003, REQ-004: `tests/mcp_servers/test_input_schema_source.py` (shipped scan plus the synthetic cases of AC-2 and AC-3).
- REQ-005: documentation gates through `uv run python tools/run_validation_gates.py`.
- Marker: `pytestmark = pytest.mark.contract`; `uv run python tools/check_test_taxonomy.py` confirms it.
- diff-cover: baseline `N/A: no scripts/ Python target`.

## Documentation Impact
Yes, small (REQ-005): the Verification paragraph of `docs/22_mcp/mcp_07_tool_schema_export_policy.md`, located through the MCP row of `docs/00_index.md` "Document References by Task". State that a static test rejects an `inputSchema` not produced by `build_input_schema()` and that one dated exception record exists until the `rag_pipeline` migration. Do not copy the tool field list (`skills/DESIGN.md` "Avoid implementation-reference duplication").

## Assumptions
- Owner and expiry values of the record follow the mdq precedent (`test_mdq_rag_boundary.py:89-90`); the owner may change either value in review.
- Importing `ExceptionRecord` from the mdq-scoped helper is acceptable because the issue asks to reuse the shape; a later move of that helper to a shared test location would change one import line.
- The set of scanned files is derived from the filename patterns, so a new tools module with another name would not be scanned; the precedent lists (`test_mcp_tool_schema_exports.py:20`) have the same limit, and `mcp_06_12` already requires the `*_tools.py` name.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the expiry date used by the mdq record convention is the right review horizon for the `rag_pipeline` record | The owner's schedule for the `rag_pipeline` migration is not recorded | The owner sets the date at implementation; a lapsed date fails CI, which forces the review | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/test_input_schema_source.py` | Create | Low: new test only; reads source files | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Modify | Low: one sentence | N/A | N/A | not applicable (rsynced) |

## Design
- Path A direct verification (2 rows): one new test module and one documentation sentence; no `scripts/`, `config/`, or interface change.
- Import edges: the test imports `ast`, `datetime`, `pathlib`, `pytest`, and `tests.mcp_servers.mdq._boundary_ast.ExceptionRecord`; no server module is imported.
- Consumer scan: no production symbol is added or removed; nothing to scan.
- Predictable fallout check: no module-size gate applies to the test; no `tools/*.py` is added, so no `TOOL_DESCRIPTIONS.md` row; `mcp_07` is not a generated-reference domain (`tools/generate_reference_table.py --check` reports no drift per the paragraph at `:38`); no test pins a test count. Not affected.
- The `rag_pipeline` schema-models Plan deletes the exception record and the module entry when it lands; the record test then proves no record outlives its finding.
- Post-freeze overlap judgment (Step 8b): `finalize_plan.py --stage post-freeze` reported no overlap with another Frozen Plan at freeze time.

## Implementation steps
1. **Phase 1: Add the check**
   - [ ] Implement `find_violations`, the directory scan, and the shipped-tree test (REQ-001; REQ-002; REQ-004; `tests/mcp_servers/test_input_schema_source.py`).
   - [ ] Add the exception record and its validity tests (REQ-003; `tests/mcp_servers/test_input_schema_source.py`).
2. **Phase 2: Document the check**
   - [ ] Add the Verification sentence (REQ-005; `docs/22_mcp/mcp_07_tool_schema_export_policy.md`).
3. **Phase 3: Verification**
   - [ ] Run the new test, `tests/mcp_servers/test_tool_schema_contract.py`, the taxonomy check, and the fast gates (REQ-001; REQ-005; `tests/mcp_servers/test_input_schema_source.py`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`). No deploy step: no `scripts/` or `config/` file changes.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_input_schema_source.py` | Contract scan of the shipped tree, unit tests on synthetic source | `uv run pytest tests/mcp_servers/test_input_schema_source.py -q` | Passes on the tree with one record; each synthetic case fails with the named finding |
| `tests/mcp_servers/test_tool_schema_contract.py` | Existing runtime contract, unchanged | `uv run pytest tests/mcp_servers/test_tool_schema_contract.py -q` | Green without edit |
| Test taxonomy | Static check | `uv run python tools/check_test_taxonomy.py` | No finding for the new module |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Documentation gates | `uv run python tools/run_validation_gates.py` | Docs gates pass |

## Risks
- **Risk**: the rule produces a false finding for a legitimate helper that wraps `build_input_schema()` → **Mitigation**: the finding names the module and line; the owner then either calls the shared function directly or records an exception, both visible in review.
- **Risk**: a tools module with an unmatched filename escapes the scan → **Mitigation**: recorded in Assumptions; the shipped-tree test asserts the scan found a minimum count of modules so an empty glob cannot pass.
- **Risk**: the exception record expires before the migration lands → **Mitigation**: that is the intended signal; the owner renews it with a new reason, which is a reviewed change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the input schema source check and its exception record | Completed | — | 20261223-003427 |  |
| 2 | Add the Verification sentence to `mcp_07` | Completed | — | 20261223-003427 |  |
| 3 | Run the test, the neighbour contract, the taxonomy check, and the gates | Completed | — | 20261223-003427 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-002116_1_tests_mcp_servers_test_input_schema_source.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-002116_2_docs_22_mcp_mcp_07_tool_schema_export_policy.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-100231_mcpconv004_input-schema-source-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-221723
- **Evidence revision**: 067f039f3b83a91d6845ebb0598a493863cdf546
- **Related target files**: `tests/mcp_servers/test_input_schema_source.py`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (static check over all `TOOL_LIST` modules); 60 build_input_schema entries and 4 literals counted on 2026-12-22 (Background) | `tests/mcp_servers/test_input_schema_source.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/test_input_schema_source.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (AST parsing, no production change); scan set corrected to `*_tools.py` and `tools_*.py` (Background) | `tests/mcp_servers/test_input_schema_source.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/test_input_schema_source.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent (exception record) and Acceptance Criteria (expiry, missing module); shape at `tests/mcp_servers/mdq/_boundary_ast.py:19-32` | `tests/mcp_servers/test_input_schema_source.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/test_input_schema_source.py` | Explicit in issue |
| REQ-004 | Required Changes (negative tests: literal `inputSchema`, module building one without `build_input_schema()`) | `tests/mcp_servers/test_input_schema_source.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/test_input_schema_source.py` | Explicit in issue |
| REQ-005 | Documentation Impact (Verification paragraph of `mcp_07`) | `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | 2, 3 | AC-5 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-002116 -->
