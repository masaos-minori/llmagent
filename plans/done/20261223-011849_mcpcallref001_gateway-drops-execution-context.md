## Goal
- Every tool call that passes through `RepositoryGateway` reaches the HTTP transport with its `ToolExecutionContext`, so it is sent instead of refused.

## Priority
High

## Scope
- **In-Scope**: Add a required `ToolExecutionContext` parameter to `RepositoryGateway.execute()` and `_gate_write()`; pass `pc.context` from `tool_runner._execute_prepared_call()`; update the tests that pin the old call shapes; add one seam test down to a mocked HTTP layer.
- **Out-of-Scope**: The transport refusal rule; grant verification; policy preflight; gateway audit record content (issue mcpcallref002); any fallback context.
- **Dependencies**: This change blocks issue mcpcallref002 (same method); it has no dependency of its own.

## Background
`agent.factory` builds a `RepositoryGateway` unconditionally and `tool_runner._execute_prepared_call()` uses it whenever present. `HttpTransport.call()` refuses a call without a logical call id (mcpdl001 AC-3).

## Problem
`RepositoryGateway.execute()` and `_gate_write()` call `ToolExecutor.execute(tool_name, args)` with no context, and the runner does not pass `pc.context` to the gateway. `HttpTransport.call()` then returns `error_type="routing"` and sends nothing. The `X-Idempotency-Key` and `X-Execution-Mode` headers are lost.

## Reason for Change
No tool call from the LLM tool loop can succeed with the current source. This blocks the next deploy.

## Implementation Intent
Make the context a required keyword-only argument of the gateway and forward it unchanged on both branches. Cover the gateway-to-transport seam with one test that stubs only route resolution, operation classification, preflight, and the HTTP layer.

## Requirements
- `REQ-001`: `RepositoryGateway.execute()` and `_gate_write()` take a required `ToolExecutionContext` with no default, and both `ToolExecutor.execute()` calls in the gateway pass it unchanged.
- `REQ-002`: `tool_runner._execute_prepared_call()` passes `pc.context` to the gateway.
- `REQ-003`: A READ call and a granted write call through the real gateway and the real executor each send one HTTP request whose `X-Idempotency-Key` equals the context `call_id` and whose `X-Execution-Mode` equals the context `execution_mode`.
- `REQ-004`: Grant verification and preflight behavior do not change, and a preview or applied mode reaches the server as prepared.
- `REQ-005`: Every test that calls `gateway.execute()` or pins the gateway or executor call shape matches the new signature.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repository_gateway.py` | Modify `execute()` and `_gate_write()` to require a keyword-only `context` and forward it as `context=` to both executor calls. | Both executor calls drop the context. | `REQ-001`, `REQ-004` / `AC-1`, `AC-2` | `scripts/agent/repository_gateway.py` `return await self._executor.execute(tool_name, args)` in `execute()` and `result = await self._executor.execute(tool_name, args)` in `_gate_write()` (checked in Step 2) | `tests/agent/test_repository_gateway.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify the gateway call in `_execute_prepared_call()` to pass `context=pc.context`. | The runner does not hand the prepared context to the gateway. | `REQ-002` / `AC-1` | `scripts/agent/tool_runner.py` `return await gateway.execute(ctx, name, args, grant=pc.grant)` (checked in Step 2) | `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_approval_preflight.py` | Verified |
| `tests/agent/test_repository_gateway.py` | Modify every `gw.execute()` call and executor-call assertion to the new signature, and add the seam test. | The calls omit the new required argument and no test crosses the gateway to the transport. | `REQ-003`, `REQ-005` / `AC-1`, `AC-3` | `tests/agent/test_repository_gateway.py` `executor.execute.assert_awaited_once_with("list_directory", {"path": "/tmp"})` (checked in Step 2) | itself | Verified |
| `tests/agent/test_tool_runner.py` | Modify the three context-less executor assertions of the real-gateway cases to expect `context=`. | The assertions pin the context-less call. | `REQ-005` / `AC-3` | `tests/agent/test_tool_runner.py` `executor.execute.assert_awaited_once_with("write_file", {})`, `("read_text_file", {})`, `("shell_run", {"command": "ls"})` (checked in Step 2) | itself | Verified |
| `tests/agent/test_tool_approval_preflight.py` | Modify the gateway-call assertion to include `context=pc.context`. | The assertion pins the old runner-to-gateway call and would fail; the source issue does not list this file. | `REQ-002`, `REQ-005` / `AC-3` | `tests/agent/test_tool_approval_preflight.py` `gateway.execute.assert_awaited_once_with(ctx, "read_text_file", {"path": "/tmp/f"}, grant=None)` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/tool_executor.py` | `execute()` takes `context` and forwards it unchanged. | `REQ-001`, `REQ-003` |
| `scripts/shared/http_transport.py` | Refusal of a missing context and the two headers. | `REQ-003` |
| `scripts/shared/transport_dto.py` | `ToolExecutionContext` definition. | `REQ-001` |
| `scripts/agent/tool_preparation.py` | `PreparedToolCall.context` is non-optional. | `REQ-002` |
| `scripts/agent/factory.py` | Builds the gateway unconditionally. | `REQ-002` |
| `tests/integration/test_agent_mcp_integration.py` | `_make_http_executor()` shows how to build a real executor with a stubbed route. | `REQ-003` |
| `docs/23_agent/agent_02_runtime-architecture.md` | Names `RepositoryGateway.execute()` as the write gate; no change expected. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-002`, `REQ-003`): A READ call and a granted write call through the gateway each send one HTTP request carrying `X-Idempotency-Key` equal to the context `call_id` and `X-Execution-Mode` equal to the context `execution_mode`.
- `AC-2` (`REQ-001`, `REQ-004`): `RepositoryGateway.execute()` has no default for `context`, both of its `ToolExecutor.execute()` calls pass it, and the existing grant and preflight tests pass with unchanged assertions on their outcomes.
- `AC-3` (`REQ-005`): `tests/agent/test_repository_gateway.py`, `tests/agent/test_tool_runner.py`, and `tests/agent/test_tool_approval_preflight.py` pass.

## Tests
- `REQ-003`: New seam test in `tests/agent/test_repository_gateway.py`: real `ToolExecutor` and `HttpTransport` over a mocked HTTP layer (`httpx.MockTransport` or `respx`), route resolution stubbed; one READ case and one granted WRITE case, one of them with `execution_mode="preview"`. The test MUST fail before the source change.
- `REQ-001`, `REQ-004`, `REQ-005`: Updated existing cases in the three test modules.

## Documentation Impact
N/A: no `docs/` change. `docs/23_agent/agent_02_runtime-architecture.md` names the method without its signature.

## Assumptions
- The new parameter is keyword-only, so the positional order of `ctx`, `tool_name`, `args`, `grant` stays as it is.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None. The deployed tree state reported by the issue was not re-checked; it does not change any target row. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repository_gateway.py` | Modify | Medium | 1 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Medium | 10 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_repository_gateway.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_approval_preflight.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: changes the signature of a runtime interface and more than three files.
- Signature: `execute(ctx, tool_name, args, grant=None, *, context: ToolExecutionContext)`; `_gate_write()` takes the same keyword-only `context`. `ToolExecutionContext` comes from `shared.transport_dto`, already imported by the module for `ToolCallResult`; no new layer edge.
- Alternative rejected: an optional context with a generated fallback. It would hide a missing context and would send a call id that the audit and call-state records do not know.
- Callers: `scripts/agent/tool_runner.py` is the only production caller of `gateway.execute()`. The approval dry-run preview calls the executor directly with a context and is not affected.
- Consumer scan (`RepositoryGateway.execute`): the docs hit is a reference row; the test hits are target rows; `rg` found the mock assertion in `tests/agent/test_tool_approval_preflight.py`.
- Fallout: module sizes are 8349 B and 29060 B (gate 32768 B); not affected. No new tool, inventory, or generated block.

## Implementation steps
1. **Phase 1: Forward the context**
   - [ ] Add the required keyword-only `context` to `execute()` and `_gate_write()` and pass it to both executor calls (`REQ-001`, `REQ-004`; `scripts/agent/repository_gateway.py`).
   - [ ] Change the gateway call to pass `context=pc.context` (`REQ-002`; `scripts/agent/tool_runner.py`).
2. **Phase 2: Tests**
   - [ ] Add the seam test and update the existing calls and assertions (`REQ-003`, `REQ-005`; `tests/agent/test_repository_gateway.py`).
   - [ ] Update the executor assertions of the real-gateway cases (`REQ-005`; `tests/agent/test_tool_runner.py`).
   - [ ] Update the gateway-call assertion (`REQ-005`; `tests/agent/test_tool_approval_preflight.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands, including the coverage threshold of `rules/toolchain.md` section 7 (`REQ-001`; `scripts/agent/repository_gateway.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/tool_runner.py`).

### Release units
**Unit**: gateway-context | **Phases**: 1, 2 | **Reason**: the required argument breaks the existing test calls until the tests are updated.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Three agent test modules | Unit / seam | `uv run pytest tests/agent/test_repository_gateway.py tests/agent/test_tool_runner.py tests/agent/test_tool_approval_preflight.py` | All pass | 232 passed |
| `scripts/agent/` | Lint | `uv run ruff check scripts/ tests/` | No findings | Pass |
| `scripts/agent/` | Types | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No issues | Pass |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed lines against master (20417 passed, 1 skipped); file coverage: repository_gateway.py 98%, tool_runner.py 99% |
| Repository | Gates | `uv run python tools/run_validation_gates.py` | All applicable gates pass | Pass |

## Risks
- **Risk**: A test or caller outside the listed files calls `gateway.execute()` without `context`. → **Mitigation**: The argument has no default, so the call raises `TypeError` in the test run; `rg` found no other caller.
- **Risk**: The seam test stubs too much and passes without crossing the transport. → **Mitigation**: Assert on the request captured by the mocked HTTP layer, and run the test once before the source change to see it fail.
- **Risk**: Grant verification or preflight order changes by accident. → **Mitigation**: Change only the call arguments; the existing grant and preflight tests keep their outcome assertions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Forward the context | Completed | — | 20261223-131916 |  |
| 2 | Tests | Completed | — | 20261223-131916 |  |
| 3 | Verification and deployment hand-off | Completed | — | 20261223-131916 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-094225_01_scripts_agent_repository_gateway.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-094225_02_scripts_agent_tool_runner.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003809_mcpcallref001_gateway-drops-execution-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-011849
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/repository_gateway.py`, `scripts/agent/tool_runner.py`, `tests/agent/test_repository_gateway.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_approval_preflight.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Acceptance Criteria | `scripts/agent/repository_gateway.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_repository_gateway.py` | Explicit in issue |
| REQ-004 | Constraints | `scripts/agent/repository_gateway.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_repository_gateway.py` | Explicit in issue |
| REQ-002 | Required Changes; Problem | `scripts/agent/tool_runner.py` | 1, 3 | AC-1 | `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_approval_preflight.py` | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria | `tests/agent/test_repository_gateway.py` | 2 | AC-1, AC-3 | `tests/agent/test_repository_gateway.py` | Explicit in issue |
| REQ-005 | Required Changes; repository evidence (preflight test assertion) | `tests/agent/test_repository_gateway.py` | 2 | AC-1, AC-3 | `tests/agent/test_repository_gateway.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; repository evidence (preflight test assertion) | `tests/agent/test_tool_runner.py` | 2 | AC-3 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Problem | `tests/agent/test_tool_approval_preflight.py` | 2 | AC-3 | `tests/agent/test_tool_approval_preflight.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; repository evidence (preflight test assertion) | `tests/agent/test_tool_approval_preflight.py` | 2 | AC-3 | `tests/agent/test_tool_approval_preflight.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-094225 -->
