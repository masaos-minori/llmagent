## Goal

Reword the `/memory` mention so it uses the marker the command test recognizes.

## Scope
**Release unit**: documentation symbol references

Plan step 6 (Phase 6) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 15): Modify — reword the `/memory` mention so it uses the historical marker the command test recognizes.

## Assumptions

- `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_active_docs_match_registered_commands` exempts
  only lines containing `旧` or `legacy`; `retired` is not accepted by that test, which is why this file is the
  source of its failure (Plan `UNK-02`, resolved).
- The broader `tools/_docs_consistency_lib.py` marker list does accept `retired`, so `check_docs_consistency.py`
  does not flag the line; the two checks have different marker sets, and the narrower one governs this row.

## Design decisions

- The line stays as historical record and only its marker word changes; the reference to the document that holds the
  retired-command history stays, so the link graph is unchanged.

## Alternatives considered

- Extending the test's marker list to accept `retired`: rejected, because the test is not this Plan's row and
  changing it would alter behavior for every document (`UNK-03`).

## Implementation
### Target file
`docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`

### Procedure

Reword the table row at `:40` so the `/memory` mention carries `legacy` instead of `retired`.

### Method

Keep the marker inside the same line as the retired name, which is the convention both checks implement.

### Details

Line to correct: `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md:40` ("Slash commands: Other
(`/help`) and the retired `/memory` notice") → the `legacy` phrasing. The command index row itself is removed by
row 13.

Step 3a findings recorded before execution:
- `:40` is confirmed at HEAD and the change is applied with the `legacy` marker, which the command test accepts.
- The Validation plan's claim that `test_active_docs_match_registered_commands` passes after this row does not hold.
  After `:40` is corrected the same assertion fails on `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md`,
  which names `/memory` on 10 lines (`:28`, `:34`, and the subcommand table `:42`-`:49`) with the word `Retired` only,
  and that file is not a row of the Plan's frozen table, so it is not a modification target for this Plan.
- The contradiction is reported to the user rather than resolved by editing `agent_07_10`, and no baseline entry is
  added for `test_active_docs_match_registered_commands` without approval.

## Compatibility considerations

Read by `tests/docs/test_command_docs_sync.py`, which lists this file explicitly, and by
`tools/check_docs_consistency.py --domain agent`; cited by 11 files in `docs/`. `test_memory_commands_in_registry`
is not satisfied by this change and stays failing (`UNK-01`).

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/docs/test_command_docs_sync.py -q`: `test_active_docs_match_registered_commands` passes (AC-003).
- `uv run python tools/check_docs_consistency.py --domain agent`: 0 errors and 0 warnings.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

The line carries a marker the command test accepts, the command test's doc-sync assertion passes, and the remaining
assertion is recorded as out of this Plan's scope (AC-002, AC-003, AC-007).

## Out of Scope

`tests/docs/test_command_docs_sync.py` and its `test_memory_commands_in_registry` assertion (`UNK-01`);
`tools/_docs_consistency_lib.py` marker list (`UNK-03`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword `:40` to the `legacy` marker per Procedure/Method/Details | Completed | 20261206-082201 | 20261206-082201 | Plan step 6, frozen row 15; release unit "documentation symbol references" reworded :40 to the legacy marker |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain agent`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Completed | 20261206-082201 | 20261206-082201 | `rules/tool-gates.md` docs rows documentation-only case. test_active_docs_match_registered_commands passes only after row 21 was added by user decision, because agent_07_10 names /memory on 10 lines with the word Retired only, which the test does not exempt. Rows 15 and 21 are both applied, so the assertion passes; test_memory_commands_in_registry stays failing as UNK-01. Gates pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry` stays failing; its assertion is not this Plan's scope | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (retired-name statements carry a marker the enforcing check recognizes); `AC-002`, `AC-003`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`
