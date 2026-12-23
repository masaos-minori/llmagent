## Goal
The page names the existing method `_canonical_neighbor_ids` instead of the removed one (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`.
- Out of scope: Other text.

## Assumptions
- memref001 (vector-disabled ingestion) and memref002 (trimming stage) are already implemented, so the retriever, injection module, and test module are in their post-change state.
- In production the event is persisted after the lookup, so it can never be its own stored candidate; the exclusion argument protected only the index-less test path.
- `FtsRetriever._recency_days` is read by scoring and stays.

## Design decisions
- Delete the ignored inputs; require the dedup index; read the policy threshold directly.

## Alternatives considered
N/A: the Plan Design chose constants over a zero-argument function.

## Implementation
### Target file
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Procedure
Rewrite the citation of `_canonical_dedup_threshold`.

### Method
Edit the document.

### Details
In the `memory_dedup_threshold` row replace `applied by `_canonical_dedup_threshold()`` with `applied by `_canonical_neighbor_ids()``.

## Compatibility considerations
Documentation only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`: no error.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-4`: `rg -n _canonical_dedup_threshold docs` prints nothing.

## Out of Scope
- Other text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261223-003119_memref005_memory-unused-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015045_memref005_memory-unused-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-152821
- **Related target files**: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
