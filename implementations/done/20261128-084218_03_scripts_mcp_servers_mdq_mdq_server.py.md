## Goal

Move the MDQ handler path from per-key argument extraction to whole-mapping validation through the request model, and make the `get_chunk` audit detail read the truncation state from metadata (`REQ-001` validation parity, `REQ-004` `get_chunk` metadata).

## Scope
**Release unit**: N/A: not part of a release unit

- The 7 dispatch handlers (`_handle_search_docs` 212, `_handle_get_chunk` 229, `_handle_outline` 240, `_handle_index_paths` 251, `_handle_refresh_index` 263, `_handle_stats` 275, `_handle_grep_docs` 281 at HEAD `4f968131a`; the Step 3 citations 223, 240, 251, 262, 270, 281, 287 are drift) validate the argument mapping through the model.
- `_build_call_tool_audit_detail()` (355 at HEAD; citation 341 is drift) reads the `get_chunk` truncation state from metadata.
- `_handle_get_chunk` returns text plus metadata, matching the service shape changed by row 04.

## Assumptions

- A validation failure is reported as `MdqValidationError`, which already has an exception handler (`mdq_server.py:124`) and is in the `call_tool` catch set (`_TOOL_LEVEL_ERRORS` 437 at HEAD; citation 433 is drift, caught by `except MdqServiceError` at 496; citation 491 is drift), so the wire behavior stays HTTP 200 with `is_error=True` (501 at HEAD; citation 495-496 is drift) and the audit `error_type` stays the code mapped from `MdqValidationError` (`validation_error`, `mdq_error_codes.py:62`).
- A `pydantic.ValidationError` must be converted inside the handler, not left to escape: the audit record's `error_type` is `code_for_exception(exc)` (498 at HEAD; citation 493 is drift), which resolves any exception outside the MDQ classes to `unexpected_error` (`mdq_error_codes.py:90`; citation 88 is drift), so an unconverted error would change the reported error kind and break the error-taxonomy expectation.
- The audit detail format for `get_chunk` keeps the `truncated=true` part, so `tests/mcp_servers/mdq/test_mdq_exception_handlers.py::TestGetChunkTruncationAuditDetail` still passes with the state sourced from metadata. Verified at HEAD after this row's change: the test sends no `with_neighbors` argument, and the failure it shows now comes from the handler injecting `with_neighbors=False` into the model, which this row removes.
- That test file's class docstring (line 217) calls `get_chunk` "the one tool whose truncation flag is not carried via structured metadata"; the wording becomes inaccurate after this row. The file is not a target row, so no modification is instructed here. The Plan's Assumptions do not record this caveat (the plan's only docstring mention is `mdq_service.py`'s `stats()` docstring), so the claim that the plan carries it is a Step 3b finding, not a fact: it is recorded here and in the Final Report. Owner decision 2026-11-29: the one-line wording of that class docstring is corrected by this row as fallout, since the statement it makes is falsified by this row's change.
- Metadata is passed from handler to audit through `_mdq_metadata_var` (183-189 at HEAD, the lifecycle comment block; citation 196-206 is drift); this row keeps that mechanism. `_dispatch_mdq_tool()` is at 307 and reads the ContextVar after dispatch (331-341; citation 323-335 is drift). The `get_chunk` audit branch is at 382 (citation 360 is drift).
- Intra-batch dependency, recorded at implementation time: this row writes the handler unpacking for `get_chunk`, `outline`, and `stats`, which is only valid once row 04 changes those service returns to the text-plus-metadata pair. In `seq` order row 03 lands first, so between the two rows the unpacking is red at both static typing (`mypy`: 6 `str-unpack`/`arg-type` findings) and runtime (`ValueError: too many values to unpack`). Row 04's procedure states the same dependency (its Assumptions, "the handler unpacking must cover `outline` and `stats` as well as `get_chunk` (row 03)"). The batch lands as one commit, so the intermediate state is never committed.

## Design decisions

- Validate with `Model.model_validate(args)` and build nothing else, so the same object the schema is generated from is the object that enforces the contract (`REQ-001`).
- Keep display wording in the tool output unchanged; only the source of the audit state moves from text matching to metadata.

## Alternatives considered

- Validate through `scripts/agent/tool_arg_validator.py::validate_tool_arguments()` inside the server: rejected, that path is the Agent side and works on a JSON Schema with jsonschema; the direct path should use the model, and the parity test (row 12) compares the two rather than merging them.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_server.py`

### Procedure
1. Replace the field-by-field model construction in each handler with `model_validate(args)`.
2. Wrap the validation call so a `pydantic.ValidationError` is re-raised as `MdqValidationError` with the field name in the message.
3. `_handle_get_chunk` unpacks the service's text-and-metadata result and sets `_mdq_metadata_var`.
4. In `_build_call_tool_audit_detail()`, read the `get_chunk` truncation state from `r.metadata` instead of `"[Truncated" in r.output`.

### Method

- Handlers keep returning `str` for the wire response; metadata is published through the ContextVar that `_dispatch_mdq_tool()` reads after dispatch (323-335).
- The `get_chunk` branch (360) becomes the same style as the `search_docs` and `grep_docs` branches, which already read `r.metadata`.

### Details

- Read the metadata keys defined by row 01: `truncated`, `truncation_char_count`, `char_count`, `refresh_in_progress`, `index_generation`.
- The detail parts for `get_chunk` keep `truncated=true` only when the metadata says the read was truncated; the non-truncated case emits no truncation part, which is what the existing test asserts.

## Compatibility considerations

- Callers that pass fields the model does not declare now get a validation error instead of a silent drop; this is the deliberate characterization change recorded in the Plan's Risks.
- `tests/mcp_servers/mdq/test_mdq_get_chunk_behavior.py` (row 08) is the test that flips; the exception-handler and error-taxonomy tests are verification dependencies only.

## Security considerations

- Unknown-field rejection closes the divergence between the Agent path and the direct path; no new trust boundary is introduced. Path authorization in the service layer is unchanged.

## Rollback considerations

- N/A: revert the commit; no stored state depends on the handler shape.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_error_taxonomy.py tests/mcp_servers/mdq/test_mdq_exception_handlers.py`
- `uv run pytest tests/mcp_servers/mdq/test_mdq_validation_parity.py`
- `uv run ruff check scripts/mcp_servers/mdq/mdq_server.py && uv run mypy scripts/mcp_servers/mdq/mdq_server.py`
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- An unknown or removed field is an error on the direct path, the same decision the Agent path makes (`AC-1`).
- The `get_chunk` audit detail is built from metadata, so a change to the display wording cannot change the reported state (`AC-4`, `AC-5`).

## Out of Scope

- The service read paths that fill the metadata (`scripts/mcp_servers/mdq/mdq_service.py`, row 04).
- The metadata shapes themselves (`scripts/mcp_servers/mdq/mdq_models.py`, row 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-195319 | 20261129-200220 | Plan Phase 2 and Phase 4 Handlers build the request model through _validate_request(); the pydantic error is converted to MdqValidationError inside the handler; the audit detail reads the get_chunk truncation state from metadata. Test-file docstring wording corrected as fallout (owner decision 2026-11-29). |
| 2 | Add or update tests per Validation plan | N/A | — | — | Assertions live in rows 08, 12 No test assertions belong to this row: the flip is row 08's and the parity test is row 12's. Per-cycle Step 5 test gate is N/A in Batch mode (plan batch). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-200220 | 20261130-073844 | ruff format --check, ruff check, mypy pass for the test file. mypy on mdq_server.py reports 6 findings (str-unpack/arg-type at 257,258,265,266,293,294): the handler unpacking written here is only valid after row 04 changes the service returns, so the row is red until row 04 lands (Batch mode intra-batch dependency). Targeted run test_mdq_exception_handlers + test_mdq_error_taxonomy + test_mdq_exception_audit: 37 passed, 1 failed (test_truncated_chunk_reports_truncated_true, runtime unpack failure until row 04). End-of-batch run: full suite 16764 passed, 4 skipped, no failures (224s); diff-cover 94% against master, above the 90 gate. Uncovered diff lines: scripts/mcp_servers/mdq/mdq_server.py 231-232,236,266-267 (validation-error branch, outline handler body), recorded in the Final Report. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Row 14 states the contract in the mdq doc Docs edit is row 14's target; no docs/ or tools/ file changed by this row. |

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
- **Requirement ID**: REQ-001 (whole-mapping validation through the model), REQ-004 (`get_chunk` metadata read by the audit detail)
- **Source issue**: `issues/20261119-142130_mdqmcp008_mdq-schema-scope-consistency.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-184702_mdqmcp008_mdq-schema-scope-consistency.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-084218
- **Related target files**: `scripts/mcp_servers/mdq/mdq_server.py`