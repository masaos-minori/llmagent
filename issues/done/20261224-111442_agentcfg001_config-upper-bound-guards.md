# Every numeric config guard in the agent service layer enforces only a lower bound

## Priority
Medium

## Summary
Decide which agent configuration values need an upper bound, and add the guards the decision names.

## Background
`scripts/agent/services/config_validators.py` owns the numeric bound guards for agent configuration.
It defines three guard helpers — `_require_non_negative` (line 60), `_require_at_least` (line 66),
`_require_positive` (line 72) — and no upper-bound helper: `rg -n 'def _require'
scripts/agent/services/config_validators.py` returns exactly those three. Their call sites number 36
lines in the module (`rg -c '_require_non_negative|_require_at_least|_require_positive'
scripts/agent/services/config_validators.py` → 36, counting the three definitions; an `ast` pass over
the same module counts 33 call sites over 31 distinct guarded names). Four values carry
an upper bound by other means (`llm_budget_warn_ratio` at line 90, `llm_temperature` against
`LLM_TEMPERATURE_MAX` at line 104, `llm_response_reserve_tokens` against `LLM_RESPONSE_RESERVE_MAX`
at line 165, `memory_max_content_chars` against `MEMORY_MAX_CONTENT_CHARS` at line 334; the first two
constants are module-local, defined at lines 52 and 56). Re-measured at HEAD `4ab8bb2a6`
(2026-12-24): the three helpers, the 36-line count, and the `ast` pass (33 call sites) all confirm;
the `ast` pass names 30 distinct constant guard names plus 3 dynamic call sites (two
`memory_episodic_retention_periods` dict entries at lines 357/364 and
`memory_episodic_retention_batch_size` via a variable path at line 391), and two Step 2 corrections
join the record: `diagnostics_retention_days` is not a `_require` call site at all (its validator at
line 427 is a type check only; `<= 0` disables purge), and a fifth bounded value exists —
`memory_episodic_retention_importance_threshold` with an inline `> 1.0` refusal at lines 392-393.
Guard name arguments use the TOML key, not the validator function name: the Problem's
`llm_context_char_limit`, `llm_http_timeout`, `llm_sse_reconnect_max`, and `tool_max_tool_turns` are
guarded as `context_char_limit`, `http_timeout`, `sse_reconnect_max`, and `max_tool_turns`.

## Problem
At HEAD `1ccb5881b`, 33 guard call sites accept any arbitrarily large value (re-verified at HEAD
`4ab8bb2a6`; names below use the guard name arguments, i.e. TOML keys). The named values include
`context_char_limit`, `llm_max_tokens`, `llm_retry_base_delay`, `sse_reconnect_max`,
`llm_context_window_tokens`, `llm_safety_margin_tokens`, `tool_dedup_max_repeats`,
`tool_cycle_detect_window`, `tool_error_max_consecutive`, `tool_error_retry_max`,
`progress_stagnation_window`, `memory_fts_limit`, `memory_embed_dim`, `memory_recency_days`,
`memory_max_inject_episodic`, `memory_embed_timeout_sec`, `memory_max_events_per_session`,
`context_token_limit`, `sse_heartbeat_timeout`, `sse_malformed_retry`, `memory_rrf_k`,
`memory_episodic_retention_max_rows_per_cycle`, `memory_episodic_retention_recurrence_step`,
`memory_episodic_retention_batch_size` and the retention-period dict entries (dynamic call sites),
`repository_context_max_files`, `repository_context_max_total_chars`, `http_timeout`,
`max_tool_turns`, and `tool_result_max_llm_chars`. `diagnostics_retention_days` — listed in the
original Problem — is not a numeric guard site (Background correction). A mistyped value — a
`memory_embed_dim` of 10_000_000, or an `llm_max_tokens` ten times the provider's window — passes
validation at startup and fails later at the provider, the vector store, or the process boundary.
The startup path already proves a wrong dimension is worth stopping for
(`scripts/agent/startup_validation.py:152` `_check_embedding_dimensions` compares the configured
dimension with the store constant), so the guard layer is the layer that admits the bad value.

## Reason for Change
Startup validation is the repository's chosen place to refuse an unusable configuration. Guards that
only bound the low end leave the high end to runtime failure.

## Implementation Intent
This is a decision issue before it is a code issue: the owner states which values have a real upper
limit and what the limit is derived from (a provider contract, a store constant, or an operational
ceiling). Only those values gain a guard. Add one upper-bound helper and use it, rather than
inventing 33 per-value ceilings. Where no defensible ceiling exists, record that the value is
deliberately unbounded so the next reviewer does not re-raise it.

## Target Files or Areas
- `scripts/agent/services/config_validators.py`
- `scripts/agent/services/config_field_registry.py` (the field registry the validators read)
- `scripts/agent/startup_validation.py` (the path that already refuses one unusable value)
- `tests/agent/services/test_config_reload.py` and the validator test home

## Required Changes
- Produce the list of guard call sites and, for each, the owner's decision: bounded, or
  deliberately unbounded with a reason.
- Add one upper-bound helper to `config_validators.py` and apply it to the bounded values.
- Add a refusal test per bounded value: the boundary value passes, one above it raises naming the key
  and the limit.
- Keep the existing lower-bound pins unchanged.

## Constraints
- No ceiling may be invented without a source; an upper bound is a claim about an external limit and
  must cite where the limit comes from.
- A new refusal is a behavior change for deployments: a configuration that starts today must stop
  failing validation, or the bound must be recorded as a Known Issue with the operator's migration
  note.
- `config/agent.toml`'s current values must pass any added guard; verify each before adding it.
- Keep the guard helper signatures consistent with the three existing ones so the validators stay
  readable.

## Acceptance Criteria
- Each of the 33 call sites is classified as bounded or deliberately unbounded, with the reason
  recorded.
- For every bounded value, a test proves the boundary passes and one step beyond raises a `ValueError`
  naming the key and the limit.
- `config/agent.toml` validates unchanged.
- `uv run pytest tests/agent/services -q` and the full filtered run pass; mypy and ruff are clean.

## Testing Expectations
- Unit: boundary and just-outside cases per guarded value, in the validator test home.
- Regression: the existing lower-bound pins.
- Full: `rules/toolchain.md` section 6 filtered run, plus the section 7 coverage sequence.

## Documentation Impact
Each newly bounded key gains a documented limit in the configuration reference the field registry
maps to (`docs/23_agent/agent_08_03_configuration-tools-memory.md` and the agent configuration
docs), including where the limit comes from and what an operator must change if their value is
refused.

## Out of Scope
- Changing any current `config/agent.toml` value.
- Bounds on non-numeric configuration.
- Reworking the startup validation pipeline.

## Dependencies
None.

## Unresolved Questions
- Which limits have a defensible source? Provider contracts for the `llm_*` token and timeout values,
  and the store dimension for `memory_embed_dim`, are candidates; the operational ceilings for the
  `tool_*` window values are owner judgments.
- Should a refused value be a startup failure or a recorded warning, per value class?

## AI Implementation Instruction
Do not add an upper bound without a named source for the number. Classify every guard call site
before writing any guard. Verify `config/agent.toml`'s values against each proposed bound first.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111442
- **Related target files**: `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/startup_validation.py`, `tests/agent/services/test_config_reload.py`
