# Enforce the File Tool strict request contract at the MCP HTTP boundary and document it

## Priority
High

## Summary
Validate the whole argument object of every File Tool call against the tool's strict request model on direct `POST /v1/call_tool`, so that discovery, Agent preparation, and direct MCP execution share one contract, then update the security and routing documentation to describe the final enforcement boundary.

## Background
Filed from the local note `memo-issue.md` (Issue 1 of the consolidated File MCP set). Verified against current master on 2026-11-30:
- Confirmed (`Explicit in code`): the File Tool request models derive from `StrictRequestModel` (`extra="forbid"`) in `scripts/mcp_servers/request_contract.py`, and discovery schemas are generated from them with `build_input_schema()`.
- Confirmed (`Explicit in code`): `CallToolRequest.args` in `scripts/mcp_servers/models.py` is an untyped `dict[str, Any]`, and `validate_tool_args()` in `scripts/mcp_servers/tool_validators.py` runs only handwritten per-tool validators.
- Confirmed (`Explicit in code`): the File service entry points (`read_service.py`, `write_service.py`, `delete_service.py`) build the request model from selected keys (for example `path=args["path"]`, `dry_run=args.get("dry_run", False)`), so an unknown top-level key never reaches `model_validate()` and is silently ignored.
- `Needs confirmation`: whether nested objects (for example items of an edit list) are rejected today; nested models are validated when constructed, but no direct-HTTP test was found that proves it.
- `Needs confirmation`: the common security policy (`docs/91_security/security_02_high-risk-tool-common-policy.md`) was not re-read for the exact overstated sentence; the note claims it overstates wire-level enforcement.
Existing related coverage: `tests/mcp_servers/file/test_call_tool_validation.py` covers the disabled-tool gate and validator behavior only.

## Problem
A caller using the direct HTTP route can send arguments the discovery schema forbids and still get a successful call, so the documented and discovered contract differs from the wire contract. The unvalidated keys also bypass the point where approval, durable dedup acquisition, and service execution should be gated by a full validation.

## Reason for Change
The behavior is security-relevant (write and delete tools accept inputs the schema says are rejected), and the documentation currently describes stricter behavior than exists. Fixing the code and the documentation together avoids an intermediate state where they disagree. Priority High: public API behavior of write and delete tools.

## Implementation Intent
Make each File Tool request model the single validation authority for discovery and execution. Validate the entire argument object in the common pre-dispatch path, before approval, dedup acquisition, and handler execution, and hand handlers the validated data. Keep handwritten validators only for constraints that a request model cannot express. Preserve existing valid calls and dry-run behavior. Afterwards describe one uniform contract across discovery, Agent preparation, and direct HTTP calls, without weakening any existing authorization, approval, dedup, or fail-closed behavior.

## Target Files or Areas
- scripts/mcp_servers/models.py
- scripts/mcp_servers/request_contract.py
- scripts/mcp_servers/tool_validators.py
- scripts/mcp_servers/file/ (`read_tools.py`, `write_tools.py`, `delete_tools.py`, `read_service.py`, `write_service.py`, `delete_service.py`, and the three `*_server.py` entry points)
- Direct callers to read before editing: scripts/agent/tool_preparation.py, scripts/agent/tool_arg_validator.py, scripts/shared/runtime_tool.py, scripts/shared/runtime_tool_registry.py
- tests/mcp_servers/file/, tests/mcp_servers/test_request_contract.py, tests/mcp_servers/test_mcp_tool_validators.py, tests/agent/test_tool_preparation.py
- docs/91_security/security_02_high-risk-tool-common-policy.md, docs/22_mcp/mcp_03_01_dispatch-and-routing.md, docs/22_mcp/mcp_07_tool_schema_export_policy.md, docs/22_mcp/mcp_04_01_web-search-file-read-github.md, docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md

## Required Changes
- Create a shared File Tool name-to-request-model registry.
- Invoke `model_validate(args)` from the common pre-dispatch validation path for every File Tool.
- Pass validated model data, or an equivalent validated dump, to the handlers.
- Add direct-HTTP contract tests for every File Tool, including nested unknown fields.
- Update the high-risk policy, dispatch and routing, schema-export, and File server documents to describe the final enforcement boundary.

## Constraints
- Rejection must happen before approval, durable dedup acquisition, and handler execution.
- Existing valid calls and dry-run behavior stay unchanged.
- Do not weaken authorization, approval, deduplication, or fail-closed behavior to make tests pass.
- Documentation follows `skills/DESIGN.md` Docs content policy: describe the contract and boundary, not implementation listings.

## Acceptance Criteria
- [ ] Unknown top-level and nested arguments are rejected over direct HTTP for every File Tool.
- [ ] Existing request-model constraints are enforced over HTTP.
- [ ] Validation failure occurs before approval, dedup acquisition, and handler execution.
- [ ] `/v1/tools`, Agent preparation, and direct MCP execution use the same request model.
- [ ] Existing valid calls and dry-run behavior are unchanged.
- [ ] The documentation no longer claims behavior that differs from the tested wire contract.

## Testing Expectations
- Direct-HTTP unknown-field tests for every File Tool, plus nested-model rejection tests.
- Tests proving a rejected call does not reach approval, dedup, or the service handlers.
- Run the focused File MCP tests first, then the schema consistency tests, ruff, mypy, Markdown lint, and internal-link checks; run `uv run python tools/check_docs_consistency.py --domain mcp` after the documentation edits.

## Documentation Impact
Documentation must be updated: the high-risk common policy, dispatch and routing, schema-export policy, and the File server documents. State the enforcement boundary and failure behavior; do not duplicate field tables.

## Out of Scope
- Regenerating or modifying the combined `22_mcp_all` document.
- Non-File MCP servers' request validation.
- Changes to approval, dedup, or audit behavior beyond ordering validation first.

## Dependencies
- None blocking; this should run first of the File MCP set.
- Edits the same documents as issues/20261130-093454_filemcp002_file-protection-docs-correction.md, issues/20261130-093456_filemcp004_file-posture-config-docs.md, and issues/20261130-093457_filemcp005_audit-docs-write-policy.md (`mcp_04_01` and `mcp_04_02` in particular); serialize the document edits or rebase to avoid conflicts.
- No open issue or in-flight plan under `issues/` or `plans/` touches these files (checked on 2026-11-30). Related archived work: `issues/done/20261119-140516_mcpai009_file-mcp-hardening.md` (schema generation from the shared request model).

## Unresolved Questions
- `不明`: whether nested unknown fields are already rejected over HTTP today.
- `不明`: the exact location of the shared File `call_tool()` endpoint implementation that the common pre-dispatch path should hook into.
- `不明`: the exact sentence in the high-risk policy that overstates wire-level enforcement.

## AI Implementation Instruction
Read all target files, direct callers, tests, and generated outputs before editing. Search `issues/`, `plans/`, and their `done/` directories before creating duplicate work. Update canonical source documents, not combined or generated ones. Add tests before declaring completion, run focused tests first, and preserve behavior outside this issue's scope. Report changed files, commands, results, unresolved risks, and every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-093453
- **Related target files**: `scripts/mcp_servers/models.py`, `scripts/mcp_servers/request_contract.py`, `scripts/mcp_servers/tool_validators.py`, `scripts/mcp_servers/file/`, `tests/mcp_servers/file/`, `docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
