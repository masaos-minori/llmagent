## Goal

Delete test_formatter.py outright, with no replacement, re-home, or migration of anything it defines — a
dead-file deletion in the release unit "module + test + baseline row" (mcpsrvrev006 REQ-001).

## Scope
**Release unit**: module + test + baseline row

Commit together with the other two Scope paths of this Plan (Plan `## Release units`): the
docstrings checker fails on any commit that deletes the module while keeping its baseline row,
or deletes the module while its characterization test still imports it; the three paths are
only valid together.

- In scope (this document): the complete deletion of tests/mcp_servers/github/test_formatter.py (every line of the file).
- Out of this document: the sibling deletion of the other Scope file (Plan rows 1-2, one
  document each) and the baseline row removal in `tools/check_docstrings_baseline.txt` (Plan row
  3, document seq 03); `scripts/mcp_servers/github/github_service_dispatch_writes.py`,
  `tests/mcp_servers/test_dry_run_contract.py`, and `scripts/mcp_servers/git/format_output.py`.

## Assumptions

- Anchors revalidated at HEAD `6d83ce535` (Plan Assumptions revalidation note): the sweep
  `rg -n "github.formatter|github/formatter" scripts tests tools docs` matches only this file
  family — the module's own docstring (`formatter.py:1`), this test (`test_formatter.py:3,13`),
  and the baseline row at `tools/check_docstrings_baseline.txt:146` — and the bracket wording
  `rg -n "\[DRY RUN\] The following would be executed" scripts tests docs` matches only
  `formatter.py:11` and this test (`:24,33,39`). Zero production importers.
- The shipped github dry-run path is untouched and pins the real wording:
  `github_service_dispatch_writes.py:100` `_dry_run_preview` (JSON form) called at `:122` behind
  `_assert_allowed_repo`; `test_service_dispatch.py:559`/`:575` assert the exact JSON string;
  `test_dry_run_contract.py` `FAMILIES:26` pairs github with `json` at `:29`.
- The deletion is safe to land before the checker/collector runs: scoped validation for this
  unit is executed only after all three Plan rows are edited in the working tree (the baseline
  row removal, document seq 03, is the checker-side half of the same commit).

## Design decisions

- Delete, do not consolidate: the surviving implementation is `WriteDispatchOps._dry_run_preview`
  behind the dispatch guards; re-homing the bracket helper would add a fourth wording style or
  duplicate the pinned `json` one, contradicting the three-style contract (Plan Design decision
  1; `test_dry_run_contract.py:5-7`).
- Whole-file deletion, not a content edit: the document instructs removing the file itself; the
  commit stages it as a deletion (`git rm`-equivalent) so `git status` shows it as removed (AC-1).

## Alternatives considered

- Keeping the module as github's "formatter" entry point: rejected — editing it changes nothing
  observable (zero importers) and its bracket banner contradicts the pinned `json` wording of
  the same tool family (Plan Problem; UNK-01 disposition).
- Keeping the test as a wording guard: rejected — the real wording is pinned by
  `test_dry_run_contract.py` and `test_service_dispatch.py:575`; this test asserts a "standard
  prefix" claim those artifacts contradict (Plan Problem).

## Implementation
### Target file
`tests/mcp_servers/github/test_formatter.py`
### Procedure
1. Delete the entire file (all 11 lines of the module / all 45 lines and 4 tests of the test
   file, whichever this document targets): remove tests/mcp_servers/github/test_formatter.py from `scripts/` or `tests/` so the
   path no longer exists in the working tree.
2. Do not create any replacement, stub, or re-export, and do not edit any surviving file: this
   row's Change Responsibility is Delete with no migration (REQ-001); the shipped JSON path and
   the cross-family contract test stay byte-identical (REQ-003).
### Method
Whole-file deletion; the path disappears rather than changing content. The commit staging uses
`git rm` (or equivalent staged deletion) so the path shows as a staged deletion (AC-1).
### Details

- Deleting the module removes the only bracket-wording production site (`dry_run_preview` at
  `formatter.py:10-11`); no surviving file imports test_formatter.py, so no consumer edit is required
  anywhere (sweep Assumption). The git bracket style keeps its own home in
  `scripts/mcp_servers/git/format_output.py` (`:217,226,260,441`, unchanged).
- Deleting the test file removes 4 collected tests from `tests/mcp_servers/github` (651 -> 647
  at HEAD `6d83ce535`, per the Plan delta rule; re-capture at execution time); the remaining
  21 test files in the directory are byte-identical (REQ-003 diff-scope proof).

## Compatibility considerations

- Zero runtime behavior change: nothing imports this file at runtime; `deploy/deploy.sh` `:76`
  rsyncs `scripts/` with `--delete`, so the deployed copy is removed automatically on the next
  deploy, with no migration or cleanup step (Plan Background).
- No manifest, docs file, or module-size baseline entry names this file (`rg -l
  "github/formatter|github.formatter" docs` empty) (Plan Background).

## Security considerations

- N/A: deletion of an unreachable presentation helper; no auth, audit, or dispatch-guard code is
  touched (the shipped guarded path stays byte-identical).

## Rollback considerations

- N/A: revert the single 006 commit (module + test + baseline row roll back together; a partial
  revert breaks the docstrings checker by design).

## Validation plan

- Contract test first (Plan Design decision 4): `uv run pytest
  tests/mcp_servers/test_dry_run_contract.py -q` (12 collected) passes before the scoped checks.
- Scoped, after all three release-unit edits are in the working tree: `rg -n "\[DRY RUN\] The
  following would be executed" scripts tests docs` empty and `rg -n
  "github.formatter|github/formatter" scripts tests tools docs` empty (AC-1), `uv run python
  tools/check_docstrings.py` clean (the baseline-row half is document seq 03), and `uv run
  pytest tests/mcp_servers/github -q` collecting 647 (651 at HEAD `6d83ce535` minus the 4 tests
  of this file family).
- Batch gates at end of the release unit (run once for the unit): `uv run pytest
  tests/mcp_servers -q` (execution-time baseline green), the full marker-filtered suite
  (`rules/toolchain.md` section 7), static gates `uv run ruff check scripts tests`, `uv run mypy
  scripts`, `uv run python tools/check_module_size.py`, and `uv run python
  tools/run_validation_gates.py --full`.

## Completion criteria

- tests/mcp_servers/github/test_formatter.py no longer exists and appears as a staged deletion in `git status` (AC-1).
- `git diff --stat` for the commit lists exactly the three Scope paths;
  `git diff -- scripts/mcp_servers/github/github_service_dispatch_writes.py
  tests/mcp_servers/test_dry_run_contract.py scripts/mcp_servers/git/format_output.py` is empty
  (AC-3, REQ-003).
- `uv run pytest tests/mcp_servers/github -q` passes at 647 collected (delta -4; AC-4).

## Out of Scope

- The sibling Scope files (the other of the two deleted paths, and the baseline row in
  `tools/check_docstrings_baseline.txt` — Plan rows 1-3, documents seq 01-03).
- `scripts/mcp_servers/github/github_service_dispatch_writes.py` (`:99-102` JSON
  `_dry_run_preview`, `:122` guarded call), `tests/mcp_servers/test_dry_run_contract.py`,
  `scripts/mcp_servers/git/format_output.py`, the file servers' `Dry-run:` prefix wording, the
  cicd dry-run tests, `preview_capability`/`ExecutionMode.preview` semantics, the four APIRouter
  stub modules (`mcpsrvrev007`), and `github_server.py`.
- All docs files: mcpsrvrev006 Documentation Impact is none (UNK-02 keeps the docs-list decision
  separate).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-162314 | 20261217-162314 | File deleted via git rm at 2026-12-17; the 4 characterization tests of the dead module removed with it |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section; REQ-001 forbids replacement coverage) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-162314 | 20261217-162314 | Contract test first (12 passed); scoped checks + end-of-unit gates passed 2026-12-17: tests/mcp_servers/github 647 passed (delta -4); tests/mcp_servers 4787 passed + 4 skipped; full suite 19994 passed + 10 skipped; run_validation_gates.py --full all Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: Documentation Impact is none |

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
- **Requirement ID**: REQ-001, REQ-005
- **Source issue**: `issues/20261214-174006_mcpsrvrev006_delete-dead-github-formatter.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-075234_mcpsrvrev006_delete-dead-github-formatter.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-154018
- **Related target files**: `tests/mcp_servers/github/test_formatter.py`
