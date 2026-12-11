## Goal
Pin the `split-rename` warning with porcelain fixtures that fail before the tool change (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: split-rename

## Assumptions
- Existing tests build porcelain with `_z(...)`, parse with `cc.parse_porcelain_z`, and assert on `cc.classify(...)` warnings and `blocking` (lines 92-176).
- The exact porcelain entry of the added `done/` file after a stash round trip is not recorded (UNK-01 of the Plan): both the staged-add and the untracked variants are tested.
- The split fixtures fail before seq 02 and pass after it.

## Design decisions
- One test per variant plus the negative cases; assert the exact warning text `WARN split-rename: <old> -> <new>` and that `blocking` is true.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tests/tools/test_classify_changes.py`

### Procedure
1. After `test_unmerged_flagged`, add the four tests below.
2. Run the module against the unchanged tool and confirm the two split tests fail.

### Method
- Split, staged add: `_z(" D issues/x.md", "A  issues/done/x.md")` gives the warning and `blocking`.
- Split, untracked: `_z(" D issues/x.md", "?? issues/done/x.md")` gives the warning and `blocking`.
- Clean rename: `_z("R  issues/done/x.md", "issues/x.md")` gives no warning.
- Unrelated: `_z(" D issues/x.md", "A  docs/done/x.md")` and `_z(" D issues/x.md", "A  issues/done/y.md")` give no warning.
- One end-to-end call of `cc.main(["--status-file", ...])` on the split state returns 1.

### Details
- New test names: `test_split_rename_staged_add_is_flagged` (new), `test_split_rename_untracked_twin_is_flagged` (new), `test_clean_rename_is_not_a_split` (new), `test_unrelated_deletion_and_addition_are_not_a_split` (new).
- Reuse `_status_file` for the `main` call.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_classify_changes.py -q`; fixtures fail before seq 02 and pass after; `uv run ruff format` and `uv run ruff check` on the file.

## Completion criteria
- Four new tests exist; the two split tests fail on the unchanged tool and pass after seq 02; the other two pass both ways (`REQ-001`, `REQ-002`).

## Out of Scope
- Changing existing tests or the tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the four porcelain tests | Completed | 20261211-141005 | 20261211-141005 | Files: tests/tools/test_classify_changes.py |
| 2 | Run the module against the unchanged tool and confirm the split tests fail | Completed | 20261211-141005 | 20261211-141005 | release-unit allowed red state: the 2 split tests failed on the unchanged tool (warnings == []); 27 others passed including the 2 negative fixtures |
| 3 | Run ruff format and ruff check | Completed | 20261211-141005 | 20261211-141005 | ruff format and ruff check pass; release-unit: row maps to the validation-sequence row and stayed In Progress until the end-of-batch full suite (split-rename unit run combined with the plan-batch run after seq 04): 19251 passed, 1 skipped; coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change) |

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
- **Related target files**: `tests/tools/test_classify_changes.py`
