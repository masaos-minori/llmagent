## Goal

- State the reader-side rule in one sentence in "Session Summary": `partial_sections` names sections the summary does not assert, and a `rag_query` entry whose payload cannot be parsed counts toward `rag_query_count` while contributing no `rag_stage_outcomes` (REQ-007).

## Scope

**Release unit**: docs and gates

## Assumptions

- Verified at HEAD 146f02001 (143 lines), unchanged since e18fd3440: the documented sqlite readers are :96-106 (json_extract-style queries on `session_diagnostics`), the Diagnostic Kinds table is :108-119 (`rag_query` row :119 already describing stage_results aggregation), and the "Session Summary" section is :121-131 (counter paragraph :123, zero-fallback bullet :125, DEBUG-persistence bullet :126, `[diagnostics]` bullets :127-131); the sentence joins that section.
- The Plan's citation of `agent_10_05:119` for the rag_query counting semantics is verified at HEAD.
- Commit order is the Plan's Release units: commit 1 combines phases 1-2 (the four failing-first tests plus the fixture swap and the helper semantics) because the new tests are red against the unmodified helpers and the fixture swap is required for the existing suite to stay green under the new semantics; commit 2 (phase 3) is the two doc sentences. Phase 4 is the gate run.
- Verified at HEAD 146f02001: both code/test target files are unchanged since evidence revision e18fd3440 (git log shows no commits touching them), but 65 plan citation anchors were off at HEAD and were fixed during revalidation - the `_rag_summary()` body ends at :273 (not :278), its branches are :269-270 (inner payload) and :271-272 (outer read), the count line is :264, the gates are :209-210 and :257-258; in the test file the db fixture is :73-80 (StateStore patch :78), _mock_store is :238-244, the ErrorText class starts :176, test_close_failure_log_is_masked is :220, and the gate test starts :551.

## Design decisions

- One additive sentence pair in the existing section; the zero-fallback bullet (:125) is left standing because it remains true under the new semantics - the label, not the value, is what a reader must consult (sibling procedure 03 alternatives records this).

## Alternatives considered

- Rewording the :125 bullet to carry the rule: rejected - REQ-007 specifies one new reader-side sentence and editing a pinned-existing bullet expands the diff scope.

## Implementation

### Target file
`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

### Procedure

1. In commit 2 (Plan phase 3): append the reader-side sentence to the "Session Summary" section (:121-131) after the existing bullets.
2. Run the same docs gates as the sibling procedure in the same commit (check_docs_quality, generate_reference_table --check).

### Method

- One prose sentence; no structural doc changes.

### Details

- The sentence is the operator-facing counterpart of the helper docstring sentence written by sibling procedure 01 (REQ-003).

## Compatibility considerations

- This file has no sessrev predecessor edits; the diff for commit 2 is exactly the two doc sentences (AC-7).

## Security considerations

- Documentation only.

## Rollback considerations

- Commit 2 reverts alone (Release unit 2).

## Validation plan

- agent_10_05 contains the reader-side sentence and no per-exception table (AC-7).
- The docs gates pass with the sibling doc sentence (AC-7).

## Completion criteria

- The operations doc tells readers what `partial_sections` means and how malformed `rag_query` payloads count (REQ-007; AC-7).

## Out of Scope

- the Diagnostic Kinds table, the sqlite query examples, and agent_09_01 (sibling procedure 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the reader-side sentence to "Session Summary" | Completed | — | 2026-12-17 | REQ-007; commit 2; Plan step 3 |
| 2 | Run the docs gates with the sibling doc in the same commit | Completed | — | 2026-12-17 | AC-7 |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261214-111829_sessrev005_report-summary-read-failures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-191157_sessrev005_report-summary-read-failures.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-070058
- **Related target files**: `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 7998a0097: no drift - the file is 143 lines and every quoted anchor held exactly (sqlite readers :96-106, Diagnostic Kinds table :108-119 with the `rag_query` row :119, Session Summary :121-131 with the counter paragraph :123 and the zero-fallback bullet :125).
- Executed in commit 94ffa88e9: one reader-side bullet joined after the workflow-fallback bullet - `partial_sections` names the sections the summary does not assert, and an unparseable `rag_query` payload counts toward `rag_query_count` while contributing no `rag_stage_outcomes`. The zero-fallback bullet stays standing (it remains true once the section is labeled); no per-exception table (AC-7). The commit diff is exactly the two doc sentences across the sibling docs.
- Gates in the commit: docs gates green with the sibling doc; `generate_reference_table.py --check` no drift (no regeneration). Full gates Pass at base 7998a0097942ae1a4422d54a75b451fdf928771b (tests/agent 5783 = 5779 + 4 new tests; ruff/mypy/pre-commit/reference-drift green).
