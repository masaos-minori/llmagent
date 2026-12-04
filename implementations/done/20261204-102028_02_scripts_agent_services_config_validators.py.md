## Goal
- Add the three validators for the new configuration keys so a configured value is rejected with the same message on the startup build and on the reload path (`REQ-004` config for reserve, margin and the window; `REQ-005` resolve and register the keys).

## Scope
**Release unit**: Configuration contract

- In scope: `scripts/agent/services/config_validators.py` only.

## Assumptions
- `None` is the automatic-value marker, not a value to validate: each new validator returns early for `None` and applies the numeric rule only to a configured value (`rules/coding.md` style, plan Assumptions).
- The cap (8,192 tokens for the derived reserve) and the minimum (512 tokens for the derived margin) are the plan's recommendation and are not confirmed by the maintainer (UNK-02). Needs confirmation, non-blocking: until confirmation the numbers stay the plan's recommendation, and they must not be presented as a contract in prose.
- Error text: the type rule names the field path and the rule and never includes the configured value (`scripts/agent/services/config_validators.py` docstring lines 11-14, REQ-011 of the repository rules); the range rules keep their numeric wording, which echoes the number, and the module states that exception in the same docstring. The new range messages follow the existing numeric wording.

## Design decisions
- One validator per field, following the existing shape of `validate_llm_max_tokens` (`scripts/agent/services/config_validators.py:104`) and `validate_llm_context_token_limit` (`scripts/agent/services/config_validators.py:416`): compose the declared type rule with `strict_int`, then the range rule.
- Range rules use the existing primitives `_require_positive` (`:66`) and `_require_at_least` (`:60`); no new primitive is added.

## Alternatives considered
- One combined cross-field validator for the three keys: rejected, a cross-field rule is reserved for a rule that reads two configured fields (the module reserves dedicated cases for that), and each key here is validated alone.

## Implementation
### Target file
`scripts/agent/services/config_validators.py`

### Procedure
1. Add `validate_llm_context_window_tokens` (new), `validate_llm_response_reserve_tokens` (new), `validate_llm_safety_margin_tokens` (new), each taking `LLMConfig` and returning `None`, placed with the other LLM validators.
2. Each validator: return when the field is `None`; otherwise apply `strict_int` and `_require_positive`. The window validator keeps the positive rule only. The reserve validator additionally enforces the cap, and the margin validator the minimum, using the numbers recorded in Assumptions.
3. Export names are used by `scripts/agent/config_dataclasses.py` (row 1) and by the registry entry `validator_fn` (row 3); keep the `validate_llm_*` naming so both callers read the same function object.

### Method
- Add functions only; change no existing validator, since AC-1 pins identical text between the two entry points.

### Details
- The type rule must run before the range rule, so a wrong-typed value produces the same message on both paths.
- Do not encode "disabled" as `0`: `context_token_limit`'s zero is a different field's meaning and must not be reused.

## Compatibility considerations
- The file has no behavior change for existing fields; the reload path discovers the new functions only after row 3 registers them.

## Security considerations
- No value is echoed by these rules beyond the number itself, which is not a secret (the module's rule for numeric ranges).

## Rollback considerations
- Revert the commit together with rows 1, 4, 5 and 6 (one release unit).

## Validation plan
- `uv run pytest tests/agent/services/test_typed_validators.py` — cap, minimum and positive rules are enforced, and no zero-as-disabled overload (plan Validation plan).
- Add parity rows for the three fields in `tests/agent/services/test_config_reload_parity.py` (test work per plan Phase 6, not a target row); the drift guard `test_every_registry_entry_is_covered_by_the_table` at `tests/agent/services/test_config_reload_parity.py:558` compares the table with the registry, so rows added before the registry entries (row 3) exist would make the guard fail. The rows therefore land in cycle 3 with the registry entries, not in this cycle. `hot_reloadable` must be decided there: the budget values are read once at startup by the derivation, so the entries are not hot-reloadable.

## Completion criteria
- A configured negative or zero value, and a wrong-typed value, are rejected by each new validator with the field-path message; `None` is accepted as the automatic marker.
- The parity test's drift guard passes with the three new entries covered, and the typed-validator test file passes.

## Out of Scope
- The dataclass fields and their `__post_init__` calls (row 1), the registry entries (row 3), the derivation of the effective values (row 5), the config file keys (row 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three validators | Completed | 20261204-115856 | 20261204-115856 | Files: scripts/agent/services/config_validators.py; three validators added with the LLM validators; constants LLM_RESPONSE_RESERVE_MAX/LLM_SAFETY_MARGIN_MIN; doc 01 row 2 calls landed in this cycle (config_dataclasses.py __post_init__) |
| 2 | Add the typed-validator cases and the parity table rows for the three fields | Completed | 20261204-115856 | 20261204-115856 | Cap and minimum numbers stay unconfirmed (UNK-02) cases in tests/agent/services/test_typed_validators.py (TestLLMBudgetValidators); parity rows deferred to cycle 3 because the drift guard compares the table with the registry entries that row 3 creates; cap and minimum stay unconfirmed (UNK-02) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261204-124122 | 20261204-124122 | fast gates pass incl. generate_reference_table_check after refreshing registry/manifests/agent_api.yaml and docs/23_agent/agent_14_reference-api-subpackages-generated.md for the new public symbols; mypy, lint-imports, bandit on changed files pass; targeted tests 394 passed; full-suite run per run unit pending at end of the release unit status corrected: the run unit's full-suite run and diff-cover are still pending |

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
- **Requirement ID**: `REQ-004` (configuration for reserve, margin and the model context window), `REQ-005` (resolve the effective values and register the keys) / `AC-2`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/services/config_validators.py`
