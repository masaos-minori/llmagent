# Enforce that every tool `inputSchema` is generated from a request model

## Priority
Medium

## Summary
`docs/22_mcp/mcp_07_tool_schema_export_policy.md` says every server builds `inputSchema` from its request model through `build_input_schema()`. Only `rag_pipeline` does not. Add a check that rejects a hand-written `inputSchema` dictionary, and record the single current exception until issues/20261222-100232_mcpconv005_rag-pipeline-schema-models.md removes it.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 2026-12-22.

- `Documentation only`: `mcp_07` "Design Constraints" states the shared-source rule "applies to every server, shell included" and that the published schema carries the bounds and required list the model declares, so the wire contract equals the enforced contract.
- `Explicit in code`: every `*_tools.py` module calls `build_input_schema()` (`scripts/mcp_servers/request_contract.py`), except `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, which writes four `inputSchema` dictionaries by hand (`rag_run_pipeline`, `rag_debug_pipeline`, `rag_list_documents`, `rag_delete_document`).
- `Explicit in code`: `tests/mcp_servers/test_tool_schema_contract.py` validates every tool entry against the schema-2.1 field contract and tool-name coverage, but does not inspect how `inputSchema` was produced.
- `Explicit in code`: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` pins the hand-written `rag_list_documents` bounds against service constants, which is a manual substitute for the model-derived guarantee.
- Prior art: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` and `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md` fixed the same class of gap for the file, git, and web-search servers.

## Problem
Nothing prevents a new or edited tool from publishing a schema that the server does not enforce, or the reverse. The one existing case has this shape.

## Reason for Change
The rule is documented but unenforced, and one server already deviates. Enforcing it keeps the published and enforced contracts identical, which `mcp_07` relies on. It is not time-sensitive.

## Implementation Intent
- Add a static check over all `TOOL_LIST` modules: an entry whose `inputSchema` is a dictionary literal, or otherwise not produced by `build_input_schema()`, is a finding. Prefer AST inspection of the tools modules over inspecting runtime values, since a generated schema and a literal one look identical at runtime.
- Keep the existing exception as an explicit, dated record naming `rag_pipeline_tools.py`, with the same record shape (rule, module, reason, owner, expiry) the MDQ boundary test already uses, so issues/20261222-100232_mcpconv005_rag-pipeline-schema-models.md deletes the record when it lands.
- Do not change any schema in this issue.

## Target Files or Areas
- `tests/mcp_servers/test_tool_schema_contract.py` or a new test module beside it
- `tests/mcp_servers/_boundary_ast.py` (reference for the exception record shape)
- `docs/22_mcp/mcp_07_tool_schema_export_policy.md` (verification paragraph)

## Required Changes
- Add the AST-based check with the exception record.
- Add negative tests: a literal `inputSchema`, and a module that builds one without `build_input_schema()`.
- Mention the check in the Verification paragraph of `mcp_07`.

## Constraints
- No production code change.
- The check must not import server modules that load configuration at import time; use AST parsing.
- The exception must carry an owner and an expiry, following the repository's exception-record convention.

## Acceptance Criteria
- The check passes on the current tree with exactly one exception record (`rag_pipeline`).
- It fails when a literal `inputSchema` is added to any other tools module.
- It fails when the exception record outlives its expiry or names a module that no longer has a literal schema.

## Testing Expectations
- Unit tests for the three outcomes above with synthetic module source.
- `uv run python tools/check_test_taxonomy.py` and the standard gates.

## Documentation Impact
Yes, small: the Verification paragraph of `mcp_07`. Do not copy the tool field list (`skills/DESIGN.md` "Avoid implementation-reference duplication").

## Out of Scope
- Migrating `rag_pipeline` (issues/20261222-100232_mcpconv005_rag-pipeline-schema-models.md).
- Changing the Tool Entry Contract fields.
- Where each server validates arguments (shared boundary registration versus handler level).

## Dependencies
- issues/20261222-100232_mcpconv005_rag-pipeline-schema-models.md depends on this issue: it removes the exception record added here.
- Prior work not to duplicate: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md`, `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`.

## Unresolved Questions
- Decision needed: whether the check also requires every request model to extend `StrictRequestModel`. This is stricter than `mcp_07` states; today GitHub and mdq models may differ. Verify before adding.
- Needs confirmation: whether `shell` and `cicd` publish schemas that satisfy the rule through `build_input_schema()` on non-strict models, which `mcp_07` explicitly permits for `ShellRunRequest`.

## AI Implementation Instruction
- Do not modify any `*_tools.py` module.
- Reuse the exception-record shape of `tests/mcp_servers/test_mdq_rag_boundary.py` rather than inventing a new one.
- Stop and report if the check finds a second violation.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-100231
- **Related target files**: `tests/mcp_servers/test_tool_schema_contract.py`, `scripts/mcp_servers/request_contract.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
