## Goal
- Add the three missing request models and the `history_context` bounds so the models are the single source of both the published schema and the argument validation (REQ-001, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`; its companion test `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`.
- Not in scope: the service, the tools module, `scripts/rag/`; making the models strict (UNK-02).

## Assumptions
- Plan decisions applied (Plan Unknowns, all non-blocking, each with a recommended option that this procedure applies): UNK-01 validate in the service formatters and not at the `/v1/call_tool` boundary, so every error text stays; UNK-02 keep the models non-strict (plain `BaseModel`), so no `additionalProperties: false` appears; UNK-03 the approved schema differences are exactly `debug.default: false`, `lang.default: null`, and the omitted empty `required` list; UNK-04 the new `history_context` enforcement is reported as a behavior change in the implementation record.
- The dispatch path turns a handler `ValueError` (a pydantic `ValidationError` is one) into a `Validation error: ...` result (`scripts/mcp_servers/dispatch.py:624-627`, `:675-686`; read in this cycle), so a `history_context` failure that the text table does not cover surfaces through that path.
- Consumer scan (`rg "RagRunRequest|_blank_text_error" scripts tests`): `RagRunRequest` is used by `rag_pipeline_models.py`, `rag_pipeline_service.py`, and the rag_pipeline service tests; `_blank_text_error` is private to `rag_pipeline_service.py`. No other importer exists.
- Measured on candidate models in this planning cycle: generated schemas equal the current literals for `rag_debug_pipeline` and `rag_delete_document`; `rag_run_pipeline` differs only by `debug.default`; `rag_list_documents` differs only by `lang.default` and the omitted empty `required`; `SkipJsonSchema[None] | Literal["ja", "en"]` keeps `lang` a plain enum, where `Literal[...] | None` would publish an `anyOf` form.
- This procedure runs after the characterization procedure (seq 1) is green on the unchanged tree.
- The bound constants `_LIMIT_MIN, _LIMIT_MAX = 1, 200` live in `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` today (`:66`), and the tools test imports them from there; the service imports from the models module, so the models module cannot import from the service. The constants move to the models module as `LIMIT_MIN` (new)/`LIMIT_MAX` (new) and the service keeps `_LIMIT_MIN`/`_LIMIT_MAX` as imported aliases (done in the service procedure), so the tools test import keeps working.
- Overlap judgment: no other open Plan targets these files.

## Design decisions
- The models stay plain `BaseModel` subclasses (not `StrictRequestModel`): an undeclared argument stays ignored as today (UNK-02).
- `query`: non-blank, value kept as sent. A `str` with `min_length=1` plus an `AfterValidator` (new) that rejects whitespace-only text and returns the value unchanged. It must NOT strip: the pipeline receives the query exactly as sent today. The schema shows only `minLength: 1`.
- `url`: `Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]`: the stripped value is kept (today's delete uses the stripped url) and a blank url fails `min_length`.
- `limit`: `int` with `ge`/`le` from the constants, `default=20`, `strict=True`, so a `bool`, a numeric string, and a float are rejected as today.
- `lang`: `SkipJsonSchema[None] | Literal["ja", "en"]` with `default=None`, so an omitted or `None` value means no filter, and the schema stays a plain enum (measured: only `default: null` is added).
- `history_context`: `list[Annotated[str, Field(max_length=1000)]]` with `max_length=10` on the list, on `RagRunRequest` and `RagDebugRequest` (new) alike (REQ-004).
- Field descriptions are copied verbatim from the current schema literals so the descriptions do not drift.

## Alternatives considered
- `Literal["ja", "en"] | None`: rejected, it publishes `anyOf`, a larger schema change.
- `StringConstraints(strip_whitespace=True)` for `query`: rejected, it would change what the pipeline receives.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`

### Procedure
1. Move the bound constants here and add the imports.
2. Add the history bounds and the blank-text rule to `RagRunRequest`.
3. Add `RagDebugRequest` (new), `RagListDocumentsRequest` (new), and `RagDeleteDocumentRequest` (new) after it.
4. Run the characterization test, which must stay green (the tools still hold literals).

### Method
- Imports: `from typing import Annotated, Any, Literal, TypedDict` (extend the existing `typing` import), and from pydantic `AfterValidator, StringConstraints`; `from pydantic.json_schema import SkipJsonSchema`.
- `LIMIT_MIN` (new), `LIMIT_MAX` (new): `LIMIT_MIN, LIMIT_MAX = 1, 200`, placed in the section above the request models.
- `_reject_blank` (new): `_reject_blank(value: str) -> str` raises `ValueError("must not be blank")` when `not value.strip()`, else returns `value` unchanged.
- `NonBlankText` (new): `Annotated[str, Field(min_length=1), AfterValidator(_reject_blank)]`. `StrippedUrl` (new): `Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]`. `HistoryContext` (new): `Annotated[list[Annotated[str, Field(max_length=1000)]], Field(max_length=10, description="Recent user utterances used only for MQE.")]` with `default_factory=list` supplied on each field.
- `RagRunRequest` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:227`): `query: NonBlankText = Field(..., description="Original user query.")`; `history_context` with the bounds and the description above; `debug: bool = Field(default=False, description="Return intermediate outputs when true.")`.
- `RagDebugRequest` (new): `query` and `history_context` as `RagRunRequest`, without `debug`.
- `RagListDocumentsRequest` (new): `lang` and `limit` as under Design decisions, descriptions `Filter by language ('ja' or 'en').` and `Max results (1 to 200, default 20).`.
- `RagDeleteDocumentRequest` (new): `url: StrippedUrl = Field(..., description="Exact document URL to delete.")`.

### Details
- Keep every existing class and name in the module; only `RagRunRequest` changes. Do not touch `RagRunResponse`, `RagDebugResponse`, or the config classes.
- Check the generated schemas with `build_input_schema(<model>)`: they must equal the snapshot except the three approved differences.

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` (modify)
  - Procedure: append a test class `TestRequestModels` (new); keep every existing test.
  - Cases: `query` blank, whitespace-only, `None`, and `3` are rejected, and `"  hello  "` is kept unchanged; `history_context` of 10 entries passes and 11 is rejected, an entry of 1000 characters passes and 1001 is rejected, on both `RagRunRequest` and `RagDebugRequest` (new); `limit` accepts 1, 200, and the default 20, and rejects 0, 201, `True`, `"5"`, and `2.5`; `lang` accepts `ja`, `en`, and `None`, and rejects `fr`; `url` is stripped (`"  u  "` becomes `"u"`) and a blank `url` is rejected; an undeclared argument is ignored (non-strict, UNK-02).
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py -q`.

## Compatibility considerations
- Published schemas change only by the three approved differences (UNK-03) once the tools procedure lands; this procedure alone changes no published schema.
- `RagRunRequest` now rejects an eleventh `history_context` entry and an entry over 1000 characters: inputs the published schema already refused (UNK-04, REQ-004). Report it in the implementation record.

## Security considerations
- Validation gets stricter for `history_context` only; no secret or permission path is touched.

## Rollback considerations
- Revert the commit; the service and tools procedures depend on these models, so revert them with it.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Unit on the models | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py -q` | Passes |
| Characterization | Unchanged behavior | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_schema_characterization.py -q` | Stays green |
| Static | ruff, mypy, import contracts | `uv run ruff check scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `uv run mypy scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `uv run lint-imports` | Clean |

## Completion criteria
- The three models exist and `RagRunRequest` carries the history bounds (AC-1, AC-4).
- The characterization test is still green and the models test passes.

## Out of Scope
- The service, the tools module, `scripts/rag/`; strict models.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the bound constants and add the imports and helper types | Completed | 20261223-074134 | 20261223-074134 | bound constants moved to the models module; helper types added |
| 2 | Add the history bounds and the three models | Completed | 20261223-074134 | 20261223-074134 | history bounds and three models added; model_config drops the root description and keeps required (see note) |
| 3 | Add the companion model tests (Companion test files) | Completed | 20261223-074134 | 20261223-074134 | TestRequestModels added |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-074134 | 20261223-074134 | ruff, mypy clean; rag_pipeline tests green; lint-imports 10 kept |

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
- **Requirement ID**: REQ-001 (four request models are the schema source), REQ-004 (the history_context bounds are enforced by the model)
- **Source issue**: issues/20261222-100232_mcpconv005_rag-pipeline-schema-models.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221956_mcpconv005_rag-pipeline-schema-models.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-065534
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`
