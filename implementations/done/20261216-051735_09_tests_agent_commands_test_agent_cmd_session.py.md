## Goal

- Split `:26` so `AgentSession` stays on `agent.session` and `SessionTarget` moves to `agent.services.models` (REQ-008).

## Scope

**Release unit**: atomic SessionTarget move with all repoints

## Assumptions

- Verified at HEAD 146f02001: `:26` is `from agent.session import AgentSession, SessionTarget`; constructs/locks at `:48` (`SessionTarget(session_id, 1)` via a capture_target stub), `:559`, `:598`, `:714` (`set_title(..., target=SessionTarget(1, 1))`); the suite collects 84.
- Re-verified at execution HEAD c0c5ce828: `:26`, `:48`, `:559`, `:598`, `:714` all byte-identical; suite re-captured at 84.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- Two imports replace the line: `AgentSession` stays on `agent.session`; `from agent.services.models import SessionTarget` is added in sorted position (REQ-008).

## Alternatives considered

- Keeping the combined import through the namespace binding: rejected - REQ-008 pins the split shape, identical to the production `session_title.py` split.

## Implementation

### Target file
`tests/agent/commands/test_agent_cmd_session.py`

### Procedure

1. In commit 4 (Plan Phase 2 commit series, per REQ-011 order): edit only `:26`.

### Method

- Import-hunk-only diff; assertions and `assert_called_once_with` locks byte-identical (AC-3).

### Details

- The `:48` stub construction and the three `target=SessionTarget(1, 1)` call locks are the facade-behavior locks the Plan pins (Tests bullet 2).

## Compatibility considerations

- The commands suite is the `sessrev010` Plan's main consumer; this split is the shape `sessrev010` will reuse for the constants - order preserved by the batch sequence.

## Security considerations

- Test import repoint only.

## Rollback considerations

- Commit 4 revert (shared with the other three test files).

## Validation plan

- `git diff -- tests/agent/commands/test_agent_cmd_session.py` shows one import hunk (AC-3).
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`: 84 pass (AC-3).

## Completion criteria

- `AgentSession` and `SessionTarget` are imported from their respective owners and every lock passes (REQ-008; AC-3).

## Out of Scope

- the command behavior under test and the constants' future ownership.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split the :26 import into AgentSession-on-session plus SessionTarget-on-models | Completed | — | 2026-12-16 | REQ-008; commit c39bfc1e2; Plan step 2 |
| 2 | Run the commands suite at baseline and confirm the import-only diff | Completed | — | 2026-12-16 | AC-3; 84 passed; import-only diff |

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
- **Requirement ID**: REQ-008
- **Source issue**: issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-181516_sessrev009_recheck-stale-lazy-imports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-051735
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD c0c5ce828: the split targets matched byte-identical: `from agent.services.models import DbRecoverResult` `:25` and `from agent.session import AgentSession, SessionTarget` `:26`.
- Executed in commit c39bfc1e2 (REQ-008): the models line extended to `DbRecoverResult, SessionTarget`; `AgentSession` stays the sole `agent.session` import.
- Gates: AC-3 - commands suite 84 passed at baseline; import-hunk-only diff confirmed by the hunk-line filter.
