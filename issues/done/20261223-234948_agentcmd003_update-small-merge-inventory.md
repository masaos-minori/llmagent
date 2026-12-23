# Refresh the small-file merge inventory in ADR-019

## Priority
Low

## Summary
The ADR inventory lists removed files and a rejected merge as open.

## Background
- It lists `commands/models.py` and `token_display.py`, which no longer exist, lists `cmd_tooling.py` for merging although cmdref008 rejected that, and states a stale importer count for `mixin_base` (8 recorded, 7 now).
- The candidate rows for `agent/mdq_rag_classifier.py`, `agent/services/routing_drift.py`, and `mcp_servers/cicd/cicd_service_init.py` also name files that were merged and deleted.

## Problem
The canonical inventory is stale.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Add dated decision entries and correct the count; execute no merge.

## Target Files or Areas
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

## Required Changes
- Record the five completed merges (`commands/models.py`, `token_display.py`, `mdq_rag_classifier.py`, `routing_drift.py`, `cicd_service_init.py`) and the rejected `cmd_tooling.py` merge.
- Correct the importer count.

## Constraints
- Change the inventory only, not the decision.

## Acceptance Criteria
- Every listed candidate path exists or is marked done.

## Testing Expectations
- Documentation checkers.

## Documentation Impact
This issue is the documentation change.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
Implement after agentboot004 and repl004, which also add ADR-019 entries.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-234948
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
