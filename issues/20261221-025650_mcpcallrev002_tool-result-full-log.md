# Stop passing unbounded unmasked tool-result text to the logger

## Priority
Medium

## Summary
`_emit_tool_result` sends the full text of any tool result longer than 500 characters to `logging.getLogger("agent.tool_runner")` with no length cap and no masking, while the CLI display path gets only a line/char summary. No redaction filter is attached to any `agent.*` logger, so the moment a log destination is decided the entire content tools read (file contents, command output, API responses) would be written raw.

## Background
`scripts/agent/tool_runner.py` `_emit_tool_result`: `logger.info("Tool result %s (full): %s", name, text)` fires for every result above `_TOOL_RESULT_MAX_CHARS = 500`, with the display side receiving only `f"{n_lines} lines / {len(text)} chars (truncated)"`. Masking exists only on the args/preview side: `agent.secrets_masker.mask_secrets` is used in `tool_output.py`'s approval preview and denial text; `rg` finds zero `attach_redaction_filter` call sites under `scripts/agent/` — the `_RedactionFilter` reaches only loggers created through `shared.logger.Logger`. A handler inventory run confirmed `agent.tool_runner` currently has no handlers, `propagate=True`, and the root fallback is `logging.lastResort` at WARNING, so today the INFO line reaches no destination: the exposure is latent, gated on the open logger-port decision `issues/20261220-235029_startuprev003_agent-log-port-decision.md`. The same leak class was already removed from the persistence side by `issues/done/20261031-180407_memlogleak001_memory-persist-logs-messages.md`, whose rationale names tool result content explicitly. The 500 limit is a hardcoded module constant while the LLM-facing limits are config-driven (`ctx.cfg.tool.tool_result_max_llm_chars`, `tool_results_turn_max_chars`), and `tool_result_audit.record_transport_failure` carries a second `result.output[:500]` literal.

## Problem
Tool results are the widest uncontrolled content surface in the agent (whatever a file-read, shell, or GitHub tool returned). The log path currently has neither the display cap nor the masking the other surfaces apply; when the agent.log destination decision lands, this becomes a bulk leak of tool-read data plus unbounded log growth.

## Reason for Change
Every sibling surface already caps or masks this content; the log path is the remaining hole, and the repository has already ruled this exact leak unacceptable once (memlogleak001).

## Implementation Intent
Replace the full-text INFO line with either a DEBUG-level line or a summary line passed through `mask_secrets` with an explicit cap, and unify `_TOOL_RESULT_MAX_CHARS` and the `[:500]` literal into one config-driven (or single shared constant) value. Land the change together with (or before) the logger-port decision so a destination is never attached to an uncapped emitter.

## Target Files or Areas
- `scripts/agent/tool_runner.py` (`_emit_tool_result`, `_TOOL_RESULT_MAX_CHARS`)
- `scripts/agent/tool_result_audit.py` (`record_transport_failure` literal)
- `tests/agent/test_tool_runner.py`

## Required Changes
- No unbounded, unmasked tool-result text reaches any logger level that ships to a destination.
- One shared/capped length source replaces both 500 literals.
- A test asserts the logged line is masked/capped (or debug-only).

## Constraints
- Debug-level full text is acceptable only if the repo's log-level posture keeps debug off by default (state the posture in the chosen route).
- CLI display behavior unchanged.
- The startuprev003 `Logger`-vs-`getLogger` contract decision is not made here; this issue only makes the emitter safe under either outcome.

## Acceptance Criteria
- With a destination attached (test handler), the emitted tool-result log line is capped and masked (or absent at production levels).
- `rg` finds no remaining `[:500]`-style duplicate literal for tool-result lengths.

## Testing Expectations
Targeted pytest on `tests/agent/test_tool_runner.py` with a capturing handler. No full-suite run.

## Documentation Impact
If tool-execution documentation describes log content expectations, confirm one sentence reflects the capped/masked posture. No new page.

## Out of Scope
The logger-port/`Logger`-vs-`getLogger` decision itself (startuprev003); secrets-masker policy; audit-store record content (governed by the audit append protocol).

## Dependencies
- `issues/20261220-235029_startuprev003_agent-log-port-decision.md` (open) — the decision that would expose this emitter; coordinate sequencing.
- `issues/done/20261031-180407_memlogleak001_memory-persist-logs-messages.md` (landed) — the settled posture this issue extends to the tool path.

## Unresolved Questions
- DEBUG-with-mask vs capped-summary-at-INFO is the route choice (`Needs confirmation`, tied to the startuprev003 level posture).

## AI Implementation Instruction
Pick the route after checking startuprev003's current state; change only the emitter and the two length literals plus tests. Do not attach redaction filters process-wide as a workaround.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-025650
- **Related target files**: `scripts/agent/tool_runner.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/secrets_masker.py`
