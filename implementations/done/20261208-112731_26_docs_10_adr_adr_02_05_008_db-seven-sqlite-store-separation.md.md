## Goal

Record the vector schema-mode decision details and update the INV-20, INV-21 and INV-22 verification evidence from executed results only (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

DD-09, the SHARED-003 Known Issue sentence, and the Manual Review evidence lines. The Approval Record and every approved decision text other than these are not edited.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- Evidence is written only after the tests of the earlier rows have been executed; each cited node id comes from an executed run, with the command and exit code recorded in the implementation report.
- The ADR Index (`docs/10_adr/adr_01_index.md`) is not edited here; its regeneration is handed to the documentation-gate Plan (memc006).
- The Approval Record entry for the switch name needs the repository owner's approver identity; this procedure writes no new approval record and phrases the key as the implemented switch of DD-09 and DD-24, then runs the gates: if a checker demands a registered marker, the amendment is reported, not guessed.

## Design decisions

- DD-09: replace "the current unconditional default for `session.sqlite` stays until that switch is implemented (SHARED-003)" with the implemented rule: sqlite-vec loads into `session.sqlite` only when `session_vector_enabled` is true (default true); the setting is independent of the runtime `memory_embed_enabled`; a mode mismatch is a fail-closed fingerprint refusal resolved by operator Archive/Recreate.
- Manual Review: INV-20 cites the loader tests (no persistence, secret rejection); INV-21 cites the new mode-matrix and recovery tests plus the retention tests; INV-22 cites the extended removed-name scan. Any invariant half without an executed test keeps an accurate Partial or Not verified sentence with the remaining scope.

## Alternatives considered

Writing the status before running the tests was rejected: the Issue requires executed evidence only.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`

### Procedure
- Run the earlier rows' tests and record commands and exit codes.
- Edit DD-09 and the SHARED-003 Known Issue sentence to the implemented state.
- Rewrite the INV-20, INV-21 and INV-22 sentences in `### Manual Review` using only executed node ids; keep untouched sentences (INV-06..INV-12, INV-23).
- Run `uv run python tools/check_adr_invariant_matrix.py` and `uv run python tools/run_validation_gates.py`.

### Method
- Cite tests as `path::node` so `check_adr_invariant_matrix.py` can resolve them.

### Details
- Keep ADR alternatives, approval records and invariants intact (`docs/00_governance/governance_01_documentation-policy.md`).

## Compatibility considerations

Documentation only.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria

- DD-09 and the Manual Review text match the executed state; every cited test resolves.

## Out of Scope

- ADR Index regeneration (memc006).
- Closing SHARED-003 and SHARED-004 in the ledger.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-124705 | 20261208-124705 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-124705 | 20261208-124705 |  |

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
- **Requirement ID**: `REQ-007` (ADR evidence and the vector schema-mode decision record)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
