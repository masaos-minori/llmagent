## Goal

- Split `:26` exactly as the commands row: `AgentSession` stays on `agent.session`, `SessionTarget` moves to `agent.services.models` (REQ-008).

## Scope

**Release unit**: atomic SessionTarget move with all repoints

## Assumptions

- Verified at HEAD 146f02001: `:26` is `from agent.session import AgentSession, SessionTarget`.
- `sessrev013` landed first (declared Depends-on): its Phase-6 rewrite of this file's fixture-family import block (at `:47-51` pre-sessrev013) is already in the tree and untouched here; the suite collects 147.
- Re-verified at execution HEAD c0c5ce828: `:26` byte-identical (the sessrev013 fixture-import rewrite at `:47-51` did not shift it); suite re-captured at 147.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- Same split shape as `tests/agent/commands/test_agent_cmd_session.py` (REQ-008 "split `:26` exactly as the commands row").

## Alternatives considered

- Editing the shared block: rejected - the fixture-family imports are the sessrev013 concern and already consolidated; this document touches only the session-types line.

## Implementation

### Target file
`tests/agent/test_orchestrator.py`

### Procedure

1. In commit 4 (Plan Phase 2 commit series, per REQ-011 order): edit only `:26`.

### Method

- Import-hunk-only diff; 147 behavior-locked tests unchanged (AC-3).

### Details

- Line numbers after the sessrev013 landing may shift; locate the `from agent.session import AgentSession, SessionTarget` line rather than trusting `:26`.

## Compatibility considerations

- This file is a `sessrev013` shared target row whose fixture lines already changed - the diff shown for this commit is only this Plan's import hunk, keeping each Plan's delta attributable (Plan Dependencies).

## Security considerations

- Test import repoint only.

## Rollback considerations

- Commit 4 revert (shared with the other three test files).

## Validation plan

- `git diff -- tests/agent/test_orchestrator.py` shows one import hunk (AC-3).
- `uv run pytest tests/agent/test_orchestrator.py -q`: 147 pass (Plan Facade-suites row).

## Completion criteria

- The 147-test hub imports the type from its new owner with zero other diff (REQ-008; AC-3).

## Out of Scope

- the sessrev013 shared-fixture imports and all orchestrator fixtures.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split the SessionTarget/AgentSession import line | Completed | — | 2026-12-16 | REQ-008; commit c39bfc1e2; Plan step 2 |
| 2 | Run the orchestrator suite at baseline and confirm the import-only diff | Completed | — | 2026-12-16 | AC-3; 147 passed; import-only diff |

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
- **Related target files**: `tests/agent/test_orchestrator.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD c0c5ce828: the `:26` combined import matched byte-identical.
- Executed in commit c39bfc1e2 (REQ-008): the line split - `from agent.services.models import SessionTarget` added above, `from agent.session import AgentSession` kept.
- Gates: AC-3 - orchestrator suite 147 passed at baseline; import-hunk-only diff confirmed by the hunk-line filter.
