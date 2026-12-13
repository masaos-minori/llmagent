## Goal

- Confirm that line 6 of `tools/check_module_size_tools_baseline.txt` equals a fresh `wc -c` measurement of
  `tools/detect_stale_references.py`, run the Plan's verification contract around it, and repair the row only if the
  measured size has drifted since the row was corrected (REQ-001, REQ-002, REQ-003; AC-1, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: line 6 of `tools/check_module_size_tools_baseline.txt` and the verification commands that gate it.
- Out of scope: the other six rows, the 32768 B limit, `--update-baseline`, and the guidance wording the sibling
  Issue `issues/20261213-001008_planbase001_baseline-row-shrinking-tool.md` carries.

## Assumptions
- The row edit already landed: commit `ce010ca13` ("chore(tools): correct the detect_stale_references module size
  baseline row", cites `REQ-001`, one insertion and one deletion) changed line 6 to `detect_stale_references.py\t40812`,
  and the Step 3a re-measurement at HEAD `6004242a7` confirmed `wc -c tools/detect_stale_references.py` reports 40812.
  The expected outcome of this procedure is therefore verification, not a new edit. Falsifiable: a size change to
  `tools/detect_stale_references.py` before execution, which makes the measurement step a required edit.
- The Plan's verification items had not been recorded as executed at HEAD, so this document scopes them: the
  same-moment measurement, the before/after gate reading, the diff-scope check, the copy-based mutation check, and
  the two test modules.
- The remaining three IMPROVED entries (`check_docs_consistency.py` 40574 -> 40565, `check_docs_quality.py` 34267 ->
  33789, `generate_reference_table.py` 53657 -> 53651) are advisory, exit-0 output and are not this row's work.
- `tools/check_module_size_tools_baseline.txt` is not covered by the covered-instruction-file size gate: `uv run
  python tools/check_skill_size.py --headroom tools/check_module_size_tools_baseline.txt` reports "not covered by the
  size gate", so no headroom step applies to this file.
- `REQ-004`/AC-4 of the Plan is satisfied by the already-filed sibling Issue, which this document does not restate or
  modify.

## Design decisions
- Edit line 6 in place with an exact-text replacement, tab preserved, rather than `--update-baseline`, which rewrites
  the whole file from the live scan and would tighten the three unrelated rows (Plan Design, "One-row edit vs
  `--update-baseline`").
- The row value is the `wc -c` measurement taken in the same step as the edit; a value 1 B below the file size makes
  the gate report a regression and exit 1, which the mutation check proves on a copy first.

## Alternatives considered
- Skip the document because the row is already correct: rejected, because `tools/append_plan_work_items.py` reports
  "rows with no document" for the row and `tools/finalize_procedures.py` exits 1 with no procedures, so the Plan
  cannot move to `plans/done/` without it.
- Run `--update-baseline` on the live file: rejected (Plan Out of Scope, Issue Constraints).

## Implementation
### Target file
`tools/check_module_size_tools_baseline.txt`

### Procedure
- Run `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`
  and record the before output: `IMPROVED BASELINE ENTRIES (3)` that does not name `detect_stale_references.py`, then
  `OK - no new violations (7 baselined module(s) at or below their recorded size)`, exit 0.
- Measure in one step: `wc -c tools/detect_stale_references.py` and `sed -n '6p' tools/check_module_size_tools_baseline.txt |
  cat -A`. If the two values are equal, write no change. If they differ, replace the row with
  `detect_stale_references.py\t{measured bytes}` by exact-text replacement, leaving the other six rows byte-identical
  and the relpath sort order intact (seven rows, no comment lines).
- Confirm the diff scope: `git diff -- tools/check_module_size_tools_baseline.txt` must be empty when no repair was
  needed and exactly one changed row when one was; record `git show --stat ce010ca13` as the single-row evidence for
  the change that already landed (REQ-003, AC-2).
- Run the mutation check on a copy, never on the live file: `cp tools/check_module_size_tools_baseline.txt
  /tmp/opencode/tightened_probe.txt`, set the copy's `detect_stale_references.py` row 1 B below the measured size, and
  run `uv run python tools/check_module_size.py --scripts-dir tools --baseline /tmp/opencode/tightened_probe.txt`.
- Run `uv run pytest tests/tools/test_check_module_size.py tests/tools/test_run_validation_gates.py -q`, then
  `uv run python tools/run_validation_gates.py`, which auto-selects the `check_module_size_tools` gate for the
  baseline path.

### Method
- Exact-string edit only; no re-sorting, no comment lines, no `--update-baseline` on the live file.

### Details
- The gate reads the row as a ceiling: growth above it prints `BASELINE REGRESSIONS` and exits 1, a smaller file
  prints `IMPROVED BASELINE ENTRIES` and exits 0, and a row for a file that no longer exists fails as a stale entry
  (`tools/check_module_size.py` docstring lines 11-15).

## Compatibility considerations
- N/A: a data row change; no Python file, import, or public contract is touched. Consumers (`tools/_validation_gate_defs.py`
  lines 138-154, `rules/tool-gates.md` row 22, `rules/toolchain-extras.md`) read the path, not a per-file size.

## Security considerations
- N/A: no runtime behavior change.

## Rollback considerations
- N/A: revert the commit. Reverting `ce010ca13` restores the 40884 row and reopens the 72 B of slack.

## Validation plan
- Before gate: `IMPROVED BASELINE ENTRIES (3)` without `detect_stale_references.py`, `OK - no new violations`, exit 0
  (AC-1).
- Measurement equality: `wc -c tools/detect_stale_references.py` equals the row value written or confirmed in the same
  step (AC-2).
- Diff scope: empty diff, or exactly one changed row (AC-2, REQ-003).
- Mutation check on the copy: `BASELINE REGRESSIONS (1) - split the module: detect_stale_references.py: grew from
  40811 B to 40812 B since it was baselined`, exit 1 (measured at HEAD `6004242a7`).
- `uv run pytest tests/tools/test_check_module_size.py tests/tools/test_run_validation_gates.py -q`: 144 passed, exit
  0 (AC-3).
- `uv run python tools/run_validation_gates.py`: no finding, exit 0.
- `uv run python tools/detect_stale_references.py implementations/20261213-115059_01_tools_check_module_size_tools_baseline.txt.md`
  and `uv run python tools/check_workitem_structure.py --file implementations/20261213-115059_01_tools_check_module_size_tools_baseline.txt.md`:
  no finding.

## Completion criteria
- The recorded row equals the same-moment `wc -c` measurement (AC-2).
- The gate exits 0, prints `OK - no new violations`, and lists three IMPROVED entries, none of them
  `detect_stale_references.py` (AC-1).
- The two test modules pass and `tools/run_validation_gates.py` reports no finding (AC-3).
- The diff over the baseline file shows at most one changed row (REQ-003).

## Out of Scope
- The other six baseline rows, including the three advisory IMPROVED entries, and any `--update-baseline` rewrite.
- The 32768 B limit and any change to `tools/check_module_size.py`.
- The guidance wording in `templates/plan.md` or `skills/issue-to-plan/workflow.md`, which
  `issues/20261213-001008_planbase001_baseline-row-shrinking-tool.md` owns.

## Execution Status
- Cycle case: documentation-only candidate — no Python file is changed, only a checker baseline data file;
  `skills/code-implementation/workflow.md` Step 4's documentation-only case decides the checker set at execution.
- Companion tests: none (`tests/tools/test_check_module_size.py` is the row's Related Test and needs no change).

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261213-160438 | 20261213-160509 | expected outcome is confirmation; edit only on measured drift Confirmation case, no edit: line 6 measured 40812 B at HEAD ce010ca13, which matches the plan Evidence, so the recorded row was already the tightened value and no rewrite was needed. Files: none changed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-160438 | 20261213-165616 | includes the copy-based mutation check Gate run prints IMPROVED BASELINE ENTRIES (3) then OK, exit 0 (/tmp/opencode/p01_gate_before.txt, /tmp/opencode/p01_gates.txt); the copy-based mutation check runs on /tmp/opencode/tightened_probe.txt, never on the live baseline file, and exits 1 as expected (/tmp/opencode/p01_mutation.txt); 144 tests pass; the procedure produced no file changes. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003 (AC-1, AC-2)
- **Source issue**: issues/20261211-104232_sizebase001_tighten-size-baseline.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-005713_sizebase001_tighten-size-baseline.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-115059
- **Related target files**: tools/check_module_size_tools_baseline.txt
