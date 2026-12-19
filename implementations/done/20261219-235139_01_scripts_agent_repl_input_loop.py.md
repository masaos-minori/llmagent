## Goal

- Remove the unused `ctx` parameter from `ReplInputLoop._report_degraded_refusal` and the matching argument at its single call site in `_repl_loop`, keeping the degraded-turn refusal behavior identical (REQ-001: the method signature carries no parameter its body never reads).

## Scope
**Release unit**: N/A: not part of a release unit

- **In-Scope**: the signature at `scripts/agent/repl_input_loop.py:154` and the call at `scripts/agent/repl_input_loop.py:444`.
- **Out-of-Scope**: the refusal text, the `_TurnFlow.NEXT` return value, the `ctx.session.is_degraded` guard at the call site, and the UNK-01 clearing seam (`scripts/agent/session.py:103`, `Session.clear_degraded`, untouched).

## Assumptions

- Owner decision (Plan UNK-01, non-blocking, resolved with the recommended option): drop the parameter rather than keep it with a comment; the documented clearing seam places clearing at the turn boundary as a command or health check (`scripts/agent/session.py:103-108`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:62`), which does not read the context inside this method. Restoring it later is a one-line signature change on the same method.
- `scripts/agent/repl_input_loop.py:154` is the only definition and `scripts/agent/repl_input_loop.py:444` the only call in `scripts/` or `tests/` (`rg -n "_report_degraded_refusal" scripts/ tests/` verified again in this cycle); no test references the method by name, so no test call needs updating.
- The overlap on this file with the replrev001 and replrev003 Plans is compatible: replrev001 edits only the three `RuntimeError` message strings, replrev003 adds an optional `controller` parameter to `__init__` plus comment text, and neither touches the `_report_degraded_refusal` signature or its call site (recorded in all three Plans' Assumptions; the `check_plan_target_overlaps.py` finding is judged here).
- The `tools/check_plan_citations.py` run on the Plan reports one `far` finding for the `scripts/agent/session.py:103-108` citation (symbol-match artifact: `clear_degraded` is at line 103 and its docstring spans to 108 as the Plan describes); direct read confirms the Plan's claim, so no Plan correction is needed.

## Design decisions

- Signature change only: the method body (`self._view.write_warning(...)`, `return _TurnFlow.NEXT`) stays byte-identical, and the call site keeps its guard `if ctx.session.is_degraded:` unchanged; only the argument is dropped.

## Alternatives considered

- Keep `ctx` with a comment explaining the future clearing seam: rejected by the owner decision recorded in the Plan (Plan UNK-01 resolution), because the seam's documented location does not need `ctx` on this method and an unused parameter is dead API surface.

## Implementation
### Target file
`scripts/agent/repl_input_loop.py`

### Procedure
1. In `_report_degraded_refusal`, change the signature from `def _report_degraded_refusal(self, ctx: "AgentContext") -> "_TurnFlow":` to `def _report_degraded_refusal(self) -> "_TurnFlow":`.
2. At the call site in `_repl_loop`, change `flow = self._report_degraded_refusal(ctx)` to `flow = self._report_degraded_refusal()`.

### Method
- Two targeted edits in the existing method definition and its single call; the guard condition `if ctx.session.is_degraded:` above the call stays unchanged and still reads `ctx` there.

### Details
- The method body never reads `ctx` (verified by direct read: the body only calls `self._view.write_warning` and returns `_TurnFlow.NEXT`).
- After the change, check whether the `AgentContext` forward reference in this file still has other uses before touching any import; `AgentContext` is used in other signatures in the file (for example `_dispatch_line`), so no import change is needed.

## Compatibility considerations

- N/A: `rg -n "_report_degraded_refusal" scripts/ tests/` shows no other caller or test reference; the def and call lines are executed by the REPL test modules.

## Security considerations

- N/A: parameter removal only; behavior and outputs unchanged.

## Rollback considerations

- N/A: revert the commit; restoring the parameter is a one-line signature change if the future clearing seam ever needs it.

## Validation plan

- `rg -n "_report_degraded_refusal" scripts/agent/repl_input_loop.py` reports exactly the def line without `ctx` and the call line without the argument (Plan Phase 2, AC-1).
- `uv run pytest tests/agent/test_repl.py tests/agent/test_repl_error_handling.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_agent_repl_tool_exec.py -q` passes with 169 passed (Plan Phase 2, AC-2); `tests/agent/test_repl_error_handling.py::test_degraded_session_refuses_next_turn` is the behavior lock (Plan row 1 Related Tests).
- The `scripts/` coverage sequence of `rules/toolchain.md` section 7 then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (Plan Phase 2, AC-4).
- `uv run python tools/run_validation_gates.py` reports no finding for `scripts/agent/repl_input_loop.py` (Plan Phase 2).

## Completion criteria

- `_report_degraded_refusal` takes no `ctx` parameter, its only call site passes no argument, the degraded-turn refusal test still passes, and the validation sequence is green.

## Out of Scope

- The UNK-01 clearing seam implementation (`Session.clear_degraded` and its clearing criteria).
- Any change to the refusal text, the returned `_TurnFlow`, or the `ctx.session.is_degraded` guard.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the `ctx` parameter and the call-site argument | Completed | 20261220-082018 | 20261220-082018 | Changed files: `scripts/agent/repl_input_loop.py`; def at 154 without `ctx`, call at 444 without the argument, guard unchanged |
| 2 | Add or update tests per Validation plan | N/A | — | — | Existing `test_degraded_session_refuses_next_turn` is the behavior lock; no test change in this Plan |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-082616 | 20261220-082616 | Four REPL modules: 170 passed; mypy clean; ruff clean; end-of-batch coverage run + diff-cover pending |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | No `docs/` change in this Plan |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (signature without the unused parameter); `REQ-002` (behavior unchanged, tests green)
- **Source issue**: `issues/20261219-215119_replrev002_unused-ctx-parameter.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-232039_replrev002_unused-ctx-parameter.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-235139
- **Related target files**: `scripts/agent/repl_input_loop.py`
