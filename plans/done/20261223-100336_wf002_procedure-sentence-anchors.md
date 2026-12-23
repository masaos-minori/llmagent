## Goal
- `check_evidence_freshness.py check` states, for a changed file that the document cites with line numbers, whether the change since the evidence revision touches a cited line range, so a change outside the cited lines is distinguishable without manual judgment.

## Priority
Medium

## Scope
- **In-Scope**: A qualifier on the `changed` line of `tools/check_evidence_freshness.py check` for files cited with `path:LINE` or `path:LINE-LINE`; its tests; the catalog row.
- **Out-of-Scope**: A sentence-quote citation form; changes to `tools/detect_stale_references.py` and `tools/check_procedure_line_citations.py`; the exit code, the `uncommitted` and `unrecorded` categories, and `record`; rewriting archived documents; the governance plans on stale line citations and Needs-Confirmation line validation.
- **Dependencies**: N/A: none

## Background
During batch `20261222-200149` a flag on `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` (cited at `:105`) had to be judged by hand: the file had changed since the evidence revision, in the `:99` bullet. Verification on 2026-12-23 shows the flag came from `tools/check_evidence_freshness.py`, which reports a cited file as `changed` when any commit touched it (`git diff --name-only <revision> HEAD`), and strips the `:LINE` suffix in `cited_paths`; the archived procedure `implementations/done/20261222-200149_07_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md` (line 10) names "the freshness tool" as the source. `tools/detect_stale_references.py` checks `line_out_of_bounds` only, and `path:N` drift is already judged by `tools/check_procedure_line_citations.py`. The original issue proposed a quote-anchor convention for the detector; the user narrowed the work to the freshness false positive on 2026-12-23.

## Problem
The freshness check is file-level, so a change in an unrelated part of a cited file raises the same flag as a change to the cited lines, and the writer must judge each case by hand.

## Reason for Change
The manual judgment was paid in this batch and recurs whenever a cited file is also edited elsewhere (for example by a sibling procedure).

## Implementation Intent
For each changed file, read the old-side hunk ranges of `git diff -U0 <revision> HEAD -- <path>` and compare them with the cited ranges of that file; print `[cited lines untouched]` or `[cited lines touched]` after the path. A file cited anywhere without a line number is a whole-file claim and gets no qualifier.

## Requirements
- `REQ-001`: For a changed file cited only with line numbers, the `changed:` line ends with `[cited lines touched]` when a diff hunk of the revision-to-HEAD diff overlaps a cited range and with `[cited lines untouched]` otherwise.
- `REQ-002`: A file cited at least once without a line number, a file absent at the revision, and a deleted file get no `untouched` verdict (no qualifier, or `touched`), and the exit code, the other categories, the summary counts, and `record` are unchanged.
- `REQ-003`: The catalog row describes the qualifier.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_evidence_freshness.py` | Modify `cited_paths` callers, `classify`, `Freshness`, and `render` to collect cited line ranges and add the qualifier from the old-side diff hunks | `cited_paths` drops the line numbers and `classify` reports file names only | `REQ-001`, `REQ-002` | `cited_paths` applies `_LINE_SUFFIX_RE` and returns paths; `classify` runs `git diff --name-only <sha> HEAD`; `render` prints `changed: {path}` (checked in Step 3) | `tests/tools/test_check_evidence_freshness.py` | Verified |
| `tests/tools/test_check_evidence_freshness.py` | Modify by adding cases for touched, untouched, mixed citation, and file-created-after-revision | Each verdict needs a test | `REQ-001`, `REQ-002` | the `repo` fixture builds a temporary git repository and `_plan` writes a document with a configurable citation string; 19 tests pass (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the two `check_evidence_freshness.py` rows | The catalog describes tool behavior | `REQ-003` | rows for `check_evidence_freshness.py` in the work-item table and the input/behavior table (checked in Step 3) | N/A: documentation of tools | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_procedure_line_citations.py` | Judges `path:N` drift by identifier; must stay unchanged and consistent with the new qualifier. | `REQ-001` |
| `tools/detect_stale_references.py` | Confirms the detector is not the source of the flag; unchanged. | `REQ-001` |
| `tools/_validation_gate_defs.py` | The `check_evidence_freshness` gate parses only the exit code. | `REQ-002` |
| `implementations/done/20261222-200149_07_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md` | The archived false-positive case. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A cited file changed outside every cited range is printed with `[cited lines untouched]`; a change overlapping a cited range is printed with `[cited lines touched]`.
- `AC-2` (`REQ-002`): A file cited without a line number prints as before; the exit code and the summary counts are unchanged.
- `AC-3` (`REQ-003`): The catalog rows describe the qualifier.

## Tests
- `REQ-001`: two commits in the temporary repository: a hunk outside the cited range (`untouched`) and a hunk inside it (`touched`), plus an insertion inside a multi-line range.
- `REQ-002`: a file cited with and without a line number; a file created after the revision; the existing 19 tests stay green.
- `REQ-003`: `uv run python tools/check_tool_descriptions_sync.py` and `run_validation_gates.py` pass.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` row update only (`REQ-003`); no `docs/*.md` change.

## Assumptions
- Overlap judgment (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also a target of the plans of wf001 (traceability citation) and wf004 (row mapping report); compatible, because each plan edits the rows of a different tool.
- The cited line numbers are those at the evidence revision, so they are compared with the old side of the diff hunks.
- The gate `check_evidence_freshness` and other callers read only the exit code and the `changed:` prefix; the appended qualifier does not break them (`rg -n "check_evidence_freshness" tools tests` lists the gate definition, its test, and the tool's own test).
- The check keeps reporting a changed file with exit code 1 even when the change is untouched, as the user chose a qualifier and not a new exit rule.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_evidence_freshness.py` | Modify | Low | 3 | High | not applicable |
| `tests/tools/test_check_evidence_freshness.py` | Modify | Low | 2 | High | not applicable |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 142 | High | not applicable |

## Design
- Collect ranges per path from the same backticked tokens `cited_paths` reads; a `path:N` token adds `(N, N)`, `path:N-M` adds `(N, M)`, a token with no suffix marks the path as a whole-file claim.
- One extra `git diff -U0 <sha> HEAD -- <path>` per changed file that has only line citations; parse `@@ -a,b +c,d @@` headers. A zero-length old side (`b = 0`, a pure insertion after line `a`) touches a range when `N <= a < M`.
- A path that is absent at the revision (`git cat-file -e <sha>:<path>` fails) is treated as touched.
- Alternative rejected: a quote-anchor citation convention checked by the detector (the user narrowed the scope on 2026-12-23).
- Path A: direct verification of the three targets; `rg -n "cited_paths|classify\(" tools tests` lists no caller outside the tool and its test.

## Implementation steps
1. **Phase 1: Qualifier on changed files**
   - [ ] Edit `tools/check_evidence_freshness.py` to collect cited ranges and add the hunk overlap qualifier (REQ-001, REQ-002).
   - [ ] Add the cases to `tests/tools/test_check_evidence_freshness.py` (REQ-001, REQ-002).
   - [ ] Update the catalog rows in `tools/TOOL_DESCRIPTIONS.md` (REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| tools/check_evidence_freshness.py | Unit | `uv run pytest tests/tools/test_check_evidence_freshness.py` | all pass | 19 passed (2026-12-23) |
| gate definition | Unit | `uv run pytest tests/tools/test_run_validation_gates.py -k freshness` | all pass | N/A: run after the change |
| instructions | Gate | `uv run python tools/run_validation_gates.py` | no Fail | N/A: no baseline needed |

## Risks
- **Risk**: A diff hunk header is misparsed and a touched range is called untouched → **Mitigation**: tests for a hunk inside, outside, and at the boundary of a cited range, and a pure insertion.
- **Risk**: A reader treats `[cited lines untouched]` as a verdict that the evidence is still valid → **Mitigation**: the catalog row states that the qualifier is informational and the exit code is unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Qualifier on changed files | Completed | — | 20261223-102244 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-101933_1_tools_check_evidence_freshness.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-101933_3_tools_TOOL_DESCRIPTIONS.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-092902_wf002_procedure-sentence-anchors.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-100336
- **Evidence revision**: 4b6b9f6f6ad32e06c86e8b582e1c0e5c25490128
- **Related target files**: `tools/check_evidence_freshness.py`, `tests/tools/test_check_evidence_freshness.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: distinguish touched from untouched | `tools/check_evidence_freshness.py` | 1 | AC-1 | `tests/tools/test_check_evidence_freshness.py` | Confirmed by repository evidence |
| REQ-002 | Constraints: other behavior unchanged | `tools/check_evidence_freshness.py` | 1 | AC-2 | `tests/tools/test_check_evidence_freshness.py` | Confirmed by repository evidence |
| REQ-001 | Testing Expectations: unit tests | `tests/tools/test_check_evidence_freshness.py` | 1 | AC-1 | `tests/tools/test_check_evidence_freshness.py` | Confirmed by repository evidence |
| REQ-002 | Testing Expectations: unit tests | `tests/tools/test_check_evidence_freshness.py` | 1 | AC-2 | `tests/tools/test_check_evidence_freshness.py` | Confirmed by repository evidence |
| REQ-003 | Documentation Impact: tool behavior | `tools/TOOL_DESCRIPTIONS.md` | 1 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-101933 -->
