# Implementation Procedure: docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md

## Goal
- Update the `ToolRegistry` section so server resolution reads as a static ownership lookup, and the field sentence states the current contract (`REQ-001`: static ownership framing; `REQ-006`: shared-layer alignment; `REQ-009`: current field contract). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md` on this file: compatible, sequencing dependency — the stale deleted-config-key rows are out of this Plan's scope (`UNK-04`) and are executed by that issue's plan later.

## Design decisions
- Replace only the runtime-routing framing and the future-purpose field sentence; keep the rest of the section unchanged (`REQ-001`, `REQ-009`).

## Alternatives considered
N/A: wording-only change; no design alternative.

## Implementation
### Target file
`docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`

### Procedure
- Describe `ToolRegistry` as the static ownership reference (seed data and drift-validation input), not as handling runtime routing.
- Rewrite the reserved-field sentence to state the current contract without a future purpose.

### Method
- Evidence locations in the current file: `:35` (`ToolRegistry` responsibility sentence), `:40` (reserved-field sentence) (re-verified 2026-12-02).
- Keep wording consistent with the corrected `docs/22_mcp/mcp_03_02_tool-registry.md` (Plan row 8).

### Details
- N/A: no additional detail beyond the Plan's Requirement text.

## Compatibility considerations
- 41 files reference this path; the docs consistency check cross-checks symbol references against `scripts/`.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_content_policy.py --strict` — pass with no warning (Validation plan row for this file).
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py` (`rules/tool-gates.md` docs rows).
- Word search: `reserved` must return no current-section occurrence in the changed rows (AC-002, AC-010).

## Completion criteria
- No changed file in this row describes `ToolRegistry` as a runtime route resolver (AC-001).
- The section describes the four concepts as separate with one owner each (AC-006).
- All validation commands pass.

## Out of Scope
- The stale deleted-config-key wording (issue `stalekeydocs001`).
- Any section of the document not named by REQ-001, REQ-006, REQ-009.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this document is the documentation change |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (static ownership framing), `REQ-006` (shared-layer alignment), `REQ-009` (current field contract)
- **Source issue**: `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-153418
- **Related target files**: `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
