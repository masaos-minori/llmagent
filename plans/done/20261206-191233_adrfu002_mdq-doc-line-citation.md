## Goal
- Replace the stale line-number citation of a governance document in the MDQ enforcement document with a
  citation of the section by heading name, so the pointer resolves again and the `--domain mcp`
  documentation-consistency warning for that file disappears. Documentation-only; no policy text changes.

## Priority
Low

## Scope
- **In-Scope**: the citation on line 38 of row 1; the re-search of `docs/22_mcp/` for any other
  line-number citation of a governance document; the docs gates run on the changed file; reporting (not
  editing) every line-number citation of a governance document found outside `docs/22_mcp/`.
- **Out-of-Scope**: the governance document itself and the exception-record policy; documents outside
  `docs/22_mcp/`, including the archived documents that carry such citations; the other warning from the
  same checker run, which is the subject of issue id `adrfu003`; the front matter of the changed file,
  which needs no change.
- **Dependencies**: `N/A: none`. No open issue or plan targets the changed document. Issue id `adrfu003`
  covers the other warning from the same checker run; it is a sibling finding from the same review, not an
  ordering dependency, so no `Depends on` bullet is recorded. The procedures that touched this document are
  archived under `implementations/done/`.

## Background
Source: the ADR consistency review of 2026-12-06 (handoff note, no separate file). Evidence labels follow
`skills/DESIGN.md`. Verified against current source at HEAD `dd1f2260f` (Steps 2 and 3):

- `Operationally observed` (checker run at HEAD): `uv run python tools/check_docs_consistency.py --domain
  mcp` reports 2 warnings — `mcp_05_05_mdq-enforcement-and-lockdown.md:38` cites
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md:694` while the file had 562 lines at the plan's evidence revision and 613 lines at the current HEAD `0047fbc3d`,
  and `mcp_02_03_audit-logging-and-errors.md:33` references
  `scripts/agent/commands/cmd_memory.py`, which does not exist. The second warning is issue id `adrfu003`
  and is out of scope here.
- `Confirmed by repository evidence`: the citation sits in the "Handling False Positives" section, attached
  to the phrase "Exception Record Fields shape". The governance document has the heading
  `### Exception Record Fields` (line 532 at the evidence revision, re-measured 2026-12-06 at line 583), so the section-name citation resolves.
- `Confirmed by repository evidence`: the checker fires only on a backtick-quoted `path:LINE` reference, and
  it cannot confirm the cited line still holds the claimed content — that limit is stated in
  `tools/_docs_consistency_lib.py` (docstring of the path-reference check, lines 344-351). Removing the
  `:694` part is what removes the warning.
- `Confirmed by repository evidence`: the search of `docs/22_mcp/` for `governance_*.md:<number>` returns
  only line 38, so the issue's second required change is a single-citation case. Repo-wide the other such
  citations are in archived workflow documents (`issues/done/`, `implementations/done/`), which are not
  checked as live documents and are reported only.
- `Confirmed by repository evidence`: the citation was valid when it was added by `1a710939a` (2026-11-30),
  when the governance document had 724 lines; the first commit in which that file had fewer than 694 lines
  was `23ac5048d` (2026-12-04, 688 lines). The 2026-12-06 ledger closures took it from 668 to 562 lines, so
  the closures did not cause the staleness, as the issue states.
- `Confirmed by repository evidence`: `skills/DESIGN.md` "No source-code line numbers" (line 128) is the
  policy the replacement follows; the docs gates pass at HEAD for all docs (`check_docs_quality.py`,
  `check_docs_structure.py`, `check_docs_content_policy.py`,
  `check_needs_confirmation_inventory.py`). No test pins the content of the changed document (`grep` for its
  basename under `tests/` returns no match), so this is a Path A change.

## Problem
The citation points past the end of the target file, so a reader cannot find the record shape the sentence
refers to, and the consistency checker carries a standing warning for it.

## Reason for Change
It is a non-blocking consistency fix that removes a standing checker warning and makes the pointer stable
against future edits of the governance document. There is no operational trigger, so it is Low.

## Implementation Intent
Keep the sentence unchanged except for the citation: cite the governance document by path and the
`Exception Record Fields` heading name instead of a line number, in English. Apply the same replacement to
any other governance line-number citation found in `docs/22_mcp/`; report anything outside that directory.

## Requirements
- `REQ-001`: The changed document cites the governance section by heading name and contains no
  line-number citation of a governance document.
- `REQ-002`: Every line-number citation of a governance document in `docs/22_mcp/` is replaced the same
  way; every such citation outside `docs/22_mcp/` is reported, not edited.
- `REQ-003`: The sentence text other than the citation is unchanged, the document stays in English, and the
  docs gates pass for the changed file, including the `--domain mcp` check for this file.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8's Implementation Target Files Validation
passed for the single row: path exists, requires modification, cites a checkable location, and
links to `REQ-001`/`REQ-002`/`REQ-003` and `AC-1`/`AC-2`/`AC-3`/`AC-4` — see
`rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` | Modify (the citation inside the "Handling False Positives" paragraph only) | The paragraph cites `docs/00_governance/governance_03_issue-and-uncertainty-management.md:694`, past the end of a 562-line file, so the pointer resolves to nothing and the `--domain mcp` check reports a standing warning | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3, AC-4 | `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` line 38 (the citation), checked in Steps 2 and 3; the search of `docs/22_mcp/` returns no other governance line-number citation | `N/A: no test pins this document's content` | Verified |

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
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | The citation target; its `### Exception Record Fields` heading (line 532 at the evidence revision, re-measured 2026-12-06 at line 583) is the name the replacement must use. The file itself is not edited (Out-of-Scope) | REQ-001; checked in Step 2 |
| `tools/_docs_consistency_lib.py` | Defines the citation grammar that the warning depends on: only a backtick-quoted `path:LINE` reference is checked, and the check cannot confirm the cited content, so removing the line number is the fix | REQ-003; AC-3 |
| `skills/DESIGN.md` | "No source-code line numbers" (line 128) is the policy the section-name citation follows | REQ-001, REQ-003 |
| `docs/00_governance/governance_02_documentation-metadata.md` | States that line-number detail belongs in the source, not the document, and the docs gates' formatting rules apply to the rewritten sentence | REQ-003; AC-3 |

## Acceptance Criteria
- `AC-1`: `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` contains no line-number citation of a
  governance document and names the `Exception Record Fields` section instead (REQ-001).
- `AC-2`: Every governance line-number citation in `docs/22_mcp/` is replaced; citations found outside that
  directory are listed in the report as unedited (REQ-002).
- `AC-3`: `uv run python tools/check_docs_consistency.py --domain mcp` no longer reports the stale
  line-number citation for this file, and the docs checkers pass for the changed file (REQ-003).
- `AC-4`: The rest of the paragraph is unchanged, including the policy text, and the document stays in
  English (REQ-003).

## Tests
Documentation-only; no test pins the content of the changed document.
- Gate run for `REQ-003` on row 1: `uv run python tools/check_docs_consistency.py --domain mcp`,
  `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`,
  `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_content_policy.py`.
- `uv run python tools/run_validation_gates.py` after the change (`git add -N` the changed file first).
- Report the exact commands run and the exact results, including the warning that remains for
  `mcp_02_03_audit-logging-and-errors.md`, which is issue id `adrfu003`.

## Documentation Impact
Yes, limited to the citation in `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` and any identical
governance line-number citation found in `docs/22_mcp/` (none at HEAD). No other content changes, no
front matter change, and no `docs/00_governance/` change (`REQ-001`, `REQ-002`).

## Assumptions
- The replacement keeps the governance document path and adds the heading name, rather than dropping the
  path, so the pointer stays resolvable; `check_docs_structure.py` requires `related:` coverage only for
  documents referenced by ADR bodies, so the front matter of the changed file needs no change.
- The governance heading `Exception Record Fields` stays; if it is renamed later, a section-name citation can
  go stale as well, though far less often than a line number.

## Unknowns
`N/A: none` — every claim of the issue was checked against current source in Steps 2 and 3, including the
checker run, the citation location, the target heading, the search over `docs/22_mcp/`, and the citation
history that confirms the issue's non-causation claim.

## Affected areas
`rules/tool-gates.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` | Modify | Low (Path A, judged from Step 3's direct verification: one citation inside one paragraph; no test or checker asserts this document's content, and the citation grammar is a read-only pattern check) | N/A (Path A) | N/A (Path A) | not applicable (`docs/` is rsynced as a tree by `deploy/deploy.sh`) |

## Design
- Cite by heading name plus the document path, in the form "the Exception Record Fields section of
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md`", keeping the rest of the sentence
  unchanged. This is the only form that satisfies both the docs content policy (no line
  numbers) and the requirement that the reader can still find the record shape.
- The checker's warning is content-blind, so removing the line number is sufficient for `AC-3`; the plan does
  not add a test, because the change is prose and no existing test reads this document.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

1. **Phase 1: Citation replacement**
   - [ ] Replace the `:694` line-number citation with the `Exception Record Fields` section name in
     `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`, leaving the rest of the paragraph unchanged
     (REQ-001, REQ-003; row 1).
   - [ ] Re-search `docs/22_mcp/` for `governance_*.md:<number>` citations and replace each the same way; at
     HEAD `dd1f2260f` only the citation in row 1 exists, so this item confirms the rewrite does not
     reintroduce a line number, and lists the governance line-number citations found outside
     `docs/22_mcp/` as report-only findings (REQ-002; row 1).

2. **Phase 2: Verification**
   - [ ] Run the docs gates for `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` and confirm the
     `--domain mcp` warning for this file is gone; report the exact commands and results, including the
     warning that remains for `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (REQ-003; row 1).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `docs/` sync: the change must be committed and pushed
     first, and deploying is the user's decision (approval gate). `deploy/deploy.sh` rsyncs `docs/` as a
     tree, so no `cp` line change is needed (REQ-003; row 1).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` | Docs consistency gate | `uv run python tools/check_docs_consistency.py --domain mcp` | Baseline at HEAD `dd1f2260f`: 2 warnings. After the change the stale line-number warning for this file is gone; the warning for `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:33` is expected to remain (issue id `adrfu003`, out of scope) |
| `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` | Docs structure gate | `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` | Passes; baseline `All checks passed` at HEAD `dd1f2260f` |
| `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` | Docs quality and content policy gates | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py` | Passes; baseline clean at HEAD `dd1f2260f`. The rewritten sentence keeps no line number, so the content-policy finding class that points to a canonical source is not reintroduced |
| `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` | Needs-confirmation inventory | `uv run python tools/check_needs_confirmation_inventory.py` | Passes; no marker is added or removed |
| Changed files | Gate mapping | `git add -N` the changed file, then `uv run python tools/run_validation_gates.py` | Reports the docs gates for the changed file; no `docs/00_governance/` file changes |
| Static analysis | Not applicable | `uv run radon cc`, `uv run vulture`, `uv run bandit` | N/A: no Python file changes, so the quality baseline recorded by plan id `adrfu001` is unchanged by this Plan |
| Diff coverage | Coverage gate | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, then `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | N/A for the changed line: a Markdown citation adds no executable line, so diff-cover reports no coverage information for this diff; the gate is reported as executed rather than as a coverage gain |

## Risks
- **Risk**: the governance heading name can be renamed, which would make a section-name citation stale too. →
  **Mitigation**: the issue's fix is what the docs content policy prescribes; a heading citation is stable
  across content edits, which is why line-number citations are prohibited in documents. `AC-3` is machine
  checked by the docs consistency gate.
- **Risk**: the checker cannot confirm that the cited section still describes the exception record shape, so
  `AC-3` passing does not prove the sentence is semantically correct. → **Mitigation**: the heading was read
  in Step 2 and it is the record shape the sentence lists; the reviewer compares the paragraph with
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.
- **Risk**: the search over `docs/22_mcp/` can find a citation whose section name does not exist, which the
  checker does not detect. → **Mitigation**: confirm each replaced citation against the target document's
  headings before writing it, and report anything outside `docs/22_mcp/` instead of editing it.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Citation replacement | Completed | — | 20261207-091739 | `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` |
| 2 | Phase 2: Verification | Completed | — | 20261207-091739 | `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`; deploy is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; every issue claim was verified against current source | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261206-200822_01_docs_22_mcp_mcp_05_05_mdq-enforcement-and-lockdown.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261206-115700_adrfu002_mdq-doc-line-citation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-191233
- **Evidence revision**: dd1f2260f3c941002c9d69457858dc369647d08d
- **Related target files**: `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary and Required Changes; `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` line 38 cites `:694` against a 562-line file, and `docs/00_governance/governance_03_issue-and-uncertainty-management.md` has the `### Exception Record Fields` heading at line 583 (re-measured 2026-12-06; 532 at the evidence revision) (checked in Step 2) | `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` | 1 | AC-1 | `uv run python tools/check_docs_consistency.py --domain mcp` (Validation plan, docs consistency row) | Confirmed by repository evidence |
| REQ-002 | Required Changes (search `docs/22_mcp/` for other `governance_*.md:<number>` citations); the search at HEAD `dd1f2260f` returns only line 38, and the other matches are in archived workflow documents outside `docs/22_mcp/` (checked in Step 3) | `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` | 1 | AC-2 | report-only listing of citations outside `docs/22_mcp/` (Phase 1 item 2) | Confirmed by repository evidence |
| REQ-003 | Constraints and Testing Expectations; gates measured at HEAD `dd1f2260f`: `check_docs_quality.py` clean, `check_docs_structure.py` passed, `check_docs_content_policy.py` clean, `check_needs_confirmation_inventory.py` clean, `check_docs_consistency.py --domain mcp` reports 2 warnings | `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md` | 2 | AC-3, AC-4 | `uv run python tools/run_validation_gates.py` after `git add -N` (Validation plan, gate mapping row) | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261206-200822 -->
