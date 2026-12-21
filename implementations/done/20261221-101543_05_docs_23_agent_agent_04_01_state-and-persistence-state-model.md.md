## Goal
- Align the state-model sentence with the single-owner decision (REQ-005): memory injection requests the current-session exclusion and the retriever applies it in SQL before the result cap (line 164).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one sentence in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`.
- Plan: `plans/20261221-094313_memrev003_injection-exclusion-after-cap.md`, row 5.

## Assumptions
- Sequencing: implement after the injection procedure of this Plan (`implementations/20261221-101543_02_scripts_agent_memory_injection.py.md`), so the page describes behavior that exists.
- No other Plan targets this page.

## Design decisions
- Change only the sentence that says memory injection skips memories of the current session; keep the statement that the session side has no deduplication duty.

## Alternatives considered
N/A: documentation-only wording change.

## Implementation
### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Procedure
1. In the sentence at line 164 ("Deduplication between restored history and injected memory belongs to memory injection, which skips memories whose provenance `session_id` equals the current session"), reword it so memory injection requests the exclusion of memories whose provenance `session_id` equals the current session and the retriever applies it in SQL before the result limit; keep the closing clause that the session side has no deduplication duty.

### Method
- Re-read the line before editing (`rg -n "Deduplication between restored history" docs/23_agent/agent_04_01_state-and-persistence-state-model.md`) and replace only that sentence.

### Details
- Do not edit other sentences of the paragraph or any generated block.

## Compatibility considerations
N/A: documentation-only.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (the documentation checkers selected by `rules/tool-gates.md` "When to run which tool").

## Completion criteria
- The sentence names one owner chain (injection requests, retriever applies before the cap) and the documentation gates pass.

## Out of Scope
- Other documentation pages, the code, and the retrieval ranking description.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the ownership sentence | Completed | 20261221-110009 | 20261221-110034 | docs sentence updated |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-154137 | 20261221-154137 | full suite and diff-cover passed (memrev003 batch) Reopened: batch full suite failed; not yet closed; full suite and diff-cover passed (memrev003 batch, after fixing 2 out-of-scope test doubles) |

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
- **Requirement ID**: `REQ-005` (one statement of ownership: injection requests the exclusion, the retriever applies it)
- **Source issue**: issues/20261221-022834_memrev003_injection-exclusion-after-cap.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094313_memrev003_injection-exclusion-after-cap.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101543
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
