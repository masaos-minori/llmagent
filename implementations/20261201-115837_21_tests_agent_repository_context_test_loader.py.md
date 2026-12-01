## Goal
Cover the loader's security and atomicity acceptance criteria in a dedicated test module (REQ-002, REQ-005).

## Scope
- New test module under `tests/agent/repository_context/`; `tests/` mirrors `scripts/` per
  `skills/python-test-and-fix/workflow.md` Test structure.
- The module also carries the assertions for rows 7 and 8, which name this file as their test path.
**Release unit**: N/A: not part of a release unit

## Assumptions
- Fixture files are created under the test isolation root built by `tests/conftest.py:59`, so no test writes
  into the repository or the production state paths.
- The no-secret-in-log assertion follows the existing security-test pattern in
  `tests/agent/test_secrets_masker.py`.
- Escape, symlink, and special-file cases are the first cases in the module, per the plan's Risks
  mitigation.

## Design decisions
- Every case asserts whole-candidate rejection: a partial activation would contradict Decision D3, so no
  case asserts a single-source pass through a failing candidate.
- Snapshot stability for an in-progress turn is asserted by holding a reference, swapping, and re-reading
  the held reference.

## Alternatives considered
- Asserting model immutability in a separate `test_models.py`. Rejected by the plan's Step 3a correction:
  the constraints are asserted through the loader path, where a candidate is built and swapped.

## Implementation
### Target file
`tests/agent/repository_context/test_loader.py` (new)

### Procedure
1. Root escape, root-external symlink, special file, unsupported type, and UTF-8 decode error — each
   rejects the whole candidate.
2. Per-file and aggregate limit cases.
3. Secret rejection through `detects_secrets()` (`scripts/agent/secrets_masker.py:58`) and the
   no-secret-in-log assertion.
4. Required-source fatal and optional-source warning cases.
5. Atomic swap success, rollback after a failed candidate, and the in-progress-turn snapshot stability case.
6. The immutability and authority-constraint cases for row 7 entries, and the public-API import boundary
   case for row 8.

### Method
- One test per Decision D3 stage, in stage order, so the fixed validation order is visible in the module
  layout.

### Details
- Use only aggregate values in assertions; no content excerpt appears in an assertion message.

## Compatibility considerations
- New module; no existing test changes.

## Security considerations
- The module asserts that no diagnostic line contains a secret value (`skills/DESIGN.md` No secrets in
  output).

## Rollback considerations
Remove the module; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/repository_context/test_loader.py -v` (Validation plan row 3).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- Every REQ-002 behavior named in the plan's Tests section has a case, and the live snapshot is unchanged
  after a failed reload in the rollback case.

## Out of Scope
- Selector ranking (row 22), framing boundaries (row 23), reload wiring (row 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the six case groups in stage order | Pending | — | — | — |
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
- **Requirement ID**: `REQ-002`, `REQ-005`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `tests/agent/repository_context/test_loader.py`
