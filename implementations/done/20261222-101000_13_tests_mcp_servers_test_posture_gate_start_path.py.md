## Goal

Add the gate-count tests that prove exactly one `enforce_posture_gate` execution per launch path (`python -m`, `python -m mcp_servers.mdq`, the launcher, and the rag served path) plus the per-test record isolation the batch needs (REQ-001, exactly one gate execution per process).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The record helpers `_POSTURE_GATE_RUNS`, `mark_posture_gate_run`, and `posture_gate_has_run` are created by document 01 of this Plan; the launch-path consumers by documents 02/003.
- Plan 003 (`plans/20261221-135607_mcpstartrev003_store-init-before-gate.md`, later in the batch) reuses this file's per-test record-clearing fixture for its eager-bootstrap test (its recorded coordination point); give the fixture a clear module-visible name.
- Record state is cleared in the test fixture only; no production reset API exists (Plan Assumptions).

## Design decisions

- Count the pure-rule call itself (`enforce_posture_gate` as bound in each executed module), matching AC-1's wording "exactly one `enforce_posture_gate` call per launch path", rather than counting wrapper invocations.
- One module-scoped autouse fixture clears the record before each test, so an existing pin and a counting test cannot observe each other's runs in one pytest process.

## Alternatives considered
N/A: per-test subprocess isolation for every counting test was rejected as unnecessary — the existing in-process runpy pattern already covers the `python -m` shape.

## Implementation
### Target file
`tests/mcp_servers/test_posture_gate_start_path.py`

### Procedure
Extend the module with one record-clearing fixture and four gate-count tests; existing tests are not edited.

### Method
- Add the autouse fixture `clear_gate_record` (new): clear `startup_flow._POSTURE_GATE_RUNS` before each test.
- Add `test_main_block_gates_once` (new): run one representative module through `runpy.run_module(..., run_name="__main__")` with uvicorn patched (the existing `_Reached` pattern) and assert the counting stub saw exactly one gate call.
- Add the mdq entry-module count test (extend the pinned route `tests/mcp_servers/test_posture_gate_start_path.py:87-104` with a count assertion or add `test_mdq_entry_gates_once` (new) alongside it): exactly one gate call.
- Add `test_launcher_run_http_gates_once` (new): instantiate a server class and call `run_http()` (the existing parametrized pattern at `tests/mcp_servers/test_posture_gate_start_path.py:36-59`), asserting exactly one gate call.
- Add `test_rag_served_path_lifespan_skips_after_run_http` (new): run the rag server's `run_http` (patched uvicorn, gate runs once there), then enter its `_lifespan` with `_service` mocked and assert the gate is skipped (count stays one, record already marked).

### Details
- The counting stub replaces each executed module's `enforce_posture_gate` binding before that module body runs, so runpy and import-time bindings both resolve to the stub; the wrapper definition itself stays intact in the module under test.
- The rag test must enter the lifespan after the record was marked, mirroring the served route; the lifespan-only conversion pin `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py:146-159` stays untouched in another process.

## Compatibility considerations

- Existing pins in this file (`:36-59`, `:63`, `:69`, `:84`, `:87-104`) stay green without edit; the autouse fixture only clears process-global record state they never touch (REQ-004, fail-closed pins preserved).

## Security considerations
N/A: test-side only; no production API change (REQ-002).

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py` (Plan Validation plan row 2).
- Pins confirming no collateral damage: `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py tests/mcp_servers/git/test_git_health_posture.py tests/mcp_servers/cicd/test_cicd_health_posture.py` (green without edit).
- diff-cover reaches `--fail-under=90` on the changed `scripts/` lines via these tests (Plan Tests note).

## Completion criteria

- AC-1: each of the four launch-path tests asserts exactly one gate call; all pre-existing tests in the module pass without edit.

## Out of Scope

- The production-side record and consumers (documents 01/02/03) and the docs sentence (document 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-115450 | 20261222-115708 | Files: tests/mcp_servers/test_posture_gate_start_path.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-121857 | 20261222-121857 | Targeted run: start_path 29 passed x2 random order; pins (characterization, rag lifespan+health, git/cicd health) 113 passed with start_path run first (no cross-file record leak; fixture clears before+after each test). mypy skipped: tests/mcp_servers not in mypy target (scripts/ tests/eventbus tools); passed earlier, unaffected. Full suite deferred to batch end. -m test representative is rag (documents 04-12 not yet landed: their __main__ blocks still carry the direct gate call, so runpy of those would count 2); mdq entry test is representative gate-less today. Batch-end addendum: coverage gap at scripts/mcp_servers/server.py:310 (record early-return line) was fixed by adding test_launcher_second_run_http_gates_no_op (second run_http in one process gates no-op); final file has 30 tests, 30 passed, diff-cover 100% of 9 changed lines. |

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
- **Requirement ID**: REQ-001 (exactly one gate execution per process, asserted by counting tests)
- **Source issue**: `issues/done/20261221-035102_mcpstartrev001_startup-gate-runs-twice.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-101000
- **Related target files**: `tests/mcp_servers/test_posture_gate_start_path.py`
