## Goal
- Write, and run green on the unchanged tree, a characterization test that snapshots the four published rag_pipeline tool schemas, pins every existing argument error text, and lists the approved schema differences by name, so the migration can be proven behavior-preserving (REQ-003, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new module `tests/mcp_servers/rag_pipeline/test_rag_pipeline_schema_characterization.py` only. It is written and run green BEFORE any production edit of this Plan.
- Not in scope: `scripts/`; the other rag_pipeline tests.

## Assumptions
- Plan decisions applied (Plan Unknowns, all non-blocking, each with a recommended option that this procedure applies): UNK-01 validate in the service formatters and not at the `/v1/call_tool` boundary, so every error text stays; UNK-02 keep the models non-strict (plain `BaseModel`), so no `additionalProperties: false` appears; UNK-03 the approved schema differences are exactly `debug.default: false`, `lang.default: null`, and the omitted empty `required` list; UNK-04 the new `history_context` enforcement is reported as a behavior change in the implementation record.
- The dispatch path turns a handler `ValueError` (a pydantic `ValidationError` is one) into a `Validation error: ...` result (`scripts/mcp_servers/dispatch.py:624-627`, `:675-686`; read in this cycle), so a `history_context` failure that the text table does not cover surfaces through that path.
- Consumer scan (`rg "RagRunRequest|_blank_text_error" scripts tests`): `RagRunRequest` is used by `rag_pipeline_models.py`, `rag_pipeline_service.py`, and the rag_pipeline service tests; `_blank_text_error` is private to `rag_pipeline_service.py`. No other importer exists.
- Measured on candidate models in this planning cycle: generated schemas equal the current literals for `rag_debug_pipeline` and `rag_delete_document`; `rag_run_pipeline` differs only by `debug.default`; `rag_list_documents` differs only by `lang.default` and the omitted empty `required`; `SkipJsonSchema[None] | Literal["ja", "en"]` keeps `lang` a plain enum, where `Literal[...] | None` would publish an `anyOf` form.
- Today only the `limit` bounds are pinned (`tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py`), and the texts are spread over `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py:554-589`; this module is the single table for both.
- Overlap judgment: no other open Plan targets this file.

## Design decisions
- The snapshot holds the four CURRENT schemas as literal expected dicts, copied from `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` at lines 17, 55, 89, 124 before any edit. The published `TOOL_LIST` entry is compared after a normalization function `apply_approved_differences` (new) that applies the approved differences in the direction published-to-snapshot: it removes `default` from `properties.debug` when it is `False`, removes `default` from `properties.lang` when it is `None`, and adds `required: []` when the key is absent and the schema has no required fields. Any other difference fails the comparison. Before the migration the function changes nothing, so the test is green both before and after.
- The error-text table is a list of `(tool, arguments, expected text)` run through the service formatters; whitespace, `bool`, numeric-string, non-string, and missing-argument cases are all in the table so the model validation cannot change them silently.
- Cases that return before the pipeline or the document manager need only `RagPipelineMCPService()`; the cases that reach them (a stripped-url delete, a pass-through query) use the helper style of the existing service tests with `MagicMock`/`AsyncMock`.

## Alternatives considered
- Compare against the generated schema only: rejected, a snapshot of the pre-change literals is the only evidence that nothing else moved.

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_schema_characterization.py` (new)

### Procedure
1. Capture the four current schemas into the module as expected values; capture the current error texts as the table.
2. Add `apply_approved_differences` (new) and the schema test.
3. Add the error-text tests and the behavior pins (stripped url, unchanged query).
4. Run the module on the unchanged tree and confirm it is green; do not edit `scripts/` before this passes.

### Method
- Module docstring: purpose, the approved-difference list (UNK-03), and `Source plan: plans/done/20261222-221956_mcpconv005_rag-pipeline-schema-models.md`. Marker: `pytestmark = pytest.mark.contract` (the taxonomy check confirms it).
- `SNAPSHOT` (new): `dict[str, dict[str, Any]]` mapping each of the four tool names to its current `inputSchema`, exactly as the literals read today (including `"required": []` for `rag_list_documents`, and `history_context` `maxItems` 10 and item `maxLength` 1000 on both query tools).
- `apply_approved_differences` (new): `apply_approved_differences(schema: dict[str, Any]) -> dict[str, Any]` returns a deep copy with the three approved differences undone, as described under Design decisions.
- `published_schema` (new): `published_schema(tool_name: str) -> dict[str, Any]` returns the `inputSchema` of that name from `TOOL_LIST`.
- `ERROR_CASES` (new): a list of `pytest.param(tool, args, expected, id=...)`. Rows: `query` in `["", "   ", "\n\t", None, 3]` for `rag_run_pipeline` and `rag_debug_pipeline` gives `Error: query is required.`; `lang` `"fr"` for `rag_list_documents` gives `Error: lang must be 'ja' or 'en'.`; `limit` in `[0, 201, -1, "5", 2.5, True, None]` gives `Error: limit must be an integer between 1 and 200.`; `url` in `["", "   "]` gives `Error: url is required.`; `url` of `3`, `None`, and an absent `url` give `Error: url must be a string.`.
- Tests: `test_published_schema_equals_the_snapshot` (new) (parametrized over the four tools: `apply_approved_differences(published_schema(name)) == SNAPSHOT[name]`); `test_error_texts_are_unchanged` (new) (parametrized over `ERROR_CASES` (new), awaiting the matching `fmt_*` of a bare `RagPipelineMCPService()`, with `@pytest.mark.asyncio` as the sibling tests do); `test_delete_uses_the_stripped_url` (new) (a `url` of `"  file:///a.md  "` reaches `delete_document` as `"file:///a.md"` and the reply is `Deleted: file:///a.md`); `test_query_is_passed_to_the_pipeline_unchanged` (new) (a `query` of `"  hello  "` reaches `augment_run` as `"  hello  "`: the migration must not strip the query).

### Details
- Each expected text is a literal string, never built from a service constant, so the test pins the wire text.
- Mark `apply_approved_differences` (new) as the one place that names the approved differences; a fourth difference must fail until the owner approves it by editing this function.

## Compatibility considerations
- Test-only file; no public contract changes.

## Security considerations
- N/A: no input, secret, or permission is involved.

## Rollback considerations
- Revert the commit; later procedures of this Plan rely on the module, so revert them with it.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_schema_characterization.py` | Characterization on the unchanged tree | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_schema_characterization.py -q` | Passes BEFORE any `scripts/` edit of this Plan |
| Taxonomy and static | marker, ruff, mypy | `uv run python tools/check_test_taxonomy.py`, `uv run ruff check tests/mcp_servers/rag_pipeline/test_rag_pipeline_schema_characterization.py`, `uv run mypy tests/mcp_servers/rag_pipeline/test_rag_pipeline_schema_characterization.py` | Clean |
| No production change | scope | `git diff --stat -- scripts config` | Empty |

## Completion criteria
- The module is green on the unchanged tree, before the first production edit (AC-3).
- It pins the four snapshots, the full error-text table, the stripped url, and the unchanged query.

## Out of Scope
- `scripts/`; the other rag_pipeline tests (their own procedures).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the snapshot, the approved-difference function, and the schema test | Completed | 20261223-074134 | 20261223-074134 | snapshot, approved-difference function and schema test written |
| 2 | Write the error-text table and the behavior pins | Completed | 20261223-074134 | 20261223-074134 | error-text table, stripped url, and unchanged query pinned |
| 3 | Run the module green on the unchanged tree and run the static checks | Completed | 20261223-074134 | 20261223-074134 | 30 tests green on the unchanged tree (scripts diff empty); ruff, mypy, taxonomy clean |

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
- **Requirement ID**: REQ-003 (published schemas equal the snapshots except the approved differences; characterization first), REQ-002 (every existing error text is pinned)
- **Source issue**: issues/20261222-100232_mcpconv005_rag-pipeline-schema-models.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221956_mcpconv005_rag-pipeline-schema-models.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-065534
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_schema_characterization.py`
