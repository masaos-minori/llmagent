## Goal

State in the `session.sqlite` section that the vector schema depends on `session_vector_enabled` (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

The `Vector schema` bullet of the `session.sqlite` section only.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- Written after the production rows land so the statement matches the code.

## Design decisions

- Reword the bullet: `episodic_events_vec` exists only while `session_vector_enabled` is true (default true), with L2 distance and the code-level embedding dimension; FTS, events and relations exist in both modes; a mode mismatch needs operator Archive/Recreate. Keep the existing note about the legacy `memories_vec` name.

## Alternatives considered

N/A: a one-bullet edit.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
- Edit the bullet; do not add file or signature inventories.

### Method
- English text; follow `skills/DESIGN.md` docs content policy.

### Details
- Run `uv run python tools/check_docs_consistency.py --domain db`.

## Compatibility considerations

Documentation only.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain db` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The bullet matches the code and the gates pass.

## Out of Scope

- Other db pages (re-checked by the documentation-gate Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-124705 | 20261208-124705 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261208-124705 | 20261208-124705 | full suite -n 2 with coverage: 18079 passed, 2 failed (tests/eventbus health 503, environment-dependent, pass alone and unrelated to this change); diff-cover 100% on 44 changed lines |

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
- **Requirement ID**: `REQ-007` (database page states the mode-dependent vector schema)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `docs/41_db/db_08_active_databases.md`
