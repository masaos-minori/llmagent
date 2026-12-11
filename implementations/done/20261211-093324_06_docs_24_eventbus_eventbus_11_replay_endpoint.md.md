## Goal
Add the archive-recovery pointer to `docs/24_eventbus/eventbus_11_replay_endpoint.md` (`REQ-005`): in "Retained History and Expired Positions", one pointer stating that expired or lost history is recoverable only through a verified archive (see `eventbus_06`, Recovery Conditions).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Plan Phase 5, the counterpart of `implementations/20261211-093324_05_docs_24_eventbus_eventbus_06_persistence_schema_and_replay.md.md`: this page is the canonical floor owner that the seq 05 deferral points at, so land the two in the same phase.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this document's cited files unchanged (both `changed` findings adjudicated in the seq 01 document).
- The section "Retained History and Expired Positions" (`docs/24_eventbus/eventbus_11_replay_endpoint.md:67-97`) is canonical for the floor (`:69`) and already states what a below-floor request gets (410, exact body, no side effects) and that a consumer "must re-establish" a below-floor position (`:97`), but contains no pointer to how expired or lost history can be recovered (Plan row 6 evidence).
- The pointer's target — `eventbus_06`, `### Recovery Conditions` — exists today (lines 83-98) and gains the checkpoint statement via seq 05; the pointer resolves independently of that addition.

## Design decisions
- One sentence appended to the closing paragraph of the section (near `:97`, after the "must re-establish it from the reported `earliest_available_seq`" sentence): a 410 tells the consumer the history is gone from the live database; the recovery path is the verified-archive procedure, and pointing at it here completes the boundary-to-recovery story without re-explaining it (Plan row 6: "one pointer").
- Phrase the pointer as a cross-reference, not a recovery procedure: this page stays the boundary owner; `eventbus_06` (and the db_03/db_06/db_07 command pages it cites) remain the recovery owners.

## Alternatives considered
- A new `### Recovery` subsection here: rejected — the Plan freezes "one pointer"; a second recovery narrative would compete with `eventbus_06`'s ownership.
- Pointing at ADR-008 directly: rejected — operators need the operational procedure (`eventbus_06` Recovery Conditions), which itself cites ADR-008.

## Implementation
### Target file
`docs/24_eventbus/eventbus_11_replay_endpoint.md`

### Procedure
1. In "Retained History and Expired Positions", append one sentence after the sentence ending "... must re-establish it from the reported `earliest_available_seq`" (`docs/24_eventbus/eventbus_11_replay_endpoint.md:97`): a below-floor position means the Events below the floor are gone from the live database; recovering them is possible only from a verified archive, and the recovery contract is in `eventbus_06_persistence_schema_and_replay.md` (Recovery Conditions).

### Method
Single-sentence insertion; no heading, table, or code-fence changes; canonical floor wording (`:71`) and the boundary tables stay byte-identical.

### Details
- Use the page's existing cross-page reference style (relative filename mentions as on `:81` and the ADR link at `:73`).
- Do not restate any Recovery Conditions content (no automatic restore, archive-before-change): the pointer defers, it does not quote.
- The page keeps no archive-limit or checkpoint-timing wording (Plan Pending decisions apply to every page here).

## Compatibility considerations
- Partner pages: `eventbus_06` (seq 05, same phase — the deferral target) and its Recovery Conditions bullets; `tools/check_docs_consistency.py --domain eventbus` must exit 0 with the pointer resolving (AC-5).
- The stated-gap wording on `eventbus_05` (`:195-203`) and `eventbus_10` (`:98`) stays untouched as the pending-decision registration (REQ-006).
- Documentation-only change: no exported symbols; manifest and generated reference untouched.

## Security considerations
- N/A: availability guidance only; the pointer prevents the misreading that a 410 implies unrecoverable data loss by naming the verified-archive path.

## Rollback considerations
- Revert the commit removes the pointer; no runtime or test artifact depends on it.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` | Exit 0 |
| `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; pointer resolves; single canonical floor wording across the domain |
| `uv run python tools/check_docs_quality.py` | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-5`: "Retained History and Expired Positions" carries exactly one verified-archive recovery pointer and the consistency checker exits 0.

## Out of Scope
- The `eventbus_06` dedup and checkpoint statement (seq 05 document) and all runtime/test changes (seq 01-04 documents).
- The canonical floor wording, boundary tables, and 410 body specification (unchanged).
- Any recovery-procedure content, archive-limit, or checkpoint-timing wording (owned by `eventbus_06` and the db operation pages).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Append the verified-archive recovery pointer (Procedure 1) | Completed | 20261211-115014 | 20261211-115014 | one pointer sentence appended after the must-re-establish sentence in Retained History and Expired Positions; defers to eventbus_06 Recovery Conditions without restating it; canonical floor wording and boundary tables byte-identical |
| 2 | Run the documentation checkers in the Validation plan | Completed | 20261211-115014 | 20261211-115014 | check_docs_structure/consistency(--domain eventbus)/quality/content_policy exit 0; run_validation_gates Pass |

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
- **Requirement ID**: `REQ-005` (boundary-versus-recovery pointer)
- **Source issue**: `issues/20261209-110031_evbc004_retention-archive-wal-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081924_evbc004_retention-archive-wal-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093324
- **Related target files**: `docs/24_eventbus/eventbus_11_replay_endpoint.md`
