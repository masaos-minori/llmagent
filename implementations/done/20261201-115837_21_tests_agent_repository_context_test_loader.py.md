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
  - Correction (Step 3a, 2026-12-01): the module uses pytest's per-test `tmp_path` as the root argument instead
    of the session isolation root, for the reason recorded in Implementation Details. The same guarantee holds:
    nothing is written under the repository or `/opt/llm`.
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
`tests/agent/repository_context/test_loader.py` — created by this cycle (declared new at plan freeze, so the
`(new)` marker is dropped now that the file exists; `tools/detect_stale_references.py` reads the marker as
the procedure's premise and reports `new_target_exists` once the file is present)

### Procedure
1. Root escape, root-external symlink, special file, unsupported type, and UTF-8 decode error — each
   rejects the whole candidate.
   - Correction (Step 3a, 2026-12-01): the group is preceded by the stage 1 shape cases (empty path, negative
     `max_chars`), which the Method's "one test per stage, in stage order" requires and the original list did not
     name. A case for a symlink that stays inside the root was added beside the root-external one, because the
     loader rejects a symlink fail-closed on its own, so confinement alone is not the rule being pinned.
2. Per-file and aggregate limit cases.
   - Correction (Step 3a, 2026-12-01): a zero-limit case was added, since 0 means not configured (row 2) and the
     group otherwise pins only the rejection half of the rule.
3. Secret rejection through `detects_secrets()` (`scripts/agent/secrets_masker.py:58`) and the
   no-secret-in-log assertion.
   - Correction (Step 3a, 2026-12-01): the log assertion is one case that combines a rejection and a log line in
     the same candidate (a passing entry, a missing optional entry that logs, a secret entry that rejects), so
     the case checks both that the failure message names the configured key and that no log record carries the
     secret value or the configured path.
4. Required-source fatal and optional-source warning cases.
5. Atomic swap success, rollback after a failed candidate, and the in-progress-turn snapshot stability case.
   - Correction (Step 3a, 2026-12-01): the rollback case follows the caller pattern the loader documents, that a
     failed build never reaches the swap, so it asserts the held live reference is unchanged after a failing
     candidate rather than asserting a rollback step inside the package.
6. The immutability and authority-constraint cases for row 7 entries, and the public-API import boundary
   case for row 8.
   - Correction (Step 3a, 2026-12-01): the authority case asserts through the validator that owns the approved
     set (`scripts/agent/services/config_validators.py:495`), because the models check shape only; the loader
     case that carries a validated authority onto the entry and the section is added beside it. The boundary
     cases are AST scans marked `repo_scan` per the pytest marker rule, one for consumers reaching the package
     only through its public API and one for the package not importing `agent.commands` or `agent.services`
     (Decision D1).

### Method
- One test per Decision D3 stage, in stage order, so the fixed validation order is visible in the module
  layout.
  - Note (2026-12-01): the module layout is one class per stage in stage order, with the row 7 and row 8 groups
    at the end.

### Details
- Use only aggregate values in assertions; no content excerpt appears in an assertion message.
  - Note (2026-12-01): the only value an assertion compares is a configured path or entry index, which is the
    key the message names, not content.

- Correction (Step 3a, 2026-12-01): fixtures are written under pytest's per-test `tmp_path`, not under the
  session isolation root at `tests/conftest.py:59`. `build_candidate` takes the root as an argument, so a
  per-test root keeps the confinement assertion local to the case and still writes nothing into the
  repository or the production state paths. The module carries `pytestmark = pytest.mark.contract` with the
  REQ citation, as `check_test_taxonomy.py` requires for `tests/agent`.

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
| 1 | Add the six case groups in stage order | Completed | 20261201-163813 | 20261201-163813 | 27 cases in eight stage-order groups plus the row 7 and row 8 groups; corrections recorded in the procedure |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | targeted run 27 passed; fast gates pass except the stale-manifest gate; full run and diff-cover are the end-of-batch step Batch-end run: the module runs 27 cases including the repo_scan boundary cases when executed directly. Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 3 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | — | — | N/A: no docs/ row in this Plan (amem009 owns it) |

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
