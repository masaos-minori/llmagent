## Goal
- State the self-redirect refusal in one sentence inside the "Redirect Handling" bullet's refusal-reason inventory, so the documented reason list matches the new log reason (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Cross-plan overlap judgment (`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` shared with the crawlrev002 and crawlrev005 Frozen Plans): compatible; this document edits only the "Redirect Handling" bullet at `:99`, crawlrev005 edits the Local File Injection section (`:105` onward); crawlrev002's freshness-sentence edit sits in the same bullet but a different sentence.
- The refusal string to name is `self-redirect refused`, the reason written by the seq 01 document's guard into the existing `refused redirect hop` log shape.

## Design decisions
- Extend the existing reason inventory sentence rather than add a new bullet: the bullet already lists `cross-origin hop refused`, `same-host downgrade refused`, `non-public destination`, and `robots denied` and states each refusal is logged distinctly.

## Alternatives considered
- N/A: docs-only one-sentence change.

## Implementation
### Target file
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Procedure
- In the "Redirect Handling" bullet (`:99`), add one sentence naming the fifth refusal: a hop whose resolved target equals the current URL is refused as `self-redirect refused` without issuing the request.

### Method
- Insert after the sentence that lists the four existing refusal reasons, keeping the bullet's existing tone and one-claim-per-sentence style.

### Details
- No other sentence in the bullet changes; the freshness/visited sentence stays as crawlrev002's Plan will edit it.

## Compatibility considerations
- The docs-consistency gate compares doc claims against the code; this sentence stays true only after the seq 01 guard lands — validate this document after seq 01 in the same implementation pass.

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (fast mode selects the docs-consistency checker for the changed `docs/` file); check the bullet renders as one sentence inside the existing "Redirect Handling" bullet.

## Completion criteria
- The "Redirect Handling" bullet names `self-redirect refused` as a refusal reason (AC-3) and the docs-consistency gate reports Pass.

## Out of Scope
- Any other sentence of `rag_02_02` (Local File Injection section — crawlrev005; freshness sentence — crawlrev002).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the self-redirect refusal sentence to the Redirect Handling bullet | Completed | — | 20261222-215900 | reason inventory extended with the fifth reason plus its rule in the same sentence, so the list stays complete against the code; bullet at :99 verified, guard reason string matches (self-redirect refused); correction recorded: Source issue and Source plan are archived (issues/done, plans/done), content identical to the cited revision |
| 2 | Run the documentation checkers via `uv run python tools/run_validation_gates.py` | Completed | — | 20261222-220030 | Validate after the seq 01 guard lands docs gates Pass (quality, content policy --strict, consistency --domain rag, structure, japanese, frontmatter, known-deviation sync); no other docs page touched; validated after the seq 01 guard landed |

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
- **Requirement ID**: `REQ-004` (one-sentence self-redirect refusal in the crawler docs)
- **Source issue**: `issues/done/20261221-045555_crawlrev001_trailing-slash-self-redirect.md` (archived after generation; content identical to the cited revision)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-184029_crawlrev001_trailing-slash-self-redirect.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-194245
- **Related target files**: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
