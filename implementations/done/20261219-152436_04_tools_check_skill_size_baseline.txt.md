## Goal

Re-record the `rules/tool-gates.md` entry in the size baseline so the ruff row's wording growth passes `check_skill_size.py` (`REQ-007`, the file is already at its recorded ceiling).

## Scope
**Release unit**: gate-scope wording

- In scope: the entry at line 16 and one dated note comment above it.
- Out of scope: every other entry; `check_skill_size.py` itself.

## Assumptions

- The ruff row grows by about 304 B (359 B row measured at line 72, projected 663 B), so the entry becomes about 21218 B. `check_skill_size.py` reports an entry at or under the 20480 B limit as stale, so this entry must stay above the limit; it already does.
- `--update-baseline` rewrites the baseline from every over-limit file, so run it only when the working tree holds this change alone; otherwise a second over-limit file would be re-recorded by accident.
- The alternative allowed by `REQ-007` — a size-neutral rewrite of the row — is not taken here because the two added clauses cannot fit the existing 359 B row.

## Design decisions

- Keep the row inside `rules/tool-gates.md`: the drift check parses this file's table, so moving the wording to another file would leave its checker row unmatched.

## Alternatives considered

- Shrinking another row in the same file to make room: rejected, it changes unrelated documented policy (`AGENTS.md` rule 5).

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
1. Land the row wording of row 3 first, then run `uv run python tools/check_skill_size.py --update-baseline`.
2. Add the dated note comment above the entry in the house style, naming the cycle and the reason.

### Method
Note format, matching the note at line 11:
```
# Re-recorded at 21218 (2026-12-19, cigat001 cycle): the ruff row states the tests/ and tools/ scope, the ids-only
# clause, and the hook-rev SHOULD-track policy. The file was at its ceiling with 0 B headroom, so the growth must be
# re-recorded in the same change; the ceiling equals the accepted size.
rules/tool-gates.md	21218
```

### Details
- The entry line is tab-separated; `--update-baseline` writes the measured size, so record the measured value, not the projected one.

## Compatibility considerations

`tests/tools/test_check_skill_size.py` reads the baseline through the tool; no test pins this entry's value.

## Security considerations

N/A: a baseline data file.

## Rollback considerations

Revert the commit together with `rules/tool-gates.md` (row 3), the release unit.

## Validation plan

- `uv run python tools/check_skill_size.py` — exit 0 with the re-recorded entry (`AC-007`).
- `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md` — 0 B headroom after the change, which is the expected state.

## Completion criteria

- `AC-007` holds: the size gate passes with the entry re-recorded in the same change as the wording.

## Out of Scope

- Lowering the ceiling; other files' entries.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-record the `rules/tool-gates.md` entry with the dated note | Completed | 2026-12-19 | 2026-12-19 | `REQ-007`; entry written as the measured 21269 B, not the projected 21218 B (landed row 713 B); done in the same change as the row, edited directly to avoid `--update-baseline` re-recording any other over-limit file |
| 2 | Run the documentation checker named in `rules/tool-gates.md` | Completed | 2026-12-19 | 2026-12-19 | `check_skill_size.py` exit 0; `--headroom` shows 21269/21269 = 0 B as expected; 27 size-gate tests green |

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
- **Requirement ID**: `REQ-007` (the size growth of `rules/tool-gates.md` is recorded in its baseline entry in the same change)
- **Source issue**: issues/done/20261219-100836_cigat001_close-ruff-format-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-143853_cigat001_close-ruff-format-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-152436
- **Related target files**: `tools/check_skill_size_baseline.txt`
