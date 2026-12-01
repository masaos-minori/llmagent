# docs(mcp): rebuild the health document around the current health and audit contracts

## Priority
High

## Summary
Rebuild `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`: remove legacy `audit.log` and JSON Lines audit instructions, separate the health schema, parser, capability, reason-code, availability-hint, display-reason, and error-taxonomy contracts, and verify or remove unproven MDQ readiness mappings. Documentation only. This issue bundles components 3 (audit removal), 3B (contract separation), and 3C (MDQ readiness evidence) of the source memo.

## Background
Evidence (Confirmed, 2026-12-01, from `memo-issue.md` and repository reads):
- Line 117 of the document instructs operators to filter `tool_exec` events with `jq 'select(.error_type == "tool")' <log_dir>/audit.log`. The approved direction (per the memo) is `audit.sqlite` as the audit system of record, with legacy JSON Lines audit data and compatibility readers deleted and ordinary application logs kept separate.
- Lines 67-74 give an MDQ readiness table (`healthy`, `rebuild_in_progress`, `degraded`, `inconsistent`, `failed`) and state that only `healthy` and `failed` are pinned by tests and that no test drives the three middle rows.
- The memo reports that the document combines the free-text `/health` reason, capability state, the closed `degraded_reasons` vocabulary, lifecycle display reason, circuit-breaker hints, tool and transport errors, scheduling statistics, and audit queries. This was not re-verified in full in this session.

## Problem
- Operators are directed to a removed file and encouraged to treat application logs as audit evidence.
- Untested mappings are presented as equally established contract as test-proven ones.
- A producer can place free text into a closed reason-code field, or a consumer can treat a display hint as a gating authority, because the contracts are not separated.

## Reason for Change
The `audit.log` instruction is a wrong operator action (a command against a removed file), which is the High tier criterion; the contract separation and readiness-evidence changes are Medium parts of the same file and are done in the same edit pass. Timing: independent of the routing and dedup issues except where the state/effect table links here.

## Implementation Intent
- Keep the document focused on health, readiness, lifecycle, error classification, and dynamic availability. Delegate audit-query guidance to the audit runbook once a canonical Audit Event schema and query interface exist; do not write a speculative SQLite query command. Preserve current application-log and MCP stderr guidance.
- Reorganize into separate current contracts: the `/health` producer schema; the Agent parser contract; capability states; closed degraded-reason codes; dynamic availability hints (derived from circuit state, not stored server reasons); the lifecycle display-only reason (free text, outside the closed vocabulary); and tool and transport error classification. State that capability state and reason code are separate axes. Move scheduling and serialization statistics to the scheduling and observability document.
- For MDQ readiness, inspect the endpoint and posture implementation; keep rows that are implemented and intended as current contract, remove speculative or unimplemented rows, and record implemented-but-untested rows through the approved verification-gap mechanism. Move test provenance to the Verification section.

## Target Files or Areas
- `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
- The scheduling and observability document that receives the moved statistics (locate in `docs/22_mcp/` or `docs/23_agent/`; `Unknown` until found)
- The audit runbook, only to confirm where audit-query guidance belongs
- Read-only evidence: audit writer design, canonical Audit Event schema, audit query-interface specification, `scripts/shared/logger.py`, current audit tests, repository-wide search for `audit.log`, the MDQ health endpoint, posture, response model and tests, `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`, and `tests/mcp_servers/mdq/test_mdq_health_posture.py`

## Required Changes
- Remove the `jq` example against `audit.log` and every statement that makes JSON Lines the audit system of record; separate application logging from audit evidence; do not replace them with an unimplemented SQLite command.
- Search all current documentation for `audit.log`, JSON Lines audit instructions, and compatibility-reader references, and fix or report each hit (hits outside this file are reported to the user unless they are in a file this issue already edits).
- Add one section per contract listed in Implementation Intent, stating producer and consumer responsibilities and that free-text display reason is not part of the closed reason-code vocabulary.
- Move scheduling and serialization content to the scheduling and observability document, and audit-query content to the audit runbook (or remove it when the runbook cannot yet receive it).
- Reassess each MDQ readiness row against implementation evidence per Implementation Intent; move provenance to the Verification section; remove implementation-history commentary and decision-number narration where governance does not require it.

## Constraints
- Documentation only; no health, audit, or MDQ code change.
- Do not invent an audit query interface, approvals, or verification results.
- Preserve current stable error codes, capability states, and the closed `degraded_reasons` vocabulary exactly.
- Preserve front matter and generated guard blocks.

## Acceptance Criteria
- The health document contains no legacy JSON Lines audit procedure, `audit.log` is not described as the audit system of record, application logs are not presented as audit evidence, and no speculative SQLite query command is documented.
- Audit-query guidance is delegated to the correct current runbook (or explicitly absent pending the interface).
- Free-text reason and closed reason code cannot be confused; capability state and reason code are separate; circuit-derived hints are not described as stored server reasons.
- Scheduling and audit-query content no longer obscures the health contract, and producer and consumer responsibilities are explicit.
- Every normative MDQ readiness mapping has implementation evidence, untested behavior is not described as fully verified, speculative rows are removed, and verification status is recorded in the correct governance section.

## Testing Expectations
Not required for behavior (documentation only). Run:
- `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/check_docs_content_policy.py`.
- `uv run python tools/run_validation_gates.py` for the changed files.
- `rg -n 'audit\.log' docs/` before and after, to show every hit is removed or reported.
- Cite the MDQ health tests named above as evidence only; add no tests in this issue.

## Documentation Impact
This issue is the documentation change: the separated health contracts, producer and consumer responsibilities, the verification-gap record for untested MDQ rows, and a pointer to the audit runbook.

## Out of Scope
- Implementing or documenting an `audit.sqlite` query command, deleting audit code, or changing the audit runbook beyond confirming the delegation target.
- Adding MDQ tests or changing MDQ health behavior.
- Routing and dedup documents, and global Markdown cleanup (other issues).

## Dependencies
- External: a defined audit-query interface. It is planned in `issues/20261201-182230_auditsql005_audit-ops-recovery-query.md`, which is not yet implemented, and the `audit.sqlite` architecture it builds on is proposed in `issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md` and not yet approved. Until then, delegate audit-query guidance to the runbook by reference only and document no SQLite query command. After auditsql006 removes the legacy `audit.log` path, re-run the `audit.log` search across `docs/`.
- Related: `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md` adds a state/effect table that links to this document; no ordering is required, but keep the availability-hint wording consistent.
- Blocks the final cleanup issue.

## Unresolved Questions
- 不明: whether the canonical Audit Event schema, audit runbook, and audit query interface exist yet; check before deciding what to delegate.
- 不明: whether the three untested MDQ rows (`rebuild_in_progress`, `degraded`, `inconsistent`) are implemented as the table states; check the endpoint and posture code.
- Assumption: the memo's component dependencies on "Issue 5" and "Issue 9" refer to the audit-removal part and the MDQ-evidence part of this same issue, because those numbers do not exist in the memo's issue list.

## AI Implementation Instruction
- Edit only the health document and the minimal receiving locations for moved content.
- Do not write any command for an interface you have not found in source or an approved specification.
- Stop and report if audit documentation elsewhere contradicts the delegation target.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-180801
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
