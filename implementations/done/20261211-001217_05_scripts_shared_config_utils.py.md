## Goal

Remove the supplied configuration value from every value-bearing validation message in `scripts/shared/config_utils.py`, keeping each module's existing message grammar (REQ-006, REQ-007).

## Scope
**Release unit**: value-free message shape and its assertions

- In scope: the seven `ValueError` messages that interpolate `{value!r}` at `scripts/shared/config_utils.py:77`, `:80`, `:97`, `:144`, `:147`, `:151`, `:154`.
- Out of scope: the environment-reference message at `:37-40` (it names the variable, not its resolved value), and the already value-free message at `:52`.

## Assumptions

- No external consumer parses these messages; only `tests/shared/test_config_utils.py` pins the value-bearing text (Plan `Design` consumer scan), so the paired test row is the only consumer to update.
- Safe categories stay in the message: type name, `bool`, `non-finite`, `negative`.
- The key name is a caller-supplied identifier, not a configuration value, so `'{key}'` stays.

## Design decisions

- Delete only the trailing `: {value!r}` suffix; keep `'{key}' must be {type_label}, got <category>` so per-module grammar is preserved and type-only pins in other modules keep passing (REQ-007).
- `scripts/shared/config_field_types.py` remains the reference shape (row `04`); this module aligns to it rather than redefining the contract.

## Alternatives considered

- Replace these helpers with `scripts/shared/config_field_types.py` primitives: rejected for this Plan because it would move 17 importers' behavior and is not what `REQ-007` asks (it asks for the value removed, grammar preserved).
- Keep the value but truncate it: rejected because truncation still discloses part of a token.

## Implementation
### Target file
`scripts/shared/config_utils.py`

### Procedure

- In `get_typed`, drop `: {value!r}` from the two raises at `scripts/shared/config_utils.py:77` and `:80`.
- In `get_strict_bool`, drop it from the raise at `:97`.
- In `get_non_negative_number`, drop it from the four raises at `:144`, `:147`, `:151`, `:154`.
- Update the `Raises:` wording of each touched docstring so it no longer promises the value ("naming the key and the received value" becomes "naming the key and the received type or category").

### Method

- `get_str` at `:52` is unchanged; verify it stays value-free when touching the file.
- Keep exception types (`ValueError`) and the order of the checks in `get_non_negative_number` (bool, type, finiteness, sign) unchanged.

### Details

- After the change the four categories read: `got bool`, `got {type(value).__name__}`, `got non-finite value`, `got negative value`.
- `get_strict_bool`'s docstring promise at `:88-94` ("raises `ValueError` naming the key") already matches the new text; only the raise changes.

## Compatibility considerations

- 17 importers keep identical control flow and exception types; only message text changes.
- `tests/shared/test_config_utils.py` assertions that pin `got bool: True`-style text are rewritten by row `12`, not deleted (REQ-012).
- Log output that embeds these messages loses the value, which is the intended confidentiality change; diagnostic value is retained through the key name and category.

## Security considerations

- Closes the value-echo path: a token configured as a numeric or boolean field can no longer appear in an exception message, an application log, or an audit event.

## Rollback considerations

- Revert the commit together with the paired test row, because the assertions pin the new text; rolling back only the module leaves the rewritten assertions failing.

## Validation plan

- `uv run pytest tests/shared/test_config_utils.py` (row `12` rewrites the pinned assertions).
- `uv run pytest tests/shared/test_config_field_types.py tests/shared/test_mcp_config.py tests/agent/test_config_builders.py` — the type-only pins must stay green.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run bandit -r scripts/ -c pyproject.toml`.

## Completion criteria

- No message raised from this module contains a configured value, and each message still names the key, the expected type label and the received category.
- Every previously pinned assertion still asserts the same contract without the value (`AC-05`, `AC-11`).

## Out of Scope

- New configuration keys, new validation rules, and the removed-key wording in `scripts/shared/config_validator.py`.
- Redaction coverage in `scripts/shared/logger.py` (row `06`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-030520 | 20261211-030532 |  |
| 2 | Run the paired test procedure `implementations/20261211-001217_12_tests_shared_test_config_utils.py.md` | Completed | 20261211-030520 | 20261211-030532 |  |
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
- **Requirement ID**: `REQ-006` (never carry the supplied value), `REQ-007` (this module aligns without grammar change)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `scripts/shared/config_utils.py`
