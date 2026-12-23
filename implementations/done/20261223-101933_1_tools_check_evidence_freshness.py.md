## Goal
A `changed:` line of `check` carries `[cited lines touched]` or `[cited lines untouched]` for a file cited only with line numbers (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/check_evidence_freshness.py`.
- Out of scope: `detect_stale_references.py`, `check_procedure_line_citations.py`, the exit code, `record`, and the other categories.

## Assumptions
- Cited line numbers are those at the evidence revision, so they are compared with the old side of the diff hunks.
- The gate `check_evidence_freshness` reads the exit code and the `changed:` prefix only (`rg -n "check_evidence_freshness" tools tests`).
- The exit code stays 1 for a changed file even when its cited lines are untouched.
- Overlap judgment (Step 8b of the Plan): `tools/TOOL_DESCRIPTIONS.md` is shared with the wf001 and wf004 Plans; compatible (different rows).

## Design decisions
- Ranges per path come from the same backticked tokens `cited_paths` reads; `path:N` adds `(N, N)`, `path:N-M` adds `(N, M)`, a token without a suffix marks the path as a whole-file claim (no qualifier).
- One `git diff -U0 <sha> HEAD -- <path>` per changed line-cited file; old-side hunk `-a,b`: for `b > 0` lines `a..a+b-1`; for `b = 0` (pure insertion after line `a`) it touches range `N..M` when `N <= a < M`.
- A file absent at the revision is `touched`.

## Alternatives considered
Rejected: a quote-anchor citation convention checked by the detector (the user narrowed the scope on 2026-12-23).

## Implementation
### Target file
`tools/check_evidence_freshness.py`

### Procedure
Add `cited_ranges` (new), collect them in `main`, pass them to `classify`, store a verdict per changed path in `Freshness`, and append the qualifier in `render`.

### Method
Edit `tools/check_evidence_freshness.py` (module docstring included).

### Details
- `cited_ranges(text, own_path=None) -> dict[str, list[tuple[int, int]] | None]` (`None` = whole-file claim).
- `Freshness` gains `verdicts: dict[str, str]` (default empty; values `touched` / `untouched`).
- `classify(root, sha, paths, also, ranges=None)` fills `verdicts` for each changed path whose ranges are a list; `_hunk_ranges(root, sha, path)` parses `@@ -a,b +c,d @@` headers.
- `render` prints `changed: PATH [cited lines untouched]` when the verdict is `untouched` and `[cited lines touched]` when `touched`; other lines and the summary are unchanged.

### Companion test files
- `tests/tools/test_check_evidence_freshness.py`
  - Procedure: Add cases: a hunk outside the cited range (`untouched`), inside it (`touched`), an insertion inside a range, a path cited with and without a line number (no qualifier), a file created after the revision; the existing tests stay.
  - Validation: `uv run pytest tests/tools/test_check_evidence_freshness.py`: all pass.

## Compatibility considerations
Output of a changed whole-file citation, the exit code, and the summary counts are unchanged; the qualifier is appended after the path.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_evidence_freshness.py tests/tools/test_run_validation_gates.py -k "freshness or evidence"`: all pass.
- `uv run mypy tools/check_evidence_freshness.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: the qualifier is printed as specified; other behavior is unchanged.

## Out of Scope
- `detect_stale_references.py`, `check_procedure_line_citations.py`, the exit code, `record`, and the other categories.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-102244 | 20261223-102244 | Implemented; gates pass |
| 2 | Add or update tests per the companion test file | Completed | 20261223-102244 | 20261223-102244 | Implemented; gates pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-102244 | 20261223-102244 | Implemented; gates pass |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-092902_wf002_procedure-sentence-anchors.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-100336_wf002_procedure-sentence-anchors.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-101933
- **Related target files**: `tools/check_evidence_freshness.py`, `tests/tools/test_check_evidence_freshness.py`
