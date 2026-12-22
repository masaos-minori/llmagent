## Goal
Bring the same shutdown sentence of the REPL I/O page in line with the window-first order (`REQ-004`: documentation matches shipped behavior).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Depends on `seq` 01; the wording must match `seq` 03 so the two pages do not diverge.

## Design decisions
- Replace only the same clause in the first bullet of `### Shutdown Behavior` at `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md:47`; keep the `/exit` and `TestAbandonedReadDoesNotDelayProcessExit` sentences.

## Alternatives considered
N/A: the Issue and the Plan fix the approach (`asyncio.wait_for` owns the timeout cancellation); no file-level alternative applies.

## Implementation
### Target file
`docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`

### Procedure
- Reword the clause exactly as in the `seq` 03 procedure (remaining budget to finish, then cancel and one timeout warning), keeping this page's "armed shutdown budget" phrasing.

### Method
- Edit line 47 only.

### Details
- No other bullet of the section changes.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py` and the documentation gates of `rules/tool-gates.md` "When to run which tool".

## Completion criteria
- The sentence states the window-first order and matches the architecture page.

## Out of Scope
- Any other shutdown wording; `docs/23_agent/agent_02_runtime-architecture.md` (`seq` 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the shutdown clause at line 47 | Superseded | — | — | Superseded: Withdrawn: the plan premise was wrong. Cancel-first is the documented, test-pinned design (agent_02:158, agent_07_05:47, test_repl.py TestMidTurnSignalIsBounded); a cooperative turn ending without a timeout warning is correct. Window-first broke 4 test_repl.py tests. |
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
- **Related target files**: `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`
