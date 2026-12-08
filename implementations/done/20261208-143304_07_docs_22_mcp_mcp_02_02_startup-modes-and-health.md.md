## Goal

Document the lifespan gate placement, the probe set, the readiness definition and the liveness/readiness split for the RAG MCP server (`REQ-005`, `REQ-008`).

## Scope
**Release unit**: N/A: not part of a release unit

The health section of the page (around the `ready` / `liveness` / `security` descriptions); intent and constraints only.

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the frozen `RagPipelineConfig` DTO, so `_cfg` in the server is immutable and carries `use_mqe`, `use_rerank`, `use_refiner`, `rag_db_path`, `sqlite_vec_so`, `llm_url`, `embed_url`; the posture view already derives from `_cfg.non_secret_view()`.
- Plan correction 2026-12-08: the required-table set is derived from the public RAG DDL builder (the only constant, `scripts/db/recovery.py` `_REQUIRED_TABLE_BY_DOMAIN`, is private and lists only `documents`); test rows no longer list themselves in Related Tests so the companions resolve.
- Statements to add: the security posture gate runs at the start of the server lifespan on every launch path (a failed posture refuses to start); liveness is unconditional and does not depend on external services; readiness is derived from dependency results plus the posture `validated` flag; the RAG server probes its database (read and required tables), the sqlite-vec extension load, the embedding endpoint and, only when MQE, rerank or the refiner is enabled, the LLM endpoint, all from the immutable process configuration; the readiness `security` block carries the non-secret fingerprint; no probe output carries a path, host or token.
- Overlap judgment (sequencing, via the Plans' `Depends on` bullets): the pipeline-outcomes and contract-drift Plans (ragrem004, ragrem010) also target this module or its tests and wait for this Plan.

## Design decisions

- One subsection near the `security` field description; no code symbols beyond field names.

## Alternatives considered

N/A: documentation.

## Implementation
### Target file
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

### Procedure
- Add the statements above under the existing health contract text.
- Remove the sentence that describes the gate as a bind-time check, if present.

### Method
- English text; `skills/DESIGN.md` docs content policy.

### Details
- Run `uv run python tools/check_docs_consistency.py --domain mcp`; also read `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` to confirm its health description stays accurate (read-only).

## Compatibility considerations

Documentation only.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The page states the gate placement and the readiness definition and the checks pass.

## Out of Scope

- Other servers' health text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-150726 | 20261208-150726 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261208-150726 | 20261208-150726 | full suite -n 2 with coverage: 18204 passed, 4 skipped, 0 failed; diff-cover 94% on 37 changed lines |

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
- **Requirement ID**: `REQ-005`, `REQ-008` (gate placement, readiness definition)
- **Source issue**: issues/20261125-093147_ragrem002_rag-startup-posture-readiness.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-195143_ragrem002_rag-startup-posture-readiness.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-143304
- **Related target files**: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
