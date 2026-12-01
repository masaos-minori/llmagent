## Goal
Assert that the new keys are classified as a reloadable section through the registry (REQ-004, REQ-005).

## Scope
- Extend the section-classification test in `tests/agent/services/test_config_reload.py`.
- No production code change in this row.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The test that asserts classification per section is the class at
  `tests/agent/services/test_config_reload.py:1010`, and its expected set is built from the registry entries
  (`tests/agent/services/test_config_reload.py:1097`), so adding `repository_context` to the expected set is
  the only change.
- The per-entry `field_type` and `allow_empty` pins are asserted in
  `tests/agent/services/test_config_reload_parity.py`, which is row 3's Related Tests file and not a target
  row, so its pins are added by row 3's test step.

## Design decisions
- The case asserts membership in the expected set rather than a registry length, matching the file's
  existing shape (the plan's Predictable fallout check confirms no pinned count).

## Alternatives considered
- Asserting classification through the reload transaction test. Rejected: that file is row 13's test path
  and asserts the commit step, not the classification.

## Implementation
### Target file
`tests/agent/services/test_config_reload.py`

### Procedure
1. Add `repository_context` to the expected section set in the classification test at
   `tests/agent/services/test_config_reload.py:1010`.
2. Add the case that the new keys classify as hot-reloadable, using the file's existing entry-iteration
   shape (`tests/agent/services/test_config_reload.py:1097`).

### Method
- Keep the change inside the existing class rather than adding a new class, so the expected-set assertion
  stays in one place.

### Details
- No existing assertion changes; the new section joins the same expected set.

## Compatibility considerations
- Additive; the pinned registry and command tests keep passing (Validation plan row 7).

## Security considerations
N/A: no content or path is involved.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/services/test_config_reload_classification.py tests/agent/services/test_config_reload_parity.py -v`
  (Validation plan row 2), plus `uv run pytest tests/agent/services/test_config_reload.py -v` for this file.
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- `repository_context` appears in the classification test's expected set and the new keys classify as
  hot-reloadable.

## Out of Scope
- The registry entries themselves (row 3), the reload commit step (row 13), the parity pins (row 3's test
  step).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `repository_context` to the classification test's expected set | Pending | — | — | — |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 3 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `tests/agent/services/test_config_reload.py`
