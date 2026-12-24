# Refactor MCP request handling: long functions, idiom, and error handling

## Priority
Medium

## Summary
Refactor MCP request handling without changing behavior.

## Background
`python-code-review` pass requested on 2026-12-24 with three criteria added to the earlier policy: split long functions and complex conditionals, use type hints and Python idiom, and make error handling explicit. Sites were measured at HEAD `fb87250b3` with `ruff check --preview --select C901,PLR0912,PLR0915,B904,S110,PTH,PERF,SIM,PLR2004,ANN401` and an AST line count (docstring excluded).

## Problem
Functions over 80 lines or over the complexity limits (split by responsibility):
- `scripts/mcp_servers/cicd/cicd_service_guards.py`: 234 (validate_cicd_security, 104 lines)
- `scripts/mcp_servers/control_api.py`: 230 C901, 230 (build_reconcile, 111 lines)
- `scripts/mcp_servers/dedup_gate.py`: 250 (_dedup_decision, 123 lines)
- `scripts/mcp_servers/dispatch.py`: 543 C901, 543 PLR0912, 543 (dispatch_tool, 169 lines)
- `scripts/mcp_servers/file/read_business.py`: 277 C901
- `scripts/mcp_servers/git/git_server.py`: 367 C901, 367 PLR0912, 367 PLR0915, 367 (call_tool, 166 lines)
- `scripts/mcp_servers/git/repository_state.py`: 250 C901, 250 PLR0912, 250 (verify_postcondition, 91 lines)
- `scripts/mcp_servers/git/write_protection_pipeline.py`: 186 (run, 153 lines)
- `scripts/mcp_servers/github/github_service_security.py`: 463 PLR0912, 463 (validate_github_security, 117 lines)
- `scripts/mcp_servers/health_response.py`: 112 C901, 112 PLR0912, 112 (make_health_response, 109 lines)
- `scripts/mcp_servers/mdq/index_decision.py`: 139 (decide_file, 130 lines)
- `scripts/mcp_servers/mdq/mdq_server.py`: 380 C901
- `scripts/mcp_servers/mdq/parser.py`: 54 C901, 54 PLR0912, 54 PLR0915, 54 (parse_markdown, 124 lines)
- `scripts/mcp_servers/mdq/search.py`: 120 (search_docs, 82 lines), 326 (_search_docs_structured, 94 lines)
- `scripts/mcp_servers/shell/shell_execution_plan.py`: 90 C901, 90 PLR0912
- `scripts/mcp_servers/web_search/web_search_server.py`: 323 PLR0915

Error handling that drops the cause or swallows an exception:
- `scripts/mcp_servers/file/delete_service.py`: 185 B904, 188 B904, 293 B904, 295 B904
- `scripts/mcp_servers/file/read_business.py`: 128 B904, 154 B904, 156 B904, 180 B904, 183 B904, 353 B904, 378 B904
- `scripts/mcp_servers/file/write_service.py`: 237 B904, 241 B904, 290 B904, 292 B904, 308 B904, 312 B904, 355 B904, 358 B904, 402 B904, 405 B904
- `scripts/mcp_servers/mdq/mdq_server.py`: 358 B904
- `scripts/mcp_servers/mdq/mdq_service.py`: 562 B904
- `scripts/mcp_servers/shell/shell_execution_plan.py`: 232 B904
- `scripts/mcp_servers/shell/shell_service_static_helpers.py`: 664 B904

Python idiom: pathlib, comprehensions, context managers, simpler conditions:
- `scripts/mcp_servers/audit.py`: 151 PTH111
- `scripts/mcp_servers/dedup_gate.py`: 423 SIM105
- `scripts/mcp_servers/file/common.py`: 314 PTH116
- `scripts/mcp_servers/file/read_static_helpers.py`: 82 SIM105, 120 PERF401
- `scripts/mcp_servers/file/write_service.py`: 100 SIM105, 234 PTH105
- `scripts/mcp_servers/git/format_output.py`: 68 SIM105, 80 SIM105, 151 PERF401, 153 PERF401, 155 PERF401
- `scripts/mcp_servers/git/git_server.py`: 148 PTH110, 157 PTH112, 157 PTH118, 160 PTH113, 160 PTH118
- `scripts/mcp_servers/git/repository_state.py`: 411 PTH111, 527 SIM103
- `scripts/mcp_servers/mdq/indexer.py`: 75 SIM105
- `scripts/mcp_servers/shell/shell_audit_details.py`: 73 PTH119
- `scripts/mcp_servers/shell/shell_execution_plan.py`: 103 PTH119, 104 PTH119
- `scripts/mcp_servers/shell/shell_service_static_helpers.py`: 202 PTH118, 203 PTH114, 207 PTH113, 219 PTH100
- `scripts/mcp_servers/shell/subprocess_runner.py`: 218 SIM105, 224 SIM105, 232 SIM105
- `scripts/mcp_servers/web_search/search_provider.py`: 271 SIM108

Magic numbers to name:
- `scripts/mcp_servers/bounded_fetch.py`: 131 PLR2004, 131 PLR2004, 133 PLR2004, 133 PLR2004, 266 PLR2004, 266 PLR2004
- `scripts/mcp_servers/cicd/cicd_server.py`: 220 PLR2004
- `scripts/mcp_servers/cicd/cicd_service_github_actions_job.py`: 98 PLR2004, 98 PLR2004, 103 PLR2004, 103 PLR2004, 103 PLR2004
- `scripts/mcp_servers/git/git_ref_validation.py`: 39 PLR2004
- `scripts/mcp_servers/git/git_server.py`: 216 PLR2004
- `scripts/mcp_servers/git/write_reconciliation.py`: 121 PLR2004
- `scripts/mcp_servers/mdq/parser.py`: 281 PLR2004

`Any` annotations to narrow where a concrete type exists:
- `scripts/mcp_servers/git/repository_state.py`: 91 ANN401, 180 ANN401, 180 ANN401, 180 ANN401
- `scripts/mcp_servers/github/github_service_security.py`: 177 ANN401, 240 ANN401, 248 ANN401
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`: 59 ANN401, 70 ANN401, 81 ANN401, 156 ANN401
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`: 159 ANN401
- `scripts/mcp_servers/shell/shell_server.py`: 287 ANN401, 294 ANN401
- `scripts/mcp_servers/web_search/web_search_server.py`: 129 ANN401, 140 ANN401, 148 ANN401

## Reason for Change
The owner asked for this pass; the sites above are harder to read, test, and diagnose than they need to be.

## Implementation Intent
Extract cohesive private helpers, chain causes, apply the idiom, and name constants. A site stays unchanged when the change would alter behavior, a public contract, or a test seam; the Plan records that reason.

## Target Files or Areas
- `scripts/mcp_servers/audit.py`
- `scripts/mcp_servers/bounded_fetch.py`
- `scripts/mcp_servers/cicd/cicd_server.py`
- `scripts/mcp_servers/cicd/cicd_service_github_actions_job.py`
- `scripts/mcp_servers/cicd/cicd_service_guards.py`
- `scripts/mcp_servers/control_api.py`
- `scripts/mcp_servers/dedup_gate.py`
- `scripts/mcp_servers/dispatch.py`
- `scripts/mcp_servers/file/common.py`
- `scripts/mcp_servers/file/delete_service.py`
- `scripts/mcp_servers/file/read_business.py`
- `scripts/mcp_servers/file/read_static_helpers.py`
- `scripts/mcp_servers/file/write_service.py`
- `scripts/mcp_servers/git/format_output.py`
- `scripts/mcp_servers/git/git_ref_validation.py`
- `scripts/mcp_servers/git/git_server.py`
- `scripts/mcp_servers/git/repository_state.py`
- `scripts/mcp_servers/git/write_protection_pipeline.py`
- `scripts/mcp_servers/git/write_reconciliation.py`
- `scripts/mcp_servers/github/github_service_security.py`
- `scripts/mcp_servers/health_response.py`
- `scripts/mcp_servers/mdq/index_decision.py`
- `scripts/mcp_servers/mdq/indexer.py`
- `scripts/mcp_servers/mdq/mdq_server.py`
- `scripts/mcp_servers/mdq/mdq_service.py`
- `scripts/mcp_servers/mdq/parser.py`
- `scripts/mcp_servers/mdq/search.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
- `scripts/mcp_servers/shell/shell_audit_details.py`
- `scripts/mcp_servers/shell/shell_execution_plan.py`
- `scripts/mcp_servers/shell/shell_server.py`
- `scripts/mcp_servers/shell/shell_service_static_helpers.py`
- `scripts/mcp_servers/shell/subprocess_runner.py`
- `scripts/mcp_servers/web_search/search_provider.py`
- `scripts/mcp_servers/web_search/web_search_server.py`

## Required Changes
- Resolve each listed site, or record why it stays.
- Keep documentation that names a moved or removed symbol in step.

## Constraints
- No behavior change: exception types, messages, log text, return values, and ordering stay as they are.
- `TRY003`, `TRY004`, and `PLR0913` are not in scope: they would change exception types or signatures.

## Acceptance Criteria
- The listed checks report only the sites recorded as intentionally unchanged.
- Existing tests, ruff, mypy, and lint-imports pass.

## Testing Expectations
Existing tests of the listed modules, then the full suite and diff-cover.

## Documentation Impact
Update documents only where they name a moved or removed symbol.

## Out of Scope
- New features and behavior changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Read each site before changing it. Make the smallest change that resolves it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-205527
- **Related target files**: `scripts/mcp_servers/audit.py`, `scripts/mcp_servers/bounded_fetch.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions_job.py`, `scripts/mcp_servers/cicd/cicd_service_guards.py`, `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/file/common.py`, `scripts/mcp_servers/file/delete_service.py`, `scripts/mcp_servers/file/read_business.py`, `scripts/mcp_servers/file/read_static_helpers.py`, `scripts/mcp_servers/file/write_service.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/git_ref_validation.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/write_reconciliation.py`, `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/health_response.py`, `scripts/mcp_servers/mdq/index_decision.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `scripts/mcp_servers/mdq/parser.py`, `scripts/mcp_servers/mdq/search.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/shell/shell_audit_details.py`, `scripts/mcp_servers/shell/shell_execution_plan.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/shell_service_static_helpers.py`, `scripts/mcp_servers/shell/subprocess_runner.py`, `scripts/mcp_servers/web_search/search_provider.py`, `scripts/mcp_servers/web_search/web_search_server.py`
