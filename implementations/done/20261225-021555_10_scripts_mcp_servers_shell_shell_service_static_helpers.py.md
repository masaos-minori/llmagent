## Goal

- Satisfy REQ-001 and AC-1/AC-2 (the split's terminal step): delete
  `scripts/mcp_servers/shell/shell_service_static_helpers.py` — the 733-line grab-bag whose 27
  functions and constants moved verbatim to the four new modules (seq 01-04) — with no re-export
  shim; every production importer, test reference, and doc reference is already re-pointed.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The deletion runs last in Phase 2, after the importer rows (seq 05-09), the stale-mention rows
  (seq 09, 25), and the 12 test-module rows (seq 11-22) — the amended Plan order (the pre-amendment
  order deleted before the test re-points, which could not pass collection).
- At deletion time the only `shell_service_static_helpers` hits under `scripts/`, `tests/`, and
  `docs/` are the old module file itself (its line-2 docstring header); all other references were
  re-pointed by the preceding rows. Verified by grep at plan time: the full reference set is the
  4 importers, 2 stale mentions, 12 test modules, and 3 docs files — all covered by seq 01-26.
- The only out-of-scope hit is `.opencode/verification/radon_cc_20261028.txt`, a historical
  verification snapshot; AC-2's grep is scoped `-- scripts/ tests/ docs/` and deliberately excludes
  it. `plans/`, `implementations/`, and `issues/` hits are historical records, also out of scope.

## Design decisions

- Clean break, no re-export shim (Plan Required Changes): the 12 test modules' re-pointed imports
  and patch targets are the lock; a shim would keep the old name alive and defeat AC-2's no-hit
  grep.
- Deletion uses `git rm` so the removal is staged with the rest of the change set and the split
  lands as one revert-able commit.

## Alternatives considered

- N/A: the Plan freezes the clean-break deletion; no design choice remains.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service_static_helpers.py` (delete)

### Procedure
1. Verify the precondition: `git grep -l shell_service_static_helpers -- scripts/ tests/ docs/`
   returns only `scripts/mcp_servers/shell/shell_service_static_helpers.py` (the file itself). If
   any other file is listed, stop — a preceding row (seq 05-09, 11-26) was not applied.
2. Run `git rm scripts/mcp_servers/shell/shell_service_static_helpers.py`.
3. Run the AC-3 lock command:
   `uv run pytest tests/mcp_servers/shell/ tests/agent/test_tool_approval_preflight.py
   tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -q` — baseline `514 passed,
   1 warning`; stop and report if any test needs an assertion change.
4. Run `uv run python tools/run_validation_gates.py`; verify the AC-2 no-hit grep
   `git grep -l shell_service_static_helpers -- scripts/ tests/ docs/` returns no file.

### Method

- File deletion only; no shim, no rename map, no content change anywhere. The four new modules
  (seq 01-04) own all 27 functions and the constants; the importers and tests resolve the names
  through the new paths.

### Details

- After deletion, AC-1 holds by construction: each function has exactly one home (the per-function
  `grep -rn "def <name>" scripts/mcp_servers/shell/` shows one module for all 27).
- The old module's own line-2 docstring self-reference disappears with the file.
- No companion test files: this row is the deletion; the 12 test rows are its lock.

## Compatibility considerations

- Public name `shell_service_static_helpers` disappears by design (clean break); no production
  code or test references it after seq 01-09/11-26 (REQ-002 pure reorganization — behavior
  identical, module layout only).

## Security considerations

- N/A: the moved functions' logic, signatures, and denials are unchanged (verbatim move).

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set; the deleted file returns
  with it).

## Validation plan

- AC-3 lock suite (step 3): `514 passed, 1 warning` — the same count as the pre-deletion baseline.
- `uv run python tools/run_validation_gates.py` — all applicable checkers pass.
- AC-2 no-hit grep (step 4): no file under `scripts/`, `tests/`, `docs/` references the old module.
- AC-1: per-function `grep -rn "def <name>" scripts/mcp_servers/shell/` shows exactly one home for
  each of the 27 functions.

## Completion criteria

- The old module file is gone (`git status` shows the deletion staged); the lock suite passes at
  baseline; the AC-2 grep returns no hit; the AC-1 per-function greps show one home each.

## Out of Scope

- Any content change to the four new modules, the importers, the tests, or the docs (all covered by
  their own rows); any re-export shim.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the precondition grep (only the old module itself remains) | Completed | 2026-12-25 | 2026-12-25 | `git grep -l shell_service_static_helpers -- scripts/ tests/ docs/` returned only the old module file itself — all preceding rows (seq 01-09, 11-26) applied; docs rows 23/24/26 were run before this deletion because the precondition grep scopes `docs/` |
| 2 | `git rm` the old module | Completed | 2026-12-25 | 2026-12-25 | Deletion staged (`D scripts/mcp_servers/shell/shell_service_static_helpers.py`); no re-export shim |
| 3 | Run the AC-3 lock suite at baseline `514 passed, 1 warning` | Completed | 2026-12-25 | 2026-12-25 | 514 passed, 1 warning — exact baseline match |
| 4 | Run `run_validation_gates.py`; verify the AC-2 no-hit grep | Completed | 2026-12-25 | 2026-12-25 | All 18 gates Pass (one `ruff format` fix applied to `test_shell_health_posture.py`/`test_shell_mcp_service.py`: the shorter module names let previously-wrapped lines fit on one line — formatting only, assertions unchanged; noted in seq 15/16). AC-2 grep: no file under `scripts/`, `tests/`, `docs/` references the old module. AC-1: per-function greps show exactly one home for each of the 27 functions. `lint-imports`: 10 kept, 0 broken |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261224-142112_mcpsrv007_shell-helpers-module-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-160520_mcpsrv007_shell-helpers-module-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-021555
- **Related target files**: `scripts/mcp_servers/shell/shell_service_static_helpers.py`