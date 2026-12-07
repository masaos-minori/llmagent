## Goal
- Record the audit store's capacity policy in the inventory and remove the sentence that says the store has no capacity policy (REQ-007; AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `docs/41_db/db_08_active_databases.md`: the capacity paragraph (line 27) and the `audit.sqlite` entry. The other store entries and the backup and recovery sentences are not changed.

## Assumptions
- Verification 2026-12-07: the capacity paragraph is at `docs/41_db/db_08_active_databases.md:27` as stated; its stale clause is `audit.sqlite` has no capacity policy because no process opens it, and the sentence naming the five `scripts/db/config.py` store-path keys is the one the coverage note must qualify. The prior batch committed this file in commit 485816540, so the audit entry's existing lines are present and unchanged by this row.
- The clause "and `audit.sqlite` has no capacity policy because no process opens it" is stale against the audit entry in the same document, which records that `scripts/audit_store/writer_main.py` opens the store.
- The inventory states no numeric threshold, so the new sentences name the policy and the configuration keys, not the values.

## Design decisions
- Rewrite the clause so the five path-key stores stay the scope of the shared collector and the audit store is named as the exception measured by its own Writer, which keeps the paragraph true after this change.
- State plainly that the audit store's state names are not the shared vocabulary and that the divergence is an open owner decision, so the inventory does not claim agreement that the code does not provide.

## Alternatives considered
- `N/A: docs-only row with two edits in one file.`

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`
### Procedure
- In the capacity paragraph, replace the stale clause with the audit exception: the store has a capacity policy measured by the Writer itself (`scripts/audit_store/capacity.py` (new)), not by the shared collector, because it has no `DbConfig` path key.
- Add the coverage note the same paragraph needs: `tests/integration/test_capacity_policy_invariant.py` asserts a store-path-key entry for every store it covers, so the audit store is covered by `tests/integration/test_audit_capacity_roundtrip.py` (new) instead.
- Add two lines to the `audit.sqlite` entry: one for the readings and the states, and one for readiness, stating that a critical state refuses a new intent record while a completion record is still appended.
### Method
- Documentation change only.
### Details
- The audit entry keeps its existing Owner, Config source, Schema authority, Lifecycle, Recovery, Role, Status and Permissions lines; the new lines are appended after them.

## Compatibility considerations
- `N/A: no code reads this document; the docs checker compares its claims against source, so the modules named here must exist when this lands.`

## Security considerations
- `N/A: no path, identity or credential is stated.`

## Rollback considerations
- `N/A: revert the commit.`

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain db` — no finding.
- `uv run python tools/run_validation_gates.py` for the changed path.

## Completion criteria
- No sentence in the document claims the audit store has no capacity policy, the audit entry names the states and the fail-closed rule, and the INV-23 exclusion of this store is stated.

## Out of Scope
- The store architecture document (row 21), the health document (row 23), and the invariant test, which is a reference file of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the stale clause and add the audit entry lines | Completed | 20261208-000924 | 20261208-000924 | Replaced the stale clause 'audit.sqlite has no capacity policy because no process opens it' with the audit exception measured by the Writer itself, added the coverage note for tests/integration/test_capacity_policy_invariant.py and tests/integration/test_audit_capacity_roundtrip.py, and appended two lines to the audit.sqlite entry: Capacity policy and Readiness. Existing lines unchanged. |
| 2 | Run the documentation checker named in Validation plan | Completed | 20261208-000924 | 20261208-000924 | uv run python tools/check_docs_consistency.py --domain db: No issues found. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The wording about the vocabulary depends on the owner decision recorded in the Plan's Blocker Log; the text states it as an open decision until the owner answers | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007` (the store inventory owner records capacity and readiness per store)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `docs/41_db/db_08_active_databases.md`
