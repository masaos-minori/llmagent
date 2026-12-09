## Goal

Make `DocumentManager.list_documents()` reject an invalid `limit` with a named-key `ValueError` and state
the nullable-title pass-through in the builder docstring, so the document store matches the count-parameter
rule and the widened `DocumentItem` type (REQ-005 reject invalid count parameters, REQ-004 nullable title).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/mcp_servers/rag_pipeline/document_manager.py:58-60`: add a `limit` guard to `list_documents()`
  before the SQL is built.
- `_to_document_item()` (`:79-89`): docstring only — state that `title` may be `None` because
  `documents.title` is nullable. No coercion is added.

## Assumptions
- `fmt_list_documents()` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:249-263`) already
  rejects `limit` outside `1..200` before calling `list_documents(...)` at `:262`, so the new guard protects
  direct callers of the manager (the test suite is currently the only such caller group found:
  `rg "list_documents\(" scripts/` finds the service call plus `tests/mcp_servers/rag_pipeline/test_document_manager.py`).
- The raise shape follows `scripts/rag/repository.py:142-147` (`Invalid top_k: ...`) and
  `scripts/mcp_servers/tool_validators.py:105-107` (`{tool}: {field} must ...`); the message names `limit`.
- `row["title"]` is passed through unvalidated at `:83`; after row 1 types `DocumentItem.title` as
  `str | None` the assignment is already type-correct, so REQ-004 needs text here, not code.
- Frozen row 8 cites `document_manager.py:59-73`, `:79-83`; at HEAD `70d4833ce` the method is `:58-76` and
  the builder is `:78-89`. Frozen rows are not rewritten (Plan Freeze).

## Design decisions
- Reject `bool` and non-int values in the same guard (`isinstance(True, int)` is true), matching
  `repository._validate_top_k`, so `limit=True` cannot reach SQLite as a limit of 1.
- Do not default-clamp: `limit=0` is a caller error, and an empty result page is a legitimate outcome only
  for a store with no rows (the `[]` pin at `tests/mcp_servers/rag_pipeline/test_document_manager.py:146`
  stays green).

## Alternatives considered
- Validate only in `fmt_list_documents()` — rejected: the tool formatter returns its message as a
  successful handler result (Plan Blocker Log), so the manager guard is the deterministic layer and the
  only one that also covers non-tool callers.
- Coerce a null title to `""` in `_to_document_item()` — rejected: hides the DB null and contradicts AC-004.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/document_manager.py`
### Procedure
- Insert the guard at the top of `list_documents()` (before `sql` at `:62`): raise `ValueError` naming
  `limit` when the value is a `bool`, not an `int`, or `< 1`.
- Extend the `list_documents()` docstring with the `Raises:` line and the builder docstring with the
  nullable-title note.
### Method
One guard block plus two docstring lines; SQL and row conversion are untouched.
### Details
- `params: list[str | int]` (`:69`) and `params.append(limit)` (`:73`) stay as they are once the value is
  validated.
- The `lang` filter (`:70-72`) is unchanged: REQ-005 covers count parameters only.

## Compatibility considerations
- Behavior flip for invalid input only; the tool path is unaffected because the formatter rejects the same
  range first. `DocumentItem` consumers must already tolerate `None` titles after row 1.
- No schema, tool-schema, or config change.

## Security considerations
N/A: numeric validation; the SQL is static text with bound parameters (`:62-73`), and no value is
interpolated.

## Rollback considerations
N/A: revert the commit together with the row 12 pins.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New pins | `uv run pytest tests/mcp_servers/rag_pipeline/test_document_manager.py -k limit` | `limit=0`, `limit=-1`, `limit=True` raise `ValueError` (row 12) |
| Null-title pin | `uv run pytest tests/mcp_servers/rag_pipeline/test_document_manager.py -k title` | a null `documents.title` row round-trips (row 12) |
| Existing behavior | `uv run pytest tests/mcp_servers/rag_pipeline/test_document_manager.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py -k list_documents` | unchanged |
| Type/lint | `uv run ruff check scripts/mcp_servers/rag_pipeline/document_manager.py`; `uv run mypy scripts/mcp_servers/rag_pipeline/document_manager.py` | clean after row 1 |

## Completion criteria
- `list_documents(limit=0)`, `list_documents(limit=-1)`, and `list_documents(limit=True)` raise
  `ValueError` naming `limit` (AC-005).
- `_to_document_item()` documents, and does not erase, a null title (AC-004).
- The existing document-listing pins stay green.

## Out of Scope
- `tests/mcp_servers/rag_pipeline/test_document_manager.py` additions (row 12).
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` `fmt_list_documents()` error contract (Plan
  Blocker Log follow-up).
- `scripts/db/schema_sql.py` — read-only reference.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `limit` guard to `list_documents()` | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 2 | Document the nullable-title pass-through in `_to_document_item()` | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 3 | Confirm the new pins from row 12 pass | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |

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
- **Requirement ID**: REQ-004 (nullable `DocumentItem.title`), REQ-005 (reject invalid count parameters)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/mcp_servers/rag_pipeline/document_manager.py`
