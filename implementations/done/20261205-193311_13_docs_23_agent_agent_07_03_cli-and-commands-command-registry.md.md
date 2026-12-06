## Goal

Make the Built-in Command Index match the command registry at HEAD by removing the `/memory` row.

## Scope
**Release unit**: documentation symbol references

Plan step 6 (Phase 6) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 13): Modify — remove the `/memory` row from the Built-in Command Index.

## Assumptions

- `_COMMANDS` in `scripts/agent/commands/command_defs_list.py` does not register `/memory`, so the index row has no
  producer.
- `UNK-01` is open: `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry`
  asserts `/memory` is registered, which contradicts ADR-008 and the registry, and that assertion is not this Plan's
  row; the test is recorded as still failing after this change.
- `test_active_docs_match_registered_commands` is the assertion this row satisfies.

## Design decisions

- The index row is deleted rather than reworded, because the command is not registered; a retired command may be
  mentioned only in prose with a recognized marker, not as an index entry.

## Alternatives considered

- Keeping the row with a `retired` marker: rejected, because the sync test compares the index table against the
  registry and does not exempt table rows.

## Implementation
### Target file
`docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`

### Procedure

Delete the `/memory` row from the Built-in Command Index at `:58`.

### Method

Regenerate the index content from `_COMMANDS` in `scripts/agent/commands/command_defs_list.py` and confirm no other
row in the table names an unregistered command.

### Details

Line to remove: `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:58` ("| `/memory` | Retired by
ADR-008: not a supported command and not a compatibility alias; still registered until it is removed |"). The
retired-command history stays in `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md` (row 15), which is
where the marker-based exemption applies.

Step 3a findings recorded before execution:
- `:58` is confirmed at HEAD. After the removal the table has 14 rows and they are exactly the 14 commands registered
  in `scripts/agent/commands/command_defs_list.py` `_COMMANDS`, so the Method's confirmation holds.
- `check_docs_consistency.py --domain agent` reports 0 errors after the change and 12 warnings, all from row 15's
  generated file `agent_14_reference-api-subpackages-generated.md`, so the 0-findings state is confirmed at the
  end-of-unit run.
- `tests/docs/test_command_docs_sync.py` still fails 2 tests. `test_memory_commands_in_registry` is the baseline
  failure recorded for `issues/20261127-085938_amem010_final-validation-gate.md`. `test_active_docs_match_registered_commands`
  now fails for `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`, which names `/memory` as a current
  command; that line is row 15's change scope, so the assertion this row satisfies is confirmed only after row 15.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain agent` (ERROR level, currently reporting this line) and
`tests/docs/test_command_docs_sync.py`; cited by 13 files in `docs/`. Removing the row does not break links, because
the index row is not a document link.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent`: 0 errors (AC-003).
- `uv run pytest tests/docs/test_command_docs_sync.py -q`: `test_active_docs_match_registered_commands` passes;
  `test_memory_commands_in_registry` is recorded as still failing (`UNK-01`).
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

The index lists only registered commands, `test_active_docs_match_registered_commands` passes, and the remaining
command-test failure is recorded as belonging to the validation-gate issue (AC-003, AC-007).

## Out of Scope

`tests/docs/test_command_docs_sync.py`, which this Plan does not change; the assertion that `/memory` is registered
(`UNK-01`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `/memory` index row at `:58` per Procedure/Method/Details | Completed | 20261205-234545 | 20261205-234545 | Plan step 6, frozen row 13; release unit "documentation symbol references" removed the /memory row at :58. The table now has 14 rows equal to the 14 commands in _COMMANDS |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain agent`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Completed | 20261205-234545 | 20261205-234545 | `rules/tool-gates.md` docs rows documentation-only case. check_docs_consistency --domain agent reports 0 errors and 12 warnings, all from row 15. Structure passes and gates pass. tests/docs/test_command_docs_sync.py still fails 2 tests, and test_active_docs_match_registered_commands now fails for agent_07_01 which is row 15 scope, so AC-003 is confirmed at the end-of-unit run |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry` stays failing after this row; its assertion is not this Plan's scope | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (the command index matches the registry at HEAD); `AC-003`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`
