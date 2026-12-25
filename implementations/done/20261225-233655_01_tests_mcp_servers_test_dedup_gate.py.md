## Goal
- Create `tests/mcp_servers/test_dedup_gate.py` as a same-named companion test module that directly imports its `scripts/` counterpart (the module named `test_dedup_gate.py` without the `test_` prefix) and pins that module's public boundary, so renames and local behavior changes are caught at the module itself.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan `Implementation steps` phase item that cites this row.
- The `scripts/` counterpart is read-only: a suspected defect is reported as a finding, not fixed.

## Design decisions
- Taxonomy marker: `characterization` by default; `contract` only where the Plan's marker policy finds a requirement source stating the behavior (Plan Phase decision, checked in Plan Step 3).
- Pin each public top-level function/class with its signature and one representative behavior; existing parent tests stay unchanged.

## Alternatives considered
N/A: the companion-module shape is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`tests/mcp_servers/test_dedup_gate.py` (new)
### Procedure
- Create the module: import the `scripts/` counterpart, enumerate its public top-level functions and classes, and add one test per construct pinning its signature and a representative behavior, as named by the Plan phase item citing this row.
### Method
- New-file-only change: no edits to `scripts/` modules or to existing test modules.
### Details
- No module with this stem exists under `tests/` today (verified stem scan, Plan Step 2); the counterpart's statements are currently exercised only indirectly through parent tests.

## Compatibility considerations
N/A: test-only addition; no production behavior, contract, or CI gate change.

## Security considerations
N/A: test-only addition; no credential handling or production behavior change.

## Rollback considerations
N/A: delete the new file (revert the commit).

## Validation plan
- `uv run pytest tests/mcp_servers/test_dedup_gate.py -q` after creation: collects and passes.
- The domain-suite run named in the citing Plan phase item stays green.
- `uv run python tools/check_test_taxonomy.py` reports no new finding for the module.

## Completion criteria
- The module exists, passes green in its domain suite, and pins the public boundary named by the citing Plan phase item.

## Out of Scope
- Any change to the `scripts/` counterpart or to parent test modules; coverage-measurement changes (owned by the toolcov002 Issue).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-040510 | 20261226-040510 |  |
| 2 | Verify pinned boundary unchanged (Validation plan) | Completed | 20261226-040510 | 20261226-040510 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-040532 | 20261226-040532 | end-of-batch full suite 2026-12-26: 21015 passed, 12 skipped, 0 failed (baseline 20829 + 184 new companion tests + 2 coverage-completion tests); all 11 companion modules at 100% line coverage of their scripts/ counterpart; AC-4 domain run 4173 passed, 0 failed; primary mypy Success (700 files); touched-slice mypy not increased vs HEAD (tests/shared 175=175, tests/agent 1080=1080, tests/mcp_servers 558=558); taxonomy and module-size gates no findings; ruff/ADR/mock gates Pass; mutation proof (AC-2): removing the _persisted_outcome NO_AUTO_RETRY precedence block in _dedup_decision fails test_persisted_no_auto_retry_outcome_beats_replay and test_completed_whole_snapshot_serves_replay; reverted, suite green |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-001` / `AC-1`, `AC-2`
- **Source issue**: issues/20261225-194708_testgap001_companion-tests-indirect-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-203132_testgap001_companion-tests-indirect-coverage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-233655
- **Related target files**: `tests/mcp_servers/test_dedup_gate.py`
