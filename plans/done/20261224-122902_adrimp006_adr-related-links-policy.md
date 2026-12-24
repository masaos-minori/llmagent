## Goal
- State in the ADR document guide that Related ADRs links need not be reciprocal, so a missing back-link is read as intentional.

## Priority
Low

## Scope
- **In-Scope**: One bullet in the ADR Authority Model list of the ADR document guide.
- **Out-of-Scope**: Adding back-links, front matter `related` lists, `config/adr_authority.toml`, and the index.
- **Dependencies**: N/A: none.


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
Add one bullet to the guide's ADR Authority Model list: a `Related ADRs` entry records a record the ADR depends on or amends; reciprocity is not required; intentional bidirectional pairs are listed in the index section Intentional Circular References; normative precedence is owned by the authority graph. The adversarial check showed the index already treats reciprocity as the exception, so no behavior or link changes.

## Requirements
- `REQ-001`: The ADR document guide states the non-reciprocity rule in one bullet that is consistent with the index and with ADR-016.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_00_document-guide.md` | Modify the ADR Authority Model list by adding one bullet. | No document states the rule, so a missing back-link looks like an omission. | `REQ-001`, `AC-1` | The list at lines 70-75; the index section Intentional Circular References (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_01_index.md` | Section Intentional Circular References lists the intentional bidirectional pairs. | `REQ-001` |
| `docs/10_adr/adr_02_07_016_adr-authority-model.md` | Owns the authority graph rules the bullet refers to. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the guide contains the bullet; it does not contradict ADR-016 or the index; `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_authority.py`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: documentation checks only.

## Documentation Impact
- The ADR document guide (`REQ-001`).

## Assumptions
- The guide is not an ADR Approval Record, so the bullet needs no pending form.
- The 27 one-directional links the issue counted were derived by an ad hoc script; the count is not asserted in the guide.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner prefers reciprocal links. | No owner statement. | The index treats reciprocity as intentional exceptions, so the recommended bullet stands; a different preference needs a new issue. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_00_document-guide.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: one sentence, no link changes. Rejected: adding 27 back-links.
- Path A: one documentation file (checked in Step 3).
- Consumer scan: not applicable.

## Implementation steps
1. **Phase 1: Guide**
   - [ ] Update the ADR Authority Model list by adding the bullet (`REQ-001`; `docs/10_adr/adr_00_document-guide.md`).
2. **Phase 2: Verification**
   - [ ] Run the ADR checkers and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/10_adr/adr_00_document-guide.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the ADR document guide | Documentation checks | `uv run python tools/check_adr_reference.py` and `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the bullet contradicts the generated index text → **Mitigation**: it cites the index section by name and adds no new rule on cycles.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the guide bullet | Completed | — | 20261224-125702 |  |
| 2 | Verify | Completed | — | 20261224-125702 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-125601_01_docs_10_adr_adr_00_document-guide.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-122338_adrimp006_adr-related-links-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-122902
- **Evidence revision**: af41dd46631491d4377fb29676a384aab2b6549c
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Implementation Intent | `docs/10_adr/adr_00_document-guide.md` | 1, 2 | AC-1 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-125601 -->
