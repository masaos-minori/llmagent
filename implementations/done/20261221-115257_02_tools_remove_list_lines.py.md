## Goal

- Generalize the docstring example of `tools/remove_list_lines.py` so the tool's description no longer names one work-list file (Plan REQ-002, AC-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: the tool is 2690 B; its docstring opens "A running work list (for example `memo3.md`) carries one `- <path>` line per procedure" at `tools/remove_list_lines.py:4-5`; no live file other than `tools/TOOL_DESCRIPTIONS.md` names the tool (whole-word search this cycle).
- The `tools/TOOL_DESCRIPTIONS.md` row (line 249 at HEAD) already describes the scope without the memo3 example, so the row is re-read for agreement, not rewritten (Plan Design wording decision).
- `memo3.md` exists at HEAD as an untracked, owner-maintained file (`git status`, checked this cycle); the `--memo` default in `tools/set_cycle_rows.py` keeps its memo3 default because that is a different tool and out of the recorded decision (Plan Design predictable-fallout note).
- The overlap report for this Plan (Step 2 run) shows the only shared target file with auditret001 is `tools/TOOL_DESCRIPTIONS.md`, handled disjointly by the row document.

## Design decisions

- Replace only the opening clause with the Plan's wording "An owner-maintained Markdown work-list file at the repository root carries one `- <path>` line per procedure" and keep every other docstring sentence byte-identical, including the Behavior and Exit codes blocks (Plan Design wording decision; AC-002 keeps usage and exit codes unchanged).
- The change is docstring-only: no code path in `main` changes, so the companion tests (its row document) pass before and after (Plan Tests note that no behavior exists to fail first on).

## Alternatives considered

- Also rename the `list_file` argument or add a default list file: rejected — the Plan records a wording-only keep; argument changes would ripple into callers and the sync-checked row text without any requirement (Plan Out-of-Scope discipline).

## Implementation
### Target file
`tools/remove_list_lines.py`

### Procedure
1. Edit the docstring opening clause (REQ-002): in the paragraph at `tools/remove_list_lines.py:4-5`, replace "A running work list (for example `memo3.md`)" with "An owner-maintained Markdown work-list file at the repository root", keeping the rest of the sentence and the remaining docstring unchanged.
2. Verify AC-002: `grep -n memo3 tools/remove_list_lines.py` prints nothing; re-read the `tools/TOOL_DESCRIPTIONS.md` row of the tool for agreement with the new wording (the row already uses the general phrase).
3. Run `uv run ruff format`, `uv run ruff check`, and `uv run mypy tools/remove_list_lines.py` (Plan Tests static checks).

### Method
- The docstring first line (used as the argparse description at `tools/remove_list_lines.py:39`) is untouched, so CLI help text stays stable.

### Details
- No runtime symbol changes; `main`, the `targets` matching set, and the atomic write stay byte-identical.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` compares rows against tool files; the row already matches the generalized scope, so the sync gate passes with either wording (AC-002 boundary).
- The companion `tests/tools/test_remove_list_lines.py` (its row document) runs against the post-edit file and must pass unchanged (AC-002).

## Security considerations

- N/A: docstring wording change only.

## Rollback considerations

- `git revert` of the implementing commit restores the original docstring line.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/remove_list_lines.py` | Static | `grep -n memo3 tools/remove_list_lines.py`; `uv run ruff format`; `uv run ruff check`; `uv run mypy tools/remove_list_lines.py` | grep empty; static checks clean (AC-002) |
| `tools/remove_list_lines.py` | Consumer unit | `uv run pytest tests/tools/test_remove_list_lines.py` | All pass unchanged before and after the edit |

## Completion criteria

- The docstring names no specific work-list file, grep for memo3 is empty, usage and exit codes are unchanged, and the companion tests pass (Plan AC-002).

## Out of Scope

- The new test file itself (its row document). The `Tool lifecycle` paragraph (the descriptions-file row document). The `set_cycle_rows.py` `--memo` default (kept unchanged by the Plan decision).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | N/A | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — |  |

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
- **Requirement ID**: REQ-002 (generalize the remove_list_lines wording)
- **Source issue**: issues/20261220-122355_procaid001_procedure-aid-overlap.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-080115_procaid001_procedure-aid-overlap.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-115257
- **Related target files**: `tools/remove_list_lines.py`
