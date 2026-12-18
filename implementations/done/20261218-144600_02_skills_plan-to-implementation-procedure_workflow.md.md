## Goal
- `REQ-002`, `REQ-003`, `REQ-004`: apply the approved item L1 (the next-target tail of the cycle-completion paragraph) to this workflow, keep the rule meaning, and record the before and after bytes.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the last sentence of the paragraph that begins `**This cycle is complete when, and only when**` (the end of this workflow).
- Not in scope: items L2 to L7 (kept), every other line, `tools/check_skill_size_baseline.txt` (document 04).

## Assumptions
- The decision of the shared Assumptions (approve L1) is recorded in the Notes of step 1 before the edit.
- The removed words contain no `MUST` or `MUST NOT`; the count of such statements removed is 0.
- The paragraph keeps its first sentence part (the move or `Blocked` condition and the one report); only the sequencing tail changes.

- Step 3a (2026-12-18, plan-to-implementation-procedure): the 16 cluster members cited by the Plan still sit at the cited lines; `skills/plan-to-implementation-procedure/workflow.md` is 31214 B after the wfimp009 change (the Plan's 30824 was corrected). Overlap judgment: no other Frozen Plan targets the three workflows or the baseline rows of these files; wfimp011 (landed as procedures) derives cards from the workflows and its cards do not quote the text edited here.
- Restatement list (REQ-001), from the Plan's measured clusters and a read of `skills/issue-to-plan/workflow.md` (all Steps), `skills/plan-to-implementation-procedure/workflow.md` (Steps 2 to 4), and `skills/code-implementation/workflow.md` (Steps 0 to 7 and the Final Report) against `rules/ai-execution.md` and `rules/workflow-lifecycle.md`; the unread remainder (Workflow position, Allowed file operations, Toolchain, Multi-file processing of each file) is read in Procedure step 1 and any further item is added to this list with the decision `keep` unless the owner approves otherwise:
  - L1 `point`: the tail of the cycle-completion paragraph ("then (per Multi-file processing) begin Step 1 for the next target ..., or end the batch if none remain") in all three workflows, about 70 B each. The Multi-file processing section of the same file already states that a cycle ends with its move before Step 1 of the next file. Contains no `MUST` or `MUST NOT`.
  - L2 `keep`: the stop-condition list of that paragraph ("`Blocked` state per Step 2/3/8's own stop conditions"): it names this workflow's Steps, which no rule owns.
  - L3 `keep`: "Apply `rules/ai-execution.md` Sequential Target Processing (Base): each cycle covers Steps ..." (three workflows): a pointer that adds this workflow's Step range; removing it loses the pointer.
  - L4 `keep`: the "Context Reading" / "Tool Usage" / "Progress Reporting" pointer sentences (issue-to-plan lines 62 and 91, procedure 70 and 91, code 90 and 185): pointers a reader acts on at Step 0 and per cycle.
  - L5 `keep`: "Apply `rules/workflow-lifecycle.md` Correction-and-Recheck Cycle Bound ..." (issue-to-plan 178, procedure 204, code 307): each fills the rule's `{artifact}` with this workflow's own word.
  - L6 `keep`: the "Exit 1 (a re-verify signal, not a defect)" sentence (123 B) in the procedure and code workflows: tool semantics, and each workflow is loaded alone for its cycle (the Plan's design); a pointer would add another file load.
  - L7 `keep`: the two near-verbatim sentences found by the scan (issue-to-plan Tool Usage idempotency, code Plan Amendment Approval Classes): both cite their rule and state a condition of the workflow.
- Owner decision (REQ-002), taken by recommendation because the owner asked for the recommended option: approve L1 only; L2 to L7 stay. Record this in the Execution Status notes of each document before its edit. Expected total reduction: about 200 B over three files; the Plan accepts zero.

## Design decisions
- Replace the tail with a pointer to this file's own Multi-file processing section instead of deleting it, so a reader at the end of a cycle still finds the next action.

## Alternatives considered
N/A: the Plan's Design records the alternatives (removing the pointer sentences, a generated deduplication, moving the shared paragraph into a rule) and why they were not chosen.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
1. Read the unread remainder named in the shared Assumptions (Workflow position, Allowed file operations, Toolchain, Multi-file processing) against `rules/ai-execution.md` and `rules/workflow-lifecycle.md`; add any new item to the list with `keep`, and record `none found` otherwise.
2. Record `wc -c skills/plan-to-implementation-procedure/workflow.md` as the before size, and the owner decision (approve L1) in the Notes of step 1.
3. Apply the replacement of Method.
4. `rg -n "begin Step 1 for the next" skills/plan-to-implementation-procedure/workflow.md` finds nothing; record `wc -c` as the after size.
5. Run `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py`.

### Method
Old text (exact; the line breaks are as in the file):
```
progress report once, then (per Multi-file processing) begin Step 1 for the next
target Plan, or end the batch if none remain.
```
New text (exact):
```
progress report once, then continue per Multi-file processing.
```

### Details
- The Multi-file processing section of this file says each cycle ends with the move before Step 1 of the next file (verify with `sed -n '/^## Multi-file processing/,/^---/p'` before editing); if it does not, stop and report `Blocked`.
- `check_skill_size.py` prints a stale-ceiling error until document 04 is applied; that is expected between the two documents.

## Compatibility considerations
N/A: documentation text only; the rule meaning is unchanged, and the removed words are restated by the Multi-file processing section of the same file.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "begin Step 1 for the next" skills/plan-to-implementation-procedure/workflow.md` finds nothing; `git diff` shows only the tail.
- `check_skills_references.py` and `check_skills_heading_cycles.py` exit 0.

## Completion criteria
- The tail is replaced; the before and after sizes are recorded; no `MUST` statement was removed.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the remainder, record the before size and the owner decision | Completed | 20261218-151311 | 20261218-151311 | Files: skills_plan-to-implementation-procedure_workflow.md.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Apply the replacement and record the after size | Completed | 20261218-151311 | 20261218-151311 | Done with the change; checks recorded in the last row |
| 3 | Run the reference and heading-cycle checks | Completed | 20261218-151311 | 20261218-151311 | Validation: run_validation_gates.py no failing gate; check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync ok; Step 4: full suite 20083 passed 1 skipped 1 failed (tests/mcp_servers/git/test_mcp_git.py::test_check_repo_path_equivalence, passes alone and with its module, unrelated parallel-run flake); Step 5: N/A no docs/00_index.md mapping other than the changed file itself; before 31214 B, after 31150 B, decision L1 approved (recommended), no MUST statement removed; remainder read, none new |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261217-195124_wfimp013_workflow-restatement-audit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-131544_wfimp013_workflow-restatement-audit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-144600
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
