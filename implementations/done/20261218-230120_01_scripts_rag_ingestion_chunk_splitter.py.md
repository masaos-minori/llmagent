## Goal

Delete the two statically unreachable `isinstance` guards in `ChunkSplitter._is_markdown_source` in `scripts/rag/ingestion/chunk_splitter.py` (REQ-001, REQ-002), keep the decision order, and pin the empty-content corner with the companion test (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_splitter.py` — the `_is_markdown_source` body only.
- Companion test file: `tests/rag/ingestion/test_chunk_splitter.py` — one new test in `TestIsMarkdownSource` (Plan row 2, covered here per the companion rule).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims on the current code: `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py` reports `Statement is unreachable` at `chunk_splitter.py:370` and `:377` (the two guard bodies); `ChunkDocument.url` and `.content` are `str` (`models_data.py:20,23`); `TestIsMarkdownSource` holds exactly six tests and none uses empty `content`.
- Landing order: the Plan's Scope Dependency places this Plan after chunkrev001 (which may extend the `_is_markdown_source` docstring at `:363-366`); this procedure edits the body only, so it lands after the chunkrev001 procedure without textual conflict. Cross-plan overlap: this file is targeted by 11 Frozen Plans; `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 6. Sequencing dependency, not a conflict.
- `check_evidence_freshness.py` reported "unchanged: -6" plus 14 changed files: several evidence paths no longer exist because of the 20261218 merge batch (for example `scripts/rag/ingestion/chunk_preparation.py`, already deleted; it is only an Out-of-Scope mention pointing at the separate ingestrev008 Plan). Every claim this Plan acts on was re-verified against current paths above; no Plan correction needed.

## Design decisions

- Delete the guards rather than retype `ChunkDocument` or widen the fields: the reader (`read_chunk_json`) already enforces `str` on both fields before a document reaches the splitter, so the guards are dead code (Plan Background; REQ-004).
- warn_unreachable stays out of `pyproject.toml` (Plan UNK-01 recommendation: 22 untriaged findings repo-wide; out of scope).

## Alternatives considered

N/A: the Plan fixed guard deletion (the Issue's Option); retyping `ChunkDocument` is recorded out of scope.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. Before editing the code, add the companion empty-content test (see Companion test files) and run it green against the current code (Plan phase 1); record the `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py` baseline output (currently the two `Statement is unreachable` errors at `:370` and `:377`).
2. Delete `if not isinstance(url, str): return False` (`:368-369`) and `if not isinstance(content, str): return False` (`:374-375`) from `_is_markdown_source` (`:362`), keeping the remaining decision order (extension check, flag check, heading heuristic) unchanged (REQ-001, REQ-002).
3. Record the mypy output again: `--warn-unreachable` on this file must now report nothing.

### Method
Two guard deletions; no signature, docstring or ordering change; no other module touched (REQ-004).

### Details
The empty-content corner the guards never covered: with `content=""` and the flag on, the heading regex finds no headings and the function returns False — the new test pins exactly this (REQ-003).

### Companion test files
- `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: In `TestIsMarkdownSource` (six existing tests at `:236-262`, all kept unmodified), add one test (new): a non-`.md` URL with empty `content` and `md_index_enable` on returns False (REQ-003). Written first, green against the current code.
  - Validation: `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` green; mutation check with evidence recorded and restore: reordering the flag check above the extension check (or deleting the heading regex path) makes the new or an existing test fail (REQ-005, AC-3).

## Compatibility considerations

Behavior is identical for every reachable input (both guards were unreachable); chunk bytes unchanged, no generation retirement (REQ-004). The plain `uv run mypy scripts` run (without `--warn-unreachable`) stays green either way (AC-2, AC-4).

## Security considerations

N/A: dead-code deletion in an internal method.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py` — clean after the edit (baseline recorded before) (AC-2).
- `uv run pytest tests/rag/ingestion -q` — green (Plan phase 2).
- `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/run_validation_gates.py` — green (AC-4).

## Completion criteria

- AC-1: both guards are gone and the decision order is intact in the diff.
- AC-2: the `--warn-unreachable` run on the file reports nothing after the edit.
- AC-3: the empty-content test passes and the mutation result is recorded.

## Out of Scope

Enabling warn_unreachable in `pyproject.toml` (UNK-01), retyping `ChunkDocument`, the reader's validation, the unreachable branches in the crawl side of the pipeline and in other modules' Plans, the `assert outcome.reason is not None` invariant, and the `_is_markdown_source` docstring wording (chunkrev001 row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-093841 | 20261219-093841 | Both guards deleted from `_is_markdown_source`; at execution they were at `:381` and `:388`, so the procedure's `:370`/`:377` were stale line numbers (all cited constructs found, procedure not stale). Decision order unchanged: extension check, flag check, heading heuristic. `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py` reports nothing after the edit. |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_chunk_splitter.py`) | Completed | 20261219-093841 | 20261219-093841 | Written first, green against the unchanged code: `TestIsMarkdownSource::test_empty_content_returns_false_even_when_flag_enabled` (7 passed, six existing tests unmodified). Mutation check: moving the flag check above the extension check fails 3 tests; restored, 7 passed and the `--warn-unreachable` run is clean. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-093841 | 20261219-093841 | Run as one gate pass for the batched run unit (`uv run python tools/run_validation_gates.py --full --base origin/master`): all checks Pass, including ruff, mypy, lint-imports, ast-grep, bandit, pytest, diff-cover at 90%, pre-commit, reference-drift, cited-adr-tests, check_contract_drift and check_module_size. `tests/rag/ingestion` 631 passed. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-093841 | 20261219-093841 | N/A: docs out of scope. The `_is_markdown_source` docstring wording belongs to the chunkrev001 row and stays unmodified. |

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
- **Requirement ID**: `REQ-001` (delete the two guards), `REQ-002` (decision order kept, mypy clean), `REQ-004` (no reachable behavior change); via the companion row also `REQ-003` (empty-content test), `REQ-005` (mutation evidence)
- **Source issue**: issues/20261215-004506_chunkrev006_unreachable-type-guards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185735_chunkrev006_unreachable-type-guards.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-230120
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`
