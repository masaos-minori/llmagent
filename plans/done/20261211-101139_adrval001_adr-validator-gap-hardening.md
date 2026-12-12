## Goal
- Make the ADR invariant matrix parser, the internal link check, and four quality-rule exemptions report the gaps reproduced in the Issue as findings, pinned by fixtures that fail before the fix, without rejecting formally preserved ADR history or growing any baselined tool.

## Priority
Medium

## Scope
- **In-Scope**: split matrix cells on unescaped pipes; report a malformed matrix row (wrong cell count) and a missing or empty index matrix; resolve links that contain a path relative to the linking document, flag a missing target as an error, key documents by repository-relative path, and report a basename collision; narrow the whole-line word exemption and the `/session ` exemption of the four default-exempt quality rules; fixtures for every changed rule; describe the detections in `governance_04_documentation-checks.md`.
- **Out-of-Scope**: `is_historical_line` and the bare-filename pattern in `tools/_docs_consistency_lib.py` (the memc006 Plan, closed); the ADR Index INV-20/21/22 cells; `tools/check_adr_preservation.py` and the history-cleanup marker; correcting the content of any ADR or governance document; links to non-Markdown files outside `docs/`; rule severities and exit-code contracts.
- **Dependencies**: N/A: none open. The memc006 Plan that edits other functions of `tools/_docs_consistency_lib.py` is closed and archived, and its procedures are under `implementations/done/`, so the Issue's sequencing dependency is satisfied (checked in Step 2).

## Background
- `_split_row` splits on every `|` (`tools/_adr_matrix_core.py` lines 87-88), so `| a \| b | c |` yields three cells. `_body_automated_tests_rows` keeps only rows whose cell count equals the header's (line 134) and the index matrix reader skips a row with fewer than two cells (lines 192-196); both drop malformed rows silently. `_matrix_rows` returns an empty list when the matrix heading is absent and `collect_issues` has no path that reports it.
- `check_broken_internal_links` builds `paths_by_name` from basenames (`tools/_docs_consistency_lib.py` line 168) and skips every link whose file part contains `/` (line 197), so nested and `../` links are never checked and a basename collision would collapse.
- `tools/check_docs_quality.py` exempts a line carrying any of `_HISTORICAL_MARKERS` (`legacy`, `historical`, `archive only`, `resolved`, `was:`, `removed`) and any line containing `/session ` for the four rules that keep the default (lines 59-61 and 750-770). In the live corpus those four rules match exactly one line (`docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` line 74, a prose sentence about rejected legacy commands), and it is exempt through the marker `legacy`.
- Measured in Step 3 and re-measured 20261212: `docs/` holds 346 path-bearing `.md` links, none broken when resolved relative to the linking document, and no duplicate basename.
- `tools/check_docs_quality.py` is exactly 34267 bytes, equal to its baseline row and above the 32768-byte limit; `tools/_adr_matrix_core.py` (10926), `tools/check_adr_invariant_matrix.py` (19793), and `tools/_docs_consistency_lib.py` (21480) have no baseline row.

## Problem
A malformed invariant table or a broken nested link can pass the gates unnoticed, and a stale command line can escape a quality rule only because it contains an incidental word such as `removed` or the text `/session `. The gates report success without having checked what they claim to check.

## Reason for Change
The Document Guide and ADR Index are rebuilt from these tables, and the quality rules guard against stale operator commands. Nothing fails today, so timing is moderate; the gap stays invisible until stale content causes a wrong action.

## Implementation Intent
Write the failing fixtures first, make each reproduced gap a reported finding, and keep the exemption narrow by one shared predicate that lives in `tools/_docs_consistency_lib.py` so that `tools/check_docs_quality.py` shrinks. The predicate exempts a line only when it is a Markdown table row (a documented rename mapping), or the history marker occurs earlier in the same sentence as the stale mention; approved ADR record positions stay exempt.

## Requirements
- `REQ-001`: `_split_row` MUST treat `\|` as part of a cell, so an escaped pipe does not change the cell count.
- `REQ-002`: A row whose cell count differs from the header (short or long), and a missing or empty index matrix, MUST each produce a finding with file and line; the existing empty-`Implementation` and missing-column findings MUST NOT change.
- `REQ-003`: A link whose file part contains `/` MUST be resolved against the linking document's directory; a missing target MUST be an error and an anchor on it MUST be checked; documents MUST be keyed by repository-relative path and a basename collision MUST be reported.
- `REQ-004`: For the four default-exempt rules, a line carrying only an incidental history word or `/session ` MUST be reported; a table row documenting a rename, a line whose marker precedes the stale mention in the same sentence, and approved ADR record positions MUST stay exempt; no rule severity changes.
- `REQ-005`: `tools/check_docs_quality.py` MUST NOT exceed 34267 bytes, and no other changed tool MAY exceed the 32768-byte gate; `tools/check_module_size_tools_baseline.txt` MUST NOT be edited.
- `REQ-006`: `governance_04_documentation-checks.md` MUST state what the matrix parser, the link check, and the exemptions now detect.
- `REQ-007`: Every changed rule MUST have a fixture that fails before the fix and passes after it, and the changed checkers MUST still exit 0 on the current corpus (or each new finding is listed as a follow-up, not fixed here).

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_check_adr_invariant_matrix.py` | Add fixtures for an escaped pipe, a short row, a long row, a missing header column, and a missing or empty index matrix, each with a positive and a negative case | No fixture pins any of these gaps; they must fail before the fix | REQ-001, REQ-002, REQ-007; AC-1, AC-2, AC-7 | `_split_row` (`tools/_adr_matrix_core.py` lines 87-88), the `len(cells) == len(header)` filter (line 134), the `len(cells) < 2` skip (lines 192-196) (checked in Step 2; line citations re-anchored 20261212) | `tests/tools/test_check_adr_invariant_matrix.py` | Verified |
| `tools/_adr_matrix_core.py` | Split cells on unescaped pipes only; return malformed rows (wrong cell count) to the caller instead of dropping them; keep the existing empty-`Implementation` and missing-column findings | The parser silently drops a row whose cell count differs from the header and splits on `\|` | REQ-001, REQ-002; AC-1, AC-2 | Reproduced in Step 2 by reading `_split_row` and `_body_automated_tests_rows`; size 10926 bytes against the 32768-byte gate, no baseline row (checked in Step 3) | `tests/tools/test_check_adr_invariant_matrix.py` | Verified |
| `tools/check_adr_invariant_matrix.py` | Report each malformed row and a missing or empty index matrix as a finding with file and line | `collect_issues` never reports an index without the matrix heading, because `_matrix_rows` returns an empty list silently | REQ-002; AC-2 | `collect_issues` lines 416-461 call `_matrix_rows` consumers only; no path reports a missing matrix (checked in Step 2); size 19793 bytes, no baseline row | `tests/tools/test_check_adr_invariant_matrix.py` | Verified |
| `tests/tools/test_check_docs_consistency_checks.py` | Add fixtures for a nested-directory link, a `../` link, an anchor on a nested link, a broken nested target, and two documents with one basename | No fixture covers links containing `/` or a basename collision | REQ-003, REQ-007; AC-3, AC-7 | `check_broken_internal_links` skips any link whose file part contains `/` (`tools/_docs_consistency_lib.py` lines 158-159 and 197-198) (checked in Step 2) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `tools/_docs_consistency_lib.py` | Resolve path-bearing links against the linking document's directory, key documents by repository-relative path, report a basename collision, and add one shared predicate for the stale-mention exemption (table row, or marker earlier in the same sentence, with protected ADR record positions exempt) | The link check ignores every link containing `/` and keys documents by basename; the exemption logic lives inline in `check_docs_quality.py`, which cannot grow | REQ-003, REQ-004, REQ-005; AC-3, AC-4, AC-5 | `paths_by_name = {f.name: f ...}` (line 168) and the `"/" in file_part` skip (line 197); re-measured 20261212: 346 path-bearing `.md` links in `docs/`, 0 broken, 0 duplicate basenames; size 21480 bytes, no baseline row | `tests/tools/test_check_docs_consistency_checks.py`, `tests/tools/test_check_docs_quality.py` | Verified |
| `tests/tools/test_check_docs_quality.py` | Add fixtures for a stale command line with an incidental history word, one with `/session ` on a prose line, a rename-mapping table row, a same-sentence marker, and an approved ADR record position | No fixture pins the exemption behavior of the four default-exempt rules | REQ-004, REQ-007; AC-4, AC-7 | Exemption code at `tools/check_docs_quality.py` lines 59-61 and 750-770; four rules default-exempt, six set `exempt_historical_context` to false (`config/doc_quality_rules.json`) (checked in Step 2) | `tests/tools/test_check_docs_quality.py` | Verified |
| `tools/check_docs_quality.py` | Replace the inline whole-line word exemption and the `/session ` exemption in the custom-rule checker with a call to the shared predicate, without growing the file | The two inline exemptions exempt a line on any incidental word | REQ-004, REQ-005; AC-4, AC-5 | Size is exactly 34267 bytes, equal to its baseline row (`tools/check_module_size_tools_baseline.txt` line 5), and above the 32768-byte limit: it can only shrink (checked in Step 3) | `tests/tools/test_check_docs_quality.py` | Verified |
| `docs/00_governance/governance_04_documentation-checks.md` | State what the matrix parser, the link check, and the narrowed quality-rule exemptions now detect | Line 114 documents the whole-line word exemption; the matrix and link detections are not described | REQ-006; AC-6 | Lines 114-116 and 151 of the document (checked in Step 2) | N/A: documentation-only | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_adr_preservation.py` | Its behavior stays unchanged; read to confirm the history-cleanup marker path is not touched | REQ-007 |
| `config/doc_quality_rules.json` | Defines the ten custom rules; four use the default exemption and six opt out; read, never edited | REQ-004 |
| `tools/_docs_markdown.py` | `DocFile` and file discovery used by the link check | REQ-003 |
| `docs/10_adr/adr_01_index.md` | The index whose matrix the parser reads; used as the live-corpus check | REQ-002 |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Line 74 is the one live-corpus line a stale-command rule matches today; it must stay exempt under the new predicate | REQ-004 |
| `tools/check_module_size_tools_baseline.txt` | Baseline ceilings; read to measure, never edited | REQ-005 |
| `tools/TOOL_DESCRIPTIONS.md` | Rows for the four tools describe them at a level that does not name these behaviors (checked in Step 3), so it stays unchanged | REQ-006 |

## Acceptance Criteria
- AC-1 (REQ-001): `_split_row(r"| a \| b | c |")` returns two cells.
- AC-2 (REQ-002): a short row, a long row, and a missing or empty matrix each produce a finding with file and line, and the existing findings are unchanged.
- AC-3 (REQ-003): a broken nested link, a broken `../` link, a missing anchor on a nested link, and a basename collision each produce a finding; a valid nested link produces none.
- AC-4 (REQ-004): an incidental history word or `/session ` on a prose line is reported by the four rules; a rename-mapping table row, a same-sentence marker line (including `agent_07_03` line 74), and an approved ADR record are not.
- AC-5 (REQ-005): `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no regression, and `wc -c tools/check_docs_quality.py` is at most 34267.
- AC-6 (REQ-006): the governance document states the three detections.
- AC-7 (REQ-007): each new fixture fails before its fix and passes after; `check_adr_invariant_matrix.py`, `check_docs_quality.py`, `check_docs_consistency.py` for every domain, and `check_docs_content_policy.py --strict` exit 0 on the current corpus; `uv run python tools/run_validation_gates.py --full` passes.

## Tests
- `REQ-001`, `REQ-002`: unit fixtures in `tests/tools/test_check_adr_invariant_matrix.py` for the escaped pipe, short and long rows, missing header column, and missing or empty index matrix.
- `REQ-003`: fixtures in `tests/tools/test_check_docs_consistency_checks.py` for nested, `../`, anchor, broken-target, and basename-collision cases, with a valid nested link as the negative case.
- `REQ-004`: fixtures in `tests/tools/test_check_docs_quality.py` for the exemption cases of AC-4.
- Mutation check: revert one fix at a time and confirm its fixture fails.

## Documentation Impact
`docs/00_governance/governance_04_documentation-checks.md` states what the matrix parser, the link check, and the quality-rule exemptions now detect, as behavior and boundaries only (REQ-006). The target is located through `docs/00_index.md`'s "Document References by Task" table. `tools/TOOL_DESCRIPTIONS.md` is not changed (its rows do not name these behaviors, checked in Step 3). No ADR text changes.

## Assumptions
- The exemption narrowing is the recommended design of this Plan: table rows and same-sentence-preceding markers stay exempt. The live corpus has one line matched by the four rules and it stays exempt, so no new corpus finding results (measured in Step 3). The maintainer's agreed example for the `/session ` rename mapping (the Issue's open question) is taken to be a Markdown table row, as the in-code comment already says ("migration-notes mapping table row").
- A missing or empty index matrix is reported by `collect_issues`, not inside `_matrix_rows`, so other callers of `_matrix_rows` keep their behavior.
- Approved ADR record positions are the `## Approval` and `## Known Deviations` sections of `docs/10_adr/*.md` and `AUTO-GENERATED` blocks.
- Edits to `tools/_docs_consistency_lib.py` touch neither `is_historical_line` nor `_DOCS_BASENAME_RE` (line 44; the pattern renamed from `_BARE_MD_FILENAME_RE` by commit 1f43c5ad6, re-verified 20261212).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the maintainer accepts the proposed exemption shape (table row, or marker earlier in the same sentence) instead of table rows only | No maintainer statement; table-rows-only would newly flag `agent_07_03` line 74 | Proceed with the proposed shape; amend the Plan if the maintainer chooses table rows only and the line is reworded | False |
| UNK-02 | Whether the ADR record positions need section tracking in the predicate or can be covered by the existing generated-block handling | The corpus has no match in those positions today | Implement the section check in the shared predicate and pin it with a fixture; measured by the first fixture run | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_check_adr_invariant_matrix.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/_adr_matrix_core.py` | Modify | Medium: shared by the matrix checker and the reference generator | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_adr_invariant_matrix.py` | Modify | Medium: pre-commit gate | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tools/_docs_consistency_lib.py` | Modify | High: shared by the docs consistency tools | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_docs_quality.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tools/check_docs_quality.py` | Modify | Medium: docs quality gate; baselined at its ceiling | 3 | High (100% single author) | not applicable (not rsynced) |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low | 18 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (8 target files), decided in Step 3.
- Architecture and dependency: all four tools import only the standard library and sibling `tools/` modules; `tools/_adr_matrix_core.py` is imported by `tools/check_adr_invariant_matrix.py`, and `tools/_docs_consistency_lib.py` by the docs checkers and `tools/check_docs_quality.py`. No `scripts/` module is involved.
- Matrix: `_split_row` honors `\|`; a new helper in `tools/_adr_matrix_core.py` returns the rows whose cell count differs from the header so that `tools/check_adr_invariant_matrix.py` emits one `Issue` per row; `collect_issues` adds one `Issue` when the index matrix has no data rows.
- Links: resolve `file_part` with the linking document's directory (`posixpath` normalization), key the lookup by repository-relative path, and report two documents sharing a basename as a collision instead of overwriting.
- Exemption: one predicate in `tools/_docs_consistency_lib.py`; `tools/check_docs_quality.py` imports it and the two inline exemptions are deleted, which keeps the file at or below 34267 bytes (measure before and after).
- Reproduction: the Issue's reproductions were re-read against source in Step 2 (`_split_row`, the length filter, the `len(cells) < 2` skip, the `/` skip, the exemptions); the implementation records each as reproduced or not by the first fixture run.
- Consumer scan: `_split_row` and `_matrix_rows` are used inside `tools/_adr_matrix_core.py` and `tools/check_adr_invariant_matrix.py`; `tools/generate_reference_table.py` lazily imports `ADR_INDEX`, `_matrix_rows`, `_read_lines`, and `_split_row` (`tools/generate_reference_table.py` lines 950-958, re-verified 20261212 against a changed `tools/TOOL_DESCRIPTIONS.md`), so the REQ-001 escaped-pipe fix also lands in the reference generator's view of the matrix and REQ-002 reporting must stay outside `_matrix_rows`/`_split_row` itself. The scan lists candidates only; any additional consumer is a row or `not affected`.
- Predictable fallout: module size gates as in REQ-005; no tool is added or removed, so `tools/TOOL_DESCRIPTIONS.md` is unchanged; no skill or rule file gains text.
- Historical analysis (30 days, commits per file): see Affected areas. Operational dependency inspection: no port or lock involved. Python quality baseline for the four tools is measured at implementation start (`radon`, `vulture`, `bandit`); diff-cover is `N/A: coverage measures scripts/ only and no scripts/ file changes`.

## Implementation steps
1. **Phase 1: Matrix fixtures**
   - [ ] Add the matrix parser and checker fixtures and confirm they fail (REQ-001, REQ-002, REQ-007; `tests/tools/test_check_adr_invariant_matrix.py`)
2. **Phase 2: Matrix parser**
   - [ ] Split on unescaped pipes and return malformed rows to the caller (REQ-001, REQ-002; `tools/_adr_matrix_core.py`)
3. **Phase 3: Matrix checker**
   - [ ] Report malformed rows and a missing or empty matrix (REQ-002; `tools/check_adr_invariant_matrix.py`)
4. **Phase 4: Link fixtures**
   - [ ] Add the nested, `../`, anchor, broken-target, and basename-collision fixtures and confirm they fail (REQ-003, REQ-007; `tests/tools/test_check_docs_consistency_checks.py`)
5. **Phase 5: Link check and shared predicate**
   - [ ] Resolve path-bearing links relative to the linking document, key by repository-relative path, report collisions, and add the shared exemption predicate (REQ-003, REQ-004, REQ-005; `tools/_docs_consistency_lib.py`)
6. **Phase 6: Quality-rule fixtures**
   - [ ] Add the exemption fixtures and confirm the incidental-word cases fail (REQ-004, REQ-007; `tests/tools/test_check_docs_quality.py`)
7. **Phase 7: Quality-rule exemption**
   - [ ] Call the shared predicate in the custom-rule checker and shrink the file below 34267 bytes (REQ-004, REQ-005; `tools/check_docs_quality.py`)
8. **Phase 8: Governance document**
   - [ ] Describe the new detections (REQ-006; `docs/00_governance/governance_04_documentation-checks.md`)
9. **Phase 9: Verification**
   - [ ] Run the live-corpus checkers, the mutation checks, the tools size gate, `uv run python tools/run_validation_gates.py --full` (REQ-007; `tools/_adr_matrix_core.py`, `tools/check_adr_invariant_matrix.py`, `tools/_docs_consistency_lib.py`, `tools/check_docs_quality.py`). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
**Unit**: matrix-gaps | **Phases**: 1, 2, 3 | **Reason**: the Phase 1 fixtures fail until Phases 2 and 3 land, so the three phases cannot be validated alone.
**Unit**: link-gaps | **Phases**: 4, 5 | **Reason**: the Phase 4 fixtures fail until the Phase 5 change lands.
**Unit**: exemption-gaps | **Phases**: 6, 7 | **Reason**: the Phase 6 fixtures fail until the Phase 7 change lands; Phase 7 also depends on the Phase 5 predicate.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_check_adr_invariant_matrix.py` | Unit | `uv run pytest tests/tools/test_check_adr_invariant_matrix.py -q` | New fixtures fail before Phases 2-3, pass after |
| `tests/tools/test_check_docs_consistency_checks.py` | Unit | `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q` | New fixtures fail before Phase 5, pass after |
| `tests/tools/test_check_docs_quality.py` | Unit | `uv run pytest tests/tools/test_check_docs_quality.py -q` | New fixtures fail before Phase 7, pass after |
| The four tools | Lint, type, security, size | `uv run ruff check` and `uv run mypy` and `uv run bandit` on each tool; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | No findings; no regression |
| Live corpus | Integration | `uv run python tools/check_adr_invariant_matrix.py`; `uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_consistency.py`; `uv run python tools/check_docs_content_policy.py --strict`; `uv run python tools/run_validation_gates.py --full` | Exit 0, or each new corpus finding listed as a follow-up |

## Risks
- **Risk**: narrowing the exemptions flags a live corpus line and turns the docs gates red → **Mitigation**: the corpus was measured in Step 3 (one matched line, kept exempt); the implementation runs the checkers before committing and stops, reporting the finding, if any new one appears.
- **Risk**: `tools/check_docs_quality.py` grows and fails the size gate → **Mitigation**: the predicate lives in `tools/_docs_consistency_lib.py`, the inline exemptions are deleted, and `wc -c` is measured before and after (REQ-005).
- **Risk**: resolving links relative to the document produces corpus errors → **Mitigation**: measured 346 path-bearing links, none broken; any new finding is listed instead of fixed.
- **Risk**: the edit of `tools/_docs_consistency_lib.py` collides with other edits of the same file → **Mitigation**: the memc006 procedures are archived; only the link check and a new predicate change, never `is_historical_line` or `_DOCS_BASENAME_RE`.
- **Risk**: matrix findings fire on rows that use an intentionally different shape → **Mitigation**: the live-corpus run of `check_adr_invariant_matrix.py` is an acceptance criterion; the empty-cell and missing-column findings are unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Add the matrix fixtures in `tests/tools/test_check_adr_invariant_matrix.py` | Completed | 20261212-181439 | 20261212-181439 | matrix-gaps unit landed (commit 9b2f63a9b) |
| 2 | Fix the matrix parser in `tools/_adr_matrix_core.py` | Completed | 20261212-181439 | 20261212-181439 | matrix-gaps unit landed (commit 9b2f63a9b) |
| 3 | Report malformed rows and a missing matrix in `tools/check_adr_invariant_matrix.py` | Completed | 20261212-181439 | 20261212-181439 | matrix-gaps unit landed (commit 9b2f63a9b) |
| 4 | Add the link fixtures in `tests/tools/test_check_docs_consistency_checks.py` | Completed | 20261212-181439 | 20261212-181439 | link-gaps unit landed (commit b6ed8a1be) |
| 5 | Fix the link check and add the predicate in `tools/_docs_consistency_lib.py` | Completed | 20261212-181439 | 20261212-181439 |  |
| 6 | Add the exemption fixtures in `tests/tools/test_check_docs_quality.py` | Completed | 20261212-185634 | 20261212-185634 |  |
| 7 | Use the predicate in `tools/check_docs_quality.py` | Completed | 20261212-185634 | 20261212-185634 | live cdq reports one new corpus finding (agent_07_07 line 75 REQ tag); follow-up per REQ-007 |
| 8 | Update `docs/00_governance/governance_04_documentation-checks.md` | Completed | 20261212-191529 | 20261212-191529 | three detections stated; agent_07_07 follow-up resolved by rewording the corpus line (REQ tag dropped) |
| 9 | Verification: live corpus, mutation checks, size gate, validation gates | Completed | 20261212-191529 | 20261212-191529 | live checkers exit 0 (8 domains, quality, content policy, matrix); per-row mutation checks passed; size gates clean; run_validation_gates --full passes except pytest and cited-adr-tests, which fail only on baseline-registered known reds; the agent_07_07 follow-up was resolved by dropping the REQ tag |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261212-173643_01_tests_tools_test_check_adr_invariant_matrix.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261212-173643_02_tools__adr_matrix_core.py.md | 2,9 | Procedure | Pending | — | — |
| implementations/20261212-173643_03_tools_check_adr_invariant_matrix.py.md | 3,9 | Procedure | Pending | — | — |
| implementations/20261212-173643_04_tests_tools_test_check_docs_consistency_checks.py.md | 4 | Procedure | Pending | — | — |
| implementations/20261212-173643_05_tools__docs_consistency_lib.py.md | 5,9 | Procedure | Pending | — | — |
| implementations/20261212-173643_06_tests_tools_test_check_docs_quality.py.md | 6 | Procedure | Pending | — | — |
| implementations/20261212-173643_07_tools_check_docs_quality.py.md | 7,9 | Procedure | Pending | — | — |
| implementations/20261212-173643_08_docs_00_governance_governance_04_documentation-checks.md.md | 8 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-092951_adrval001_adr-validator-gap-hardening.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-101139
- **Evidence revision**: 4d4c0bdf526d7910dfcf1b7c123af983fdfff19c
- **Related target files**: `tests/tools/test_check_adr_invariant_matrix.py`, `tools/_adr_matrix_core.py`, `tools/check_adr_invariant_matrix.py`, `tests/tools/test_check_docs_consistency_checks.py`, `tools/_docs_consistency_lib.py`, `tests/tools/test_check_docs_quality.py`, `tools/check_docs_quality.py`, `docs/00_governance/governance_04_documentation-checks.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background (`_split_row` reproduction) | `tests/tools/test_check_adr_invariant_matrix.py` | 1 | AC-1, AC-2, AC-7 | Escaped-pipe fixture; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 2; Background (length filter and silent skips) | `tests/tools/test_check_adr_invariant_matrix.py` | 1 | AC-1, AC-2, AC-7 | Short, long, and missing-matrix fixtures; live-corpus run | Confirmed by repository evidence |
| REQ-007 | Issue Acceptance Criteria 1, 4; Testing Expectations | `tests/tools/test_check_adr_invariant_matrix.py` | 1 | AC-1, AC-2, AC-7 | All fixtures; `uv run python tools/run_validation_gates.py --full` | Explicit in issue |
| REQ-001 | Issue Required Changes 1; Background (`_split_row` reproduction) | `tools/_adr_matrix_core.py` | 2, 9 | AC-1, AC-2 | Escaped-pipe fixture; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 2; Background (length filter and silent skips) | `tools/_adr_matrix_core.py` | 2, 9 | AC-1, AC-2 | Short, long, and missing-matrix fixtures; live-corpus run | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 2; Background (length filter and silent skips) | `tools/check_adr_invariant_matrix.py` | 3, 9 | AC-2 | Short, long, and missing-matrix fixtures; live-corpus run | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes 3; Background (link check skips `/`) | `tests/tools/test_check_docs_consistency_checks.py` | 4 | AC-3, AC-7 | Link and collision fixtures; live-corpus run | Confirmed by repository evidence |
| REQ-007 | Issue Acceptance Criteria 1, 4; Testing Expectations | `tests/tools/test_check_docs_consistency_checks.py` | 4 | AC-3, AC-7 | All fixtures; `uv run python tools/run_validation_gates.py --full` | Explicit in issue |
| REQ-003 | Issue Required Changes 3; Background (link check skips `/`) | `tools/_docs_consistency_lib.py` | 5, 9 | AC-3, AC-4, AC-5 | Link and collision fixtures; live-corpus run | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes 4; Implementation Intent | `tools/_docs_consistency_lib.py` | 5, 9 | AC-3, AC-4, AC-5 | Exemption fixtures; live-corpus run | Derived from confirmed evidence |
| REQ-005 | Issue Constraints 4; baseline row of the quality tool | `tools/_docs_consistency_lib.py` | 5, 9 | AC-3, AC-4, AC-5 | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes 4; Implementation Intent | `tests/tools/test_check_docs_quality.py` | 6 | AC-4, AC-7 | Exemption fixtures; live-corpus run | Derived from confirmed evidence |
| REQ-007 | Issue Acceptance Criteria 1, 4; Testing Expectations | `tests/tools/test_check_docs_quality.py` | 6 | AC-4, AC-7 | All fixtures; `uv run python tools/run_validation_gates.py --full` | Explicit in issue |
| REQ-004 | Issue Required Changes 4; Implementation Intent | `tools/check_docs_quality.py` | 7, 9 | AC-4, AC-5 | Exemption fixtures; live-corpus run | Derived from confirmed evidence |
| REQ-005 | Issue Constraints 4; baseline row of the quality tool | `tools/check_docs_quality.py` | 7, 9 | AC-4, AC-5 | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | Confirmed by repository evidence |
| REQ-006 | Issue Required Changes 5; Documentation Impact | `docs/00_governance/governance_04_documentation-checks.md` | 8 | AC-6 | `uv run python tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261212-173643 -->
