## Goal
- Add the typed configuration fields for the model context window, the response reserve and the safety margin on `LLMConfig`, with explicit automatic-value semantics, so the budget model reads effective values instead of raw configured ones (`REQ-004` config for reserve, margin and window; `REQ-005` resolution at startup).

## Scope
**Release unit**: Configuration contract

- In scope: `scripts/agent/config_dataclasses.py` only.
- Out of scope for this document: the validator functions (row `scripts/agent/services/config_validators.py`), the derivation (row `scripts/agent/config_section_builders.py`), the config file keys (row `config/agent.toml`).

## Assumptions
- Field default `None` means "derive from the window"; `0` is not reused as a sentinel, because `context_token_limit = 0` already means "disabled" in `scripts/agent/history.py:360` (plan Assumptions).
- The three fields belong to the LLM section (UNK-03 decides the section at implementation; the plan's row states the LLM section, so this document follows it).
- No concrete default numbers are written here: the recommended reserve and margin percentages stay unconfirmed (UNK-02), so the dataclass holds no value, only the absence marker.
- The field names equal the config key names and the registry field names, because the registry field name is the config key string (`scripts/agent/services/config_validators.py` docstring). Proposed names: `llm_context_window_tokens` (new), `llm_response_reserve_tokens` (new), `llm_safety_margin_tokens` (new).

## Design decisions
- The dataclass keeps validation-only responsibility: the automatic values are resolved by the section builder (row 5), not by `__post_init__`, so no derivation is added here.
- Fields are added with `int | None = None` defaults and validated through the existing convention of aliasing validator functions as `_v_llm_*` and calling them from `__post_init__` (`scripts/agent/config_dataclasses.py:142-151`).

## Alternatives considered
- Overloading `context_token_limit = 0` as "derive from the window": rejected — its zero already means disabled in the history token check.
- Deriving the budget from `llm_max_tokens`: rejected — that value is the response-side limit, not the window.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`

### Procedure
1. On `LLMConfig` (`scripts/agent/config_dataclasses.py:117`) add three fields with `int | None = None` defaults, placed after `context_token_limit` so the existing context fields stay grouped: `llm_context_window_tokens` (new), `llm_response_reserve_tokens` (new), `llm_safety_margin_tokens` (new).
2. Add the three validator calls to `LLMConfig.__post_init__` (`scripts/agent/config_dataclasses.py:142`), one per field, following the `_v_llm_*` alias convention already used for the other LLM fields. The validator functions are row 2's target, so this step lands only after `scripts/agent/services/config_validators.py` defines them.
3. Keep the field order stable and add no derivation, no constant, and no default number in this file.

### Method
- Edit only `LLMConfig` and its `__post_init__`; do not touch the other sections' dataclasses.
- Use the `int | None` form, consistent with the optional fields already in `scripts/agent/services/models.py`.

### Details
- `None` is the automatic-value marker; a configured `0` must be rejected by the validator (positive rule), not treated as disabled.
- The three field names must match the strings used later in the registry row and in `config/agent.toml`; changing one name requires changing all three documents' names.

## Compatibility considerations
- Every existing construction site passes keyword arguments, so fields with defaults do not change existing calls; `build_llm_config()` must pass the new fields (row 5).
- The reload path reads the registry, not this dataclass directly, so no behavior changes before row 3 registers the keys.

## Security considerations
- N/A in this file: no value is echoed here. Validator messages must name the field path and never include the configured value, per `scripts/agent/services/config_validators.py`'s docstring (REQ-010).

## Rollback considerations
- Revert the commit together with rows 2, 4, 5 and 6, which are one release unit: reverting this file alone leaves the config keys read by nothing.

## Validation plan
- `uv run pytest tests/agent/test_config_dataclasses.py` — new fields validate and the automatic-value semantics resolve from the window (plan Validation plan).
- The plan's Tests section names the model-limit failure case here: window `None` or non-positive is rejected (REQ-003 / AC-1).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- `LLMConfig` has the three fields with `None` defaults and `__post_init__` calls one validator per field.
- A `None` window is distinguishable from a configured positive value in the constructed instance, and a configured `0` is rejected rather than accepted as disabled.
- The test file passes and no existing construction site is changed.

## Out of Scope
- The validator functions, the startup derivation, the config file keys, the concrete recommended percentages (UNK-02), and prose documentation (owned by amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three fields to `LLMConfig` | Completed | 20261204-115025 | 20261204-115025 | Files: scripts/agent/config_dataclasses.py, tests/agent/test_config_dataclasses.py; stale check clean; fields appended after context_token_limit |
| 2 | Add the three `__post_init__` validator calls | Completed | 20261204-115913 | 20261204-115913 | Needs row 2's validator functions first lands in cycle 2 - validator functions are row 2's target (cross-cycle dependency) completed in cycle 2: the three validator functions exist, so the __post_init__ calls were added after the existing calls |
| 3 | Add the dataclass cases in `tests/agent/test_config_dataclasses.py` (window `None`, non-positive, configured `0`) | Completed | 20261204-115025 | 20261204-115025 | default/None cases applied; rejection cases land in cycle 2 (row 2 dependency); testmon targeted run 1141 passed |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261204-115037 | 20261204-124133 | no documentation row matched this procedure's scope Row-description mismatch with the template: this row is the validation sequence, not documentation, so it is Completed, not N/A. Fast gates, mypy, lint-imports, bandit pass; end-of-unit full suite for the release unit Configuration contract: 17908 passed, 4 skipped, 0 new failures (compare_test_baseline exit 0); diff-cover 100% on 43 changed source lines (threshold 90). Documentation: no docs/00_index.md task-scope mapping; prose is amem009 scope. |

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
- **Related target files**: `scripts/agent/config_dataclasses.py`
