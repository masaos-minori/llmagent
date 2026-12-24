# Implement the Agent context assembly and reduction decided in ADR-021

## Priority
High

## Summary
Implement ADR-021: keep the stored conversation unchanged, build every LLM request with one assembly function, and reduce the payload in stages instead of refusing the turn.

## Background
`docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` is Accepted (2026-12-24) and not implemented. The deviation is recorded as AGENT-014 in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.

## Problem
Compression replaces the stored messages of a session, the pre-send check removes nothing, compression runs only at turn entry, and history and tool results are limited in characters while the budget is counted in tokens.

## Reason for Change
Turns are refused while the payload still holds content that could be dropped or fetched again, and compressed messages are lost.

## Implementation Intent
Separate the record from the payload, add the assembly function and reduction state, then add the reduction stages, token limits, and the report.

## Target Files or Areas
- `scripts/agent/` (history, conversation state, turn persistence, session store, restore, undo, turn runner, tool runner, budget model, configuration, context view)
- `config/agent.toml`
- `docs/23_agent/`

## Required Changes
- Stop compression from deleting or rewriting stored messages.
- Build every LLM request, including tool-loop calls and `/compact`, with one assembly function.
- Apply the reduction stages of ADR-021 DD-06 between a high and a low watermark.
- Replace the character limits on history and tool results with token limits.
- Extract memories from messages before the summary covers them.
- Report token counts per section and removed items per stage.

## Constraints
- Owner decision (2026-12-24): the `session.sqlite` schema does not change. The summary and the reduction state are appended to the `messages` table as `system` rows, so existing databases stay usable.
- Owner decision (2026-12-24): `/undo` behaves as today and cannot go back into the range the summary covers.

## Acceptance Criteria
- Invariants INV-01 to INV-06 of ADR-021 each have a test.
- A tool loop with large results completes within the budget.
- A session compressed before and after the change loads and continues.
- AGENT-014 is closed.

## Testing Expectations
Unit and integration tests against temporary databases; ruff, mypy, import-linter, and the full test suite pass.

## Documentation Impact
Update the agent persistence, compression, configuration, and operations documents, ADR-021 Verification and Known Deviations, and the Known Issue ledger.

## Out of Scope
Tool group selection, long-term memory ranking, retention periods, and any database schema change.

## Dependencies
The uncommitted working-tree changes present on 2026-12-24 (request token measurement, budget refusal rollback, and a refactoring) must be committed before implementation starts. The open issues ltm003 (compression preserves original messages) and sess004 (compression undo boundary) overlap this work.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Follow ADR-021. Do not change the database schema. Never write to databases under `/opt/llm`.

## Traceability
- **Workflow phase**: N/A: manually filed
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-225956
- **Related target files**: `config/agent.toml`; other paths are fixed by the Plan
