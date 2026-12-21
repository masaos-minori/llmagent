## Goal

- Extend `tests/tools/test_detect_stale_references.py` with the five regression tests that pin the single-line patterns, the length guard, the not-found guards, and the preserved missing-path behavior (Plan REQ-003, REQ-004, AC-001..AC-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: the companion file exists with 140 test definitions grouped into test classes; it imports `main` and `_load_scoped_source` from the tool and already asserts `source_missing` kinds in existing cases.
- The overlap report for this Plan finds no shared target file (`tools/check_plan_target_overlaps.py` run at Step 2 of this cycle).
- Scratch documents for the tool itself live under `/tmp/opencode` only; the unit tests build fixture text in `tmp_path`, never in the repository tree.

## Design decisions

- Pin the pattern fix at both levels available to unit code: documents driven through `main` (end-to-end finding and exit code) and direct regex calls for the scoped pattern, because a document fixture cannot isolate the `:234` capture from the rest of the pipeline (Plan Tests item 3).
- Build the unusable-name fixtures as strings (`main` with a written scratch procedure file under `tmp_path`, or direct calls), matching the file's existing class-grouped `tmp_path` style; no real long-name file is ever created on disk (Plan REQ-002 pins the absence of the probe, not a filesystem effect).

## Alternatives considered

- Assert "no filesystem probe" by monkeypatching `Path.exists` globally: rejected — brittle across the whole tool pipeline; the shortened `source_missing` detail is only produced by the guard branch, so asserting the detail pins the no-probe path (the Plan Design places the guard before any probe).

## Implementation
### Target file
`tests/tools/test_detect_stale_references.py`

### Procedure
1. Cross-line pairing test (AC-001): write a scratch procedure file under `tmp_path` with a `### Target file` section naming an existing file, plus a line shaped as a backticked phrase followed by a slash and a later line opening a new backticked span (the Issue's misfire shape). Run `main` on it and assert exit 0 with no mismatch.
2. Long-name guard test (AC-002): write a scratch procedure file whose only backticked absolute-path token is a single-line path whose final component is 300 bytes long. Run `main` and assert exactly one `source_missing` mismatch whose detail contains the first 40 characters of that name plus an ellipsis marker, and that no exception escapes.
3. Scoped-symbol span test (Tests item 3): call the scoped-path regex directly (the tool's `_SCOPED_PATH_RE`) on text where the section suffix would cross a line break and assert no match; include a single-line scoped citation in the same text and assert it still matches, pinning the preserved shape (REQ-003).
4. Preserved missing-path test (AC-003): assert a genuine single-line path citation that does not exist still produces a `source_missing` mismatch with exit 1 through the existing `main`-driven fixtures.
5. Not-found guard test (Tests item 5): call `_load_scoped_source` with a name containing a NUL character and with an absolute-style garbage name, each with a fresh cache dict, and assert the return value is None (not-found) rather than a propagated `ValueError` or `OSError`.

### Method
- Group the new cases in a new test class named after the behavior set, following the file's existing class-per-behavior layout; keep each test name descriptive of the shape it pins.
- Reuse the file's existing scratch-file writing helpers for procedure fixtures where they exist; otherwise write two-line strings with the file-write idiom already used in the file.

### Details
- Exit codes asserted are the tool's current contract: 0 clean, 1 stale (REQ-003).
- The 300-byte fixture name is built by multiplication of a short repeated token so the literal stays small; the assertion trims expectations to the first 40 characters plus the ellipsis marker.
- The scoped regex to import is `_SCOPED_PATH_RE` from `tools/detect_stale_references.py` (defined at line 234); add it to the existing import block from that module.

## Compatibility considerations

- All 140 existing test definitions must pass unchanged (AC-003); the new import and class are additive only.
- Tests never create over-long names on disk, so they run on any filesystem.

## Security considerations

- N/A: test additions only; no production repository, services, or secrets are touched.

## Rollback considerations

- `git revert` of the implementing commit removes the new class and import line.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tests/tools/test_detect_stale_references.py` | Unit | `uv run pytest tests/tools/test_detect_stale_references.py -m "not integration and not production_paths_allowed"` | All 140 existing tests plus the 5 new ones pass (AC-003, AC-004) |

## Completion criteria

- The five new tests pass alongside the unmodified existing suite, pinning AC-001, AC-002, AC-003, and the not-found guard behavior (Plan Tests).

## Out of Scope

- The tool changes themselves (the tool row document). The scratch reproduction runs under `/tmp/opencode` (manual, in the tool row document's Validation plan). The REQ-005 copy-scan record (Plan document verification).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261221-153024 | 20261221-153024 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261221-153024 | 20261221-153024 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-153024 | 20261221-153024 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | No documentation in scope for the tests row |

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
- **Requirement ID**: REQ-003 (preserved behavior pinned by tests), REQ-004 (companion tests under the validation gates)
- **Source issue**: issues/20261220-122354_stalebt001_stale-backtick-span.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-074945_stalebt001_stale-backtick-span.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-113921
- **Related target files**: `tests/tools/test_detect_stale_references.py`
