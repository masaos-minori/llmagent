## Goal
Regenerate the agent API manifest so the deleted `ReductionCandidate` class entry is removed (`REQ-005`).

## Scope
**Release unit**: unowned-surfaces-removal

## Assumptions
- Depends on seq 04. The file is generated and never hand-edited.

## Design decisions
- Run the repository generator and review the diff.

## Alternatives considered
N/A: the Plan records the per-member decisions and the owner-decision recommendations (UNK-01 to UNK-04); no further file-level alternative applies.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests`.

### Method
- Expected change: the `ReductionCandidate` entry (`registry/manifests/agent_api.yaml:361-366`) is removed; the `is_trusted_source` and `get_allowed_ephemeral_keys` entries (`:543-552`) stay.

### Details
- Any unrelated change must be explained or the step stopped and reported.

## Compatibility considerations
N/A: no production caller of any deleted member exists (re-verified in each procedure); the public inventory change is regenerated in the same release unit.

## Security considerations
N/A: no enforcement path changes; the ephemeral-key pair is kept and documented, and one persistence-filter test is added.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The manifest matches the source.

## Out of Scope
- The generated page (seq 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifests and review the diff | Completed | 20261222-162746 | 20261222-162746 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162746 | 20261222-162746 | code landed in ff583880a before this run; tests/agent 5963 passed; check_docs_consistency --domain agent pass |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261221-010544_replrev007_unowned-public-surfaces.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-103831_replrev007_unowned-public-surfaces.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-110744
- **Related target files**: `registry/manifests/agent_api.yaml`
