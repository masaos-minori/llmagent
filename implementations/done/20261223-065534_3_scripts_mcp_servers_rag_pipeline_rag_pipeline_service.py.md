## Goal
- Validate the four tool arguments with the models in the service formatters, map each validation failure to the existing error text, and remove the hand checks and `_blank_text_error` (REQ-002, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`; its companion test `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`.
- Not in scope: the models, the tools module, `rag_pipeline_server.py`, registration of the models at the `/v1/call_tool` boundary (UNK-01 follow-up).

## Assumptions
- Plan decisions applied (Plan Unknowns, all non-blocking, each with a recommended option that this procedure applies): UNK-01 validate in the service formatters and not at the `/v1/call_tool` boundary, so every error text stays; UNK-02 keep the models non-strict (plain `BaseModel`), so no `additionalProperties: false` appears; UNK-03 the approved schema differences are exactly `debug.default: false`, `lang.default: null`, and the omitted empty `required` list; UNK-04 the new `history_context` enforcement is reported as a behavior change in the implementation record.
- The dispatch path turns a handler `ValueError` (a pydantic `ValidationError` is one) into a `Validation error: ...` result (`scripts/mcp_servers/dispatch.py:624-627`, `:675-686`; read in this cycle), so a `history_context` failure that the text table does not cover surfaces through that path.
- Consumer scan (`rg "RagRunRequest|_blank_text_error" scripts tests`): `RagRunRequest` is used by `rag_pipeline_models.py`, `rag_pipeline_service.py`, and the rag_pipeline service tests; `_blank_text_error` is private to `rag_pipeline_service.py`. No other importer exists.
- Measured on candidate models in this planning cycle: generated schemas equal the current literals for `rag_debug_pipeline` and `rag_delete_document`; `rag_run_pipeline` differs only by `debug.default`; `rag_list_documents` differs only by `lang.default` and the omitted empty `required`; `SkipJsonSchema[None] | Literal["ja", "en"]` keeps `lang` a plain enum, where `Literal[...] | None` would publish an `anyOf` form.
- This procedure runs after the models procedure (seq 2); the characterization test (seq 1) must stay green after it.
- A malformed `rag_delete_document` call still acquires its dedup lease before validation, exactly as today (UNK-01); that is not a regression.
- Overlap judgment: no other open Plan targets these files.

## Design decisions
- One table maps a failed field to the existing text: `query` gives `Error: query is required.`; `lang` gives `Error: lang must be 'ja' or 'en'.`; `limit` gives `Error: limit must be an integer between {LIMIT_MIN} and {LIMIT_MAX}.`; `url` gives `Error: url must be a string.` for a missing or non-string value and `Error: url is required.` for a blank one. The text is chosen from the first error whose field is in the table.
- A failure outside the table (the `history_context` bounds, or a `debug` coercion error) is re-raised so dispatch returns `Validation error: ...`; this is new text only for inputs the published schema already refused (UNK-04).
- Missing optional arguments keep today's defaults (`limit` 20, no `lang`, `debug` false, empty history).
- `_LIMIT_MIN`/`_LIMIT_MAX` stay importable from the service (the tools test imports them) as aliases of the models module constants.

## Alternatives considered
- Register the models at the dispatch boundary: rejected by the Plan (UNK-01), it would replace every pinned text with `Validation error: model ...`.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`

### Procedure
1. Import the models and the bound constants; keep the module-level names.
2. Add the error table and the validation helper; remove `_blank_text_error`.
3. Rewrite the four formatters to validate through the models.
4. Run the characterization test and the service tests.

### Method
- Imports from `mcp_servers.rag_pipeline.rag_pipeline_models`: add `LIMIT_MAX`, `LIMIT_MIN`, `RagDebugRequest`, `RagDeleteDocumentRequest`, `RagListDocumentsRequest`; and `from pydantic import BaseModel, ValidationError`.
- `_LIMIT_MIN, _LIMIT_MAX` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:66`): replace the literal with `_LIMIT_MIN, _LIMIT_MAX = LIMIT_MIN, LIMIT_MAX`.
- `_blank_text_error` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:72-77`): delete it. The consumer scan shows only the four formatters call it.
- `_ARG_ERRORS` (new): `dict[str, Callable[[str], str]]` keyed by field name; each value takes the pydantic error type and returns the text above (for `url`, a string-type or missing-value error gives the "must be a string" text and any other error gives the "is required" text).
- `_validated` (new): `_validated(model: type[M], args: ToolArgs) -> M | str` (with a `TypeVar` bound to `BaseModel`): builds the model from `args` (passing only the model's own field names so undeclared arguments stay ignored), returns the instance, or on a `ValidationError` returns the text for the first error whose `loc[0]` is in `_ARG_ERRORS` (new); when no error is in the table it re-raises.
- `fmt_run_pipeline` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:221`): `req = self._validated(RagRunRequest, args)`; return it when it is a `str`; the rest of the method is unchanged.
- `fmt_list_documents`: `req = self._validated(RagListDocumentsRequest, args)`; return it when it is a `str`; call `self._doc_mgr.list_documents(req.lang, req.limit)`; the row formatting is unchanged.
- `fmt_delete_document`: `req = self._validated(RagDeleteDocumentRequest, args)`; return it when it is a `str`; `url = req.url`; the delete and the `Deleted:`/`Not found:` texts are unchanged.
- `fmt_debug_pipeline`: `req = self._validated(RagDebugRequest, args)`; because `run_debug_pipeline` takes a `RagRunRequest` today, build `RagRunRequest(query=req.query, history_context=req.history_context)` from it (same values), so `run_debug_pipeline`'s signature is unchanged.

### Details
- The hand checks being removed: the `lang` membership test, the `raw_limit` bool/int/range test, the `raw_url` str/strip tests, and `_blank_text_error`. Every behavior they gave is pinned by the characterization test.
- Keep the formatters `async` and their return types as they are.

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` (modify)
  - Procedure: keep every existing pinned-text test unchanged (`:554-589`); add cases under `TestServiceBoundaryArguments`.
  - Cases: a whitespace-only `query` for both query tools; a `bool` and a numeric-string `limit`; a url with surrounding whitespace reaches `delete_document` stripped and the reply names the stripped url; an eleventh `history_context` entry and an over-long entry each raise a `ValidationError` out of `fmt_run_pipeline` and `fmt_debug_pipeline` (the dispatch path turns it into `Validation error:`); a `query` with surrounding whitespace reaches the pipeline unchanged.
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py -q`.

## Compatibility considerations
- Every existing error text is returned unchanged for the same inputs (REQ-002); the only new rejection is the `history_context` bound the published schema already refused (UNK-04, report it in the implementation record). Tool names, argument names, side-effect class, idempotency, and audit behavior are unchanged (REQ-006).

## Security considerations
- Validation moves from hand checks to the models with the same accept and reject sets; the delete tool still deletes by the stripped url only after validation.

## Rollback considerations
- Revert the commit; the models stay valid on their own.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Service unit tests and the characterization test | `uv run pytest tests/mcp_servers/rag_pipeline/ -q` | Passes; the characterization test is still green |
| Static | ruff, mypy, bandit, import contracts | `uv run ruff check scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `uv run mypy scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `uv run bandit -q scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `uv run lint-imports` | Clean |
| Coverage | diff-cover on the three production files | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | At or above the threshold |

## Completion criteria
- No hand check and no `_blank_text_error` remain; every pinned text is returned unchanged (AC-2).
- The delete call uses the stripped url; the `history_context` bounds are enforced (AC-4).

## Out of Scope
- The models and tools modules; the `/v1/call_tool` boundary; `scripts/rag/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Import the models and constants and add the error table and `_validated` (new) | Completed | 20261223-074134 | 20261223-074134 | models, constants, _ARG_ERRORS, _validated added |
| 2 | Rewrite the four formatters and remove the hand checks | Completed | 20261223-074134 | 20261223-074134 | four formatters rewritten; _blank_text_error and hand checks removed |
| 3 | Add the companion service tests (Companion test files) | Completed | 20261223-074134 | 20261223-074134 | service tests added |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-074134 | 20261223-074134 | ruff, mypy, bandit clean; rag_pipeline tests green |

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
- **Requirement ID**: REQ-002 (arguments are validated with the models and every existing text is unchanged), REQ-004 (the history bounds are enforced and reported as a behavior change)
- **Source issue**: issues/20261222-100232_mcpconv005_rag-pipeline-schema-models.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221956_mcpconv005_rag-pipeline-schema-models.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-065534
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`
