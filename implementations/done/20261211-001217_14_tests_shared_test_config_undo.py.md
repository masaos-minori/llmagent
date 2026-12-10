## Goal

Create `tests/shared/test_config_undo.py` (new) to pin the stated rollback scope of the shared undo records: what a snapshot restores, and that a failed restore is reported rather than silently ignored (REQ-012; AC-07).

## Scope
**Release unit**: value-free message shape and its assertions

New test module covering `implementations/20261211-001217_07_scripts_shared_config_undo.py.md`.

## Assumptions

- `tests/agent/services/test_config_reload_transaction.py:1-20` already exercises the coordinator's partial-apply and rollback-failure paths against real participants; this module tests the shared records only, so it must not duplicate the coordinator's cases.
- The shared participants are `scripts/shared/llm_hot_config.py:29` / `:44` and `scripts/shared/runtime_tool_registry.py:305` / `:316`; their `snapshot()` and `restore()` shapes are what the records carry.
- The records are plain dataclasses (`scripts/shared/config_undo.py:25-56`), so cases can construct them directly without a coordinator.

## Design decisions

- Test the record contract, not the reload flow: build a `ServiceSnapshot` with a captured mutable object, mutate the object, restore, and assert only the captured attributes return, which is the scope statement the module now documents.
- Cover the failed-restore path at the record level: a `restore` callable that raises keeps the `UndoToken` usable for reporting and does not swallow the failure.

## Alternatives considered

- Extend `tests/agent/services/test_config_reload_transaction.py` instead: rejected because that file owns the coordinator, and `REQ-010` is about the shared records the shared layer exposes.

## Implementation
### Target file
`tests/shared/test_config_undo.py` (new)

### Procedure

- Add `test_restore_reattaches_captured_values` (new): snapshot a small mutable holder, mutate it, call `restore`, assert the holder returns to the captured state.
- Add `test_restore_covers_only_captured_attributes` (new): mutate an attribute the participant did not capture and assert it stays mutated after restore, pinning the stated scope.
- Add `test_token_fields_are_value_free` (new): construct an `UndoToken` and assert its fields name the service and the field paths only, mirroring the value-free statement at `scripts/shared/config_undo.py:14-15`.
- Add `test_restore_failure_is_reported_not_suppressed` (new): a `restore` callable that raises propagates the exception to the caller.

### Method

- Define a small mutable holder dataclass locally in the test module (new) as the participant stand-in; no production participant object is instantiated.
- Import only from `shared.config_undo`.

### Details

- Keep the module small and free of fixtures beyond `pytest` defaults; no tmp_path is needed.
- Do not assert anything about degraded-stage reporting: that is the coordinator's behavior and already covered by `tests/agent/services/test_config_reload_transaction.py`.

## Compatibility considerations

- New module: nothing depends on it. The 9 importers and 2 existing test files of the undo module are untouched.

## Security considerations

- The value-free case is a guard against undo records starting to carry configuration values.

## Rollback considerations

- N/A: revert the commit that adds the file. Row `07` is text-only and stays valid either way.

## Validation plan

- `uv run pytest tests/shared/test_config_undo.py -v`, with `git add -N tests/shared/test_config_undo.py` first so the validation gates see the new file.
- `uv run pytest tests/agent/services/test_config_reload_transaction.py` to confirm no overlap broke.
- `uv run diff-cover` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The two scope cases pin which attributes a restore covers, and the failure case pins that a failing restore surfaces to the caller.
- The value-free case passes, and no reload-transaction test is modified.

## Out of Scope

- Testing `scripts/agent/services/config_reload_transaction.py` behavior.
- Implementing rollback for startup-only configuration fields.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module and add the cases described in Implementation > Procedure | Completed | 20261211-030521 | 20261211-030532 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030521 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-012` (new tests), `REQ-010` (the rollback scope the cases pin)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `tests/shared/test_config_undo.py`
