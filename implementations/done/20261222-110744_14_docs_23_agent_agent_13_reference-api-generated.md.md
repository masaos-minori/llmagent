## Goal
Regenerate the generated agent reference page (`REQ-005`).

## Scope
**Release unit**: unowned-surfaces-removal

## Assumptions
- Depends on seq 13.

## Design decisions
- Run the generator for the agent domain and review the diff.

## Alternatives considered
N/A: the Plan records the per-member decisions and the owner-decision recommendations (UNK-01 to UNK-04); no further file-level alternative applies.

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure
- Run `uv run python tools/generate_reference_table.py --type agent`.

### Method
- Expected change: the `ReductionCandidate` row (`docs/23_agent/agent_13_reference-api-generated.md:87`) is removed.

### Details
- No unrelated row may change.

## Compatibility considerations
N/A: no production caller of any deleted member exists (re-verified in each procedure); the public inventory change is regenerated in the same release unit.

## Security considerations
N/A: no enforcement path changes; the ephemeral-key pair is kept and documented, and one persistence-filter test is added.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`; `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/check_docs_quality.py`.

## Completion criteria
- The page is consistent with the manifest.

## Out of Scope
- Hand-written pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the page and review the diff | Completed | 20261222-162747 | 20261222-162747 |  |
| 2 | Run the documentation checkers | Completed | 20261222-162747 | 20261222-162747 | code landed in ff583880a before this run; tests/agent 5963 passed; check_docs_consistency --domain agent pass |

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
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
