## Goal

Record `scripts/shared/config_field_types.py` as the shared-layer message-shape contract that the other shared validators align to, without changing any message (REQ-006): the module already reports field path, expected type, received type name and rule, never the supplied value.

## Scope
**Release unit**: value-free message shape and its assertions

Docstring-only change in one module. No rule, signature, message or exception behavior changes.

## Assumptions

- The message shape is already value-free at `scripts/shared/config_field_types.py:73-79`, `:273-279` and `:283-300`, so this row carries no code change; the value-echo fixes land in `scripts/shared/config_utils.py` and `scripts/shared/logger.py`.
- The pins that must keep passing are the type-only assertions in `tests/shared/test_config_field_types.py`, `tests/shared/test_mcp_config.py` and `tests/agent/test_config_builders.py`.

## Design decisions

- Name the module as the reference for the message shape (field path, expected type label, received type name, safe category, never the value) and state that the other shared validators align to it, so a later reader has one place to consult (REQ-006).
- Keep the statement declarative: no list of every validator that conforms.

## Alternatives considered

- N/A: docstring-only row; the alternative already rejected in the Plan is moving the contract text into `docs/` only, which `REQ-006` and `REQ-013` split between code and documentation.

## Implementation
### Target file
`scripts/shared/config_field_types.py`

### Procedure

- Extend the module docstring at `scripts/shared/config_field_types.py:1-14` with the message-shape contract sentence naming this module as the shared-layer reference.
- Add one line to the `ConfigFieldTypeError` docstring at `:57-65` stating that the message never contains the rejected value.

### Method

- Read `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` before writing, so the wording matches the failure-classification authority for config errors.

### Details

- Keep `FieldRule` and `_reject_type` text unchanged; the wording of the contract lives in the docstrings only.

## Compatibility considerations

- 22 importers, 8 test files: text-only change, so no pin is affected.
- Module size stays under the 32768 B gate.

## Security considerations

- The value-free rule is the confidentiality boundary this row records; no new surface.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/shared/test_config_field_types.py` — passes unchanged.
- `uv run python tools/check_docstrings.py` after touching `scripts/`.

## Completion criteria

- The module states the message-shape contract and that the raised message never carries the rejected value.
- `tests/shared/test_config_field_types.py` passes with no assertion edited.

## Out of Scope

- Changing any message text or rule in this module.
- `scripts/shared/config_utils.py` and `scripts/shared/logger.py` message changes, which are separate rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-030520 | 20261211-030532 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030520 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-006` (shared-layer validation errors never carry the supplied value)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `scripts/shared/config_field_types.py`
