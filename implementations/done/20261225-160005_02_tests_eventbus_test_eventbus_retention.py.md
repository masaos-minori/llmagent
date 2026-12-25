## Goal
Pin the three eventbus CHECK clauses.

## Scope
**Release unit**: N/A: not part of a release unit
- Appends new test classes to the one host file; no existing test changes.

## Assumptions
- Evidence checked at HEAD `f35b38f89` (Read and `rg`): every CHECK clause below exists in its DDL owner and no test attempts a violation.
- Production DDL builders only; no `CREATE TABLE` is added to any test file (Plan AC-2). No production file changes (REQ-008).

## Design decisions
- Each def attempts a violating insert and, where the Plan says so, a violating update, asserts `sqlite3.IntegrityError`, and reads the row back unchanged. Each class docstring records the owning layer per constraint: the Python validator is primary where one exists and the DDL CHECK is the backstop pinned here (REQ-007).

## Alternatives considered
N/A: the approach is fixed by the Plan (Design decisions D1 to D3).

## Implementation
### Target file
`tests/eventbus/test_eventbus_retention.py`

### Procedure
1. Read the host module's fixtures and helpers named in the Plan.
2. Add the class and defs below.
3. Run the file's tests.
4. Run the mutation: remove one CHECK clause from the canonical DDL source locally, confirm the matching def fails, restore the file, confirm `git diff` shows no production change.

### Method
Edit tool; append after the existing classes named in the Plan row.

### Details
- Fixture: the module's `db` fixture (`eventbus.db_conn.open_db` applies `schema.sql`) and the helpers `_insert_event`, `_outbox`, `_participant`, `_legal_hold`.
- Defs: `TestEventbusCheckConstraints` (new): `dlq_outbox.status` ('closed' refused after a real event row), `retention_participants.status` ('retired' refused), `retention_state` singleton (`id = 2` insert and `UPDATE ... SET id = 2` refused, id-1 row unchanged).
- Mutation: remove `CHECK (id = 1)` and the `dlq_outbox` status CHECK from `scripts/eventbus/schema.sql` in turn.

## Compatibility considerations
N/A: comment or governance text only; detection rules, CLI, and exit codes are unchanged.

## Security considerations
N/A: no code path, credential, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/eventbus -q -n logical`; `uv run ruff check` and `uv run ruff format --check` on the file; `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- All new defs pass unchanged, fail under their mutation, and the production DDL is unchanged afterwards.

## Out of Scope
Removing any suppression marker, fixing the findings behind them, `tests/` suppression edits, and every file other than the target (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the target as described in Implementation > Procedure | Completed | 2026-12-25 | 2026-12-25 | Added the class and defs; mutations fail only the matching def; production DDL unchanged |
| 2 | Run the validation plan | Completed | 2026-12-25 | 2026-12-25 | validation plan run; 4191 passed in the four test trees |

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
- **Requirement ID**: REQ-004, REQ-007
- **Source issue**: issues/20261224-111443_ddlcheck001_check-constraint-pins.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-235240_ddlcheck001_check-constraint-pins.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-160005
- **Related target files**: `tests/eventbus/test_eventbus_retention.py`
