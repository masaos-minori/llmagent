## Goal
- Record an explicit keep/delete/inject decision for each of the five backward-compatibility paths in the REPL runtime area, implement the one decision that changes code (a constructor injection seam for the shared `ReplInputController`), and state each decision in the code that owns the path.

## Priority
Medium

## Priority note
Medium as filed: the paths are not defects, and the Issue is decision-first per its AI Implementation Instruction.

## Scope
- **In-Scope**:
  - Item-by-item decisions for all five paths, with the repository evidence that supports each one (Design section).
  - Keep decisions recorded as comments or docstring sentences in the owning modules: the loop budget fallback, the coordinator constants, the Windows console control-handler path, and the prompt-source lookup shape.
  - One code change: an optional `controller` parameter on `ReplInputLoop.__init__` that defaults to the process-shared controller, mirroring the seam `SignalHandler` already has, plus a test that pins the seam.
  - Documentation statements that make the kept contracts explicit where the behavior is already described.
- **Out-of-Scope**:
  - Deleting any kept path. No branch, constant, or test is removed by this Plan; the two paths whose deletion depends on an owner platform or contract decision are listed in Unknowns with the follow-up that deletion would need.
  - Signal handler refactor beyond the fallback decision, and any prompt-source behavior change (the Issue's Out-of-Scope lines).
  - Changing `SignalHandler`, `cmd_session`, or `tool_approval` to stop reading the shared controller: they read the same instance the loop reads, which is the point of the shared object.
- **Dependencies**: N/A: none.

## Background
The five paths and their current reachability (all verified in Step 3 against HEAD `438d7f666697298873baec63de47fd6077bf5600`):

1. `scripts/agent/repl_input_loop.py`: `budget: ShutdownBudget | None = None` (line 75) with `_GRACEFUL_TIMEOUT_S: float = 10.0` (line 67) as the window when no budget is attached, used by `_accepts_work` (136), `_graceful_window` (142) and `_report_shutdown_refusal` (146). `AgentREPL.__init__` always supplies one budget (`scripts/agent/repl.py:90-96`). Two documentation files state the fallback as behavior: `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md:47` and `docs/23_agent/agent_02_runtime-architecture.md:158`, both naming `TestMidTurnSignalIsBounded`, which exists at `tests/agent/test_repl.py:1034`.
2. `scripts/agent/resource_shutdown_coordinator.py`: `_SHUTDOWN_TIMEOUT_S: float = 30.0` (line 54), read only at line 215 when built without a budget (`scripts/agent/repl.py:103-105` always supplies one), and `_SETTLE_TIMEOUT_S: float = 10.0` (line 58), returned by `_settle_seconds` (278-289) when `cfg.shutdown_settle_seconds` is not a positive number. `scripts/agent/config_builders.py:233-235` builds that field through `_get_or_default(cfg, ..., _get_float, 10.0)` and `scripts/agent/services/typed_validators.py:92-102` rejects bools and strings, so a config-loaded `AgentConfig` always carries a usable number. The no-budget step bound is not named in any `docs/` file.
3. `scripts/agent/repl_input_controller.py`: `get_input_controller()` (line 276) returns a process-shared instance created on first use. Four production call sites read it: `scripts/agent/repl_input_loop.py:83`, `scripts/agent/signal_handler.py:111` (after an injected-`controller` field at 98 and the accessor at 110-112), `scripts/agent/commands/cmd_session.py:255`, `scripts/agent/tool_approval.py:182`. `tests/agent/test_repl.py:46,49` and `tests/agent/test_repl_shutdown_machine.py:32,34` reset the shared instance around fixtures. `docs/23_agent/agent_13_reference-api-generated.md:148` documents it as "the process-shared controller", and the same shape exists for the stdin reader (`get_stdin_reader`, reference index line 181).
4. `scripts/agent/signal_handler.py`: the console control-event path (`_register_windows_fallback` 172-203, `_register_ctypes_fallback` 205-227) runs only on a non-POSIX platform. `pywin32` is not in the `pyproject.toml` `dependencies` list; it appears in `uv.lock` only as a `sys_platform == 'win32'` dependency of `mcp` and of the dev tool `semgrep` (`uv.lock:2240` and `:4122`, the latter inside the `semgrep` package block starting at line 4100). `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md:40` documents the Windows close, logoff, and shutdown events as beginning graceful shutdown. `tests/agent/test_signal_handler.py:6-9` states that the successful ctypes registration path cannot run on POSIX CI and covers only the failure path.
5. `scripts/agent/prompt_source.py`: `PromptSource.content` (43-50) falls back to the `default` entry, and its docstring states the shape "matches the historical lookup (requested name, then the default entry), which is guaranteed to exist by the reader"; the reader raises when `default` is absent (`_validate_entries`, 80-84). The only production call sites pass `ctx.conv.system_prompt_name` (`scripts/agent/startup.py:51`, `scripts/agent/services/config_reload.py:320`), and that field is declared once with its default value (`scripts/agent/context.py:113`: `system_prompt_name: str = "default"`) and never assigned elsewhere in `scripts/`.

## Problem
Each path adds a branch that no production configuration takes, and two of them are documented behavior while three are undocumented, so a reader cannot tell which are intentional contracts. The un-injected controller at the loop boundary is reset by test fixtures rather than injected, which is what blocks isolation there. The Windows path is currently unreachable on the deployed platform because its optional dependency is only pulled in transitively, and only on Windows.

## Reason for Change
The memo batch asks for an evaluation of compat-only features. This Plan performs that evaluation item by item and changes only what the evaluation confirms should change.

## Implementation Intent
Owner-facing recommendation, applied per `memo1.md` ("オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください"): keep the four paths that evidence shows are contracts or documented behavior, record each reason where the code owns it, and add the injection seam for the shared controller, which is the only item whose problem is structural rather than dead code.

| Item | Decision | Evidence that decides it |
|---|---|---|
| 1. loop `budget=None` + `_GRACEFUL_TIMEOUT_S` | Keep as a documented contract | Two documentation files state the fallback as behavior (Background 1); the Issue's Constraint forbids deleting a documented contract without owner approval |
| 2. coordinator `_SHUTDOWN_TIMEOUT_S`, `_SETTLE_TIMEOUT_S` | Keep, with the reason recorded in the constants block | `_SHUTDOWN_TIMEOUT_S` is the only bound a budget-less coordinator has, and the sibling HTTP coordinator's equivalent bound is documented at `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md:101`; `_SETTLE_TIMEOUT_S` guards a value that the config builder already validates, so it is a construction-path guard rather than a legacy path |
| 3. `get_input_controller()` | Keep the shared instance, add a constructor injection seam to `ReplInputLoop` | Four production call sites must read one instance for Ctrl-C to reach the live prompt (Background 3); the same class already supports injection in `SignalHandler`; the documented API calls the instance process-shared |
| 4. Windows console control-handler path | Keep the path; record that the pywin32 branch is dormant on this deployment and ctypes is the branch a Windows host actually takes | Windows events are documented behavior (Background 4); `pywin32` is undeclared, so a production Windows install would not have it and ctypes needs no dependency; deletion of either branch changes documented behavior and is deferred per Unknowns |
| 5. `PromptSource.content` fallback shape | Keep as a documented contract | The docstring states the shape and the reader guarantees the `default` entry (Background 5); the Issue's Constraint names this shape as a possible intentional contract |

## Requirements
- `REQ-001`: The loop budget fallback stays, and the owning module states in code that a loop built without a budget uses its own `_GRACEFUL_TIMEOUT_S` window, matching the two documentation statements.
- `REQ-002`: The coordinator's two fallback constants stay, and the constants block states which construction path each one serves.
- `REQ-003`: `ReplInputLoop.__init__` accepts an optional injected `ReplInputController`, defaulting to the process-shared instance, so a test can build a loop with its own controller without touching the shared singleton.
- `REQ-004`: The Windows console control-handler path stays, and the owning module states that the `pywin32` branch is dormant on this deployment because `pywin32` is not a declared dependency, and that the ctypes branch is the one a Windows host takes.
- `REQ-005`: The prompt-source lookup shape stays, and its docstring states that it is the contract for caller-selected prompt names rather than a compat leftover.
- `REQ-006`: No path, constant, import, or test is deleted by this Plan, so no orphan is possible; every decision is recorded in the Plan and in the owning code.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Modify: add the optional `controller` parameter to `__init__` and use it in place of the direct `get_input_controller()` call; add the budget-fallback decision comment to the class docstring | REQ-003's seam is the Issue's requested injection evaluation; REQ-001's decision must be stated where the fallback lives | REQ-001, REQ-003, REQ-006; AC-1, AC-2, AC-5 | `scripts/agent/repl_input_loop.py:83` calls `get_input_controller()` directly with no injection path; `scripts/agent/signal_handler.py:98,110-112` already holds an optional injected controller; the fallback uses are at lines 67, 136, 142, 146 (checked in Step 3) | `tests/agent/test_repl.py` (row 7); `tests/agent/test_repl_shutdown_machine.py`, `tests/agent/test_repl_error_handling.py` | Verified |
| `scripts/agent/resource_shutdown_coordinator.py` | Modify: the constants-block comment only; the constants and both read sites stay | REQ-002's keep decision must name the construction path each constant serves, which today only a pre-budget remark does | REQ-002, REQ-006; AC-1, AC-5 | `scripts/agent/resource_shutdown_coordinator.py:54,58` are the constants; `:215` is the only `_SHUTDOWN_TIMEOUT_S` read; `:278-289` is the only `_SETTLE_TIMEOUT_S` read; `scripts/agent/repl.py:103-105` always passes a budget; `rg -n "_SHUTDOWN_TIMEOUT_S" docs/` returns no match (checked in Step 3) | `tests/agent/test_resource_shutdown_coordinator.py` | Verified |
| `scripts/agent/repl_input_controller.py` | Modify: the `get_input_controller` docstring only | REQ-003's decision is to keep the shared instance; the contract sentence must say why four call sites share it and that the loop now accepts an injected instance | REQ-003, REQ-006; AC-1, AC-2 | `scripts/agent/repl_input_controller.py:276-281` is the shared accessor; the four production call sites are listed in Background 3; `docs/23_agent/agent_13_reference-api-generated.md:148` quotes the current one-line summary (checked in Step 3) | `tests/agent/test_repl_input_controller.py` | Verified |
| `scripts/agent/signal_handler.py` | Modify: comments in the Windows fallback region only; both registration branches stay | REQ-004's keep decision must record that the pywin32 branch is dormant here and ctypes is the reachable branch, which no comment states today | REQ-004, REQ-006; AC-1, AC-3, AC-5 | `scripts/agent/signal_handler.py:193-227` holds the pywin32 then ctypes path; `pyproject.toml` has no `pywin32` entry in `dependencies`; `uv.lock:2240,4122` list it only under `mcp` and `semgrep` with the `sys_platform == 'win32'` marker; the module-level event list at `:8,12,18` describes the path (checked in Step 3) | `tests/agent/test_signal_handler.py` | Verified |
| `scripts/agent/prompt_source.py` | Modify: the `content` docstring only | REQ-005's keep decision must state the shape as the caller-selected-name contract, not as a leftover shape | REQ-005, REQ-006; AC-1, AC-4, AC-5 | `scripts/agent/prompt_source.py:43-50` is the lookup; `scripts/agent/context.py:113` is the only declaration of `system_prompt_name` and no `scripts/` file assigns it; `registry/manifests/prompt_source.toml` holds `default`, `strict`, `creative` (checked in Step 3) | `tests/agent/test_prompt_source.py` | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify: one sentence in the shutdown-sequence section recording item 2's decision | The coordinator's no-budget bound and the settle guard are the only kept fallbacks with no documentation statement, so the decision record belongs next to the sequence that uses them | REQ-002; AC-1 | The section at `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:79-108` describes the bounded steps and `shutdown_settle_seconds` but names no fallback constant (checked in Step 3) | `uv run python tools/check_docs_quality.py` runs through `uv run python tools/run_validation_gates.py` | Verified |
| `tests/agent/test_repl.py` | Modify: add one test that builds a `ReplInputLoop` with an injected controller and asserts the loop uses it instead of the shared instance | REQ-003's seam would otherwise be unasserted, and the changed `__init__` lines must be covered | REQ-003; AC-2, AC-6 | `tests/agent/test_repl.py:46,49` reset the shared controller for isolation today; no test passes a controller to `ReplInputLoop` (`rg -n "ReplInputLoop\(" tests/` shows seven constructions, none with a controller) (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repl.py` | It is the only production construction site for the loop and the coordinator and always supplies one budget, which is why the no-budget paths are test-facing | REQ-001, REQ-002 |
| `scripts/agent/signal_handler.py` (injected-controller shape at lines 98, 110-112) | The precedent for the optional-controller seam REQ-003 adds to the loop | REQ-003 |
| `scripts/agent/config_builders.py`, `scripts/agent/services/typed_validators.py` | They show `shutdown_settle_seconds` is validated and defaulted at load, which is why `_SETTLE_TIMEOUT_S` is a construction-path guard | REQ-002 |
| `scripts/agent/startup.py`, `scripts/agent/services/config_reload.py`, `scripts/agent/context.py` | They show how the prompt name reaches `content` and that the name is never reassigned | REQ-005 |
| `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`, `docs/23_agent/agent_02_runtime-architecture.md` | They already state item 1's fallback and item 4's Windows events, which is the documentation evidence for the keep decisions | REQ-001, REQ-004 |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Line 101 documents the sibling coordinator's no-budget bound, the parallel for item 2's keep | REQ-002 |
| `tests/agent/test_repl_shutdown_machine.py` | It exercises the fallback window (lines 185-189, 348) and must keep passing unchanged | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001..REQ-005): all five items have a recorded decision — one row of the Design decision table plus a decision statement in the owning module's comment or docstring.
- AC-2 (REQ-003): `ReplInputLoop.__init__` accepts `controller`, defaults to the shared instance when it is not given, and a test asserts both halves; the production construction site at `scripts/agent/repl.py:94-96` is unchanged.
- AC-3 (REQ-004): `uv run python tools/check_compat_shims.py` still reports "All checks passed", and `uv run pytest tests/agent/test_signal_handler.py -q` passes unchanged.
- AC-4 (REQ-005): `uv run pytest tests/agent/test_prompt_source.py -q` passes unchanged; no `content()` behavior changed.
- AC-5 (REQ-006): no deletion: `rg -n "_GRACEFUL_TIMEOUT_S|_SHUTDOWN_TIMEOUT_S|_SETTLE_TIMEOUT_S|get_input_controller|win32api|WINFUNCTYPE" scripts/` reports the same constant and call-site set as before the change.
- AC-6 (REQ-003): the changed `scripts/agent/repl_input_loop.py` lines are covered: `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` passes.
- AC-7 (all): `uv run lint-imports` and `uv run python tools/run_validation_gates.py` report no violation.

## Tests
- REQ-003: new test in `tests/agent/test_repl.py`: build a `ReplInputLoop` passing an explicit controller and assert the loop uses it; keep the existing default-construction path asserted by the current constructions, which must still receive the shared instance.
- REQ-001: `tests/agent/test_repl_shutdown_machine.py::test_loop_without_a_budget_keeps_the_legacy_window` and the two `_GRACEFUL_TIMEOUT_S` patches (lines 1041, 348) must keep passing unchanged: they are the behavior lock for the kept fallback.
- REQ-002: the budget-less coordinator constructions in `tests/agent/test_resource_shutdown_coordinator.py` (lines 255, 496, 514, 530, 851, 867, 881) must keep passing unchanged.
- REQ-004: `tests/agent/test_signal_handler.py` must keep passing unchanged; its module docstring already records that the successful Windows registration path cannot run on POSIX CI.
- REQ-005: `tests/agent/test_prompt_source.py` must keep passing unchanged, including the fixture lookups for `default`, `strict`, and `creative` (lines 71-73).

## Documentation Impact
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`: add one sentence in the shutdown-sequence section recording that a coordinator built without a budget bounds its steps by its own 30 s constant and that the settle window falls back to its own constant when the config value is unusable (item 2's decision).
- No change to `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` or `docs/23_agent/agent_02_runtime-architecture.md`: both already state item 1's fallback as behavior, and both remain accurate.
- No change to `docs/23_agent/agent_13_reference-api-generated.md` unless `tools/generate_reference_table.py --check` reports drift after the `get_input_controller` docstring edit; the generated index quotes docstring summaries.
- The other decisions are recorded in module comments and docstrings, per the Issue's Documentation Impact line.

## Assumptions
- No production route builds the loop or the coordinator without the shared budget: `scripts/agent/repl.py` is the only production construction site for both (verified in Step 3), so the kept no-budget paths are exercised only by tests.
- The shared controller must stay shared: Ctrl-C handling reaches the live prompt because the signal handler and the loop read the same instance, so replacing the singleton with injection at all four call sites would break that, and is out of scope.
- The Windows path's success is unverifiable on this host: only the failure path is testable on POSIX (recorded in `tests/agent/test_signal_handler.py:6-9`), so the keep decision rests on the documentation statement of the documented events, not on a test.
- The three `Needs confirmation` items in the Issue are resolved by the recommended options in this Plan under the standing `memo1.md` instruction; each is recorded in Unknowns with the follow-up its deletion would need.
- The overlap with the replrev001 and replrev002 Plans on `scripts/agent/repl_input_loop.py` is compatible: those Plans edit the three unbound-guard message strings at lines 287, 419 and 421 and the `_report_degraded_refusal` signature at line 154 with its call-site argument at line 444; this Plan edits `__init__` (71-85), the class docstring, and a constants comment, and it keeps every guard and budget branch those Plans rely on (`tools/check_plan_target_overlaps.py` finding judged in Step 8b).
- The overlap with the replrev001 Plan on `tests/agent/test_repl.py` is compatible: that Plan adds unbound-guard assertions and this Plan adds an injected-controller test, in different test functions, and neither changes the fixtures or constructions the other reads (`tools/check_plan_target_overlaps.py` finding judged in Step 8b).
- The overlap on `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` with the startuprev001 and startuprev005 Plans is compatible: startuprev001 adds a reportability statement to the startup-validation section, startuprev005 changes one citation string in that section, and this Plan adds one sentence to the shutdown-sequence section; no sentence or claim is changed by more than one of them (`tools/check_plan_target_overlaps.py` finding judged in Step 8b).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-001 | Whether any deployment runs the agent on Windows (the Issue's first `Needs confirmation` item) | No repository statement of supported platforms; `rules/env.md` records Linux production, and `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md:40` documents the Windows close, logoff, and shutdown events without naming a supported host | Proceed with the recommended option: keep the path and record the dormant-pywin32 fact. If the owner confirms no Windows deployment, deletion of the whole non-POSIX block plus the two documentation clauses in `agent_07_05` is a separate follow-up Issue; if Windows is intended, the pywin32 branch alone can be dropped because `pywin32` is undeclared | False |
| UNK-002 | Whether the historical-lookup fallback shape in `PromptSource.content` is a documented contract or a legacy shape (the Issue's second `Needs confirmation` item) | The docstring calls it the historical shape and the reader guarantees the `default` entry, but no document states the caller-selected-name contract, and no `scripts/` path assigns a name other than `default` | Proceed with the recommended option: keep the shape and state the contract in the docstring. Recorded for the owner: because `system_prompt_name` is never assigned in `scripts/`, an unknown name today silently yields the `default` prompt, so a strict lookup that raises is the alternative the owner can order as a follow-up | False |
| UNK-003 | Whether the shutdown-budget `None` case is an intentional "no budget configured" contract (the Issue's third `Needs confirmation` item) | Two documentation files describe the fallback behavior; no file states the `None` case as a configured contract, and no configuration key can produce it | Proceed with the recommended option: keep it as a documented contract and state it in the loop's class docstring. If the owner declares the `None` case unsupported, making `budget` required is a separate follow-up that also touches the coordinator constants and seven test constructions | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repl_input_loop.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |
| `scripts/agent/resource_shutdown_coordinator.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |
| `scripts/agent/repl_input_controller.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |
| `scripts/agent/signal_handler.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |
| `scripts/agent/prompt_source.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `docs/`) |
| `tests/agent/test_repl.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `tests/`) |

## Design
- Decision table (above) is the Issue's Required Changes deliverable; only item 3 changes behavior-bearing code, and it is additive: an optional keyword parameter whose default reproduces today's call exactly.
- The seam mirrors an existing pattern in the same area: `SignalHandler` holds `controller: ReplInputController | None` and falls back to the shared accessor (`scripts/agent/signal_handler.py:98,110-112`). The loop gets the same shape once, at construction, because it reads the controller in more than one method and resolving once keeps those reads identical.
- The kept fallbacks are contracts with named owners: item 1 belongs to the loop's window policy, item 2 to the coordinator's own bounds, item 4 to the documented non-POSIX events, item 5 to the single-source prompt contract. Recording each reason in code is what turns an unevaluated branch into an evaluated decision, which is the Issue's Acceptance Criteria.
- Deletion is deliberately not performed for items 1, 2, 4 and 5: item 1's behavior is documented in two files, item 4's behavior is documented in one, item 5 is named by the Issue's own Constraint as a possible contract, and item 2's `_SETTLE_TIMEOUT_S` is a config-validation guard the config path cannot reach but a non-config construction can. Each is recorded in Unknowns with the follow-up its deletion needs.
- Path A classification: 7 target rows (5 `scripts/` files, 1 docs file, 1 test file), one additive optional parameter, no removed or changed public signature, no runtime-facing interface change, no database schema change.

## Implementation steps
1. **Phase 1: Failing test for the injection seam**
   - [ ] Add the injected-controller test to `tests/agent/test_repl.py` and run `uv run pytest tests/agent/test_repl.py -q` to record the red state against the current `__init__` (REQ-003; row 7)
2. **Phase 2: Implement the confirmed item**
   - [ ] Add the optional `controller` parameter to `ReplInputLoop.__init__` in `scripts/agent/repl_input_loop.py` and resolve it in place of the direct `get_input_controller()` call, leaving `scripts/agent/repl.py` unchanged (REQ-003; row 1)
   - [ ] Run `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_repl_error_handling.py tests/agent/test_agent_repl_tool_exec.py -q` to confirm the seam and the unchanged REPL behavior (REQ-001, REQ-003; rows 1 and 7)
3. **Phase 3: Record the keep decisions in code**
   - [ ] State item 1's contract in the `ReplInputLoop` class docstring in `scripts/agent/repl_input_loop.py`, and item 3's contract in the `get_input_controller` docstring in `scripts/agent/repl_input_controller.py` (REQ-001, REQ-003; rows 1 and 3)
   - [ ] Rewrite the `scripts/agent/resource_shutdown_coordinator.py` constants comment so each constant names the construction path it serves (REQ-002; row 2)
   - [ ] State item 4's decision in the `scripts/agent/signal_handler.py` Windows fallback comments, keeping both branches (REQ-004; row 4)
   - [ ] State item 5's contract in the `PromptSource.content` docstring of `scripts/agent/prompt_source.py` (REQ-005; row 5)
4. **Phase 4: Documentation and verification**
   - [ ] Add the one decision sentence to `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (REQ-002; row 6)
   - [ ] Confirm no deletion with the AC-5 `rg` set and confirm the compat gate with `uv run python tools/check_compat_shims.py` (REQ-004, REQ-006; AC-3, AC-5)
   - [ ] Run the module tests for every kept path: `uv run pytest tests/agent/test_signal_handler.py tests/agent/test_prompt_source.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_repl_input_controller.py -q` (REQ-001..REQ-005; AC-3, AC-4)
   - [ ] Run the `scripts/` coverage sequence of `rules/toolchain.md` section 7 and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (REQ-003; AC-6)
   - [ ] Run `uv run lint-imports` and `uv run python tools/run_validation_gates.py` for the changed files (all; AC-7)
5. **Phase 5: Deployment hand-off**
   - [ ] After the change is committed and pushed, hand off to `skills/deploy/SKILL.md`; deploying is the user's decision and carries an approval gate. The five `scripts/` targets are rsynced by `deploy.sh`, so no `cp` line changes (rows 1-5)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_repl.py` | Unit | `uv run pytest tests/agent/test_repl.py -q` | Red on the injected-controller test before Phase 2, green after; the existing constructions still receive the shared instance |
| REPL loop modules | Unit (regression) | `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_repl_tool_exec.py -q` | 169 passed across the four REPL modules at HEAD `438d7f666697298873baec63de47fd6077bf5600` before the change; the same count plus the new test after it (checked in Step 3) |
| kept-path module tests | Unit (regression) | `uv run pytest tests/agent/test_signal_handler.py tests/agent/test_prompt_source.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_repl_input_controller.py -q` | All pass with unchanged assertions; they are the behavior locks for items 1, 2, 4 and 5 |
| all five `scripts/` targets | Complexity baseline | `uv run radon cc <path> -s` once per target | Recorded baselines in Step 3: `repl_input_loop.py` `_await_turn` C (19), `_repl_loop` C (14); `resource_shutdown_coordinator.py` `_step_settle_writers` C (11), `_step_terminate_lifecycles` C (11); `repl_input_controller.py` `collect_multiline` B (9); `signal_handler.py` `_sigint_handler` A (5), `_register_windows_fallback` A (5); `prompt_source.py` `_validate_entries` B (8). Comment and docstring edits must not change any score, and the one added parameter must not raise `__init__` above its current band |
| all five `scripts/` targets | Dead-code baseline | `uv run vulture scripts/agent/repl_input_loop.py scripts/agent/resource_shutdown_coordinator.py scripts/agent/repl_input_controller.py scripts/agent/signal_handler.py scripts/agent/prompt_source.py --min-confidence 80` | No findings (ran clean in Step 3); the run must stay empty, which is what proves no constant or import became orphaned |
| all five `scripts/` targets | Security baseline | `uv run bandit -r scripts/ -c pyproject.toml -ll`; single-file scan of the five targets | Recorded baseline in Step 3: the CI gate (medium and above) reports nothing; the informational scan reports one Low finding, `B110:try_except_pass` at `scripts/agent/signal_handler.py:202`, which is the Windows fallback's deliberate except-pass and stays in place under the keep decision |
| compatibility gate | Static scan | `uv run python tools/check_compat_shims.py` | "All checks passed", as it is at HEAD `438d7f666697298873baec63de47fd6077bf5600` (checked in Step 3); the new decision comments must not introduce a leftover phrase the checker's phrase table bans |
| architecture contract | Static scan | `uv run lint-imports` | No violation: the new parameter adds no import and stays inside the `agent` package |
| `scripts/` coverage for this Plan's change | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, then with `--fail-under=90` | Baseline recorded in Step 3: no measurable diff-coverage lines at this HEAD (clean tree). Only `scripts/agent/repl_input_loop.py` gains changed statements under this Plan — the `__init__` parameter and its resolution — and row 7's test executes them; comment and docstring changes in the other four files are not coverage-measured statements |
| all changed files | Type and lint | `uv run mypy scripts/agent/repl_input_loop.py scripts/agent/resource_shutdown_coordinator.py scripts/agent/repl_input_controller.py scripts/agent/signal_handler.py scripts/agent/prompt_source.py`; `uv run ruff check` and `uv run ruff format --check` on the changed files | mypy Success; ruff check and format clean |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Documentation gate | `uv run python tools/check_docs_quality.py` through `uv run python tools/run_validation_gates.py` | No finding for the edited document |

## Risks
- **Risk**: injecting a controller that is not the shared instance disconnects Ctrl-C handling from the live prompt. → **Mitigation**: the parameter defaults to `get_input_controller()`, the production construction site is unchanged, and the new test asserts only the injected case; the shared-instance contract is stated in the `get_input_controller` docstring (REQ-003, AC-2).
- **Risk**: recording a keep decision reads like approval to leave an undocumented branch. → **Mitigation**: each keep decision names the platform, configuration, or construction path that reaches it in Unknowns or in the Design table, and the two paths whose deletion depends on an owner decision carry an explicit follow-up (UNK-001, UNK-003).
- **Risk**: a new decision comment trips the compatibility checker's leftover-phrase table. → **Mitigation**: AC-3 runs `tools/check_compat_shims.py`; the banned phrases are listed in `tools/_compat_leftover_phrases.py:44-81` and the new comments avoid them.
- **Risk**: the `get_input_controller` docstring edit drifts the generated API index. → **Mitigation**: `tools/generate_reference_table.py --check` runs as a pre-commit hook and in the gate sequence (AC-7); regenerate with `uv run python tools/generate_reference_table.py --type agent` if it reports drift.
- **Risk**: a kept no-budget path hides a real bug in a future construction that forgets the budget. → **Mitigation**: the fallbacks are stated as contracts rather than silently tolerated, and the tests that exercise them (`tests/agent/test_repl_shutdown_machine.py:185-189`, the budget-less coordinator constructions) name the behavior they lock.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the injected-controller test in `tests/agent/test_repl.py` and record the red state (row 7) | Completed | — | 20261220-083629 |  |
| 2 | Add the optional `controller` parameter in `scripts/agent/repl_input_loop.py` and run the REPL modules (rows 1 and 7) | Completed | — | 20261220-083629 |  |
| 3 | Record the keep decisions in the loop docstring, the singleton docstring, the coordinator constants comment, the signal-handler comments, and the prompt-source docstring (rows 1-5) | Completed | — | 20261220-083629 |  |
| 4 | Add the decision sentence to the startup-and-health document and run the text, compat, regression, coverage, architecture, and gate checks (rows 1-6) | Completed | — | 20261220-083629 |  |
| 5 | Hand off the `scripts/` deployment to `skills/deploy/SKILL.md` after commit and push (rows 1-5) | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-235452_01_scripts_agent_repl_input_loop.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261219-235452_02_scripts_agent_resource_shutdown_coordinator.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-235452_03_scripts_agent_repl_input_controller.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-235452_04_scripts_agent_signal_handler.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-235452_05_scripts_agent_prompt_source.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-235452_06_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261219-235452_07_tests_agent_test_repl.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261219-215120_replrev003_repl-compat-fallbacks.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-232936
- **Evidence revision**: 438d7f666697298873baec63de47fd6077bf5600
- **Related target files**: `scripts/agent/repl_input_loop.py`, `scripts/agent/resource_shutdown_coordinator.py`, `scripts/agent/repl_input_controller.py`, `scripts/agent/signal_handler.py`, `scripts/agent/prompt_source.py`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `tests/agent/test_repl.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Unresolved Questions (budget None case) | `scripts/agent/repl_input_loop.py` | 2, 3 | AC-1, AC-2, AC-5 | `tests/agent/test_repl.py`, `tests/agent/test_repl_shutdown_machine.py`, `tests/agent/test_repl_error_handling.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent; Problem (test isolation) | `scripts/agent/repl_input_loop.py` | 2, 3 | AC-1, AC-2, AC-5 | `tests/agent/test_repl.py`, `tests/agent/test_repl_shutdown_machine.py`, `tests/agent/test_repl_error_handling.py` | Derived from confirmed evidence |
| REQ-006 | Acceptance Criteria; Required Changes | `scripts/agent/repl_input_loop.py` | 2, 3 | AC-1, AC-2, AC-5 | `tests/agent/test_repl.py`, `tests/agent/test_repl_shutdown_machine.py`, `tests/agent/test_repl_error_handling.py` | Derived from confirmed evidence |
| REQ-002 | Summary; Target Files or Areas | `scripts/agent/resource_shutdown_coordinator.py` | 3 | AC-1, AC-5 | `tests/agent/test_resource_shutdown_coordinator.py` | Confirmed by repository evidence |
| REQ-006 | Acceptance Criteria; Required Changes | `scripts/agent/resource_shutdown_coordinator.py` | 3 | AC-1, AC-5 | `tests/agent/test_resource_shutdown_coordinator.py` | Derived from confirmed evidence |
| REQ-003 | Implementation Intent; Problem (test isolation) | `scripts/agent/repl_input_controller.py` | 3 | AC-1, AC-2 | `tests/agent/test_repl_input_controller.py` | Derived from confirmed evidence |
| REQ-006 | Acceptance Criteria; Required Changes | `scripts/agent/repl_input_controller.py` | 3 | AC-1, AC-2 | `tests/agent/test_repl_input_controller.py` | Derived from confirmed evidence |
| REQ-004 | Summary; Constraints (non-POSIX safety); Unresolved Questions (Windows deployment) | `scripts/agent/signal_handler.py` | 3 | AC-1, AC-3, AC-5 | `tests/agent/test_signal_handler.py` | Confirmed by repository evidence |
| REQ-006 | Acceptance Criteria; Required Changes | `scripts/agent/signal_handler.py` | 3 | AC-1, AC-3, AC-5 | `tests/agent/test_signal_handler.py` | Derived from confirmed evidence |
| REQ-005 | Summary; Constraints (documented contract); Unresolved Questions (historical lookup shape) | `scripts/agent/prompt_source.py` | 3 | AC-1, AC-4, AC-5 | `tests/agent/test_prompt_source.py` | Confirmed by repository evidence |
| REQ-006 | Acceptance Criteria; Required Changes | `scripts/agent/prompt_source.py` | 3 | AC-1, AC-4, AC-5 | `tests/agent/test_prompt_source.py` | Derived from confirmed evidence |
| REQ-002 | Summary; Target Files or Areas | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 4 | AC-1 | tests/agent/test_resource_shutdown_coordinator.py | Confirmed by repository evidence |
| REQ-003 | Implementation Intent; Problem (test isolation) | `tests/agent/test_repl.py` | 1 | AC-2, AC-6 | `tests/agent/test_repl.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-235452 -->
