## Goal
Remove the deleted members from the two Primary API rows (`REQ-005`).

## Scope
**Release unit**: unowned-surfaces-removal

## Assumptions
- Depends on seq 01 and seq 06.
- `agent_12` is hand-written; the members named in it are not evidence of liveness.

## Design decisions
- Edit the two rows only.

## Alternatives considered
N/A: the Plan records the per-member decisions and the owner-decision recommendations (UNK-01 to UNK-04); no further file-level alternative applies.

## Implementation
### Target file
`docs/23_agent/agent_12_reference-api.md`

### Procedure
- `docs/23_agent/agent_12_reference-api.md:143` (HistoryManager): remove `` `await mgr.count_tokens_async(...)`, `` from the Primary API list and keep the rest.
- `:169` (CLIView): remove `` `write_progress()`, `` and keep `setup_readline()`, `write_token()`, `async read_multiline()`.

### Method
- Edit those two lines only.

### Details


## Compatibility considerations
N/A: no production caller of any deleted member exists (re-verified in each procedure); the public inventory change is regenerated in the same release unit.

## Security considerations
N/A: no enforcement path changes; the ephemeral-key pair is kept and documented, and one persistence-filter test is added.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_content_policy.py --strict`.

## Completion criteria
- Neither row names a deleted member.

## Out of Scope
- Other rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the two Primary API rows | Completed | 20261222-162747 | 20261222-162747 |  |
| 2 | Run the documentation checkers | Completed | 20261222-162747 | 20261222-162747 | code landed in ff583880a before this run; tests/agent 5963 passed; check_docs_consistency --domain agent pass; stale count_tokens_async primary-API mention removed in this run |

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
- **Related target files**: `docs/23_agent/agent_12_reference-api.md`
