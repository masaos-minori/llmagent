## Goal

Update the ADR-008 lines that cite SHARED-006 so no dangling register citation remains after the entry removal (`REQ-014`, the ADR keeps its Current-Specification-Only shape).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the Known Issue bullet (line 379), the verification-section citation (line 365), and — only if the checker still reports it after the first two edits — the historical approval line (line 430) in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`.
- Out of scope: the ADR's decision records and the rest of the file.

## Assumptions
- The interim pairs and revision trigger are stated without a register-ID citation; dated provenance lines stay (row 29's Assumptions).

## Design decisions

- Replace the Known Issue bullet with the current specification: the numeric threshold pairs are configured as interim values for the four production stores (interim label and revision trigger are the docs rows' text); the audit-store ownership sentence the bullet also carries stays stated in the ADR's current sections (check-1 policy: resolved deviations are removed, applicable requirements stated in current sections).
- Update the verification-section citation (line 365) from "the numeric thresholds remain unconfirmed (SHARED-006)" to the configured-interim statement without an ID citation; leave line 430 (a dated approval record naming the wording at the time) unchanged unless `check_known_deviation_sync.py` reports it as a dangling citation, in which case drop only the ID token and keep the record text (historical provenance rule, row 29's Assumptions).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`

### Procedure
1. Remove the SHARED-006 Known Issue bullet (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:379`) and state the still-applicable facts (per-store capacity policy with configured interim pairs; audit store owned by the Audit Writer) in the sections they belong to now.
2. Rewrite the INV-23 verification sentence at `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:365` to state the configured interim pairs instead of the "remain unconfirmed (SHARED-006)" claim.
3. Run `uv run python tools/check_known_deviation_sync.py`; only if it flags line 430, drop the ID token there.

### Method
No new ID may be introduced: the entry is resolved, and the checker forbids a Known Deviations bullet citing no ledger ID (failure mode 5) — hence removal, not replacement, in the Known Deviations section.

### Details
N/A: three text sites; no ADR decision text changes (no new decision or amendment record is added by this row).

## Compatibility considerations
N/A: additive or text-only change; the re-runs in the Validation plan cover existing behavior.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run python tools/check_known_deviation_sync.py` — zero ERRORs and zero WARNINGs for this file.
- `uv run python tools/run_validation_gates.py` — the docs wave passes.

## Completion criteria

- No SHARED-006 citation remains in live claim text of this file and the Known Deviations section carries no dangling or ID-less bullet (`AC-4`).

## Out of Scope

- ADR-01 index file (row 31); the INV-23 mapping code (rows 22 to 24 already satisfy it).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the Known Issue bullet and update the verification citation (`REQ-014`) | Completed | 2026-12-19 | 2026-12-19 | SHARED-006 Known Issue bullet deleted; the still-applicable capacity facts stated in the Recovery Policy Matrix `Capacity monitoring` row (three cells updated from "not yet implemented" to "implemented with interim configured pairs in the store's owner configuration file"; scope note: the matrix row is where the per-store monitoring state is stated, so the row's step-1 instruction covers it) and in the rewritten INV-23 verification sentence (line 365); no ID-less replacement bullet added to Known Deviations (failure mode 5); `audit.sqlite`'s Audit-Writer classification fact stays stated in `docs/41_db/db_10_audit_store.md` and ADR-008 DD-28 |
| 2 | Run the docs gates (`rules/tool-gates.md`) | Completed | 2026-12-19 | 2026-12-19 | `check_known_deviation_sync.py`: "No issues found"; the full docs wave in `run_validation_gates.py` passed after rows 27-31 landed |
| 3 | Confirm the checker line and only then edit the historical approval line if flagged | Completed | 2026-12-19 | 2026-12-19 | The checker did not flag the historical approval line (now 429): unchanged, dated provenance stays (row 29's Assumptions) |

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
- **Requirement ID**: `REQ-014` (ADR-008 SHARED-006 citations resolved without dangling references)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
