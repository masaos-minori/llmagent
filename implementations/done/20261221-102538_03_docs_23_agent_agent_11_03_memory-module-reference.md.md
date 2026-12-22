## Goal
- Rewrite the `embed_dim` bullet so it names `_build_memory_services` in `scripts/agent/factory.py` as the production construction site and drops the "no production construction site" sentence (REQ-003, REQ-004; line 51).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `embed_dim` bullet of `docs/23_agent/agent_11_03_memory-module-reference.md`.
- Plan: `plans/20261221-094622_memrev005_memory-stale-claims.md`, row 3.

## Assumptions
- Verified in the Plan: `scripts/agent/factory.py` constructs `MemoryStore(embed_dim=get_embedding_dims(), db_config=ctx.cfg.db)`; the write path falls back to the same constant when `embed_dim` is unset (`_floats_to_blob` defaults `expected_dim` to `get_embedding_dims()`).
- Compatible overlap: the memrev002, memrev003, and memrev006 Plans edit other lines of this page (lines 62, 73, 50). Re-read the bullet before editing, since earlier edits can shift line numbers. The memrev006 document deletes the accessor rows near line 50; this bullet is a separate line.

## Design decisions
- Keep the first two sentences about ownership and the fixed constant; replace only the final sentence.

## Alternatives considered
N/A: wording correction.

## Implementation
### Target file
`docs/23_agent/agent_11_03_memory-module-reference.md`

### Procedure
1. In the `embed_dim` bullet, replace "No production construction site exists in `scripts/` and this page states no wiring." with a sentence stating the construction site: `_build_memory_services` in `scripts/agent/factory.py` constructs `MemoryStore(embed_dim=get_embedding_dims(), ...)`, and ingestion passes the value to `save_event` as the expected embedding length.

### Method
- Re-read the line before editing (`rg -n "No production construction site" docs/23_agent/agent_11_03_memory-module-reference.md`).
- After the edit run `uv run python tools/check_docs_consistency.py --domain agent` and confirm that the three stale sentences no longer exist under `scripts/` and `docs/` (`rg -n "no retained consumer reads|no retained write reads|CRUD layer for the canonical|No production construction site" scripts docs`).

### Details
- Do not edit other bullets or generated blocks.

## Compatibility considerations
N/A: docstring and comment text only; no behavior change.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain agent`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The bullet names the factory construction site and no longer says that no production construction site exists.
- `check_docs_consistency.py --domain agent` reports no findings.

## Out of Scope
- Whether `embed_dim` should move out of `MemoryStore` (a design question), any behavior change, and the generated reference page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `embed_dim` bullet | Completed | 20261222-071400 | 20261222-071530 | Files: docs/23_agent/agent_11_03_memory-module-reference.md |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261222-071159 | 20261222-071159 | end-of-batch filtered full suite with --cov Pass; diff-cover Pass (base master); cycle-1 select_cycle_tests escalated filtered full suite: 20308 passed |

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
- **Requirement ID**: `REQ-003` (name the factory construction site), `REQ-004` (no stale sentence remains)
- **Source issue**: issues/20261221-022836_memrev005_memory-stale-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094622_memrev005_memory-stale-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-102538
- **Related target files**: `docs/23_agent/agent_11_03_memory-module-reference.md`
