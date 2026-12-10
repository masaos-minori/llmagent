## Goal

State the rollback scope of `scripts/shared/config_undo.py`: what a snapshot restores per participant, what no participant captures and therefore needs a process restart, and what the coordinator reports when a restore fails (REQ-010).

## Scope
**Release unit**: N/A: not part of a release unit

Docstring-only change. No helper is removed and no record shape changes.

## Assumptions

- `vulture --min-confidence 80` finds no unused helper in the undo modules, so the 60%-confidence hits (dataclass attributes read across modules) are not evidence of dead code and justify no removal (`UNK-04`).
- The shared-layer participants are `scripts/shared/llm_hot_config.py:29` / `:44` and `scripts/shared/runtime_tool_registry.py:305` / `:316`; the coordinator is `scripts/agent/services/config_reload_transaction.py`.
- `tokenize_url` and the MCP server definitions stay restart-required, which `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md:45-46` and `:96` already record.

## Design decisions

- State the scope as a rule per participant rather than a field inventory: a `ServiceSnapshot` restores only the attributes its participant captured, because `values` holds the live objects and a restore reattaches exactly those (`scripts/shared/config_undo.py:32-34`).
- Name the consequence for fields outside every participant: they are startup-only and require a process restart. Naming the two known cases (`tokenize_url`, MCP server definitions) is a boundary statement, not a list to maintain.
- State that a failed restore surfaces as the coordinator's degraded report, so a partial rollback is reported rather than hidden.

## Alternatives considered

- Remove the unused-looking helpers to "simplify" the module: rejected (no evidence of absence, and `UNK-04` recommends removing nothing).
- Move the scope statement into `docs/` only: rejected because `REQ-010` requires it where the records are defined, and row `16` states the same rule at the documentation layer.

## Implementation
### Target file
`scripts/shared/config_undo.py`

### Procedure

- Extend the module docstring at `scripts/shared/config_undo.py:1-16` with the per-participant rollback scope, the restart-required consequence, and the degraded report.
- Add one sentence to the `ServiceSnapshot` docstring at `:26-35` stating that a restore covers only captured attributes.
- Add one sentence to the `UndoToken` docstring at `:42-52` stating that a failed `restore` is reported, not retried.

### Method

- Read `scripts/agent/services/config_reload_transaction.py` and `scripts/agent/history.py` first to confirm the degraded-stage wording used by the coordinator, then mirror that term instead of inventing a new one.

### Details

- Keep the value-free reporting statement at `:14-15` (a token names the service and the field paths, never a configuration value).
- No signature, attribute or default changes: `ServiceSnapshot`, `UndoToken` and their fields stay identical.

## Compatibility considerations

- 9 importers and 2 test files: text-only change.
- `tests/agent/services/test_config_reload_transaction.py` already covers partial apply and rollback failure and must keep passing unchanged (`AC-07`).

## Security considerations

- Undo records stay value-free; the added text names services and field paths only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/shared/test_config_undo.py` (row `14`, new module) and `uv run pytest tests/agent/services/test_config_reload_transaction.py`.
- `uv run python tools/check_docstrings.py` after touching `scripts/`.

## Completion criteria

- The module states what a snapshot restores, what no participant captures, and that a failed restore is reported as degraded.
- No helper or attribute is removed, and the existing reload-transaction tests pass unchanged.

## Out of Scope

- Implementing rollback for startup-only fields or making MCP server definitions hot-reloadable.
- Changing the coordinator's degraded-stage behavior.
- Removing any undo helper.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-030520 | 20261211-030532 |  |
| 2 | Run the paired test procedure `implementations/20261211-001217_14_tests_shared_test_config_undo.py.md` | Completed | 20261211-030520 | 20261211-030532 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030520 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-010` (rollback scope stated per participant, including the degraded report)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `scripts/shared/config_undo.py`
