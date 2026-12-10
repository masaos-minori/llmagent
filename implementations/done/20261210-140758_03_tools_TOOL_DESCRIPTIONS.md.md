# State the fourth category in the check_conftest_integrity.py rows of tools/TOOL_DESCRIPTIONS.md

## Goal

Make `tools/TOOL_DESCRIPTIONS.md` describe `tools/check_conftest_integrity.py` as it runs after Procedure 1
lands: four categories, a manifest that must be complete in both directions, and a gated exit code.

## Scope

**Release unit**: N/A: not part of a release unit

In scope: the two rows that describe this tool -- the detail row `tools/TOOL_DESCRIPTIONS.md:322` (section
`## Test-Related Checkers`) and the Index row `tools/TOOL_DESCRIPTIONS.md:175` (section `## Index`).

Out of scope: `tools/check_conftest_integrity.py` (Procedure 1),
`tests/tools/test_check_conftest_integrity.py` (Procedure 2), `docs/*.md`, `rules/tool-gates.md`,
`.pre-commit-config.yaml`. See Out of Scope.

## Assumptions

- The tool has two rows: the Index row (`tools/TOOL_DESCRIPTIONS.md:175`) and the detail row (`:322`). Only
  the detail row enumerates categories today.
- The detail row reads "Verifies three things. (1) `tests/conftest.py` exists. (2) No suspicious renamed
  backup file of the form `conftest.py.*` exists as a sibling (conftest-suspicious-backup-file). (3) Every
  known required autouse fixture listed in `REQUIRED_AUTOUSE_FIXTURES` (a hardcoded manifest; e.g.
  `_reset_tool_registry`) is still defined as `@pytest.fixture(autouse=True)`", and closes with "All three
  categories are definite defects (not heuristics), so the exit code is gated" (`tools/TOOL_DESCRIPTIONS.md:322`).
- Neither table is generated: the file has no `AUTO-GENERATED` guard region (the guarded blocks are in `docs/`,
  `tools/TOOL_DESCRIPTIONS.md:290`), `tools/generate_reference_table.py` writes only `docs/` blocks, and
  `tools/find_tool.py:40` reads this file. So a hand edit is the correct mechanism.
- `tools/check_tool_descriptions_sync.py:1-20` verifies that every `tools/*.py` file has a row and that CI and
  hook references resolve; it does not check the wording of a row.
- `REQ-002` fixes the category name as `conftest-fixture-not-registered`; both rows MUST use that exact string,
  because the tool's output and the Procedure 2 pins assert it.

## Design decisions

- Update both rows, not only the detail row: the Index Purpose ("Verify that `tests/conftest.py` defines the
  required autouse fixtures") states only the forward direction, and `REQ-005` requires the row to match the
  tool as run.
- Item (4) states the rule, not a fixture value ("Every autouse fixture defined in `tests/conftest.py` is
  named by `REQUIRED_AUTOUSE_FIXTURES`"), so the row does not go stale the next time the manifest grows.

## Alternatives considered

N/A: edit only the detail row, or add a per-category table -- the first leaves a stale summary in the Index,
the second is excluded by the Plan's Documentation Impact record and `skills/DESIGN.md` Docs content policy.

## Implementation

### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure

1. Rewrite the detail row (`tools/TOOL_DESCRIPTIONS.md:322`): "Verifies four things", add item (4), extend the
   gated-exit-code sentence to four categories, and keep the Motivation, Read-only, and `--format json|csv`
   sentences unchanged.
2. Rewrite the Index Purpose cell (`tools/TOOL_DESCRIPTIONS.md:175`) to name both directions.
3. Compare both rows against the tool as run: `uv run python tools/check_conftest_integrity.py --help` (the row
   MUST NOT name a flag the parser lacks; `tools/check_conftest_integrity.py:193-207` defines only `--format`)
   and the `--format json` output of Procedure 1's negative case (the emitted `category` string MUST equal the
   string in the row).
4. Run the documentation checkers in Validation plan together with Procedures 1 and 2, in one commit.

### Method

Two cell rewrites in one Markdown table file: no heading, column-count, or row-count change.

### Details

Step 1 -- the detail row becomes (one Markdown table row):

```markdown
| `check_conftest_integrity.py` | `tests/conftest.py` | Verifies four things. (1) `tests/conftest.py` exists. (2) No suspicious renamed backup file of the form `conftest.py.*` exists as a sibling (conftest-suspicious-backup-file). (3) Every fixture listed in `REQUIRED_AUTOUSE_FIXTURES` (a hardcoded manifest; e.g. `_reset_tool_registry`; it stays hardcoded because a manifest derived from the conftest could not detect a fixture that was deleted) is still defined as `@pytest.fixture(autouse=True)` (conftest-missing-fixture). (4) Every autouse fixture defined in `tests/conftest.py` is named by `REQUIRED_AUTOUSE_FIXTURES` (conftest-fixture-not-registered) -- the manifest must be complete in both directions, so adding an autouse fixture without registering it is a finding. Motivation: a real incident where `tests/conftest.py` was renamed to `.bak` by an unrelated commit and pytest silently skipped it for about one month, so about 130 order-dependent test-pollution failures accumulated undetected. Read-only. All four categories are definite defects (not heuristics), so the exit code is gated. `--format json\|csv` gives machine-readable output |
```

Step 2 -- the Index row becomes:

```markdown
| `check_conftest_integrity.py` | Test | Verify that `tests/conftest.py` defines every fixture in the tool's `REQUIRED_AUTOUSE_FIXTURES` manifest and that the manifest names every autouse fixture the conftest defines |
```

## Compatibility considerations

Landing order: this document lands in the same commit as Procedure 1. Landing it earlier documents a category
the tool does not emit yet; landing it later leaves the inventory stale while the gate is live.
`tools/find_tool.py` lookups still resolve, and `tools/check_docs_quality.py` is out of scope because it
defaults to `docs/*.md` (`tools/check_docs_quality.py:796`).

## Security considerations

N/A: documentation-only change, no code path and no new path or secret disclosure.

## Rollback considerations

N/A: revert the commit. Reverting this document alone while keeping Procedure 1 understates the tool by one
category, which is a documentation defect rather than a runtime failure.

## Validation plan

- Companion tests: N/A: the gate for this row is `tools/check_tool_descriptions_sync.py`, not a test module
  (Plan `Implementation Target Files` row 3, `Related Tests` cell).
- Command: `uv run python tools/check_tool_descriptions_sync.py` exits 0.
- Command: `uv run python tools/find_tool.py conftest` prints the updated Index Purpose.
- Commands: `uv run python tools/check_conftest_integrity.py --help` and, on Procedure 1's negative case,
  `--format json` (category-string comparison from Procedure step 3).
- Final gate: `git add -N tools/TOOL_DESCRIPTIONS.md` then `uv run python tools/run_validation_gates.py`
  (AGENTS.md rule 9), and `uv run pre-commit run --all-files`.

## Completion criteria

- The detail row states four verified items, names `conftest-fixture-not-registered` exactly, and reads "All
  four categories are definite defects".
- The Index Purpose names both directions.
- No count or flag in either row contradicts the tool after Procedure 1's rewrite.
- Every command in Validation plan passes.

## Out of Scope

- `docs/*.md`: no change. `docs/test_audit_report.md` names the tool only as the record of the finding this Plan
  closes (`docs/test_audit_report.md:33, 43, 60, 73`), `docs/00_index.md` has no task-scope row for it, and the
  Plan records "No `docs/*.md` content change" (Documentation Impact). Recorded for the owner rather than turned
  into a row: that report's `F-001` entry cites `tests/conftest.py:399` and `tests/conftest.py:518`, which are
  24 lines stale at the `20261210-140344` re-verification (the fixtures are at `:423` and `:542`), and `F-001`
  becomes fixed when Procedures 1 to 3 land.
- `tools/check_conftest_integrity.py` and its test module: Procedures 1 and 2.
- `rules/tool-gates.md` and `.pre-commit-config.yaml`: the hook already runs the tool
  (`.pre-commit-config.yaml:108-112`) and its `files:` pattern already covers
  `tools/TOOL_DESCRIPTIONS.md` (`.pre-commit-config.yaml:30-35`).

### Companion test files

N/A: documentation row, verified by `tools/check_tool_descriptions_sync.py` and the Procedure step 3 comparison.

## Execution Status

### Execution Status

| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-173400 | 20261210-173500 | Files: tools/TOOL_DESCRIPTIONS.md (Index row :175, detail row :322). Citation corrections applied before implementing: Assumptions ':321' -> ':322', Execution Status row ':174'/':321' -> ':175'/':322'. Category string verified equal to Procedure 1's negative-case json output. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261210-174156 | 20261210-174156 | Targeted checks passed at 20261210-173400 (sync gate, find_tool, --help, category-string comparison). Awaiting the end-of-batch gates.; batch suite: 18999 passed, 4 skipped (uv run pytest tests/ -n logical -m 'not integration and not production_paths_allowed and not repo_scan'); diff-cover --compare-branch=master --fail-under=90 exit 0 (no covered diff lines); run_validation_gates fast mode: all selected gates Pass; pre-commit run --all-files exit 0 |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: `issues/20261209-180340_test001_conftest-manifest-coverage.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-194613_test001_conftest-manifest-coverage.md`
- **Source implementation procedure**: N/A: this document is the generated procedure
- **Generated at**: `20261210-140758`
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`, `tools/check_conftest_integrity.py`
