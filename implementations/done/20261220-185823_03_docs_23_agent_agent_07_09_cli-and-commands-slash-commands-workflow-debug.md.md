## Goal

Rewrite the `/debug verbose` documentation row to state what the command reports today, using the names the command prints after the removal, and remove the `SHARED-003` cross-reference because no open record covers these diagnostics (REQ-003).

## Scope
**Release unit**: decision, rows, tests, and documentation row

Frozen row 3 of `plans/20261220-125947_cmdrev001_debug-placeholder-reason-rows.md`. One file is modified: this documentation page. The command change is sibling document seq 01 and its companion test; all land in one commit because this row states the post-change behavior.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source: the row and its cross-reference are on `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md:41` (a table row cannot be split across lines); `SHARED-003` at `docs/00_governance/governance_03_issue-and-uncertainty-management.md` is open on the `session` `vec0` enablement condition and the `INV-21` memory-model scope, not on these diagnostics, so the cross-reference removal is confirmed (UNK-02 answered by evidence).
- Overlap judgment (report-only, `check_plan_target_overlaps.py`): this file is also targeted by `plans/20261220-130728_cmdrev002_debug-mode-unused-flag.md`, which rewrites the `/debug` row at `:40`; this document touches only `:41`, so the two are compatible — sequencing, not conflict, in the recommended order.

## Design decisions

- The row names only what the command prints after the removal: candidates, selected, exclusions (the names the command prints, per REQ-003); the labels `source`, `section`, `scope`, `duplicate`, `fallback`, `budget` no longer describe printed output.
- The statement that no open item covers these diagnostics stays in the row, and no new uncertainty record is filed (UNK-02 resolution path).

## Alternatives considered

- N/A: the Plan already records the decision (removal) in its Design section; this row only states the resulting behavior.

## Implementation
### Target file
`docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`

### Procedure
Rewrite row `:41` to the post-change behavior: the form sets the debug loggers to the DEBUG log level and reports the aggregate Repository Context lines the command prints — candidates, selected, and exclusions — with the aggregate-only rule; no reason-row labels, no "(not yet implemented, SHARED-003)" clause, and a statement that no open record covers these diagnostics.

### Method
Keep the table-row shape (single line, Command/Form/Effect columns). Do not touch row `:40` or the aggregate-only paragraph at `:44` (already correct, and row `:40` belongs to the cmdrev002 plan).

### Details

- The aggregate-only sentence at `:44` stays as is; the rewritten row must not duplicate it (no implementation-detail duplication per the Plan's Documentation Impact).
- No historical note is added: the row states current behavior.

## Compatibility considerations

- N/A: no generated block quotes this row outside the file itself (Plan consumer scan); the removed labels are quoted nowhere else in `docs/`.

## Security considerations

- N/A: documentation row; the aggregate-only rule it states is unchanged.

## Rollback considerations

- N/A: revert the commit (single-commit release unit).

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Documentation quality | `uv run python tools/check_docs_quality.py` | Passes |
| Documentation structure | `uv run python tools/check_docs_structure.py docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md` | Passes |
| Content policy | `uv run python tools/check_docs_content_policy.py --strict` | No warnings |
| Domain consistency | `uv run python tools/check_docs_consistency.py --domain agent` | Passes with the rewritten row and no cross-reference |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes |

## Completion criteria

- The row names only what the command prints, contains no `SHARED-003` cross-reference, and states no open item covers these diagnostics (AC-3).
- Code, tests, and documentation name the same groups (AC-4, sibling documents).
- The commands-domain check is green after the rewrite (AC-6).

## Out of Scope

- The `/debug` no-subcommand row at `:40` (`plans/20261220-130728_cmdrev002_debug-mode-unused-flag.md`).
- `SHARED-003` itself: its cross-reference lives in this documentation page, not in the record; the record is not edited.
- Filing a new uncertainty record for a future implementation (owner decision, UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-213038 | 20261220-213038 | Files: docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md (row :41 rewritten to the aggregate counts the command prints; the SHARED-003 cross-reference removed). Release-unit member of the cmdrev001 unit. |
| 3 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261220-213038 | 20261220-213038 | N/A: documentation-only change; replaced by run_validation_gates.py (Pass) plus check_docs_consistency.py --domain agent (No issues found); release-unit full run with diff-cover Pass. |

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
- **Requirement ID**: `REQ-003` (documentation row states current behavior, cross-reference removed)
- **Source issue**: `issues/20261220-114226_cmdrev001_debug-placeholder-reason-rows.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-125947_cmdrev001_debug-placeholder-reason-rows.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-185823
- **Related target files**: `docs/23_agent/agent_07_09_cli-and-commands-slash-commands-workflow-debug.md`
