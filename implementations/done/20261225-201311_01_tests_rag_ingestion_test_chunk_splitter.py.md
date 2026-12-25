## Goal
Remove the 20 mypy errors of `tests/rag/ingestion/test_chunk_splitter.py` with annotations and a loosened helper signature (REQ-001, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Measured at plan time on HEAD: 20 errors (9 `arg-type`, 10 `assignment`, 1 `var-annotated`); the `assignment` errors share one cause, the un-annotated payload base.
- Line numbers drift (the file is edited by other work); the symbols and the quoted code are the anchors.
- Overlap judgment: no other open Plan targets this file.
- Order: rows 01 to 03 (the fixes) are implemented before rows 04 to 10 (the gate), so CI is never red between them.

## Design decisions
- One annotation at the definition of the shared payload fixes many call sites; preferred over annotating each derived dict.
- `Any` is used only where the value is genuinely heterogeneous (a JSON payload, a patched `os.replace`).

## Alternatives considered
N/A: the Plan's Design item 4 fixes the approach (types only, no `type: ignore`).

## Implementation
### Target file
`tests/rag/ingestion/test_chunk_splitter.py`
### Procedure
1. Annotate `_CRAWL_PAYLOAD_BASE` (`:631`) as `dict[str, Any]`; this removes the 13 `assignment` errors on the derived payload dicts (`:845` to `:2549`, `list[Never]` or `list[str]` assigned to a `str | None` value).
2. Annotate `_CHUNK_JSON_TEMPLATE` (`:644`) as `dict[str, Any]` (var-annotated).
3. Annotate the `pairs` locals passed to `_merge_ja_sentence_pairs` (`:472`, `:489`, `:503`, `:525`) as `list[tuple[str, str | None]]`.
4. Loosen the nested `wrapped(temp, final, *args, **kwargs)` of `_patch_os_replace` (`:1435`) to `Any` parameters.
### Method
Edit in place; `Any` is already imported (`:14`). Re-run `uv run mypy --no-namespace-packages tests/rag/ingestion/test_chunk_splitter.py` after each step to see the count fall (expected 20, then 7, then 6, then 2, then 0 or the next residue).
### Details
- `_CRAWL_PAYLOAD_BASE = {` becomes `_CRAWL_PAYLOAD_BASE: dict[str, Any] = {`; the derived `dict(_CRAWL_PAYLOAD_BASE)` copies then infer `dict[str, Any]`.
- `_CHUNK_JSON_TEMPLATE = {` becomes `_CHUNK_JSON_TEMPLATE: dict[str, Any] = {`.
- `pairs = [("あ" * 12, "あ" * 12), ...]` becomes `pairs: list[tuple[str, str | None]] = [...]` at the four call sites; the `(lead, None)` case already has `None` as the second item.
- `def wrapped(temp: object, final: object, *args: object, **kwargs: object):` becomes `def wrapped(temp: Any, final: Any, *args: Any, **kwargs: Any) -> Any:`; the body (`Path(final).name`, `real(temp, final, ...)`) is unchanged.
- If a residue error remains after these four, fix it with the narrowest annotation and record it in the row's Notes; do not add `type: ignore`.

## Compatibility considerations
No runtime change: annotations, an annotated assignment, or a cast only; the tests' values and assertions are unchanged.

## Security considerations
N/A: type-only change in a test file; no input, trust boundary or credential is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/rag/ingestion/test_chunk_splitter.py` reports no error.
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q -n logical`: all tests pass (the two rag files together were 205 at plan time).
- `uv run ruff check <file>`, `uv run ruff format --check <file>` and `uv run mypy --no-namespace-packages <file>` are clean.

## Completion criteria
- Zero mypy errors in the file and no `type: ignore` added (`git diff` shows none).
- The file's test count is unchanged.

## Out of Scope
Any test logic, value or assertion; any other file; any `type: ignore`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-202821 | 20261225-202821 | Files: tests/rag/ingestion/test_chunk_splitter.py; docs: N/A (no docs/00_index.md task-scope row) |
| 2 | Add or update tests per Validation plan | Completed | 20261225-202823 | 20261225-202823 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-202823 | 20261225-202823 |  |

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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: issues/20261225-164932_testmypy001_test-files-outside-mypy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-174506_testmypy001_test-files-outside-mypy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-201311
- **Related target files**: `tests/rag/ingestion/test_chunk_splitter.py`
