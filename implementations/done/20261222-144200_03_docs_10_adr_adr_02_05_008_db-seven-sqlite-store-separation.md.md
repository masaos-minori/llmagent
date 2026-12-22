## Goal
- Correct the stale `session` enablement wording in the INV-08 verification row of ADR-008 without growing the file (`REQ-004`: INV-08 row no longer says the enablement condition is unimplemented, and ADR-008 stays within its 68254 B ceiling).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one parenthetical of the INV-08 verification row (`:332` at generation time).
- Out of scope: see the Out of Scope section.

## Assumptions
- Ordering: apply this edit after the overview001 ADR-008 procedure (`20261222-143822_01_...`), which shares the 6 B size headroom. Re-read the file and run `wc -c` before the edit. After overview001 the size is 68242 B (measured); this edit shrinks the file by 33 B (measured), so the result is 68209 B.
- Overlap judgment (Step 2): same file as the overview001 Plan, different sentences (that Plan edits the dedup recovery and Audit Writer status lines). Sequencing dependency, not a conflict.
- The second parenthetical of the row (`the `session` enablement condition is Not verified`, in the Verification column) is a verification-status statement and is left unchanged: no test in that row's evidence column pins the enablement condition. Reported to the owner as an open wording point, not edited here.

## Design decisions
- State the verified behavior in the shortest form: `session` loads `sqlite-vec` only while `session_vector_enabled` is set (`scripts/db/helper.py`, `DbConfig.session_vector_enabled`).

## Alternatives considered
- N/A: one parenthetical.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`

### Procedure
1. Run `wc -c` on the file (expect 68242 when the overview001 edit is applied, 68248 if it is not yet).
2. Replace `(the Episodic Vector enablement condition for `session` is not implemented, SHARED-003)` with `(`session` only while `session_vector_enabled` is set)`, within the INV-08 row text `sqlite-vec is loaded by the current default only for `rag` and `session` ... and never for `workflow` or `eventbus``.
3. Run `wc -c` again (expect 33 B fewer).

### Method
- Use `Edit` with the full unique old text of the first column of the INV-08 row.

### Details
- Do not edit the Known Deviation bullet for SHARED-003 (`:376`), the second parenthetical of the row, the matrix, or the approval records.

## Compatibility considerations
- `tools/check_known_deviation_sync.py` and the ADR checkers hold no assertion on this phrase (Plan Step 3); the validation gates confirm.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `wc -c docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` is at most 68254.
- `uv run python tools/check_known_deviation_sync.py` and `uv run python tools/run_validation_gates.py`: no new finding.

## Completion criteria
- The INV-08 row no longer says the `session` enablement condition is not implemented, and ADR-008 is at most 68254 B (`REQ-004`).

## Out of Scope
- The overview001 ADR-008 sentences, the ADR index (seq 04), the ledger (seq 01), and the Known Deviation bullets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the INV-08 row parenthetical | Completed | 20261222-145625 | 20261222-145658 | Starts after the overview001 ADR-008 procedure Files: docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md |
| 2 | Check the byte size and run the validation gates | Completed | 20261222-145658 | 20261222-145658 | wc -c 68209 (<=68254); gates pass; known_deviation_sync pass; documentation-only |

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
- **Requirement ID**: `REQ-004` (INV-08 row wording and size)
- **Source issue**: issues/20261222-113437_overview002_stale-memory-known-issues.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-125548_overview002_stale-memory-known-issues.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-144200
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
