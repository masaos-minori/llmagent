## Goal

- Split the `:14` import so the title constants stay on `agent.session` and `SessionTarget` comes from `agent.services.models` (REQ-004).

## Scope

**Release unit**: atomic SessionTarget move with all repoints

## Assumptions

- Verified at HEAD 146f02001: `:14` is `from agent.session import SESSION_TITLE_DISPLAY_MAX_CHARS, SessionTarget` (this module imports only the DISPLAY constant; `SESSION_TITLE_TRUNCATE_AT` at `:18` is derived from it); `:9` imports `agent.bg_task_monitor.current_task_target`; the module is 121 lines.
- `tests/agent/commands/test_agent_cmd_session.py` collects 84 at HEAD.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- Two imports replace one line: `from agent.services.models import SessionTarget` (sorted between the `agent.services.exceptions` / `agent.services.session_title` group members and `agent.session`) and the constants-only `from agent.session import SESSION_TITLE_DISPLAY_MAX_CHARS`, keeping ruff's isort ordering stable (REQ-004).
- The constants stay on `agent.session` in this Plan: their ownership is the `sessrev010` Plan's boundary, and this file is the split's seam.

## Alternatives considered

- Pulling the constants from their future `sessrev010` owner now: rejected - Out-of-Scope; it would merge two Plans' diffs into one commit and break the batch's revert units.
- Keeping the combined `agent.session` import and re-exporting the type: rejected - REQ-001 forbids leaving a re-export chain.

## Implementation

### Target file
`scripts/agent/commands/session_title.py`

### Procedure

1. In commit 1 (Plan Phase 2): replace `:14` with the two imports described above; change no other line in the file.

### Method

- Two-line edit landed with the atomic type move; `SESSION_TITLE_TRUNCATE_AT` and all behavior stay byte-identical.

### Details

- After the commit the module's session-path imports are `agent.bg_task_monitor` (`:9`), `agent.services.models`, and the constants import (REQ-004).
- `current_task_target` usage is unaffected - the repointed `bg_task_monitor` returns the same class object via its new import.

## Compatibility considerations

- The `sessrev010` Plan edits the same import line region later for the constants move; this Plan's split is its declared precondition (Plan Dependencies).

## Security considerations

- Import-structure change only; title-generation and audit paths unchanged.

## Rollback considerations

- Commit 1 revert restores the combined `:14` import (Plan Release unit 1).

## Validation plan

- `rg -n "SessionTarget" scripts/agent/commands/session_title.py` resolves to the `agent.services.models` import and the type uses (AC-1).
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`: 84 pass (AC-3 locks at `:559`, `:598`, `:714`).
- `uv run ruff check scripts/agent`: green including import ordering.

## Completion criteria

- The constants import and the type import are separate lines with the type from `agent.services.models` (REQ-004; AC-1, AC-3).

## Out of Scope

- title-constant ownership (`sessrev010` Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split the import line into constants-on-session plus type-from-models | Pending | — | — | REQ-004; commit 1; Plan step 2 |
| 2 | Run the commands suite at baseline and the ruff import-order check | Pending | — | — | AC-1, AC-3 |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-181516_sessrev009_recheck-stale-lazy-imports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-051735
- **Related target files**: `scripts/agent/commands/session_title.py`
