## Goal

- Delete the two module-level helpers (scripts/agent/commands/mixin_base.py:19-27 and :30-38) so the command mixin base contains only `MixinBase` (:41-50), the module docstring, and the imports the class still needs - all byte-identical (REQ-002).

## Scope

**Release unit**: relocation with its import sweep

## Assumptions

- Verified at HEAD 146f02001 (50 lines): module docstring :1-7, imports :9-16 (`from __future__ import annotations`, `typing.TYPE_CHECKING`, `agent.commands.output_port` (:13), TYPE_CHECKING `agent.context` (:15-16)); the helpers occupy :19-39; `MixinBase` :41-50. After the deletion every remaining import is still used: `AgentContext` by `_ctx: AgentContext` (:49), `CliOutputPort`/`OutputPort` by the `_out` line (:50), TYPE_CHECKING by :15-16 - no import line is touched (REQ-002).
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the new module, the deletions, and all four import repoints are one atomic commit - the Issue's AI Implementation Instruction pins 'Update every import site and every test patch target in the same commit'); commit 2 is phase 3 (index regeneration plus the agent_04_01 sentence); phase 4 is the gate run.
- Verified at HEAD 146f02001 during revalidation: the agent_14 helper rows are :51-52 (not :50-51), the MixinBase class body is :41-50 (not :42-51), the repl_input_loop SchemaMissingError import is :27 (not :26), and replrev008's three procedures landed in commit 64c51e0b8 - the helper import sits at scripts/agent/repl_input_loop.py:17 with the startup call at :122, and the refresh_session_correlation docstring is the post-`_02` text at scripts/agent/commands/mixin_base.py:30-38; 21 plan citations were corrected.

## Design decisions

- Deletion-only change: the diff hunk is exactly the two function blocks plus their interstitial blank lines; `MixinBase`, its docstring (:42-46), the `_out: OutputPort = CliOutputPort()` override comment line (:50), and the module docstring stay byte-identical (AC-3).

## Alternatives considered

- Leave thin delegating wrappers in mixin_base (rejected - re-export shims are banned by tools/check_compat_shims.py and AC-2 forbids any second definition).

## Implementation

### Target file
`scripts/agent/commands/mixin_base.py`

### Procedure

1. In commit 1 (Plan phase 2): delete :19-39 (both defs and the blank-line padding) from scripts/agent/commands/mixin_base.py; run `ruff check scripts/agent` (import sorting of untouched lines must not churn).

### Method

- One deletion block; zero edits to surviving lines.

### Details

- The seven `cmd_*` modules that import `MixinBase` (scripts/agent/commands/cmd_mcp.py:26, scripts/agent/commands/cmd_session.py:26, scripts/agent/commands/cmd_config_stats.py:18, scripts/agent/commands/cmd_config_display.py:25, scripts/agent/commands/cmd_tooling.py:12, scripts/agent/commands/cmd_context.py:24, scripts/agent/commands/cmd_debug.py:13 - verified at HEAD) import only the class and keep working unchanged.

## Compatibility considerations

- The module's public surface shrinks by two functions; no caller of mixin_base imports them after the sibling repoints in the same commit (REQ-003, AC-1).

## Security considerations

- Code relocation only; no security surface.

## Rollback considerations

- Commit 1 reverts as one unit (with the new module and import sweep).

## Validation plan

- `rg -n "^def |^class " scripts/agent/commands/mixin_base.py`: only `class MixinBase` (AC-2/AC-3 validation-plan row).
- `git diff`: the only hunk is the deleted helper block; the `_out` line is byte-identical (AC-3).

## Completion criteria

- The command mixin base contains no session-lifecycle function - the annotation-only self-description is restored (REQ-002; AC-2, AC-3).

## Out of Scope

- the new module (sibling procedure 01) and the import sites (sibling procedures 03-06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the two helper blocks leaving MixinBase and imports byte-identical | Completed | — | 2026-12-17 | REQ-002; commit 1; Plan step 2 |
| 2 | Run ruff check with the sibling edits | Completed | — | 2026-12-17 | AC-3, AC-4 |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/done/20261214-111830_sessrev006_move-session-stat-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191808_sessrev006_move-session-stat-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-071505
- **Related target files**: `scripts/agent/commands/mixin_base.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD fda419eb4: no drift - the file is 50 lines and the deletion block :19-39 sits exactly as the procedure recorded (git log since 146f02001 empty).
- Executed in commit 7502e0c71: `git diff` shows the deleted helper block as the only hunk (AC-3 verified against the diff itself); the module docstring, the import block, `MixinBase` and its docstring, and the `_out: OutputPort = CliOutputPort()  # overridden by CommandRegistry.__init__` line are byte-identical; the file is 28 lines after the deletion with `class MixinBase` the only top-level statement (`rg -n "^def |^class "` - one match, AC-2).
- Gates in the commit: the seven `cmd_*` modules import `MixinBase` unchanged and `tests/agent/commands` passes at its re-captured baseline of 470 (drift vs the recorded 463 from later test commits since 146f02001; before/after identity holds); `ruff check scripts/agent` green. Full gates Pass at base fda419eb4045fbca9f3d587f46f0a8f60519e0e5 (tests/agent 5783, zero delta from the pre-batch baseline; lint-imports 10 kept / 0 broken with .importlinter absent from the diff; ruff/mypy/pre-commit/reference-drift green).
