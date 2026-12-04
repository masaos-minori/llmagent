# Plan — Implement final-payload context budgeting and unified diagnostics

## Goal
- Enforce a final-payload token budget at the single point immediately before `llm.stream()`, define the fail-closed contract for irreducible overflow as a typed error, and give operators one aggregate diagnostics view for Repository Context and Episodic Memory without `/memory`.

## Priority
High

## Scope
- **In-Scope**: the budget contract (categories, reduction order, protected content, fail-closed conditions), the two new configuration settings plus the model context-window key, the final-payload budget model, enforcement immediately before `llm.stream()`, mapping to the typed error, recalculation on retry, the `/stats`, `/context` and `/debug verbose` diagnostics extensions, the tests listed per requirement, and closure of Known Issue `SHARED-007` once the contract, implementation and tests pass.
- **Out-of-Scope**: Repository Context and Episodic Memory implementation itself (owned by the already-completed plan `plan-to-implementation-procedure` work for amem002 and amem003), model switching as an automatic fallback, prose documentation of the budget categories (handled by amem009), any change to the `session_diagnostics` persisted schema.
- **Dependencies**: the two completed plans recorded by the Issue as amem002 and amem003 (read as titles/ids here; this Plan does not require them beyond the already-implemented selection and recovery behaviour). Only one row of the amem002 plan is not `Completed` — its deployment hand-off, which is the user's decision.
  - **Depends on**: N/A: no blocking Plan or Issue dependency. The amem002 and amem003 work is already implemented in `scripts/`; its open deployment hand-off does not gate this Plan (see Unknowns UNK-06).

## Background
Source: bundle item H-07, verified against current source in Step 2 of this cycle.
- `context_budget_exceeded` has no match in `scripts/`; the only occurrences in the repository are this Plan and the archived source Issue, so the typed error is new (re-verified in Step 3a of this cycle).
- `LlmTurnExecutor` (`scripts/agent/llm_turn_executor.py`) and `LLMTurnRunner` (`scripts/agent/llm_turn_runner.py`) exist; `scripts/agent/turn_result.py`, `scripts/agent/context.py`, `scripts/agent/history.py`, `scripts/agent/history_selection_policy.py` exist. `scripts/agent/history/` does not exist (confirmed in Step 2).
- Known Issue `SHARED-007` is open and tracks the undefined failure contract when mandatory input exceeds the context budget (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
- The tokenizer is an HTTP `POST {tokenize_url}/tokenize` call with a category-aware estimate fallback (`scripts/shared/token_counter.py`); there is no in-process tokenizer. `tokenize_url` is empty in `config/agent.toml`, so the exact path is not active in this deployment.
- No model context-window lookup exists in `scripts/`, `config/` or `docs/23_agent/`; the only ceiling is `context_token_limit = 4000`, and `llm_max_tokens = 4096` is the response-side limit.
- `/stats`, `/context` and `/debug verbose` already exist and already report token usage, a per-category breakdown, memory status and Repository Context status, so the requirement is an extension of existing display, not a new command. `command_defs_list.py` has no pinned command-count assertion, so no command definition row is needed.

## Problem
History limits and character truncation do not guarantee that the final request fits the model context after instructions, tool schemas, Repository Context, Episodic Memory, current input, tool results, response reserve and safety margin are added. There is no single enforcement point: `scripts/agent/history.py` checks its own token limit, `scripts/agent/memory/injection.py` caps counts rather than budget, and `llm.stream()` is called with whatever payload is assembled. The failure contract for irreducible mandatory payload is undefined, so `SHARED-007` cannot be closed.

## Reason for Change
Budgeting and diagnostics share category accounting, selection outcomes, exclusion reasons and safety constraints; one plan avoids duplicated accounting and inconsistent operator views. It integrates the already-implemented Repository Context and Episodic Memory work and replaces the diagnostics that `/memory` provided. `SHARED-007` stays open until the contract, implementation and tests are complete.

## Implementation Intent
Define the budget categories, reduction order, protected content and fail-closed conditions as a data-only model; reduce optional information deterministically; enforce the token limit immediately before `llm.stream()`; never silently remove mandatory content; return the typed error with safe aggregate metadata when the payload cannot fit. `LlmTurnExecutor` owns the contract, `LLMTurnRunner` is the enforcement point, and no model switching fallback is added.

## Requirements
- `REQ-001`: Define all final-payload budget categories (System, Developer, current user input, tool schemas, tool results, Repository Context, Episodic Memory, conversation history, response reserve, safety margin) as one model with no content fields.
- `REQ-002`: Define the deterministic reduction order (low-ranked Episodic Memory, low-ranked Repository Context, old conversation history, non-required tool result details) and the protected set (System and Developer instructions, current user input, required tool schemas, mandatory canonical context, response reserve, safety margin).
- `REQ-003`: Define the fail-closed conditions — irreducible mandatory overflow, tokenizer failure, model-limit failure, inconsistent calculation — and the typed error with safe diagnostic fields and prohibited content.
- `REQ-004`: Add configuration for response reserve, safety margin and the model context window with explicit automatic-value semantics, so no existing zero value is overloaded.
- `REQ-005`: Resolve the effective model context window, reserve and margin at startup or model selection, and register the keys in the configuration contract.
- `REQ-006`: Implement the final-payload assembler and token calculator using the exact tokenizer across every category; the estimate path is display-only and never a budget decision.
- `REQ-007`: Enforce the limit at the single point immediately before `llm.stream()`, recalculate after each reduction and on retry, and map overflow to the typed error in `LlmTurnExecutor`.
- `REQ-008`: Do not add model switching as an automatic fallback.
- `REQ-009`: Extend `/stats`, `/context` and `/debug verbose` to report aggregate Memory and context state, per-category tokens with percentages, reserve, margin, and safe selection, exclusion, scope, duplicate, fallback and budget reasons; record FTS-only degraded mode; never display Episodic contents or IDs.
- `REQ-010`: Keep every error and diagnostic aggregate-only: no repository text, Episodic contents, secrets, personal data or raw tool results.
- `REQ-011`: Close `SHARED-007` with complete evidence only after the contract, implementation and tests pass.

## Implementation Target Files
**Freeze status**: Frozen (all 23 rows `Verified`; `issue-to-plan` Step 8b's Implementation Target Files Validation passed — see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify | Add the typed fields for model context window, response reserve and safety margin, with explicit automatic-value semantics (field default `None` means "derive from the window"); they must not overload `context_token_limit`'s zero-as-disabled value | REQ-004, REQ-005 / AC-2 | 18,072 B, fields derived from `LLMConfig` and read by `build_llm_config()`; `context_token_limit` is validated as non-negative and `0` disables the history token check in `scripts/agent/history.py` (checked in Step 2) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify | New validators for the three keys: window must be positive, derived reserve and margin must be positive with the cap and minimum applied; no existing validator covers them | REQ-004, REQ-005 / AC-2 | `validate_llm_max_tokens` and `validate_llm_context_token_limit` exist; no reserve or margin validator exists in the file (checked in Step 2) | `tests/agent/services/test_typed_validators.py` | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify | Register the three keys in the LLM section so reload and the effective snapshot expose them; required by the registry-driven inventory | REQ-005 / AC-2 | `_CONFIG_ENTRIES` has `context_token_limit` as an LLM entry with `hot_reloadable=False` (startup-only), so the new keys land in the startup-only group; the parity test's drift guard `test_every_registry_entry_is_covered_by_the_table` (`tests/agent/services/test_config_reload_parity.py:558`) requires every registry entry to appear in a row group, so that test's table must gain the three keys; it is test work per Phase 6, not a target row (re-verified in Step 3a of this cycle) | `tests/agent/services/test_config_reload_parity.py` | Verified |
| `tests/agent/test_config_effective_snapshot.py` | Modify | `RECORDED_EQUAL_COUNT` and `RECORDED_DIFFERING_COUNT` pin the registry inventory, so the three new keys change the recorded counts | REQ-005 / AC-2 | `RECORDED_EQUAL_COUNT = 29`, `RECORDED_DIFFERING_COUNT = 12`; the inventory test passes at the recorded values today (`uv run pytest tests/agent/test_config_effective_snapshot.py -m integration -q`, 2 passed) (checked in Step 3) | `tests/agent/test_config_effective_snapshot.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify | Resolve the values at startup: derive reserve and margin from the window when unset, so the budget model receives effective values rather than raw configured ones | REQ-005 / AC-2 | `config_section_builders.py:143,155` build `llm_max_tokens` and `context_token_limit` through `_get_or_default`; no derivation exists for reserve or margin (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `config/agent.toml` | Modify | Add the three keys with the recommended defaults, so the deployment has an explicit window, reserve and margin instead of an inferred one | REQ-004, REQ-005 / AC-2 | `config/agent.toml:105` `context_token_limit = 4000`, `:106` `tokenize_url = ""`, `:108` `llm_max_tokens = 4096`; no window, reserve or margin key exists in any `config/` file (checked in Step 2) | `tests/agent/test_config_effective_snapshot.py` | Verified |
| `scripts/agent/context_budget.py` | Create | New data-only budget model: category definitions, the reduction order, the protected set, and the fail-closed evaluation, returning aggregate counts only (no content fields) so it cannot carry prohibited content | REQ-001, REQ-002, REQ-003, REQ-010 / AC-1, AC-3 | New file: no budget model exists; `scripts/agent/context.py` is 21,082 B and `scripts/agent/history.py` is 23,115 B, so the module-size gate (32,768 B) makes a new module the split point rather than growth in either (checked in Step 3) | `tests/agent/test_context_budget.py` | Verified |
| `scripts/agent/turn_result.py` | Modify | Define the typed error as the domain exception for this subsystem and carry it on `TurnResult` through the existing `exception` and `error_kind` fields; `error_kind` stays a string | REQ-003, REQ-010 / AC-3 | `TurnResult` is a frozen dataclass with `error_kind: str \| None` and `exception: LLMTransportError \| None`; the orchestrator sets `error_kind = exc.__class__.__name__` at `scripts/agent/orchestrator.py:213`, so a domain exception is reported without a new orchestrator branch (checked in Step 2) | `tests/agent/test_llm_turn_executor.py` | Verified |
| `scripts/agent/llm_turn_executor.py` | Modify | Own the contract: map the enforcement outcome to the typed error and return the safe aggregate metadata as the turn result | REQ-003, REQ-007 / AC-3 | 4,357 B; imports `agent.llm_turn_runner`, `agent.tool_loop_guard`, `agent.turn_result` and `shared.llm_exceptions`; `process_turn_result()` maps `result.error_kind` and `result.exception` for the caller; importers are `scripts/agent/orchestrator.py` and `scripts/agent/workflow_engine_adapter.py` (re-verified in Step 3a of this cycle) | `tests/agent/test_llm_turn_executor.py` | Verified |
| `scripts/agent/llm_turn_runner.py` | Modify | Enforcement point: recalculate the final payload immediately before each `llm.stream()` call and raise the typed error when it does not fit; recalculate after each reduction and on retry | REQ-006, REQ-007 / AC-1 | `llm.stream()` is called at `scripts/agent/llm_turn_runner.py:314` and `:374`; the module is 15,550 B, inside the 32,768 B gate, and already imports `shared.types` and `shared.json_utils`, so a `shared.token_counter` import stays inside the layer contract (checked in Step 3) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `scripts/shared/token_counter.py` | Modify | Make the exact-tokenizer path fail closed when `tokenize_url` is empty or unreachable, instead of warning once and returning an estimated count; the estimate path stays display-only | REQ-003, REQ-006, REQ-010 / AC-1, AC-4 | Priority order documented in the module docstring: LLM usage, `POST /tokenize`, then category-aware estimate with `is_exact=False`; `_WarnOnce` keeps the failure as a warning, not an error (checked in Step 2) | `tests/shared/test_token_counter.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify | Apply the reduction stage for low-ranked Episodic Memory: the existing `limit` caps entry count, not budget, so the returned set must be trimmed by score within the budget | REQ-002, REQ-006 / AC-2 | `scripts/agent/memory/injection.py:77,180,191` use `limit=self._policy.max_semantic` and `max_episodic`; no budget check exists in the module (checked in Step 3) | `tests/agent/memory/test_injection.py` | Verified |
| `scripts/agent/repository_context/selector.py` | Modify | Apply the reduction stage for low-ranked Repository Context within the budget, and keep the exclusion reason codes (`_NO_MATCH`, `_BUDGET`) that `/debug verbose` displays | REQ-002, REQ-009 / AC-4 | `scripts/agent/repository_context/selector.py:142-152` already builds `exclusion_reasons` with `_BUDGET` for budget-dropped files, so the codes exist and only the budget input changes (checked in Step 3) | `tests/agent/repository_context/test_selector.py` | Verified |
| `scripts/agent/history.py` | Modify | Apply the reduction stage for old conversation history and recalculate after each compression or truncation, so the reported post-reduction counts feed the diagnostics | REQ-002, REQ-006 / AC-2 | `_is_over_any_limit` gates the token check on `self._token_limit > 0` and `_fallback_truncate` drops whole turn units; recalculation is per-call, not against the final payload (checked in Step 2) | `tests/agent/test_history_manager.py` | Verified |
| `scripts/agent/history_selection_policy.py` | Modify | Expose the ordered reduction candidates for the history stage so the reduction order is deterministic rather than chronological-only on the fallback path | REQ-002 / AC-2 | The module states that selection compresses whole oldest units and importance scores only order the fallback path (checked in Step 2) | `tests/agent/test_history_selection_policy.py` | Verified |
| `scripts/agent/services/models.py` | Modify | `ContextBudget` is the display model for the per-category breakdown; add the reserve and margin fields and the per-category percentages | REQ-009 / AC-4 | `ContextBudget` has `system`, `history`, `tool_messages` and optional token fields, and no reserve, margin or percentage field (checked in Step 3) | `tests/agent/services/test_typed_validators.py` | Verified |
| `scripts/agent/services/context_view.py` | Modify | Build the extended budget view from the model's effective values and aggregate the Memory fields required by `/stats` | REQ-009 / AC-4 | `_build_budget()` returns only the character breakdown when the count is exact, so percentages and reserve cannot be displayed from it today; `format_repository_context_status()` and `_format_memory_status()` already produce aggregate strings (checked in Step 2) | `tests/agent/commands/test_cmd_context_refactor.py` | Verified |
| `scripts/agent/commands/memory_status.py` | Modify | Add the aggregate Memory rows the requirement names (extraction, prune, search mode, retention, consistency) to the existing display model | REQ-009 / AC-4 | `MemoryStatus` already holds mode, circuit, counts and `last_retrieval_mode`; retention and consistency fields are absent (checked in Step 3) | `tests/agent/commands/test_memory_status.py` | Verified |
| `scripts/agent/diagnostic_store.py` | Modify | Persist the budget and reduction reasons as aggregate-only diagnostic content through the existing field filter, so no prohibited content can enter a stored record | REQ-009, REQ-010 / AC-3, AC-4 | `session_diagnostics` content is encrypted and `sensitive_fields` redacts list values; the schema is unchanged by this Plan (checked in Step 3) | `tests/agent/test_diagnostic_store_security.py` | Verified |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | `/stats` reports the Repository Context state and the aggregate Memory rows required by the diagnostics requirement | REQ-009 / AC-4 | `_collect_stats()` builds `StatsViewModel` from `ctx` and services and has no budget, reserve or margin rows (checked in Step 2) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify | `/context` reports tokens and percentages per category plus reserve and margin; the per-category percentage lines already exist, so this row adds the reserve and margin lines | REQ-009 / AC-4 | `_ContextMixin._cmd_context` delegates to `collect_context_state()` and prints one string per label; per-category character and token percentages already print at `scripts/agent/commands/cmd_context.py:105,119`, while no reserve or margin line exists (re-verified in Step 3a of this cycle) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `scripts/agent/commands/cmd_debug.py` | Modify | `/debug verbose` reports the safe selection, exclusion, scope, duplicate, fallback and budget reasons | REQ-009, REQ-010 / AC-4 | `_DebugMixin` toggles RAG debug output and log level only; no reason lines are displayed (checked in Step 2) | `tests/agent/commands/test_cmd_debug.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Remove `SHARED-007` with complete evidence once the contract, implementation and tests pass; the entry must stay open until then | REQ-011 / AC-5 | `SHARED-007` is present with `Status: open` in the Known Issues file (checked in Step 2) | `tests/agent/test_diagnostic_store_security.py` (secret-safety validation of the same contract) | Verified |

### Consumer scan and predictable fallout record
- Consumer scan (`uv run python tools/scan_change_consumers.py` for `scripts/agent/turn_result.py`, `scripts/agent/services/context_view.py`, `shared/token_estimation.py`, `scripts/agent/history.py`, `scripts/agent/llm_turn_runner.py`): recorded per candidate.
  - `tests/agent/test_orchestrator.py` — `not affected: it asserts single-executor ownership and the source boundary, neither of which this Plan changes.`
  - `tests/agent/workflow/test_no_workflow_bypass.py` (`"execute_all_tool_calls": {"agent/llm_turn_runner.py"}`) — `not affected: enforcement inside LLMTurnRunner does not create a call path outside the engine.`
  - `tests/agent/repository_context/test_selector.py` — target row (`REQ-009` selector stage); its pinned module-import list is `shared.token_estimation` plus standard-library and `agent.repository_context` modules, so a data-only value passed from `scripts/agent/context_budget.py` introduces no new import there.
  - `tests/agent/commands/test_memory_status.py` — target row (`REQ-009`).
  - `tests/shared/test_token_counter.py` — target row (`REQ-003`, `REQ-006`).
  - `docs/10_adr/adr_01_index.md` ADR-014 INV-01, INV-02, INV-03 — `not affected: the executor returns the outcome as a TurnResult and decides no persistent Task/Attempt state, stage transition or retry; the enforcement point is the one designated for this contract.`
- Predictable fallout check:
  - Module size: every target file is under the 32,768 B gate; the largest are `scripts/agent/history.py` (23,115 B), `scripts/agent/context.py` (21,082 B) and `scripts/agent/config_dataclasses.py` (20,284 B). Growth beyond the headroom is the trigger for a split row; no split row is planned now.
  - Pinned counts: `tests/agent/test_config_effective_snapshot.py` is a target row (recorded inventory); `tests/agent/commands/test_command_registry_consistency.py` pins mixin-class counts, not command counts, and no command is added, so `not affected`.
  - Skill size: `docs/00_governance/governance_03_issue-and-uncertainty-management.md` and `docs/23_agent/agent_01_system-overview.md` are not covered by `check_skill_size.py` (`uv run python tools/check_skill_size.py --headroom` reported "not covered by the size gate"), so no skill-size row.
  - Tool inventory: no `tools/*.py` is added or removed, so `not affected`.
  - Generated blocks: `scripts/agent/` and `config/agent.toml` are generated-reference domains, so the implementation phase must run `uv run python tools/generate_reference_table.py --check`; no hand-edited generated block is a target row (ADR-015 INV-01).
  - Import contract: `agent → shared` is permitted by `.importlinter` (`lint-imports`: all contracts KEPT), so `scripts/agent/llm_turn_runner.py` may import `shared.token_counter`; `scripts/agent/context_budget.py` must not import `agent.history` or `agent.memory` from `shared`-adjacent code paths and stays inside the `agent` layer.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | State container read only, no modification planned: `ConversationState.history` and `stats` that the display model reads. The per-category accounting (`budget_breakdown()` at `scripts/agent/services/context_view.py:51`, `_token_breakdown()` at `:91`) and the `token_is_exact` flag are in `context_view.py` (target row 17), not here (re-verified in Step 3a of this cycle) | REQ-009 |
| `scripts/shared/token_estimation.py` | The estimate path that becomes display-only, so its ratios must not be used as a budget decision | REQ-006 |
| `scripts/shared/llm_client.py` | The `stream()` interface and the call sites that the enforcement point wraps; not modified | REQ-007 |
| `scripts/agent/orchestrator.py` | The persistence branch that reads `error_kind` and `compensation` from the error, so the new typed error needs no new branch | REQ-003 |
| `scripts/agent/commands/token_display.py` | Existing token display helper reused by `/context` | REQ-009 |
| `scripts/agent/memory/count_ops.py` | Aggregate count helpers that already feed `/stats` without reading content | REQ-009, REQ-010 |
| `scripts/agent/tool_exceptions.py` | The domain-exception convention this Plan's typed error follows | REQ-003 |
| `rules/persisted-schema-change.md` | Not applicable: no DDL, schema version or migration is planned; `session_diagnostics` is unchanged | REQ-010 |

## Acceptance Criteria
- `AC-1` (REQ-006, REQ-007): no oversized final payload reaches the LLM client; a test proves the enforcement point rejects it before `llm.stream()`.
- `AC-2` (REQ-001, REQ-002, REQ-004, REQ-005, REQ-006): mandatory content is never silently removed; every reduction stage reduces only optional categories, and the new keys resolve to the documented automatic-value semantics.
- `AC-3` (REQ-003, REQ-010): the typed error carries safe aggregate metadata only, and no error or diagnostic contains repository text, Episodic contents, secrets, personal data or raw tool results.
- `AC-4` (REQ-009): operators can inspect aggregate Memory and context state without `/memory`, including FTS-only degraded mode, per-category percentages, reserve and margin.
- `AC-5` (REQ-011): `SHARED-007` is removed only with complete evidence — contract, implementation and passing tests.

## Tests
- `REQ-002` / `REQ-006`: one unit test per reduction stage in `tests/agent/test_context_budget.py`, asserting the order and that protected categories are never reduced.
- `REQ-003` / `AC-2`: mandatory-overflow test in `tests/agent/test_context_budget.py`, asserting the fail-closed outcome when the protected categories alone exceed the window.
- `REQ-003` / `AC-1`: tokenizer failure and model-limit failure tests in `tests/shared/test_token_counter.py` (empty `tokenize_url`, unreachable endpoint) and `tests/agent/test_config_dataclasses.py` (window `None` or non-positive).
- `REQ-007` / `AC-1`: retry-recalculation test in `tests/agent/test_llm_turn_runner.py`, asserting no cached budget state is carried across attempts.
- `REQ-006` / `AC-1`: tool schema and tool result accounting test in `tests/agent/test_llm_turn_runner.py`.
- `REQ-007` / `AC-1`: a test proving no oversized request reaches the LLM client, in `tests/agent/test_llm_turn_runner.py` with the client stubbed at the `stream()` boundary.
- `REQ-010` / `AC-3`: secret-safe error and diagnostics tests, in `tests/agent/test_diagnostic_store_security.py` and `tests/agent/commands/test_memory_status.py`; no Episodic content or ID appears in the rendered output.
- `REQ-009` / `AC-4`: `/stats`, `/context` and `/debug verbose` tests in `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_debug.py`.
- `REQ-005` / `AC-2`: the recorded-inventory test `tests/agent/test_config_effective_snapshot.py` after the constants are updated for the three new keys.
- New test modules: `tests/agent/test_context_budget.py` and `tests/agent/memory/test_injection.py` do not exist at HEAD (checked in Step 3); every other test file cited by this Plan exists.
- Validation quality baseline (Step 5, run at HEAD `20261204-090845`): `radon cc` per target file — all target files are grade A except `scripts/agent/commands/memory_status.py` (B, 5.33) and `scripts/agent/commands/cmd_context.py` (B, 6.43). `vulture scripts/ --min-confidence 80` reported 12 findings at the plan revision, 11 at the current HEAD (`363fcbe43356b43a2b787eb19fc72c66df1c926b`), none in a target file. `bandit -r scripts/ -c pyproject.toml`: 45 low, 4 medium, 0 high; none in a target file. `diff-cover`: no changed lines at the baseline, total line coverage 96% (`17851 passed, 4 skipped`), which already meets the 90% threshold in `rules/toolchain.md` section 7; the Plan keeps the threshold and requires the new lines to be covered at or above it.
- Baseline gate state at HEAD: the `bandit` gate fails as recorded (`uv run bandit -r scripts/ -c pyproject.toml -ll`, exit 1, 4 Medium findings, none in a target file); pytest and pre-commit pass. The Plan's implementation phase must not introduce new bandit findings, and the pre-existing Medium findings are outside this Plan's scope.

## Documentation Impact
- Budget categories, reduction order, fail-closed behavior and diagnostics belong in the Agent turn-processing, LLM, CLI and context documents named by `docs/00_index.md`'s "Document References by Task" table (Agent spec `23_agent/agent_00_document-guide.md` + `23_agent/agent_01_system-overview.md`; CLI commands `23_agent/agent_07_03_cli-and-commands-command-registry.md`; shared config `40_shared/shared_00_document-guide.md` + `40_shared/shared_01_overview.md`). The prose edits are handled by amem009, so this Plan writes no document body text; the only document row here is the `SHARED-007` entry in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (REQ-011). No concrete default values in prose.

## Assumptions
- The exact tokenizer for a configured model is the existing `POST {tokenize_url}/tokenize` endpoint; the maintainer confirmed that the category-aware estimate stays display-only and that an empty or unreachable tokenizer is a fail-closed condition, not a fallback (user decision, 2026-12-04).
- The model context window becomes a new configuration key in the LLM section; no existing key is overloaded (user decision, 2026-12-04). A model API lookup was considered and rejected as out of scope.
- The typed error follows the repository domain-exception convention (one exception per subsystem) and is carried through `TurnResult.exception` and `error_kind`, so the orchestrator needs no new branch.
- The budget model is data-only, so no module in it can hold content strings; the protected and prohibited sets are enforced by that shape.
- Recalculation on retry means no cached budget state survives an attempt, not that retries are added.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The exact budget categories, as named by the Issue | The Issue names the categories but the maintainer has not confirmed the final set as a contract | Maintainer confirms the set; the model in `scripts/agent/context_budget.py` is the place it is recorded | False |
| UNK-02 | Maintainer confirmation of the recommended defaults (response reserve 20% of the window capped at 8,192 tokens; safety margin 5% with a 512-token minimum) | No governed assumption or NC entry registers these numbers; `config/agent.toml` has no such key | Maintainer confirms before the values are written into `config/agent.toml`; until then the values are the plan's recommendation, not a contract | False |
| UNK-03 | Which configuration section owns the three new keys | Not decided beyond the user's decision that they are new keys resolved at startup or model selection | Register in the LLM section, or a new section, at implementation time; the registry row is the same either way, so no target row changes | False |
| UNK-04 | Whether `/debug verbose` reads the reduction reasons from the diagnostic store or from the in-memory view | `scripts/agent/diagnostic_store.py` stores encrypted aggregate content today, but no budget reason kind exists | Decide at implementation; both paths read the same model, so the target row does not change | False |
| UNK-05 | Whether the estimate path may ever be used for a percentage display when the exact count is unavailable | `scripts/agent/services/context_view.py` already shows estimates when the source is not exact | Confirm that percentages derived from an estimate are labelled as estimates; no decision changes a target row | False |
| UNK-06 | Open dependency state: the amem002 plan has its deployment hand-off row `Pending` | The row is open by definition (deploy is the user's decision); all its implementation rows are `Completed` and the code is present in `scripts/` | Deploy when the user decides; it does not gate this Plan, so `Blocking? = False` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify | Medium | 18 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_validators.py` | Modify | Low | 10 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | Medium | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_effective_snapshot.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | Medium | 13 | High (100% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Medium | 23 | High (98% single author) | existing cp line at deploy/deploy.sh:152; no change needed |
| `scripts/agent/context_budget.py` | Create | Medium | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/turn_result.py` | Modify | Medium | 1 | High (86% single author) | not applicable (rsynced) |
| `scripts/agent/llm_turn_executor.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/llm_turn_runner.py` | Modify | High | 3 | High (94% single author) | not applicable (rsynced) |
| `scripts/shared/token_counter.py` | Modify | Medium | 0 | High (81% single author) | not applicable (rsynced) |
| `scripts/agent/memory/injection.py` | Modify | Medium | 1 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/repository_context/selector.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/history.py` | Modify | High | 3 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/history_selection_policy.py` | Modify | Medium | 1 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/services/models.py` | Modify | Medium | 10 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/context_view.py` | Modify | Medium | 3 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/commands/memory_status.py` | Modify | Low | 2 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/diagnostic_store.py` | Modify | Medium | 3 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Low | 2 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_context.py` | Modify | Low | 3 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_debug.py` | Modify | Low | 2 | High (93% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | 46 | High (100% single author) | not applicable (rsynced) |

## Design
- **Budget model** (`scripts/agent/context_budget.py`): frozen dataclasses holding effective values and per-category counts only. Responsibility: define categories, the reduction order, the protected set, the fail-closed conditions, and evaluate whether a payload fits. Public API: one evaluation function taking the effective window, reserve, margin and the category counts, and returning a frozen result with the per-stage reductions and the reason codes the diagnostics display. Alternatives considered: adding the model to `scripts/agent/context.py` (rejected: it is already 21,082 B and is display-oriented) and putting it in `scripts/shared/` (rejected: `shared` is a leaf layer and must not know agent categories; `agent → shared` is the permitted direction). Compatibility impact: no existing caller changes; the model is read by `llm_turn_runner.py`, `context_view.py` and the command mixins.
- **Typed error** (`scripts/agent/turn_result.py`): one domain exception per subsystem, following `scripts/agent/tool_exceptions.py` and `scripts/agent/memory/exceptions.py`. It carries aggregate fields only — window, effective limit, category counts, reduction reasons, mandatory-category total — and no content. Compatibility impact: `TurnResult` keeps `error_kind` as a string, so the orchestrator's existing `exc.__class__.__name__` branch reports it without a new branch; no persisted state or retry decision is taken in the executor (ADR-014 INV-01).
- **Enforcement point** (`scripts/agent/llm_turn_runner.py`): the single place immediately before `llm.stream()`; the two call sites are separate methods today (`_stream_llm_final_answer` at `:310`, `_stream_llm` at `:354`, calling `llm.stream()` at `:314` and `:374`), so the planned helper must wrap both, leaving one enforcement path. Recalculation happens per attempt after every reduction, with no cached budget state.
- **Configuration ownership**: the three keys live in the typed configuration dataclass, are registered in the field registry, and are resolved in the section builder. Zero is not reused as a sentinel; automatic values are expressed by an unset (absent) value that the builder derives from the window. Alternatives considered: overloading `context_token_limit = 0` (rejected — its zero already means "disabled" in `scripts/agent/history.py`) and deriving everything from `llm_max_tokens` (rejected — that value is the response-side limit, not the window).
- **Estimate boundary**: `scripts/shared/token_counter.py` fails closed for budget decisions; `scripts/shared/token_estimation.py` stays display-only, so a percentage or a `/debug verbose` line can be an estimate but a rejection can never be.
- **Consumer scan and predictable fallout**: recorded in the Design subsection above, per `templates/plan.md`.
- **Path B analysis**: architecture — `lint-imports` KEPT for all contracts, `.importlinter` layer rules permit `agent → shared`; dependency graphing — the files listed in `Implementation Target Files` are the change set, plus the importers of `scripts/agent/turn_result.py` (`scripts/agent/orchestrator.py`, `scripts/agent/workflow_engine_adapter.py`) read-only; historical analysis — highest 30-day churn in the target set is `scripts/agent/config_dataclasses.py` (18 commits), `scripts/agent/production_config_validator.py` (17), `scripts/agent/startup_validation.py` (15), `scripts/agent/orchestrator.py` (12), `scripts/agent/services/config_field_registry.py` (13); operational dependency inspection — no listener on the LLM port at the time of the check (`ss -ltnpH 'sport = :8001'` returned no listening socket), no established connection to the tokenizer service, no DB file lock held (`fuser` not run: no DB file is touched by this Plan), and `pip-audit` was not run because no dependency upgrade is planned.

## Implementation steps

1. **Phase 1: Configuration contract** (rows 1-6)
   - [ ] Add the typed fields for the model context window, response reserve and safety margin with explicit automatic-value semantics (REQ-004; `scripts/agent/config_dataclasses.py`)
   - [ ] Add the validators for the three keys, including the cap and minimum rules (REQ-004; `scripts/agent/services/config_validators.py`)
   - [ ] Register the three keys in the LLM section so reload and the effective snapshot expose them (REQ-005; `scripts/agent/services/config_field_registry.py`)
   - [ ] Update the recorded inventory constants for the three new keys (REQ-005; `tests/agent/test_config_effective_snapshot.py`)
   - [ ] Resolve the effective values at startup, deriving reserve and margin from the window when unset (REQ-005; `scripts/agent/config_section_builders.py`)
   - [ ] Write the three keys and the recommended defaults into the configuration file (REQ-004; `config/agent.toml`)
2. **Phase 2: Budget model and typed error contract** (rows 7-8)
   - [ ] Define the budget categories, the reduction order, the protected set, the fail-closed conditions, and the aggregate-only evaluation result (REQ-001, REQ-002, REQ-003, REQ-010; `scripts/agent/context_budget.py`)
   - [ ] Define the typed error as the subsystem domain exception with aggregate-only diagnostic fields and carry it on the turn result (REQ-003, REQ-010; `scripts/agent/turn_result.py`)
3. **Phase 3: Contract ownership and enforcement** (rows 9-11)
   - [ ] Map the enforcement outcome to the typed error and return the safe aggregate metadata (REQ-003, REQ-007; `scripts/agent/llm_turn_executor.py`)
   - [ ] Enforce the limit immediately before `llm.stream()` at both call sites, recalculate after each reduction and on retry, and add no fallback behavior (REQ-006, REQ-007, REQ-008; `scripts/agent/llm_turn_runner.py`)
   - [ ] Make the exact-tokenizer path fail closed for budget decisions and keep the estimate path display-only (REQ-003, REQ-006, REQ-010; `scripts/shared/token_counter.py`)
4. **Phase 4: Reduction stages** (rows 12-15)
   - [ ] Trim low-ranked Episodic Memory by score within the budget (REQ-002, REQ-006; `scripts/agent/memory/injection.py`)
   - [ ] Apply the low-ranked Repository Context stage and keep the exclusion reason codes for display (REQ-002, REQ-009; `scripts/agent/repository_context/selector.py`)
   - [ ] Apply the old-history stage and recalculate the post-reduction counts after each compression or truncation (REQ-002, REQ-006; `scripts/agent/history.py`)
   - [ ] Expose the ordered reduction candidates so the history stage is deterministic (REQ-002; `scripts/agent/history_selection_policy.py`)
5. **Phase 5: Diagnostics** (rows 16-22)
   - [ ] Extend the display model with reserve, margin and per-category percentages (REQ-009; `scripts/agent/services/models.py`)
   - [ ] Build the extended budget view from the model's effective values and aggregate the Memory fields (REQ-009; `scripts/agent/services/context_view.py`)
   - [ ] Add the aggregate Memory rows for extraction, prune, search mode, retention and consistency (REQ-009; `scripts/agent/commands/memory_status.py`)
   - [ ] Persist the budget and reduction reasons as aggregate-only diagnostic content through the existing sensitive-field filter (REQ-009, REQ-010; `scripts/agent/diagnostic_store.py`)
   - [ ] Extend `/stats` with Repository Context state and the aggregate Memory rows (REQ-009; `scripts/agent/commands/cmd_config_stats.py`)
   - [ ] Extend `/context` with tokens and percentages per category plus reserve and margin (REQ-009; `scripts/agent/commands/cmd_context.py`)
   - [ ] Extend `/debug verbose` with the safe selection, exclusion, scope, duplicate, fallback and budget reasons (REQ-009, REQ-010; `scripts/agent/commands/cmd_debug.py`)
6. **Phase 6: Tests** (no new target rows: `tests/agent/test_config_effective_snapshot.py` is row 4 and is executed in Phase 1; the test modules below are test work, not target rows)
   - [ ] Write the reduction-stage, mandatory-overflow, tokenizer-failure and model-limit-failure tests, and the test proving no oversized request reaches the LLM client, in the new module `tests/agent/test_context_budget.py` (REQ-002, REQ-003, REQ-006, REQ-007, REQ-010)
   - [ ] Write the Episodic Memory budget-trimming tests in the new module `tests/agent/memory/test_injection.py` (REQ-002, REQ-006)
   - [ ] Extend the existing tests for the enforcement point, the contract mapping, the tokenizer fail-closed path, the reduced stages, the display model and the three commands (REQ-003, REQ-005, REQ-007, REQ-009; `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_llm_turn_executor.py`, `tests/shared/test_token_counter.py`, `tests/agent/test_history_manager.py`, `tests/agent/test_history_selection_policy.py`, `tests/agent/repository_context/test_selector.py`, `tests/agent/commands/test_memory_status.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_debug.py`, `tests/agent/services/test_config_reload_parity.py` (the drift guard at `:558` requires the three new entries to join a row group)
7. **Phase 7: Governance closure, generated references, and deployment hand-off** (row 23)
   - [ ] Run `uv run python tools/generate_reference_table.py --check` for the `agent` domain and refresh the generated block if it drifted; no hand-edit of a generated block (ADR-015 INV-01; REQ-010)
   - [ ] Remove `SHARED-007` only after the contract, implementation and tests pass, with the evidence recorded (REQ-011, AC-5; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change must be committed and pushed first, and deploying is the user's decision with an approval gate; `config/agent.toml` already has its `cp` line in `deploy.sh` (REQ-004; `config/agent.toml`)

### Release units
**Unit**: Configuration contract | **Phases**: 1 | **Reason**: the recorded-inventory test changes only when both the typed fields and the configuration keys exist, so its row cannot be validated alone.

**Unit**: Contract and enforcement | **Phases**: 2, 3 | **Reason**: the enforcement helper raises the typed error defined in the same phase group, and the executor mapping cannot be validated before the helper exists.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Unit | `uv run pytest tests/agent/test_config_dataclasses.py` | New fields validate, and the automatic-value semantics resolve from the window |
| `scripts/agent/services/config_validators.py` | Unit | `uv run pytest tests/agent/services/test_typed_validators.py` | Cap, minimum and positive-value rules are enforced; no zero-as-disabled overload |
| `scripts/agent/services/config_field_registry.py` | Unit + integration | `uv run pytest tests/agent/services/test_config_reload_parity.py tests/agent/test_config_effective_snapshot.py -m integration` | The three keys appear in the registry and the recorded inventory matches the updated constants |
| `scripts/agent/context_budget.py` | Unit | `uv run pytest tests/agent/test_context_budget.py` | Reduction order and protected set are deterministic; fail-closed conditions raise the typed error; the model exposes no content field |
| `scripts/agent/turn_result.py` | Unit | `uv run pytest tests/agent/test_llm_turn_executor.py` | The typed error is carried on the result with aggregate fields only, and no existing construction site changes |
| `scripts/agent/llm_turn_runner.py` | Unit + integration | `uv run pytest tests/agent/test_llm_turn_runner.py` | No oversized payload reaches `llm.stream()`; recalculation occurs after each reduction and on retry; no fallback path is added |
| `scripts/shared/token_counter.py` | Unit | `uv run pytest tests/shared/test_token_counter.py` | Empty or unreachable tokenizer fails closed for a budget decision; the estimate path stays display-only |
| `scripts/agent/memory/injection.py`, `scripts/agent/repository_context/selector.py`, `scripts/agent/history.py`, `scripts/agent/history_selection_policy.py` | Unit | `uv run pytest tests/agent/memory/test_injection.py tests/agent/repository_context/test_selector.py tests/agent/test_history_manager.py tests/agent/test_history_selection_policy.py` | Each stage reduces only optional categories; mandatory content is never removed; reason codes are produced for display |
| `scripts/agent/services/models.py`, `scripts/agent/services/context_view.py`, `scripts/agent/commands/memory_status.py`, `scripts/agent/diagnostic_store.py` | Unit + security | `uv run pytest tests/agent/commands/test_memory_status.py tests/agent/test_diagnostic_store_security.py` | Aggregate-only output; FTS-only degraded mode is recorded; no Episodic content or ID appears |
| `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/cmd_debug.py` | Unit | `uv run pytest tests/agent/commands/test_agent_cmd_config.py tests/agent/commands/test_agent_cmd_context.py tests/agent/commands/test_cmd_debug.py` | `/stats`, `/context` and `/debug verbose` report the required rows without `/memory` |
| All target files | Full sequence | `uv run python tools/run_validation_gates.py --full` | ruff, mypy, lint-imports, ast-grep, vulture, module-size gate, generated-reference check, diff-cover (>=90%) and the full test suite pass; `bandit` is expected to keep reporting the 4 pre-existing Medium findings at HEAD, so the gate's exit code stays 1 until those are handled separately — no new finding may appear in a target file |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Manual + gate | `uv run python tools/check_docs_content_policy.py --strict`, then `uv run python tools/run_validation_gates.py` | `SHARED-007` is removed with evidence recorded, and the docs policy check passes |

## Risks
- **Risk**: the estimate path becomes the only counting source when `tokenize_url` is empty, so a budget decision could be made on an estimate → **Mitigation**: `scripts/shared/token_counter.py` fails closed for budget decisions and the estimate path is restricted to display; a test asserts that a rejection is never produced from an estimate (REQ-003, REQ-006).
- **Risk**: the recorded configuration inventory changes and the integration test fails when the new keys are added → **Mitigation**: the test is a target row in Phase 1 and is updated with the keys, per the predictable fallout check.
- **Risk**: the module-size gate is exceeded by growth in `scripts/agent/history.py` (23,115 B) or `scripts/agent/context.py` (21,082 B) → **Mitigation**: the budget logic is placed in the new `scripts/agent/context_budget.py` module; if a target file grows past the headroom, the implementation phase splits it with `tools/check_module_size.py` and `split_module_nodes.py`.
- **Risk**: a new error kind is reported through `error_kind`, and operator views or dashboards that enumerate known kinds could show an unexpected value → **Mitigation**: no enumeration test exists for `error_kind` values; the error follows the existing domain-exception convention and the aggregate fields are documented before the diagnostic rows are written.
- **Risk**: diagnostics could leak prohibited content (repository text, Episodic contents, secrets, personal data, raw tool results) → **Mitigation**: the budget model is data-only and the display and storage paths carry aggregate counts and reason codes only, with secret-safety tests in `tests/agent/test_diagnostic_store_security.py` and `tests/agent/commands/test_memory_status.py` (REQ-010).
- **Risk**: the amem002 deployment hand-off row is still `Pending`, so the deployed service may not reflect the Repository Context state the diagnostics report → **Mitigation**: recorded as UNK-06, non-blocking; the deploy step in Phase 7 is a hand-off with an approval gate and is the user's decision.
- **Risk**: recalculation on retry can re-reduce the same payload repeatedly, changing the reduction outcome between attempts and making the operator view inconsistent → **Mitigation**: the reduction order is deterministic and no cached budget state survives an attempt; the retry-recalculation test asserts the same outcome for identical input.
- **Risk**: the maintainer has not confirmed the recommended defaults (UNK-02), so writing them into `config/agent.toml` could encode unconfirmed values → **Mitigation**: the values stay as the plan's recommendation until confirmation, and no concrete default values are written in prose (amem009 owns the documentation).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: configuration contract — rows 1 to 6 | Completed | — | 20261204-152311 | Procedures generated (20261204-102028) |
| 2 | Phase 2: budget model and typed error contract — rows 7 to 8 | Completed | — | 20261204-152311 | Procedures generated (20261204-102028) |
| 3 | Phase 3: contract ownership and enforcement — rows 9 to 11 | Completed | — | 20261204-152311 | Procedures generated (20261204-102028) |
| 4 | Phase 4: reduction stages — rows 12 to 15 | Completed | — | 20261204-184458 | Procedures generated (20261204-102028) |
| 5 | Phase 5: diagnostics — rows 16 to 22 | Completed | — | 20261204-184458 | Procedures generated (20261204-102028) |
| 6 | Phase 6: tests — new modules plus the existing test files (target row 4 is executed in Phase 1) | Completed | — | — | Phase 6 test work is complete: the new modules tests/agent/test_context_budget.py (28 cases) and tests/agent/memory/test_injection.py (14 cases) plus the extended existing modules named by the step. The batch full-suite run closed the phase with 18116 passed and 6 skipped, diff coverage 99 percent over 439 diff lines. |
| 7 | Phase 7: governance closure, generated references, deployment hand-off — row 23 | In Progress | — | — | Deploy is the user's decision; procedures generated (20261204-102028) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261204-102028_01_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261204-102028_02_scripts_agent_services_config_validators.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261204-102028_03_scripts_agent_services_config_field_registry.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261204-102028_04_tests_agent_test_config_effective_snapshot.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261204-102028_05_scripts_agent_config_section_builders.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261204-102028_06_config_agent.toml.md | 1,7 | Procedure | Completed | — | — |
| implementations/20261204-102028_07_scripts_agent_context_budget.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-102028_08_scripts_agent_turn_result.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-102028_09_scripts_agent_llm_turn_executor.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-102028_10_scripts_agent_llm_turn_runner.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-102028_11_scripts_shared_token_counter.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-102028_12_scripts_agent_memory_injection.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-102028_13_scripts_agent_repository_context_selector.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-102028_14_scripts_agent_history.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-102028_15_scripts_agent_history_selection_policy.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-102028_16_scripts_agent_services_models.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-102028_17_scripts_agent_services_context_view.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-102028_18_scripts_agent_commands_memory_status.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-102028_19_scripts_agent_diagnostic_store.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-102028_20_scripts_agent_commands_cmd_config_stats.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-102028_21_scripts_agent_commands_cmd_context.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-102028_22_scripts_agent_commands_cmd_debug.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-102028_23_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261127-085935_amem007_context-budget-diagnostics.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261204-090845
- **Evidence revision**: 363fcbe43356b43a2b787eb19fc72c66df1c926b
- **Related target files**: `scripts/agent/config_dataclasses.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `tests/agent/test_config_effective_snapshot.py`, `scripts/agent/config_section_builders.py`, `config/agent.toml`, `scripts/agent/context_budget.py`, `scripts/agent/turn_result.py`, `scripts/agent/llm_turn_executor.py`, `scripts/agent/llm_turn_runner.py`, `scripts/shared/token_counter.py`, `scripts/agent/memory/injection.py`, `scripts/agent/repository_context/selector.py`, `scripts/agent/history.py`, `scripts/agent/history_selection_policy.py`, `scripts/agent/services/models.py`, `scripts/agent/services/context_view.py`, `scripts/agent/commands/memory_status.py`, `scripts/agent/diagnostic_store.py`, `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/cmd_debug.py`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes — "define all budget categories" | `scripts/agent/context_budget.py` | 2 | AC-1, AC-3 | `tests/agent/test_context_budget.py` | Explicit in issue |
| REQ-002 | Required Changes — "adopt the reduction order"; `scripts/agent/history.py` `_fallback_truncate` and `_drop_candidate_units` show the current order is chronological on the fallback path (checked in Step 2) | `scripts/agent/context_budget.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_context_budget.py` | Explicit in issue |
| REQ-002 | Required Changes — reduction order | `scripts/agent/memory/injection.py` | 4 | AC-2 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes — reduction order; `scripts/agent/repository_context/selector.py` already produces the `_BUDGET` exclusion reason (checked in Step 3) | `scripts/agent/repository_context/selector.py` | 4 | AC-2, AC-4 | `tests/agent/repository_context/test_selector.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes — reduction order | `scripts/agent/history.py` | 4 | AC-2 | `tests/agent/test_history_manager.py` | Explicit in issue |
| REQ-002 | Required Changes — reduction order; the policy module states that importance scores only order the fallback path (checked in Step 2) | `scripts/agent/history_selection_policy.py` | 4 | AC-2 | `tests/agent/test_history_selection_policy.py` | Explicit in issue |
| REQ-003 | Required Changes — fail-closed conditions; Background: `context_budget_exceeded` has no match in the repository (checked in Step 2) | `scripts/agent/context_budget.py` | 2 | AC-1, AC-3 | `tests/agent/test_context_budget.py` | Explicit in issue |
| REQ-003 | Required Changes — the typed error; `scripts/agent/tool_exceptions.py` shows the domain-exception convention (checked in Step 2) | `scripts/agent/turn_result.py` | 2 | AC-3 | `tests/agent/test_llm_turn_executor.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes — mapping in `LlmTurnExecutor` | `scripts/agent/llm_turn_executor.py` | 3 | AC-3 | `tests/agent/test_llm_turn_executor.py` | Explicit in issue |
| REQ-003 | Required Changes — tokenizer failure; `scripts/shared/token_counter.py` warns once and returns an estimate rather than failing (checked in Step 2) | `scripts/shared/token_counter.py` | 3 | AC-1, AC-3, AC-4 | `tests/shared/test_token_counter.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes — configuration; `config/agent.toml` has no window, reserve or margin key (checked in Step 2) | `scripts/agent/config_dataclasses.py` | 1 | AC-2 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-004 | Required Changes — configuration | `scripts/agent/services/config_validators.py` | 1 | AC-2 | `tests/agent/services/test_typed_validators.py` | Explicit in issue |
| REQ-004 | Required Changes — configuration | `config/agent.toml` | 1, 7 | AC-2 | `tests/agent/test_config_effective_snapshot.py` | Explicit in issue |
| REQ-004 | Documentation Impact — no concrete default values in prose; the defaults are unconfirmed (UNK-02) | `scripts/agent/config_dataclasses.py` | 1 | AC-2 | `tests/agent/test_config_dataclasses.py` | Needs confirmation |
| REQ-005 | Required Changes — resolve values at startup or model selection | `scripts/agent/services/config_field_registry.py` | 1 | AC-2 | `tests/agent/services/test_config_reload_parity.py` | Explicit in issue |
| REQ-005 | Required Changes — resolve values at startup | `scripts/agent/config_section_builders.py` | 1 | AC-2 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-005 | Required Changes — model-limit failure; no context-window lookup exists in `scripts/`, `config/` or `docs/23_agent/` (checked in Step 2); the user decision of 2026-12-04 makes it a new key | `scripts/agent/config_dataclasses.py` | 1 | AC-2 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-005 | Predictable fallout check — the recorded inventory pins the registry counts (checked in Step 3) | `tests/agent/test_config_effective_snapshot.py` | 1 | AC-2 | `tests/agent/test_config_effective_snapshot.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes — final-payload assembler and token calculator | `scripts/agent/context_budget.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_context_budget.py` | Explicit in issue |
| REQ-006 | Required Changes — enforcement; `llm.stream()` call sites at `scripts/agent/llm_turn_runner.py:314` and `:374` (checked in Step 3) | `scripts/agent/llm_turn_runner.py` | 3 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes — actual model tokenizer; `tokenize_url` is empty, so the exact path is inactive in this deployment (checked in Step 2) | `scripts/shared/token_counter.py` | 3 | AC-1, AC-4 | `tests/shared/test_token_counter.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes — reduction stages; `scripts/agent/memory/injection.py` caps entry count, not budget (checked in Step 3) | `scripts/agent/memory/injection.py` | 4 | AC-2 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-006 | Required Changes — recalculate after each compression or truncation | `scripts/agent/history.py` | 4 | AC-2 | `tests/agent/test_history_manager.py` | Explicit in issue |
| REQ-007 | Required Changes — enforce the limit directly before the LLM request; AI Implementation Instruction — the single point immediately before `llm.stream()` | `scripts/agent/llm_turn_runner.py` | 3 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-007 | Required Changes — mapping to the typed error in `LlmTurnExecutor` | `scripts/agent/llm_turn_executor.py` | 3 | AC-3 | `tests/agent/test_llm_turn_executor.py` | Explicit in issue |
| REQ-007 | Required Changes — recalculation on retry; `tests/agent/test_llm_turn_runner.py` exists and covers the runner boundary (checked in Step 2) | `scripts/agent/llm_turn_runner.py` | 3, 6 | AC-1 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-008 | Out of Scope and AI Implementation Instruction — no model-switching fallback; no `model_switch` or `fallback_model` symbol exists in `scripts/` (checked in Step 2) | `scripts/agent/llm_turn_runner.py` | 3 | N/A: no acceptance criterion names the absence of a fallback; verified by the enforcement test asserting no fallback path | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes — diagnostics; `/stats`, `/context` and `/debug verbose` already exist and delegate to `scripts/agent/services/context_view.py` (checked in Step 2) | `scripts/agent/services/context_view.py` | 5 | AC-4 | `tests/agent/commands/test_cmd_context_refactor.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes — per-category percentages, reserve and margin; `ContextBudget` has no reserve or margin field (checked in Step 3) | `scripts/agent/services/models.py` | 5 | AC-4 | `tests/agent/commands/test_cmd_context_refactor.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes — Repository Context state and the aggregate Memory rows | `scripts/agent/commands/cmd_config_stats.py` | 5 | AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-009 | Required Changes — per-category tokens, percentages, reserve and margin | `scripts/agent/commands/cmd_context.py` | 5 | AC-4 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-009 | Required Changes — safe selection, exclusion, scope, duplicate, fallback and budget reasons; `scripts/agent/commands/cmd_debug.py` toggles log level only (checked in Step 2) | `scripts/agent/commands/cmd_debug.py` | 5 | AC-4 | `tests/agent/commands/test_cmd_debug.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes — the aggregate Memory rows; `MemoryStatus` has no retention or consistency field (checked in Step 3) | `scripts/agent/commands/memory_status.py` | 5 | AC-4 | `tests/agent/commands/test_memory_status.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes — reason recording; `session_diagnostics` stores encrypted aggregate content and redacts sensitive list fields (checked in Step 3) | `scripts/agent/diagnostic_store.py` | 5 | AC-3, AC-4 | `tests/agent/test_diagnostic_store_security.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes — Repository Context selection outcomes; the selector already produces `_BUDGET` and `_NO_MATCH` codes (checked in Step 3) | `scripts/agent/repository_context/selector.py` | 4 | AC-4 | `tests/agent/repository_context/test_selector.py` | Confirmed by repository evidence |
| REQ-010 | Constraints — no repository text, Episodic contents, secrets, personal data or raw tool results (`skills/DESIGN.md` No secrets in output) | `scripts/agent/context_budget.py` | 2 | AC-3 | `tests/agent/test_context_budget.py` | Explicit in issue |
| REQ-010 | Constraints — the same, applied to the error payload | `scripts/agent/turn_result.py` | 2 | AC-3 | `tests/agent/test_llm_turn_executor.py` | Explicit in issue |
| REQ-010 | Constraints — the same, applied to the count source, which can otherwise carry message text into a request | `scripts/shared/token_counter.py` | 3 | AC-3, AC-4 | `tests/shared/test_token_counter.py` | Derived from confirmed evidence |
| REQ-010 | Constraints — the same, applied to the stored diagnostic record | `scripts/agent/diagnostic_store.py` | 5 | AC-3, AC-4 | `tests/agent/test_diagnostic_store_security.py` | Explicit in issue |
| REQ-010 | Constraints — the same, applied to the displayed diagnostics | `scripts/agent/commands/cmd_debug.py` | 5 | AC-3, AC-4 | `tests/agent/commands/test_cmd_debug.py` | Explicit in issue |
| REQ-010 | Constraints — the same, applied to the aggregate Memory display | `scripts/agent/commands/memory_status.py` | 5 | AC-3, AC-4 | `tests/agent/commands/test_memory_status.py` | Explicit in issue |
| REQ-011 | Constraints and Acceptance Criteria — `SHARED-007` must not be closed until the contract, implementation and tests are complete; the entry is present with `Status: open` (checked in Step 2) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 7 | AC-5 | `uv run python tools/check_docs_content_policy.py --strict` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261204-102028 -->
