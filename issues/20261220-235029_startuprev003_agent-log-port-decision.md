# Record the repo-wide decision on the agent logging port

## Priority
Medium

## Summary
`scripts/shared/logger.py` documents `Logger` as the entry-point logging port and tells library modules to use `logging.getLogger(__name__)`, yet a large share of `scripts/agent/` modules uses `Logger` with the agent log path because the agent process configures no root handler. Record which contract is correct and which modules follow it.

## Background
`issues/done/20261214-092811_startuprev005_centralize-agent-log-path.md` centralized the log path literal for the startup modules and recorded this exact contract contradiction as an unresolved repo-wide question (`不明`), explicitly placing the `Logger`/`getLogger` conversion out of its scope. The startup path shows the split directly: `scripts/agent/startup.py`, `startup_validation.py`, `startup_mcp_starter.py`, `startup_component_init.py`, `startup_reporter.py`, and `agent/services/routing_drift.py` log through `Logger` to the agent log file, while `scripts/agent/startup_banner.py` and other startup-adjacent modules use `logging.getLogger(__name__)`. `rg` across `scripts/` shows the agent process installs no root handler, so a plain `getLogger` line reaches only logging's lastResort stderr handler at WARNING and above, and its debug lines are dropped. No governance document records the decision.

## Problem
Startup diagnostics are split across two destinations: operators following the operations documentation read the agent log file and see only part of the startup sequence, and a maintainer cannot tell which port a new agent module should use because the documented contract and the shipped convention disagree.

## Reason for Change
The split is now visible inside one bounded path (the startup sequence), which makes the missing decision cheap to settle and expensive to keep postponing: every new agent module inherits the ambiguity.

## Implementation Intent
A decision record, not a conversion. Decide whether `scripts/shared/logger.py`'s entry-point-only contract is relaxed to cover agent modules that must reach the agent log file, or whether the agent process gains a root handler so `logging.getLogger` reaches the same file. Record the chosen contract, the module classes it applies to, and the migration class that a later change may execute per module.

## Target Files or Areas
- `scripts/shared/logger.py` (contract text)
- `scripts/agent/` startup and runtime modules that choose each port (inventory in the decision record)
- `docs/40_shared/` shared-infra overview and `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

## Required Changes
- Produce a recorded decision: which port agent modules use, and why.
- Record the current inventory of modules per port, verified from imports rather than text grep.
- State whether a root handler is added, or whether the `Logger` contract text is amended.
- Note the module classes that stay exempt (entry points, tools that own their own log file).

## Constraints
- Decision-record issue only: no bulk logging conversion in this issue.
- Any later conversion must keep `AGENT_LOG_PATH` as the single path literal, per `issues/done/20261214-092811_startuprev005_centralize-agent-log-path.md`.
- The decision must not move secrets or secrets-masked content into a new destination.

## Acceptance Criteria
- A recorded decision exists in the repository (ADR or shared-infra rule section) that states the port each module class uses.
- The inventory it cites is verified from the import graph, not from text search.
- `scripts/shared/logger.py`'s usage text and the agent modules' actual imports agree with the recorded decision.

## Testing Expectations
Not required for the decision itself. If the decision adds a root handler, the affected startup tests must still pass and the log-file routing assertions in the startup tests must stay green.

## Documentation Impact
Required: the decision must be recorded as a decision document and reflected in the shared-infra overview and the agent operations documentation as a constraint on where agent diagnostics appear. Follow `skills/DESIGN.md` Docs content policy: state the contract and its consequences, do not catalog per-module logger lines.

## Out of Scope
Executing a module-by-module conversion; changing log verbosity or rotation; the log path literal already centralized; event bus and MCP server process logging ports.

## Dependencies
- `issues/done/20261214-092811_startuprev005_centralize-agent-log-path.md` (landed) — records this question as out of its scope and is the reason this issue exists.
- issues/20261220-235027_startuprev001_health-retry-failure-log.md is blocked by this decision only if the added first-failure warning is later moved to a different port; the fix itself does not wait for it.

## Unresolved Questions
- Whether the agent process should configure a root handler at all (`Needs confirmation`: it would also capture library-module logs from third-party packages).
- Which destination owners want for the banner stage diagnostics.

## AI Implementation Instruction
Write a decision record and a verified inventory only. Do not convert modules in this issue, do not change any logger construction, and stop to report if the verified inventory contradicts the recorded split above.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-235029
- **Related target files**: `scripts/shared/logger.py`, `scripts/agent/`, `docs/40_shared/`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
