## Goal
- Pin the shared parser's new contract: the `Reason for Modification` cell resolves through the header name and through
  the template position 2 fallback (REQ-001, REQ-007; AC-1, AC-5, AC-6).

## Scope
**Release unit**: red tests, shared field, and option

- In scope: `tests/tools/test_workitem_markdown.py` — the reason-cell test and the header-less fallback case.
- Out of scope: the 38 existing tests (re-counted at HEAD `fab008110`; 34 at the recorded revision), the corpus test at
  line 286, and the shared-base implementation (row 1).

## Assumptions
- `test_target_rows_reads_paths_cells_and_sequence` at lines 195-203 asserts the three exposed cells and nothing else,
  so the new assertions extend it or form a new test without changing its existing assertions.
- `test_target_rows_falls_back_to_template_positions_without_header_names` at line 226 is the header-less case; its
  fixture table gains the reason column position so the fallback is asserted, and the no-reason-cell case asserts the
  empty-string default.
- The tests use the module's `tmp_path` fixture pattern and a monkeypatched `ROOT_DIR`, not the live `plans/` tree.
- The test is red before row 1 lands because `TargetRow` has no reason field; the red result is recorded with the
  command and the exit code.

## Design decisions
- Assert both paths — named header and template fallback — in one test group, since the Plan's contract is the pair and
  a wrong fallback would otherwise pass the named-header case alone.

## Alternatives considered
- Asserting only the named-header case: rejected, the Plan's risk section names the fallback as the failure mode the
  test exists for.

## Implementation
### Target file
`tests/tools/test_workitem_markdown.py`

### Procedure
- Add `test_target_rows_exposes_the_reason_cell` (new): a table with the template header order, asserting the cell the
  parser returns for a row, and asserting the empty-string default for a row without that cell.
- Extend `test_target_rows_falls_back_to_template_positions_without_header_names` to assert the reason column resolves
  to template position 2 when the header carries no name, and to assert that a differently named header wins over the
  template position.
- Keep every existing assertion unchanged, including the corpus test at line 286.

### Method
- One fixture table per case, following the file's existing helper style.

### Details
- The recorded red run is `uv run pytest tests/tools/test_workitem_markdown.py` before row 1 lands.

## Compatibility considerations
- The file is a `target_rows()` consumer of itself through its assertions; the added field must not change the existing
  assertions, which is what AC-5 confirms.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- Revert the commit; the tests return to the red state.

## Validation plan
- `uv run pytest tests/tools/test_workitem_markdown.py` — red before row 1, green after it
- Mutation check: revert the `TargetRow` field and confirm this test fails
- `uv run ruff check tests/tools/test_workitem_markdown.py`, `uv run mypy tests/tools/test_workitem_markdown.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The reason-cell test and the header-less fallback case exist, are red before row 1 and green after it, and the 38
  existing tests still pass.

## Out of Scope
- The shared-base implementation and the overlap tool's print path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the reason-cell test and the header-less fallback assertions, record the red results | Completed | 2026-12-13 | 2026-12-13 | Red run: `uv run pytest tests/tools/test_workitem_markdown.py -q` exit 1, 2 failed (`AttributeError: 'TargetRow' object has no attribute 'reason'`), 37 passed |
| 2 | Re-run the module after row 1 lands and run the mutation check | Completed | 2026-12-13 | 2026-12-13 | Green: 39 passed; mutation (reason cell removed from the construction) -> only these two tests fail |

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
- **Requirement ID**: `REQ-001` (the exposed cell pinned by the test), `REQ-007` (red-before/green-after tests)
- **Source issue**: issues/20261211-104225_ovlap001_show-overlap-row-details.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-192638_ovlap001_show-overlap-row-details.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-020357
- **Related target files**: `tests/tools/test_workitem_markdown.py`
