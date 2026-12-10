## Goal

- Pin that `check_drift` does not raise for a domain absent from `MANIFESTS_BY_DOMAIN`: `check_drift(["rag"])` returns a list (REQ-002), and the pin fails without the fix (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one added test in `TestCheckDrift` of `tests/tools/test_generate_reference_table.py`.
- Out of scope: every other test in the module; the code change itself, which is `implementations/20261210-191817_01_tools_generate_reference_table.py.md`.

## Assumptions

- The pin documents library behavior, not the CLI path: the user-facing rejection is the parser guard, so this test asserts the list return, not an exit code.
- Re-verified in this cycle (Step 3a): `TestCheckDrift` is at `:491`; its existing `check_drift` calls use `deployment`, except `test_live_docs_have_no_drift` (`:499-502`), which calls `check_drift(list(DOMAIN_DOCS))` — unaffected because `rag` stays absent from `DOMAIN_DOCS` (AC-3); the module already imports `tools.generate_reference_table as grt`, so no new import is needed.
- `check_drift(["rag"])` returns `[]` because `check_manifest_drift([])` contributes nothing and `DOMAIN_DOCS.get("rag")` is `None`, so the loop continues before the `DOMAIN_GUARDS` subscript.

## Design decisions

- Assert equality with `[]` rather than membership, matching the assertion style of the surrounding tests in `TestCheckDrift`.

## Alternatives considered

- `N/A: single test, no design decision of its own.`

## Implementation
### Target file
`tests/tools/test_generate_reference_table.py`

### Procedure

1. In `TestCheckDrift` (`:491`), add a test that calls `grt.check_drift(["rag"])` and asserts the result is `[]`.

### Method

- One test method, no fixture: an unmanifested domain needs no synthetic repo, since the lookup must not raise before any manifest is read.

### Details

- Name the test for the behavior it pins (an unmanifested domain returns an empty drift list rather than raising).
- Keep the class's docstring claim true: the class covers `--check` drift semantics, and this test adds the unmanifested-domain case.

## Compatibility considerations

- Existing assertions in the class are unchanged; the module is also read by `tools/check_workitem_traceability.py` as impact evidence for `TestCheckDrift::test_live_docs_have_no_drift`, which is unaffected.

## Security considerations

- `N/A: test-only change.`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Targeted module | `uv run pytest tests/tools/test_generate_reference_table.py -q` | all pass, the new test included |
| Mutation | remove the `.get(domain, ())` change in `check_drift`, run the new test | fails with `KeyError: 'rag'`, then restore |
| Gates | `uv run python tools/run_validation_gates.py --full` | pass |

## Completion criteria

- The new test fails before the code change and passes after it (AC-5), and `check_drift(["rag"])` returns a list without raising (AC-2).

## Out of Scope

- `tools/generate_reference_table.py` is not modified by this document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `check_drift(["rag"])` pin in `TestCheckDrift` | Completed | 20261210-212449 | 20261210-212449 | Files: tests/tools/test_generate_reference_table.py; added TestCheckDrift::test_unmanifested_domain_returns_an_empty_list at the end of the class, no new import |
| 2 | Run the module tests, the mutation check, and the gates | Completed | 20261210-212449 | 20261210-212449 | module 34 passed (new test included); mutation: reverted .get(domain, ()) to [domain] -> the new test fails with KeyError: 'rag' (AC-5), restored and re-passed; fast gates pass; single full-suite run is the end-of-batch run |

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
- **Requirement ID**: `REQ-002` (non-raising manifest lookup), `REQ-004` (behavior pinned by a test that fails without the fix)
- **Source issue**: issues/20261210-070304_ci002_reference-table-check-type-rag-keyerror.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-092043_ci002_reference-table-check-type-rag-keyerror.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-191817
- **Related target files**: `tests/tools/test_generate_reference_table.py`
