## Goal

- Create the new state-layer module `scripts/agent/session_lifecycle.py` containing `reset_session_stats()` and `refresh_session_correlation()` moved byte-identically from scripts/agent/commands/mixin_base.py:19-27 and :30-38, with a module docstring naming the responsibility and the corrected `reset_session_stats()` caller list (REQ-001).

## Scope

**Release unit**: relocation with its import sweep

## Assumptions

- Verified at HEAD 146f02001 (mixin_base.py, 50 lines): `reset_session_stats` is :19-27 (its stale docstring line is `:22` 'Used by _cmd_clear, _load_session, and session_restore service.'), `refresh_session_correlation` is :30-38 (startup carve-out text at :33-35, guard at :37-38), `MixinBase` is :41-50. Direct call sites of `reset_session_stats`: scripts/agent/services/conversation_service.py:48 (clear_conversation) and scripts/agent/services/session_transition.py:187, :195; scripts/agent/repl_input_loop.py imports only `refresh_session_correlation` (`:17`). The corrected caller list text is pinned by REQ-001 ('conversation_service.clear_conversation, SessionTransitionService._commit / _commit_clear, and the startup path in repl_input_loop' - the startup reach is through those service flows); record the census in the completion report.
- New module is about 40 lines: `from __future__ import annotations`, `typing.TYPE_CHECKING`-only `from agent.context import AgentContext` under `if TYPE_CHECKING:` (mirroring mixin_base's current pattern, mixin_base.py:11-16), no runtime imports (REQ-001). `agent.session_lifecycle` is cycle-free: `agent.context` does not import it and nothing under it imports anything back (verified at HEAD).
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the new module, the deletions, and all four import repoints are one atomic commit - the Issue's AI Implementation Instruction pins 'Update every import site and every test patch target in the same commit'); commit 2 is phase 3 (index regeneration plus the agent_04_01 sentence); phase 4 is the gate run.
- Verified at HEAD 146f02001 during revalidation: the agent_14 helper rows are :51-52 (not :50-51), the MixinBase class body is :41-50 (not :42-51), the repl_input_loop SchemaMissingError import is :27 (not :26), and replrev008's three procedures landed in commit 64c51e0b8 - the helper import sits at scripts/agent/repl_input_loop.py:17 with the startup call at :122, and the refresh_session_correlation docstring is the post-`_02` text at scripts/agent/commands/mixin_base.py:30-38; 21 plan citations were corrected.

## Design decisions

- Destination is a dedicated state-layer module, not `agent.context` and not `agent/services/` (Plan Design decision 1): `agent/context.py` is 485 lines at the skills/DESIGN.md File Split Rule trigger, and the neutral spot keeps both `commands` and `services` importing downward (REQ-001, Issue Unresolved Question 2 resolved by the owner-confirmed batch recommendation).
- Byte-identical relocation (Plan Design decision 2): bodies, signatures, guard conditions, and the `refresh_session_correlation` docstring (kept verbatim, REQ-001) are copied as-is; the only text edit is the stale caller list in `reset_session_stats`'s docstring.

## Alternatives considered

- Append to `agent.context` (rejected in Plan Design decision 1 - split-rule trigger).
- Put the helpers under `agent/services/` (rejected - the startup caller plus future command use would import service behavior for a pure state mutation).
- Keep in `mixin_base` with a re-export (rejected - tools/check_compat_shims.py bans re-export shims and the Issue's point is removing the services->commands edge).

## Implementation

### Target file
`scripts/agent/session_lifecycle.py` (new)

### Procedure

1. In commit 1 (Plan phase 2): write scripts/agent/session_lifecycle.py with the module docstring ('Session-lifecycle state operations on AgentContext' - names its responsibility), the TYPE_CHECKING-only AgentContext import, and the two functions copied byte-identically from mixin_base.py:19-27 and :30-38, except the `reset_session_stats` docstring caller list rewritten to the REQ-001 text (Issue Required Changes bullet 5).
2. Run `uv run ruff check scripts/agent` and `uv run mypy scripts/agent` with the sibling edits landed in the same commit; run the four target suites (procedure 03-06 siblings).

### Method

- One new file (~40 lines); zero behavior change; no signature or guard edits.

### Details

- The helper bodies keep the pinned no-op conditions byte-identical (Issue Constraint bullet 4): `ctx.services_required.tools is not None and ctx.session.session_id is not None` (mixin_base.py:37-38) and the four `ctx.stats.*` assignments (mixin_base.py:24-27).
- The `refresh_session_correlation` docstring moves with the text as replrev008 `_02` left it - 'MUST be called by every flow...' (:33-35) and the no-op sentence (:35) verbatim (REQ-001, Constraint bullet 2).

## Compatibility considerations

- No new runtime import edge: the module imports nothing at runtime (TYPE_CHECKING only) and is imported by name from commands and services layers alike (REQ-007, AC-4 lint-imports unchanged by construction).

## Security considerations

- Pure code relocation; no new I/O, logging, or secret handling.

## Rollback considerations

- Commit 1 reverts as one unit (with the sibling import-sweep changes).

## Validation plan

- `rg -n "def reset_session_stats|def refresh_session_correlation" scripts/`: exactly one match each, both in scripts/agent/session_lifecycle.py (AC-2).
- `uv run mypy scripts/agent` and `uv run ruff check scripts/agent` green (AC-4).

## Completion criteria

- Session-lifecycle state operations live in the state layer as a byte-identical relocation with an accurate caller list (REQ-001; AC-2).

## Out of Scope

- the deletion from mixin_base.py (sibling procedure 02), the four import repoints (sibling procedures 03-06), and the docs (sibling procedures 07-08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the new module with byte-identical bodies and the corrected caller list | Completed | — | 2026-12-17 | REQ-001; commit 1; Plan step 2 |
| 2 | Run ruff/mypy and the four target suites with the sibling edits landed | Completed | — | 2026-12-17 | REQ-007; AC-2, AC-4 |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/done/20261214-111830_sessrev006_move-session-stat-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191808_sessrev006_move-session-stat-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-071505
- **Related target files**: `scripts/agent/session_lifecycle.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD fda419eb4: mixin_base.py is unchanged since 146f02001 (50 lines) and every quoted anchor held exactly - docstring :1-7, imports :9-16, `reset_session_stats` :19-27 (stale caller line :22), `refresh_session_correlation` :30-38, `MixinBase` :41-50; the census re-run (`rg reset_session_stats|refresh_session_correlation scripts/ tests/`) matched the Plan's site inventory with no survivor.
- Executed in commit 7502e0c71: the 35-line module was created with `from __future__ import annotations`, the TYPE_CHECKING-only `from agent.context import AgentContext`, and both bodies and guard conditions copied byte-identically; `reset_session_stats`'s caller list now names `conversation_service.clear_conversation`, `SessionTransitionService._commit / _commit_clear`, and the startup path in `repl_input_loop` (REQ-001); the `refresh_session_correlation` docstring moved verbatim as replrev008 `_02` left it. Drift 1 (gate-driven): the module docstring is `scripts/agent/session_lifecycle.py` + blank + description with exactly one em-dash - the `check_docstrings.py` gate (em-dash separator, path prefix) is the format the new-module path must satisfy, and the procedure's responsibility phrase is carried inside that description.
- Gates in the commit: `rg -n "def reset_session_stats|def refresh_session_correlation" scripts/` reports exactly one match each, both in this file (AC-2); `ruff check scripts/agent` and `mypy scripts/agent` green. Full gates Pass at base fda419eb4045fbca9f3d587f46f0a8f60519e0e5 (tests/agent 5783, zero delta from the pre-batch baseline; lint-imports 10 kept / 0 broken with .importlinter absent from the diff; ruff/mypy/pre-commit/reference-drift green).
