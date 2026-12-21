## Goal
- State in the "Implementation Note: Persistence for `on_session_stop`" section that exact-hash dedup uses one scan of the stored events per call and that finalization stops at the shutdown deadline (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the persistence note section (lines 111-119) of `docs/23_agent/agent_11_01_memory-overview-and-modes.md`.
- Plan: `plans/20261221-094458_memrev004_dedup-full-scan-shutdown.md`, row 6.

## Assumptions
- Sequencing: implement after the ingestion and persister documents of this Plan, and after the memrev002 documentation procedure for the same page (`implementations/20261221-101300_05_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md`), which edits the dedup-condition sentence; this document adds a separate sentence and must re-read the section first, since line numbers can have shifted.
- Compatible overlap: the memrev002 Plan edits the dedup-condition sentence; this Plan adds the scan and deadline sentences. Both sentences must stay consistent: the match requires the same normalized content and the same event type, and it is evaluated against one scan of the stored events per call.

## Design decisions
- Add one short paragraph after the "Automatic extraction" sentence; do not restructure the section.

## Alternatives considered
N/A: documentation-only wording change.

## Implementation
### Target file
`docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Procedure
1. After the sentence that begins "Automatic extraction (`on_session_stop`) first compares normalized content hashes", add: the stored events of the scope are read once per call and matched through an in-memory index, so the cost does not grow with the number of extracted events; when the shutdown deadline is spent the remaining events are not processed, the call reports an incomplete run, and the session is not recorded as finalized so a later stop can complete it.

### Method
- Re-read the section before editing (`rg -n "Automatic extraction" docs/23_agent/agent_11_01_memory-overview-and-modes.md`) and add the paragraph without altering the memrev002 sentence.

### Details
- Do not edit generated blocks or other sections of the page.

## Compatibility considerations
N/A: documentation-only.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (the documentation checkers selected by `rules/tool-gates.md` "When to run which tool").

## Completion criteria
- The persistence note states the single scan and the deadline stop consistently with the type-aware dedup sentence, and the documentation gates pass.

## Out of Scope
- Other documentation pages, the code, and the near-duplicate (`duplicate_of`) description.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the single-scan and deadline paragraph | Completed | 20261221-154412 | 20261221-154429 | docs paragraph added |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-155338 | 20261221-155338 | full suite and diff-cover passed (memrev004 batch) |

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
- **Requirement ID**: `REQ-006` (the docs state the single scan and the deadline-bounded finalization)
- **Source issue**: issues/20261221-022835_memrev004_dedup-full-scan-shutdown.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094458_memrev004_dedup-full-scan-shutdown.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101805
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`
