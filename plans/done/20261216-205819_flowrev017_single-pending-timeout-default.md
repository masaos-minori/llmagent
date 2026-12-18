## Goal
- Make `AgentConfig.pending_timeout_minutes` in `scripts/agent/config_dataclasses.py` the only agent-side owner of the stale-pending timeout default, remove the engine's module-local default so `WorkflowEngine` requires the window from its caller, and reject a value outside `1..1440` at config load with a message that names `pending_timeout_minutes`.

## Priority
Low

## Scope
- **In-Scope**: Add a `1..1440` integer range rule for the top-level key `pending_timeout_minutes` to `ProductionConfigValidator`, the check both startup and the `/reload` candidate build already run through `build_agent_config()`. Make the `config_builders` fallback for the key reference the dataclass default instead of a second literal `10`. Delete `_DEFAULT_PENDING_TIMEOUT_MINUTES` and its comment from `workflow_engine.py` and make the constructor parameter required. Update the engine tests so each construction passes the window it means. Add tests for the range (zero, negative, above 1440, boolean, non-integer, both boundaries), for the single default, and for the required parameter. Update the two documents that describe the key.
- **Out-of-Scope**: Changing `config/agent.toml` or any shipped `[dedup]` table (the deployed value `10` and its comment stay as they are). Reusing or merging the dedup-side key `shared.mcp_dedup_config.DEFAULT_PENDING_TIMEOUT_MINUTES`. Hot-reload support for the key. The `classify_stale_pending()` cutoff arithmetic, state transitions and `NO_AUTO_RETRY` vocabulary. The requery pattern in `classify_stale_pending()` (flowrev019). The other literal fallbacks in `_assemble_agent_config()` (`approval_grant_ttl_seconds`, `shutdown_*`), which follow the same pattern and are not part of this Issue. Lease duration defaults (flowrev002).
- **Dependencies**: The Issue allows the flowrev019 stale-scan change to land before or after this one (either order, no shared statement: that Plan edits `tool_call_state_ops.py` and `test_workflow_state_store.py` only, and this Plan touches neither). The Issue lists no other dependency, but this Plan's engine-test sweep has to see the constructions that the flowrev007 Plan adds to `test_workflow_engine.py`, so it is sequenced after flowrev007 (structured bullet below). The flowrev006, flowrev008 and flowrev002 Plans also edit `test_workflow_engine.py` or `workflow_engine.py` in other regions and are compatible in either order (see Assumptions).
  - **Depends on**: plans/20261216-201411_flowrev007_single-noop-span-helper.md | phase all | flowrev007 adds `WorkflowEngine(...)` constructions to `tests/agent/workflow/test_workflow_engine.py` written against the current default; once the parameter is required those would raise `TypeError`, so this Plan lands after them and sweeps them in the same pass

## Background
- `scripts/agent/workflow/workflow_engine.py` defines `_DEFAULT_PENDING_TIMEOUT_MINUTES = 10` (line 42) with a comment saying the real value comes from `AgentConfig.pending_timeout_minutes` "whose own default is 10". The constructor parameter `pending_timeout_minutes: int = _DEFAULT_PENDING_TIMEOUT_MINUTES` (line 154) is converted once to `self._pending_timeout_seconds` (line 170). `rg "_DEFAULT_PENDING_TIMEOUT_MINUTES" scripts tests docs` matches only those two lines in this module.
- `scripts/agent/config_dataclasses.py:483` declares `pending_timeout_minutes: int = 10` on `AgentConfig`. `scripts/agent/config_builders.py:221-223` passes `_get_or_default(cfg, "pending_timeout_minutes", _get_int, 10)`, a third spelling of the default. The builder always supplies a value, so the dataclass default never applies on the assembly path. The same literal-fallback pattern is used for `approval_grant_ttl_seconds` and the `shutdown_*` keys in `_assemble_agent_config()`.
- `scripts/agent/orchestrator.py:151-158` always constructs `WorkflowEngine(..., pending_timeout_minutes=self._ctx.cfg.pending_timeout_minutes, ...)`. It is the only construction of `WorkflowEngine` under `scripts/`, `tools/` and every test file other than `tests/agent/workflow/test_workflow_engine.py` (`rg "WorkflowEngine\("` verified in Step 3). `tests/integration/test_orchestrator_integration.py` patches the class and does not construct it.
- `tests/agent/workflow/test_workflow_engine.py` has 40 lines containing `WorkflowEngine(`: 38 omit the keyword (37 of the form `WorkflowEngine(wdef, store)` or `WorkflowEngine(_make_wdef(), store)`, one at line 942 passing only `call_state_resolver=`), and two pass it (lines 964 and 980, `=240` and `=1`). The stale rows those tests create are backdated by 3600 seconds (line 747) or are fresh, so a 10 minute window preserves every assertion.
- The agent-side value is type-checked only: `_get_int` (`scripts/agent/services/typed_validators.py:75-89`) runs `strict_int`. No range rule exists for the key. The dedup-side key of the same name is range-checked `1..1440` in `scripts/shared/mcp_dedup_config.py:43` and documented in `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:128`, with lines 136-140 stating that the two are distinct knobs.
- The accepted-range precedent for a top-level agent key is `approval_grant_ttl_seconds` in `ProductionConfigValidator.validate()` (`scripts/agent/production_config_validator.py`, the `if "approval_grant_ttl_seconds" in config:` block): it rejects a non-number with "must be a number" and an out-of-range value with "out of range 60..3600: {value!r}", both starting with the key name, and the failure surfaces as `ConfigReloadValidationError("Production config validation failed: [...]")` from `_run_production_validation()` in `config_builders.py`. `tests/agent/test_production_config_validator.py` (`TestProductionConfigValidatorGrantTtl`) and `tests/agent/test_config_builders.py` pin that style.
- Reload trace (resolves the Issue's open question): `ConfigReloadService.apply_config_dict()` builds its candidate with `build_agent_config(cfg_override={**agent_config_payload(ctx.cfg), **new_cfg})` (`scripts/agent/services/config_reload.py:281-283`), so the candidate goes through the same `ProductionConfigValidator`. `agent_config_payload()` renders the top-level `pending_timeout_minutes` (it is not in `_PAYLOAD_AGENT_FIELDS`). Only sections are written back to the live configuration (`setattr(ctx.cfg, candidate.section_path, ...)` in `scripts/agent/services/config_section_reload.py:132`) and `classify_startup_only_fields()` iterates `CONFIG_FIELD_REGISTRY` entries only, which does not include this key. No code assigns `ctx.cfg.pending_timeout_minutes`, and the engine copies the value once at construction. So a reload cannot change the running window, and a range rule in the production validator also rejects a bad value in a reload payload before anything is mutated.
(Confirmed by repository evidence, Confidence: High.)

## Problem
Three independent spellings of one default (`workflow_engine.py`, `config_dataclasses.py`, `config_builders.py`) can drift, and the engine copy is unreachable in production while 38 engine test constructions depend on it, so those tests assert behavior anchored to a value operators cannot change. The agent-side key has no range: `0` makes the cutoff equal to "now", classifying an in-flight call as stale during the turn that dispatched it, and a negative value puts the cutoff in the future and classifies every row. `config/agent.toml` is the only guard, and it is not checked.

## Reason for Change
The flowrev019 and flowrev010 changes make the window's effective behavior more visible. Fixing the default's owner and its accepted range first keeps its meaning stable, and this is the one item in the batch an operator can misconfigure.

## Implementation Intent
- Owner decision (2026-12-16, recorded in the Issue): `AgentConfig.pending_timeout_minutes` owns the default; `config_builders` stops carrying a second literal; the engine's default and constant are removed; the range `1..1440` is enforced at config load with a message naming `pending_timeout_minutes`.
- The builder fallback becomes the dataclass attribute `AgentConfig.pending_timeout_minutes` (a plain int default is readable as a class attribute), so the default is declared in exactly one module and no new constant or key is introduced.
- The range rule goes in `ProductionConfigValidator`, next to the `approval_grant_ttl_seconds` rule, as a small module-level helper so `validate()` gains one call and not a new inline branch. It covers startup and the reload candidate with one rule.
- The engine parameter loses its default and stays in its current position; callers and tests pass the window they mean.

## Requirements
- `REQ-001`: `AgentConfig.pending_timeout_minutes` is the single agent-side declaration of the default. The `config_builders` fallback references it and carries no integer literal for this key.
- `REQ-002`: `WorkflowEngine.__init__` takes `pending_timeout_minutes` without a default, `_DEFAULT_PENDING_TIMEOUT_MINUTES` and its explaining comment are deleted, the docstring no longer says "Defaults to 10", and the stale-window behavior is unchanged. Each engine test construction passes the window it means.
- `REQ-003`: A configured `pending_timeout_minutes` that is not an integer (boolean included) or lies outside `1..1440` fails config load, startup and reload candidate alike, with a message that names `pending_timeout_minutes`. The shipped value `10` and the boundaries `1` and `1440` pass, and an absent key still resolves to the dataclass default.
- `REQ-004`: The reload class stays `[RESTART]`: no hot-reload support is added, and the trace result above is recorded in the documentation of the key.
- `REQ-005`: The documentation of the key states the accepted range and keeps the agent-side and dedup-side keys distinct. The `agent_08_01` table keeps its columns and the `Code default` cell keeps naming the dataclass default.
- `REQ-006`: The Issue's constraints hold: `shared.mcp_dedup_config.DEFAULT_PENDING_TIMEOUT_MINUTES` is not imported on the agent side, `classify_stale_pending()` and its vocabulary are untouched, `config/agent.toml` and every shipped `[dedup]` table are unchanged and valid, and the import contracts stay kept.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/production_config_validator.py` | Add a module-level helper that returns an error message for `pending_timeout_minutes` (not an integer, boolean included, or outside `1..1440`) and call it once in `ProductionConfigValidator.validate()` beside the `approval_grant_ttl_seconds` block, recording through `self._record`. Messages start with the key name and state the range, in the style of the grant-TTL rule. | The key has no range rule, and this validator is the single place both startup and the reload candidate pass through. | REQ-003, REQ-006 / AC-3, AC-5 | The grant-TTL block in `validate()` (file `scripts/agent/production_config_validator.py`) is the range-rule style; `_run_production_validation()` in `scripts/agent/config_builders.py` raises `ConfigReloadValidationError` carrying the error list; `pending_timeout_minutes` is already a valid key via `AgentConfig` field introspection in `_get_valid_production_keys()`; the file is 17679 bytes, under the 32768 byte module gate; `validate()` is radon C (19) (checked in Step 3) | `tests/agent/test_production_config_validator.py` | Verified |
| `tests/agent/test_production_config_validator.py` | Add `TestProductionConfigValidatorPendingTimeout` after `TestProductionConfigValidatorGrantTtl`: parametrized rejection of `0`, `-5`, `1441`, `True`, `"10"`, `1.5` (each error names `pending_timeout_minutes`, and the range cases contain `1..1440`), acceptance of `1`, `10` and `1440`, and an absent-key case reporting nothing. | Proves the range and type rule, including the explicit zero and negative cases the Issue requires. | REQ-003 / AC-3 | `TestProductionConfigValidatorGrantTtl` (line 612) uses `ProductionConfigValidator().validate({...})` and asserts on `result.errors`; the file is 27205 bytes (checked in Step 3) | itself | Verified |
| `scripts/agent/config_builders.py` | In `_assemble_agent_config()` replace the literal `10` in the `pending_timeout_minutes` fallback with `AgentConfig.pending_timeout_minutes`; import nothing from `shared.mcp_dedup_config`. | Removes the second spelling of the default; the dataclass is the owner. | REQ-001, REQ-006 / AC-1 | `scripts/agent/config_builders.py:221-223` passes `_get_or_default(cfg, "pending_timeout_minutes", _get_int, 10)`; `AgentConfig` is already imported at line 31; the class attribute of a plain-default dataclass field is readable (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/test_config_builders.py` | Add tests in `TestBuildAgentConfig` beside the `approval_grant_ttl_seconds` tests: an absent key gives `AgentConfig.pending_timeout_minutes`, an explicit value is read, and `build_agent_config({**_MIN_CFG, "pending_timeout_minutes": 0})` and `-5` raise `ConfigReloadValidationError` matching `pending_timeout_minutes` (the entry `/reload` also calls with `cfg_override`). | Proves the single default through the builder and the named-key failure at config load. | REQ-001, REQ-003, REQ-004 / AC-1, AC-3, AC-5 | `test_approval_grant_ttl_seconds_default_when_absent` (line 529) and `test_approval_grant_ttl_seconds_read_from_mapping` use `build_agent_config({**_MIN_CFG, ...})`; `test_removed_keys_rejected_by_build_agent_config` uses `pytest.raises(ConfigReloadValidationError, match=...)` (checked in Step 3) | itself | Verified |
| `scripts/agent/workflow/workflow_engine.py` | Delete `_DEFAULT_PENDING_TIMEOUT_MINUTES` and its three-line comment; change the `__init__` parameter to `pending_timeout_minutes: int` without a default, in the same position; rewrite the docstring paragraph so it says the caller supplies the configured window and no longer says "Defaults to 10"; keep `self._pending_timeout_seconds = pending_timeout_minutes * 60` and every other line. Locate by symbol: the flowrev007 and flowrev006 Plans move line numbers in this file. | The constant is unreachable in production and is the second owner of the default; the keyword must be the caller's contract. | REQ-002, REQ-006 / AC-2 | Constant at line 42 with its comment at lines 38-41, parameter at line 154, docstring sentence "Defaults to 10" at line 161, conversion at line 170; `scripts/agent/orchestrator.py:154` is the only production caller and already passes the keyword; the file is 19079 bytes and only shrinks (checked in Step 3) | `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `tests/agent/workflow/test_workflow_engine.py` | Add a module constant for the window the tests mean (10 minutes) and pass `pending_timeout_minutes=` in every `WorkflowEngine(` construction that lacks it (38 today, plus any construction other Plans add); add a test that `WorkflowEngine(_make_wdef(), store)` raises `TypeError` naming `pending_timeout_minutes`. Keep the two explicit `240` and `1` tests. | The tests rely on the removed default; making the window explicit also lets a test say it means the configured window. | REQ-002 / AC-2 | 40 lines contain `WorkflowEngine(` (lines 154 to 1040); lines 964 and 980 already pass the keyword; line 942 passes only `call_state_resolver=`; stale rows are backdated 3600 seconds at line 747 and the fresh-row test needs a window above the row age (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | In the `pending_timeout_minutes` row of the Per-Key Reference table change the `Value type` cell to state the accepted range `1..1440`; keep the five other cells and the column set; add one sentence stating that the range is enforced by `ProductionConfigValidator` at startup and on the `/reload` candidate, and that the running window is not changed by `/reload`. | The row lists the key without its accepted range, and the reload behavior was untraced. | REQ-004, REQ-005 / AC-6 | Row at line 151: `pending_timeout_minutes`, WorkflowEngine, integer, minutes, `10`, [RESTART]; `[RESTART]` is defined at lines 110-111 as "key is not a `CONFIG_FIELD_REGISTRY` entry"; lines 119-126 state the dataclass owns the default (checked in Step 3) | N/A: documentation row verified by the docs gates | Verified |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | In the Configuration section, after the sentence ending "Agent-side only: `pending_timeout_minutes` (10) in `config/agent.toml` via `AgentConfig.pending_timeout_minutes`", add one sentence that the agent-side key accepts the same range `1..1440`, is validated by the Agent's production config validator, and remains a separate knob from the dedup-side key. | The Issue's Documentation Impact asks for the agent-side range to be stated where only the dedup table documents `1..1440`. | REQ-005 / AC-6 | Lines 128 and 136-140 state the dedup range and the separation; line 384 refers to the Agent-side `AgentConfig.pending_timeout_minutes` (checked in Step 3) | N/A: documentation row verified by the docs gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/config_dataclasses.py` | Owner of the default (`AgentConfig.pending_timeout_minutes: int = 10`, line 483); not modified. | `scripts/agent/config_builders.py` / REQ-001 |
| `scripts/agent/orchestrator.py` | The only production construction of `WorkflowEngine`, already passing the keyword; verification only. | `scripts/agent/workflow/workflow_engine.py` / REQ-002 |
| `scripts/agent/services/typed_validators.py` | `_get_int` type check that the new range rule sits behind. | `scripts/agent/production_config_validator.py` / REQ-003 |
| `scripts/agent/config_section_builders.py` | `_get_or_default` and `_or_default` semantics (an empty string or absent key means unset). | `scripts/agent/config_builders.py` / REQ-001 |
| `scripts/agent/services/config_reload.py` | Candidate build path used to resolve the reload question. | REQ-004 |
| `scripts/agent/services/config_section_reload.py` | Shows that only sections are written back to the live configuration. | REQ-004 |
| `scripts/agent/services/config_outcome_classification.py` | `classify_startup_only_fields()` iterates registry entries only. | REQ-004 |
| `scripts/shared/mcp_dedup_config.py` | The dedup-side constant and range that must not be imported on the agent side. | REQ-006 |
| `scripts/agent/workflow/tool_call_state_ops.py` | `classify_stale_pending()` consumer whose arithmetic must stay untouched. | REQ-006 |
| `config/agent.toml` | Shipped value `10` and its comment, which must stay valid and unchanged. | REQ-003, REQ-006 |
| `tests/mcp_servers/test_shipped_dedup_config.py` | Pins the shipped dedup tables that must stay valid. | REQ-006 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "pending_timeout_minutes" scripts/agent/config_builders.py` shows the fallback `AgentConfig.pending_timeout_minutes` and no integer literal for the key, so `scripts/agent/config_dataclasses.py` is the only agent-side module that declares the default. The new builder tests pass.
- `AC-2` (REQ-002): `rg "_DEFAULT_PENDING_TIMEOUT_MINUTES" scripts tests` returns no match, the constructor parameter has no default, `WorkflowEngine(_make_wdef(), store)` raises `TypeError`, and `uv run pytest tests/agent/workflow/test_workflow_engine.py` passes with the window passed explicitly in every construction.
- `AC-3` (REQ-003): `0`, `-5`, `1441`, `True`, `"10"` and `1.5` are rejected by `ProductionConfigValidator().validate()` and by `build_agent_config()` with an error containing `pending_timeout_minutes`; `1`, `10` and `1440` are accepted; an absent key gives `AgentConfig.pending_timeout_minutes`.
- `AC-4` (REQ-003, REQ-006): the shipped `config/agent.toml` value `10` passes the rule, and `config/agent.toml`, every `config/{server}_mcp_server.toml` and `tests/mcp_servers/test_shipped_dedup_config.py` are unchanged and green.
- `AC-5` (REQ-004): no file under `scripts/agent/services/` changes, `/reload` still cannot alter the running window, and a candidate with an out-of-range value fails in the candidate phase through the shared `build_agent_config(cfg_override=...)` path.
- `AC-6` (REQ-005): both documents state the range `1..1440` for the agent-side key and keep it distinct from the dedup key, the `agent_08_01` table columns are unchanged, and the doc gates pass.
- `AC-7` (REQ-006): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts/ tests/agent`, and `PYTHONPATH=scripts uv run lint-imports` (10 contracts kept, 0 broken) pass; `shared.mcp_dedup_config` is not imported under `scripts/agent/`.

## Tests
- Range and type rule at the validator (REQ-003): `tests/agent/test_production_config_validator.py::TestProductionConfigValidatorPendingTimeout`, explicit zero and negative cases, both boundaries, boolean, string and float, absent key.
- Config load and single default (REQ-001, REQ-003, REQ-004): `tests/agent/test_config_builders.py` tests for the absent key equal to the dataclass attribute, the explicit value, and `ConfigReloadValidationError` naming the key for `0` and `-5`.
- Engine contract (REQ-002): `tests/agent/workflow/test_workflow_engine.py` full file with explicit windows, the `TypeError` test, and the two existing `240` and `1` window tests unchanged.
- Regression (REQ-006): `tests/mcp_servers/test_shipped_dedup_config.py`, `tests/agent/workflow`, `tests/agent`, and the stale-pending cases under `tests/integration` stay green.

## Documentation Impact
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` (the agent configuration reference, located through `docs/00_index.md` "Document References by Task") and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` are edited for REQ-004 and REQ-005. The owner location of the default does not move (it stays the `AgentConfig` dataclass), so the `Code default` wording stays as it is. No manifest or generated-reference change: `AgentConfig` and `WorkflowEngine` keep their names, and the generated reference documents list classes, not constructor defaults.

## Assumptions
- A-1 (falsifiable): `AgentConfig.pending_timeout_minutes` read as a class attribute yields `10` and satisfies mypy. If mypy rejects it, the builder fallback uses `dataclasses.fields(AgentConfig)` default lookup or omits the key when unset, which keeps the same owner.
- A-2 (design choice taken from the Issue's Implementation Intent): the range rule lives in `ProductionConfigValidator` and not in `CONFIG_FIELD_REGISTRY`, because the key is a top-level `AgentConfig` field and not a section field, and `approval_grant_ttl_seconds` is the precedent. Falsified if `check_contract_drift.py` or a registry parity test expects every validated key to be a registry entry.
- A-3 (falsifiable): the parameter stays positional-or-keyword in its current position. The only production caller and all tests use the keyword, so no signature other than the removed default changes.
- A-4 (judgment from Step 3): the type check for a string or float in the production validator reports before `_get_int` runs, so the typed getter's message is not the one an operator sees for those values; the message still names the key.
- A-5 (overlap judgment): flowrev019 edits `scripts/agent/workflow/tool_call_state_ops.py` and `tests/agent/workflow/test_workflow_state_store.py` and states the timeout value is out of its scope; no file is shared, so it is compatible in either order.
- A-6 (overlap judgment): flowrev007 edits `workflow_engine.py` (`_Span` and `_NoOpSpan` classes, the `tracer` annotation at the line after this Plan's parameter) and adds tests to `test_workflow_engine.py`. The code regions differ and the edits are compatible, but its new tests construct the engine; this Plan lands after it (Depends on) and sweeps those constructions. flowrev006 edits `_build_replay_directives()` and deletes one test whose construction this Plan would otherwise update; flowrev008 and flowrev002 change one call and one import in the test file. These are compatible in either order because the sweep is defined over the constructions present at implementation time.
- A-7 (overlap judgment): flowrev011 types the `tracer` and `workflow_engine` parameters of other modules and edits `scripts/agent/orchestrator.py` only; this Plan does not edit `orchestrator.py`, so it is compatible.
- A-8 (falsifiable): the owner's range `1..1440` rejects no currently deployed value: `config/agent.toml` sets `10`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the flowrev019 Plan, whose Frozen Plan is not yet Completed, forces an order. | None needed: the Issue says either order and the two Plans share no file. | Re-check with `uv run python tools/check_plan_target_overlaps.py --plan` at the procedure phase; path `plans/20261216-205320_flowrev019_avoid-stale-scan-requery.md`. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/production_config_validator.py` | Modify | Medium | 11 | High | not applicable (rsynced) |
| `tests/agent/test_production_config_validator.py` | Modify | Low | 12 | High | not applicable (rsynced) |
| `scripts/agent/config_builders.py` | Modify | Medium | 10 | High | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | Low | 19 | High | not applicable (rsynced) |
| `scripts/agent/workflow/workflow_engine.py` | Modify | Medium | 5 | High | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_engine.py` | Modify | Low | 7 | High | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | 13 | High | not applicable (rsynced) |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify | Low | 9 | High | not applicable (rsynced) |

## Design
- Path B: eight target rows across source, tests and docs, and a public constructor contract of `WorkflowEngine` changes (default removed).
- Architecture: `lint-imports` reports 10 contracts kept, 0 broken at HEAD. The `agent` to `shared` direction is allowed, but `shared.mcp_dedup_config.DEFAULT_PENDING_TIMEOUT_MINUTES` is deliberately not used: the dedup key is validated and fingerprinted and read by no server code, so reuse would let a dedup config change alter agent turn behavior. The change adds no import to `workflow_engine.py` and none to the validator.
- Dependency graph: importers of `WorkflowEngine` under `scripts/` are `orchestrator.py`, `workflow_engine_adapter.py` and `agent/workflow/__init__.py`; only `orchestrator.py` constructs it. Complexity baseline: `WorkflowEngine.__init__` A (1), `_assemble_agent_config` A (2), `ProductionConfigValidator.validate` C (19); the helper keeps `validate()` at one added call. Vulture at confidence 80 reports two pre-existing `args` findings in the `_Span` protocol of `workflow_engine.py` (owned by flowrev007) and nothing in the other targets. Bandit reports nothing on the three source targets. The diff-cover baseline is `N/A`: the working tree has no `scripts/` change against `master`, so there is no changed line to measure; the Plan raises it to the `--fail-under=90` threshold of `rules/toolchain.md` section 7 once the change exists.
- Historical analysis: churn over 30 days is 11, 10 and 5 commits for the validator, builder and engine; one lowercased author name holds all history, so Bus Factor is High for every row.
- Operational: no database, port or process is touched, so the lock and port checks are not applicable.
- Reload decision (UNK from the Issue resolved by trace): the key is effectively restart-only already, with candidate validation but no live application; the range rule is enough and no startup-only check beyond it is needed.
- Consumer scan (`tools/scan_change_consumers.py --seed pending_timeout_minutes`): `scripts/agent/orchestrator.py` not affected (passes the keyword, verification only); `scripts/agent/workflow/tool_call_state_ops.py:226` docstring not affected (describes the caller); `scripts/shared/mcp_dedup_config.py` and the dedup tests under `tests/shared/test_mcp_dedup.py` and `tests/mcp_servers/` not affected (separate key, no agent-side import); `docs/22_mcp/mcp_06_01_configuration-file-inventory.md:112` not affected (dedup table); `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:72` not affected (describes the transition, not the default); `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` are target rows; `tests/integration/conftest.py:222` not affected (dedup config).
- Predictable fallout: module size: `production_config_validator.py` 17679 bytes plus a small helper stays under 32768, and `workflow_engine.py` shrinks; pinned counts: no test pins the number of validator rules or `WorkflowEngine` parameters (`rg` in `tests/` for the signature found none); tool inventory, skill size and generated blocks: not affected, no tool or covered instruction file changes; `config/agent.toml` and the contract-drift check: not affected, the key and its DTO field are unchanged.
- Alternatives: keeping the engine default importing the agent-side default was rejected by the owner decision; omitting the field in the builder when unset (instead of reading the class attribute) is equivalent and is the fallback in A-1.

## Implementation steps
1. **Phase 1: Range rule at config load**
   - [ ] Add the module-level helper and its single call in `validate()` (REQ-003, REQ-006; `scripts/agent/production_config_validator.py`).
   - [ ] Add `TestProductionConfigValidatorPendingTimeout` with the zero, negative, above-range, boolean, string, float, boundary and absent-key cases (REQ-003; `tests/agent/test_production_config_validator.py`).
2. **Phase 2: Single default in the builder**
   - [ ] Replace the literal fallback with `AgentConfig.pending_timeout_minutes` (REQ-001, REQ-006; `scripts/agent/config_builders.py`).
   - [ ] Add the default, explicit-value and rejected-value tests through `build_agent_config()` (REQ-001, REQ-003, REQ-004; `tests/agent/test_config_builders.py`).
3. **Phase 3: Required window on the engine**
   - [ ] Delete the constant and its comment, remove the parameter default and rewrite the docstring paragraph (REQ-002; `scripts/agent/workflow/workflow_engine.py`).
   - [ ] Add the window constant, pass it in every construction lacking the keyword at that time, and add the `TypeError` test (REQ-002; `tests/agent/workflow/test_workflow_engine.py`).
4. **Phase 4: Documentation**
   - [ ] Update the `pending_timeout_minutes` row and add the range and reload sentence (REQ-004, REQ-005; `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`).
   - [ ] Add the agent-side range sentence to the Configuration section (REQ-005; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`).
5. **Phase 5: Deployment and verification**
   - [ ] Run the commands in the Validation plan. `scripts/` changes, `config/` does not: deploying is a hand-off to `skills/deploy/SKILL.md` after the change is committed and pushed, and deploying is the user's decision (approval gate).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py` | Unit: range and type cases | `uv run pytest tests/agent/test_production_config_validator.py` | New class passes; zero and negative named-key rejection proven |
| `scripts/agent/config_builders.py`, `tests/agent/test_config_builders.py` | Unit: single default, load failure | `uv run pytest tests/agent -k "config or builder"` | Default equals dataclass attribute; `ConfigReloadValidationError` names the key |
| `scripts/agent/workflow/workflow_engine.py`, `tests/agent/workflow/test_workflow_engine.py` | Unit: engine contract | `uv run pytest tests/agent/workflow/test_workflow_engine.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent` | All pass with explicit windows; `TypeError` test passes |
| Shipped configuration | Unit | `uv run pytest tests/mcp_servers/test_shipped_dedup_config.py` and `rg "_DEFAULT_PENDING_TIMEOUT_MINUTES" scripts tests` | Green; no match |
| Stale-pending integration | Integration | `uv run pytest tests/integration -k "stale or pending"` | Stays green |
| Python targets | Static | `uv run ruff format scripts/ tests/agent`, `uv run ruff check scripts/ tests/agent`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run bandit -r scripts/agent -c pyproject.toml` | Clean; 10 contracts kept, 0 broken |
| Coverage | Diff-scoped | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | At least 90 percent on changed lines |
| Documents | Doc gates (`rules/tool-gates.md`) | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py "docs/23_agent/agent_08_01_*.md" "docs/41_db/db_09_*.md"`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain agent`, `uv run python tools/check_docs_consistency.py --domain db`, `uv run python tools/run_validation_gates.py` | All pass |

## Risks
- **Risk**: The required parameter breaks a construction that another Plan adds after this one is written (flowrev007 adds engine tests; likelihood medium). → **Mitigation**: The Plan depends on flowrev007, and the sweep rule is "every construction present at implementation time"; `rg "WorkflowEngine\(" tests scripts tools` is re-run after the edit and must show the keyword on each.
- **Risk**: The new range rejects a configuration that is deployed today (likelihood low). → **Mitigation**: `config/agent.toml` sets `10`; AC-4 tests that the shipped value passes, and the rule is limited to an integer in `1..1440`.
- **Risk**: A reader assumes the agent-side and dedup-side keys are shared because both now document `1..1440` (likelihood low). → **Mitigation**: both document edits state that the keys remain separate; no import of the dedup constant is added (AC-7).
- **Risk**: Reading `AgentConfig.pending_timeout_minutes` as a class attribute fails type checking (likelihood low). → **Mitigation**: fallback in A-1 keeps the single owner.
- **Risk**: The production validator reports a non-integer before the typed getter, changing the message operators see (likelihood low). → **Mitigation**: the message names the key, and the existing type error from `_get_int` is unchanged for callers that bypass the validator.
- **Risk**: Edits in `workflow_engine.py` collide with flowrev007 and flowrev006 line moves (likelihood medium). → **Mitigation**: rows are located by symbol, regions differ, and the Plan is sequenced after flowrev007.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Range rule in `scripts/agent/production_config_validator.py` with tests in `tests/agent/test_production_config_validator.py` | Completed | 20261218-183415 | 20261218-183415 | Executed by procedure 192605_01; red-first confirmed; gates green. |
| 2 | Single default in `scripts/agent/config_builders.py` with tests in `tests/agent/test_config_builders.py` | Completed | 20261218-183415 | 20261218-183415 | Executed by procedure 192605_03; no literal remains. |
| 3 | Required window in `scripts/agent/workflow/workflow_engine.py` and the test sweep in `tests/agent/workflow/test_workflow_engine.py` | Completed | 20261218-183415 | 20261218-183415 | Executed by procedure 192605_05; 39 constructions swept plus the TypeError test; green before and after. |
| 4 | Documentation in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Completed | 20261218-183415 | 20261218-183415 | Executed by procedures 192605_07 and 192605_08; docs checkers green. |
| 5 | Deployment hand-off and verification | In Progress | 20261218-183415 | — | Deploy hand-off awaits owner confirmation (recommended option A: whole-tree deploy.sh, no service restart). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-192605_01_scripts_agent_production_config_validator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-192605_03_scripts_agent_config_builders.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-192605_05_scripts_agent_workflow_workflow_engine.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-192605_07_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261217-192605_08_docs_41_db_db_09_mcp_dedup_and_execution_snapshot.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135117_flowrev017_single-pending-timeout-default.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-205819
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`, `scripts/agent/config_builders.py`, `tests/agent/test_config_builders.py`, `scripts/agent/workflow/workflow_engine.py`, `tests/agent/workflow/test_workflow_engine.py`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue Required Changes 3 and owner decision; Background (no range rule) | `scripts/agent/production_config_validator.py` | 1 | AC-3, AC-5 | Validation plan: `tests/agent/test_production_config_validator.py` | Explicit in issue |
| REQ-006 | Issue Constraints (import layer, shipped values valid) | `scripts/agent/production_config_validator.py` | 1 | AC-4, AC-7 | Validation plan: ruff, mypy, lint-imports, shipped-config tests | Explicit in issue |
| REQ-003 | Issue Testing Expectations (range proof) | `tests/agent/test_production_config_validator.py` | 1 | AC-3 | `tests/agent/test_production_config_validator.py` PendingTimeout class | Explicit in issue |
| REQ-001 | Issue Required Changes 1; Background (third literal in builder) | `scripts/agent/config_builders.py` | 2 | AC-1 | Validation plan: `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-006 | Issue Constraints (dedup constant not reused) | `scripts/agent/config_builders.py` | 2 | AC-4, AC-7 | Validation plan: lint-imports and rg for dedup imports | Explicit in issue |
| REQ-001 | Issue Acceptance Criteria 1 | `tests/agent/test_config_builders.py` | 2 | AC-1 | `tests/agent/test_config_builders.py` default test | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria 3 | `tests/agent/test_config_builders.py` | 2 | AC-3, AC-5 | `tests/agent/test_config_builders.py` rejected-value tests | Explicit in issue |
| REQ-004 | Issue Unresolved Questions (reload trace) and Constraints (reload class) | `tests/agent/test_config_builders.py` | 2 | AC-5 | `tests/agent/test_config_builders.py` cfg_override build test | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes 2; Background (unreachable engine default) | `scripts/agent/workflow/workflow_engine.py` | 3 | AC-2 | Validation plan: `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-006 | Issue Constraints (cutoff arithmetic and vocabulary untouched) | `scripts/agent/workflow/workflow_engine.py` | 3 | AC-7 | Validation plan: `tests/agent/workflow` | Explicit in issue |
| REQ-002 | Issue Constraints (tests pass the window explicitly) | `tests/agent/workflow/test_workflow_engine.py` | 3 | AC-2 | `tests/agent/workflow/test_workflow_engine.py` TypeError test and full file | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact; reload trace | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 4 | AC-6 | Validation plan: doc gates | Derived from confirmed evidence |
| REQ-005 | Issue Documentation Impact | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 4 | AC-6 | Validation plan: doc gates | Explicit in issue |
| REQ-005 | Issue Documentation Impact (db_09 range) | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 4 | AC-6 | Validation plan: doc gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-192605 -->
