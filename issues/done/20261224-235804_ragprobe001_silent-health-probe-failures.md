# rag_pipeline health probes hide the reason of a failure

## Priority
Medium

## Summary
Log the exception when a health probe fails.

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`_probe_rag_db_state`, `_llm_reachable` and `_embed_reachable` catch `Exception` and return a failed state without logging, so an operator sees an unhealthy state with no cause.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Change only the responsibility named here, with a test for each behaviour that changes.

## Target Files or Areas
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
- `tests/mcp_servers`

## Required Changes
- Log a warning with the exception in the three probes; keep the returned values.

## Constraints
Keep public signatures, messages and behaviour not named in Required Changes.

## Acceptance Criteria
- Each probe failure produces one warning naming the probe.
- The health payload is unchanged.

## Testing Expectations
Unit test with a raising probe; ruff, mypy, pytest.

## Documentation Impact
None.

## Out of Scope
Health payload fields and status codes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change minimal. Do not edit `scripts/agent/`; another session is changing it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-235804
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `tests/mcp_servers`
