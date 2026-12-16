## Goal

- Repoint the `SessionTarget` import at `:19` from `agent.session` to `agent.services.models` (REQ-008).

## Scope

**Release unit**: atomic SessionTarget move with all repoints

## Assumptions

- Verified at HEAD 146f02001: `:19` is `from agent.session import SessionTarget` (the file's only `agent.session` import); `:416` (`assert seen == [identity, SessionTarget(5, 2)]`) is the equality-semantics lock for the moved type; the suite collects 21.
- Re-verified at execution HEAD c0c5ce828: `:19` and the `:416` equality lock byte-identical; suite re-captured at 21.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- One-line repoint to `from agent.services.models import SessionTarget`; no other change (REQ-008).

## Alternatives considered

- Leaving the import on `agent.session`: rejected - REQ-001 leaves no name-based consumers of the old owner.

## Implementation

### Target file
`tests/agent/test_orchestrator_bg_failure_threshold.py`

### Procedure

1. In commit 4 (Plan Phase 2 commit series, per REQ-011 order): change only `:19`.

### Method

- Import-hunk-only diff; assertions byte-identical (AC-3).

### Details

- This suite is also the `bg_task_monitor` behavior lock (Plan row: 21 tests) - it exercises `current_task_target()` against the repointed production import in the same commit series.

## Compatibility considerations

- `:416`'s equality semantics depend on the frozen dataclass being moved unchanged - the pass proves the move preserved them.

## Security considerations

- Test import repoint only.

## Rollback considerations

- Commit 4 revert (shared with the other three test files).

## Validation plan

- `git diff -- tests/agent/test_orchestrator_bg_failure_threshold.py` shows one import hunk (AC-3).
- `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py -q`: 21 pass (AC-1).

## Completion criteria

- The file's `SessionTarget` comes from `agent.services.models` and its equality lock passes (REQ-008; AC-1, AC-3).

## Out of Scope

- all assertions and fixtures in the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the :19 SessionTarget import | Completed | — | 2026-12-16 | REQ-008; commit c39bfc1e2; Plan step 2 |
| 2 | Run the suite at baseline and confirm the import-only diff | Completed | — | 2026-12-16 | AC-1, AC-3; 21 passed; import-only diff |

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
- **Related target files**: `tests/agent/test_orchestrator_bg_failure_threshold.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD c0c5ce828: the `:19` import line and the `agent.bg_task_monitor` block `:10-18` matched byte-identical.
- Executed in commit c39bfc1e2 (REQ-008): `:19` repointed to `from agent.services.models import SessionTarget`; the `agent.bg_task_monitor` import block untouched.
- Gates: AC-1, AC-3 - suite 21 passed at baseline; import-hunk-only diff confirmed by the hunk-line filter.
