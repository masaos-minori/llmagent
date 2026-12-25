## Goal
Remove the 2 mypy errors of `tests/rag/test_rag_stages.py`: the untyped `kwargs` indexing and the deliberate `title=None` passed to `RawHit` (REQ-001, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `RawHit.title` stays `str` (checked in Step 2: `scripts/shared/types.py:140`); changing it to `str | None` would be a `scripts/` change outside this Plan.
- The cast is a documented deliberate violation of the declared type in a test.
- Overlap judgment: no other open Plan targets this file.
- Order: rows 01 to 03 (the fixes) are implemented before rows 04 to 10 (the gate), so CI is never red between them.

## Design decisions
- A cast states the intent and leaves the value unchanged; the alternative (widening `RawHit.title`) alters production types and is out of scope.

## Alternatives considered
N/A: the Plan's Design item 4 fixes the approach (types only, no `type: ignore`).

## Implementation
### Target file
`tests/rag/test_rag_stages.py`
### Procedure
1. In `_embed_response` (`:397` area) change `**kwargs: object` to `**kwargs: Any` so `kwargs["json"]["content"]` indexes.
2. In `_make_raw_hit` (`:1610`) pass `title=cast("str", title)` to `RawHit`, because `RawHit.title` is `str` and `test_run_title_fallback_to_url` deliberately passes `None` to check the URL fallback.
3. Add `Any` and `cast` to the file's `typing` import if missing.
### Method
Edit in place. The cast keeps the helper's `str | None` signature, so the `title=None` caller (`:1701`) is unchanged and still exercises the fallback.
### Details
- `def _embed_response(*args: object, **kwargs: object) -> MagicMock:` becomes `... **kwargs: Any ...`.
- `return RawHit(chunk_id=chunk_id, content=content, url=url, title=title)` becomes `... title=cast("str", title))`.
- Do not change `RawHit` (`scripts/shared/types.py:134`) or its callers.

## Compatibility considerations
No runtime change: annotations, an annotated assignment, or a cast only; the tests' values and assertions are unchanged.

## Security considerations
N/A: type-only change in a test file; no input, trust boundary or credential is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/rag/test_rag_stages.py` reports no error.
- `uv run pytest tests/rag/test_rag_stages.py -q -n logical`: all tests pass, including `test_run_title_fallback_to_url`.
- `uv run ruff check <file>`, `uv run ruff format --check <file>` and `uv run mypy --no-namespace-packages <file>` are clean.

## Completion criteria
- Zero mypy errors in the file, no `type: ignore`, the title fallback test still passes.

## Out of Scope
Any test logic, value or assertion; any other file; any `type: ignore`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-202821 | 20261225-202821 | Files: tests/rag/test_rag_stages.py; docs: N/A (no docs/00_index.md task-scope row) |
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
- **Related target files**: `tests/rag/test_rag_stages.py`
