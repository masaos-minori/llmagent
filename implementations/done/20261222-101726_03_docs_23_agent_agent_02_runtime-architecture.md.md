## Goal
Bring the shutdown sentence of the runtime architecture page in line with the window-first order (`REQ-004`: documentation matches shipped behavior).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Depends on `seq` 01: the sentence describes the behavior that procedure ships.

## Design decisions
- Replace only the clause "the in-flight dispatch is cancelled and the wait for that cancellation is bounded by ..." at `docs/23_agent/agent_02_runtime-architecture.md:158`; keep the references to `TestSignalDuringPromptEndsLoop` and `TestMidTurnSignalIsBounded`.

## Alternatives considered
N/A: the Issue and the Plan fix the approach (`asyncio.wait_for` owns the timeout cancellation); no file-level alternative applies.

## Implementation
### Target file
`docs/23_agent/agent_02_runtime-architecture.md`

### Procedure
- Reword the clause to: the in-flight dispatch is given the remaining time of the shared shutdown budget to finish (falling back to `_GRACEFUL_TIMEOUT_S` when no budget is attached to the loop); if it has not finished by then it is cancelled and one timeout warning is logged.

### Method
- Edit line 158 of the `#### Shutdown` paragraph; no other line changes.

### Details
- Keep the page's existing language and evidence-label style; add no new section.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py` and the documentation gates of `rules/tool-gates.md` "When to run which tool".

## Completion criteria
- The sentence states the window-first order and still cites the two test classes.

## Out of Scope
- Any other shutdown wording; `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` (`seq` 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the shutdown clause at line 158 | Superseded | — | — | Superseded: Withdrawn: the plan premise was wrong. Cancel-first is the documented, test-pinned design (agent_02:158, agent_07_05:47, test_repl.py TestMidTurnSignalIsBounded); a cooperative turn ending without a timeout warning is correct. Window-first broke 4 test_repl.py tests. |
| 2 | Run the documentation checkers | Superseded | — | — | Superseded: Withdrawn: the plan premise was wrong. Cancel-first is the documented, test-pinned design (agent_02:158, agent_07_05:47, test_repl.py TestMidTurnSignalIsBounded); a cooperative turn ending without a timeout warning is correct. Window-first broke 4 test_repl.py tests. |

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
- **Requirement ID**: `REQ-004` (documentation matches shipped order)
- **Source issue**: issues/20261221-010539_replrev002_graceful-window-cancel-first.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095651_replrev002_graceful-window-cancel-first.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-101726
- **Related target files**: `docs/23_agent/agent_02_runtime-architecture.md`
