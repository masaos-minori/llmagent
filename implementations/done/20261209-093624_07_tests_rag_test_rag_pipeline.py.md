## Goal

Update the pinned `sanitize_document_full` audit-trail assertions so they observe named categories and
per-category counts instead of raw pattern values (REQ-004, REQ-006, AC-3, AC-4).

## Scope
**Release unit**: Refiner output boundary with the detection shape

## Assumptions

- The pins at `tests/rag/test_rag_pipeline.py:113-117` (non-empty trail) and `:119-123` (empty trail)
  assert non-empty/empty, not a specific pattern value, so this row adds category and count assertions
  rather than replacing an existing value pin.
- This file is also a target row of `plans/done/20261206-201136_ragrem004_rag-pipeline-outcomes.md`; that
  plan is archived and its outcome pins are already in the file, so this row adds on top of them.

## Design decisions

- Assert the category names produced by `scripts/rag/utils.py` (plan row 4) through the returned
  `SanitizeResult`, keeping the existing empty-trail pin unchanged as a control case.
- Keep the assertions value-based (the actual category names), so the test fails if the category naming
  regresses to raw pattern strings.

## Alternatives considered

- Leave the pins as-is and assert only non-emptiness: rejected by REQ-006, the audit shape is what AC-3
  and AC-4 require to be observable.

## Implementation

### Target file
`tests/rag/test_rag_pipeline.py`

### Procedure

Extend the `sanitize_document_full` test block (`tests/rag/test_rag_pipeline.py:113-123`) to assert the
named category list and the per-category counts, including a case where one category matches twice.

### Method

Build input text containing one injection pattern occurrence and one boundary marker, call
`sanitize_document_full`, and compare `patterns_detected` and `counts` against the expected named
categories.

### Details

- Expected category names come from `scripts/rag/utils.py`'s `_INJECTION_PATTERNS` name pairs; reference
  the names, not the regex source strings.
- Add a multi-occurrence case to prove `counts` reflects occurrences (the current behavior records each
  pattern once).
- Keep the existing empty-trail assertion (`:119-123`) as the negative control.

## Compatibility considerations

- This is the only test that reads `patterns_detected` today; the documentation claims for the field set
  are plan rows 13, 14.
- The outcome-plan pins in this file (`derive_outcome` behavior) are unaffected.

## Security considerations

- The test must assert that no matched document text appears in the audit trail (AC-3).

## Rollback considerations

- Test-only; reverting this file while `scripts/rag/utils.py` reports categories makes the assertions fail,
  which is the intended signal. Roll back with the release unit.

## Validation plan

- `uv run pytest tests/rag/test_rag_pipeline.py`.
- Mutation check: replace the category name with `pattern.pattern` in `scripts/rag/utils.py` and confirm
  this test fails (AC-3, AC-4).
- Gates for this path per `rules/toolchain.md`.

## Completion criteria

- The test observes both the named categories and the counts, and the empty-trail control still passes.

## Out of Scope

- Multilingual and Unicode sanitization cases, which belong to `tests/rag/test_rag_utils.py` (plan row 8,
  companion of plan row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-110211 | 20261209-110211 | Plan step 3, table row 7. The audit-trail pins now assert named categories and per-category counts; the empty-trail pin stays as the shape baseline. Files: tests/rag/test_rag_pipeline.py. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-110211 | 20261209-110211 | This document's target is the test file itself; tests/rag/test_rag_pipeline.py passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-110211 | 20261209-110211 | Mutation check caught (category name replaced with `pattern.pattern` fails the pins). Gates clean; end-of-batch full suite recorded on the plan row 4. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: test-only row. |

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
- **Requirement ID**: `REQ-004` (detection recorded by named category and count, no document text); `REQ-006` (tests cover each rejection class)
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-203143_ragrem005_rag-rerank-context-trust.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093624
- **Related target files**: `tests/rag/test_rag_pipeline.py`
