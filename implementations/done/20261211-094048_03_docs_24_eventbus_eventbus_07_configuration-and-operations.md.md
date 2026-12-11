## Goal
Rewrite `### WAL Checkpoint` in `docs/24_eventbus/eventbus_07_configuration-and-operations.md` into the implemented-plus-pending form (`REQ-003`): the approved, implemented checkpoint-before-backup behavior of `db_tools rotate` stated in present tense, and the retention-cycle/shutdown checkpoint kept as a registered stated gap with no invented timing.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Plan Phase 3. Land after `implementations/20261211-093324_01_scripts_eventbus_db_tools.py.md` and `implementations/20261211-093324_05_docs_24_eventbus_eventbus_06_persistence_schema_and_replay.md.md` (the evbc004 Plan's checkpoint step and its `eventbus_06` statement) have landed: the "Implemented" half of this page describes that behavior, and the Plan declares this dependency.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this file unchanged (the `changed` findings are all adjudicated as this workflow's own archival renames and bookkeeping, content-identical at the revision).
- The section today is `docs/24_eventbus/eventbus_07_configuration-and-operations.md:203-205` (heading, blank, one paragraph): "Required but not implemented: a WAL checkpoint around retention work and at shutdown ... No checkpoint ships with the retention task or the shutdown sequence; the only checkpoint in the documented procedures is the manual one of the controlled restart in `eventbus_06_persistence_schema_and_replay.md`." The final clause becomes false once the evbc004 checkpoint step lands (Plan Background).
- The approved source is `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` Recovery Policy Matrix `:100` ("WAL mode enforced; checkpoint before backup"); the behavior itself is implemented by the evbc004 Plan's `scripts/eventbus/db_tools.py` change and described by `eventbus_06` Recovery Conditions (evbc004 seq 05).
- The surrounding statements stay as-is and already agree: `### Backup and Archive Retention` `:199` (implemented verified archive via the SQLite backup API) and `:201` (bounded archive growth required-but-not-implemented, "No such rule or values exist"); the `## Retention and Capacity Operations` gap sentences are current (Plan Background verified them).
- The Plan registers the pending decision at this page (`:203-205` region): periodic/shutdown checkpoint timing and archive limits remain unapproved owner decisions (Plan Pending decisions); this document invents no values.

## Design decisions
- Split the single paragraph into an "Implemented:" paragraph and a "Required but not implemented:" paragraph (Plan REQ-003 / Design "Rewrite class"): the same page's `### Backup and Archive Retention` already uses that implemented-versus-gap pairing (`:199`/`:201`), so the section shape stays house style.
- Name the implemented behavior precisely (source-side `PRAGMA wal_checkpoint(TRUNCATE)` inside `db_tools rotate` before the verified backup copy) and point at both owners (`eventbus_06` Recovery Conditions, ADR-008 Recovery Policy Matrix) instead of restating them (Plan row 3: "state both halves").
- Keep the gap in the "No such rule or values exist" form (Plan REQ-003 verbatim shape): the pending-decision registration at this page must stay visibly unresolved, mirroring `docs/50_design/24_eventbus/21_pending-decisions.md` without proposing values.

## Alternatives considered
- Keep the old paragraph and append a correction sentence: rejected — the old text asserts "no checkpoint ships ... the only checkpoint ... is the manual one", which competes head-on with the implemented behavior; a correction bolted onto a false claim leaves two claims on the page.
- Delete the section until the evbc004 Plan lands: rejected — the retention/shutdown gap registration is owner-facing and must stay continuously visible (Plan Pending decisions keep this page as its registration site).

## Implementation
### Target file
`docs/24_eventbus/eventbus_07_configuration-and-operations.md`

### Procedure
1. In `### WAL Checkpoint`, replace the paragraph at `docs/24_eventbus/eventbus_07_configuration-and-operations.md:205` with two paragraphs:
   - Implemented paragraph: `db_tools rotate` checkpoints the WAL on the source database (`PRAGMA wal_checkpoint(TRUNCATE)`) before it takes the verified backup copy, as approved by `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (Recovery Policy Matrix) and described in `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` (Recovery Conditions); a busy or partial checkpoint does not fail the rotation.
   - Gap paragraph: "Required but not implemented: a WAL checkpoint around retention work and at shutdown, so that the WAL file does not hold purged data and the database size reflects the retained history (ADR-008 WAL requirement). No periodic checkpoint timing and no shutdown checkpoint are approved, and no such rule or values exist."
2. Verify `### Backup and Archive Retention` (`:199` implemented archive statement, `:201` bounded-growth gap statement) and the `## Retention and Capacity Operations` gap sentences stay byte-identical and consistent with the rewritten section; change them only if the consistency checker reports a contradiction (Plan row 3: "if needed").

### Method
Paragraph-level rewrite inside one existing section; no heading, list, or table changes; the section stays under `## Retention and Capacity Operations`.

### Details
- Keep the existing "(ADR-008 WAL requirement)" citation attached to the gap sentence, as it is today; the Implemented paragraph cites the same ADR's Recovery Policy Matrix row. Do not turn the gap citation into a claim that the ADR demands unapproved timing.
- Do not state any archive limit (generation/age/size), minimum recovery generations, DLQ capacity, oldest-age signal, or checkpoint cadence: all remain unapproved (Plan Pending decisions); the gap paragraph names the questions and stops.
- The manual checkpoint of the controlled restart in `eventbus_06` stays true and needs no mention here; the false exclusivity claim ("the only checkpoint ... is the manual one") is dropped with the rewritten paragraph.

## Compatibility considerations
- Cross-plan overlap (adjudicated in the Plan by `check_plan_target_overlaps.py`): `docs/24_eventbus/eventbus_07_configuration-and-operations.md` is also a Frozen target of `plans/20261211-080816_evbc003_config-strict-validation.md`; this Plan's edits are confined to `### WAL Checkpoint` and, if needed, `### Backup and Archive Retention`, disjoint from the evbc003 Plan's `## Configuration` ownership of the same page; keep the two sections disjoint when editing.
- Consistency partners: `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` (evbc004 seq 05 adds the Recovery Conditions checkpoint bullet this page points at) and `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (read-only decision source); `tools/check_docs_consistency.py --domain eventbus` must find a single coherent checkpoint story.
- Plan close-out precondition (Plan AC-3, Plan Phase 4, not this document's gate): `tools/generate_reference_table.py --check` exits 0 and neither `registry/manifests/eventbus_api.yaml` nor `docs/24_eventbus/eventbus_08_reference_api.md` contains `archive_dlq_record` only after the evbc001 implementation has landed; otherwise the close-out reports and stops.
- Documentation-only change: no exported symbols; manifest and generated reference untouched by this document.

## Security considerations
- N/A: availability guidance only; the rewrite prevents two failure modes — implementers re-adding unapproved checkpoint timing, and operators assuming archives depend on sidecar replay.

## Rollback considerations
- Single-commit revert restores the pre-rewrite paragraph; if the evbc004 checkpoint step already landed, the page then understates implemented behavior — revert in reverse plan order (this page before the code step).

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; single coherent checkpoint story across `eventbus_06`/`eventbus_07`; no competing "no checkpoint before backup" claim |
| `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` | Exit 0 |
| `uv run python tools/check_docs_quality.py` | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-1` (page half): `eventbus_07` states the approved checkpoint behavior as implemented and the retention/shutdown checkpoint timing as a registered gap with no invented timing, and the consistency checker exits 0.

## Out of Scope
- The ADR-006 bullet deletion (seq 01 document) and the README paragraph deletion (seq 02 document).
- The `## Configuration` sections of this page (owned by `plans/20261211-080816_evbc003_config-strict-validation.md` / `implementations/20261211-092313_03_docs_24_eventbus_eventbus_07_configuration-and-operations.md.md`).
- The Plan close-out drift checks (Plan Phase 4 / AC-3) and any deployed-file refresh (user decision).
- Any archive-limit, DLQ-capacity, oldest-age, or checkpoint-timing statement (Plan Pending decisions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite `### WAL Checkpoint` into the implemented-plus-pending form (Procedure 1) | Completed | 20261211-120107 | 20261211-120107 | After evbc004 seq 01 and seq 05 land WAL Checkpoint paragraph replaced with Implemented + Required-but-not-implemented paragraphs per Procedure 1 wording; false exclusivity claim dropped; no timing, limit, or cadence values invented |
| 2 | Re-verify `### Backup and Archive Retention` consistency (Procedure 2) and run the documentation gates | Completed | 20261211-120107 | 20261211-120107 | git diff confined to ### WAL Checkpoint; Backup and Archive Retention (:199/:201) and Retention and Capacity gap sentences byte-identical; check_docs_consistency --domain eventbus / structure / quality / content_policy exit 0; run_validation_gates Pass |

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
- **Requirement ID**: `REQ-003` (reconcile the `eventbus_07` WAL-checkpoint and archive statements)
- **Source issue**: `issues/20261209-110032_evbc005_docs-adr-reconcile-reference.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-082816_evbc005_docs-adr-reconcile-reference.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-094048
- **Related target files**: `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
