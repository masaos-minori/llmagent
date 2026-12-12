## Goal

Add the `run_tests_at_ref.py` catalog row to `tools/TOOL_DESCRIPTIONS.md` and reconcile the stale
weak-verb prose count on line 5 (Plan REQ-007: the catalog must name the tool; the prose says
"five" while `WEAK_VERB_TOOLS` holds six entries at HEAD and seven after sibling procedure 03).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Re-read the file immediately before editing: `plans/20261212-190041_kdsync001_known-deviation-sync-scope.md`
  and `plans/20261212-192638_ovlap001_show-overlap-row-details.md` also target this file (different
  rows, judged compatible in all three Plans), and the testhost001 Plan lands after this one.
- The prose number after this change and procedure 03 is seven (`manage_*` three + `run_*` four);
  testhost001 will raise it to eight in its own cycle.
- The checker compares backticked `*.py` names against the live `tools/` directory
  (`tools/check_tool_descriptions_sync.py:64-70`) but never reads the prose count; the count test
  added by procedure 03 is what pins it.

## Design decisions

- Catalog row placement: in the main tool table with the other `Validation runner` rows
  (after `run_validation_gates.py` at `tools/TOOL_DESCRIPTIONS.md:234`), category
  `Validation runner`, one-line description naming the ref-only worktree, the linked venv, the
  named node IDs, and the always-removal.
- Line 5 keeps the sentence shape and only the number changes: "the seven tools that start with
  `manage` or `run` are listed in `WEAK_VERB_TOOLS` with a reason".

## Alternatives considered

N/A: documentation-only change; the Plan's Unknowns record the rejected alternative of leaving
the count unreconciled.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure

1. Add one table row: `| \`run_tests_at_ref.py\` | Validation runner | Runs the named test node IDs in a temporary \`git worktree\` created with \`worktree add --detach\` from a ref, linking the repository venv instead of recreating it, with \`-p no:randomly\`; prints pytest's raw exit code and maps it to 0/1/2; always removes the worktree it created. Ad hoc baseline check: a failure observed at a ref is a property of that commit |`
2. On line 5, replace "the five tools" with "the seven tools".

### Method

Edit the two locations; the row text must match what procedure 02 implements (exit mapping,
linked venv, always-removal) so the catalog stays truthful.

### Details

N/A: no other section documents this tool; the row is the documentation (Plan Documentation
Impact).

## Compatibility considerations

- `check_tool_descriptions_sync.py` fails while the tool file exists with no row, so 02, 03, and
  this procedure must land in one commit in `seq` order.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_tool_descriptions_sync.py` — exit 0 with the row and the entry.
- The count test of procedure 03 passes with the reconciled seven.
- Documentation checkers of `rules/tool-gates.md` selected by `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The catalog names `run_tests_at_ref.py` truthfully and the checker passes (REQ-007, AC-8).
- The line-5 number equals `len(WEAK_VERB_TOOLS)` after procedure 03.

## Out of Scope

- The weak-verb entry and the count test (procedure 03); the tool implementation (procedure 02).
- The `run_tests_isolated.py` row of the testhost001 Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the catalog row and reconcile the line-5 count | Completed | 20261213-001633 | 20261213-001633 | re-read the file before editing |
| 2 | Run `check_tool_descriptions_sync.py` and the documentation gates | Completed | 20261213-001633 | 20261213-001633 | count test verified with procedure 03; end-of-batch run: uv run pytest -n logical -m 'not repo_scan' = 4 failed (the 4 baseline-registered reds), 19554 passed, 11 skipped; compare_test_baseline.py exit 0 (known failures: 4); diff-cover 96% (fail-under 90) on --cov=tools run |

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
- **Requirement ID**: `REQ-007` (tool row and reconciled pinned weak-verb count)
- **Source issue**: `issues/done/20261211-104227_testref001_run-tests-at-ref.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-203059_testref001_run-tests-at-ref.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-233454
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
