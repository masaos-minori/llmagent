# governance_04 names routing.md as the authoritative checker table but routing.md delegates that table to rules/pipeline.md

## Priority
Medium

## Summary
Fix governance_04's authority pointer for the checker table: it claims the full checker table lives in `routing.md`, while `routing.md` itself delegates "Checkers by situation" to `rules/pipeline.md`.

## Background
`docs/00_governance/governance_04_documentation-checks.md` L26: "The full list of checkers and when to run each is in `routing.md`; that table is authoritative." Current `routing.md` contains no checker table; it states that `rules/pipeline.md` holds "Checkers by situation" (routing.md L48) and points to `rules/pipeline.md` "Checkers by situation" whenever the gates tool is unavailable (routing.md L73). The table exists at `rules/pipeline.md` L40.

## Problem
An agent that follows governance_04 literally loads routing.md, finds no checker table, and cannot tell which document is authoritative for check timing. The authoritative-source pointer is stale.

## Reason for Change
The delegation in routing.md is the current single-source design; governance_04 predates it. Leaving the pointer wrong creates two competing claims of authority.

## Implementation Intent
Repoint governance_04 L26 to `rules/pipeline.md` "Checkers by situation" as the authoritative table, consistent with `skills/DESIGN.md` "Avoid implementation-reference duplication" (do not add a checker table to routing.md; that would create a second copy of the same content).

## Target Files or Areas
- `docs/00_governance/governance_04_documentation-checks.md`

## Required Changes
- Update L26 so the authoritative table citation names `rules/pipeline.md` "Checkers by situation".

## Constraints
- Do not add a checker table to routing.md; one normative table only.
- governance-class document change requires RACI approval per governance_05.

## Acceptance Criteria
- The cited location contains the checker table.
- `uv run python tools/check_docs_consistency.py --domain governance` passes.

## Testing Expectations
Documentation-only: verify the citation resolves; run the governance docs consistency check.

## Documentation Impact
One citation line in a governance document is corrected; no content is added or restated.

## Out of Scope
- Changing routing.md or `rules/pipeline.md` content.
- Changing any checker's behavior or when it runs.

## Dependencies
- N/A: none

## Unresolved Questions
- N/A: none (the delegation in routing.md is confirmed repository evidence; only the pointer needs fixing)

## AI Implementation Instruction
Change only the authority pointer sentence in governance_04. Do not restate the table, do not touch routing.md or pipeline.md, and keep the sentence's enforcement-context wording (pre-commit or CI) intact.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003416
- **Related target files**: docs/00_governance/governance_04_documentation-checks.md
