## Goal

- Satisfy REQ-004: delete test_3c3_wal_checkpoint_degraded and its local
  `import os` at the measured span `(341, 364)`, so the module collects 13 real defs
  (was 14, per `AC-4`).

## Scope
**Release unit**: accepted-population counts

## Assumptions

- The Plan's probe ran the def's body three times and
  `PRAGMA wal_checkpoint(PASSIVE)` on the read-only copy returned `[(0, 0, 0)]` without
  raising every time, so a keep-with-docstring def would assert nothing while still
  collecting a passing result.
- The span includes the trailing blank line; a plan-time copy with `(341, 364)` deleted
  ran `13 passed` and passed `uv run ruff check` / `uv run ruff format --check`.
- The passive-checkpoint error-log contract stays pinned by
  `tests/agent/test_wal_checkpoint_manager.py::TestSqliteErrorLogText` (3 defs); Phase 1
  re-runs the pin at the implementation HEAD before deletion.

## Design decisions

- Delete rather than keep-with-docstring (the Plan's decision, probe evidence): the
  pragma does not raise on the read-only copy, so any retained def would be a vacuous
  collector.
- The span is a measured line range applied as-is; the local `import os` inside the def
  disappears with it, so no import edit remains.

## Alternatives considered

- Keep the def with a docstring explaining the no-op — rejected: the probe shows the
  def asserts nothing, so retention would keep a vacuous collector in the suite.

## Implementation

### Target file
`tests/integration/test_robustness_chaos.py` (Modify)

### Procedure

1. Delete lines 341-364 (test_3c3_wal_checkpoint_degraded, its local `import os`,
   and the trailing blank separator).
2. Run the module and confirm the collected count and the def's absence from
   `--collect-only` (see Validation plan).

### Method

Single line-range deletion; no other edit.

### Details

After the deletion the module collects 13 defs (was 14). The sibling-module collected
count recorded in the Plan's baseline row is reference only; the row's acceptance is
this module's 13.

## Compatibility considerations

- The def name appears in no other file (the Plan's consumer scan reports the
  definition only), so no baseline or allowlist entry goes stale.
- `tools/known_test_failures_baseline.txt` (7 lines) names none of the 12 target files
  (measured for the record at the plan pass).

## Security considerations

N/A: the deletion removes a test-only def; no production module, config, or deploy file is touched.

## Rollback considerations

`git checkout -- tests/integration/test_robustness_chaos.py` restores the module. The
deletion lands alone in its own commit (`AC-13`).

## Validation plan

- `uv run pytest tests/integration/test_robustness_chaos.py -q` → 13 collected,
  13 passed (baseline: 14 collected at the plan-time HEAD; the plan-time copy with the
  span deleted ran `13 passed`).
- `uv run pytest tests/integration/test_robustness_chaos.py --collect-only -q | grep 3c3`
  → no match (the deleted def is absent).
- Counterpart pin re-run in Phase 1 and after the deletion:
  `uv run pytest tests/agent/test_wal_checkpoint_manager.py::TestSqliteErrorLogText -q`
  → every pin passes before and after.

## Completion criteria

- `AC-4`/`AC-6`: the def is absent and the module collects exactly 13, all passing.
- ruff check and format clean on the module.

## Out of Scope

- No retained def is strengthened in this row.
- The sibling module's collected count is not edited or asserted by this row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-145325 | 20261225-145349 | Files: tests/integration/test_robustness_chaos.py Span (341,364) deleted incl. local import os; ruff check + format clean |
| 2 | Add or update tests per Validation plan | Completed | 20261225-145349 | 20261225-145349 | Module: 13 collected/13 passed; 3c3 def absent from collect; TestSqliteErrorLogText pin 3 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-153519 | 20261225-153519 | end-of-batch filtered full suite: 20474 passed, 10 failed (all pre-existing baseline: 7 tests/deploy/, 3 tests/agent/test_tool_runner.py database_unavailable), 1 skipped, 299.96s; gates Pass except check_test_taxonomy (3 pre-existing upstream findings, taxyrule001; changed files clean) |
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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `tests/integration/test_robustness_chaos.py`
