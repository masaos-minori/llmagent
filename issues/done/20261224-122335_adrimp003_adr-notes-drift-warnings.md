# Resolve the ADR Implementation Notes drift warnings

## Priority
Low

## Summary
`check_adr_structure.py` reports eight warnings: paths named in Implementation Notes that are missing from Implementation References in ADR-002, ADR-003, and ADR-008. Resolve each by adding the path to References or removing it from Notes.

## Background
- ADR-002 Notes (line 264): `scripts/shared/tool_catalog.py`, `tests/agent/test_mcp_health_posture.py`, `tests/agent/services/test_mcp_tool_discovery.py`, `tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_startup_mcp_starter.py`.
- ADR-003 Notes (line 433): `scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/shared/tool_catalog.py`.
- ADR-008 Notes (line 369): `scripts/eventbus/db_conn.py`.
- Source: `uv run python tools/check_adr_structure.py 2>&1 | rg WARNING` (eight lines).
- Adversarial verification (2026-12-24, issue-to-plan): all seven distinct paths named by the eight warnings exist in the repository (`ls`), so none is stale; the choice is only where each belongs.

## Problem
The same fact is in two sections or only in a section the drift check does not track.

## Reason for Change
Warnings train readers to ignore the checker output. No behavioral impact; do when touching these ADRs.

## Implementation Intent
Prefer removing a path from Implementation Notes when the Notes sentence does not need a location (DESIGN.md Avoid implementation-reference duplication); otherwise add the path to Implementation References.

## Target Files or Areas
- `docs/10_adr/adr_02_01_002_platform-config-isolation.md`
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
- `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

## Required Changes
- For each of the eight reported paths, decide remove or add and edit the one file.

## Constraints
- Do not edit Decision Details, Invariants, or Approval Records.
- Each cited path must exist (`ls`).

## Acceptance Criteria
- `uv run python tools/check_adr_structure.py` reports none of these eight warnings.
- `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
Three ADR files.

## Out of Scope
- Pending approvals and Decision text.

## Dependencies
- N/A: none (the pending ADR-003 and ADR-008 amendment procedures are archived; sibling check with `rg -l "Implementation Notes" issues plans` found none).

## Unresolved Questions
- N/A: none

## AI Implementation Instruction
Touch only the Notes and References sections.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-122335
- **Related target files**: `docs/10_adr/adr_02_01_002_platform-config-isolation.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
