## Goal

Add regression coverage to `tests/tools/test_check_plan_citations.py` for the two behaviors row 1 adds
to `tools/check_plan_citations.py`: a `.sh` citation is now checked (REQ-001) and a range citation whose
end line is past the end of the file is reported (REQ-002), while the existing success and failure
expectations stay green.

## Scope
**Release unit**: N/A: not part of a release unit

Modifies only `tests/tools/test_check_plan_citations.py`. This row owns the test step for the Plan; row 1
(`tools/check_plan_citations.py`) lists this module in its `Test Files` column but contains no test
procedure, so the assertions live here (Plan `Implementation Target Files`, rows 1 and 2).

## Assumptions
- `tools/` tests may import any other `scripts/` module (Plan Design, architecture analysis), and this
  module already imports `check_plan_citations`, so no new import layer is needed.
- The exact finding label row 1 prints for the end-of-range case (`PAST END`) is the wording this row
  asserts; if row 1 lands a different label, this row's assertion follows the landed tool, not the other
  way round (Plan Design `D2`).

## Design decisions
- Build each case from a temporary cited file written inside the test (fixture), so the new cases do not
  depend on repository line counts that drift over time.
- Keep one assertion per failure class (`MISSING FILE`, start-past-EOF `OUT OF RANGE`, end-past-EOF) and
  one for the URL non-match, matching the Plan's four acceptance criteria.

## Alternatives considered
- Assert against a real repository file such as `deploy/start_agent.sh:309`: rejected — the cited line
  count changes when the deployment script changes, which is the drift class `rules/citation-drift.md`
  documents.
- Fold the new cases into the existing parametrized test: rejected — the end-of-range case needs a
  different fixture shape (a file shorter than the cited range) than the existing cases.

## Implementation
### Target file
`tests/tools/test_check_plan_citations.py`

### Procedure
1. Add a case asserting a valid `.sh` citation prints the cited line and the process exits 0 (AC-1).
2. Add a case asserting an out-of-range `.sh` citation exits `EXIT_FINDINGS` and names the citation
   (AC-1).
3. Add a case asserting `path:N-M` with `M` past the end of the cited file exits `EXIT_FINDINGS` and
   names the citation, and a case asserting the start-past-EOF wording is still `OUT OF RANGE` (AC-2).
4. Add a case asserting `http://192.168.11.228` with port `8080` in the checked document produces neither a
   printed citation nor a non-zero exit (AC-2).
5. Leave the existing cases unchanged: they are the regression baseline for AC-4's unchanged tool output.

### Method
- Follow the module's existing shape: write the citing document and the cited file under a tmp path, call
  `check_plan_citations.main([str(doc), "--root", str(root)])`, and assert on the captured exit code and
  on the captured stdout (the tool prints findings to stdout; the usage error path prints to stderr).
- Reuse the module's existing helper or fixture for the repository root; do not add a second root
  builder.
- Cite the new cases with the Plan's acceptance IDs in the test names (for example
  `test_sh_citation_in_range_exits_zero_ac1` (new)) so the failure message names the criterion.

### Details
- The end-of-range fixture: cited file of N lines, citation `<path>:1-(N+1)`. Assert the finding text
  contains the literal `<path>:1-(N+1)` citation and the exit code is `EXIT_FINDINGS`.
- The start-past-EOF fixture: citation `path:(N+1)`; assert the literal `OUT OF RANGE` label is present,
  which is the wording row 1 must keep byte-identical.
- The URL case: put `http://192.168.11.228` with port `8080` in the citing document body and assert exit 0
  with no printed citation line.
- Assert the in-range printed header format `--- {path}:{start}-{stop} ({len(lines)} lines total)` for at
  least one case, which is the format Plan AC-4 compares byte-for-byte.

## Compatibility considerations
- Only this test module's expectations change; no production caller and no public API changes.
- The new cases fail until row 1 lands. Land row 1 and this row in the same change set so the suite is
  never red in the repository (`compute_plan_dependency_order.py` reports no gate for this Plan, so the
  ordering is a discipline of this change set, not a tool-enforced gate).

## Security considerations
- No new trust boundary: fixtures are written under pytest's tmp paths inside the repository root copy
  used as `--root`.

## Rollback considerations
- Revert this file's commit. The cases are additive, so no existing assertion is lost by a revert.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/tools/test_check_plan_citations.py -q` | all cases green with row 1 landed |
| 2 | `uv run pytest tests/tools/test_check_plan_citations.py -q` before landing row 1 | only the new cases fail, with the failure output naming AC-1/AC-2 |
| 3 | `uv run ruff format tests/tools/test_check_plan_citations.py && uv run ruff check tests/tools/test_check_plan_citations.py` | clean |
| 4 | `uv run mypy tests/tools/test_check_plan_citations.py` | no findings |
| 5 | `uv run pytest tests/ -n logical --cov=scripts --cov-report=term-missing -m "not integration and not production_paths_allowed and not repo_scan"` | pass, coverage floor met |

## Completion criteria
- The four new cases exist and pass: in-range `.sh`, out-of-range `.sh`, end-of-range finding, URL
  non-match (AC-1, AC-2).
- The start-past-EOF case still asserts the literal `OUT OF RANGE` label (AC-2).
- Every previously passing case in this module still passes (AC-4).
- The full suite passes with the coverage floor met (Plan Validation Quality).

## Out of Scope
- Tests for `tools/check_procedure_line_citations.py`.
- Bare file-name citation resolution (Plan `UNK-01`).
- Any change to `tools/check_plan_citations.py` itself (Plan row 1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the in-range and out-of-range `.sh` cases | Completed | 20261212-184157 | 20261212-184220 | REQ-001, AC-1 Step 2/3a: stale check clean; evidence freshness re-verified for the moved issue path (no test dependency) and the uncommitted tool change (landed in procedure 01); Files: tests/tools/test_check_plan_citations.py Files: tests/tools/test_check_plan_citations.py (8 cases added: sh/yml/txt in range, sh out of range, range end past EOF, range ending at EOF, start past EOF label, host:port non-match); mutation check: against the pre-change tool the 5 new-behavior cases fail and the 10 others pass; ruff/mypy clean; targeted 15 passed |
| 2 | Add the end-of-range and start-past-EOF cases | Completed | — | 20261212-184220 | REQ-002, AC-2 Files: tests/tools/test_check_plan_citations.py (8 cases added: sh/yml/txt in range, sh out of range, range end past EOF, range ending at EOF, start past EOF label, host:port non-match); mutation check: against the pre-change tool the 5 new-behavior cases fail and the 10 others pass; ruff/mypy clean; targeted 15 passed |
| 3 | Add the `http://host:port` non-match case | Completed | — | 20261212-184220 | REQ-002, AC-2 Files: tests/tools/test_check_plan_citations.py (8 cases added: sh/yml/txt in range, sh out of range, range end past EOF, range ending at EOF, start past EOF label, host:port non-match); mutation check: against the pre-change tool the 5 new-behavior cases fail and the 10 others pass; ruff/mypy clean; targeted 15 passed |
| 4 | Run the validation sequence (`rules/toolchain.md`) including the full suite with coverage | Completed | 20261212-184220 | 20261212-185220 | Step 3e gates passed; Validation plan step 2 run as a mutation check against the pre-change tool copy; awaiting the end-of-batch full suite with coverage. Docs: N/A: no docs/00_index.md task-scope mapping for a tools test End-of-batch full suite: 19388 passed, 22 failed (21 baselined, 1 host-dependent audit restore test tracked by the testfail001 Plan; none in this batch's files); coverage N/A: no file under scripts/ changed |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004` (regression suite stays green)
- **Source issue**: `issues/20261211-104231_issuecite001_check-issue-citations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-212410_issuecite001_check-issue-citations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-213915
- **Related target files**: `tests/tools/test_check_plan_citations.py`
