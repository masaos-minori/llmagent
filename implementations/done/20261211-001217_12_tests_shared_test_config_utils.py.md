## Goal

Rewrite the value-bearing assertions in `tests/shared/test_config_utils.py` so they pin the new value-free message shape, without weakening or deleting any assertion (REQ-012; REQ-010 of the Plan's AC-05 and AC-11).

## Scope
**Release unit**: value-free message shape and its assertions

Test-only change in `tests/shared/test_config_utils.py`. Covers `implementations/20261211-001217_05_scripts_shared_config_utils.py.md`.

## Assumptions

- The value-bearing pins are the ten lines recorded in the Plan (`tests/shared/test_config_utils.py:92`, `:99`, `:105`, `:116`, `:121`, `:127`, `:141`, `:148`, `:155`, `:161`) plus the remaining `non-finite value: inf`, `non-finite value: -inf` and `got float: 1.5` matches the row evidence lists as a sample; all of them must be rewritten, not only the cited ones.
- `:36` (`"must be str, got int"`) is already type-only and stays unchanged.
- The message contract being pinned is `'{key}' must be {type_label}, got <category>`; the category texts are `bool`, the received type name, `non-finite value` and `negative value`.

## Design decisions

- Rewrite each `pytest.raises(..., match=...)` pattern in place, keeping the same test names and the same number of assertions, so the suite's shape does not change and a reviewer can see one assertion per contract (`REQ-010`: the tests must still assert the same contract).
- Assert the full new message shape, not merely the absence of the value: a pattern that only drops the value would pass even if the key or the category disappeared.

## Alternatives considered

- Delete the value-bearing assertions and rely on the new `scripts/shared/config_field_types.py`-style tests: rejected by the Plan's `Out-of-Scope`, which forbids weakening the existing config validation tests.

## Implementation
### Target file
`tests/shared/test_config_utils.py`

### Procedure

- Rewrite the `get_typed` cases at `tests/shared/test_config_utils.py:92`, `:99`, `:141`, `:148` so each pattern ends at the category (`got bool`, `got str`) with no trailing value.
- Rewrite the `get_non_negative_number` cases at `:105`, `:116`, `:121`, `:127`, `:155`, `:161` to the value-free categories, and rewrite the two remaining `non-finite value: inf` / `non-finite value: -inf` matches plus the `got float: 1.5` match the Plan records as a sample.
- Keep every assertion count and test name identical; change only the `match=` patterns.
- Add one assertion (new) per helper family that a configured value does not appear in the raised message, asserted by checking `str(excinfo.value)` does not contain the supplied literal.

### Method

- Use raw-string patterns as the file already does, and keep `match=` on the category rather than the whole sentence where the existing case was already partial.
- For the new non-echo cases use `excinfo = pytest.raises(...)` form with `assert "-1" not in str(excinfo.value)` style checks, one per helper family rather than one per case.

### Details

- The positive-path assertions (for example `get_non_negative_number({"k": 0}, "k", int, "an integer") == 0`) stay unchanged.
- `test_returns_default_on_missing_key` (`:130-131`) and the `get_str` cases (`:36-44`) are untouched.

## Compatibility considerations

- Test-only change, but it must land in the same commit as row `05`: the assertions pin the new text, so a partial landing breaks the suite.
- `tests/shared/test_config_field_types.py`, `tests/shared/test_mcp_config.py` and `tests/agent/test_config_builders.py` already assert type-only text and must stay green unchanged.

## Security considerations

- The new non-echo assertions are the regression guard for AC-05: if a value echo is reintroduced anywhere in this module the suite fails.

## Rollback considerations

- Revert together with row `05`; reverting the test row alone leaves assertions pinning the old value-bearing text and failing.

## Validation plan

- `uv run pytest tests/shared/test_config_utils.py -v` after row `05` lands.
- `uv run pytest tests/shared/test_config_field_types.py tests/shared/test_mcp_config.py tests/agent/test_config_builders.py` to confirm the type-only pins are untouched.
- `uv run ruff format && uv run ruff check` on the test module.

## Completion criteria

- No assertion in this module expects a configured value in a raised message, and every rewritten case still asserts the key name and the category (`AC-05`, `AC-11`).
- Assertion count and test names are identical to before, plus the non-echo cases.

## Out of Scope

- Changing `scripts/shared/config_utils.py` itself (row `05`).
- Adding new helper-level validation rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the value-bearing assertions described in Implementation > Procedure | Completed | 20261211-030521 | 20261211-030532 |  |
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
- **Requirement ID**: `REQ-012` (updated tests), `REQ-010` (assertions rewritten, not weakened)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `tests/shared/test_config_utils.py`
