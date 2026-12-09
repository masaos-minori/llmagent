## Goal

Correct the `get_or_create()` docstring in `scripts/rag/ingestion/document_persistence.py`, which documents a
2-tuple return while the signature and the call sites use a 3-tuple (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/rag/ingestion/document_persistence.py`: the `get_or_create()` docstring (`:49-51`) under the signature at
  `:48` (`-> tuple[int | None, bool, bool]`).
- No signature, body, return value, or call-site change. No test change.

## Assumptions
- The stale text at HEAD `70d4833ce` is `- Returns (None, True) if already registered and skip=True.` (`:50`): it
  names a 2-tuple and one case, while the method returns one of four 3-tuples.
- The verified behavior from the body (`:52-76`): registered and skipped returns `(None, True, False)`; registered
  and replaced returns `(existing_doc_id, False, True)`; registered and neither returns `(existing_doc_id, False,
  False)`; not registered returns `(None, False, False)`.
- The 3-tuple contract is already documented elsewhere and consumed as three values:
  `scripts/rag/ingestion/ingester.py:385` unpacks `doc_id, skip, replace`, and
  `scripts/rag/ingestion/transaction_commit.py:57` documents "Returns (doc_id, skip, replace) — same contract as
  `DocumentStore.get_or_create()`". The corrected wording follows that phrasing so the two docstrings match.
- The behavior is pinned by existing tests: `tests/rag/ingestion/test_ingestion_freshness.py:173-259` calls
  `get_or_create()` and asserts on the three-element result, so no new test is needed for this row (the frozen
  table records no companion test row for it).
- `tools/check_docstrings.py` validates module-level docstrings only (`:70`), so the method-docstring wording is not
  mechanically gated; the gate that sees this file is `tools/check_contract_drift.py`'s config-versus-DTO and
  writer-versus-reader comparisons plus the type and lint steps.

## Design decisions
- Document all four return shapes rather than only the skipped case, in one sentence per shape, and name the tuple
  positions once (`(doc_id, skip, replace)`): the drift is positional arity, and a docstring that names only one
  case is what allowed the 2-tuple reading to persist.
- Keep the docstring free of the freshness decision's internals (`handle_existing_document` semantics, etag
  comparison): the method delegates that to `DocumentManager.handle_existing_document`, and restating it here would
  add text that can drift from the delegate.
- State the not-registered case as an instruction for the caller (`insert the document`), because the
  `(None, False, False)` shape is otherwise ambiguous against the skipped `(None, True, False)`.

## Alternatives considered
- Delete the second docstring line and keep a one-line summary — rejected: the ambiguity is precisely which tuple
  positions mean what, and a summary without the cases leaves it.
- Rewrite `transaction_commit.py:57`'s docstring to match this file instead — rejected: that docstring is already
  correct and defers to this method, so the fix belongs in the definition it defers to.
- Add an `Args:`/`Returns:` section — rejected: no other method in this module uses those section headers (for
  example `insert()` at `:78`, whose one-line docstring is at `:89`), so adding the section would break the
  module's local
  style without adding contract clarity.

## Implementation
### Target file
`scripts/rag/ingestion/document_persistence.py`
### Procedure
- Replace the docstring at `:49-51` with:

  ```
          """Register a URL in documents and return its doc_id and whether replacement is needed.

          Returns a ``(doc_id, skip, replace)`` tuple: ``(None, False, False)`` when the URL is not
          registered yet (the caller inserts it), ``(None, True, False)`` when it is registered and no
          re-ingestion is needed, ``(doc_id, False, True)`` when the existing document must be replaced,
          and ``(doc_id, False, False)`` when the existing document is reused as-is.
          """
  ```
- Leave the signature at `:48` and the body at `:52-76` byte-identical.
### Method
Docstring text only; no code path change.
### Details
- Keep every line inside the 88-character ruff line length (`[tool.ruff] line-length = 88`) and the 8-space
  indentation the method body uses.
- Use double backticks around the tuple shapes, matching the reStructuredText style already used in this file and in
  `scripts/rag/ingestion/crawler_utils.py`.

## Compatibility considerations
- Docstring-only change: no runtime behavior, no signature, and no public API change, so callers
  (`scripts/rag/ingestion/ingester.py:385`) and existing tests are unaffected.
- `scripts/` is inside the CI mypy (`tools`) and ruff scope (`.github/workflows/ci.yml:22-26`); the change adds no
  annotation or import.
- The file stays well under the 32768 B module-size gate (`.github/workflows/ci.yml:46`).

## Security considerations
N/A: docstring text only; no I/O or dynamic execution.

## Rollback considerations
N/A: revert the commit. A revert re-introduces the stale 2-tuple claim this row exists to remove.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Behavior unchanged | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py tests/rag/ingestion/test_ingester.py` | all pass, no test edited |
| Lint | `uv run ruff check scripts/rag/ingestion/document_persistence.py`; `uv run ruff format --check scripts/rag/ingestion/document_persistence.py` | clean |
| Type check | `uv run mypy --no-namespace-packages scripts/rag/ingestion/document_persistence.py` | clean |
| Security scan | `uv run bandit scripts/rag/ingestion/document_persistence.py -c pyproject.toml` | no new finding |
| Stale text removed | `grep -n "Returns (None, True)" scripts/rag/ingestion/document_persistence.py` | no match |
| Module docstring gate | `uv run python tools/check_docstrings.py` | clean |

## Completion criteria
- The docstring names the 3-tuple and all four return shapes, and no text in the file claims a 2-tuple (AC-001).
- The signature, body, and call sites are unchanged, and the existing freshness tests still pass.
- ruff, mypy, and bandit report nothing new for the file.

## Out of Scope
- `scripts/rag/ingestion/transaction_commit.py` and `scripts/rag/ingestion/ingester.py` — read-only references for
  the contract wording and the call site.
- `tests/rag/ingestion/test_ingestion_freshness.py`, which already pins the 3-tuple behavior.
- Any change to the freshness decision logic in `DocumentManager.handle_existing_document`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the docstring with the four return shapes | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 2 | Confirm the stale 2-tuple text is gone and the pins still pass | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011050 | 20261210-011050 | Closed 2026-12-10 in memo3 batch: Phase 1 landed; 230 rag_pipeline + 1027 rag tests passed; ruff/mypy(59 src)/importlinter clean; protocol attr set to nullable TwoStageFetchResult to match RagPipeline init state |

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
- **Requirement ID**: REQ-001 (`get_or_create()`'s return-tuple docstring)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/rag/ingestion/document_persistence.py`
