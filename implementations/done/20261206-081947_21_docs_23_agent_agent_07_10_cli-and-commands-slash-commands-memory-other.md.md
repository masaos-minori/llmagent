## Goal

Make the `/memory` lines in the Other-category document use the marker the command test recognizes, and state the
command as not registered.

## Scope

**Release unit**: documentation symbol references

Plan step 10 (Phase 10) of Plan `plans/done/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 21, added 2026-12-06 by user decision): Modify — reword the lines that name `/memory` so each carries the
`legacy` marker the command test accepts, and remove the claim that the command is still registered.

## Assumptions

- `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_active_docs_match_registered_commands` exempts only
  lines containing `旧` or `legacy`; `retired` is not accepted, so the 11 lines that name `/memory` in this file are the
  remaining source of the failure after row 15.
- `/memory` is not in `_COMMANDS` in `scripts/agent/commands/command_defs_list.py`, so the statements that the command
  and its usage forms "are still registered" are false at HEAD.
- The usage-form table is kept, because the document's purpose is the historical record of the retired surface; only the
  wording that the test reads changes.
- `check_docs_consistency.py --domain agent` does not flag this file at HEAD, so the change is driven by the command
  test, not by a checker finding.

## Design decisions

- The marker word `legacy` is used rather than `旧`, because the document is written in English and `legacy` is accepted
  by both the command test and `tools/_docs_consistency_lib.py` `is_historical_line`.
- The false registration claim is removed rather than re-marked, because a historical record may say the name is
  historical but cannot assert current registration that no longer exists.

## Alternatives considered

- Extending the command test's marker list to accept `retired`: rejected, because the test is not a row of this Plan and
  the change would alter behavior for every document (`UNK-03`).
- Deleting the usage-form table: rejected, because `docs/00_index.md` and the row 19 mapping keep the retired-surface
  history in this chapter, and deletion would remove the record the Plan's `Implementation Intent` preserves.

## Implementation
### Target file
`docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md`

### Procedure

Reword `:28`, `:32`, `:34`, `:38`, `:40`-`:49`, `:57` and `:62` so every line that names `/memory` carries the `legacy`
marker, and replace the two statements that assert the command is still registered with the state at HEAD.

### Method

Take the registration state from `_COMMANDS` in `scripts/agent/commands/command_defs_list.py` and keep the marker in the
same line as the retired name, which is the convention both checks implement.

### Details

Lines to correct: `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md:28`, `:34`, `:38`, `:40`
(table header), `:42`-`:49` (usage rows), `:57`, `:62`. The frontmatter title is not a line that names `/memory`, so it
is not part of the change.

Step 3a findings recorded before execution:
- The Plan's row 15 evidence named only `agent_07_01`; the command test reads this file too, so row 15 alone cannot make
  `test_active_docs_match_registered_commands` pass. Row 21 was added by user decision on 2026-12-06.
- `check_docs_consistency.py --domain agent` reports no finding for this file, so the docs-side marker set
  (`tools/_docs_consistency_lib.py` `_HISTORICAL_MARKERS`, which includes `retired`) and the command test's narrower set
  (`旧` or `legacy`) differ here as procedure 15 stated.
- The frontmatter title `Agent CLI and Commands - Slash Commands - Other and Retired Memory Commands` does not name
  `/memory`; it is reported, not changed.

## Compatibility considerations

Read by `tests/docs/test_command_docs_sync.py`, which lists this file explicitly, and by
`tools/check_docs_consistency.py --domain agent`; cited by 11 files in `docs/`. Part of the release unit, so the
release-unit acceptance is confirmed at the end-of-unit run.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/docs/test_command_docs_sync.py -q`: `test_active_docs_match_registered_commands` passes (AC-003);
  `test_memory_commands_in_registry` is recorded as still failing (`UNK-01`).
- `uv run python tools/check_docs_consistency.py --domain agent`: 0 errors and 0 warnings at the end-of-unit run; no
  finding for this file.
- `uv run python tools/check_docs_structure.py`, `check_docs_quality`, `check_docs_content_policy` on the file.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

Every line that names `/memory` carries a marker the command test accepts, no line asserts the command is registered,
and `test_active_docs_match_registered_commands` passes (AC-002, AC-003).

## Out of Scope

`tests/docs/test_command_docs_sync.py` and its `test_memory_commands_in_registry` assertion (`UNK-01`);
`tools/_docs_consistency_lib.py` marker list (`UNK-03`); the frontmatter title.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the `/memory` lines per Procedure/Method/Details | Completed | 20261206-082151 | 20261206-082151 | Plan step 10, frozen row 21; release unit "documentation symbol references" reworded :28, the section heading, :34, :38, the table header and the 8 usage rows, :57 and the keyword line so every line that names /memory carries legacy. The two statements that asserted the command is still registered are replaced by the state at HEAD: /memory is not in _COMMANDS |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain agent`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `tests/docs/test_command_docs_sync.py`, then `uv run python tools/run_validation_gates.py` | Completed | 20261206-082151 | 20261206-082151 | `rules/tool-gates.md` docs rows documentation-only case. tests/docs/test_command_docs_sync.py now passes test_active_docs_match_registered_commands and only test_memory_commands_in_registry fails, the UNK-01 baseline case. check_docs_consistency --domain agent reports no finding for this file, check_docs_structure passes, gates pass |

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
- **Requirement ID**: `REQ-002` (retired-name statements carry a marker the enforcing check recognizes); `AC-002`, `AC-003`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-081947
- **Related target files**: `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md`
