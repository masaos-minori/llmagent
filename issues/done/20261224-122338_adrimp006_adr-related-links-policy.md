# Decide whether Related ADRs links must be reciprocal

## Priority
Low

## Summary
27 Related ADRs links are one-directional (for example ADR-003 names ADR-001 and ADR-002, which do not name ADR-003). Decide the rule and record it in the ADR document guide so the state is intentional.

## Background
- A scan of the `## Related ADRs` sections of the 18 ADR files found 27 one-directional links; many point to foundational ADRs (ADR-002, ADR-004) from dependents (script run in this review; not a repository tool, so the count is Derived and should be re-run by the implementer with `rg -n "^- ADR-" docs/10_adr/adr_02_*.md`).
- `tools/check_adr_reference.py` does not flag one-directional links (Explicit in code: it reports no issue today).
- `docs/10_adr/adr_00_document-guide.md` states no reciprocity rule (Needs confirmation by reading the guide).
- Adversarial verification (2026-12-24, issue-to-plan): the index already treats reciprocity as the exception: `docs/10_adr/adr_01_index.md` section "Intentional Circular References" lists the bidirectional pairs as intentional and says the authority graph owns normative edges (acyclic by rule). One-directional Related ADRs links are therefore the default and need no repair; the value of this issue is one explicit sentence in the guide, so the scope stays minimal.

## Problem
Without a stated rule, readers cannot tell whether a missing back-link is an omission or a design choice.

## Reason for Change
Documentation consistency only; no urgency.

## Implementation Intent
Recommended: state in the ADR document guide that Related ADRs lists the ADRs a record depends on or amends, reciprocity is not required, and the authority graph owns normative edges. Do not add 27 back-links.

## Target Files or Areas
- `docs/10_adr/adr_00_document-guide.md`

## Required Changes
- Add one rule sentence to the guide; no ADR file changes.

## Constraints
- Documentation only; the guide is not an ADR Approval Record.

## Acceptance Criteria
- The guide states the rule and `uv run python tools/check_adr_reference.py` and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
One sentence in the guide.

## Out of Scope
- Adding back-links and any change to `config/adr_authority.toml`.

## Dependencies
- N/A: none

## Unresolved Questions
- Whether the owner prefers reciprocal links instead is 不明.

## AI Implementation Instruction
One sentence only.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-122338
- **Related target files**: `docs/10_adr/adr_00_document-guide.md`
