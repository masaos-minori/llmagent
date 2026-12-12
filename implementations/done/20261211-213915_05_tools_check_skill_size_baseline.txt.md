## Goal

Record the new ceiling of `skills/issue-creator/workflow.md` in `tools/check_skill_size_baseline.txt` after
Plan row 3 adds one checklist item to it, with a justification comment in the form the file already uses
(REQ-004, Plan Design `D3`).

## Scope
**Release unit**: N/A: not part of a release unit

Modifies only `tools/check_skill_size_baseline.txt`: the value of the `skills/issue-creator/workflow.md`
entry (line 13, recorded `22807`) and a justification note block above it. The size increase itself is Plan
row 3 (`skills/issue-creator/workflow.md`), which this row makes legal rather than a CI violation.

## Assumptions
- The new value is whatever `wc -c skills/issue-creator/workflow.md` reports after row 3 lands; this
  document records 22831 B as the expectation (22752 B + the 79 B line row 3 specifies), and the landed
  number is written from the measurement, not from this text.
- The entry must stay above the 20480 B default limit, because `check_skill_size.py` reports a baselined
  entry at or under the limit as stale (`tools/check_skill_size.py:14-15`); 22831 B satisfies that.

## Design decisions
- Hand-edit the single entry instead of running `--update-baseline`: the rewrite changes every baselined
  entry to its current size (see Alternatives), which is a wider diff than this Plan's scope.
- Keep the justification note in the file, following the precedent at
  `tools/check_skill_size_baseline.txt:21-26` (cliplc012: "The ceiling equals the accepted size"), so the
  reason a ceiling was raised is recorded where a later cycle reads it (Plan Design `D3`).

## Alternatives considered
- `uv run python tools/check_skill_size.py --update-baseline`: measured at `8adc2362d` on a copy of the
  baseline (`/tmp/opencode/baseline_probe.txt`) — the rewrite also tightens four unrelated entries
  (`skills/code-implementation/workflow.md` 41471 -> 41463, `skills/git-commit-and-sync/workflow.md` 22914
  -> 22891, `skills/plan-to-implementation-procedure/workflow.md` 33732 -> 33715,
  `skills/python-debug-root-cause/workflow.md` 30767 -> 30707). Rejected: those tightenings are a separate
  class of work, the same class `issues/20261211-104232_sizebase001_tighten-size-baseline.md` raises for the
  module baseline, and this Plan's row is scoped to one entry.
- Compress an existing line of `skills/issue-creator/workflow.md` to avoid a ceiling change: rejected in
  Plan row 3 and Plan Design `D3` (the neighbouring checklist items are load-bearing).
- Move the checklist rule to `skills/issue-creator/SKILL.md` (no ceiling change needed): rejected — Step 9c
  is the checklist the filing cycle runs (Plan Design `D3`).

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
1. Compute the size row 3 will produce (current size plus the inserted line), and confirm it by measuring
   `skills/issue-creator/workflow.md` after row 3 lands.
2. Replace `22807` with the measured value on the `skills/issue-creator/workflow.md` entry line.
3. Insert a justification note block immediately above that entry line.
4. Change no other entry, and no header or trailer note.

### Method
- Entry line format: the relative path, one tab, the byte count (`skills/issue-creator/workflow.md\t22831`
  at the expected size). Entries are sorted by relative path, and `issue-creator` keeps its position
  between `git-commit-and-sync` and `issue-to-plan`.
- Note block: `#` comment lines immediately above the entry, which `tools/_baseline_notes.py` treats as the
  note of the entry that follows them (so a later `--update-baseline` keeps it with this entry). Content to
  state: re-recorded at the measured size, the cycle id (`issuecite001`), the reason (the Step 9c checklist
  gains the citation-check item required by REQ-004), that the file was already at 22807 B against a 55 B
  headroom so any addition exceeds it, and that the ceiling equals the accepted size.
- Measurement command: `uv run python tools/check_skill_size.py --headroom skills/issue-creator/workflow.md`
  (prints size, ceiling, headroom) and `wc -c skills/issue-creator/workflow.md`.

### Details
- Ordering in this run (decided with the maintainer's instruction to consider the work order): this row runs
  before row 3. `tools/check_skill_size.py` fails a file above its ceiling but only reports a ceiling above
  the current size as advisory output, so raising the ceiling first never leaves a red gate, while row 3
  first would. The value is the current size plus the byte length of the one line row 3 inserts (computed
  from the line text: 22752 B + 79 B = 22831 B); it is confirmed with `wc -c` once row 3 has landed and
  corrected here if it differs, so the recorded number is still a measured one.
- `tools/check_skill_size.py` reports a baselined file that grew past its recorded size as `grew from {old}
  B to {new} B since it was baselined` (`tools/check_skill_size.py:12`, `:107`); this row exists to remove
  that finding.
- The file has no test that pins entry counts (the Plan's predictable-fallout check confirms
  `tests/tools/test_check_skill_size.py` uses synthesized fixtures), so no test edit follows.

## Compatibility considerations
- Land in the same commit as Plan row 3; between the two changes `check_skill_size.py` fails, and it is a
  CI `lint` step and a changed-file gate (`rules/tool-gates.md`).
- `tools/TOOL_DESCRIPTIONS.md` does not describe the baseline file (it is data, not a tool), so no
  inventory row changes here; `tools/check_tool_descriptions_sync.py` is unaffected.
- The baseline file is not rsynced by `deploy/deploy.sh` (it rsyncs `scripts/`, `registry/`, `docs/`).

## Security considerations
- No new trust boundary: a data file of paths and byte counts.

## Rollback considerations
- Revert with row 3 in the same commit: restoring `22807` while the checklist item stays would re-create
  the growth finding.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `wc -c skills/issue-creator/workflow.md` | the landed size, and the same number in the entry |
| 2 | `uv run python tools/check_skill_size.py` | exit 0; no `grew from` finding, no stale entry |
| 3 | `uv run python tools/check_skill_size.py --headroom skills/issue-creator/workflow.md` | ceiling equals the measured size, headroom 0 B or more |
| 4 | `uv run pytest tests/tools/test_check_skill_size.py tests/tools/test_baseline_notes.py -q` | green (unchanged behavior of the checker and note rule) |
| 5 | `git diff tools/check_skill_size_baseline.txt` | one entry value changed plus the added note block; no other entry touched |

## Completion criteria
- The `skills/issue-creator/workflow.md` entry equals the measured post-row-3 size and
  `uv run python tools/check_skill_size.py` exits 0 (AC-4).
- A justification note block naming `issuecite001` and REQ-004 sits directly above that entry (AC-4).
- Every other entry and every header or trailer note is byte-identical.

## Out of Scope
- Tightening the four unrelated ceilings a `--update-baseline` rewrite would change.
- Raising the 20480 B default limit (`tools/check_skill_size.py` `--limit`), which is an owner decision.
- `tools/check_module_size.py`'s baseline (`tools/check_module_size_baseline.txt`) — the subject of
  `issues/20261211-104232_sizebase001_tighten-size-baseline.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure `skills/issue-creator/workflow.md` after row 3 lands | Completed | 20261212-184535 | 20261212-184535 | expected 22831 B Measured after procedure 03: 22831 B equals the recorded ceiling (headroom 0 B) |
| 2 | Replace `22807` with the measured value on the entry line | Completed | 20261212-184421 | 20261212-184436 | REQ-004, AC-4 Step 3b: ordering recorded (this row before row 3, to avoid a red check_skill_size gate); Files: tools/check_skill_size_baseline.txt Entry set to 22831 (22752 + 79 computed) with the justification block; check_skill_size.py exit 0 (advisory shrink only); test_check_skill_size and test_baseline_notes 33 passed |
| 3 | Insert the justification note block above the entry | Completed | 20261212-184421 | 20261212-184436 | AC-4 Step 3b: ordering recorded (this row before row 3, to avoid a red check_skill_size gate); Files: tools/check_skill_size_baseline.txt Entry set to 22831 (22752 + 79 computed) with the justification block; check_skill_size.py exit 0 (advisory shrink only); test_check_skill_size and test_baseline_notes 33 passed |
| 4 | Run the validation sequence (`check_skill_size.py`, its tests, `run_validation_gates.py`) | Completed | 20261212-184535 | 20261212-185220 | check_skill_size.py exit 0, tests 33 passed, gates pass; awaiting the end-of-batch full suite. Docs: N/A: no docs/00_index.md task-scope mapping for a tools baseline file End-of-batch full suite: 19388 passed, 22 failed (21 baselined, 1 host-dependent audit restore test tracked by the testfail001 Plan; none in this batch's files); coverage N/A: no file under scripts/ changed |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: `issues/20261211-104231_issuecite001_check-issue-citations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-212410_issuecite001_check-issue-citations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-213915
- **Related target files**: `tools/check_skill_size_baseline.txt`
