## Goal

Execute the recorded decision (removal, the recommended branch) for the four literal reason rows in `/debug verbose`: remove them so the command prints only the groups it can measure, and rewrite the block comment to the aggregate-only rule that remains (REQ-002, REQ-005).

## Scope
**Release unit**: decision, rows, tests, and documentation row

Frozen row 1 of `plans/20261220-125947_cmdrev001_debug-placeholder-reason-rows.md`. One file is modified: this command module. The test row of the same Plan is this document's companion; the documentation row is sibling document seq 03. All three land in one commit per the Plan's release unit.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source: the loop is at `scripts/agent/commands/cmd_debug.py:56-62` (the four literal entries at `:57-60`), the comment at `:48-55`, the measured lines at `:41-47`; module size 3608 B, outside the `ADR-019` 2 KB candidate rule before and after the shrink. Citations corrected in the Plan this cycle.
- The consumer scan re-confirmed no consumer of the removed string outside this module and its own test assertions; the only other `not tracked` hits are unrelated prose comments in two test files, and no `docs/` page, tool, or manifest row quotes it.
- Overlap judgment (report-only, `check_plan_target_overlaps.py`): this file is also targeted by `plans/20261220-130728_cmdrev002_debug-mode-unused-flag.md`; that Plan modifies the `:69` toggle-branch comment, a different region reached after the verbose branch returns, so this is sequencing, not conflict — this document executes first in the recommended order.

## Design decisions

- The four rows are removed rather than implemented: no aggregate source exists for the four groups, and the Issue forbids introducing a new counter source in this work, so the implementation branch cannot be executed here (Plan Design decision, REQ-001, UNK-01 recommended option).
- The measured lines `:41-47` keep their current form; removal is confined to the loop and the comment, so the read-only accessor path the aggregate-only rule depends on (REQ-005) is unchanged and no import edge is added or removed.

## Alternatives considered

- Implementing the four groups with aggregate sources: closed by the Plan (out of scope, owner decision per UNK-01).
- Leaving the three descriptions as-is: rejected, it preserves the three-way disagreement the Plan exists to remove.

## Implementation
### Target file
`scripts/agent/commands/cmd_debug.py`

### Procedure
Remove the reason-row loop at `:56-62` from the verbose branch, and rewrite the comment at `:48-55` so it states only the aggregate-only rule that remains: the block reads aggregate counters through the read-only accessor and prints no row for a group it cannot measure.

### Method
Delete the `for label, value in (...)` block including its literal entries; nothing else in the verbose branch changes. The rewritten comment must name the groups the command prints (`candidates`, `selected`, `exclusions`) and must not read as a promise to implement the removed groups later (Plan Risks mitigation: no future-tense wording).

### Details

- The `snapshot is not None` guard at `:41` and the three measured writes `:42-47` stay untouched; before the first turn the verbose branch prints only the log-level message, which the companion test's before-first-turn case already asserts in that direction.
- The comment's statement that no unmeasured zero is printed stays in force through the companion test's content/path/hash assertion (REQ-005), not through any new code.

### Companion test files
- `tests/agent/commands/test_cmd_debug.py`
  - Procedure: in `TestDebugVerboseReasonGroups` (`:174-252`), replace the four literal `"not tracked"` pins (`:203-206`, `:212-215`, `:249-252`) with an assertion that no reason row prints; in the codes-and-counts case drop its per-label regex loop (`:234-236`) and keep the joined content/path/hash assertions (`:239-242`) as the no-leak check; keep the `"none"` empty-form case (`:217-228`), align the before-first-turn case (`:244-252`) to assert only the log-level message prints, adapt the class docstring (`:175`) to the no-reason-row behavior, rename the cases whose names state the removed behavior, and drop the now-unused `re` import; the reason-value helper (`:168-171`) has no remaining caller after these rewrites and is removed with the pins.
  - Validation: `uv run pytest tests/agent/commands/test_cmd_debug.py` green; code, tests, and documentation name the same groups (REQ-004).

## Compatibility considerations

- The output change is observable, but the consumer scan found no consumer of the removed string; the locked contract moves with the behavior in the same commit (Plan Risks mitigation).
- No `docs/` page quotes the removed labels; the documentation row is sibling document seq 03, which names only what the command prints after the removal (REQ-003).

## Security considerations

- The aggregate-only rule stays enforced: the block never reads configuration, the database, or content, and the companion test passes content, a path, and a hash through a snapshot and asserts none appears in the output (REQ-005, AC-5).

## Rollback considerations

- N/A: revert the commit (single-commit release unit).

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Targeted tests | `uv run pytest tests/agent/commands/test_cmd_debug.py` | Green; no reason row prints, measured lines unchanged in form |
| Static checks | `uv run ruff format --check scripts/agent/commands/cmd_debug.py`, `uv run ruff check scripts/agent/commands/cmd_debug.py` | No new findings |
| Type check | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | Clean |
| Architecture | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken (no edge change) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes |

## Completion criteria

- `/debug verbose` prints no reason row at all (AC-2); the measured lines are unchanged in form.
- The comment states only the aggregate-only rule, with no future-tense wording.
- The companion test asserts the no-reason-row behavior, keeps the `"none"` empty form, and the content/path/hash assertion passes with a snapshot carrying content, a path, and a hash (AC-4, AC-5).
- No aggregate source was introduced by this document (AC-1).

## Out of Scope

- Introducing any new counter source (forbidden for this work; the implementation branch closes unless the owner overrides).
- The `debug_mode` flag and what it controls (tracked by `plans/20261220-130728_cmdrev002_debug-mode-unused-flag.md`).
- The documentation row, handled by sibling document seq 03; `SHARED-003` is not edited.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-210053 | 20261220-212418 | Decision recorded in the Plan's Design section (`REQ-001`) before this step executes Files: scripts/agent/commands/cmd_debug.py, tests/agent/commands/test_cmd_debug.py Removed the four literal reason rows and rewrote the aggregate-only comment; companion test rewritten (helper and unused re import dropped, two cases renamed to the no-row behavior). Final shape: the verbose block keeps one aggregate-only comment (the pre-existing REQ-004 comment and the rewritten REQ-010 sentence merged) to avoid duplicating the same rule in one block. |
| 2 | Add or update tests per Validation plan | Completed | 20261220-212418 | 20261220-212418 | Companion `tests/agent/commands/test_cmd_debug.py` test_cmd_debug.py: 16 passed; select_cycle_tests.py escalated to the filtered full suite (20207 passed, 1 skipped). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-212418 | 20261220-213015 | ruff, mypy (713 files), lint-imports 10 kept 0 broken, run_validation_gates fast Pass after the procedure citation fix; end-of-unit full run with diff-cover pending. End-of-unit full run: pytest Pass, diff-cover Pass (fail-under 90). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261220-213015 | 20261220-213015 | N/A: the documentation row is sibling document seq 03 N/A for this member: the documentation row is sibling document seq 03 of the same release unit. |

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
- **Requirement ID**: `REQ-002` (remove the literal rows and keep only the aggregate-only rule), `REQ-005` (aggregate-only rule enforced)
- **Source issue**: `issues/20261220-114226_cmdrev001_debug-placeholder-reason-rows.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-125947_cmdrev001_debug-placeholder-reason-rows.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-185823
- **Related target files**: `scripts/agent/commands/cmd_debug.py`, `tests/agent/commands/test_cmd_debug.py`
