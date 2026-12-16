# Keep one source for the stale-pending timeout default

## Priority
Low

## Summary
The agent-side stale-pending timeout default is spelled independently in three places - `workflow_engine._DEFAULT_PENDING_TIMEOUT_MINUTES`, `AgentConfig.pending_timeout_minutes`, and the literal fallback in `build_agent_config()` - and the engine's copy is unreachable in production while every engine test relies on it. The same key is validated on the dedup side (`1..1440`) and unvalidated on the agent side, so an out-of-range value in `config/agent.toml` reaches `classify_stale_pending()` unchecked. Pick one agent-side source for the default and decide whether the range should be enforced.

## Background
- `scripts/agent/workflow/workflow_engine.py:42` defines `_DEFAULT_PENDING_TIMEOUT_MINUTES = 10` with the comment: "Default stale-pending timeout window (minutes) when no Agent-config value is supplied. Kept local to this module; orchestrator.py supplies the real value via AgentConfig.pending_timeout_minutes (whose own default is 10) in production." The constructor parameter `pending_timeout_minutes: int = _DEFAULT_PENDING_TIMEOUT_MINUTES` (`workflow_engine.py:154`) is converted once: `self._pending_timeout_seconds = pending_timeout_minutes * 60` (line 170).
- `scripts/agent/config_dataclasses.py:483` declares `pending_timeout_minutes: int = 10` on `AgentConfig` (the first draft said line 470; re-verified 2026-12-16).
- `scripts/agent/config_builders.py:221-222` (first draft: 224-225; re-verified 2026-12-16) supplies the value with a third literal: `pending_timeout_minutes=_get_or_default(cfg, "pending_timeout_minutes", _get_int, 10)`. Because the builder always passes a value (the getter's `None` is replaced by the literal), the `AgentConfig` field default never applies on the production assembly path.
- `config/agent.toml` sets the key explicitly (with the comment "Agent-side stale-pending timeout window in minutes; read by `workflow_engine.py` via `AgentConfig.pending_timeout_minutes`"), and `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:151` lists it in the config table with code default `10` and reload class `[RESTART]`.
- The engine fallback is unreachable in production: `scripts/agent/orchestrator.py:149-158` always constructs `WorkflowEngine(..., pending_timeout_minutes=self._ctx.cfg.pending_timeout_minutes, ...)`, and `rg "_DEFAULT_PENDING_TIMEOUT_MINUTES" scripts tests docs` matches only its definition and the parameter default inside `workflow_engine.py` - no other module imports or references the constant.
- Tests depend on the fallback implicitly: `tests/agent/workflow/test_workflow_engine.py` constructs `WorkflowEngine(wdef, store)` without the keyword in the majority of its cases, and only two tests pass it explicitly (`pending_timeout_minutes=240` and `=1`, the SEQ-03 stale-window pair).
- The homonymous dedup-side key is range-validated: `scripts/shared/mcp_dedup_config.py:30` `DEFAULT_PENDING_TIMEOUT_MINUTES = 10`, `:43` `"pending_timeout_minutes": (DEFAULT_PENDING_TIMEOUT_MINUTES, 1, 1440)`, `:75` the dataclass default, and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:128` documents it as "`pending_timeout_minutes` (10, accepted range 1..1440)", with `:136-140` stating that the dedup-side key is validated and fingerprinted but "no server-side code reads it", and that "the stale-pending timeout that drives workflow-side classification is Agent-side only".
- The agent-side getter performs type validation only: `_get_int` in `scripts/agent/services/typed_validators.py:75-89` extracts through `strict_int`, and `rg "range" scripts/agent/config_builders.py scripts/agent/config_section_builders.py scripts/agent/config_dataclasses.py` finds no accepted-range rule for this key. Nothing between `config/agent.toml` and `classify_stale_pending()` bounds the value.
- The consumer: `workflow_engine.py:209` passes `self._pending_timeout_seconds` to `self._store.classify_stale_pending(task_id, timeout_seconds, resolver=...)`, and `scripts/agent/workflow/tool_call_state_ops.py::classify_stale_pending()` computes `cutoff = time.time() - timeout_seconds` and transitions every matching row to `interrupted` or `outcome_unknown`.
(Explicit in code, Confidence: High.)

## Problem
Three independent spellings of one operator-facing default means three places to change and three ways to disagree. Today they happen to agree at `10`, and the engine's own comment has to say so ("whose own default is 10") - a comment maintaining a cross-module invariant that the type system could state instead. If the default is ever retuned (a likely change, since the window is the knob that decides how long a hung tool call waits before being reported to the LLM), the builder fallback and the dataclass default can be updated while the engine constant silently keeps the old value, and nothing detects it because the engine constant is never read in production.

That unreachability has its own cost: every engine test that omits the keyword is testing the module-local default rather than the configured behavior, so the stale-window semantics the tests assert are anchored to a constant operators cannot change. A test that intends "the configured window is used" cannot distinguish the configured default from the engine default.

The missing range is the operational risk. `_get_int` accepts any integer, so `pending_timeout_minutes = 0` produces `timeout_seconds = 0`, which makes `cutoff` equal to "now": a tool call that is still legitimately in flight is classified as timed out during the same turn that dispatched it, transitioned to `interrupted` (replayable) or `outcome_unknown` (no-auto-retry), and surfaced to the LLM as a control message. A negative value puts the cutoff in the future and classifies every row, including rows written microseconds ago. The dedup side of the same-named key rejects zero, negative, boolean, and out-of-range values (`db_09:128`); the agent side, which is the side the code actually reads, accepts them.

## Reason for Change
`flowrev019` changes the query path `classify_stale_pending()` runs, and `flowrev010` surfaces recovery counts; both make the timeout window's effective behavior more visible. Deciding the default's single source and its accepted range before those changes keeps the window's meaning stable across the batch, and it is the item in this batch that an operator can actually misconfigure.

## Implementation Intent
Choose one agent-side owner of the default and make the other sites reference it or drop it:
- Keep `AgentConfig.pending_timeout_minutes` as the owner (it is the documented config field), and have `config_builders` pass the dataclass default rather than a second literal - either by omitting the field when the key is unset, or by importing the dataclass default as the `_get_or_default` fallback.
- Decide the engine parameter explicitly: either remove the keyword default (making "the caller must supply the configured window" the contract, with tests passing the value they mean) or keep the fallback and import the agent-side default so the engine cannot drift.
- Add the accepted range for the agent-side key (`1..1440` is the range the dedup side already documents for the same-named knob, and the window's unit is the same), validated through the existing config-validation path so an out-of-range value fails at startup with a named-key error rather than altering turn behavior.

Record the decision in the config docs table's "Code default" column wording only if the owner location changes; do not invent a new config key.

## Target Files or Areas
- `scripts/agent/workflow/workflow_engine.py` (`_DEFAULT_PENDING_TIMEOUT_MINUTES`, `__init__` signature)
- `scripts/agent/config_dataclasses.py` (`AgentConfig.pending_timeout_minutes`)
- `scripts/agent/config_builders.py` (the `_get_or_default` fallback literal)
- `scripts/agent/services/typed_validators.py` or the validation path used by `config_builders` (if a range rule is added)
- `scripts/agent/orchestrator.py` (verification only: it already passes the config value)
- `tests/agent/workflow/test_workflow_engine.py`, config-builder tests under `tests/agent/`

## Required Changes
- Reduce the number of independent `10` spellings for this key to one, and state where the default lives.
- Either delete the engine's module-local constant and require the keyword argument, or point it at the agent-side default; the module comment that explains the agreement becomes unnecessary either way.
- If a range is enforced, name the key in the error message the way the other config validators do (the builder path raises typed config errors that the config-reload path can distinguish - see `scripts/agent/config_section_builders.py:124-129` on wrapping plain `ValueError`).
- Keep `config/agent.toml`'s explicit value and comment as they are; the key must stay explicitly set so operators see it.

## Constraints
- Import layer contract: `agent -> shared` is allowed, but `shared.mcp_dedup_config.DEFAULT_PENDING_TIMEOUT_MINUTES` must NOT be reused as the agent-side default. `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:136-140` documents those as two distinct knobs (the dedup-side key is not read by any code); conflating them would make a dedup config change alter agent turn behavior.
- `workflow_engine.py`'s stale-window behavior must not change: the tests that construct `WorkflowEngine(wdef, store)` today rely on the fallback, so if the keyword becomes required, update those call sites to pass the window explicitly rather than changing the engine's semantics.
- Do not change `classify_stale_pending()`'s cutoff arithmetic, its state transitions, or the `NO_AUTO_RETRY` vocabulary (`_STALE_REPLAYABLE_STATES`, `_STALE_OUTCOME_UNKNOWN_STATES`) - those are pinned by `mcpdl001`/`mcpdl004` requirements quoted in `tool_call_state_ops.py`'s docstrings.
- If a range rule is added, a currently-valid deployed configuration must stay valid: `config/agent.toml`'s value and every shipped `config/{server}_mcp_server.toml` `[dedup]` value must pass. `tests/mcp_servers/test_shipped_dedup_config.py` pins the shipped dedup tables.
- Reload class stays `[RESTART]`: this issue does not add hot-reload support for the key.
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`'s table columns (Reading component / Value type / Unit / Code default / Reload class) must keep their existing shape if the row is touched, and the doc gates in `rules/tool-gates.md` apply to any `docs/` edit.

## Acceptance Criteria
- `rg -n "10" scripts/agent/config_builders.py` no longer carries a literal for this key, or the builder fallback names the same symbol the dataclass uses; in either case exactly one module declares the agent-side default.
- `rg "_DEFAULT_PENDING_TIMEOUT_MINUTES" scripts` returns either no match (default removed, keyword required) or a single definition that references the agent-side default symbol rather than a second `10`.
- An out-of-range or zero value in `config/agent.toml` is rejected at config load with a message naming `pending_timeout_minutes`, proven by a test (if the range rule is adopted), or the decision to leave it unbounded is recorded in this issue with its reason.
- `uv run pytest tests/agent/workflow/test_workflow_engine.py tests/agent -k "config"` passes, and `tests/integration` stale-pending tests stay green.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_workflow_engine.py` first (it exercises the fallback the most), then the agent config tests (`uv run pytest tests/agent -k "config or builder"`), then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Range proof: build a config with `pending_timeout_minutes = 0` and with `-5` and confirm the load fails with a named-key error (or confirm the documented accepted behavior if no range is adopted).
- `uv run mypy scripts/agent scripts/agent/workflow`, `uv run ruff check scripts/agent scripts/agent/workflow`, and `PYTHONPATH=scripts uv run lint-imports` (10 contracts kept, 0 broken).

## Documentation Impact
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md` lists the key and its code default; if the owner of the default moves, verify that the "Code default" column still describes the truth and that no new wording implies the dedup-side key shares it. `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` already states the agent/dedup separation, and if a range is added for the agent side its Configuration section should say the agent-side key has the same accepted range - the only place that currently documents `1..1440` is the dedup table. Run `uv run python tools/check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for whichever documents are edited. No manifest change: the public surface (`AgentConfig`, `WorkflowEngine`) keeps its names.

## Out of Scope
- Changing the deployed value in `config/agent.toml` or any shipped `[dedup]` table.
- The `classify_stale_pending()` requery pattern (`issues/20261214-135119_flowrev019_avoid-stale-scan-requery.md`).
- Reusing or merging the dedup-side `pending_timeout_minutes` config key with the agent-side one.
- Hot-reload support for the key.
- Lease duration and its own defaults (`attempt_ops`/`idempotency_ops` lease validation, `flowrev002`).

## Dependencies
- Land `issues/20261214-135119_flowrev019_avoid-stale-scan-requery.md` either before or after cleanly; both touch the stale-pending path but not the same statements. Sequence them rather than interleaving.
- Independent of `flowrev001`-`flowrev016` and `flowrev018`/`flowrev020`.

## Unresolved Questions
- Owner decision (2026-12-16, recorded from the batch instruction session): `AgentConfig.pending_timeout_minutes` is the single agent-side owner of the default; `config_builders` stops carrying a second literal; `WorkflowEngine`'s keyword default and `_DEFAULT_PENDING_TIMEOUT_MINUTES` are removed (the keyword becomes required and the tests pass the window they mean); and the accepted range `1..1440` is enforced at config load with a message naming `pending_timeout_minutes`. This resolves the default-owner and range questions below; the config-reload question (whether the key can change at runtime) remains for the plan to trace.
- Needs confirmation: whether the engine's module-local default is intentional decoupling (so `agent.workflow` can be constructed without the agent config layer, e.g. in tools or future subsystems) or drift. No document states the reason (`不明`).
- Needs confirmation: whether the agent-side key is intended to accept values above 1440 (the dedup-side ceiling) or below it. Nothing in `rules/coding.md`, `rules/env.md`, or `docs/23_agent/` states an accepted range for the agent-side knob.
- Needs confirmation: whether a config-reload path can currently change this key at runtime despite the `[RESTART]` classification, which would make a startup-only range check insufficient. `scripts/agent/config_builders.py`'s reload path was not traced for this key in this review (`不明`).

## AI Implementation Instruction
Make one module own the default, and make every other site reference that owner or drop the fallback. Do not import the dedup-side constant. If you add a range check, reuse the existing typed-validator error style so the config-reload path can classify the failure, and prove the check with an explicit zero and negative test case.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135117
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_builders.py`, `scripts/agent/services/typed_validators.py`, `scripts/agent/workflow/tool_call_state_ops.py`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
