## Goal

- Satisfy REQ-003: delete the three `pass` placeholder defs
  (test_non_contiguous_chunk_index_is_validated_by_ingester,
  test_duplicate_chunk_index_is_validated_by_ingester,
  test_11_field_mismatch_rejected_by_ingester) at the measured spans `(956, 963)`,
  `(964, 969)`, `(970, 973)`, so the module collects 91 real defs (was 94, per `AC-4`).

## Scope
**Release unit**: accepted-population counts

## Assumptions

- The spans are measured line ranges including each trailing blank separator; a
  plan-time copy with all three spans deleted ran `91 passed` and passed
  `uv run ruff check` / `uv run ruff format --check`.
- The three real pins already exist: `tests/rag/ingestion/test_ingester.py:1291-1394`
  (`TestGroupValidation`, `14 passed in 0.64s` at plan time); Phase 1 re-runs the pin
  at the implementation HEAD before deletion (`AC-4`).
- Each placeholder's own comment states the validation is an ingester concern, so the
  defs assert nothing against this module's subject.

## Design decisions

- Delete rather than rewrite (the Plan's deletion-vs-rewrite decision): rewriting
  against the ingester would duplicate `test_ingester.py`'s pins.
- The deletion spans sit at `:956-973`, well after the ddlcheck001 insertion point
  (`:781`); the two changes do not overlap and were judged compatible at the plan
  pass.

## Alternatives considered

- Rewrite the three defs against the ingester — rejected: duplicates the existing pins
  at `tests/rag/ingestion/test_ingester.py:1291-1394`.

## Implementation

### Target file
`tests/db/test_create_schema.py` (Modify)

### Procedure

1. Delete lines 970-973 (test_11_field_mismatch_rejected_by_ingester plus trailing
   blank separator).
2. Delete lines 964-969 (test_duplicate_chunk_index_is_validated_by_ingester plus
   trailing blank separator).
3. Delete lines 956-963 (test_non_contiguous_chunk_index_is_validated_by_ingester
   plus trailing blank separator).
4. Run the module and confirm the collected count (see Validation plan).

### Method

Line-range deletion applied bottom-up (970 first, then 964, then 956); no other edit.

### Details

After the deletions the module collects 91 defs (was 94). The
`# ── timestamp defaults ──` section header that follows the spans stays in place.

## Compatibility considerations

- `tools/compat_exceptions.toml:96` (`create-schema-absence-test`):
  `tools/check_compat_shims.py` tolerates a missing manifest path and no test asserts a
  def count or a collected total, so the deleted placeholders leave the entry unaffected
  (the Plan's pinned-counts check).
- The ddlcheck001 procedure doc inserts new defs at `:781`, before the deletion spans;
  the two changes are independent.

## Security considerations

N/A: the deletions remove test-only placeholders; no production module, config, or schema file is touched.

## Rollback considerations

`git checkout -- tests/db/test_create_schema.py` restores the module. The deletions
land alone in their own commit (`AC-13`).

## Validation plan

- `uv run pytest tests/db/test_create_schema.py -q` → 91 collected, 91 passed
  (baseline: 94 collected/`94 passed` at the plan-time HEAD; the plan-time copy with the
  three spans deleted ran `91 passed`).
- Counterpart pin re-run in Phase 1 and after the deletion:
  `uv run pytest tests/rag/ingestion/test_ingester.py::TestGroupValidation -q` →
  every pin passes before and after (`14 passed` at plan time).
- `uv run ruff check tests/db/test_create_schema.py` and
  `uv run ruff format --check tests/db/test_create_schema.py` → clean.

## Completion criteria

- `AC-1`/`AC-3`: the three placeholder defs are absent from `--collect-only` output.
- `AC-4`: the module collects exactly 91 and all 91 pass.
- ruff check and format clean on the module.

## Out of Scope

- No retained def is strengthened in this row.
- The ddlcheck001 insertion is a separate plan's change and is not part of this row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-145245 | 20261225-145259 | Files: tests/db/test_create_schema.py Spans (970,973) (964,969) (956,963) deleted bottom-up; ruff check + format clean |
| 2 | Add or update tests per Validation plan | Completed | 20261225-145259 | 20261225-145259 | Module: 91 collected/91 passed; placeholders absent from collect; TestGroupValidation pin 14 passed |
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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `tests/db/test_create_schema.py`
