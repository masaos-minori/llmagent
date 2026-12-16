## Goal

- Replace the `TYPE_CHECKING`-plus-lazy `agent.session` pattern with one module-level `from agent.services.models import SessionTarget` and delete the false cycle comment (REQ-003).

## Scope

**Release unit**: atomic SessionTarget move with all repoints

## Assumptions

- Verified at HEAD 146f02001: the `if TYPE_CHECKING:` block (`:26-28`) imports `AgentContext` and `SessionTarget` from `agent.session` (`:27`); `current_task_target()` holds `from agent.session import SessionTarget  # lazy import: avoids an import cycle` (`:82`) and constructs at `:87`; `rg -n "agent.session"` shows exactly `:27` and `:82` as the module's only `agent.session` references.
- The `AgentContext` TYPE_CHECKING entry stays (type-only use); only the `SessionTarget` line is removed (REQ-003).
- `tests/agent/test_orchestrator_bg_failure_threshold.py` collects 21 at HEAD.
- Re-verified at execution HEAD c0c5ce828: `:26-28` TYPE_CHECKING block, `:27` SessionTarget line, `:82` lazy import with its comment, `:87` construction - all byte-identical; `rg agent.session` still reports exactly `:27` and `:82`.
- Commit order is the Plan's REQ-011 / AC-7: commit 1 (phase 2) is the production type move plus the two production repoints, commit 2 (phase 3) the promotion, commit 3 (phase 4) the comment rewrite, commit 4 (the phase-2 commit series) the four test import lines, commit 5 (phase 6) the generated-doc regeneration.
- Verified: after commit 1, `from agent.session import SessionTarget` still resolves at the test sites because the extended `scripts/agent/session.py:20` import binds the name in that module's namespace, so delaying the test repoints to commit 4 breaks nothing in between (this is what makes the REQ-011 order safe).

## Design decisions

- Module-level import from the new owner: the name is used at runtime at `:87`, so a `TYPE_CHECKING` duplicate would violate the Issue's consistency constraint the moment the runtime import exists (REQ-003).
- `current_task_target()` keeps its `SessionTarget | None` signature and construction unchanged; only the lazy import line and its comment are deleted.

## Alternatives considered

- Keeping the lazy import but repointing it to `agent.services.models`: rejected - AC-2 requires the file to stop matching the cycle-comment grep, and the laziness has no real reason (Plan Background bullet 1).
- Keeping a `TYPE_CHECKING` entry alongside the module-level runtime import: rejected - redundant duplicate that ruff/mypy tolerate but the Issue constraint forbids (REQ-003).

## Implementation

### Target file
`scripts/agent/bg_task_monitor.py`

### Procedure

1. In commit 1 (Plan Phase 2): add `from agent.services.models import SessionTarget` to the module-level import block (sorted position among the `agent.*` imports), delete the `SessionTarget` line from the `if TYPE_CHECKING:` block, and delete `:82` (the lazy import and its comment).

### Method

- Three-line edit in one file, landed in the same commit as the type move so no commit boundary has the module importing a deleted class (REQ-011 commit 1).

### Details

- After the commit the module retains no runtime or `TYPE_CHECKING` import of `agent.session` (REQ-003; the Plan's "no runtime import" acceptance bullet).
- `_TASK_IDENTITY` handling around `:87` is untouched.

## Compatibility considerations

- `agent.services.models` imports nothing from `agent.bg_task_monitor`, so the new edge cannot create a cycle (Plan Background: Tarjan scan found none); phase 5 of the Plan re-verifies on the changed tree.

## Security considerations

- Import-structure change only; task-identity refusal semantics are unchanged.

## Rollback considerations

- Commit 1 revert restores the TYPE_CHECKING/lazy pair; this file's half is independent of the promotion commits (Plan Release unit 1 vs unit 2).

## Validation plan

- `rg -n "agent\.session" scripts/agent/bg_task_monitor.py` reports no match (REQ-003).
- `rg -n "import cycle\|circular dependency" scripts/agent/bg_task_monitor.py` reports no match (AC-2).
- `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py -q`: 21 pass (AC-1).
- `uv run python -c "import agent.bg_task_monitor"`: exit 0 (AC-5).

## Completion criteria

- One module-level import from the new owner, no `agent.session` reference, no cycle comment (REQ-003; AC-1, AC-2, AC-5).

## Out of Scope

- the `AgentContext` TYPE_CHECKING entry and the module's other behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the module-level import, delete the TYPE_CHECKING line and the lazy import | Completed | — | 2026-12-16 | REQ-003; commit f66805cdc; Plan step 2 |
| 2 | Run the bg-failure suite, the import check, and the AC-2 grep | Completed | — | 2026-12-16 | AC-1, AC-2, AC-5; cycle scan 0 via tools/check_import_cycles.py |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-181516_sessrev009_recheck-stale-lazy-imports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-051735
- **Related target files**: `scripts/agent/bg_task_monitor.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD c0c5ce828: all anchors byte-identical: TYPE_CHECKING block `:25-28` (AgentContext `:26`, SessionTarget `:27`), lazy line `:82` with the `# lazy import: avoids an import cycle` comment, and module-level runtime imports limited to stdlib plus `shared.logger`.
- Executed in commit f66805cdc: `from agent.services.models import SessionTarget` added at `:20` as a first-party block after `shared.logger` (ruff-isort placement verified); the TYPE_CHECKING `:27` line and the lazy import plus its comment deleted; `current_task_target()` otherwise byte-identical; AgentContext stays TYPE_CHECKING-only (REQ-003).
- Gates: AC-2 grep - no `import cycle`/`circular dependency` match in the file; AC-1 - `rg "agent\.session" agent/bg_task_monitor.py` no match; bg_failure suite 21 and import-smoke 17 passed at baseline; Phase 5 `tools/check_import_cycles.py` (added at bcaa1f0b5) reports 0 multi-node cycles and lint-imports 10 kept, so the cycle claim's removal is graph-confirmed.
