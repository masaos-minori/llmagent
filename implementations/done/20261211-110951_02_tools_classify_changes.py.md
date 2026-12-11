## Goal
Make `classify` report a split archival rename as a blocking warning (`REQ-001`) without flagging a clean rename or an unrelated pair (`REQ-002`).

## Scope
**Release unit**: split-rename

## Assumptions
- `Change` already exposes `is_worktree_only`, `is_untracked`, `is_staged`, `index`, `worktree`, and `path` (lines 66-110), and `Classification.blocking` tests the warning prefixes (lines 119-123).
- `PurePosixPath` from `pathlib` builds the twin path; `Path` is already imported.

## Design decisions
- After the loop of `classify`, derive the twin of each deleted-unstaged path as `<dir>/done/<name>` and warn when that twin is a staged addition or an untracked path.
- Add `WARN split-rename` to the blocking prefixes so `main` returns 1.
- The helper is `_split_renames` (new), a pure function over the changes.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/classify_changes.py`

### Procedure
1. Import `PurePosixPath` from `pathlib` (extend the existing import).
2. Add `_split_renames(changes: list[Change]) -> list[str]`: collect `deleted` (worktree-only with `worktree == "D"`) and `added` (untracked, or staged with `index == "A"`); for each deleted path build `PurePosixPath(old).parent / "done" / PurePosixPath(old).name` and, when its string is in `added`, emit `WARN split-rename: {old} -> {twin}`.
3. In `classify`, extend `result.warnings` with `_split_renames(changes)` before returning.
4. Add `"WARN split-rename"` to the tuple in `Classification.blocking`.
5. Update the module docstring's exit-code sentence to mention the new warning.

### Method
- Keep the function under 15 lines; no extra git call.

### Details
- New symbol: `_split_renames` (new). Existing: `classify`, `Classification`, `Change`.
- Size 10299 bytes before; measure after.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_classify_changes.py -q`; mutation check: remove the call in `classify` and confirm the split tests fail; `uv run ruff format`, `uv run ruff check`, `uv run mypy tools/classify_changes.py`, `uv run bandit tools/classify_changes.py`; smoke run `uv run python tools/classify_changes.py` on the live tree.

## Completion criteria
- The split states produce `WARN split-rename: <old> -> <new>` and exit 1; the clean and unrelated cases produce none; existing tests pass (`REQ-001`, `REQ-002`).

## Out of Scope
- Repairing a split rename; other warning kinds; `manage_workitem_stage.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_split_renames` (new) and extend the import | Completed | 20261211-141005 | 20261211-141005 | Files: tools/classify_changes.py |
| 2 | Wire it into `classify` and `blocking`; update the docstring | Completed | 20261211-141005 | 20261211-141005 | blocking tuple extended with WARN split-rename; the module docstring exit-code sentence names the new warning |
| 3 | Run the tests and the mutation check | Completed | 20261211-141005 | 20261211-141005 | 29 passed; mutation check: removing the _split_renames call in classify made both split tests fail (2 failed, 27 passed), then the call was restored |
| 4 | Run ruff, mypy, bandit, and a smoke run | Completed | 20261211-141005 | 20261211-141005 | ruff, mypy, bandit pass; size gate pass (11000 B, no new violations); smoke run on the live tree exits 0 listing the changed files; known limit (false negative only, reported not fixed): with untracked=normal a brand-new done/ directory prints as `?? <dir>/done/`, so a twin inside a brand-new done/ dir is not flagged; release-unit: row maps to the validation-sequence row and stayed In Progress until the end-of-batch full suite (combined unit and plan-batch run after seq 04): 19251 passed, 1 skipped; coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261211-104222_gitrename001_detect-split-archival-renames.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105400_gitrename001_detect-split-archival-renames.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-110951
- **Related target files**: `tools/classify_changes.py`
