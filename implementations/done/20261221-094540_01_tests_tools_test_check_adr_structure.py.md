## Goal
- Replace the two literal ADR file-count assertions in `tests/tools/test_check_adr_structure.py:299` and `tests/tools/test_check_adr_structure.py:755` with expectations derived from `docs/10_adr/adr_01_index.md`, so adding an ADR no longer breaks the tests while an empty `docs/10_adr` ADR glob still fails them (REQ-001 index-derived expectations; REQ-002 empty-glob guard).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `docs/10_adr/adr_01_index.md` is the canonical ADR inventory and the ADR workflow lands a new ADR file together with its index row (Plan Assumptions; evidence `c3ed60da0`). The derived tests make that invariant load-bearing.
- `adr_00_document-guide.md` and `adr_01_index.md` remain the only non-`adr_02_*` files in `docs/10_adr/` (discovered set 20 = 18 + 2 at HEAD eda5f2b7d); a third such file needs its name added to the `:755` expectation.
- Caveat (Plan Unknowns UNK-01, non-blocking): the derived-from-index floor is the recorded recommendation (the Issue prefers it over a new constant); the owner can override at review.

## Design decisions
- Private helper `_adr_names_from_index` (new) in this test file: it reads the index text and returns the set of names matched by the pattern `10_adr/(adr_02_\d\d_\d{3}_[a-z0-9-]+\.md)`; set semantics absorb the duplicated `adr_02_05_008` path row (Plan Design).
- Helper duplication over a shared helper module: no `tests/tools/_*.py` helper precedent exists and pattern duplication is documented repository practice (Plan Design).

## Alternatives considered
- Constant floor (e.g. `>= 17`): rejected — it re-encodes a hand-maintained number and silently tolerates a deleted ADR; the derived equality catches any add/remove mismatch (Plan Design).

## Implementation
### Target file
`tests/tools/test_check_adr_structure.py`

### Procedure
1. Add `_adr_names_from_index` (new) module-level private helper.
2. In `test_every_real_adr_file_matches`, replace `assert len(names) == 18` (`tests/tools/test_check_adr_structure.py:299`) with set equality between the glob names and the derived set; keep the `_ADR_FILE_RE` pattern assertion.
3. In `test_current_repository_has_no_identifier_and_no_finding`, replace `assert len(docs) == 20` (`tests/tools/test_check_adr_structure.py:755`) with equality between the discovered file-name set and the derived set plus the two named support files; keep the `check_decision_identifiers` assertion.

### Method
- Helper body: read `Path(__file__).resolve().parents[2] / "docs" / "10_adr" / "adr_01_index.md"`, apply `re.findall` with the Plan regex, return the result as a set, and assert the set is non-empty inside the helper so an index-format change that matches nothing fails instead of passing vacuously (REQ-002 guard).
- `:299`: `assert set(names) == derived` — `names` is already the sorted glob of `adr_02_*.md`; the pytest assertion message then names the missing or extra file directly.
- `:755`: `docs` comes from `discover_md_files` (`tools/_docs_markdown.py:75`); compare `{d.path.name for d in docs}` against `derived | {"adr_00_document-guide.md", "adr_01_index.md"}`.

### Details
- Import `re` if not already imported; no other import change. `DocFile`, `discover_md_files`, and `_ADR_FILE_RE` imports are already present (`tests/tools/test_check_adr_structure.py:15`, `:17`).
- Behavior assertions at both sites stay byte-identical in meaning: pattern matching, decision-identifier absence. Only the count literals are replaced.

## Compatibility considerations
- Consequence: these tests now enforce index/directory consistency (a file-only ADR addition fails them) — the repository invariant recorded in the Plan Assumptions (Plan Design consequence).
- No public API or checker change; `tools/check_adr_structure.py` and `tools/check_docs_structure.py` are untouched.

## Security considerations
- N/A: test-only change reading two repository text files.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_check_adr_structure.py` | Unit | `uv run pytest tests/tools/test_check_adr_structure.py -q` | All pass, including the two pinned tests, with no literal count at either site |
| Scratch scenario (AC-2, AC-3) | Integration, throwaway git worktree under /tmp/opencode (never committed) | Add a stub `adr_02_01_020_*.md` plus its index row and run the two pinned tests; then remove only the `adr_02_*.md` files and re-run; remove the worktree | First run passes (19 derived names); second run fails with a set mismatch naming the missing files |
| `tests/tools/test_check_adr_structure.py` | Static analysis | `uv run ruff format`, `uv run ruff check`, `uv run mypy tests/tools/test_check_adr_structure.py` | Clean (mypy invoked explicitly per `rules/coding.md`) |
| Test taxonomy | Static | `uv run python tools/check_test_taxonomy.py` | No findings |

## Completion criteria
- Neither pinned site contains a literal count; both tests pass at HEAD; pattern and identifier assertions are unchanged; the helper fails on an empty derived set; scratch scenarios confirm the add-an-ADR pass and the empty-glob fail (AC-1, AC-2, AC-3).

## Out of Scope
- No edit to `docs/10_adr/`, `tools/check_adr_structure.py`, `tools/check_docs_structure.py`, or `tests/test_run_cited_adr_tests.py` (the report-only count pin recorded in the Plan REQ-003 stays as-is).
- The Plan's default-selection baseline comparison (REQ-004/AC-4) runs once for the whole Plan after both target files are implemented; it is carried in procedure 02's Validation plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_adr_names_from_index` (new) and replace the two literal count assertions (`:299`, `:755`) per Procedure/Method/Details | Completed | 2026-12-21 | 2026-12-21 | Step 2 stale check clean. Freshness exit 1 re-verified: the two listed files hold — `adr_02_01_019` later edits are re-verification notes only; the source issue now sits in `issues/done/` (archived at `d127953c6`). Derived set 18 = glob 18; index raw matches 19 with `adr_02_05_008` duplicated. Files: `tests/tools/test_check_adr_structure.py` |
| 2 | Run the scratch add-an-ADR and empty-glob scenarios (AC-2, AC-3) in a throwaway worktree | Completed | 2026-12-21 | 2026-12-21 | `git worktree add --detach /tmp/opencode/adrpin_scratch HEAD` with the edited test file copied in. AC-2: added `adr_02_01_020_scratch-adr.md` plus its index row — both pinned tests passed (19 derived names). AC-3: moved all `adr_02_*.md` out — both tests failed with a set mismatch naming the missing files. Worktree removed after |
| 3 | Run the validation sequence (`rules/toolchain.md`): pytest this file, ruff format/check, mypy, `tools/check_test_taxonomy.py` | Completed | 2026-12-21 | 2026-12-21 | 70 passed; ruff format reformatted 1 file (the helper wrapping), ruff check clean; mypy clean; taxonomy no findings; `run_validation_gates.py` fast mode 6 checkers all Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no documentation change in scope |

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
- **Requirement ID**: REQ-001 (index-derived expectations), REQ-002 (empty-glob guard)
- **Source issue**: `issues/20261220-120055_adrpin001_adr-count-pins-fail.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-193603_adrpin001_adr-count-pins-fail.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-094540
- **Related target files**: `tests/tools/test_check_adr_structure.py`
