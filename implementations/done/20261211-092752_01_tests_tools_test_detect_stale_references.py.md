## Goal
Pin the `mutants/` exclusion of the stale-reference detector with fixtures that fail before the tool change: `REQ-001` (a stale copy only under `mutants/` is not found), `REQ-002` (a real file outside `mutants/` still resolves), `REQ-004` (fixtures use `tmp_path` and fail before the fix).

## Scope
**Release unit**: noise-set-fix

- In scope: three new test cases in `tests/tools/test_detect_stale_references.py`, next to the existing noise-directory tests.
- Out of scope: any change to `tools/detect_stale_references.py` (procedure seq 02).

## Assumptions
- `_load_scoped_source(source_dir, path, cache)` returns `None` for a missing or ambiguous basename and the file text for a single hit (docstring and body at `tools/detect_stale_references.py` lines 260-285).
- The symbol-search helper `_check_symbol_refs` is already imported by the test module (used at line 724), so no import changes are needed.
- The new stale-copy tests fail before the seq 02 change and pass after it; this document and seq 02 form one release unit.

## Design decisions
- Mirror the structure of `test_noise_directory_matches_excluded` (line 641) and `test_presence_search_skips_noise_directories` (line 728); add no new helper.
- Keep each fixture to one candidate file so the pre-change result is deterministic (the single-candidate rule would otherwise hide the bug).

## Alternatives considered
N/A: the Plan fixed the approach (listed name in the shared set); no alternative applies to a fixture.

## Implementation
### Target file
`tests/tools/test_detect_stale_references.py`

### Procedure
1. In `TestLoadScopedSourceBasenameFallback` (line 620), after `test_noise_directory_matches_excluded`, add `test_mutants_tree_copy_is_not_resolved` (new) and `test_real_file_resolves_when_a_mutants_copy_exists` (new).
2. In `TestCheckSymbolRefsRepoWideFallback` (line 680), after `test_presence_search_skips_noise_directories`, add `test_presence_search_skips_mutants_tree` (new).
3. Run the new tests and confirm the two stale-copy cases (steps 1 first test, step 2) fail against the unchanged tool; the real-file case passes both before and after.

### Method
- `test_mutants_tree_copy_is_not_resolved` (new): create `tmp_path/mutants/x/ghost.py` with two lines and no other `ghost.py`; assert `_load_scoped_source(tmp_path, "ghost.py", {}) is None`.
- `test_real_file_resolves_when_a_mutants_copy_exists` (new): create `tmp_path/scripts/thing.py` with `real` and `tmp_path/mutants/scripts/thing.py` with `stale`; assert the call returns `real`.
- `test_presence_search_skips_mutants_tree` (new): create `tmp_path/scripts/a.py` and `tmp_path/mutants/scripts/copy.py` containing `MUTANTS_ONLY_SYMBOL = 1`; run `_check_symbol_refs` with proc text ``See `MUTANTS_ONLY_SYMBOL` (new).`` and assert `result.is_stale is True` and a `symbol_missing` mismatch exists.

### Details
- Names are the new test methods only: `test_mutants_tree_copy_is_not_resolved` (new), `test_real_file_resolves_when_a_mutants_copy_exists` (new), `test_presence_search_skips_mutants_tree` (new).
- Do not touch `mutants/` in the repository; every fixture lives under `tmp_path`.

## Compatibility considerations
N/A: test-only addition; no existing test changes.

## Security considerations
N/A: no input handling or privilege change; fixtures write under `tmp_path` only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_detect_stale_references.py -q` (new stale-copy tests fail before seq 02, all pass after).
- `uv run ruff format tests/tools/test_detect_stale_references.py` and `uv run ruff check tests/tools/test_detect_stale_references.py`.
- `uv run mypy tests/tools/test_detect_stale_references.py` is not required: mypy `files` scope covers `tests/eventbus` only; run the narrow check if it reports none.

## Completion criteria
- Three new tests exist; the two stale-copy tests fail on the unchanged tool and pass after seq 02; the real-file test passes both ways (`REQ-001`, `REQ-002`, `REQ-004`).

## Out of Scope
- Editing the tool, the size baseline, or `tools/TOOL_DESCRIPTIONS.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three fixtures to the two named test classes | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 2 | Run the new tests against the unchanged tool and confirm the stale-copy tests fail | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 3 | Run ruff format and ruff check on the test file | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`
- **Source issue**: issues/20261210-094844_stale001_stale-refs-mutants-noise.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-090423_stale001_stale-refs-mutants-noise.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-092752
- **Related target files**: `tests/tools/test_detect_stale_references.py`
