## Goal
- Make ADR-008 state the verified `mcp_dedup.sqlite` open behavior (an identity or shape refusal stops the open; the operator resolves it with `resolve_store`; non-retryable tools fail closed meanwhile) and drop the three stale "Audit Writer not yet implemented" phrases (`REQ-002`: operator-resolved refusal wording; `REQ-003`: Audit Writer status; `REQ-006`: AAL-044 untouched; `REQ-007`: size ceiling).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: five sentences of `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`: the `mcp_dedup.sqlite` bullet of "Stores Outside the Platform Domains", the Recovery Source line, and the three status phrases in the Target components, Target processes, and Ownership lines.
- Out of scope: see the Out of Scope section.

## Assumptions
- `UNK-01` is resolved by recommendation (Plan Unknowns row): `REQ-002` aligns two sentences with approved DD-22 ("A refused file is archived and recreated by the operator"). It keeps the disposable-ledger class and the fail-closed rule, so it changes no decision. No approval record and no pending bullet is added: a pending bullet would exceed the size headroom, and approval is never inferred (`governance_01` ADR Acceptance Evidence Standard). The owner may veto by reverting the two sentences.
- The Recovery Policy Matrix cells and DD-22 shorthand stay unchanged; they read correctly as the end state of an operator step. They are reported as a maintainer proposal marked `Needs Confirmation`.
- Overlap judgment (Step 2): the overview002 Plan also edits ADR-008. This document runs first (Plan Scope Dependencies) and the two edits are applied one at a time; re-read the file before each edit. Sequencing dependency, not a conflict.
- Line numbers are hints; the quoted text is authoritative. At generation time: bullet `:150`, Target components `:155`, Target processes `:156`, Ownership `:318`, Recovery Source `:321`.
- Byte budget (Step 3a measurement): the file is 68248 B against the ceiling 68254 B (`tools/_docs_size_exceptions.py`). The replacement texts below were measured to give 68242 B (12 B headroom). A longer wording MUST be shortened, not the ceiling raised.

## Design decisions
- State only what the code does and point to db_09 for the state detail (`skills/DESIGN.md` "Avoid implementation-reference duplication"): no runbook commands are copied into the ADR.
- For the Audit Writer, delete the status phrase instead of writing a new claim: ADR-018 owns the process boundary and states that the process lives in `scripts/audit_store/`.

## Alternatives considered
- Leave the two recovery sentences and apply `REQ-003` only: rejected because the sentences remain wrong against the code; kept as the fallback if the owner vetoes.
- Add a pending approval bullet and an `AAL` ledger entry for the reword: rejected because it exceeds the 6 B size headroom and edits `governance_03`, which is out of scope.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`

### Procedure
1. Re-read the file and run `wc -c` on it (expect 68248 before the edit).
2. Replace the status phrases (three edits, each a unique-text Edit):
   - Target components line: `(ADR-018; not yet implemented)` becomes `(ADR-018)`. The same text also ends the Ownership line, so include the preceding words of each line to make each Edit unique: `the Audit Writer process that owns `audit.sqlite` (ADR-018; not yet implemented)` and `` `audit.sqlite` by the Audit Writer process (ADR-018; not yet implemented)``.
   - Target processes line: `the Audit Writer process (not yet implemented)` becomes `the Audit Writer process`.
3. Replace the recovery sentences (two Edits):
   - In the `mcp_dedup.sqlite` bullet, replace `recreated empty on loss, corruption, or shape mismatch, not backed up or restored by `recover_corruption()` or `rotate_all_dbs()`; after recreation non-retryable tools fail closed until operator resolution.` with `refused on loss, replacement, or shape mismatch until the operator runs `resolve_store` (archive, then recreate empty; see db_09), not backed up or restored by `recover_corruption()` or `rotate_all_dbs()`; non-retryable tools fail closed meanwhile.`
   - In the Recovery Source line, replace `` `mcp_dedup.sqlite` is recreated empty and `mdq.sqlite` `` with `` `mcp_dedup.sqlite` is recreated empty by the operator and `mdq.sqlite` ``.
4. Run `wc -c` again (expect 68242, at most 68254).

### Method
- Use `Edit` with exact old text; do not reflow other lines.
- Check that `git diff` for the file shows only those five changed lines.

### Details
- Do not edit the Recovery Policy Matrix rows, DD-22, the "Current Decision Approval (pending)" line, the 2026-12-04 and 2026-12-06 amendment records, or the front matter.
- Do not edit `governance_03` or add an `AAL` entry.

## Compatibility considerations
- Pinned phrases: `tools/check_db_separation.py` and `tools/check_adr_preservation.py` hold no assertion on the changed phrases (Plan Step 3 `rg` result); run the validation gates to confirm.
- The ADR keeps the disposable-cache classification and the fail-closed rule; only the description of who recreates the file changes.

## Security considerations
- The reworded text is more conservative: it removes the impression that a lost ledger is silently recreated while non-retryable replay protection is fail-closed.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `wc -c docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` is at most 68254.
- `git diff -- docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` shows no change to AAL-044 cells, the pending approval line, or the amendment records.
- `uv run pytest tests/shared/test_mcp_dedup.py -q` passes (evidence run; no code changes).
- `uv run python tools/run_validation_gates.py` reports no new finding.

## Completion criteria
- No ADR-008 line says the Audit Writer is not yet implemented; the 2026-12-06 amendment history line is unchanged (`REQ-003`).
- The bullet and the Recovery Source line state operator-resolved refusal with fail-closed non-retryable tools (`REQ-002`).
- AAL-044 cells, pending line, and governance record are unchanged (`REQ-006`).
- ADR-008 is at most 68254 B and the gates report no new finding (`REQ-007`).

## Out of Scope
- Approving or implementing AAL-044; the Recovery Policy Matrix cells and DD-22 shorthand (maintainer proposal).
- db_08 and the Overview file page (separate procedures); db_09 and db_10 (verified consistent).
- Any change to the dedup store code or the Audit Writer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the three "not yet implemented" phrases | Completed | 20261222-145231 | 20261222-145231 | Files: docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md; stale check clean |
| 2 | Reword the `mcp_dedup.sqlite` bullet and the Recovery Source line (size-neutral wording) | Completed | 20261222-145231 | 20261222-145231 | Caveat: `UNK-01` resolved by recommendation; see Assumptions |
| 3 | Check the byte size, run the dedup test evidence and the validation gates | Completed | 20261222-145231 | 20261222-145231 | wc -c 68242 (<=68254); test_mcp_dedup.py pass; gates pass; documentation-only, replaced by run_validation_gates.py; docs/00_index.md task-scope row not applied beyond the doc edits themselves |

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
- **Requirement ID**: `REQ-002` (operator-resolved refusal wording), `REQ-003` (Audit Writer status), `REQ-006` (AAL-044 untouched), `REQ-007` (size and gates)
- **Source issue**: issues/20261222-113436_overview001_store-recovery-contract-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-124545_overview001_store-recovery-contract-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-143822
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
