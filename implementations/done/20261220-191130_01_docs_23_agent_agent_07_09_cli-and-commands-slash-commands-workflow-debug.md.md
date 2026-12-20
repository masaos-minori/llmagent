## Goal

Rewrite the `/debug` no-subcommand documentation row so it states what the flag actually does today: the form toggles the flag and reports ON or OFF, the flag is display-only state that no pipeline step reads, and `/stats` displays it (REQ-002).

## Scope
**Release unit**: decision and the two wording rows

Frozen row 1 of `plans/20261220-130728_cmdrev002_debug-mode-unused-flag.md`. One file is modified: this documentation page. The code comment row is sibling document seq 02; both land in one commit because they state the same post-change purpose, and the decision record (Phase 1) is the Plan's Design section carried by that commit.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source: the row is at `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:40` and carries the control claim; the Responsibility Boundary row at `:54` names only the flag and log verbosity, so it stays accurate and is not edited. The `/stats` row is in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:108` and is already display-only in form, so it needs no change.
- Citation corrections recorded in the Plan this cycle: the pin ranges in `tests/agent/commands/test_cmd_debug.py` are `:61-66`, `:86-90`, `:92-97` (the Plan had `:86-89` and `:92-95`; the Issue's assertion lines `:66,90,97` were correct), and the `ADR-019` candidate row for `scripts/agent/commands/models.py` is `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:231`.
- Overlap judgment (report-only, `check_plan_target_overlaps.py`): this file is also targeted by `plans/20261220-125947_cmdrev001_debug-placeholder-reason-rows.md`, whose procedure document rewrites the `/debug verbose` row at `:41` and removes the `SHARED-003` cross-reference there. This document touches only `:40`, so the two are compatible — sequencing, not conflict; cmdrev001 executes first in the recommended order.
- The decision is already recorded by the Plan (keep-as-display-only, `REQ-001`, `UNK-01` recommended branch); this document executes only the wording row.

## Design decisions

- The row states behavior at behavior level with no implementation-detail duplication and no historical note: it names the toggle, the ON/OFF report, that no pipeline step reads the flag, and that `/stats` displays it.
- The control claim is removed rather than qualified, because no code path reads the flag as a control input (consumer scan: 6 production candidates, all the writer, the two display reads, and the two declarations).

## Alternatives considered

- Making the flag functional or removing it: both remain open for the owner (`UNK-01`) and require a separate Plan; only the keep branch is executed here.

## Implementation
### Target file
`docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`

### Procedure

Rewrite row `:40` to the display-only fact: the form toggles the flag and reports ON or OFF, the flag is display-only state that no pipeline step reads, and `/stats` displays it.

### Method

Keep the table-row shape (single line, Command/Form/Effect columns). Do not touch rows `:41` and `:42` (`:41` belongs to cmdrev001's document) or the Responsibility Boundary row at `:54`.

### Details

- No cross-reference is added: `SHARED-003` is an open record but its scope is the `session` `vec0` enablement condition and the `INV-21` memory-model scope, not these diagnostics, so it must not appear in this row.

## Compatibility considerations

- No consumer of the removed string outside the documentation file itself; the row states behavior, so no code change accompanies it.

## Security considerations

- N/A: documentation row.

## Rollback considerations

- N/A: revert the commit (single-commit release unit).

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Documentation quality | `uv run python tools/check_docs_quality.py` | Passes |
| Documentation structure | `uv run python tools/check_docs_structure.py docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Passes |
| Content policy | `uv run python tools/check_docs_content_policy.py --strict` | No warnings |
| Domain consistency | `uv run python tools/check_docs_consistency.py --domain agent` | Passes with the rewritten row (commands-domain check, REQ-006) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes |

## Completion criteria

- The row states display-only behavior with no control claim (AC-2).
- The row and the sibling comment state the same purpose in the same commit (AC-5).
- The commands-domain consistency check and the documentation gates are green (AC-6).

## Out of Scope

- Rows `:41` and `:42`; `:41` is handled by `plans/20261220-125947_cmdrev001_debug-placeholder-reason-rows.md`.
- The `/stats` row in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`, which already matches the decision.
- Making the flag functional or removing it (`UNK-01`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-213353 | 20261220-213949 | Decision recorded in the Plan's Design section (`REQ-001`) before this step executes Files: docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md Row :40 rewritten to the display-only fact; row :41 and the Responsibility Boundary row :54 untouched. |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261220-213949 | 20261220-213949 | N/A: documentation-only change; replaced by run_validation_gates.py (Pass) plus check_docs_consistency.py --domain agent (No issues found). |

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
- **Requirement ID**: `REQ-002` (the row states display-only behavior)
- **Source issue**: `issues/done/20261220-114227_cmdrev002_debug-mode-unused-flag.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-130728_cmdrev002_debug-mode-unused-flag.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-191130
- **Related target files**: `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`
