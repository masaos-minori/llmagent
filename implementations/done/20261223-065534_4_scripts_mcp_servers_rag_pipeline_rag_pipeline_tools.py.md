## Goal
- Replace the four literal `inputSchema` dictionaries with `build_input_schema(<model>)` so no literal remains in the tools module (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`; its companion test `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py`.
- Not in scope: any other field of the tool entries (name, description, flags); the models and service.

## Assumptions
- Plan decisions applied (Plan Unknowns, all non-blocking, each with a recommended option that this procedure applies): UNK-01 validate in the service formatters and not at the `/v1/call_tool` boundary, so every error text stays; UNK-02 keep the models non-strict (plain `BaseModel`), so no `additionalProperties: false` appears; UNK-03 the approved schema differences are exactly `debug.default: false`, `lang.default: null`, and the omitted empty `required` list; UNK-04 the new `history_context` enforcement is reported as a behavior change in the implementation record.
- The dispatch path turns a handler `ValueError` (a pydantic `ValidationError` is one) into a `Validation error: ...` result (`scripts/mcp_servers/dispatch.py:624-627`, `:675-686`; read in this cycle), so a `history_context` failure that the text table does not cover surfaces through that path.
- Consumer scan (`rg "RagRunRequest|_blank_text_error" scripts tests`): `RagRunRequest` is used by `rag_pipeline_models.py`, `rag_pipeline_service.py`, and the rag_pipeline service tests; `_blank_text_error` is private to `rag_pipeline_service.py`. No other importer exists.
- Measured on candidate models in this planning cycle: generated schemas equal the current literals for `rag_debug_pipeline` and `rag_delete_document`; `rag_run_pipeline` differs only by `debug.default`; `rag_list_documents` differs only by `lang.default` and the omitted empty `required`; `SkipJsonSchema[None] | Literal["ja", "en"]` keeps `lang` a plain enum, where `Literal[...] | None` would publish an `anyOf` form.
- This procedure runs after the models procedure (seq 2); the characterization test (seq 1) compares the generated schemas with the snapshot through the approved-difference function.
- The `limit` pins of `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` import `_LIMIT_MAX, _LIMIT_MIN` from the service and stay valid (the service keeps those names).

## Design decisions
- Only the `inputSchema` value of each of the four entries changes; every other key, including `description`, flags, and `policy_version`, is left as is.
- Mapping: `rag_run_pipeline` uses `RagRunRequest`, `rag_debug_pipeline` uses `RagDebugRequest`, `rag_list_documents` uses `RagListDocumentsRequest`, `rag_delete_document` uses `RagDeleteDocumentRequest`.

## Alternatives considered
- N/A: the approach is fixed by the Plan.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`

### Procedure
1. Add the imports.
2. Replace the four literals.
3. Run the schema contract test, the input-schema-source check, and the characterization test.

### Method
- Imports: `from mcp_servers.request_contract import build_input_schema` and `from mcp_servers.rag_pipeline.rag_pipeline_models import RagDebugRequest, RagDeleteDocumentRequest, RagListDocumentsRequest, RagRunRequest`, placed with the existing first-party imports (`from mcp_servers.models import McpTool`).
- Each entry (`scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py:17,55,89,124`): `"inputSchema": build_input_schema(<model>),`.
- Update the module docstring with one sentence: every `inputSchema` is generated from its request model through `build_input_schema()`, as the sibling tools modules say.

### Details
- Check the import direction with `lint-imports` (a tools module already imports models in the sibling servers). The server module imports the tools module and the models module at import time; no cycle is introduced because the models module does not import the tools module.

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` (modify)
  - Procedure: keep the `limit` pins as the structural check; add one parametrized test.
  - Cases: for each of the four tool names, the published `inputSchema` equals `build_input_schema(<model>)`, so a literal that drifts from its model fails.
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_schema_characterization.py -q`.

## Compatibility considerations
- The published schemas change only by the three approved differences (UNK-03): `debug.default: false`, `lang.default: null`, and the omitted empty `required` for `rag_list_documents`. Tool names, argument names, and policy fields are unchanged (REQ-006).

## Security considerations
- N/A: schema generation only.

## Rollback considerations
- Revert the commit; the models and service remain valid.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` | Tools tests plus the characterization test | `uv run pytest tests/mcp_servers/rag_pipeline/ tests/mcp_servers/test_tool_schema_contract.py -q` | Passes; the generated schemas equal the snapshot except the approved differences |
| Static | ruff, mypy, bandit, import contracts | `uv run ruff check scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, `uv run mypy scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, `uv run bandit -q scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, `uv run lint-imports` | Clean |

## Completion criteria
- No literal `inputSchema` remains in the module and `tests/mcp_servers/test_tool_schema_contract.py` passes (AC-1).
- The characterization test holds with only the approved differences (AC-3).

## Out of Scope
- The models and service; any other tool field.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the four literals with `build_input_schema()` and update the docstring | Completed | 20261223-074134 | 20261223-074134 | four literals replaced by build_input_schema; docstring updated |
| 2 | Add the companion tools test (Companion test files) | Completed | 20261223-074134 | 20261223-074134 | model-equality test added |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-074134 | 20261223-074134 | tools, schema contract, characterization tests green; ruff, mypy, bandit clean |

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
- **Requirement ID**: REQ-001 (no literal inputSchema remains; the four schemas come from build_input_schema)
- **Source issue**: issues/20261222-100232_mcpconv005_rag-pipeline-schema-models.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221956_mcpconv005_rag-pipeline-schema-models.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-065534
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py`
