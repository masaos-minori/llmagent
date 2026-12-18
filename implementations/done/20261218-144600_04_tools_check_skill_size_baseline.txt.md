## Goal
- `REQ-004`, `REQ-005`: set the ceiling row of each shrunk workflow to its new size, with a note, and verify the size, reference, heading-cycle, and gate checks.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the three rows `skills/code-implementation/workflow.md`, `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, and one note per re-record.
- Not in scope: every other row.

## Assumptions
- Apply after documents 01 to 03. The issue-to-plan row (40003) was already 26 B above the file (39977 B); the new ceiling equals the new size, which also removes that slack.
- If the owner approved nothing and no workflow changed, only the issue-to-plan row is re-recorded or none; otherwise each changed file's row is set to `wc -c`.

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
- Follow the file's convention: a `# Re-recorded at {size} (2026-12-18, wfimp013): ...` comment line above the file's row group; the row's number equals the accepted size.

## Alternatives considered
N/A: the Plan's Design records the alternatives (removing the pointer sentences, a generated deduplication, moving the shared paragraph into a rule) and why they were not chosen.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
1. `wc -c` each of the three workflows and compute the reductions.
2. Edit each row (tab-separated) to the new size and append one note line per row to the comment block above it, naming the item L1 and the byte change.
3. Run `uv run python tools/check_skill_size.py`: no violation and no `SHRUNK` line for the three files.
4. Run `uv run python tools/check_skills_references.py`, `check_skills_heading_cycles.py`, then `uv run python tools/run_validation_gates.py` (after `git add -N` of new files).
5. Record the total reduction (sum of before minus after) in the Notes.

### Method
Each row keeps its form `{path}<TAB>{size}`. Note text (English): `# Re-recorded at {size} (2026-12-18, wfimp013): the cycle-completion tail points to Multi-file processing instead of restating the next-target sequencing ({before} -> {size} B). The ceiling equals the accepted size.`

### Details
- Keep the TAB between path and number; read the neighbouring rows before editing.
- Do not touch rows of files this cycle did not change (the unrelated `SHRUNK` advisories for `git-commit-and-sync` and `python-debug-root-cause` belong to other work).

## Compatibility considerations
N/A: documentation text only; the rule meaning is unchanged, and the removed words are restated by the Multi-file processing section of the same file.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py` reports no violation for the three files.
- The four checks of the Plan (`check_skill_size.py`, `check_skills_references.py`, `check_skills_heading_cycles.py`, `run_validation_gates.py`) pass.

## Completion criteria
- Each shrunk workflow's row equals its size; the total reduction is recorded.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure and set the three rows with notes | Completed | 20261218-151311 | 20261218-151311 | Files: tools_check_skill_size_baseline.txt.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Run the four checks and record the total reduction | Completed | 20261218-151311 | 20261218-151311 | Validation: run_validation_gates.py no failing gate; check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync ok; Step 4: full suite 20083 passed 1 skipped 1 failed (tests/mcp_servers/git/test_mcp_git.py::test_check_repo_path_equivalence, passes alone and with its module, unrelated parallel-run flake); Step 5: N/A no docs/00_index.md mapping other than the changed file itself; ceilings set to 41398, 39912, 31150; total reduction 193 B |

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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: issues/20261217-195124_wfimp013_workflow-restatement-audit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-131544_wfimp013_workflow-restatement-audit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-144600
- **Related target files**: `tools/check_skill_size_baseline.txt`
