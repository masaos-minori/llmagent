## Goal
- Report the safe selection, exclusion, scope, duplicate, fallback and budget reasons in `/debug verbose`, so the reasons required by the requirement are visible to the operator without any content (`REQ-009` reason display, `REQ-010` aggregate-only / `AC-3`, `AC-4`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/commands/cmd_debug.py` only.

## Assumptions
- The verbose branch already prints aggregate counters through the read-only accessor, and the selection and exclusion reason codes are already printed from `RepositoryContextSnapshot.exclusion_reasons` (`scripts/agent/commands/cmd_debug.py:45-52`); the row adds the scope, duplicate, fallback and budget reasons.
- Whether `/debug verbose` reads the reasons from the diagnostic store or from the in-memory view is not decided (UNK-04, Blocking? False). This row keeps the read through the existing in-memory accessor, `ctx.repository_context` (`scripts/agent/context.py:463`), because the verbose branch already uses it and the store path would require a fetch on a command path. Needs confirmation before implementing: if the maintainer decides the store is the source, the row changes to `DiagnosticStore.fetch()` and the plan must record the decision.
  - Confirmed (20261204, before implementing): the in-memory accessor stays the source, and a group with no aggregate source at HEAD prints `not tracked` instead of an invented value. The store path would additionally need a production caller for `save_budget_reason()`, which does not exist, so a fetch would read an empty store.
- Reason codes are the constants defined by the budget model (row 7); this row prints them, it does not define them.

## Design decisions
- Extend the verbose branch with one line per reason group (selection, exclusion, scope, duplicate, fallback, budget), each printing a code and a count, keeping the existing format of `label: value`.
- Print `none` for an empty group, as the existing exclusion line does, so a section that has not run yet still prints a stable line rather than raising.

## Alternatives considered
- Printing a content excerpt for each reason to make the output more useful: rejected by `REQ-010` and by the aggregate-only rule already recorded in the method comment at `scripts/agent/commands/cmd_debug.py:42-44`.

## Implementation
### Target file
`scripts/agent/commands/cmd_debug.py`

### Procedure
1. Add the reason lines in `_cmd_debug()` (`scripts/agent/commands/cmd_debug.py:35`) after the existing selection and exclusion lines, reading the codes and counts from the snapshot and from the budget model's aggregate result (row 7).
2. Do not read configuration or the database directly, and do not add a fetch on this path while UNK-04 is open.
3. Keep the log-level behavior unchanged: the row adds output, not a new logging level.

### Method
- Add print statements over aggregate fields; no new import beyond the model already reachable through the context.

### Details
- The line width and label alignment follow the existing verbose block, so the output stays one string per label.

## Compatibility considerations
- `tests/agent/commands/test_cmd_debug.py` is this row's validation file per the plan row; the existing toggle and log-level tests pass unchanged.
- `tests/agent/commands/test_command_modules_import.py` imports every module under `scripts/agent/commands/` as an import-time guard, so the import block must stay import-time safe; the plan's pinned-count record states that `tests/agent/commands/test_command_registry_consistency.py` pins mixin-class counts, not command counts, and no command is added here, so it is `not affected`.

## Security considerations
- Codes and counts only (REQ-010); no repository text, Episodic content or ID, secret value, personal data or raw tool result may reach the printed output.

## Rollback considerations
- N/A: revert the commit; the row is the verbose output block additions.

## Validation plan
- `uv run pytest tests/agent/commands/test_cmd_debug.py` — the six reason groups print as codes and counts, and no prohibited content appears (plan Tests, `REQ-009`, `REQ-010` / `AC-3`, `AC-4`).
- `uv run pytest tests/agent/commands/test_command_modules_import.py` — the module stays import-time safe with no new import.
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- `/debug verbose` reports the selection, exclusion, scope, duplicate, fallback and budget reasons as aggregate values.
- The output stays content-free and the existing log-level behavior is unchanged.

## Out of Scope
- The reason codes themselves (row 7), the store write path (row 19), the store-versus-view decision (UNK-04), the display in `/context` (row 21), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the six reason groups as aggregate lines in `_cmd_debug()` | Completed | — | 20261204-174000 | Selection and exclusion already printed, so the row adds four group lines after them: scope, duplicate, fallback, budget, in the order the requirement names the six groups. Only the groups with an aggregate source at HEAD print a value: selection (`snapshot.candidate_count`/`selected_count`), exclusion (`snapshot.exclusion_reasons`), fallback (`mem.retriever.last_retrieval_mode` and `fts_fallback_count`, in-memory counters, so no configuration or database read). Scope, duplicate and budget print `not tracked`: no scope aggregate exists in `RepositoryContextSnapshot` or the Memory models, the dedup path has no counter (`stat_embed_skip` counts embed skips only), and `evaluate_budget()` caches no result on the context while `save_budget_reason()` has no production caller, so the store holds no budget record to read. Printing a number for those groups would be invented. `_cmd_debug()` is B (10) under `radon cc -s -n B`, up from B (6): the empty-group and no-source guards are the added branches. |
| 2 | Extend `tests/agent/commands/test_cmd_debug.py` with the reason lines and the no-content assertion | Completed | — | 20261204-174200 | Five cases in `TestDebugVerboseReasonGroups`: all six groups print, a group with no source prints `not tracked` rather than a zero, an empty group prints `none` as the existing exclusion line does, each printed value is a code or count shape with no path, content string or hash in the output, and the group lines print before the first turn without raising. Caller fallout in the shared fixture, not this row's validation target: `_make_mixin()` now carries `services_required` so the fallback group has a source to read, set to `None` to keep the existing cases in the not-tracked form. The module stays characterization, so no citation is added. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261204-174400 | Targeted run: tests/agent/commands/test_cmd_debug.py 16 passed (11 existing unchanged + 5 new), tests/agent/commands/test_command_modules_import.py 25 passed (the module stays import-time safe, no new import), tests/agent/commands 626 passed. Fast gates pass on the changed files: format, ruff, test taxonomy, docstring and frontmatter checks, mock patch targets, module size, reference table --check (no drift), bandit no finding in the file, `lint-imports` 10 kept 0 broken. Batch close (rows 12-23, 20261204): full suite 18116 passed and 6 skipped with no failure, diff coverage 99 percent over 439 diff lines against the 90 percent threshold, the single uncovered line being scripts/agent/history.py line 384, the defensive branch compress() cannot reach because the overflow guard returns before it. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | No aggregate source at HEAD for the scope, duplicate and budget groups: `RepositoryContextSnapshot` has no scope field, no Memory model or accessor carries a duplicate counter, and the last `evaluate_budget()` result is cached nowhere, so the row cannot print a value for those groups | Yes | 20261204 | Confirmed with the user before implementing: print `not tracked` for a group with no source and print values only for the groups that have one (selection, exclusion, fallback). A follow-up issue is needed if the requirement is to print a real value for those three groups. |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-009` (reason display in `/debug verbose`), `REQ-010` (aggregate-only output) / `AC-3`, `AC-4`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/commands/cmd_debug.py`
