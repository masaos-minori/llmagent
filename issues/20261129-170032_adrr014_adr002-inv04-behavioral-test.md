Generated at: 20261129-170032

# Decide whether ADR-002 INV-04 needs a behavioral consumption test

## Priority
Medium

## Summary
Decide whether the landed REQ-001 and REQ-002 boundary tests fully prove ADR-002 INV-04 on the Agent side, or whether a behavioral test is also required to show that the Agent decision path never consumes an MCP-server-owned value; file the test as a follow-on work item if the answer is yes.

## Background
Filed as the UNK-03 follow-on item of `plans/done/20261128-200358_adrr007_adr002-inv04-coverage.md`. Confirmed: the Agent builds the MCP payload consumed by runtime paths in `scripts/agent/config_builders.py`, and its `mcp_servers` payload is documented to render only the declared `_MCP_SERVER_KEYS` from the startup-validated config. No test exercises this consumption path end to end.

## Problem
The landed tests prove the configuration file's key set and the startup fail-closed gates. Neither proves the Agent's payload-construction path stays connection-only: a server-owned value that reached the validated config through a permissive field would flow into the payload while every current test still passed.

## Reason for Change
The Plan froze its target-file table and explicitly routes this question to a follow-on decision instead of widening scope. Whether the gap needs coverage decides the evidential basis the maintainer uses for the gate decision in issues/20261129-170031_adrr013_adr002-inv04-gate-promotion.md, so answering it early keeps that decision honest.

## Implementation Intent
Decision only. If the decision is that a behavioral test is needed, file a follow-on issue whose scope is one Agent-side test asserting that the built MCP payload carries only connection-owned keys for every configured server, with the mutation that injects a server-owned value into the build path shown to fail it. If the decision is that the landed static tests suffice, record that judgment and no test is filed.

## Target Files or Areas
- scripts/agent/config_builders.py (reference only)
- tests/agent/ (follow-on test module, exact file Unknown)

## Required Changes
- Record the decision (suffices / behavioral test needed) against the UNK-03 entry.
- If needed: file the follow-on work item with the payload-only assertion and its mutation proof as acceptance criteria.

## Constraints
- This issue changes no code and no ADR text; it ends at a recorded decision plus, at most, one follow-on issue file.
- Any follow-on test must not change `scripts/agent/config_builders.py` behavior; it tests the existing path.

## Acceptance Criteria
- A recorded decision with its reasoning exists (issue resolution note or follow-on issue).
- If a follow-on was filed: its acceptance criteria include a test that fails when a server-owned value is injected into the payload-construction path and passes unchanged on current source.

## Testing Expectations
Not required for the decision itself. A follow-on issue, if filed, carries its own testing expectations (unit test plus mutation proof).

## Documentation Impact
None required. If the decision is recorded inside ADR-002, it would be an `## Approval` or Known Deviations statement of evidential sufficiency only; this issue does not itself edit docs.

## Out of Scope
The gate-value decision (issues/20261129-170031_adrr013_adr002-inv04-gate-promotion.md); the governance ledger decision (issues/20261129-170033_adrr015_adr002-inv04-ledger-entry.md); any implementation of the behavioral test inside this issue.

## Dependencies
- plans/done/20261128-200358_adrr007_adr002-inv04-coverage.md -- depends on: UNK-03 is this Plan's routed unknown; the Plan is closed and supplies the context only.
- issues/20261129-170031_adrr013_adr002-inv04-gate-promotion.md -- blocks: this decision is an input to whether the landed tests prove INV-04 fully; resolve this issue first.

## Unresolved Questions
- Whether the owner considers static key-set plus startup-gate proof sufficient for the Agent half of INV-04. 不明

## AI Implementation Instruction
Do not implement anything here. Present the two decision options with the evidence above, record the owner's choice, and if the follow-on path is chosen create exactly one issue file with the payload-only assertion and mutation-proof criteria. Do not edit `scripts/` or `tests/` in this cycle.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261128-200358_adrr007_adr002-inv04-coverage.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261129-170032
- **Related target files**: scripts/agent/config_builders.py, tests/agent/ (Unknown)
