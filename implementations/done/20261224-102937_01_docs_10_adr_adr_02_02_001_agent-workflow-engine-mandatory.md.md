## Goal
Narrow INV-03 to what the production workflow does and mark the change pending (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- INV-03 (line 169) and one new `### Approval Record` bullet after line 266.

## Assumptions
- The ledger ID cited by the bullet is the one document 02 allocates (next free `AAL-NNN` at edit time).

- The production verify stage is the no-op `verify_fn` in `scripts/agent/workflow_engine_adapter.py` (line 170); the state-machine behavior is covered by the unit test the matrix row cites.
- The pending form is used because the invariant text is approved decision text; the owner approval is not recorded and is not written here.

## Design decisions
- Keep the invariant ID and Decision Detail 7; describe the engine guarantee and the pass-through verify stage honestly.

## Alternatives considered
- Deleting INV-03: rejected in the Plan Design (loses the tested state-machine guarantee).

## Implementation
### Target file
`docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`

### Procedure
- Replace INV-03 with: the Workflow state machine distinguishes execution success from verification success: a Task whose `verify` stage reports a failure after a successful `execute` ends `failed`, not `completed`; the production `verify` stage records the end of the turn and performs no independent verification.
- Append `- **Current Decision Approval (pending)**: ADR-001 INV-03 is narrowed to the state-machine distinction between execution failure and verification failure and states that the production verify stage performs no independent verification; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-NNN.` after the 2026-12-19 amendment bullet.

### Method
- Use Edit on line 169 and on the last Approval Record bullet to insert after it.

### Details
- Review the diff by hand; `check_adr_preservation.py` always errors on Approval changes and is not a gate here.
- The verification row at line 187 stays as is: its test proves exactly the narrowed statement.

## Compatibility considerations
- Documentation only; Decision Detail 7 and the invariant ID stay, so the index matrix row and its test citation remain valid.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_invariant_matrix.py`
- `uv run pytest tests/agent/workflow/test_workflow_engine.py -q -k verify_failure`

## Completion criteria
- INV-03 states the narrowed rule; the pending bullet cites an existing ledger entry; no approval wording was added.

## Out of Scope
- Other invariants.

- Adding a real verify stage (UNK-01), Decision Detail 7, and the matrix row in `adr_01_index.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261224-095252_adrrev004_adr001-inv03-verify.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100407_adrrev004_adr001-inv03-verify.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102937
- **Related target files**: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`
