## Goal
- Delete the `TestCosineSim` class with its section comment, the `from rag.utils import cosine_sim` line, and the helper name in the module docstring of `tests/rag/test_rag_repository.py` in the same Plan Phase 3 commit that deletes the helper, leaving the other 62 tests untouched (REQ-004, REQ-007).

## Scope
**Release unit**: unconsumed vector helper removal

## Assumptions
- Verified at HEAD 146f02001: the section comment at `:268`, `class TestCosineSim` at `:271` with its 7 assertion methods ending before `:306`, the import at `:23`, and the docstring mention "RagScorer, cosine_sim," at `:2`; `uv run pytest tests/rag/test_rag_repository.py -k CosineSim -q` reports 7 passed, 62 deselected. Matches the Plan's recorded evidence.
- `tests/rag/test_rag_repository.py` is not a target row of any other Frozen Plan (checked against `plans/done/20261215-070915_*` through `plans/done/20261215-085053_*`), so the cited line numbers drift only if the piprev002 phase 3 helper landing changes nothing here - this file is not edited by piprev002 either; still re-locate the class by its section comment before deleting (Plan Risk: line drift).
- Owner gate shared with seq 01: the Issue's AI Implementation Instruction requires an owner decision for `cosine_sim`, so the Phase 3 commit message must record the owner's approval of this suite deletion (REQ-004; the Plan carries Option A as the recommended option).

## Design decisions
- Delete the 7 assertions together with the helper rather than keep them: they cover only the deleted implementation, and their location in the repository suite contradicts the documentation cross-reference being removed (Plan target-row evidence; AC-2).
- One commit for the suite, the helper, the stranded import, and the two documentation entries: `tools/_docs_consistency_lib.py`'s `check_function_references` path fails if the `def cosine_sim` under `scripts/` disappears while the documentation bullet still references it (REQ-005; Plan Step 8 analysis).

## Alternatives considered
- Moving the 7 assertions to `tests/rag/test_rag_utils.py` (the Issue's Option B) - rejected by the Plan: it preserves an unconsumed declaration, and that file is a Frozen target row of the `piprev002` Plan, so this Plan does not add another Plan's test edits to it.
- Keeping the class as dead `xfail` coverage - rejected: the guard module (seq 03) already pins the absence of the name, and a skipped class contradicts AC-2's "no match" requirement.

## Implementation
### Target file
`tests/rag/test_rag_repository.py`

### Procedure
1. Re-read the file, locate the section by its comment line "── cosine_sim ──", and delete the comment, the whole `TestCosineSim` class (7 methods), and the surrounding blank-line pair that leaves the next section well-formed (Plan Phase 3; REQ-004).
2. In the same commit, delete the `from rag.utils import cosine_sim` import line and remove `cosine_sim, ` from the module docstring at `:2`, leaving "Unit tests for rag/repository.py — RagScorer," followed by the existing `deduplicate_chunks` wording (Plan Phase 3; REQ-004).
3. Record the owner's approval of the suite deletion, the deleted assertion list (`test_identical_vectors_return_one`, `test_orthogonal_vectors_return_zero`, `test_opposite_vectors_return_negative_one`, `test_zero_vector_returns_zero`, `test_both_zero_vectors_return_zero`, `test_scaled_identical_returns_one`, `test_different_lengths_raises_error`), and the REQ-001 baselines in the Phase 3 commit message (REQ-001, REQ-004; Issue Testing Expectations).

### Method
- Content-anchored deletion of the named section, verified mechanically by `uv run pytest tests/rag/test_rag_repository.py -q` (62 passed) and `rg -n "cosine_sim" tests/rag/test_rag_repository.py` (no match) after the commit (AC-2, AC-4).

### Details
- Keep the `_hit` helper (`:260-266`), the `from shared.types import RawHit as _RawHit` import (`:24`), the `pytest` import, and the `rag.repository` import block (`:16-22`): the remaining 62 tests use them (Plan fallout check).
- Do not add any `cosine_sim` coverage to this file afterward; the reintroduction guard is seq 03 (REQ-006).

## Compatibility considerations
- `uv run pytest tests/rag -q` must report 1043 after the Phase 3 commit (1050 minus 7) and `uv run pytest tests/rag/test_rag_utils.py -q` must still pass its 42 cases unchanged (AC-4).
- The module docstring stays a valid multi-line docstring after the name removal so `check_docstrings.py` reports no new violation (REQ-007; AC-7).

## Security considerations
- N/A: removal of test coverage for a deleted helper; the remaining repository, scorer, FTS, and dedup suites are untouched (Plan Tests: this file is the regression set proving they survive).

## Rollback considerations
- Reverting the Phase 3 commit restores the class, import, docstring mention, the helper, the stranded-import deletion, and the two documentation entries together as one unit (Plan Release unit "unconsumed vector helper removal"); a partial revert would fail `check_function_references` (same-commit rule).

## Validation plan
- `uv run pytest tests/rag/test_rag_repository.py -q` reports 62 passed (69 minus 7) (AC-4).
- `rg -n "cosine_sim" tests/rag/test_rag_repository.py` returns no match (AC-2).
- `rg -n "cosine_sim" tests` matches only `tests/rag/test_removed_utils_names.py` after all Phase 3 edits (AC-2).
- `uv run pytest tests/rag tests/rag/ingestion -q` stays green after the commit (Plan regression set).
- Executed 2026-12-16 (commit deff26f6b): the section comment and `TestCosineSim` (7 methods) deleted with the blank-line pair, the `from rag.utils import cosine_sim` line removed leaving the untouched `rag.repository` block and the `_RawHit` import at `:23`, and the docstring line now reads "Unit tests for rag/repository.py — RagScorer,". The Option A approval and the seven deleted assertion names are recorded in the commit message. 62 passed in the file; `tests/rag` 1060 (plan-expected 1043 plus the recorded piprev001-005 drift); `rg cosine_sim tests/rag/test_rag_repository.py` no match.

## Completion criteria
- The class, section comment, import, and docstring mention are deleted in the Phase 3 commit; 62 tests pass in this file and 1043 in `tests/rag`; the commit message carries the owner's approval and the deleted assertion list; `rg -n "cosine_sim"` matches no test file except the guard (REQ-004, REQ-007; AC-2, AC-4).

## Out of Scope
- The helper and `import math` deletions (seq 01), the guard assertion (seq 03), the two documentation entries (seq 04, 05), and `tests/rag/test_rag_utils.py` (a frozen target of the `piprev002` Plan; this Plan adds nothing to it).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `TestCosineSim`, its section comment, the import, and the docstring mention in the Phase 3 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-004; owner gate - approval recorded in the commit message shared with seq 01 |
| 2 | Run `pytest tests/rag/test_rag_repository.py -q` (62) and `pytest tests/rag -q` (1043) plus the `cosine_sim` rg checks (Plan Phase 3, 5) | Completed | 2026-12-16 | 2026-12-16 | AC-2, AC-4 |
| 3 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-16 | 2026-12-16 | N/A: the documentation entries are deleted in the same commit by seq 04 and 05 |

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
- **Requirement ID**: REQ-004, REQ-007
- **Source issue**: issues/20261214-204006_piprev006_delete-dead-utils-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-090628_piprev006_delete-dead-utils-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-230915
- **Related target files**: `tests/rag/test_rag_repository.py`
