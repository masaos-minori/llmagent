## Goal

- Rewrite the `:51-52` comment block to the verified weight reason while keeping the `StateStore` lazy import at `:217` and the genuine `:280` comment untouched (REQ-006).

## Scope

**Release unit**: lazy-import truth

## Assumptions

- Verified at HEAD 146f02001: `:51-52` reads "Lazy imports inside methods to avoid circular dependency at module level. / StateStore is only needed when workflow tracking is active."; the lazy `from agent.workflow.state_store import StateStore` is at `:217` inside `_workflow_counts()`; the true comment `)  # lazy: keeps startup free of memory` is at `:280`; a TYPE_CHECKING-adjacent `from agent.workflow.state_store import StateStore` annotation import also exists at `:40`.
- The weight evidence: `scripts/agent/workflow/__init__.py:14-29` re-exports `StateStore`, workflow_engine, and workflow_loader, and `scripts/agent/workflow/workflow_engine.py:21` pulls `agent.tool_preparation` (read-only reference rows).
- `tests/agent/test_session_persister.py:78`, `:230`, `:257` patch the string target `agent.workflow.state_store.StateStore`; keep-lazy exists so that file is never edited.
- `tests/agent/test_session_persister.py` collects 38 at HEAD.
- Re-verified at execution HEAD c0c5ce828: `:51-52` comment text, `:217` lazy import, `:280` genuine comment, `:40` annotation import - all byte-identical.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- Replacement comment names the real reason: importing `agent.workflow.state_store` at module level initializes the whole `agent.workflow` package through its `__init__` re-exports, and `StateStore` is only needed when a workflow read group runs (REQ-006).
- No sentence may claim a circular dependency (REQ-006; AC-2 grep).

## Alternatives considered

- Promoting `StateStore` to module level: rejected - startup-neutral (agent.workflow is already loaded via `scripts/agent/orchestrator.py:41`) but forces the three patch-target moves in `tests/agent/test_session_persister.py` for no gain (Plan Background bullet 4).
- Deleting the comment entirely: rejected - a lazy import with a real reason should carry its reason (Plan Reason for Change: truthfulness).

## Implementation

### Target file
`scripts/agent/session_persister.py`

### Procedure

1. In commit 3 (Plan Phase 4), alone in the commit: replace the two comment lines at `:51-52` with the weight-reason wording; change nothing else in the file.

### Method

- Comment-only diff; `git diff` for this file shows the comment hunk and nothing else (AC-2, AC-7 commit 3).

### Details

- Suggested wording (adapt length to the file's 88-column style): "StateStore stays a lazy import: importing agent.workflow.state_store at module level initializes the agent.workflow package through its __init__ re-exports (workflow_engine pulls agent.tool_preparation), and StateStore is only needed when a workflow read group runs."
- The `:40` annotation import and the `:280` genuine comment are untouched (Out-of-Scope).

## Compatibility considerations

- The test file's three string patch targets stay valid and unedited - this is the Plan's byte-identical-file requirement (REQ-006).

## Security considerations

- Comment-only change; workflow-count read-group behavior unchanged.

## Rollback considerations

- Commit 3 reverts alone (Plan Release unit 2), restoring the old two-line comment.

## Validation plan

- `rg -n "import cycle\|circular dependency" scripts/agent/session_persister.py` reports no match (AC-2).
- `git diff -- scripts/agent/session_persister.py` shows only the comment hunk (AC-2).
- `uv run pytest tests/agent/test_session_persister.py -q`: 38 pass (AC-2).

## Completion criteria

- The comment states the package-weight reason, no cycle claim remains in the three Plan files, and the lazy import and test file are untouched (REQ-006; AC-2).

## Out of Scope

- the `:280` genuine lazy comment, the `scripts/agent/signal_handler.py:54` twin comment, and any `StateStore` promotion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the :51-52 comment block with the weight reason | Completed | — | 2026-12-16 | REQ-006; commit fc4ae69d6; Plan step 4 |
| 2 | Run the persister suite, the AC-2 grep, and confirm the comment-only diff | Completed | — | 2026-12-16 | AC-2; test_session_persister.py unedited, 38 passed |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-181516_sessrev009_recheck-stale-lazy-imports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-051735
- **Related target files**: `scripts/agent/session_persister.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD c0c5ce828: the `:51-52` comment block matched byte-identical, as did the lazy `StateStore` import in `_workflow_counts()` and the genuine `:280` comment kept by the procedure.
- Executed in commit fc4ae69d6 (REQ-006): the two stale lines replaced with a four-line weight reason - a module-level import initializes `agent.workflow` through its `__init__` re-exports (`workflow_engine` pulls `agent.tool_preparation`) while `StateStore` is only needed when a workflow read group runs. Comment-only diff (`git diff --stat`: 1 file, +4/-2); the lazy import statement and the `:280` comment untouched.
- Gates: AC-2 - the file names no `import cycle`/`circular dependency` phrase; persister suite 38 passed; `tests/agent/test_session_persister.py` absent from the full plan diff, confirming it stayed unedited.
