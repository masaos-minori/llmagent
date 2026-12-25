## Goal
- Classify all 33 numeric guard call sites in `scripts/agent/services/config_validators.py` as
  bounded, already bounded by another mechanism, or deliberately unbounded with a recorded reason,
  and add the one upper-bound guard the decision names (`llm_max_tokens` against
  `llm_context_window_tokens`) with a refusal test at its boundary.

## Priority
Medium

## Scope
- **In-Scope**: one new helper in `scripts/agent/services/config_validators.py`; one cap applied in
  `validate_llm_max_tokens`; boundary tests in `tests/agent/services/test_typed_validators.py`; a
  ceiling-decision record in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`; a
  regenerated auto block in `docs/23_agent/agent_14_reference-api-subpackages-generated.md`.
- **Out-of-Scope**: any change to `config/agent.toml`; bounds on non-numeric configuration;
  reworking the startup validation pipeline; inventing numeric ceilings for the deliberately
  unbounded families.
- **Dependencies**: N/A: none

## Background
`scripts/agent/services/config_validators.py` owns the numeric bound guards for agent configuration.
It defines three guard helpers — `_require_non_negative` (line 60), `_require_at_least` (line 66),
`_require_positive` (line 72) — and no upper-bound helper; four bounded values already exist by
other means (`llm_budget_warn_ratio` inline at line 86, `llm_temperature` against module-local
`LLM_TEMPERATURE_MAX = 2.0` at lines 52 and 104, `llm_response_reserve_tokens` against
`LLM_RESPONSE_RESERVE_MAX = 8192` at lines 56 and 165, `memory_max_content_chars` against the shared
constant `MEMORY_MAX_CONTENT_CHARS` imported at line 39; the caps' numbers come from the plan
amem007 recommendation, still marked "pending maintainer confirmation" at lines 54-55). Re-measured
at HEAD `449e93e0e` (2026-12-24): the three helpers, the 36-line `rg -c` count, and the `ast` pass
(33 call sites) all confirm; the `ast` pass names 30 distinct constant guard names plus 3 dynamic
call sites (`memory_episodic_retention_periods` dict entries at lines 357 and 364, and
`memory_episodic_retention_batch_size` via a variable field path at line 391), and two Step 2
corrections join the record: `diagnostics_retention_days` is not a `_require` call site at all (its
validator at line 427 is a type check only; `<= 0` disables purge), and a fifth bounded value exists
— `memory_episodic_retention_importance_threshold` with an inline `> 1.0` refusal at lines 392-393.
Guard name arguments use the TOML key, not the validator function name: the Problem's
`llm_context_char_limit`, `llm_http_timeout`, `llm_sse_reconnect_max`, and `tool_max_tool_turns`
are guarded as `context_char_limit`, `http_timeout`, `sse_reconnect_max`, and `max_tool_turns`.
`memory_embed_dim` already has a high-end refusal outside the guard layer:
`scripts/agent/startup_validation.py:152` `_check_embedding_dimensions` records a FATAL when the
configured value differs from the store constant `QWEN3_EMBEDDING_DIMS = 1024`
(`scripts/shared/vector_validation.py:28`).

Verification update (plan-to-implementation-procedure Step 3a, 20261225): at HEAD `f35b38f89` the deployment window is `llm_context_window_tokens = 32768` (not 16000) with `llm_max_tokens = 4096` (`config/agent.toml:125,133`), so the cap still accepts the shipped values with more margin. The 33 call sites were recounted (36 `_require_*(` matches minus the 3 helper definitions). ctxasm001 and cmdrm001 are still unimplemented, so the overlap judgment in Design item 7 stands. No other claim changed.

## Problem
At HEAD `1ccb5881b`, 33 guard call sites accept any arbitrarily large value (re-verified at HEAD
`449e93e0e`). A mistyped value — a `memory_embed_dim` of 10_000_000, or an `llm_max_tokens` ten
times the provider's window — passes validation at startup and fails later at the provider, the
vector store, or the process boundary. The startup path already proves a wrong dimension is worth
stopping for (`scripts/agent/startup_validation.py:152`), so the guard layer is the layer that
admits the bad value. The Design section classifies all 33 sites; exactly one gains a new guard.

## Reason for Change
Startup validation is the repository's chosen place to refuse an unusable configuration. Guards that
only bound the low end leave the high end to runtime failure — but an upper bound is a claim about
an external limit, so only values with a citable source gain one.

## Implementation Intent
State the owner decision for every guard site (bounded / already bounded elsewhere / deliberately
unbounded with a reason, Design table). Add one upper-bound helper mirroring the three existing
helpers and apply it to the single value with a citable derived contract: `llm_max_tokens` cannot
exceed the window the deployment records in `llm_context_window_tokens`. Record the deliberate
unbounded decisions in the configuration reference so the next reviewer does not re-raise them.

## Requirements
- `REQ-001`: Add `_require_at_most(name: str, value: float, maximum: float) -> None` to
  `scripts/agent/services/config_validators.py` adjacent to the three existing helpers (after
  `_require_positive`, line 72-77), raising `ValueError(f"{name} must be <= {maximum}, got {value}")`
  when `value > maximum` — signature and message shape consistent with `_require_at_least` (`:66-70`).
- `REQ-002`: Apply the helper in `validate_llm_max_tokens` (`:110-114`): when
  `cfg.llm_context_window_tokens` is a plain `int` (`isinstance(..., int) and not isinstance(...,
  bool)`), cap the guarded `llm_max_tokens` at it; skip the cap when the window is `None` (the
  automatic-value marker, `:140-152`). Update the docstring to "Validate that llm_max_tokens is at
  least 1 and, when `llm_context_window_tokens` is a configured int, at most that window."
- `REQ-003`: Refusal tests in `tests/agent/services/test_typed_validators.py`: the boundary value
  (`llm_max_tokens == llm_context_window_tokens`) passes; one step beyond
  (`window + 1`) raises `ValueError` matching `"llm_max_tokens must be <= 4096, got 4097"`; a `None`
  window skips the cap; a malformed window value is refused by
  `validate_llm_context_window_tokens`, not by the cap comparison.
- `REQ-004`: Record the decision in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`:
  a ceiling note for `llm_max_tokens` (limit source and operator migration note) and a short
  "numeric guard ceilings" subsection recording the already-bounded values and each deliberately
  unbounded family with its reason. Regenerate the auto-generated block of
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md` with
  `uv run python tools/generate_reference_table.py agent-subpackages-class-function-reference` so
  the changed `validate_llm_max_tokens` docstring line (`:96`) stays consistent.
- `REQ-005`: No change to `config/agent.toml`, `scripts/agent/services/config_field_registry.py`,
  `scripts/agent/startup_validation.py`, or any other validator; existing lower-bound pins unchanged.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
**Implementation route**: procedure

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/config_validators.py` | Add `_require_at_most` after `_require_positive`; extend `validate_llm_max_tokens` with the window cap and updated docstring. | No upper-bound helper exists; `llm_max_tokens` is the one guard site with a citable derived contract | REQ-001, REQ-002; AC-2, AC-4 | `scripts/agent/services/config_validators.py:60-77,110-114,140-152`; `config/agent.toml:119-123` (the window is the deployment contract) | `tests/agent/services/test_typed_validators.py` new `TestLLMMaxTokensCap` | Pending |
| `tests/agent/services/test_typed_validators.py` | Add a `TestLLMMaxTokensCap` class after `TestLLMBudgetValidators` (line 410) with four defs (boundary pass, one-beyond raise, `None`-window skip, malformed-window ownership). | The cap is a new refusal and needs its boundary pins in the validator test home | REQ-003; AC-2 | `tests/agent/services/test_typed_validators.py:410-470` (`LLMConfig(**values)` + direct `validate_*` idiom, e.g. `:440`, `:461`) | new `test_max_tokens_at_the_window_passes`, `test_max_tokens_above_the_window_raises_with_limit`, `test_unset_window_skips_the_cap`, `test_malformed_window_is_refused_by_its_own_rule` | Pending |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Add the `llm_max_tokens` ceiling note (source, operator migration note) and a "numeric guard ceilings" decision record after the "LLM and context" table. | Required Changes: a bounded key gains a documented limit; deliberately unbounded values must be recorded | REQ-004; AC-1, AC-3 | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:173-193` (LLM and context key table) | `tools/run_validation_gates.py` docs checks | Pending |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Regenerate the AUTO-GENERATED block (lines 36-304) via `tools/generate_reference_table.py`; the `validate_llm_max_tokens` summary line (`:96`) updates. | The validator docstring changes; the generated table must not drift | REQ-004; AC-4 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md:36,96,304` (block markers) | `tools/run_validation_gates.py` docs consistency | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/config_field_registry.py` | Read-only: confirms `llm_max_tokens` stays mapped to the same validator and rule (`:159`), so no registry change is needed. | REQ-005 |
| `config/agent.toml` | Read-only: the deployment values the cap must not refuse (`llm_max_tokens = 4096`, `llm_context_window_tokens = 32768`, `:125,133`) and the contract comment at `:119-123`. | REQ-002; AC-3 |
| `scripts/agent/startup_validation.py` | Read-only: `_check_embedding_dimensions` (`:152-173`) is the existing high-end refusal for `memory_embed_dim`. | Design row `memory_embed_dim` |
| `scripts/shared/vector_validation.py` | Read-only: `QWEN3_EMBEDDING_DIMS = 1024` (`:28`) is the store constant the startup FATAL compares against. | Design row `memory_embed_dim` |
| `scripts/shared/memory_defaults.py` | Read-only: the shared-constant bound pattern (`MEMORY_MAX_CONTENT_CHARS`) already used by `memory_max_content_chars`. | Design already-bounded rows |
| `tests/agent/services/test_config_reload_classification.py` | Read-only: confirms a new `ValueError` from a validator classifies as a rejected reload (the refusal semantics for a hot-reloaded oversized `llm_max_tokens`). | Design item 5 |

## Acceptance Criteria
- `AC-1` (`REQ-004`): every one of the 33 guard call sites appears in a classification table (Design
  section here; recorded families in `docs/23_agent/agent_08_01_...md`) as bounded, already bounded
  elsewhere, or deliberately unbounded with a reason.
- `AC-2` (`REQ-002`, `REQ-003`): `validate_llm_max_tokens` accepts `llm_max_tokens == window` and
  raises a `ValueError` naming `llm_max_tokens` and the numeric limit at `window + 1`; the cap is
  skipped when the window is unset.
- `AC-3` (`REQ-005`): `config/agent.toml` validates unchanged — baseline measured at plan time
  (`build_agent_config()` succeeds with `max_tokens=4096`, `window=32768`).
- `AC-4` (`REQ-001` to `REQ-005`): `uv run pytest tests/agent/services -q` and the full filtered run
  pass; mypy and ruff are clean; the diff touches only the four target files.

## Tests
- `test_max_tokens_at_the_window_passes` (`REQ-003`): `LLMConfig(llm_max_tokens=4096,
  llm_context_window_tokens=4096)` passes both rules.
- `test_max_tokens_above_the_window_raises_with_limit` (`REQ-003`): window 4096, max 4097 raises
  `ValueError` matching `"llm_max_tokens must be <= 4096, got 4097"`.
- `test_unset_window_skips_the_cap` (`REQ-003`): `llm_context_window_tokens=None` with any positive
  `llm_max_tokens` passes.
- `test_malformed_window_is_refused_by_its_own_rule` (`REQ-003`): window `0` raises
  `"llm_context_window_tokens must be > 0, got 0"` from its own validator, proving the cap does not
  duplicate ownership.
- Mutation verification (`AC-2`): locally swap the helper comparison or remove the cap call, show the
  new pins fail, restore unchanged.

## Documentation Impact
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md` gains the `llm_max_tokens` ceiling
(limit = the configured `llm_context_window_tokens`; source: the deployment-contract comment at
`config/agent.toml:119-123` and the `check_final_payload_budget()` enforcement row at
`agent_08_01:182`; operator note: lower `llm_max_tokens` or raise the window only if the provider
contract actually allows it) and the "numeric guard ceilings" record of the deliberately unbounded
families with reasons. `docs/23_agent/agent_14_reference-api-subpackages-generated.md` is
regenerated, not hand-edited.

## Assumptions
- The owner-decision recommendation in the Design table (adopted per workflow: analyze and proceed
  with the recommended option) stands unless the maintainer overrides it; only `llm_max_tokens` gains
  a guard, and no numeric ceiling is invented for the unbounded families (UNK-01).
- `LLMConfig` construction in the test home accepts the two keyword values without other required
  fields (verified by `TestLLMBudgetValidators._llm`, `tests/agent/services/test_typed_validators.py:418`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which limits have a defensible source (Issue Unresolved Question). | No maintainer statement naming per-value ceilings. | Recommended and adopted: only `llm_max_tokens` gains a guard (derived from the recorded window contract); everything else is classified already-bounded or deliberately unbounded with a reason, recording that no defensible ceiling exists. Owner may override by naming additional bounded values. | False |
| UNK-02 | Should a refused value be a startup failure or a recorded warning, per value class (Issue Unresolved Question). | No maintainer statement. | Recommended and adopted: startup failure (raise `ValueError`), consistent with every existing numeric guard, which all raise and abort config load/reload. A warning channel does not exist in the guard layer. Owner may override. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/config_validators.py` | one helper + one cap branch | config validation layer; a new refusal for oversized `llm_max_tokens` only | 0 commits | low: single module owner pattern | none: no deploy.sh change |
| `tests/agent/services/test_typed_validators.py` | one added test class (4 defs) | test-only | 0 commits | low | none |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | two added sections | docs-only | 0 commits | low | none |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | regenerated block line | docs-only, tool-produced | 0 commits | low | none |

## Design
Classification of all 33 guard call sites (30 distinct constant names + 3 dynamic call sites;
`ast` pass at HEAD `449e93e0e`). Class codes: N = new guard this Plan; E = already bounded elsewhere;
U = deliberately unbounded, reason recorded.

| Guard name (TOML key) | Call site | Class | Source / reason |
|---|---|---|---|
| `llm_max_tokens` | `:112` | N | Derived contract: a completion cannot exceed the model window the deployment records in `llm_context_window_tokens` (`config/agent.toml:119-123` "an explicit value is the deployment contract"; enforcement point `check_final_payload_budget()`, `docs/23_agent/agent_08_01_...md:182`). Cap = the configured window; skipped when unset. |
| `llm_response_reserve_tokens` | `:164` | E | Inline cap `LLM_RESPONSE_RESERVE_MAX = 8192` (`:56,165-171`). |
| `memory_max_content_chars` | `:333` | E | Shared constant `MEMORY_MAX_CONTENT_CHARS` (`scripts/shared/memory_defaults.py:10`). |
| `memory_embed_dim` | `:303` | E | High end already refused: `_check_embedding_dimensions` FATAL against store constant `QWEN3_EMBEDDING_DIMS = 1024` (`scripts/agent/startup_validation.py:152-173`; `scripts/shared/vector_validation.py:28`). A validator cap would duplicate and preempt the pinned remediation path. |
| `llm_context_window_tokens` | `:149` | U | The value is itself the provider contract; its correctness is enforced at the budget enforcement point. A numeric cap would be a second, invented contract. |
| `llm_safety_margin_tokens` | `:181` | U | Low end already recorded (`LLM_SAFETY_MARGIN_MIN = 512`); a margin above the window is caught fail-closed by the budget model at the enforcement point. |
| `http_timeout` | `:465` | U | Operator discretion (the deployment already overrides 30.0 → 120.0); no external limit; a too-long timeout surfaces as request latency, not a broken boundary. |
| `sse_heartbeat_timeout` | `:119` | U | Same as `http_timeout`: stream-silence tolerance, operator judgment. |
| `sse_malformed_retry` | `:127` | U | Attempt-count guard; a large value only weakens the retry bound, it consumes no external resource. |
| `sse_reconnect_max` | `:135` | U | Same family; ceiling would be an invented number (owner judgment per Issue Unresolved Question; none adopted). |
| `llm_retry_base_delay` | `:95` | U | Delay between attempts; only slows the loop; no external contract. |
| `max_tool_turns` | `:478` | U | Loop guard; a large value only weakens the bound. |
| `tool_dedup_max_repeats` | `:214` | U | Loop guard family (same reason). |
| `tool_cycle_detect_window` | `:223` | U | Loop guard family. |
| `tool_error_max_consecutive` | `:231` | U | Loop guard family. |
| `tool_error_retry_max` | `:239` | U | Loop guard family. |
| `progress_stagnation_window` | `:247` | U | Loop guard family. |
| `context_char_limit` | `:80` | U | Truncation cap; a huge value only weakens truncation; the compression enforcement point still runs. |
| `context_token_limit` | `:470` | U | Truncation cap; `0` is the disabled meaning by design (`test_typed_validators.py:446-448` records it must not be reused elsewhere). |
| `tool_result_max_llm_chars` | `:485` | U | Truncation cap family. |
| `repository_context_max_files` | `:684` | U | Injection cap; the deployment keeps the feature disabled at 0; cost scales with the operator's own repository. |
| `repository_context_max_total_chars` | `:696` | U | Injection cap family. |
| `memory_fts_limit` | `:289` | U | Retrieval tuning; the KNN candidate bound is code-owned (`scripts/agent/memory/retriever.py:31-32`), so config cannot exceed it; a larger FTS scan costs bounded latency only. |
| `memory_rrf_k` | `:298` | U | Retrieval tuning constant (hybrid RRF parameter); no external contract. |
| `memory_recency_days` | `:312` | U | Retrieval tuning window. |
| `memory_max_inject_episodic` | `:320` | U | Retrieval tuning; injection size is additionally capped by `context_char_limit`/`context_token_limit`. |
| `memory_max_events_per_session` | `:409` | U | Extraction batch size per session; bounded cost. |
| `memory_embed_timeout_sec` | `:343` | U | Timeout family (see `http_timeout`). |
| `memory_episodic_retention_max_rows_per_cycle` | `:375` | U | Retention tuning; cycle cost is bounded by the batch-size rule already in place (`:389-397`). |
| `memory_episodic_retention_batch_size` | `:391` (dynamic path) | U | Retention tuning; also cross-checked against the cycle field. |
| `memory_episodic_retention_recurrence_step` | `:398` | U | Retention tuning. |
| retention period dict entries | `:357`, `:364` (dynamic paths) | U | Retention tuning; per-key `_require_at_least(..., 1)` on period integers; no external contract on period length. |

Design notes:
1. Decision posture (UNK-01, adopted): exactly one new guard. The Issue's constraint — no ceiling
   without a source — is satisfied either by citing a repo-owned contract (the window value, a
   shared constant, the store constant) or by recording the value as deliberately unbounded. The
   cap for `llm_max_tokens` needs no new constant because the limit is another config value.
2. Cap ownership: `validate_llm_max_tokens` reads the raw `cfg.llm_context_window_tokens` and caps
   only when it is a plain `int` (`bool` excluded), so a malformed window value is still refused by
   `validate_llm_context_window_tokens`'s own pinned message (`test_typed_validators.py:440`) and the
   two validators never compete over error ownership.
3. `None` window skip: `None` is the automatic-value marker (`:140-152`); the cap cannot compare
   against a marker. When the window is unset the budget model's fail-closed requirement (REQ-003
   of the amem007 plan, cited in the `:140-152` docstring) already refuses the unset state downstream.
4. `memory_embed_dim` gets no validator cap on purpose: the equality FATAL at
   `scripts/agent/startup_validation.py:152-173` is the repo's chosen refusal point with its pinned
   remediation text; a validator cap would preempt it and change which message operators see.
5. Reload semantics: `llm_max_tokens` is `[OK]` reload class and `llm_context_window_tokens` is
   `[STARTUP-ONLY]` (`agent_08_01:182,187`), so a hot-reloaded oversized `llm_max_tokens` is
   evaluated against the startup window and rejected as a failed reload (existing classification in
   `tests/agent/services/test_config_reload_classification.py`); no new reload path is added.
6. Step 2 verification corrections to the Issue are recorded in Background: `diagnostics_retention_days`
   is not a guard call site; `memory_episodic_retention_importance_threshold` is a fifth already-bounded
   value (inline `:392-393`, not in the table above because it is not a `_require` site); guard names
   are TOML keys. The helper signature stays `(name, value, maximum)` mirroring `_require_at_least`
   (`:66-70`) per the Issue constraint.
7. Overlap check (post-freeze findings from the remote plans pulled in on 2026-12-25, judged
   compatible): `scripts/agent/services/config_validators.py` is also targeted by Frozen Plan
   `plans/20261224-230139_ctxasm001_agent-context-assembly-reduction.md`, which modifies the ADR-021
   watermark validators (`:481`, `:496`) for retired keys while this Plan inserts `_require_at_most`
   after `_require_positive` and extends `validate_llm_max_tokens` — different functions, no semantic
   contradiction (this Plan adds an upper bound and changes no warn-ratio semantics).
   `tests/agent/services/test_typed_validators.py`: ctxasm001 modifies assertions inside existing
   validator test classes, this Plan appends `TestLLMMaxTokensCap` after `TestLLMBudgetValidators`
   (`:410-470`) — an append against modifications of existing classes, compatible; whichever lands
   second re-reads the class-bound line. `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`:
   ctxasm001 edits retired-key references, this Plan adds the ceiling note and the "Numeric guard
   ceilings" subsection — different content areas. `docs/23_agent/agent_14_reference-api-subpackages-generated.md`:
   targeted by ctxasm001, `plans/20261224-233303_cmdrm001_remove-undo-history-commands.md`, and this
   Plan, all only through regenerating the AUTO-GENERATED block from current code — regeneration is
   order-independent and self-consistent. ctxasm001's own Design already records its taudit002 overlap
   as compatible on the same "whichever lands second re-reads" basis.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [x] No preparation needed: the cap pattern already exists inline
     (`scripts/agent/services/config_validators.py:165-171`) and the test idiom already exists
     (`tests/agent/services/test_typed_validators.py:410-470`) (REQ-005)
2. **Phase 2: Core Logic Implementation**
   - [ ] Add `_require_at_most` between `_require_positive` (ends line 77) and
     `validate_llm_budget_warn_ratio` (line 86), and the cap inside `validate_llm_max_tokens`
     (`:110-114`) after the existing `_require_at_least` call, reading the raw
     `cfg.llm_context_window_tokens` (plain `int` only, no second `strict_int`; cap skipped when
     `None`) with the updated docstring (REQ-001, REQ-002; `scripts/agent/services/config_validators.py`)
   - [ ] Add `TestLLMMaxTokensCap` after `TestLLMBudgetValidators` (ends line 470) with the four
     defs building `LLMConfig(llm_max_tokens=..., llm_context_window_tokens=...)` per the
     neighboring class idiom (`:418-419`), and run the mutation check (swap the helper comparison,
     show the boundary pin fail, restore) (REQ-003; `tests/agent/services/test_typed_validators.py`)
   - [ ] Write the ceiling note (limit, source, operator migration note) after the "LLM and context"
     table (line 193) and the "Numeric guard ceilings" decision record listing the Design table's
     bounded / already-bounded / deliberately-unbounded families with reasons (REQ-004;
     `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`)
3. **Phase 3: Deployment & Verification**
   - [ ] Regenerate the agent_14 auto block via `tools/generate_reference_table.py` (REQ-004;
     `docs/23_agent/agent_14_reference-api-subpackages-generated.md`)
   - [ ] Run `uv run pytest tests/agent/services -q`, the `build_agent_config()` toml check (AC-3),
     mypy and ruff, and the standard validation gates (`run_validation_gates.py`) (AC-4; the four
     target files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/services/config_validators.py` | Unit + mutation | `uv run pytest tests/agent/services/test_typed_validators.py -q`; swap the helper comparison, re-run, restore | 4 new tests pass; mutation fails the boundary pins | module tests pass within 817 |
| `tests/agent/services/test_typed_validators.py` | Unit | `uv run pytest tests/agent/services/test_typed_validators.py -q` | 4 new defs pass, existing defs unchanged | pass (inside the 817 run) |
| `config/agent.toml` | Integration | `build_agent_config()` with the `${ENV:...}` placeholders set | validates; `max_tokens=4096 <= window=32768` | measured: "max_tokens= 4096 window= 16000 / toml validates OK" at HEAD `449e93e0e` |
| `tests/agent/services` | Suite | `uv run pytest tests/agent/services -q` | 821 passed (817 + 4) | 817 passed in 36.32s at HEAD `449e93e0e` |
| Docs pair | Static gates | `uv run python tools/run_validation_gates.py` | docs consistency and reference-table checks pass | measured at plan time: all reported checkers Pass at HEAD `449e93e0e` |

## Risks
- **Risk**: the cap is a new refusal; a deployment with `llm_max_tokens` above its recorded window
  would stop validating. → **Mitigation**: the only such relationship failure is arithmetically
  unusable (a completion larger than the window); the current deployment passes (AC-3 baseline
  4096 <= 32768); the docs record carries the operator migration note (REQ-004).
- **Risk**: the cap reads `cfg.llm_context_window_tokens` unvalidated, so a malformed window could
  slip through if `validate_llm_context_window_tokens` were removed. → **Mitigation**: the registry
  keeps that validator mapped (`config_field_registry.py:111-145,178` region), and the existing pin
  at `test_typed_validators.py:440` guards its message; the cap's `isinstance` filter also prevents
  comparing against a non-int.
- **Risk**: a maintainer override of UNK-01 (naming additional bounded values) would reopen the
  frozen Design table. → **Mitigation**: the table records each reason per site so a future change
  is a new Issue against a recorded baseline, not a re-derivation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_require_at_most` and the `llm_max_tokens` window cap (`scripts/agent/services/config_validators.py`) | Completed | 2026-12-25 | 2026-12-25 |  |
| 2 | Add `TestLLMMaxTokensCap` and run the mutation check (`tests/agent/services/test_typed_validators.py`) | Completed | 2026-12-25 | 2026-12-25 |  |
| 3 | Write the ceiling note and the numeric guard ceilings record (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`) | Completed | 2026-12-25 | 2026-12-25 |  |
| 4 | Regenerate the agent_14 auto block (`docs/23_agent/agent_14_reference-api-subpackages-generated.md`) | Completed | 2026-12-25 | 2026-12-25 |  |
| 5 | Run the acceptance checks and gates (all target files) | Completed | 2026-12-25 | 2026-12-25 | AC-1..AC-4 verified; tests/agent 5918 passed; shipped config tests pass; gates pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-155104_01_scripts_agent_services_config_validators.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-155104_02_tests_agent_services_test_typed_validators.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-155104_03_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-155104_04_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111442_agentcfg001_config-upper-bound-guards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-24
- **Evidence revision**: 449e93e0eb3f15b6ad117afff019ff301b52b925
- **Related target files**: `scripts/agent/services/config_validators.py`, `tests/agent/services/test_typed_validators.py`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; Constraints (helper-signature consistency) | `scripts/agent/services/config_validators.py` | Phase 2 step 1 | AC-2, AC-4 | Validation plan row 1 | Explicit in issue |
| REQ-002 | Problem; Design table row `llm_max_tokens` | `scripts/agent/services/config_validators.py` | Phase 2 step 1 | AC-2, AC-3 | Validation plan rows 1, 3 | Explicit in issue |
| REQ-003 | Required Changes bullet 3 | `tests/agent/services/test_typed_validators.py` | Phase 2 step 2 | AC-2 | Validation plan rows 1, 2, 4 | Explicit in issue |
| REQ-004 | Required Changes bullet 1; Documentation Impact | the two docs files | Phases 2-3 | AC-1, AC-4 | Validation plan row 5 | Explicit in issue |
| REQ-005 | Constraints; Out of Scope | all four target files | All phases | AC-3, AC-4 | Validation plan rows 3, 4, 5 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-155104 -->
