## Goal

- Promote `ConversationState` from the lazy import at `:171` to a module-level import - the cycle justification is false and the laziness saves nothing (REQ-005).

## Scope

**Release unit**: lazy-import truth

## Assumptions

- Verified at HEAD 146f02001: module-level imports are `agent.history` (`:14`), `agent.services.exceptions` (`:15`), `agent.services.models` (`:16`); the `if TYPE_CHECKING:` block (`:18-21`) keeps `shared.types.LLMMessage` and `agent.context.AgentContext`; `_validated_history()` holds `from agent.context import ConversationState  # lazy import: avoids an import cycle` (`:171`) and constructs `ConversationState()` at `:174`.
- `agent.context` is already a module-level import of `scripts/agent/startup.py:17` and seven more modules, and `agent.context` never imports back into `agent.services.*` (Plan Background: promotion is cost-free and cycle-free).
- `tests/agent/test_session_restore.py` collects 31 at HEAD; `tests/agent/workflow` 244.
- Re-verified at execution HEAD c0c5ce828: `:14-16`, `:18-21` TYPE_CHECKING block, `:171` lazy line byte-identical. One drift: `scratch = ConversationState()` is at `:173`, not `:174`.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- Add `from agent.context import ConversationState` as a runtime import in the `agent.*` group before `agent.history` (sorted); delete `:171` and leave `:174` unchanged (REQ-005).
- `AgentContext` and `LLMMessage` stay TYPE_CHECKING-only: they are annotation-only uses, and moving them is not this Plan's concern (REQ-005: no other import in the module changes).

## Alternatives considered

- Keeping the lazy import and only fixing the comment: rejected - the comment's claimed reason (a cycle) does not exist and the laziness saves no startup weight (`agent.context` is on every startup path), unlike the `StateStore` case (REQ-005 vs REQ-006).
- Also promoting `AgentContext`: rejected - annotation-only, TYPE_CHECKING is correct, and REQ-005 pins the change to `ConversationState`.

## Implementation

### Target file
`scripts/agent/services/session_restore.py`

### Procedure

1. In commit 2 (Plan Phase 3), alone in the commit: add the module-level import and delete `:171`.

### Method

- Single-file commit; each revert removes exactly one concern (REQ-011 commit 2).

### Details

- `_validated_history()` body is otherwise byte-identical (`scratch = ConversationState()` at `:174`, the replace/return flow unchanged).

## Compatibility considerations

- The Plan's rollback rule: if the phase-5 cycle scan (with this commit landed) finds a cycle, revert this commit and report the cycle path - do not add a new lazy import silently.

## Security considerations

- Import-structure change only; untrusted-restore validation behavior unchanged.

## Rollback considerations

- Commit 2 reverts alone (Plan Release unit 2), restoring the lazy line and its comment.

## Validation plan

- `rg -n "import cycle\|circular dependency" scripts/agent/services/session_restore.py` reports no match (AC-2).
- `uv run pytest tests/agent/test_session_restore.py -q`: 31 pass (AC-2).
- `uv run pytest tests/agent/workflow -q`: 244 pass (Plan Validation row).
- `uv run python -c "import agent.services.session_restore"`: exit 0 (AC-5).

## Completion criteria

- `ConversationState` is imported at module level, the lazy line is gone, and no other import moved (REQ-005; AC-2, AC-5, AC-7).

## Out of Scope

- `AgentContext` / `LLMMessage` TYPE_CHECKING entries and the module's validation logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the module-level ConversationState import and delete the lazy line | Completed | — | 2026-12-16 | REQ-005; commit acd3d0cb0; Plan step 3 |
| 2 | Run the restore suite, the workflow suites, and the AC-2 grep | Completed | — | 2026-12-16 | AC-2, AC-5; cycle-scan rollback rule not triggered |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-181516_sessrev009_recheck-stale-lazy-imports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-051735
- **Related target files**: `scripts/agent/services/session_restore.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD c0c5ce828: drift recorded (annotation bullet): the `scratch = ConversationState()` construction measures `:173`, not the cited `:174`; the lazy line `:171` and its comment matched byte-identical.
- Executed in commit acd3d0cb0: `from agent.context import ConversationState` added at module level `:14`, sorted before the `agent.history` import; the lazy line and comment deleted; the construction and the rest of `_validated_history` byte-identical; AgentContext and LLMMessage stay TYPE_CHECKING-only (REQ-005).
- Gates: AC-2 - `rg "import cycle|circular dependency"` 0 matches; restore suite 31 and workflow suites 244 passed at baseline; the Compatibility cycle-scan rollback rule was not triggered - Phase 5 `tools/check_import_cycles.py` reports 0 multi-node cycles (the only SCC is the pre-existing `agent.workflow` package-internal one, reported as an `info:` line), so commit acd3d0cb0 was not reverted.
