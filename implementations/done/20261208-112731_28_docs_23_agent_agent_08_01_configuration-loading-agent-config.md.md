## Goal

Add a `session_vector_enabled` row to the key table next to `sqlite_vec_so` (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

One table row (and the key list line if the page lists infrastructure keys there).

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- The embedding/dedup Plan (memc002) later edits other rows of this table (removes `memory_max_inject_semantic`); the edits are on different rows (sequencing dependency).
- Row format: `| key | reading component | value type | unit | code default | reload class |`; the reload class is `[RESTART]` like `sqlite_vec_so`, because the helper reads it at construction.

## Design decisions

- Row: `session_vector_enabled` | SQLiteHelper and the session schema builder | boolean | n/a | `True` | [RESTART], with a short note that a change on an existing database needs operator Archive/Recreate.

## Alternatives considered

N/A: one row.

## Implementation
### Target file
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Procedure
- Insert the row after the `sqlite_vec_so` row.

### Method
- Keep column alignment of the table.

### Details
- Run `uv run python tools/check_docs_consistency.py --domain agent`.

## Compatibility considerations

Documentation only.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The key is documented with the code default and the reload class.

## Out of Scope

- Removing keys (memc002).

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
- **Requirement ID**: `REQ-007` (the new key is documented)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
