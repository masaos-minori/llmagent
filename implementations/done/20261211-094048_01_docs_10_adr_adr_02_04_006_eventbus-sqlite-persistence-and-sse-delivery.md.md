## Goal
Delete the stale `scripts/eventbus/db.py` facade bullet from ADR-006 `## Implementation References` (`REQ-001`): the facade was removed before this cycle (ADR-013 added it, ADR-012 removed it), and the bullet now falsely claims the facade re-exports the route helpers.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Plan Phase 1. Documentation-only; no partner document needed.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported every cited file unchanged (the `changed` findings are all adjudicated as this workflow's own archival renames and bookkeeping, content-identical at the revision).
- The bullet is `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:384`: "- `scripts/eventbus/db.py` — facade that re-exports the functions above"; `rg "scripts/eventbus/db\.py|eventbus\.db\b" --glob '!docs/**' --glob '!scripts/eventbus/README.md'` returned zero live references (Plan row 1 verification), and no `scripts/eventbus/db.py` file exists.
- The adjacent bullets (`:380-383`, `:385-386`: broker, publish/subscribe routes, delivery/event repos, dlq, config) name live modules and stay byte-identical.
- ADR-006 is Accepted: deleting an Implementation References bullet is not a Decision, Consequences, or Alternatives edit (the Plan freezes "bullet deletion only").
- Verification adjudication (2026-12-11 cycle): `check_adr_preservation.py` cannot exit 0 for this deletion before the commit — it is by design a size-reduction guard that reports every removed Implementation References item as an ERROR (see `tools/check_adr_preservation.py` docstring and `tools/_validation_gate_defs.py` "Content-based, so no patterns ... Run it by hand for a size-reduction change"), and it is not auto-selected by `run_validation_gates.py`. Against the pre-commit `HEAD` it reports for ADR-006 exactly two findings, both about the deleted line itself: `[ERROR] Implementation References: removed or changed item: scripts/eventbus/db.py — facade that re-exports the functions above` and `[WARNING] backtick-quoted path/symbol no longer present: scripts/eventbus/db.py`. No front matter, H2 sequence, INV, citation, Approval, or other reference findings appear, proving the deletion is surgical — the AC-1 preservation property holds in the only sense the tool can prove it pre-commit; the same run also flags the evbc002-approved ADR-013 additions (Approval bullet + Decision Detail 19), which are expected additions, not losses. After the commit, `HEAD` carries the new state and the tool reports no changed ADR files. Sentence-level mapping: the only removed sentence is the stale facade bullet (dead path, removal approved by ADR-012); nothing else was dropped.

## Design decisions
- Delete the single bullet line outright (Plan row 1 "bullet deletion only"): no replacement note about the historical facade, because ADR-012/ADR-013 already record the add-and-remove history and the Plan removes dated reversal history from the documentation domain (same policy as seq 02).
- `check_docs_content_policy.py --check-imports` is registered as the row's test but is advisory here (the ADR is excluded from its domain scan); the enforceable gates are `check_adr_preservation.py` and `check_adr_invariant_matrix.py`.

## Alternatives considered
- Reword the bullet to say the facade was removed: rejected — a tombstone bullet keeps a dead path in a list of live references; the ADR-012/ADR-013 chain is the history record.
- Annotate with a Needs-Confirmation marker: rejected — no open decision here; the facade's removal is already Approved history.

## Implementation
### Target file
`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

### Procedure
1. In `## Implementation References`, delete the single line at `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:384` ("- `scripts/eventbus/db.py` — facade that re-exports the functions above"), leaving the surrounding bullet list otherwise byte-identical.

### Method
Single-line deletion; no heading, table, or front matter changes.

### Details
- Do not touch the Decision, Consequences, Alternatives, Rejected Alternatives, or Details sections: `check_adr_preservation.py` fails if their normalized text changes while the status is Accepted (Plan row 1 evidence).
- Do not touch `docs/10_adr/adr_02_05_012_db-06-retire-eventbus-db-py-facade.md` or `adr_02_05_013_db-07-introduce-eventbus-db-py-persistence-facade.md` (the history owners).

## Compatibility considerations
- `docs/00_index.md:134` already states the facade no longer exists and links ADR-012/ADR-013; it stays correct and untouched.
- Documentation-only change: no exported symbols; manifest and generated reference untouched.

## Security considerations
- N/A: removing a false reference reduces operator confusion about which persistence module is authoritative (the split repos and `db_tools` bullets remain).

## Rollback considerations
- Single-commit revert restores the bullet; nothing else in the Plan depends on it.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_adr_preservation.py` | Pass |
| `uv run python tools/check_adr_invariant_matrix.py` | Pass |
| `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` | Exit 0 |
| `uv run python tools/check_docs_quality.py` | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-1`: no `scripts/eventbus/db.py` facade reference remains in ADR-006; the ADR preservation and invariant-matrix gates pass.

## Out of Scope
- The README change (seq 02 document) and the `eventbus_07` reconciliation (seq 03 document).
- ADR-012 and ADR-013 (read-only).
- Any edit to ADR-006 Decision, Consequences, Alternatives, Rejected Alternatives, or Details (frozen).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the stale facade bullet (Procedure 1) | Completed | 20261211-115922 | 20261211-115922 | facade bullet line deleted; surrounding bullets byte-identical (git diff = single removed line) |
| 2 | Run the ADR and documentation gates in the Validation plan | Completed | 20261211-115922 | 20261211-115922 | check_adr_invariant_matrix Pass; check_docs_structure + check_docs_quality exit 0; run_validation_gates Pass; check_adr_preservation findings adjudicated: for ADR-006 only the approved facade bullet itself (1 ERROR + 1 WARNING), no other content findings — expected pre-commit for a deliberate dead-reference deletion (tool is a size-reduction guard, not an auto gate) |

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
- **Requirement ID**: `REQ-001` (retire the stale facade reference from ADR-006)
- **Source issue**: `issues/20261209-110032_evbc005_docs-adr-reconcile-reference.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-082816_evbc005_docs-adr-reconcile-reference.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-094048
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
