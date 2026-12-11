## Goal
Delete the dated `**Decision (2026-11-07)**` change-history paragraph from `scripts/eventbus/README.md` (`REQ-002`): the active documentation set does not retain change history, and the current import rule is already stated in present tense immediately above the paragraph.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Plan Phase 2. Documentation-only; no partner document needed.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this file unchanged (the `changed` findings are all adjudicated as this workflow's own archival renames and bookkeeping, content-identical at the revision).
- The paragraph is `scripts/eventbus/README.md:24-26` (the Plan cites it as 24-27; the file is 26 lines and the paragraph ends the file): "**Decision (2026-11-07)**: The `db.py` stub facade and its \"Retain this facade\" decision (2026-10-27) are reversed: all consumers, including `scripts/agent/services/*`, import the layer modules directly."
- The present-tense contract stays directly above: the Module Import Pattern section (`:15-19`) and "**Rule**: Import each operation from its owning layer module. Do not add re-export stubs." (`:21-22`).
- `scripts/eventbus/db.py` does not exist (the layer modules `db_conn.py`, `event_repo.py`, `delivery_repo.py`, `dlq_repo.py` own their operations; `scripts/eventbus/README.md:9-13` describes that split); the paragraph is narrative history, not a current constraint.
- Governance basis: `docs/00_governance/governance_01_documentation-policy.md:30-39` Remove class — dated reversal narratives are deleted from the active documentation set (Plan Design decision).

## Design decisions
- Delete the paragraph outright (Plan Design "Remove class ... simply deleted"): the constraint it encodes ("import the layer modules directly; do not add re-export stubs") is already the present-tense Rule at `:21-22`, so deletion loses no current contract.
- Do not rewrite the paragraph into undated prose: rewording would keep a facade-era story in the active set; ADR-012/ADR-013 and `docs/00_index.md` already own the history (same policy as seq 01).

## Alternatives considered
- Keep the paragraph as a footnote: rejected — the documentation policy's Remove class applies, and the Plan row 2 freezes "no other README content changes".
- Move the history into `docs/10_adr/` as a new note: rejected — ADR-012/ADR-013 already record the reversal; a duplicate note competes with them.

## Implementation
### Target file
`scripts/eventbus/README.md`

### Procedure
1. In `scripts/eventbus/README.md`, delete the dated paragraph at `:24-26` ("**Decision (2026-11-07)**: The `db.py` stub facade ... import the layer modules directly.") together with the blank line at `:23` that separated it from the Rule paragraph, leaving the file ending after the Rule sentence at `:22`.

### Method
One-paragraph deletion; no heading, list, or front matter changes; every other byte of the file stays identical (Plan row 2: "no other README content changes").

### Details
- The Architecture list (`:9-13`), Module Import Pattern section (`:15-19`), and Rule (`:21-22`) stay byte-identical: they are the current contract.
- Do not add any replacement sentence: the Rule already says in present tense what the deleted paragraph narrated.

## Compatibility considerations
- `scripts/agent/services/*` already import the layer modules directly (the deleted paragraph describes completed history); no import or manifest change.
- Documentation-only change: no exported symbols; manifest and generated reference untouched.
- Partner deletion: ADR-006's stale facade bullet (seq 01 document, Plan Phase 1) completes AC-1 ("No curated page or ADR describes the `db.py` facade as existing") together with this one.

## Security considerations
- N/A: removing a dated reversal narrative prevents implementers from re-reading a retired facade decision as live guidance.

## Rollback considerations
- Single-commit revert restores the paragraph; nothing else in the Plan depends on it.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_content_policy.py` | Exit 0; no dated change-history narrative remains |
| `uv run python tools/check_docs_quality.py` | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-2` (README half): the README keeps the current import rule in present tense (`:21-22`) with the dated paragraph gone, and the content-policy and quality gates exit 0.

## Out of Scope
- The ADR-006 facade bullet (seq 01 document) and the `eventbus_07` reconciliation (seq 03 document).
- The Architecture and Module Import Pattern sections (`:1-22`, frozen as-is).
- ADR-012 and ADR-013 (history owners, read-only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the dated Decision paragraph (Procedure 1) | Completed | 20261211-115958 | 20261211-115958 | dated Decision paragraph + its separating blank line deleted; file now ends after the present-tense Rule at :21-22; every other byte identical |
| 2 | Run the content-policy and quality gates in the Validation plan | Completed | 20261211-115958 | 20261211-115958 | check_docs_content_policy + check_docs_quality exit 0; run_validation_gates Pass |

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
- **Requirement ID**: `REQ-002` (remove the dated facade-reversal paragraph from the EventBus README)
- **Source issue**: `issues/20261209-110032_evbc005_docs-adr-reconcile-reference.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-082816_evbc005_docs-adr-reconcile-reference.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-094048
- **Related target files**: `scripts/eventbus/README.md`
