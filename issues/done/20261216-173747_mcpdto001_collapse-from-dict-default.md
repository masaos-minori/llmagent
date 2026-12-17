# Collapse from_dict default duplication in RagPipelineConfig

## Priority
Medium

## Summary
`RagPipelineConfig.from_dict()` restates default values that the frozen dataclass fields already declare, so every MCP config key currently has two default declarations. Make the dataclass field defaults the single owner of the MCP DTO's defaults: `from_dict` should pass only present, type-checked values to the constructor and let absent keys fall through to the field defaults, with no change to any value or error behavior.

## Background
Filed as the follow-up recorded by `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` UNK-03: piprev007 made `_DEFAULTS_FOR_ALL` in `scripts/rag/config_resolution.py` the single owner of the rag-layer `rrf_k` default and explicitly kept the MCP-side default duplication out of scope, because collapsing one of thirteen keys would leave the module internally inconsistent. Measured at HEAD after piprev007 (Explicit in code): `from_dict` in `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` restates defaults in four idioms - twelve `get_typed(..., default=X)` pairs, four `get_strict_bool(d, key, X)` positional defaults, four `str(d.get(key, ""))` defaults, and `auth_token` via `get_str`. The `rrf_k` pair (`rrf_k: int = 60` field vs `from_dict` `default=60`) is the instance that made the duplication visible.

## Problem
Each MCP config value carries two independent default declarations. The two lists can drift apart silently - a value edited in one place only changes one layer - and `tools/check_contract_drift.py` compares key presence, not values, so such drift is not caught. The duplication also forces every future default change to touch two sites for the same key.

## Reason for Change
piprev007 established the single-owner default pattern for the rag layer and named the MCP-side duplication as its own follow-up. Leaving the two declarations in place keeps the module in exactly the inconsistent state piprev007 decided not to leave behind for the rag layer. Not time-critical: no current value is wrong and no behavior bug exists; the risk is future drift.

## Implementation Intent
Keep the module's responsibilities unchanged: the frozen DTO stays the single runtime configuration object, and `from_dict` stays the type-checking entry point that fails on present-but-wrongly-typed keys. The change is confined to ownership: presence and type validation decide what `from_dict` forwards to the constructor, and the constructor's own field defaults become the only place any default value is written. Preserve the shared helpers in `scripts/shared/config_utils.py` and the exact error messages for present keys; the `ConfigLoader`/`RagConfigValidator` startup path in `load()` stays untouched. Do not add a new helper layer beyond what collapsing the restatements needs.

## Target Files or Areas
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` (`RagPipelineConfig` fields and `from_dict`)
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`
- `scripts/shared/config_utils.py` (read-only boundary; helper signatures only if collapsing requires it - confirm before touching)

## Required Changes
- Before removing each restated default, measure that the `from_dict` default and the dataclass field default are equal for that key; record the twelve `get_typed` pairs, the four `get_strict_bool` defaults, and the four `str(d.get(key, ""))` defaults.
- Rewrite `from_dict` so absent keys are not forwarded with a restated default and resolve through the dataclass field defaults instead.
- Keep type-error behavior byte-identical for present keys: a present-but-wrongly-typed value must still fail with the same `get_typed` / `get_strict_bool` message shape.
- Keep `load()`, the frozen-DTO immutability, and the posture-fingerprint view unchanged.

## Constraints
- No value may change in this issue: every default stays numerically identical (`60` included; piprev007 UNK-04 keeps it).
- The "Single configuration object" posture of the rag-pipeline MCP server must be preserved (immutable DTO built once at startup).
- Forward overlap: `plans/20261215-110742_piprev009_sqlite-default-conflict.md` (open) targets the sqlite default values in this module and the rag-layer map; this issue is an ownership collapse and must not silently pre-empt or resolve piprev009's value decision.
- `tools/check_contract_drift.py` presence rules and `tools/_contract_manifests.py` stay untouched.

## Acceptance Criteria
1. `from_dict` contains no restated literal default values; a `rg -n "default=" scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` check shows each default value written exactly once in the module (the unrelated pydantic `Field(default=False)` request-model entry is not part of the DTO duplication).
2. For every key, an absent key resolves to the same value as before the change (verified per key, not sampled).
3. Present-but-wrongly-typed keys fail with unchanged messages (the existing type-rejection assertions stay green).
4. `uv run pytest tests/mcp_servers/rag_pipeline tests/integration/test_standard_config_integration.py -q` passes with no expectation changed other than what collapsing legitimately re-expresses.

## Testing Expectations
- The existing `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` assertions, including the five `rrf_k` assertions, stay green.
- Add (or keep, if already present) a per-key regression that an absent key equals the dataclass field default, parametrized over the key list.
- Keep the type-rejection tests byte-identical in asserted message text.
- `uv run ruff check .`, `uv run mypy scripts`, and `uv run python tools/check_contract_drift.py` clean.

## Documentation Impact
No documentation edit is required by default: `docs/21_rag/rag_05_01-configuration-reference.md` already states the precedence rule in terms of the `RagPipelineConfig` code defaults, which this change makes literally single-sourced. Confirm the page stays accurate after the change; edit only if a sentence becomes wrong.

## Out of Scope
- Any change to a default value, including `rrf_k = 60`.
- The rag-layer `_DEFAULTS_FOR_ALL` map, `scripts/rag/config_resolution.py`, and `scripts/shared/config_validator.py` bounds.
- piprev009's sqlite-default-conflict value decision.
- The pydantic request-model `debug` field default and the memory-side `memory_rrf_k` key.
- Adding validation to the DTO (`__post_init__` or similar) - validation stays in `RagConfigValidator`.

## Dependencies
- Depends on: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` (this issue is its UNK-03 follow-up).
- Coordinate with: `plans/20261215-110742_piprev009_sqlite-default-conflict.md` (open; same module, value decisions).

## Unresolved Questions
- The Plan's UNK-03 wording says "all thirteen `from_dict` defaults"; measured at current HEAD, `from_dict` carries twelve `get_typed` `default=` pairs plus four `get_strict_bool` positional defaults plus four `str(d.get(key, ""))` defaults (the `rg` count of 13 counted the unrelated `Field(default=False)` in the same file). Confirm at planning time whether the collapse covers all four idioms (recommended) or only the `get_typed` pairs. Needs confirmation.
- Whether `get_typed` / `get_strict_bool` in `scripts/shared/config_utils.py` keep their `default` parameter at all after the collapse, or are called only with keys known to be present. Needs confirmation; helper behavior for other callers must not change.

## AI Implementation Instruction
Ownership collapse only: measure pair equality before removing each restated default in `from_dict`, forward only present type-checked values to the constructor, and change no value, no error message, and no startup path. Run the rag-pipeline MCP suite and the standard-config integration test; if piprev009 has already landed, re-read the sqlite declarations by content before editing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261216-173747
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`, `scripts/shared/config_utils.py`
