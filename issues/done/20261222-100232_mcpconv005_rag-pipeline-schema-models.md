# Generate the rag-pipeline tool schemas from request models and validate arguments with them

## Priority
Medium

## Summary
`rag_pipeline_tools.py` publishes four hand-written `inputSchema` dictionaries, and `rag_pipeline_service.py` validates arguments by hand with `args.get(...)`. Replace both with strict request models and `build_input_schema()`, as the other servers do, without changing the accepted or published contract.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 2026-12-22.

- `Explicit in code`: `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` holds literal `inputSchema` dictionaries for `rag_run_pipeline`, `rag_debug_pipeline`, `rag_list_documents`, and `rag_delete_document`.
- `Explicit in code`: `rag_pipeline_models.py` defines `RagRunRequest(BaseModel)` (query, history_context, debug). It is a plain `BaseModel`, not the strict base, and only the two pipeline tools use it. `rag_list_documents` (`lang`, `limit`) and `rag_delete_document` (`url`) have no model.
- `Explicit in code`: `rag_pipeline_service.py` validates by hand: `_blank_text_error(args, "query")`, a `lang` membership test, an integer-range test on `limit` with bounds `_LIMIT_MIN`/`_LIMIT_MAX`, and a string/strip test on `url`.
- `Explicit in code`: the file, git, and web-search tools modules register request models with `register_model_validator()` so `CallToolRequest.validate_args()` enforces the model before dispatch; the rag-pipeline module does not. GitHub and mdq validate in their handlers (`_validate_request`). So there is more than one accepted validation placement.
- `Strongly implied by code`: `rag_delete_document` is the side-effecting tool of this server, and its argument check lives in the service formatter (`fmt_delete_document`), which `dispatch_tool` calls after it has acquired the durable dedup lease. A boundary-registered model would reject a malformed call before the lease (as `mcp_03_01` "Validation order" states for registered models).
- `Explicit in code`: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` pins the published `limit` bounds against the service constants, which a model-derived schema would make structural.
- `Needs confirmation`: the published `rag_run_pipeline` `history_context` schema has `maxItems: 10` and per-item `maxLength: 1000`, which `RagRunRequest` does not declare. The runtime enforcement of those bounds was not located.

## Problem
The published schema and the enforced contract are written twice and can drift, which `mcp_07` forbids by rule. The one pinned drift guard covers only `limit`.

## Reason for Change
This is the only server that does not follow the shared schema rule. Closing it lets the rule be enforced by issues/20261222-100231_mcpconv004_input-schema-source-rule.md without an exception. It is a maintainability and contract-consistency change, not a defect with observed impact.

## Implementation Intent
- Introduce one strict request model per tool (four models), declared in `rag_pipeline_models.py`, carrying the bounds the current schema and service already state, including the history bounds if they are confirmed to be enforced today.
- Build each `inputSchema` with `build_input_schema()` and remove the literal dictionaries.
- Validate arguments with the models; remove the hand checks they replace, and keep every user-visible error message that tests or documents pin.
- Choose the validation placement (shared boundary registration or handler level) from the servers' existing patterns and record the choice; prefer the shared boundary registration used by the file, git, and web-search servers, since it runs before the dedup lease.
- Preserve the published contract: property names, types, bounds, defaults, and the required list must be identical before and after, except where the current schema and the runtime disagree, which is reported, not silently chosen.

## Target Files or Areas
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py`, `test_rag_pipeline_models.py`, `test_rag_pipeline_mcp_service.py`
- `tests/mcp_servers/test_tool_schema_contract.py`

## Required Changes
- Add the four strict request models.
- Generate the four schemas from them.
- Replace the hand validation with model validation; keep the error texts that callers see.
- Snapshot the old schemas before the change and assert equality after, as the characterization pin.
- Remove the exception record added by issues/20261222-100231_mcpconv004_input-schema-source-rule.md.

## Constraints
- Tool names, argument names, and documented bounds must not change.
- The `rag_delete_document` side-effect class, idempotency, and audit behavior must not change.
- Do not change `scripts/rag/` pipeline behavior.

## Acceptance Criteria
- No literal `inputSchema` remains in `rag_pipeline_tools.py`.
- The published schemas equal the pre-change snapshots, or each difference is listed and approved in the Plan.
- Invalid arguments are rejected with the same error text as before for each hand-written check.
- `tests/mcp_servers/test_tool_schema_contract.py` and the issues/20261222-100231_mcpconv004_input-schema-source-rule.md check pass with no exception record for this server.

## Testing Expectations
- Characterization tests first (schema snapshot and error texts), then the migration.
- Model unit tests for each bound; service tests for each error path; one dispatch-level test proving a rejected call never acquires a dedup lease for `rag_delete_document`.
- `tests/mcp_servers/rag_pipeline/`, `tests/mcp_servers/test_tool_schema_contract.py`, ruff, mypy, bandit, import-linter.

## Documentation Impact
Possibly: `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` if it states how arguments are validated. Record boundaries and failure behavior only, not the field list.

## Out of Scope
- Changes to retrieval, rerank, or MQE behavior (see `issues/20261221-041235_ragrev001_mqe-history-context-unused.md` and `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md`, which touch the same service module).
- Renaming tools or arguments.
- Changing which placement other servers use.

## Dependencies
- Depends on issues/20261222-100231_mcpconv004_input-schema-source-rule.md (this issue removes its exception record).
- Overlaps target files with `issues/20261221-041236_ragrev002_pipeline-last-state-shared.md` (`rag_pipeline_service.py`) and, by reference, `issues/20261221-041235_ragrev001_mqe-history-context-unused.md` (the `history_context` schema). Order: land the schema change in a way that rebases cleanly, or sequence it after them; decide in the Plan.

## Unresolved Questions
- Needs confirmation: where the `history_context` bounds (`maxItems`, per-item `maxLength`) are enforced at runtime, if anywhere.
- Decision needed: shared-boundary registration versus handler-level validation (see Implementation Intent).
- Decision needed: whether `RagRunRequest` should become strict (rejecting undeclared arguments), which tightens the wire contract.

## AI Implementation Instruction
- Write the characterization snapshot before editing any production file.
- Keep the diff to the three `rag_pipeline` modules and their tests.
- Do not change error texts, tool names, or argument names.
- Stop and report if the snapshot and the runtime disagree.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-100232
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py`
