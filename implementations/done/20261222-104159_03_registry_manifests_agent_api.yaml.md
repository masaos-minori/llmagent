## Goal
Regenerate the agent API manifest so it lists the new public function `commit_compressed_history` (`REQ-008`: generated reference matches the surface).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Depends on `seq` 01.
- The file is generated and never edited by hand.

## Design decisions
- Run the repository generator and review the diff.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-03, UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests`.

### Method
- Expected change: one new entry for `scripts/agent/turn_persistence.py` (`kind: async function`, name `commit_compressed_history`); the neighboring entries are at `registry/manifests/agent_api.yaml:2342-2356`.

### Details
- If the replrev004 procedures have already been implemented, their manifest changes are part of the same regenerated file; if any other manifest changes, stop and report it.

## Compatibility considerations
N/A: no behavior of a successful turn or a successful `/compact` changes; only `/compact` failure handling and its in-memory swap change, as recorded in the Plan.

## Security considerations
N/A: no input, path, or trust boundary changes; compensation and audit behavior of the boundary stay unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The manifest matches the source and lists the new function.

## Out of Scope
- The generated page (`seq` 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifests and review the diff | Completed | 20261222-165424 | 20261222-165424 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-165424 | 20261222-165424 | gates pass; mypy clean; lint-imports 10 kept; tests/agent 5969 passed; diff-cover 100% on changed scripts |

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
- **Requirement ID**: `REQ-008` (generated reference)
- **Source issue**: issues/20261221-010542_replrev005_compressed-history-owner-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101918_replrev005_compressed-history-owner-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104159
- **Related target files**: `registry/manifests/agent_api.yaml`
