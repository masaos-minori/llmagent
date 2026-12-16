## Goal

- Repoint the `SessionTarget` entry in the `agent.session` import block to `agent.services.models` with zero assertion or patch-string changes (REQ-008).

## Scope

**Release unit**: atomic SessionTarget move with all repoints

## Assumptions

- Verified at HEAD 146f02001: `:22-28` is `from agent.session import (` binding `SESSION_TITLE_DISPLAY_MAX_CHARS`, `SESSION_TITLE_STORAGE_MAX_CHARS`, `AgentSession`, `SchemaMissingError`, `SessionTarget`); `:183` is the `capture_target() == SessionTarget(None, 0)` lock.
- `sessrev013` landed before this Plan (declared Depends-on): its shared-fixture changes in this file are already present and untouched by this document; the suite baseline is 69 (68 at `e18fd3440` plus the guard test) - re-capture at execution time.
- Re-verified at execution HEAD c0c5ce828 (sessrev013 consolidated): the `from agent.session import (...)` block now spans `:20-26` (not the captured `:22-28`) with the same five bindings, and the `capture_target() == SessionTarget(None, 0)` lock sits at `:98` (not `:183`) - both shifted by sessrev013's fake deletion, content unchanged. Baseline re-captured at 69.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- Delete the `SessionTarget` entry from the parenthesized import and add a separate `from agent.services.models import SessionTarget` line in sorted position (REQ-008; AC-3 import-hunk-only).

## Alternatives considered

- Relying on the namespace binding (`from agent.session import SessionTarget` still resolving after commit 1): rejected - REQ-001 requires all six sites repointed; the binding only makes delaying to commit 4 safe, not acceptable as the end state.

## Implementation

### Target file
`tests/agent/test_agent_session.py`

### Procedure

1. In commit 4 (Plan Phase 2 commit series, per REQ-011 order): edit only the import block; no other line in the file changes.

### Method

- Import-hunk-only diff (`git diff -- tests/agent` for this file shows one import block); assertions, patch strings, and side_effect values byte-identical (AC-3).

### Details

- The title constants, `AgentSession`, and `SchemaMissingError` stay on `agent.session` (REQ-008 split rule).

## Compatibility considerations

- This file is a `sessrev013` shared target row; landing order is already satisfied (sessrev013 closed), so the diff shows only this Plan's import hunk.

## Security considerations

- Test import repoint only.

## Rollback considerations

- Commit 4 reverts as one unit across the four test files (REQ-011), restoring the old import lines.

## Validation plan

- `git diff -- tests/agent/test_agent_session.py` shows import-line hunks only (AC-3).
- `uv run pytest tests/agent/test_agent_session.py -q`: re-captured baseline pass (AC-3).

## Completion criteria

- The file imports `SessionTarget` from `agent.services.models` and nothing else changed (REQ-008; AC-3).

## Out of Scope

- the `sessrev013` fixture lines and every assertion in the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the SessionTarget import entry in the agent.session block | Completed | — | 2026-12-16 | REQ-008; commit c39bfc1e2; Plan step 2 |
| 2 | Run the suite at baseline and confirm the import-only diff | Completed | — | 2026-12-16 | AC-3; 69 passed; import-only diff |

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
- **Related target files**: `tests/agent/test_agent_session.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD c0c5ce828: drift recorded (annotation bullets): the `agent.session` import block measures `:20-26` with the `SessionTarget` entry at `:25`, and the behavior-lock patch string sits at `:98`, not the cited `:183`.
- Executed in commit c39bfc1e2 (REQ-008): `SessionTarget,` removed from the parenthesized `agent.session` block - the two title constants, `AgentSession` and `SchemaMissingError` stay - and `from agent.services.models import SessionTarget` added directly after the `agent.context` import inside the third-party-adjacent first-party block.
- Gates: AC-3 - suite 69 passed at baseline; the hunk filter `git diff -- tests/agent | grep -v import`-style check showed no non-import line, so assertions, patch strings and `side_effect` values are byte-identical.
