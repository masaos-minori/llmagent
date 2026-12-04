## Goal
- Resolve the effective model context window, response reserve and safety margin at startup, so the budget model receives effective values rather than raw configured ones (`REQ-005` resolve the effective values at startup or model selection).

## Scope
**Release unit**: Configuration contract

- In scope: `scripts/agent/config_section_builders.py` only.

## Assumptions
- Presence is the automatic marker: an absent key yields `None` in the dataclass field, so the builder must read the key without a numeric default (`_get_or_default` supplies a default and cannot express "absent").
- The derivation is the plan's recommendation, pending maintainer confirmation (UNK-02): reserve = 20% of the window capped at 8,192 tokens; margin = 5% of the window with a 512-token minimum. Needs confirmation, non-blocking — the numbers stay the plan's recommendation until the maintainer confirms, and no concrete default is written in prose.
- When the window itself is unset, no effective value can be derived, and the budget decision fails closed at the enforcement point (row 10); the builder must not invent a window.

## Design decisions
- Derivation lives in the builder, not in the dataclass and not in the validators, so `__post_init__` keeps validating what was configured and the builder owns the effective value (plan Design — configuration ownership).
- The builder keeps the existing helper style: `_get_or_default` for configured keys, and a presence check for the three new keys.

## Alternatives considered
- Deriving inside the validator: rejected — a validator must not change the value it validates, and the reload path compares the two entry points' results.
- Reusing `llm_max_tokens` as the window: rejected — it is the response-side limit (`config/agent.toml:108`).

## Implementation
### Target file
`scripts/agent/config_section_builders.py`

### Procedure
1. In `_build_llm_config`, read the three keys as optional integers (`None` when absent) instead of `_get_or_default(..., 0)` or a numeric default.
2. When the window is configured, derive the effective reserve and margin from it when those keys are absent: `min(20% of window, 8192)` for the reserve, `max(5% of window, 512)` for the margin. When a key is configured, keep the configured value.
3. Pass the three values to `LLMConfig` as keyword arguments, so the dataclass receives effective values and the validators from row 2 see positive numbers.

### Method
- Change only `_build_llm_config`; do not add a new module or a new helper beyond one small local helper for the optional read, because the module already owns the key-reading half of config construction.
- Verified against source: the existing `_get_int(cfg, key)` already returns `None` for an absent key, so no extra "optional read" helper is needed; the single helper that was added is `_derive_budget_values`, which does the presence read and the derivation together. `test_typed_validators.py` pins that contract (`test_missing_key_without_required_returns_none`).

### Details
- Keep line length under 88 characters (`rules/coding.md`).
- The derived numbers must satisfy the validators from row 2 (positive, cap, minimum), so a window smaller than the minimum-derived margin must be rejected rather than clamped silently. Implemented as an explicit rejection in `_derive_budget_values` raising `ConfigReloadValidationError`, the exception the module uses for a rejected value, because `max(5% of window, 512)` clamps upward and a clamp is not caught by the row 2 validator when the window itself is below 512.
- The cap and the minimum are read from `agent.services.config_validators` (`LLM_RESPONSE_RESERVE_MAX`, `LLM_SAFETY_MARGIN_MIN`) rather than re-declared here, so the derivation and the value rules use the same numbers. The two ratios are local constants in this module.

## Compatibility considerations
- `agent.config_builders` delegates to this module, so no caller signature changes; existing keys keep their behavior.
- The effective snapshot test (row 4) reads the real `config/agent.toml`, so the derived values must be deterministic for the recorded inventory to hold.

## Security considerations
- N/A: numbers only; no path, token or content appears in this module's output.

## Rollback considerations
- Revert the commit together with rows 1, 2, 3, 4 and 6 (one release unit).

## Validation plan
- `uv run pytest tests/agent/test_config_builders.py` — the derived values resolve from the window, and an absent key stays `None` (plan Validation plan).
- The recorded-inventory run for row 4 must still pass.
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- With the keys absent, the constructed `LLMConfig` carries the derived effective values; with the keys present, it carries the configured values; the window is never invented.
- The builder tests and the recorded-inventory test pass.

## Out of Scope
- The dataclass fields (row 1), the validators (row 2), the registry entries (row 3), the recorded constants (row 4), `config/agent.toml` (row 6), the enforcement point (row 10), prose documentation of the percentages (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the three keys as optional and derive the effective values in `_build_llm_config` | Completed | 20261204-121342 | 20261204-121342 | Percentages unconfirmed (UNK-02) Files: scripts/agent/config_section_builders.py; _derive_budget_values + two ratio constants; cap and minimum imported from agent.services.config_validators; module docstring helper list updated |
| 2 | Add the builder cases in `tests/agent/test_config_builders.py` (absent key, configured value, window too small for the minimum) | Completed | 20261204-121342 | 20261204-121342 | cases added to tests/agent/test_config_builders.py (absent key, derived from window, cap, configured value kept, window below the minimum rejected); the reject case raises ConfigReloadValidationError |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261204-124122 | 20261204-124122 | fast gates pass; mypy, lint-imports, bandit pass; targeted run tests/agent/test_config_builders.py + tests/agent/services/test_config_reload_parity.py = 335 passed; --full not run per batch mode (one full-suite run per release unit); end-of-unit run pending |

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
- **Requirement ID**: `REQ-005` (resolve the effective values at startup or model selection and register the keys) / `AC-2`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/config_section_builders.py`
