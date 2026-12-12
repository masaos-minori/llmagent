# Procedure 20261212-202104_01 — `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`

Plan: `plans/done/20261211-101441_adrdev001_adr008-known-deviation-drift.md` (table row 1)

## Goal

Rewrite the SHARED-005 and SHARED-006 Known Deviations bullets to the current state, citing only
IDs that have an inventory entry (REQ-001, REQ-002).

## Scope
**Release unit**: Unit 1 `adr008-known-deviations` (with table row 3, `tools/_docs_size_exceptions.py`;
one commit)

Modifies only the two bullets at lines 378-379. The `## Known Deviations` heading, the SHARED-003
and SHARED-004 bullets, every citation attribution (`ADR-008 DD-09`, `ADR-008 DD-23 and ADR-008
DD-24`, `ADR-008 DD-26, INV-23`), the approval record at line 422 (including its
`SHARED-003 to SHARED-007` range), and all Decision, Invariant, and Approval text stay unchanged.

## Change report — owner approval (Plan Phase 1 gate, REQ-005)

Owner approval of the Known Deviations rewording and the SHARED-009 citation removal is recorded
here as a statement, not written into the ADR: the repository owner's standing instruction in
`memo2.md` directs proceeding with the recommended option for every owner-confirmation item, and
this procedure executes that recommended option (Plan Assumptions, UNK-01/UNK-02 resolved
20261212). No pending item (NC-013, NC-014, AAL-044) changes state.

Sentence-level mapping (required by `check_adr_preservation.py` for the changed section):

- Old SHARED-005: "Episodic retention configuration (periods per event type) is not defined."
  maps to: the periods and defaults are approved and configured in `config/agent.toml`; only
  NC-013 (recurrence step) and NC-014 (execution cadence) remain open — per the SHARED-005
  inventory entry (`governance_03`) and `config/agent.toml` lines 144-149.
- Old SHARED-006: "audit.sqlite has none because no process opens it (SHARED-009)" maps to: the
  audit store has its own capacity classification owned by the Audit Writer
  (`scripts/audit_store/capacity.py`, db_10); the `SHARED-009` citation is removed because the
  Writer is implemented and no inventory entry exists (Current-Specification-Only Policy: a
  resolved item keeps no active citation). The clause "the numeric thresholds remain unconfirmed
  (ADR-008 DD-26, INV-23)" is preserved verbatim.

## Assumptions
- `check_adr_preservation.py` lists `Known Deviations` in `_ERROR_SECTIONS`; the single "section
  'Known Deviations' text changed" finding is the intended, owner-approved change (Plan
  Assumptions) and is the checker's only finding when citations stay intact. The checker is not
  wired into the hooks or gate runner.
- The new ceiling is recorded by procedure 20261212-202104_03 in the same commit; alone, this
  row's edit would leave `check_docs_structure` above the old ceiling.

## Design decisions
- Bullets state current behavior only, in the Plan Design's target sentences; no approval text,
  no history narrative.
- Byte cost is measured, not compressed: SHARED-005 193 bytes for 107, SHARED-006 287 bytes for
  254 (measured 20261212); compression under 68132 was proven infeasible.

## Alternatives considered
- Invent a SHARED-009 inventory entry: rejected (the item is resolved; the inventory does not
  hold resolved items).
- Compress other bullets to free bytes: rejected (out of the row's scope and touches protected
  citation context in SHARED-003/004).

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`

### Procedure
1. Replace line 378 with:
   `- **Known Issue:** SHARED-005 — retention periods and defaults are approved and configured in \`config/agent.toml\`; the recurrence step (NC-013) and the execution cadence (NC-014) remain open.`
2. Replace line 379 with:
   `- **Known Issue:** SHARED-006 — the capacity policy is implemented for the five non-EventBus stores; \`audit.sqlite\` has its own capacity classification owned by the Audit Writer (\`scripts/audit_store/capacity.py\`, db_10); the numeric thresholds remain unconfirmed (ADR-008 DD-26, INV-23).`
3. `wc -c` the file; the measured size is the value procedure 03 records as the new ceiling.

### Method
- Single targeted replacement per bullet; verify with `git diff` that only lines 378-379 changed.

### Details
- N/A: covered by Procedure.

## Compatibility considerations
- `check_known_deviation_sync.py` matches the `**Known Issue:** SHARED-NNN` bullet form and
  checks IDs against the inventory; the rewritten bullets keep that form.
- Six test files still cite SHARED-009 in comments (out of scope; Work Item WI-ADRDEV-01).

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- Revert the Unit 1 commit (bullets and ceiling record together).

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `git diff --stat` on the file | only lines 378-379 changed |
| 2 | `wc -c docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 68251 (feeds procedure 03) |
| 3 | `uv run python -m tools.check_known_deviation_sync` | exit 0 |
| 4 | `uv run python tools/check_adr_preservation.py docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | only "section 'Known Deviations' text changed" |
| 5 | `uv run python tools/check_adr_reference.py`; `uv run python tools/check_adr_structure.py` | exit 0 |
| 6 | `uv run python tools/check_docs_content_policy.py --strict` | exit 0 |

## Step notes
- 20261212: implemented in Unit 1.
