## Goal
Remove the three held entries (`ack_route.py`, `route_helpers.py`, `github_server.py`) from `DEFAULT_ALLOWLIST` and the held-class bullet from the comment above it (REQ-004), after rows 01 to 03 made those files clean.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Rows 01 to 03 are implemented first; before editing, run the detector with an empty allowlist and confirm no finding in the three files (6 findings in them; total 302 after the suppr006 fix; the Plan said 304 and 298 because it predated that fix).
- `tests/tools/test_check_suppression_justification.py` does not pin the entries (`rg -n 'ack_route|route_helpers|github_server'` on it reports nothing, checked in the Plan's Step 2 follow-up).
- Overlap judgment (`tools/check_plan_target_overlaps.py`): the only overlap is `rules/coding.md` with the Plan testmypy001; it does not touch this file.
- This is a `tools/` file: not deployed.

## Design decisions
- Remove entries only after the file is clean, so the gate stays green at every commit.
- Keep the comment's remaining two accepted classes verbatim.

## Alternatives considered
N/A: the allowlist's own comment requires removing an entry once its file is justified.

## Implementation
### Target file
`tools/check_suppression_justification.py`
### Procedure
1. Delete the three `DEFAULT_ALLOWLIST` lines for `scripts/eventbus/ack_route.py`, `scripts/eventbus/route_helpers.py` and `scripts/mcp_servers/github/github_server.py` (`:52-54`).
2. Delete the third accepted-entry bullet of the comment (`:46-50`, from `# - \`scripts/\` entries held ...` to `then remove the entry.`) and keep the two test-file bullets.
### Method
Edit in place; run `uv run ruff format <file>`. Afterwards parse the set to count the entries.
### Details
- `DEFAULT_ALLOWLIST` goes from 36 to 33 entries; only `tests/` paths remain.
- The comment before it ends after the detector-fixture bullet (`which are the checker's own test inputs, not suppressions in that file's logic;` becomes the last bullet and ends with a period).

## Compatibility considerations
The gate (`tools/run_validation_gates.py`, pre-commit) now also scans the three `scripts/` files; it passes once rows 01 to 03 are in. A branch that adds an unjustified marker to them fails, which is the intent.

## Security considerations
N/A: a lint allowlist; no input or trust boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_suppression_justification.py` reports no finding.
- `uv run python tools/check_suppression_justification.py --allowlist <empty file>` reports a total of 296 findings (304 at plan time, minus the 2 findings the suppr006 fix removed, minus the 6 findings in the three `scripts/` files) with none in the three `scripts/` files.
- `uv run pytest tests/tools/test_check_suppression_justification.py -q` (all 14 tests must pass).
- `uv run ruff check <file>`, `uv run ruff format --check <file>` and `uv run mypy --no-namespace-packages <file>` are clean.

## Completion criteria
- The parsed `DEFAULT_ALLOWLIST` has 33 entries.
- The validation plan passes.

## Out of Scope
The other 33 entries, the detector logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-200650 | 20261225-200650 | Files: tools/check_suppression_justification.py; docs: N/A (no docs/00_index.md task-scope row) |
| 2 | Add or update tests per Validation plan | Completed | 20261225-200651 | 20261225-200651 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-200651 | 20261225-200651 |  |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261225-164932_allowhold001_held-allowlist-entries-stale.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-174059_allowhold001_held-allowlist-entries-stale.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-194051
- **Related target files**: `tools/check_suppression_justification.py`
