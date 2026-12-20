## Goal
- Make the frozen `RagPipelineConfig` dataclass field defaults the only place any MCP config default value is written, by removing every restated default from `RagPipelineConfig.from_dict`, with no change to any resolved value or error message.

## Priority
Medium

## Scope
- **In-Scope**: rewrite `from_dict` so that no literal default is restated (23 restatements: 12 `get_typed`, 4 `get_strict_bool`, 6 `str(d.get(key, ""))`, 1 `get_str`); add a per-key regression that an absent key equals the field default.
- **Out-of-Scope**: any default value change (`rrf_k = 60` included); `scripts/rag/config_resolution.py`, `scripts/shared/config_validator.py`, `scripts/shared/config_utils.py` (helpers stay untouched); the pydantic `RagRunRequest.debug` default; `memory_rrf_k`; DTO `__post_init__` validation; `load()`; `non_secret_view()`; routing the `sqlite_*` literals to the `scripts/db/config.py` constants (a value-ownership decision, not an ownership collapse inside this module).
- **Dependencies**: the sibling plan piprev007 (single-source rrf_k) is archived and is the origin of this follow-up; the sibling plan piprev009 (sqlite default conflict) has already landed (archived), so the Issue's "open" overlap no longer exists. N/A: no open dependency.

## Background
`from_dict` in `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` restates each field default, so every MCP config key has two default declarations that can drift silently; `tools/check_contract_drift.py` compares key presence only. piprev007 single-sourced the rag-layer `rrf_k` and recorded this MCP-side collapse as its follow-up.

## Problem
Two independent default declarations per key (field and `from_dict`). Measured at HEAD `2d5155bf7`: 12 `get_typed(..., default=X)`, 4 `get_strict_bool(d, key, X)`, 6 `str(d.get(key, ""))` (the Issue says 4; `llm_url`, `embed_url`, `rag_db_path`, `sqlite_vec_so`, `mqe_prompt_template`, `rerank_prompt_template`), and `get_str(d, "auth_token")`. All 23 equal their field default today, so no value is wrong; the risk is future drift.

## Reason for Change
Leaving the duplication keeps this module in the state piprev007 chose not to leave in the rag layer. Not time-critical.

## Implementation Intent
Keep the frozen DTO as the single runtime config object and `from_dict` as the type-checking entry point. The field defaults become the only written defaults; `from_dict` reads a missing key's default from the class itself (`getattr(cls, key)` returns the dataclass field default) and keeps calling the existing helpers, so helper signatures, error messages and None/coercion semantics stay byte-identical. The 6 `str(d.get(key, ""))` keys keep `str()` coercion of a present value (including a present `None` -> `"None"`) and only their fallback moves to the field default. `use_search` is not read by `from_dict` and stays a field-only default.

## Requirements
- `REQ-001`: `from_dict` contains no literal default value; every fallback is read from the dataclass field default.
- `REQ-002`: For every key, an absent key resolves to the same value as before the change, verified per key.
- `REQ-003`: Present-but-wrongly-typed values fail with unchanged messages; present `None` behaves as before per idiom (`get_typed` -> default, `get_strict_bool` -> error, `str()` keys -> `"None"`, `get_str` -> default).
- `REQ-004`: `scripts/shared/config_utils.py`, `load()`, immutability and `non_secret_view()` stay unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Add a per-key absent-key regression and a present-`None` behavior pin | Existing tests cover `from_dict({})` only as a whole-object equality and four spot values (modify) | `REQ-002`, `REQ-003` / AC-2, AC-3, AC-4 | `test_defaults_when_dict_empty`, `test_missing_keys_return_defaults`, `test_a_non_boolean_switch_is_rejected_with_the_key` in this file (checked in Step 2) | itself | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Rewrite `RagPipelineConfig.from_dict` so every fallback is read from the field default | Remove the 23 restated defaults (modify) | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` / AC-1, AC-2, AC-3 | `from_dict` body lines 62-105 restate defaults; fields at lines 44-69 declare them; `get_typed` returns default on absent or None (`scripts/shared/config_utils.py` lines 56-80) (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/config_utils.py` | `get_typed`, `get_strict_bool`, `get_str` semantics that must stay identical | `REQ-003`, `REQ-004` |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Precedence rule (line 70) stated in terms of `RagPipelineConfig` code defaults; must stay accurate | `REQ-001` |
| `tools/_contract_manifests.py` | Contract entry for the DTO (line 103); stays untouched | `REQ-004` |
| `scripts/db/config.py` | `DEFAULT_SQLITE_TIMEOUT` / `DEFAULT_SQLITE_BUSY_TIMEOUT_MS` (lines 40-41) equal the DTO's 30 / 30000; not adopted here | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg -n "default=|, True\)|, False\)" scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` shows no restated default inside `from_dict`; only the pydantic `Field(default=False)` remains.
- AC-2 (`REQ-002`): a parametrized test over all 23 `from_dict` keys asserts the absent-key value equals the field default.
- AC-3 (`REQ-003`): the existing type-rejection tests pass unchanged; a new pin covers present `None` per idiom.
- AC-4 (`REQ-004`): `uv run pytest tests/mcp_servers/rag_pipeline tests/integration/test_standard_config_integration.py -q` passes; `uv run ruff check .`, `uv run mypy scripts` and `uv run python tools/check_contract_drift.py` are clean.

## Tests
- `REQ-002`: parametrize over the key list; assert `getattr(RagPipelineConfig.from_dict({}), key) == <value recorded before the change>` using a literal table captured from the pre-change code, so the test detects a field-default edit as well.
- `REQ-003`: pin present `None` for one key per idiom (`sqlite_timeout` -> default, `use_mqe` -> `ValueError`, `llm_url` -> `"None"`, `auth_token` -> `""`); keep existing rejection tests byte-identical.

## Documentation Impact
N/A: `docs/21_rag/rag_05_01-configuration-reference.md` line 70 already describes `RagPipelineConfig` code defaults; confirm it stays accurate (`REQ-001`) and edit only if a sentence becomes wrong.

## Assumptions
- `getattr(cls, key)` on a frozen dataclass class returns the field default for every field here (no `default_factory` fields); verified by reading the field list.
- A present `None` for the 6 `str()` keys is not a supported input (TOML has no null); its current `"None"` result is preserved only because the Issue requires no behavior change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Issue asks whether the collapse covers all four idioms; resolved: all of them, and the actual count is 23 not 20 | None; measured in Step 2 | Decided in Design | False |
| UNK-02 | Issue asks whether `get_typed`/`get_strict_bool` keep `default`; resolved: they keep it, called with the field default, helpers untouched | None; `get_strict_bool` requires `default` positionally and has other callers | Decided in Design | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Modify | Low: `from_dict` is called by `load()` and tests only | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A (2 files, no interface or schema change). Chosen shape: inside `from_dict`, replace each literal with `getattr(cls, "<field>")` (or a small loop over a key table when it stays shorter), keeping the same helper call per key. Rejected: forwarding only present keys with `get_typed` called without a default, because `get_strict_bool` needs a positional default, `get_typed` returns `None` for a present `None` (needs an extra guard per key), and the shape would add a new helper layer.
- Consumer scan: no symbol is renamed or removed and no constant changes; `from_dict` callers are `load()` and tests. Predictable fallout: no new tool, no inventory, no doc list change.
- Validation baseline: `radon` C=A for the module, `vulture` and `bandit` report 0 findings (checked in Step 5). diff-cover is raised to the `rules/toolchain.md` section 7 threshold by running the gates.

## Implementation steps
1. **Phase 1: Pin current behavior**
   - [ ] Add the parametrized absent-key table (literal pre-change values) and the present-`None` pins; run them green against the unchanged code (`REQ-002`, `REQ-003`; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`)
2. **Phase 2: Collapse the defaults**
   - [ ] Rewrite `from_dict` to read fallbacks from the field defaults; keep helper calls and messages (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`)
3. **Phase 3: Verification and hand-off**
   - [ ] Run `uv run python tools/run_validation_gates.py`, the rag-pipeline and standard-config tests, and `rg` for AC-1; confirm the doc line stays accurate (`REQ-001`..`REQ-004`). No `config/` file changes; deploying `scripts/` is the user's later decision via `skills/deploy/SKILL.md` after commit and push.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Unit + integration | `uv run pytest tests/mcp_servers/rag_pipeline tests/integration/test_standard_config_integration.py -q` | All pass, no expectation changed |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Static | `uv run ruff check .`, `uv run mypy scripts`, `uv run python tools/check_contract_drift.py` | Clean |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Unit | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py -q` | New parametrized cases pass before and after Phase 2 |

## Risks
- **Risk**: `getattr(cls, key)` hides a typo in a key name until runtime → **Mitigation**: the per-key test over all 23 keys fails on any wrong name.
- **Risk**: a present `None` changes behavior for one idiom → **Mitigation**: helper calls are kept per key and the present-`None` pin covers one key per idiom.
- **Risk**: the sqlite literals 30 / 30000 stay duplicated against `scripts/db/config.py` constants → **Mitigation**: out of scope; recorded as a possible separate Issue, not solved here.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pin current behavior with per-key tests | Completed | — | 20261217-142846 |  |
| 2 | Collapse the from_dict defaults | Completed | — | 20261217-142846 |  |
| 3 | Verification and hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-141814_02_scripts_mcp_servers_rag_pipeline_rag_pipeline_models.py.md | 1, 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261216-173747_mcpdto001_collapse-from-dict-default.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-140913
- **Evidence revision**: 2d5155bf79aed959963f6eb4ef50380de1c1fc2b
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Required Changes 1; Acceptance Criteria 2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | 1 | AC-2, AC-3, AC-4 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Explicit in issue |
| REQ-003 | Issue Required Changes 3; None semantics of `get_typed` verified in `scripts/shared/config_utils.py` | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | 1 | AC-2, AC-3, AC-4 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes 1-2; Acceptance Criteria 1 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 2 | AC-1, AC-2, AC-3 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Explicit in issue |
| REQ-002 | Issue Required Changes 1; Acceptance Criteria 2 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 2 | AC-1, AC-2, AC-3 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Explicit in issue |
| REQ-003 | Issue Required Changes 3; None semantics of `get_typed` verified in `scripts/shared/config_utils.py` | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 2 | AC-1, AC-2, AC-3 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes 4; Constraints | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 2 | AC-1, AC-2, AC-3 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-141814 -->
