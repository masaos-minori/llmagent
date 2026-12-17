## Goal

Delete github_server_common.py outright, with no replacement, re-home, or migration of anything it defines — a
dead-file deletion in the release unit "module + test + baseline row" (mcpsrvrev005 REQ-001).

## Scope
**Release unit**: module + test + baseline row

Commit together with the other two Scope paths of this Plan (Plan `## Release units`): the
docstrings checker fails on any commit that deletes the module while keeping its baseline row,
or deletes the module while its characterization test still imports it; the three paths are
only valid together.

- In scope (this document): the complete deletion of scripts/mcp_servers/github/github_server_common.py (every line of the file).
- Out of this document: the sibling deletion of the other Scope file (Plan rows 1-2, one
  document each) and the baseline row removal in `tools/check_docstrings_baseline.txt` (Plan row
  3, document seq 03); `scripts/mcp_servers/github/github_server.py` and every other github
  module.

## Assumptions

- Anchors revalidated at HEAD `f6b52ff6c` (Plan Assumptions revalidation note): the reference
  sweep `rg -n "github_server_common" scripts tests tools docs registry` matches only this
  file family — the module's own docstring, this test file, and the baseline row at
  `tools/check_docstrings_baseline.txt:155` — and `rg -n "_get_service" scripts tests` matches
  only the module (`:16-20`, docstring `:7`) and this test (`:19` import; `_info` only the
  module def `:23-27` and this test import). Zero production importers; no `Depends` usage on
  the three real routes of `github_server.py` (`:211`, `:284`, `:316`).
- The deletion is safe to land before the checker/collector runs: scoped validation for this
  unit is executed only after all three Plan rows are edited in the working tree (the baseline
  row removal, document seq 03, is the checker-side half of the same commit).
- The four APIRouter stub modules (`github_server_file.py` and siblings) never imported this
  file (sweep contains no match in them); their own deletion belongs to `mcpsrvrev007`, not to
  this Plan (Plan Scope, Dependencies).

## Design decisions

- Delete, do not re-home: `_info` is sugar over `shared.formatters.fmt_kvlog` plus the module's
  own `Logger` — the exact combination `github_server.py` `:90` already uses — so migrating it
  would duplicate an existing primitive (Plan Design decision 1; Issue Implementation Intent
  bullet 4).
- Delete, do not reserve `_get_service`: it exposes the `github_server` singleton with no
  auth/readiness gate, unsafe to reserve for hypothetical routes; no artifact in the repo records
  such a plan (Plan Design decision 2; UNK-01).
- Whole-file deletion, not a content edit: the document instructs removing the file itself; the
  commit stages it as a deletion (`git rm`-equivalent) so `git status` shows it as removed
  (Plan AC-1).

## Alternatives considered

- Keeping the file as a placeholder for a future domain-route redesign: rejected — the helper
  bypasses the audited `call_tool` guards (docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md `:76`
  documents the guarded path), and no docs/registry/test artifact plans such a restoration
  (Plan Assumptions Q1; UNK-01 disposition).
- Keeping the test as a characterization guard for the singleton/logger: rejected — the guarded
  behavior is `github_server.py`'s own construction and the real routes stay pinned by
  `test_github_server_endpoints.py`; this test only asserts reachability into private module
  names (Plan Problem).

## Implementation
### Target file
`scripts/mcp_servers/github/github_server_common.py`
### Procedure
1. Delete the entire file (all 29 lines of the module / all 63 lines and 5 tests of the test
   file, whichever this document targets): remove scripts/mcp_servers/github/github_server_common.py from `scripts/` or `tests/` so the
   path no longer exists in the working tree.
2. Do not create any replacement, stub, or re-export, and do not edit any surviving file: this
   row's Change Responsibility is Delete with no migration (REQ-001).
### Method
Whole-file deletion; the path disappears rather than changing content. The commit staging uses
`git rm` (or equivalent staged deletion) so the path shows as a staged deletion (AC-1).
### Details

- Deleting the module removes the only non-test importer chain (`GitHubService` import at the
  module top level `:13` and the function-local `github_server` imports inside the two helpers);
  no surviving file imports github_server_common.py, so no consumer edit is required anywhere (sweep Assumption).
- Deleting the test file removes 5 collected tests from `tests/mcp_servers/github` (656 -> 651
  collected at HEAD `f6b52ff6c`, re-capture at execution time); the remaining 22 test files in
  the directory are byte-identical (REQ-004 diff-scope proof).

## Compatibility considerations

- Zero runtime behavior change: nothing imports this file at runtime; `deploy/deploy.sh` `:76`
  rsyncs `scripts/` with `--delete`, so the deployed copy is removed automatically on the next
  deploy, with no migration or cleanup step (Plan Background).
- No manifest, docs file, or module-size baseline entry names this file (`rg` sweeps empty;
  `tools/check_module_size_baseline.txt` is empty) (Plan Background).

## Security considerations

- Net improvement: the deleted `_get_service` pattern would expose the service singleton without
  the auth/readiness gate of the audited `call_tool` path if reused (Plan Reason for Change);
  deleting it removes that temptation. No live auth or audit code is touched.

## Rollback considerations

- N/A: revert the single 005 commit (module + test + baseline row roll back together; a partial
  revert breaks the docstrings checker by design).

## Validation plan

- Scoped, after all three release-unit edits are in the working tree:
  `rg -n "github_server_common|_get_service" scripts tests tools` empty (AC-1), `uv run python
  tools/check_docstrings.py` clean (the baseline-row half is document seq 03), and `uv run
  pytest tests/mcp_servers/github -q` collecting 651 (656 at HEAD `f6b52ff6c` minus the 5 tests
  of this file family).
- Batch gates at end of the release unit (run once for the unit): `uv run pytest
  tests/mcp_servers -q` (execution-time baseline green), the full marker-filtered suite
  (`rules/toolchain.md` section 7), static gates `uv run ruff check scripts tests`, `uv run mypy
  scripts`, `uv run python tools/check_module_size.py`, and `uv run python
  tools/run_validation_gates.py --full`.

## Completion criteria

- scripts/mcp_servers/github/github_server_common.py no longer exists and appears as a staged deletion in `git status` (AC-1).
- `git diff --stat` for the commit lists exactly the three Scope paths; every other file of
  `scripts/mcp_servers/github/` and `tests/mcp_servers/github/` is untouched (AC-3, REQ-004).
- `uv run pytest tests/mcp_servers/github -q` passes at 651 collected (AC-4; re-captured
  baseline).

## Out of Scope

- The sibling Scope files (the other of the two deleted paths, and the baseline row in
  `tools/check_docstrings_baseline.txt` — Plan rows 1-3, documents seq 01-03).
- `scripts/mcp_servers/github/github_server.py` (its `:90` logger and `:93` `_service` singleton
  stay — used by the server itself), `github_service_dispatch.py`, `exception_handlers.py`, the
  four APIRouter stub modules, and `formatter.py` (`mcpsrvrev006`/`mcpsrvrev007` targets).
- All docs files: mcpsrvrev005 Documentation Impact is none.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-153254 | 20261217-153254 | File deleted via git rm at 2026-12-17; sweeps rg github_server_common and rg _get_service over scripts tests tools empty |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section; REQ-001 forbids replacement coverage) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Scoped checks + end-of-unit gates passed 2026-12-17: tests/mcp_servers/github 651 passed; tests/mcp_servers 4791 passed + 4 skipped; full suite 19986 passed + 10 skipped; run_validation_gates.py --full all Pass |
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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: `issues/20261214-174005_mcpsrvrev005_delete-dead-github-common.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-074829_mcpsrvrev005_delete-dead-github-common.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-144713
- **Related target files**: `scripts/mcp_servers/github/github_server_common.py`
