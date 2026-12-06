# Plan — Supply the exact token count to the Repository Context selection stage from its production caller

## Goal
- Define the exact-token supply path for the Repository Context selection stage so the fill stage can decide on a production turn, and restore the caller-path test coverage for the appended reference block.

## Priority
High

## Scope
- **In-Scope**: the package public-API entry point the caller needs to identify the candidate set (`rank_sections`), the caller-side measurement of one exact count per candidate section and the read-only lookup handed to `select()`, the caller's fail-closed path when the tokenizer is unavailable, the caller-path assertions for the appended block, the caller module documentation of the per-turn cost, the caller-path test fixtures, and the prose documentation of the supply path and its failure behavior.
- **Out-of-Scope**: the ranking algorithm, the top-k cutoff and score floor, framing, and persistence; the display rows (`scripts/agent/services/models.py`, `scripts/agent/services/context_view.py`, `scripts/agent/diagnostic_store.py`, and the three commands), so the caller path keeps no-injection-only failure behavior and does not surface a tokenizer reason in `/debug verbose`; the memory stage's supply path; any change to `scripts/agent/repository_context/selector.py` (the callback shape stays as implemented); any configuration change, including a candidate-count bound; the pinned import list in `tests/agent/repository_context/test_selector.py`, which stays authoritative and unmodified.
- **Dependencies**: the amem007 Context Budget diagnostics plan, whose rows 11 and 13 (the fail-closed tokenizer path and the selector stage) are `Completed`; only its Phase 7 (governance closure, generated references, deployment hand-off) is `In Progress` and does not gate this Plan (see Unknowns UNK-05). Nothing in that plan depends on this Plan.
  - **Depends on**: N/A: no blocking Plan or Issue dependency; the amem007 work this Issue depends on is already implemented.

## Background
Source: the source Issue, verified against current source in Step 2 of this cycle.

- `scripts/agent/repository_context/selector.py` carries the low-ranked Repository Context reduction stage. Its fill stage decides only on an exact token count passed as the `exact_count` callback, because the amem007 plan makes the length-estimate path display-only (`REQ-006` of that plan). Without the callback the stage selects nothing and records `exact-count-unavailable` in the same `stage:count` shape as `no-match` and `budget` (`scripts/agent/repository_context/selector.py:48,126-127,164`).
- The amem007 plan's `Implementation Target Files` table had no row for the caller, so the supply path was never defined there; the executed procedure is `implementations/done/20261204-102028_13_scripts_agent_repository_context_selector.py.md`.
- The exact-token path is asynchronous: `get_exact_token_count()` at `scripts/shared/token_counter.py:196` needs `tokenize_url`, an `httpx.AsyncClient`, a timeout, and a caller-supplied reason, and raises `TokenizerUnavailableError`; `select()` is synchronous.

## Problem
The only production caller calls `select(snapshot, line, budget)` with no callback at `scripts/agent/conversation_state_manager.py:171` (the Issue cites `:207`; the current line is 171), so the stage fails closed on every turn: nothing is selected and no block is appended. Three cases in `tests/agent/test_conversation_state_manager.py` assert that outcome (lines 100, 120, 184) and the appended-block shape on the caller path has no caller-path coverage; the file's docstring also cites `issues/20261204-153744_amem012_selector-exact-count-supply.md`, which does not exist, while this Issue is `issues/done/20261204-154038_amem012_selector-exact-count-supply.md` (archived after this Plan's `Evidence revision`; content unchanged, so the claims it backs still hold). The citation must use the archived path, the form `tools/check_test_taxonomy.py` accepts.

The caller cannot bridge the async measurement and the synchronous callback without a decision on where the counts are measured. That decision is recorded below and is the basis of this Plan.

## Reason for Change
A documented reduction stage is inactive in production and its failure mode is silent: diagnostics show `exact-count-unavailable` on every turn, so the operator sees a stage that never decides. This is also the only place where the amem007 estimate-versus-exact boundary cannot be validated end to end.

## Implementation Intent
Make the caller the measurement owner: it identifies the candidate sections through the package public API, measures each candidate once with the exact tokenizer, and hands `select()` a read-only lookup that returns the already-measured count. `selector.py` stays decision-only and unchanged, the copy-on-record behavior for the per-turn counters stays, and the absent-callback branch stays the characterized fail-closed behavior of the stage.

## Requirements
- `REQ-001`: Define the supply path as caller-owned: the caller measures the exact count for each candidate section — one tokenizer request per candidate per turn — and hands `select()` a read-only lookup keyed by `SnapshotSection.content_hash`; the stage performs no measurement of its own.
- `REQ-002`: Give the caller a way to identify the candidate set through the package public API by re-exporting `rank_sections` from `scripts/agent/repository_context/__init__.py`, so no consumer imports an internal package module directly.
- `REQ-003`: Assert the new public entry point in the package public-API test, so the re-export surface is verified rather than assumed.
- `REQ-004`: Keep the no-callback branch fail closed and asserted: when `tokenize_url` is empty, the shared HTTP client is unavailable, or the endpoint raises `TokenizerUnavailableError`, the caller reaches `select()` with no callback so the stage still names itself `exact-count-unavailable`, nothing is selected, and nothing is appended.
- `REQ-005`: Restore the caller-path assertions for the appended block: role, trusted source key, block prefix, and that injected content does not accumulate across turns.
- `REQ-006`: State the per-turn cost of the chosen path in the caller's module documentation, and record the supply path and the tokenizer-unavailable failure behavior in the prose documentation.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8b: all 5 rows `Verified`, row order matches the
implementation sequence, `audit_plan_target_paths.py` reports no missing path).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repository_context/__init__.py` | Modify | Add `rank_sections` to the re-export surface and to `__all__`, and name the ranking entry point in the module docstring, which currently lists only the snapshot types, the candidate-build and swap entry point, the selection entry point, the framing entry point, and the aggregate-counter accessor | REQ-002 / AC-2 | 1,659 B; the file is a re-export surface only and already imports `select` from `agent.repository_context.selector`, so a `rank_sections` import stays inside the package and `shared` (the layer contract in `.importlinter`); consumers must import the package, not its modules (Decision D1, quoted in the module docstring) (checked in Step 3) | `tests/agent/repository_context/test_loader.py` | Verified |
| `tests/agent/repository_context/test_loader.py` | Modify | `test_the_public_api_exposes_the_entry_points` pins the entry points as `build_candidate`, `swap`, `select`, `frame`; it must gain `rank_sections` so the new export is asserted | REQ-003 / AC-3 | Assertion at `tests/agent/repository_context/test_loader.py:482-490`; the same file's `test_no_consumer_imports_a_package_module_directly` (`:461`, `pytest.mark.repo_scan`) forbids a consumer importing `agent.repository_context.<module>` directly, which is why the caller cannot read ranking through an internal module (checked in Step 3) | N/A: this file is the test file itself | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify | Implement the supply path in the caller's turn step: resolve the candidate set through the package public API, measure each candidate once with the exact tokenizer, pass the read-only lookup to `select()`, keep the fail-closed path that calls `select()` with no callback, and state the per-turn cost in the module docstring | REQ-001, REQ-004, REQ-006 / AC-1, AC-4, AC-6 | `select(snapshot, line, budget)` is called at `scripts/agent/conversation_state_manager.py:171` with no callback; the module is 10,450 B, inside the 32,768 B gate, so growth does not need a split row; it can reach `ctx.services_required.http` and `ctx.cfg.llm.tokenize_url`, which `scripts/agent/llm_turn_runner.py:280` already uses, and `REASON_TOKENIZER_FAILURE` is defined at `scripts/agent/context_budget.py:108` (checked in Step 3) | `tests/agent/test_conversation_state_manager.py` | Verified |
| `tests/agent/test_conversation_state_manager.py` | Modify | Add the caller-path cases: the supplied lookup, the fail-closed cases, and the appended-block shape; extend the stub fixtures, which currently expose no `http` and no `tokenize_url` (`_config` sets only `context_token_limit`, `_StubCtx.services` only `repository_context`); correct the stale Issue citation to the archived path `issues/done/20261204-154038_amem012_selector-exact-count-supply.md` and the docstring statement that the caller supplies no callback | REQ-004, REQ-005 / AC-4, AC-5 | Cases at `tests/agent/test_conversation_state_manager.py:100,120,184` assert the fail-closed outcome (`exclusion_reasons == ("no-match:2", "exact-count-unavailable:1")`, empty history); no caller-path appended-block case exists; the docstring at `:13` cites `issues/20261204-153744_amem012_selector-exact-count-supply.md`, which does not exist (checked in Step 2) | N/A: this file is the test file itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | The Repository Context section must state that the fill stage now receives exact counts from the caller, the per-turn request cost, and the fail-closed behavior when the tokenizer is unavailable | REQ-006 / AC-6 | The section (`docs/23_agent/agent_11_01_memory-overview-and-modes.md:40-48`) documents the stage as the reduction step named by `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md:43` ("The full definition is in agent_11_01"), and currently says nothing about where the exact count comes from (checked in Step 3) | N/A: documentation, verified by `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_docs_quality.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repository_context/selector.py` | The decision-only contract and the characterized fail-closed branch (`exact_count` optional, `_EXACT_COUNT_UNAVAILABLE`) that must stay unchanged | REQ-004; target row `scripts/agent/conversation_state_manager.py` |
| `tests/agent/repository_context/test_selector.py` | The pinned module list asserted by `TestModuleBoundary.test_the_module_reads_no_file_and_persists_nothing` stays authoritative; no new import is allowed in the selector | REQ-001, REQ-004 (constraint recorded in Scope and Risks) |
| `scripts/shared/token_counter.py` | The `get_exact_token_count()` contract the caller calls and the `TokenizerUnavailableError` fail-closed behavior | REQ-001, REQ-004 |
| `scripts/agent/repository_context/models.py` | `SnapshotSection.content_hash` is the lookup key the caller uses | REQ-001 |
| `scripts/agent/context_budget.py` | `REASON_TOKENIZER_FAILURE` is the fail-closed reason code the caller supplies to the leaf tokenizer module | REQ-004 |
| `tests/agent/test_import_smoke.py` | Pins that the top-level `agent` package does not re-export `ConversationStateManager`; the new export must stay inside `agent.repository_context` | REQ-002 |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Generated reference domain; the `rank_sections` row already exists at line 79 and the generator skips `__init__.py` files and private names, so the export adds no generated row | REQ-006 / AC-6 |
| `config/agent.toml` | `tokenize_url = ""` (line 113) and `repository_context_max_files = 0` (line 153; corrected in Step 3a, the Plan said 116) record that the exact path is inactive in this deployment and that the candidate count is uncapped; the file is not modified by this Plan | REQ-001, REQ-006 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Known Issues format for the Area: Agent inventory, per the `docs/00_index.md` task mapping; no entry for this supply path exists at HEAD | REQ-006, Unknowns UNK-01 |
| `.importlinter` | The declared layer contract that permits `agent → shared` and forbids the selector's forbidden imports | REQ-001, REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-003): On a turn with the section enabled, a configured budget, and an available tokenizer, the stage receives exact counts for every candidate section, selects the candidates that fit in rank order, and the caller appends the framed block.
- `AC-2` (REQ-002): `agent.repository_context` exposes `rank_sections` through its public surface, and no module imports an internal package module directly (`tests/agent/repository_context/test_loader.py`, `pytest.mark.repo_scan`, passes).
- `AC-3` (REQ-003): the public-API entry-point test includes `rank_sections` and passes.
- `AC-4` (REQ-004): without exact counts — absent callback, empty `tokenize_url`, unavailable shared HTTP client, or `TokenizerUnavailableError` — nothing is selected, nothing is appended, and the stage still records `exact-count-unavailable`.
- `AC-5` (REQ-005): the caller-path tests assert the appended message role, the trusted source key, the block prefix, and that injected content does not accumulate across turns.
- `AC-6` (REQ-006): the caller's module docstring states the per-turn cost, and the named documentation records the supply path and the failure behavior; `uv run python tools/generate_reference_table.py --check` reports no drift.
- `AC-7` (REQ-004): exclusion reasons remain `stage:count` pairs and no content excerpt reaches a diagnostic path.

## Tests
- `T-1` (REQ-001, REQ-003, AC-1, AC-3): unit test in `tests/agent/test_conversation_state_manager.py` — caller path with a stubbed tokenizer, one request per candidate section, and the lookup returns only the measured counts; asserts that the stage performs no measurement of its own.
- `T-2` (REQ-004, AC-4, AC-7): unit cases in `tests/agent/test_conversation_state_manager.py` — the fail-closed outcomes for the absent callback, an empty `tokenize_url`, and a raising tokenizer; the existing three assertions (`:100`, `:120`, `:184`) keep the recorded counters, so the fail-closed path must still reach `select()` with no callback.
- `T-3` (REQ-005, AC-5): unit case for the appended block shape on the caller path — role, trusted source key, block prefix, and no accumulation across turns.
- `T-4` (REQ-001, REQ-005, AC-1, AC-5): integration case, one turn through the caller with the tokenizer stubbed, asserting the block content shape and that the counters are recorded on the copy the selector returns.
- `T-5` (REQ-002, REQ-003, AC-2, AC-3): the package public-API assertion, extended with `rank_sections`, plus the no-direct-internal-import scan.
- `T-6` (REQ-004, AC-4, AC-7): `tests/agent/repository_context/test_selector.py` runs unchanged as the characterization guard of the stage's decision-only shape and pinned import contract.

## Documentation Impact
Yes, one documentation file is modified, driven by `REQ-006`: per `docs/00_index.md`'s "Document References by Task" table (Domain specs, Agent), the prose that carries the Repository Context definition is `docs/23_agent/agent_11_01_memory-overview-and-modes.md` (target row 5), which must state the supply path, the per-turn cost, and the fail-closed behavior when the tokenizer is unavailable. The Known Issues entry the Issue requested for the open supply path is not a target row: no Area: Agent entry for it exists at HEAD, and this Plan closes the open condition it described (Unknowns UNK-01). Generated reference blocks stay in sync without change: the generator skips `__init__.py` and private names, so the new export and any private caller helper add no row, and `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD.

## Assumptions
- The owner decision recorded in this cycle governs the design: per-candidate measurement by the caller, delivered as a synchronous read-only lookup; the cost is accepted; the caller's failure behavior is no injection only, and `/debug verbose` surfacing stays out of scope with the display rows.
- Ranking is deterministic for the same snapshot and query, so the caller's ranking and the ranking `select()` performs again produce the same candidate set; the duplicate ranking costs CPU only, not tokenizer requests.
- `content_hash` is stable within a turn, so it is a safe lookup key.
- The lookup is read-only and performs no measurement; the stage stays decision-only.
- The caller keeps the default tokenizer timeout (`scripts/shared/token_counter.py:196` default `3.0`), as `scripts/agent/llm_turn_runner.py` already does, so no configuration key is added.
- `deploy/deploy.sh` rsyncs `scripts/` wholesale and does not copy `docs/`, so no `cp` line changes.
- The overlap with the amem007 plan is compatible: it is already `Frozen` and completed for the rows this Plan builds on.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? |
|---|---|---|---|---|
| UNK-01 | Whether a transient Known Issues entry for the open supply path is required in the Area: Agent inventory | No entry exists at HEAD in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, and the Issue asked for one while the path was open; this Plan closes the condition | Owner decision at implementation time; if the entry is wanted, add a documentation row and record it there | False |
| UNK-02 | Whether the per-candidate cost needs an operational bound, since `config/agent.toml` `repository_context_max_files = 0` disables the candidate cap | No recorded decision states a bound; the owner accepted the per-candidate cost without one | Owner decision; a bound would add configuration rows, so this Plan does not add them | False |
| UNK-03 | Whether the caller path should surface the tokenizer-unavailable reason in `/debug verbose` | Resolved as out of scope by the owner decision recorded in this cycle, which keeps no-injection-only behavior; the display rows stay excluded | No action in this Plan; the display rows' own plan owns it | False |
| UNK-04 | The consumer scan's testmon category lists `tests/agent/test_memory_injection_recovery.py`, which does not exist at HEAD | `.testmondata` is 2.1 days old and reports a stale entry for a deleted file | Re-run `uv run python tools/scan_change_consumers.py --seed rank_sections` after a testmon refresh; guidance only, not a gate | False |
| UNK-05 | The amem007 plan's Phase 7 (governance closure, generated references, deployment hand-off) is still `In Progress` | Read from `plans/done/20261204-090845_amem007_context-budget-diagnostics.md` in Step 6 | Does not gate this Plan: its rows 11 and 13 are `Completed`; deploy is the user's decision | False |

## Affected areas
Populated from `tools/fill_affected_areas.py`; `Blast Radius` from the Step 5 dependency graphing.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repository_context/__init__.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/repository_context/test_loader.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | Medium | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_conversation_state_manager.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design

### Owner decision (the Issue's open design choice, recorded in this cycle)

- Decision D1 of the package: consumers import the package, not its internal modules, so the caller cannot read ranking through `agent.repository_context.selector` directly. The Issue left two options: the caller measures per candidate and passes a lookup, or the enforcement point that already counts per category provides the counts. `scripts/agent/llm_turn_runner._measure_payload()` counts per category group with a single `POST` per group, and `scripts/shared/token_counter._fetch_token_count()` accepts one serialized payload only, so a category-group measurement cannot yield per-section counts; the batched option is not available without changing the tokenizer endpoint contract. The owner chose the caller-side per-candidate path, with these consequences:
  - `select()` keeps its current signature, so `scripts/agent/repository_context/selector.py` and `tests/agent/repository_context/test_selector.py` are not modification targets, and the pinned import list stays authoritative.
  - The caller must know the candidate set before it measures, which requires `rank_sections` on the package public surface (target row 1). The alternative — measuring every snapshot section instead of the candidates — was rejected because it costs more requests per turn than the accepted model; the alternative of changing `select()` to an async callback or a prepared count map was rejected because it is a public-API shape change that would require the generated reference domain and the pinned test to change.
  - Cost: one tokenizer request per candidate section per turn, accepted. With `repository_context_max_files = 0` the candidate count is uncapped, so the operator bounds it through the configured source list (Unknowns UNK-02).
  - Lookup key: `SnapshotSection.content_hash`, since `select()` passes `section.content` to the callback and the hash is the stable identity of that content.
  - Failure behavior: no injection only. The caller keeps its existing failure boundary, and the fail-closed path must reach `select()` with no callback so the stage still names itself `exact-count-unavailable` and the recorded counters stay as the three existing cases assert.

### Consumer scan (`tools/scan_change_consumers.py --seed rank_sections --seed _inject_repository_reference --seed ConversationStateManager`)

- `scripts/agent/repository_context/selector.py` → target row: reference row, no modification.
- `docs/23_agent/agent_14_reference-api-subpackages-generated.md` → reference row; the generator skips `__init__.py` files, so the export adds no generated row.
- `tests/agent/repository_context/test_selector.py` → reference row; `tests/agent/test_conversation_state_manager.py` → target row.
- `tests/agent/test_memory_injection_recovery.py` → not affected: the file does not exist at HEAD (stale testmon entry, Unknowns UNK-04).
- `tests/agent/repository_context/test_loader.py` → target row: the public-API assertion must gain `rank_sections`; the repo_scan test that forbids direct internal-module imports is the reason the export is required.
- `scripts/agent/orchestrator.py`, `scripts/agent/workflow_engine_adapter.py` → not affected: the caller's constructor and method signatures do not change; only the body of `_inject_repository_reference()` changes.
- `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_resource_shutdown_coordinator.py` → not affected: they construct `ConversationStateManager` and do not exercise the repository-context step.
- `tests/agent/test_import_smoke.py` → reference row: the pinned `_REMOVED_REEXPORTS` list covers the top-level `agent` package, not `agent.repository_context`, so a subpackage export does not change it.
- `docs/10_adr/adr_01_index.md` and `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` → not affected: the ADR-cited tests (`tests/agent/test_orchestrator.py`) cover workflow-engine and executor ownership, not the selection stage; `check_adr_preservation.py` compares against HEAD and no ADR text is edited by this Plan.

### Predictable fallout check

- Module size: `scripts/agent/conversation_state_manager.py` is 10,450 B against the 32,768 B gate, so growth needs no split row; `scripts/agent/repository_context/__init__.py` is 1,659 B.
- Skill size: no covered instruction file gains text.
- Pinned counts: `tests/agent/repository_context/test_selector.py` pins the selector's module list, which does not change; `tests/agent/test_import_smoke.py` pins the top-level `agent` re-exports, which do not change; the only pinned inventory this Plan changes is the public-API entry-point list in `tests/agent/repository_context/test_loader.py` (target row 2).
- Tool inventory: no `tools/*.py` is added or removed.
- Generated blocks: `docs/23_agent/agent_14_reference-api-subpackages-generated.md` and `docs/23_agent/agent_13_reference-api-generated.md` show no drift at HEAD (`uv run python tools/generate_reference_table.py --check`); the generator skips `__init__.py` files and `_`-prefixed names, so neither the export nor a private caller helper changes a generated row.

### Architecture analysis (Path B)

- Import layer contract: `agent → shared` is permitted; `shared` is a leaf. `.importlinter` has no contract naming `agent.repository_context`, so the package boundary is enforced by `tests/agent/repository_context/test_loader.py`, not by an import-linter contract. `uv run lint-imports` at HEAD: 10 contracts kept, 0 broken.
- The caller's current fan-out is 7 modules (`agent.bg_task_monitor`, `agent.context`, `agent.diagnostic_store`, `agent.message_schema`, `agent.repository_context`, `shared.runtime_paths`, `shared.types`); the plan adds `agent.constants`-layer access through `agent.context_budget` for the reason code and `shared.token_counter`, both inside the permitted direction.
- Dependency graphing: `agent.repository_context` fan-in 4, fan-out 4; `agent.conversation_state_manager` fan-in 2, fan-out 7; no cycle touches either (`uv run python tools/scan_import_graph.py agent.repository_context agent.conversation_state_manager`). Path caller → package → selector is the only route, which is why the export is required. Centrality is highest at `agent.conversation_state_manager` (0.64) and `agent.repository_context` (0.45), so the two Medium blast-radius rows are the package surface and the caller.
- `pydeps` confirms the package cluster is 4 modules (`__init__`, `framing`, `loader`, `selector`) with no cycle: `uv run pydeps --no-output --show-deps --show-cycles --max-bacon 2 --noise-level 1 scripts/agent/repository_context/__init__.py` reports `agent.repository_context` importing its three modules and no cycles (`pyan3` and `universal-ctags` are not installed on this host, so the alternative cross-file symbol graph is recorded as `N/A`).
- Files that require changes: the 5 rows of `Implementation Target Files`. No other file is a modification target.

### Historical analysis

- Churn (30d) and Bus Factor per target file are recorded in `Affected areas` from `uv run python tools/fill_affected_areas.py`; every target file is held by one author (Bus Factor High), and the package surface is the highest-churn of the five, so its change is the riskiest to touch.
- `radon cc` at HEAD: `scripts/agent/conversation_state_manager.py` is grade A except `_inject_repository_reference()` at B (7); `tests/agent/test_conversation_state_manager.py` is grade A except two B cases (9 and 6). The caller change adds measurement to a B(7) method, so the implementation phase must keep it at grade B or extract the measurement into a private helper that keeps the method at its current complexity.

### Validation quality baseline (Step 5, run at HEAD)

- `radon cc` per Python target file: recorded above; no grade worse than B.
- `vulture scripts/ --min-confidence 80`: 11 findings, none in a target file.
- `bandit -r scripts/ -c pyproject.toml`: 43 low, 4 medium, 0 high; the restricted run over the two Python target source files reports 2 low findings, none Medium. The `bandit` gate fails at HEAD as recorded in the amem007 plan, so this Plan must not introduce new findings.
- `diff-cover`: total line coverage 96% (`33076` statements, `1205` missed) at HEAD, above the 90% threshold in `rules/toolchain.md` section 7; no changed lines at the baseline, so the Plan keeps the threshold and requires the new lines to be covered at or above 90%.
- Full-suite baseline at HEAD: 1 failed, 17604 passed, 4 skipped (`-n logical`, markers `not integration and not production_paths_allowed and not repo_scan`); the failure is the baselined `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry`, owned by the amem010 issue recorded in `tools/known_test_failures_baseline.txt`. No new failure may be introduced.
- Operational dependency inspection (run at HEAD): `pip-audit` is not installed on this host, so the vulnerability check is recorded as `N/A: tool not available`; no dependency upgrade is planned. No persisted SQLite schema, DDL, or migration is touched, so `rules/persisted-schema-change.md` does not apply; `fuser` over `/opt/llm/db/*.sqlite` reports only `eventbus.sqlite` held by a running service process (PID 2733253), and this Plan adds no DB access path, so no lock contention is introduced. Listening-socket check: `ss -ltnH` shows no tokenizer endpoint — the only service sockets are `127.0.0.1:8015` and two loopback development ports; `config/agent.toml:113` has `tokenize_url = ""`, so the exact-token path has no service dependency in this deployment and stays fail closed until an endpoint is configured.
- Tool availability: `radon`, `vulture`, `bandit`, `diff-cover`, `ast-grep`, `lint-imports`, `networkx`, `pydeps` available; `pyan3`, `universal-ctags`, `pip-audit`, `git-fame` not available (`N/A`; churn and bus factor were taken from `git log --name-only --since=30.days` instead of `git-fame`).

## Implementation steps

1. **Phase 1: Package public API entry point**
   - [ ] Add `rank_sections` to the re-export surface, `__all__`, and the module docstring entry list (REQ-002; `scripts/agent/repository_context/__init__.py`)
   - [ ] Extend the public-API entry-point assertion with `rank_sections` (REQ-003; `tests/agent/repository_context/test_loader.py`)
2. **Phase 2: Caller supply path**
   - [ ] Measure each candidate section with the exact tokenizer, build the `content_hash` lookup, and pass it to `select()`; keep the no-callback fail-closed path that still reaches `select()` so the stage names itself (REQ-001, REQ-004; `scripts/agent/conversation_state_manager.py`)
   - [ ] State the per-turn cost and the tokenizer-unavailable behavior in the module docstring (REQ-006; `scripts/agent/conversation_state_manager.py`)
3. **Phase 3: Caller-path tests**
   - [ ] Extend the stub fixtures with `http` and `tokenize_url`, add the supplied-lookup case, the fail-closed cases, the appended-block shape, and the one-turn integration case; correct the stale Issue citation and the docstring statement (REQ-004, REQ-005; `tests/agent/test_conversation_state_manager.py`)
4. **Phase 4: Documentation**
   - [ ] Record the supply path, the per-turn cost, and the fail-closed behavior in the Repository Context section (REQ-006; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`)
5. **Phase 5: Deployment & verification**
   - [ ] Run the validation sequence of `rules/toolchain.md` on the changed files, `uv run lint-imports`, and `uv run python tools/generate_reference_table.py --check`; confirm no new `bandit` or `vulture` finding and diff coverage at or above 90% (REQ-001, REQ-004, REQ-006; `scripts/agent/conversation_state_manager.py`)
   - [ ] Hand off to `skills/deploy/SK.md` for the `scripts/` rsync of the caller change; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (REQ-001; `scripts/agent/conversation_state_manager.py`)

### Release units
**Unit**: caller supply path and its fixtures | **Phases**: 2, 3 | **Reason**: Phase 2 makes the caller read `ctx.cfg.llm.tokenize_url` and `ctx.services_required.http`, which the stub fixtures in the Phase 3 test file do not expose, so the existing fail-closed assertions in that file cannot pass until Phase 3 lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/repository_context/__init__.py` | Unit (public API assertion) | `uv run pytest tests/agent/repository_context/test_loader.py -q`; `uv run lint-imports` | `rank_sections` is exposed through the package surface; 10 import-linter contracts kept, 0 broken |
| `tests/agent/repository_context/test_loader.py` | Unit + `pytest.mark.repo_scan` | `uv run pytest tests/agent/repository_context/test_loader.py -q -m "repo_scan or not repo_scan"` | The entry-point assertion includes `rank_sections`; no consumer imports an internal package module |
| `scripts/agent/conversation_state_manager.py` | Unit, integration (one turn, tokenizer stubbed) | `uv run ruff format --check`, `uv run ruff check`, `uv run mypy`, `uv run pytest tests/agent/test_conversation_state_manager.py -q`, `uv run bandit -r scripts/agent/conversation_state_manager.py -c pyproject.toml` | One request per candidate, block appended when counts exist, nothing appended when the tokenizer is unavailable, `exact-count-unavailable` recorded; no new bandit finding |
| `tests/agent/test_conversation_state_manager.py` | Unit + integration markers | `uv run pytest tests/agent/test_conversation_state_manager.py -q`, then the full suite `-n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | New cases pass, the three existing fail-closed assertions still pass, no new suite failure, new lines covered at or above 90% |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Documentation check | `uv run python tools/check_docs_quality.py`, `uv run python tools/generate_reference_table.py --check` | Prose updated, generated blocks report no drift |

## Risks
- **Risk**: one tokenizer request per candidate section per turn, and `repository_context_max_files = 0` leaves the candidate count uncapped, so a turn with many matching sections can make many requests → **Mitigation**: the cost is stated in the caller's module documentation; the operator bounds the candidate set through the configured source list and `repository_context_max_files`; the default 3.0 s timeout per request keeps a single request bounded, and no measurement is attempted when the tokenizer is unavailable.
- **Risk**: the exact path stays inactive in this deployment because `config/agent.toml` `tokenize_url` is empty, so `AC-1` cannot be observed in production → **Mitigation**: `AC-1` is validated by the stubbed-tokenizer unit and integration cases; the documentation states that an unconfigured `tokenize_url` keeps the stage fail closed.
- **Risk**: the caller ranks to identify candidates and `select()` ranks again, so a change to ranking determinism could make the measured set differ from the decided set → **Mitigation**: ranking is deterministic for the same snapshot and query (recorded in the selector docstring and asserted by `tests/agent/repository_context/test_selector.py`), and the lookup is keyed by `content_hash`, so a section the stage did not measure cannot receive a count from another section.
- **Risk**: the fail-closed path that returns before `select()` would break the three existing assertions on the recorded counters → **Mitigation**: the caller's unavailable-tokenizer path calls `select()` with no callback, so the stage itself records `exact-count-unavailable`; the existing cases stay as characterization guards.
- **Risk**: the `bandit` gate already fails at HEAD (4 Medium findings, none in a target file) → **Mitigation**: the Plan requires no new finding in a target file; the pre-existing Medium findings are owned by the amem007 plan's recorded baseline.
- **Risk**: the stale Issue citation in `tests/agent/test_conversation_state_manager.py:13` could be copied into a procedure document → **Mitigation**: Phase 3 corrects the citation to the archived path `issues/done/20261204-154038_amem012_selector-exact-count-supply.md`, the form `tools/check_test_taxonomy.py` accepts, as part of that row's work.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: package public API entry point — rows 1 to 2 | Completed | — | 20261206-155548 | archived implementations/done/20261206-142500_01_scripts_agent_repository_context___init__.py.md; 27 passed in tests/agent/repository_context/test_loader.py; procedures cite plans/20261206-134710_amem012_selector-exact-count-supply.md, the plan is at plans/done/ |
| 2 | Phase 2: caller supply path and module documentation — row 3 | Completed | — | 20261206-155548 | archived implementations/done/20261206-142500_03_scripts_agent_conversation_state_manager.py.md; lookup route approved (content resolved through the measured candidate list); 13 passed |
| 3 | Phase 3: caller-path tests and fixtures — row 4 | Completed | — | 20261206-155548 | archived implementations/done/20261206-142500_04_tests_agent_test_conversation_state_manager.py.md; T-4 kept without the integration marker (approved); 13 passed |
| 4 | Phase 4: documentation — row 5 | Completed | — | 20261206-155548 | archived implementations/done/20261206-142500_05_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md; docs checkers pass |
| 5 | Phase 5: deployment & verification — row 3 | Pending | — | — | Deploy is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261206-142500_01_scripts_agent_repository_context___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261206-142500_03_scripts_agent_conversation_state_manager.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261206-142500_04_tests_agent_test_conversation_state_manager.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261206-142500_05_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261204-154038_amem012_selector-exact-count-supply.md` (archived after this Plan's `Evidence revision`; path corrected in Step 3a, content unchanged)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-134710
- **Evidence revision**: 7cce1aec31285e77cb9965316e1a5c335d6ddb2a
- **Related target files**: `scripts/agent/repository_context/__init__.py`, `tests/agent/repository_context/test_loader.py`, `scripts/agent/conversation_state_manager.py`, `tests/agent/test_conversation_state_manager.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (first option), plus the evidence that the batched option cannot yield per-section counts: `scripts/shared/token_counter.py:115-134` posts one serialized payload per request; owner decision recorded in this cycle | `scripts/agent/conversation_state_manager.py` | 2, 5 | AC-1, AC-4, AC-6 | `tests/agent/test_conversation_state_manager.py` (T-1, T-4) | Derived from confirmed evidence |
| REQ-002 | Target Files or Areas, read through the confirmed package boundary rule: `tests/agent/repository_context/test_loader.py:461` forbids a consumer importing an internal package module | `scripts/agent/repository_context/__init__.py` | 1 | AC-2 | `tests/agent/repository_context/test_loader.py` (T-5) | Derived from confirmed evidence |
| REQ-003 | Testing Expectations, read through the pinned entry-point assertion at `tests/agent/repository_context/test_loader.py:482-490` | `tests/agent/repository_context/test_loader.py` | 1 | AC-3 | `tests/agent/repository_context/test_loader.py` (T-5) | Derived from confirmed evidence |
| REQ-004 | Constraints and Acceptance Criteria; confirmed by the three existing cases at `tests/agent/test_conversation_state_manager.py:100,120,184` | `scripts/agent/conversation_state_manager.py` | 2, 5 | AC-4, AC-7 | `tests/agent/test_conversation_state_manager.py` (T-2), `tests/agent/repository_context/test_selector.py` (T-6) | Explicit in issue |
| REQ-004 | Constraints and Acceptance Criteria; confirmed by the three existing cases at `tests/agent/test_conversation_state_manager.py:100,120,184` | `tests/agent/test_conversation_state_manager.py` | 3 | AC-4, AC-7 | `tests/agent/test_conversation_state_manager.py` (T-2) | Explicit in issue |
| REQ-005 | Required Changes and Testing Expectations; confirmed by the absence of caller-path block coverage | `tests/agent/test_conversation_state_manager.py` | 3 | AC-5 | `tests/agent/test_conversation_state_manager.py` (T-3, T-4) | Explicit in issue |
| REQ-006 | Required Changes and Documentation Impact, read through the `docs/00_index.md` Domain specs mapping | `scripts/agent/conversation_state_manager.py` | 2 | AC-6 | `uv run python tools/check_docstrings.py` | Explicit in issue |
| REQ-006 | Required Changes and Documentation Impact, read through the `docs/00_index.md` Domain specs mapping | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 4 | AC-6 | `uv run python tools/check_docs_quality.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261206-142500 -->
