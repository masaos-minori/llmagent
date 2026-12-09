## Goal
Update the ADR-cited capacity-refusal pin so the refusal is reported through the run summary instead of
a bare `None`.

## Scope
**Release unit**: summary and exit code with the routing result

- Test-only row (REQ-001, REQ-005, AC-1): the pin at `tests/integration/test_capacity_policy_invariant.py:258`
  changes; the log assertions and the no-write assertion stay.

## Assumptions
- `ingest_all(capacity=...)` returns `IngestionRunSummary` (new) with zero counters when the store is
  critical, matching row 1; the pin reads the summary instead of `is None`.
- The ADR citation (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:340,365`) names the
  test file, not the return shape, so the ADR text needs no change (Plan Risks mitigation).
- The invariant claim stays observable: a critical store is still not reported as normally available, and
  the refusal is still recorded through the log assertions (`:259-261`).

## Design decisions
- Assert the summary's zero counters plus the existing log assertions, so the invariant is pinned at both
  the object level and the reporting level.

## Alternatives considered
N/A: pin update confined to one assertion, no design decision of its own.

## Implementation
### Target file
`tests/integration/test_capacity_policy_invariant.py`
### Procedure
- Replace `assert ingester.ingest_all(capacity=collector.tracker) is None` at `tests/integration/test_capacity_policy_invariant.py:258`
  with a read of the returned summary: no processed groups, no routing failure, and the verification state
  not run.
- Keep the `refused` and level assertions (`:259-261`), the comment at `:262-263`, and the assertion that
  nothing was written (`:264`).
### Method
- No fixture or tracker change; the capacity tracker is still passed as an argument.
### Details
- This pin is the only assertion in the file that reads `ingest_all()`'s return value.
- Step 3a verification finding (20261209): the comment at `:262-263` states that no report is returned,
  which contradicts the summary this row introduces, so the comment is rewritten to describe the refusal
  through the summary's zero counters; the invariant claim the comment carries is unchanged.

## Compatibility considerations
N/A: test-only change; the ADR cites the file, not the shape.

## Security considerations
N/A: tests only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/integration/test_capacity_policy_invariant.py`
- `uv run ruff format tests/integration/test_capacity_policy_invariant.py`; `uv run ruff check tests/integration/test_capacity_policy_invariant.py`; `uv run mypy tests/integration/test_capacity_policy_invariant.py`

## Completion criteria
- The refusal is observable through the summary with zero counters, the log assertions still pass, and no
  DB row or file is written for a refused run (AC-1, AC-4).

## Out of Scope
- The exit-code value for a refused run, which this pin does not assert.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the capacity-refusal pin to read the summary | Completed | 20261209-144014 | 20261209-144014 | plan step 3; the refusal is read through the summary (zero counters, verification not run); the comment that claimed no report is returned was rewritten as a Step 3a finding |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261209-144014 | 20261209-144014 | plan step 4; 7 passed; gates pass (ruff, mypy, validation gates); end-of-batch full suite 18623 passed 4 skipped, diff-cover 93% |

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
- **Requirement ID**: REQ-001 (summary replaces the bare `None` refusal shape), REQ-005 (test coverage)
- **Source issue**: `issues/20261125-093152_ragrem007_rag-ingest-exit-routing.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-021943_ragrem007_rag-ingest-exit-routing.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-125833
- **Related target files**: `tests/integration/test_capacity_policy_invariant.py`
