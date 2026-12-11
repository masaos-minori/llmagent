## Goal
Deduplicate the floor-advance wording in `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` (`REQ-005`): replace the duplicated sentence at line 77 with a reference to the canonical `eventbus_11` wording, and state in the recovery section that `db_tools rotate` checkpoints the WAL before taking the verified backup copy.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Plan Phase 5, together with `implementations/20261211-093324_06_docs_24_eventbus_eventbus_11_replay_endpoint.md.md` (the canonical page this document points at). The checkpoint statement should land after `implementations/20261211-093324_01_scripts_eventbus_db_tools.py.md` so the page describes implemented behavior.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this document's cited files unchanged (both `changed` findings adjudicated in the seq 01 document).
- The duplicate: `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md:77` ends with "A purge advances `earliest_available_seq` to the purged `seq + 1` only when nothing below it remains, so the floor never claims that a still-retained Event is gone." — the same rule is canonical in `docs/24_eventbus/eventbus_11_replay_endpoint.md:71`, whose section declares itself canonical at `:69` ("This section is the canonical definition of the replay floor; other EventBus documents refer to it.").
- `eventbus_06:81` (the Replay Behavior section) already defers the floor/410/boundary wording to `eventbus_11`; only the `:77` clause remains duplicated.
- The recovery section is `### Recovery Conditions` (lines 83-98); its existing bullets (no automatic restore, fail-closed shape check, archive-before-any-change, duplicate-descendant pre-check) already match ADR-008 and stay unchanged.

## Design decisions
- Replace the sentence outright rather than rewording it (Plan row 5): a paraphrased duplicate still competes with the canonical text; the pointer keeps one owner, mirroring how the same page already defers Purge Eligibility (`:73`) and Replay Behavior (`:81`) to their canonical pages.
- Keep the two adjacent safety statements in the same paragraph — "The purge unit is one Event plus its dependent rows ... records `failed`" and "`consumer_offsets` rows are never deleted" — unchanged; only the floor-advance clause is replaced (Plan row 5: "keep the `consumer_offsets`-never-deleted and purge-unit statements").
- The checkpoint statement goes into `### Recovery Conditions` as one new bullet (its natural home: it qualifies how a verified archive is taken), phrased to match the implemented behavior added by seq 01.

## Alternatives considered
- Delete the sentence with no pointer: rejected — the page's readers need the deferral pointer to find the rule; the checker policy keeps cross-page references explicit.
- Make `eventbus_06` canonical instead: rejected — `eventbus_11:69` already declares canonical ownership and the Plan freezes that direction.

## Implementation
### Target file
`docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`

### Procedure
1. In the Retention paragraph at `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md:77`, replace the final sentence "A purge advances `earliest_available_seq` to the purged `seq + 1` only when nothing below it remains, so the floor never claims that a still-retained Event is gone." with a pointer in the page's existing deferral voice, e.g. "The floor-advance rule is defined once in `eventbus_11_replay_endpoint.md` (Retained History and Expired Positions)."; keep every other sentence of the paragraph byte-identical.
2. In `### Recovery Conditions`, add one bullet after the existing "Take a verified archive before any action that changes the database file" bullet: `db_tools rotate` checkpoints the WAL (`PRAGMA wal_checkpoint(TRUNCATE)` on the source) before taking the verified backup copy, so the archive includes data still in the `-wal` sidecar; a busy or partial checkpoint does not fail the rotation.

### Method
One sentence-level replacement and one bullet insertion; no heading, table, or code-fence changes.

### Details
- The stated-gap wording elsewhere on the page and the pages `eventbus_05`, `eventbus_07`, `eventbus_10` (`:199-201` / `:195-203` / `:98`) is the pending-decision registration and must not be rewritten (REQ-005/REQ-006).
- The new bullet must not state any archive limit (generation/age/size) or periodic-checkpoint timing: those are unapproved (Plan Pending decisions); it describes only the implemented checkpoint-before-backup behavior.

## Compatibility considerations
- Canonical-wording partner: `eventbus_11` "Retained History and Expired Positions" (seq 06 document, same phase); `tools/check_docs_consistency.py --domain eventbus` validates the deferral resolves and no competing floor-advance claim remains (AC-5).
- The ADR owners stay untouched: ADR-006 Details 18-20/INV-20 (floor) and ADR-008 Recovery Policy Matrix `:100` (checkpoint-before-backup) are read-only decision sources.
- Documentation-only change: no exported symbols; manifest and generated reference untouched.

## Security considerations
- N/A: availability/recovery wording only; the change strengthens operator guidance (archives verified before destructive actions, WAL folded before the copy) and invents no unapproved limit.

## Rollback considerations
- Revert the commit restores the duplicated sentence and removes the checkpoint bullet; if seq 01 already deployed, the behavior exists while the page no longer describes it — revert in reverse plan order.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` | Exit 0 |
| `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; single canonical floor-advance wording; checkpoint statement present |
| `uv run python tools/check_docs_quality.py` | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-5`: the floor-advance wording appears canonically once (in `eventbus_11`), this page references it, and this page states the rotate checkpoint behavior; the consistency checker exits 0.

## Out of Scope
- The `eventbus_11` pointer addition (seq 06 document) and all runtime/test changes (seq 01-04 documents).
- The stated-gap wording on `eventbus_05`, `eventbus_07`, `eventbus_10` (pending-decision registration, REQ-006).
- Any archive-limit or checkpoint-timing statement (Plan Pending decisions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the sentence replacement and the recovery bullet (Procedure 1-2) | Completed | 20261211-114921 | 20261211-114921 | floor-advance sentence replaced with the deferral pointer to eventbus_11 (Retained History and Expired Positions); one checkpoint-before-backup bullet added after the verified-archive bullet in Recovery Conditions; all other paragraph/bullet text byte-identical; no archive-limit or checkpoint-timing wording added |
| 2 | Run the documentation checkers in the Validation plan | Completed | 20261211-114921 | 20261211-114921 | check_docs_structure/consistency(--domain eventbus)/quality/content_policy exit 0; run_validation_gates Pass |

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
- **Requirement ID**: `REQ-005` (lifecycle wording and dedup) and `REQ-006` (stated-gap registration stays untouched; registration review lands in the implementation report)
- **Source issue**: `issues/20261209-110031_evbc004_retention-archive-wal-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081924_evbc004_retention-archive-wal-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093324
- **Related target files**: `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`
