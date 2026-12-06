# Define the execution-boundary contract for concurrency limits, health states and tool-error propagation

## Priority
High

## Summary
Issue `SHARED-C03` (execution order 3 of 6; original requirements `SHARED-H02`, `SHARED-H04`, `SHARED-H07`). Define and test one contract for the execution boundary of an MCP tool call: how concurrency limits are validated (absent, positive, zero, negative, unknown key), what each MCP health state means and which layer may dispatch in it, and how each error class propagates (result shape, health effect, retry interpretation).

## Background
Evidence labels follow `skills/DESIGN.md` Evidence labels. The source is `memo-issue.md` (Issue 03); each claim was re-checked against the repository on 2026-12-04.

Concurrency limits (`SHARED-H02`):
- `Explicit in code`: `ToolTransportInvoker` gives every configured server a semaphore, using the configured positive limit or a process-wide default ceiling when there is no entry; an explicit `0` or negative limit creates no semaphore, so the server is unlimited, and one warning is logged per key. A key naming no configured server logs a warning and is not applied.
- `Verified by test`: `tests/shared/test_tool_transport_invoker.py` pins zero-as-unlimited with the warning, a positive limit bounding the semaphore, and the opt-out from the default.
- `Documentation only`: the unlimited meaning of `0` or negative is documented as an intentional opt-out in `docs/23_agent/agent_08_03_configuration-tools-memory.md`; `docs/22_mcp/mcp_03_02_tool-registry.md` mentions only the unknown-key warning. No ADR under `docs/10_adr/` mentions an unlimited mode, so approval of it is not established.
- `Explicit in code`: the configuration path (`_get_dict`, used by `scripts/agent/config_section_builders.py`) checks only that `tool_concurrency_limits` is a dict; no value-type or range validation was found between the builder and the invoker. Correction: `test_mixed_value_types_are_accepted` in `tests/agent/services/test_typed_validators.py` uses integer values only, so it does not show that non-integers are accepted.
- `Strongly implied by code` (not executed): the consequence differs by value. A zero or negative number yields unlimited execution with a warning (the documented opt-out). A non-numeric value such as a string fails with a `TypeError` at the first dispatch, because the lazy semaphore setup compares `configured <= 0`; it fails late, not unlimited. `Needs confirmation`: the behavior for float and boolean values.
- Correction of the memo: the zero/negative behavior is a documented and tested design choice, not an accidental gap; what is missing is an approved contract and value validation.

Health states (`SHARED-H04`):
- `Explicit in code`: `McpServerHealthRegistry.get_state()` returns `HEALTHY` for an unregistered key. `McpServerHealthState.UNKNOWN` exists in the enum but no code or test references it; the caching/reference document states it is never observed.
- `Explicit in code`: `is_unavailable()` is not a pure getter: after the cooldown it moves `UNAVAILABLE` to `HALF_OPEN`, acquires the trial slot and returns `False`; the invoker rejects a second concurrent dispatch while a trial is in flight and releases the trial flag in a `finally` block on every exit path.
- `Verified by test`: `tests/shared/test_mcp_health.py` and `tests/shared/test_tool_transport_invoker.py` cover the single-shot trial, release on success, failure and an exception, and rejection while a trial is in flight with its availability hint.
- `Needs confirmation`: no test cancels a trial task (`asyncio.CancelledError`) or issues truly concurrent calls through the half-open window; the cancellation release rests on the `finally` backstop only. The only test using concurrent gathering concerns the limit (see the test file).
- `Strongly implied by code`: a tool routed to a server key unknown to the health registry is not blocked by health (`HEALTHY` default); routing authorization happens earlier in `ToolExecutor` through the runtime registry, and a missing transport yields a tool-class error.

Error propagation (`SHARED-H07`):
- `Explicit in code`: `ToolExecutor.execute()` converts routing failures to a result with `error_type="routing"`, no context and an empty `dispatch_stage`, with no transport call and no health recording.
- `Explicit in code`: gate rejections inside the invoker (health unavailable, half-open trial in flight, disabled server, missing transport) return `error_type="tool"`; the first two carry an advisory `DynamicAvailabilityHint`. A lifecycle `ensure_ready` failure is normalized to `error_type="transport"` and recorded as a health failure. A transport failure is counted, recorded as a health failure and carries the `dispatch_stage` the transport reported. A response whose tool result is an error counts as a tool error and marks the server healthy.
- Correction of the memo: routing errors are returned as results with their own `routing` class, not as tool-class results; the pre-dispatch gate rejections (disabled, missing transport, unavailable) are the ones classified as `tool`.
- `Needs confirmation`: whether classifying those pre-dispatch gate rejections as `tool` (rather than a distinct class) is the intended taxonomy for retry and operator interpretation.

Original requirement text, kept for the implementer:
- `SHARED-H02`: define one approved contract for absent, positive, zero, negative and unknown-key values; do not change an approved unlimited mode without an architecture decision.
- `SHARED-H04`: define the meaning of unregistered, unknown, degraded, unavailable and trial states and which layer may dispatch; preserve safe recovery behavior.
- `SHARED-H07`: define one error taxonomy with ownership, result shape, health effect and retry interpretation; keep the distinction between server availability and tool outcome.

Re-verification (2026-12-06, memo unchanged): the invoker, health registry (including the absence of any `UNKNOWN` reference and of any cancellation test in `tests/shared/test_mcp_health.py` and `tests/shared/test_tool_transport_invoker.py`), error-class and documentation claims hold. The two corrections above (test evidence, failure mode of non-numeric values) were made in this pass.

## Problem
- The unlimited meaning of a zero or negative limit is documented in one operations document and tested, but no approved decision or ADR states it. Value types and ranges are not validated at configuration time: an accidental zero or negative number removes concurrency protection with only one warning, and a non-numeric value fails late, at the first dispatch.
- The health state vocabulary contains a state no code uses, an unregistered key silently reads as healthy, and `is_unavailable()` mutates state, so the meaning of each state and the layer allowed to dispatch is implicit.
- Pre-call gate rejections, lifecycle failures, transport failures and tool errors differ in `error_type`, health effect and `dispatch_stage`, but the rule is not stated in one place, which can mislead retry, health and operator interpretation.

## Reason for Change
Concurrency admission, the circuit-breaker gate and the tool-versus-transport classification decide whether a call proceeds or may be retried, and a mistake changes behavior of side-effecting tools. The routing authority work (`SHARED-C02`) and the configuration boundary (`SHARED-C01`) come first so the contract is tested against one routing authority; no time-sensitive trigger exists beyond that ordering.

## Implementation Intent
- Obtain the owner decision on the unlimited mode first. If it is approved, make it an explicit, validated sentinel with the same meaning in the constructor and in reload validation; if it is not, reject non-positive values at validation time. Do not change the behavior before that decision.
- Decide whether `UNKNOWN` is part of the contract. Remove it only if unreferenced and not contractual; otherwise define when it is returned.
- State, in design text, the meaning of each health state and who may dispatch in it (routing authority decides eligibility; health only gates admission), keeping the single-trial and cancellation-release behavior.
- Define one error taxonomy table covering routing, pre-dispatch gate, lifecycle, transport and tool errors, with result shape, health effect, `dispatch_stage` and retry interpretation, and test each path.
- Remove duplicate internal-flow narration from the design documents; keep intent, boundaries, constraints and operational cautions.

## Target Files or Areas
- `scripts/shared/tool_transport_invoker.py`
- `scripts/shared/tool_executor.py`
- `scripts/shared/tool_executor_helpers.py`
- `scripts/shared/mcp_health.py`
- `scripts/shared/transport_dto.py`
- `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
- `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`
- Evidence only (not edit targets): `scripts/shared/runtime_tool_registry.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/typed_validators.py`, `scripts/agent/factory.py`, `config/agent.toml`, `tests/shared/test_tool_transport_invoker.py`, `tests/shared/test_mcp_health.py`, `tests/shared/test_tool_executor_routing.py`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`.

## Required Changes
- Inspect the configuration model and validators for `tool_concurrency_limits` and determine, with the owner, whether the unlimited mode is approved.
- Reject invalid values or introduce an explicit validated sentinel, and align the constructor and the reload validation (a validator outside the Target Files is a handoff to its owner).
- Test semaphore bounds for absent, positive, zero, negative and non-integer values, and the unknown-key warning.
- Inspect callers of the health registry and the runtime registry gating; decide whether `UNKNOWN` is used and remove it only if unreferenced and not contractual (the document that lists it belongs to another issue: record a handoff).
- Verify the single trial and its release on success, failure, exception and cancellation; add the missing cancellation and concurrent-call tests.
- Map every pre-call gate and dispatch exit and record the error class, result shape, health effect and `dispatch_stage` of each; verify them against the HTTP transport and the DTO.
- Test routing, lifecycle, tool and transport failures and the dynamic availability hints.
- Document the taxonomy and state invariants (operator interpretation) and remove duplicate internal-flow narration from the two owned documents.

## Constraints
- An approved unlimited mode must not be changed without an architecture decision; a missing approval is reported, not assumed.
- Routing remains decided by the runtime registry; health must not become a routing or authorization source.
- The advisory availability hint never gates, reroutes or retries a call.
- `scripts/shared/transport_dto.py` is also a Target File of open siblings (see Dependencies); changes must be merged with theirs, not overwritten.
- Documentation changes follow `skills/DESIGN.md` Docs content policy and "Avoid implementation-reference duplication".

## Acceptance Criteria
- [ ] No malformed or unintended value produces unlimited execution; the behavior for absent, positive, zero, negative and unknown-key values is defined, validated and tested, and a non-integer value is rejected at configuration or construction time instead of failing at the first dispatch.
- [ ] Configuration, runtime, tests and design agree on that contract.
- [ ] Unknown keys cannot bypass routing authorization.
- [ ] Half-open admits at most one trial, and its release on success, failure, exception and cancellation is tested.
- [ ] State descriptions and tests agree, including the status of `UNKNOWN`.
- [ ] Every error class has documented propagation, result shape, health effect and retry interpretation, and each path has a test.
- [ ] Documented behavior is checked against approved ADRs and tests; any implementation/design conflict is reported separately and not silently resolved.
- [ ] No unrelated file or generated block is hand-edited.
- [ ] The owned documentation focuses on intent, boundaries, constraints, decisions and operational cautions without obsolete issue names, dates or resolved alternatives.

## Testing Expectations
- Unit tests in `tests/shared/test_tool_transport_invoker.py` and `tests/shared/test_mcp_health.py` for the limit values, concurrent half-open calls and task cancellation of the trial owner.
- Tests for each error class through `ToolExecutor` (routing, pre-dispatch gates, lifecycle, transport, tool) asserting `error_type`, `dispatch_stage`, health effect and the availability hint.
- Regression run of `tests/shared/`, `tests/agent/` and `tests/mcp_servers/` affected suites.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on changed files, the module-size and architecture checks from `rules/toolchain.md`, and `uv run python tools/run_validation_gates.py` for the document changes; report exact results and any blocked check.

## Documentation Impact
Yes, limited to `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` and `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`: state the concurrency contract and its safety rationale, the meaning of each health state and who may dispatch, and the error taxonomy as an operator interpretation aid; remove duplicate internal-flow narration. Items without evidence are recorded as Needs Confirmation in the governance ledger. No signature index, file tree or configuration-key table.

## Out of Scope
- Configuration isolation and secret-safe validation (`SHARED-C01`) and routing authority and metadata (`SHARED-C02`).
- Dedup, ledger and compatibility API work (`SHARED-C04`) and the document that lists the health enum (`docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`): record a handoff to its owner.
- LLM streaming retry (`SHARED-C05`).
- Changing an approved ADR decision or the approved unlimited mode without an architecture decision.
- Audit emission and the write-outcome vocabulary, owned by the audit and shell issues.

## Dependencies
- Depends on `issues/20261204-102136_shared001_config-isolation-secret-safety.md` (`SHARED-C01`): execute after it, as ordered in the source memo; it owns the configuration boundary this contract validates against.
- Depends on `issues/20261204-102137_shared002_runtime-routing-authority.md` (`SHARED-C02`): execute after it, as ordered in the source memo. `Needs confirmation` whether the order is technically required: this issue reads `runtime_tool_registry.py` only as evidence, shares no Target File with `SHARED-C02` and does not use its typed drift outcome.
- Blocks `issues/20261204-102137_shared005_llm-streaming-partial-contract.md` (`SHARED-C05`) and `issues/20261204-102137_shared006_shared-docs-cleanup.md` (`SHARED-C06`).
- Overlap to coordinate (sibling check, 2026-12-04): `scripts/shared/transport_dto.py` is also listed as a target or reference by the open `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`, `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md` and `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md` (outcome and intent contract). They are not blockers; whichever lands second must re-verify its edits against the file as changed by the first. No open sibling targets `tool_transport_invoker.py`, `mcp_health.py` or `tool_executor.py`.
- Archived siblings (`issues/done/20261120-115840_mcpdl001_approval-grant-intent.md`, `issues/done/20261119-140512_mcpai005_structured-execution-context.md`, `issues/done/20261130-093455_filemcp003_applied-audit-failed-outcome.md`) shaped the invoker and DTO and do not cover this contract; re-verify the wording against current source.

## Unresolved Questions
- `不明` (`Needs confirmation`): is an unlimited mode for `tool_concurrency_limits` (zero or negative) approved? It is documented and tested but no ADR states it. The decision belongs to the repository owner and decides whether values are rejected or become a validated sentinel.
- `不明` (`Needs confirmation`): does cancelling the trial owner release the half-open slot under real task cancellation? The `finally` backstop suggests yes; no test proves it.
- `不明` (`Needs confirmation`): is `error_type="tool"` the intended class for pre-dispatch gate rejections (disabled server, missing transport, health unavailable)? Retry and operator interpretation depend on it.
- `不明` (`Needs confirmation`): is `McpServerHealthState.UNKNOWN` contractual (for example, consumed by a health contract outside `scripts/shared/`)? No reference was found under `scripts/` or `tests/`.
- `不明` (`Needs confirmation`): who owns edits to `scripts/shared/transport_dto.py` when the three open siblings also change it? The source memo assigns the file to this issue only.
- `不明` (Needs confirmation): how float and boolean values of `tool_concurrency_limits` behave in the semaphore setup, which decides whether the validation must also reject them.
- Assumption: ordering after `SHARED-C01` and `SHARED-C02` is retained from the source memo.

## AI Implementation Instruction
- Keep changes within the Target Files; treat evidence files and the caching/reference document as read-only and write handoffs for their owners.
- Do not change the unlimited-mode behavior until the owner decision is recorded; if it is missing, stop and report the open question.
- Keep health out of routing and authorization decisions; the availability hint stays advisory.
- Re-read `transport_dto.py` before editing and merge with any sibling change; never revert a sibling edit.
- Do not hand-edit generated blocks or add signature indexes, file trees or key tables to documentation.
- Report implementation/design conflicts separately instead of resolving them silently.
- Do not include secrets or credential values in code, tests or documents.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261204-102137
- **Related target files**: `scripts/shared/tool_transport_invoker.py`, `scripts/shared/tool_executor.py`, `scripts/shared/tool_executor_helpers.py`, `scripts/shared/mcp_health.py`, `scripts/shared/transport_dto.py`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`, `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`
