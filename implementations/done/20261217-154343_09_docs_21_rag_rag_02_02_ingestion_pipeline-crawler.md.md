## Goal
- Update the crawler doc so it names the single shared hop constant and describes one hop vocabulary (`REQ-008`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the Robots.txt Policy bullet that names `_MAX_ROBOTS_HOPS`, and a confirmation pass over the Address Policy and Redirect Handling bullets.

## Assumptions
- The Plan was re-verified at HEAD `5e8a0d425` after crawlrev001-004 landed; locate every site by content, not by line number (the Plan's line references predate those commits). The Plan's `Depends on` bullet (crawlrev001) is satisfied: its decision point `_hop_policy` is in `http_fetcher.py`.
- Runs after the source procedures so the doc describes the code as it stands. `rag_05_01` and `rag_05_04` are confirmed unedited (Plan Documentation Impact).
- Findings: the robots bullet was found by its text and is the only place in `docs` naming a per-loop hop constant; it now names `MAX_REDIRECT_HOPS` and states the cap is shared with the page loop. The Address Policy and Redirect Handling bullets name no per-loop constant and no sentence became wrong, so both are confirmed unedited. After the edit the completion grep returns nothing.

## Design decisions
- Name the public constant `MAX_REDIRECT_HOPS` and state that the page loop and the robots loop share it.

## Alternatives considered
- N/A: documentation-only edit.

## Implementation
### Target file
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Procedure
1. Replace the constant name. 2. Confirm the other bullets. 3. Run the doc gates.

### Method
- Locate the bullet by its text `hop cap (`_MAX_ROBOTS_HOPS`) disallows the host` and change it to name `MAX_REDIRECT_HOPS` (in `crawler_utils.py`, shared with the page loop).
- Read the Address Policy and Redirect Handling bullets and confirm they do not name a per-loop constant; edit only if a sentence became wrong.

### Details
- After the edit `rg -n "_MAX_ROBOTS_HOPS" docs` returns nothing.
- Docs are written in English.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (maps the doc to its checkers).

## Completion criteria
- The bullet names the single shared constant and the other bullets are confirmed consistent (`REQ-008`).

## Out of Scope
- `rag_05_01` and `rag_05_04` edits; code and tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the constant in the robots bullet and confirm the other bullets | Completed | 2026-12-17 | 2026-12-17 | robots bullet names MAX_REDIRECT_HOPS; other bullets confirmed unedited |
| 2 | Run the documentation checkers (`tools/run_validation_gates.py`) | Completed | 2026-12-17 | 2026-12-17 | robots bullet names MAX_REDIRECT_HOPS; other bullets confirmed unedited |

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
- **Requirement ID**: `REQ-008` (documentation)
- **Source issue**: issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-153328_crawlrev010_hop-constants-normalization-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154343
- **Related target files**: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
