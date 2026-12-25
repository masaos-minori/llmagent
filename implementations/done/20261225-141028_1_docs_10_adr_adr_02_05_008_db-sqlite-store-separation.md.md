## Goal
Classify the ADR-008 `### Decision Details` items and the remaining Store Lifecycle Matrix rows into the owner's classes A to D, reference-ize each class B text whose content an existing design page already states, hold the rest, and report the size change (`REQ-001`, `REQ-002`, `REQ-003`).


## Scope
- Edits only `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, inside `## Decision`. Design pages are read only.

**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence at procedure time (checked with `rg`): `db_08_active_databases.md` line 66 states the vector schema modes, the schema-fingerprint refusal, and the operator Archive/Recreate path; `db_01` states the sqlite-vec load rule and `session_vector_enabled`; `db_06`, `db_02`, `db_09` name `purge_old_sessions`, `purge_finished_workflow_events`, `purge_expired`.
- Expected gain is small: most Decision Details items are class A (store ownership, separation, failure policy, capacity principles, prohibitions) and stay. A candidate whose edit does not reduce bytes, or whose owner page does not state the content, is held, not edited.
- No overlap with another Plan (`uv run python tools/check_plan_target_overlaps.py` lists none for this file).


## Design decisions
- One class B item per edit, `check_adr_preservation --base HEAD` after each; an edit that yields an ERROR is reverted before the next.
- Normative conditions, Decision IDs, and existing `ADR-008 DD-NN` attributions stay verbatim; only restated detail becomes a link or an in-ADR reference.


## Alternatives considered
N/A: the approach is fixed by the Plan (Option B pilot, classification first).

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
### Procedure
1. Record `wc -c` of the file and `HEAD` as the base revision.
2. Classify (below) and keep the table in `### Details` of this document as the record.
3. Apply the candidate edits one at a time, in order E1, E2. After each, run `uv run python tools/check_adr_preservation.py --base <base> docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`; revert the edit on an ERROR or when the edit does not reduce the byte count.
4. Run the validation plan, record the final sizes, and report them with the held items.
### Method
Text edits with the Edit tool on the one file; no tool writes the ADR. Compare `rg -o "ADR-008 DD-[0-9]+" <file> | sort | uniq -c` before and after: the count for every token present before must be unchanged or higher.
### Details
Classification (class A keep; B implementation detail; C verification evidence; D common management information):

| Item | Class | Owner of detail | Action | Reason |
|---|---|---|---|---|
| DD-01 to DD-04 | A | n/a | keep | store ownership decisions; the table names in DD-04 are part of the ownership statement |
| DD-05 to DD-08, DD-11 to DD-13 | A | n/a | keep | reasons, prohibitions, and consistency decisions |
| DD-09 | A with B tail | `db_08` line 66 (vector schema modes, fingerprint refusal, Archive/Recreate) | hold | rewriting the tail with a link is not shorter and weakens the stated resolution path |
| DD-10 | A | `db_06` (backup rotation) | keep | per-store lifecycle requirement; the matrix already points to `db_06` |
| DD-23 | A | n/a | keep | retention decision |
| DD-24 | A with a duplicate | DD-09 in the same ADR | E2 | the sqlite-vec load condition is stated again; replace it with a reference to DD-09 |
| DD-25, DD-27, DD-28 | A | n/a | keep | prohibitions, gate, audit store decision |
| DD-26 | A | `db_08` | keep | already reference-ized by `698e741e6` |
| Matrix: identifier, file, owner, stop scope, derived data | A | n/a | keep | each cell is the decision record |
| Matrix: Backup method, Backup-retention | B/D | `db_06`, `db_08` | keep | cells carry store-specific requirements and `ADR-008 DD-10` attributions |
| Matrix: Retention rule | B | `db_06`, `db_02`, `db_09` | hold | function names are the verifiable anchor; replacing them is not shorter |
| Matrix: Failure mode, Audit requirement, WAL/backup | A | n/a | keep | Fail-Fast and Fail-Closed conditions |
| Matrix: Verification row | C | ADR Verification (canonical) | keep | test citations are protected (ERROR on change) |

E1 (DD-09 tail): classified `hold` above; do not edit.

E2 (DD-24): in DD-24 replace the clause "`sqlite-vec` is loaded into `session.sqlite` only when Episodic Vector support is enabled, and a Vector or embedding failure never invalidates canonical Episodic events or FTS search" with "the `sqlite-vec` load condition is ADR-008 DD-09, and a Vector or embedding failure never invalidates canonical Episodic events or FTS search". Keep the rest of DD-24 unchanged. If the checker reports an ERROR, or the edit is not shorter, revert and report the item as held.

Held and reported: DD-09 tail, Retention rule function names, and every item above marked keep that a later Plan might revisit only after the owner changes the protection rules.

## Compatibility considerations
N/A: documentation-only; headings, anchors, and Decision IDs are unchanged.

## Security considerations
N/A: no code, credential, or trust boundary changes; the Fail-Closed conditions are kept verbatim.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_preservation.py --base <base> docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`: no ERROR.
- Each `uv run python tools/<name>.py`: `check_adr_structure`, `check_adr_reference`, `check_adr_invariant_matrix`, `check_adr_authority`, `check_known_deviation_sync`, `check_docs_quality`, `check_docs_content_policy --strict`, `check_docs_structure`, `check_docs_consistency --domain db`, and `generate_adr_authority --check`.
- `uv run python tools/run_validation_gates.py`; `uv run pytest tests/tools/test_check_adr_preservation.py -q`.

## Completion criteria
- The classification table above is complete and every held item has a reason (`AC-1`).
- Only the ADR-008 file differs, inside `## Decision`; no `ADR-008 DD-NN` token lost; no preservation ERROR (`AC-2`).
- The checkers pass and the before/after byte sizes are reported (`AC-3`, `AC-4`).

## Out of Scope
Design page edits, other ADRs, Verification consolidation, checker changes, `## Approval`, `## Known Deviations`, Invariants, test citations (all per the Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Classify and apply the candidate edits E1, E2 (Implementation > Procedure) | Completed | 2026-12-25 | 2026-12-25 | Classified all DD items; E2 applied (DD-24 -> DD-09 reference), E1 and Retention rule held; changed file: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md; 45734 -> 45693 B (-41 B, 0.1%) |
| 2 | Run the documentation checkers and record sizes (Validation plan) | Completed | 2026-12-25 | 2026-12-25 | check_adr_preservation no ERROR (2 WARNING: Decision text changed, DD-9 gained attribution); all AC-3 checkers and run_validation_gates pass; 48 passed |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261225-125714_adrcmp002_migrate-adr008-implementation-detail.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-125756_adrcmp002_migrate-adr008-implementation-detail.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-141028
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
