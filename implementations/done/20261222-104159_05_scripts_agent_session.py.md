## Goal
Describe `AgentSession.turn_boundary` as the boundary of one write scope, a turn or the `/compact` command, so the command path reusing it is documented (`REQ-002`: command-path failure behavior).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Step 3a finding: `turn_boundary` already captures the current `message_id` marker and a snapshot of the current history and refuses a degraded session (`scripts/agent/session.py:234-250`); a second factory would repeat it (Plan UNK-03).
- Docstring only; the degraded `RuntimeError` text stays, and `/compact` checks `is_degraded` before calling.

## Design decisions
- Keep the body unchanged; reword the docstring so it states when to call it: before the operation changes the history, because compensation restores memory to the snapshot taken here.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-03, UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/session.py`

### Procedure
- Edit the `turn_boundary` docstring at `scripts/agent/session.py:234-250`: first sentence names one write scope (a turn or the `/compact` command), add the call-before-mutation sentence.

### Method
- Docstring edit only.

### Details
- Run `uv run python tools/check_docstrings.py`.

## Compatibility considerations
N/A: no behavior of a successful turn or a successful `/compact` changes; only `/compact` failure handling and its in-memory swap change, as recorded in the Plan.

## Security considerations
N/A: no input, path, or trust boundary changes; compensation and audit behavior of the boundary stay unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py`, ruff, and the fast gates; `uv run pytest tests/agent/test_agent_session.py -q` as a smoke run.

## Completion criteria
- The docstring describes the operation scope and the call order.

## Out of Scope
- Any code change; a new factory.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the docstring | Completed | 20261222-165424 | 20261222-165424 |  |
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
- **Requirement ID**: `REQ-002` (documented command-path boundary)
- **Source issue**: issues/20261221-010542_replrev005_compressed-history-owner-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101918_replrev005_compressed-history-owner-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104159
- **Related target files**: `scripts/agent/session.py`
