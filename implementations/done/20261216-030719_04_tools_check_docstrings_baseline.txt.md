## Goal

- Edit `tools/check_docstrings_baseline.txt` by row deletion only - `rag/mcp/__init__.py` in commit 1, `rag/models_config.py` in commit 2, `rag/types.py` in commit 4 - so each commit removes exactly the row its own deletion makes unresolvable and the checker never reports a stale entry (REQ-002, REQ-004, REQ-006, REQ-008).

## Scope

**Release unit**: both no-code modules removed with their gate entries

## Assumptions

- Verified at HEAD 146f02001: the file is 256 tab-separated `<relpath>\t<issue kind>` rows keyed relative to `scripts/` with no comment lines, and the rag block runs `:201-234`: `rag/enums.py` `:201`, `rag/exceptions.py` `:202`, `rag/mcp/__init__.py` `:221`, `rag/models_config.py` `:222`, `rag/stage.py` `:226`, `rag/types.py` `:233`, `rag/utils.py` `:234`.
- Verified at HEAD 146f02001: `uv run python tools/check_docstrings.py` reports `OK - no new violations (256 grandfathered in the baseline)`, `write_baseline` is `tools/check_docstrings.py:158-165`, the `--update-baseline` flag is declared at `:184-186` and invoked at `:205-210`, and the `STALE BASELINE ENTRIES` report is `:219-232`.
- No closed Plan edits this file, so the recorded row positions hold until this Plan's own commits shift them: `piprev002` (`:96`), `piprev003` (`:76`), `piprev004` (`:71,106`), and `piprev006` each read the baseline and record that their changes need no baseline edit.
- The Plan's Assumptions bullet fixes the `rag/stage.py` row (`:226`) coordination rule: the row is deleted exactly once across the batch, by whichever commit rewrites that module's first docstring line (`UNK-03`), and this Plan decides it by running the checker in commit 4 rather than assuming it.

## Design decisions

- Delete rows by hand with a text edit rather than regenerating the file: `write_baseline` rewrites all 256 rows, which would silently absorb unrelated drift into the commit the Plan is trying to review (Plan `## Adversarial Verification` correction on `--update-baseline`, Design decision 5).
- Pair each row deletion with the commit that deletes the file it names, never with a later commit: a row left behind produces a `STALE BASELINE ENTRIES` block that the next Plan's gate run would have to explain (Plan REQ-008, AC-6).

## Alternatives considered

- Run `uv run python tools/check_docstrings.py --update-baseline` after each commit: rejected on the mechanism - it regenerates every row, so unrelated docstring drift elsewhere in the tree would land in this Plan's diff (Plan Alternatives, `## Adversarial Verification`).
- Delete all four candidate rows in commit 1: rejected - `rag/models_config.py` and `rag/types.py` still resolve at that point, so removing their rows early makes the checker under-report until those commits land (Plan row responsibility, AC-6).
- Leave `rag/stage.py`'s row for `piprev014` unconditionally: rejected - if commit 4 rewrites that module's first docstring line, the row's kind becomes stale inside this Plan's own batch, and AC-6 forbids a stale-entry block after any commit (Plan `UNK-03`).

## Implementation

### Target file
`tools/check_docstrings_baseline.txt`

### Procedure

1. Capture the baseline row count (`wc -l tools/check_docstrings_baseline.txt`, 256) and the checker's grandfathered count in Plan Phase 1, before commit 1 (Plan Phase 1 baselines).
2. Commit 1: delete the `rag/mcp/__init__.py` row (`:221`) in the same commit as the package deletion (seq 03) (Plan Phase 2, REQ-002, AC-2).
3. Commit 2: delete the `rag/models_config.py` row (`:222`) in the same commit as the module deletion (seq 07) (Plan Phase 3, REQ-004).
4. Commit 4: delete the `rag/types.py` row (`:233`), and run `uv run python tools/check_docstrings.py` to decide whether `rag/stage.py`'s row (`:226`) must also go, per `UNK-03` (Plan Phase 5, REQ-006).
5. After each commit run `uv run python tools/check_docstrings.py` and confirm no `STALE BASELINE ENTRIES` block appears and the grandfathered count moves 255, 254, 254, 253 in commit order (Plan AC-6).

### Method

- Four single-line deletions across three commits, each targeting one row by its module path rather than by a memorised line number - positions shift as the batch deletes rows, so `rag/types.py` sits at `:232` after commit 2's deletion (Plan Phase 1 re-location rule).

### Details

- `rag/enums.py` (`:201`) and `rag/exceptions.py` (`:202`) are not touched by commit 3: the enum move changes no first docstring line, and the Plan's row evidence records that `exceptions.py`'s first line stays `"""Exception hierarchy for the RAG and ingestion layer."""` (seq 23, seq 24).
- The checker keys rows relative to `scripts/`, which is why the file names `rag/mcp/__init__.py` rather than `scripts/rag/mcp/__init__.py` (Plan row evidence).
- The count after the whole batch is 253, or 252 if commit 4 also deletes `rag/stage.py` (Plan AC-6, `UNK-03`).

## Compatibility considerations

- No closed Plan edits this file: `piprev002` (`:96`), `piprev003` (`:76`), `piprev004` (`:71,106`), and `piprev006` each read the baseline and record that their own changes need no baseline edit, so no earlier landing shifts the row positions recorded here.
- `piprev014` is the Plan this Plan must hand the coordination note to: whichever commit deletes `rag/stage.py`'s row must be recorded so `piprev014` does not delete it a second time (Plan `UNK-03`, Phase 6 report).

## Security considerations

- No security property changes; the DESIGN-2 gate lives in `tests/rag/test_fts_sync.py` (seq 02), not in this file.

## Rollback considerations

- Each row deletion is inside the commit that deletes the module it names, so reverting that commit restores the row and the module together and the checker stays consistent at every revert point (Plan Release unit reasons).

## Validation plan

- `git diff -- tools/check_docstrings_baseline.txt` shows deletions only - no added or modified row - after each of the three commits (AC-6).
- `wc -l tools/check_docstrings_baseline.txt` reports 256 before commit 1, 255 after commit 1, 254 after commit 2, 254 after commit 3, and 253 (or 252) after commit 4 (AC-2, AC-6).
- `uv run python tools/check_docstrings.py` prints no `STALE BASELINE ENTRIES` block after any commit of this Plan, and no commit message or step records running the tool with `--update-baseline` (AC-6).
- `grep -n 'rag/mcp\|rag/models_config\|rag/types' tools/check_docstrings_baseline.txt` returns nothing after the batch, while `grep -n 'rag/enums\|rag/exceptions\|rag/utils'` still reports `:201`, `:202`, and the surviving utils row (AC-2, AC-6).

## Completion criteria

- The file holds 253 rows (or 252), contains no row for `rag/mcp/__init__.py`, `rag/models_config.py`, or `rag/types.py`, still holds the `rag/enums.py` and `rag/exceptions.py` rows, the diff is deletions only, and every commit's checker run reports no stale entry (REQ-002, REQ-004, REQ-006, REQ-008; AC-2, AC-6).

## Out of Scope

- regenerating the baseline with `--update-baseline`; editing any row's issue kind; adding rows for modules this Plan creates; the `tests/rag/test_fts_sync.py` gate logic (seq 02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Capture the baseline count and the checker output in Plan Phase 1 | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-6 executed in piprev013 commits 7ffc363ea 39304e50e dceb572f1 |
| 2 | Delete the `rag/mcp/__init__.py` row in commit 1 | Completed | 2026-12-16 | 2026-12-16 | REQ-002, AC-2 executed in piprev013 commits 7ffc363ea 39304e50e dceb572f1 |
| 3 | Delete the `rag/models_config.py` row in commit 2 | Completed | 2026-12-16 | 2026-12-16 | REQ-004, AC-6 executed in piprev013 commits 7ffc363ea 39304e50e dceb572f1 |
| 4 | Delete the `rag/types.py` row in commit 4 and decide `rag/stage.py` by running the checker (`UNK-03`) | Completed | 2026-12-16 | 2026-12-16 | REQ-006, AC-6 executed in piprev013 commits 7ffc363ea 39304e50e dceb572f1 |
| 5 | Record which commit deleted `rag/stage.py`'s row in the Phase 6 hand-off note for `piprev014` | Completed | 2026-12-16 | 2026-12-16 | REQ-012, `UNK-03` executed in piprev013 commits 7ffc363ea 39304e50e dceb572f1 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| Follow-up: record which commit deleted baseline row `rag/stage.py` for `piprev014` (`UNK-03`) | 5 | Plan coordination, not an Issue | Not created - record in `piprev014`'s Plan when it is written | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002, REQ-004, REQ-006, REQ-008
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `tools/check_docstrings_baseline.txt`

## Execution Result (2026-12-16)
- Verification at HEAD 287ba4fb4: the file holds 255 rows, not the plan's 256, because earlier plans removed rows; every cited row was re-located by path text: `rag/mcp/__init__.py` at `:220` (plan `:221`), `rag/models_config.py` at `:221` (plan `:222`), `rag/types.py` at `:232` (plan `:233`), `rag/stage.py` at `:225` (plan `:226`), `rag/enums.py` at `:200` and `rag/exceptions.py` at `:201` (plan `:201`, `:202`).
- Executed by row deletion only (REQ-008): `7ffc363ea` deleted the mcp row (255 to 254), `39304e50e` the models_config row (254 to 253), and `dceb572f1` the types row (253 to 252). `--update-baseline` was never run in any commit.
- The conditional fourth row was not deleted: commit 4 widened `scripts/rag/stage.py`'s docstring body (see the stage.py record), which keeps the recorded violation kind unchanged, and `check_docstrings.py` reported no stale entry after the commit, so `rag/stage.py` stays valid. `rag/enums.py` and `rag/exceptions.py` likewise stayed valid across `d583ba334`.
