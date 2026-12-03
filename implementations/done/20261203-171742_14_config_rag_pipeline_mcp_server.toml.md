## Goal

Add the capacity block to the read-side RAG server's own file with the same values as the RAG owner file, so that server reports readiness for `rag.sqlite` from its own configuration (REQ-003, AC-1).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `config/rag_pipeline_mcp_server.toml`.

## Assumptions
- The values are copies of the owner file's values; equality is enforced by the validator rule and the test, not by a runtime cross-file read.
- Values stay unconfirmed (UNK-01) and carry the same `Needs confirmation` marker as the owner file.
- Backup age is not written here: its default stays `None` and it is report-only (REQ-006).

## Design decisions
- A copy in each process's own file, because the server process cannot read `config/ingester.toml` (`ConfigLoader.restrict_to`).
- The read-side server reports readiness only; it does not refuse writes, so its block carries the metrics, not an admission decision.

## Alternatives considered
- Reading the owner file — rejected by configuration isolation and by the Plan.
- Omitting the block — rejected: the server reports readiness for the same store.

## Implementation
### Target file
`config/rag_pipeline_mcp_server.toml`
### Procedure
- Add the capacity block with the same unit-suffixed warning/critical pair as `config/ingester.toml`.
- Comment that the values must equal the owner file's values.
### Method
- Keys are read through the existing RAG resolution path (`scripts/rag/config_resolution.py`, Plan row 26); `RagConfigValidator` already runs as the schema stage for this mapping.
### Details
- No key is renamed; no existing server key changes.
- Execution notes: the block is a commented key list, not a `[capacity]` table, because a confirmed value
  enters as a flat top-level key; no value is written while the numbers are unapproved (UNK-01), so the copy
  and the owner both carry nothing. The keys stay top-level above the `[dedup]` and `[control]` tables, which is
  where TOML puts top-level keys. Each metric is its own comment block because
  `tools/check_config_comment_length.py` reports a run of more than 5 consecutive comment lines.

## Compatibility considerations
- `deploy/deploy.sh` already copies this file.
- The health body mapping (Plan rows 36-39) reads the level for this process, so the block and the mapping belong to phases that are validated in order.

## Security considerations
- No new boundary: the server still reads only its own file.

## Rollback considerations
- Revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_config_resolution.py` (Plan row 30 compares this file with the owner values)
- `uv run python tools/check_docs_consistency.py` for the documentation claims that name the RAG configuration files

## Completion criteria
- The read-side server reports the same levels as the owner for the same store, and a value that differs from the owner fails validation (AC-1, AC-2).

## Out of Scope
- The validator rule, the resolution layer, and the health-body mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | commented key list added as the read-side copy, kept top-level above the [dedup] and [control] tables; no value written (UNK-01). |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-03 | 2026-12-03 | no test row of its own; the comparison cases belong to Plan row 30. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | tests/rag/test_config_resolution.py passes; validation gates pass, including check_config_comment_length.py. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | documentation is out of scope for this row; the health-body mapping is Plan rows 36-39 and the prose is Plan row 47. |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `AC-1`, `AC-2`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `config/rag_pipeline_mcp_server.toml`
