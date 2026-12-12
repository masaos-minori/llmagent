## Goal

Add the citation check to the `issue-creator` filing checklist so a drafted Issue is mechanically checked
before it is filed (REQ-004), and record the measurement that settles the Plan's `UNK-02` (which of the
two citation checkers the checklist names).

## Scope
**Release unit**: N/A: not part of a release unit

Modifies only `skills/issue-creator/workflow.md`: one new item in the Step 9c content-completeness
checklist. The ceiling entry that this growth requires is Plan row 5
(`tools/check_skill_size_baseline.txt`), and the tool whose command the item names is Plan row 1
(`tools/check_plan_citations.py`); neither is edited by this document.

## Assumptions
- `tools/check_plan_citations.py` accepts any document path today (`tools/check_plan_citations.py:51-85`,
  `--root` default is the repository root), so the checklist command works before row 1 lands; what row 1
  changes is which citations are visible, not whether an Issue can be passed to the tool (Plan Consumer
  scan).
- The filing cycle reads `skills/issue-creator/SKILL.md` first, so the new item is only effective if it is
  in the checklist the cycle actually runs (Plan Design `D3`, rejected alternative (a)).

## Design decisions
- Add the item to the Step 9c checklist as a command line, not as a reference to a phase number (Plan
  Phase 3, REQ-004): the checklist items are self-checking commands or properties, and a phase number
  would require reading the phase text to act on the item.
- Name `tools/check_plan_citations.py` rather than `tools/check_procedure_line_citations.py`, resolving
  `UNK-02` with the measurement recorded under Verification evidence below.

## Alternatives considered
- State the rule in `skills/issue-creator/SKILL.md` (9703 B, 10777 B headroom, no ceiling change needed):
  rejected — Step 9c is the checklist the filing cycle walks before handing the Issue to Phase 10, and a
  rule stated only in `SKILL.md` is never checked (Plan Design `D3`).
- Name `tools/check_procedure_line_citations.py` instead: rejected on the measured evidence below — on
  today's 12 active Issues it reports one finding, and that finding is a false positive.
- Compress an existing Step 9c line to stay under the current 22807 B ceiling: rejected — the `templates/
  issue.md` field-order item and the `skills/DESIGN.md` secrets item are each load-bearing (Plan Design
  `D3`).

## Implementation
### Target file
`skills/issue-creator/workflow.md`

### Procedure
1. Insert one checklist item after the last item of the Step 9c checklist
   (`skills/issue-creator/workflow.md:321`, the `templates/issue.md` field-order item).
2. Add nothing else to the file: no new section, no rewording of neighbouring items (Plan Out of Scope).
3. Land the change in the same commit as Plan row 5, which raises the recorded ceiling (see Compatibility).

### Method
- New checklist line, 79 B including its newline, matching the checklist's existing `- [ ] ` prefix form.
  The exact text to insert (the inner backticks are part of the line):

  ```text
  - [ ] `uv run python tools/check_plan_citations.py <issue>` reports no finding
  ```

- Insert it as the final item, immediately after the checklist item that cites `templates/issue.md`'s field
  order (`skills/issue-creator/workflow.md:321`), so `**Completed when**: every checked item above is true`
  still covers it.
- Expected resulting size: 22752 B -> 22831 B (`wc -c skills/issue-creator/workflow.md` after the edit).

### Details
- Verification evidence for `UNK-02`, re-measured at `ff3650131` over the 14 Issues then in `issues/` (the
  earlier measurement at `8adc2362d` over 12 files found one finding): `tools/check_procedure_line_citations.py`
  exits 1 on four Issues (`gittest001`, `gittest002`, `gitrecon001`, `gitreq001`), with pairing artifacts and
  drift findings on prose that names a source file in words; `tools/check_plan_citations.py` exits 1 on two
  (`gittest001`, `gitrecon001`), each naming only bare file names (for example `errors.py` with a line number),
  which a filer fixes by writing the full path (`UNK-01`). The procedure checker's grammar reads
  parenthesised paths and prose as citations, so it produces findings on well-formed Issues, which a filing
  gate must not do; the checklist therefore names `check_plan_citations.py`, which is what REQ-004 states.
- `tools/check_plan_citations.py` exits 1 on the archived Source Issue today naming one bare name
  (`manage_binaries.py`), and names three after Plan row 1 widens the whitelist
  (`build_binaries.sh`, `manage_binaries.py`, `start_agent.sh`), all `MISSING FILE` (`UNK-01`). That is a
  document already filed; it does not change what the new checklist item asks of a newly drafted Issue.

## Compatibility considerations
- `tools/check_skill_size.py` is a CI `lint` step and a changed-file gate, and
  `skills/issue-creator/workflow.md` is baselined at 22807 B: after this row's insertion the file is
  22831 B and the checker reports `grew from 22807 B to 22831 B since it was baselined` until Plan row 5
  records the new ceiling. Land both rows in one commit so CI never sees the intermediate state.
- The Step 9c `On an unchecked item` rule routes a failing item back to "the phase that owns it". A failed
  citation item is fixed in place at Step 9c (correct the citation text in the draft), which the rule's
  "fix only the gap the item identifies" clause already covers; no routing text changes.
- The item increases the per-invocation load of `skills/issue-creator/` by 79 B, the size the baseline note
  in row 5 records.

## Security considerations
- No new trust boundary: the checklist instructs running a read-only checker that writes to stdout.

## Rollback considerations
- Remove the inserted line and restore the row 5 ceiling entry in the same revert; no other text depends
  on the item.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `wc -c skills/issue-creator/workflow.md` | 22831 B (22752 B + 79 B) |
| 2 | `uv run python tools/check_skill_size.py --headroom skills/issue-creator/workflow.md` | reports the new size against the ceiling row 5 records, with non-negative headroom |
| 3 | `uv run python tools/check_skill_size.py` | exit 0, no `grew from` finding (only after row 5 lands in the same commit) |
| 4 | `uv run python tools/run_validation_gates.py` | every gate selected for a `skills/*.md` change passes; `check_workitem_structure.py --file` does not apply to an instruction file (it reports that the path is not under `issues/`, `plans/`, or `implementations/`) |
| 5 | `uv run python tools/check_plan_citations.py issues/{a newly drafted issue}.md` | exit 0 on a well-formed new Issue (the item is actionable) |

## Completion criteria
- The Step 9c checklist contains exactly one new item naming the `check_plan_citations.py` command, as its
  last item (AC-4).
- `uv run python tools/check_skill_size.py` exits 0 with the row 5 ceiling recorded (AC-4).
- No other text in `skills/issue-creator/workflow.md` changed (`git diff` shows one added line).

## Out of Scope
- Changing `skills/issue-creator/SKILL.md`, `templates/issue.md`, or any Phase 1-8 text.
- Adding a pre-commit hook or a `run_validation_gates.py` gate that runs the citation checker on Issues.
- `tools/check_procedure_line_citations.py` and its grammar (Plan `D4`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the Step 9c checklist item naming `check_plan_citations.py` | Completed | 20261212-184516 | 20261212-184535 | REQ-004, AC-4 Step 3a/3b: UNK-02 evidence re-measured at ff3650131 (14 Issues) and the Details text corrected; ordering: runs after procedure 05 so the ceiling is already 22831; Files: skills/issue-creator/workflow.md Files: skills/issue-creator/workflow.md (1 line, 22752 -> 22831 B measured); UNK-02 measurement re-recorded; Validation plan step 4 corrected (check_workitem_structure does not apply to a skill file) |
| 2 | Record the `UNK-02` measurement result in the Plan's Unknowns row (already recorded; confirm the landed line matches it) | Completed | — | 20261212-184535 | Plan Phase 3 Files: skills/issue-creator/workflow.md (1 line, 22752 -> 22831 B measured); UNK-02 measurement re-recorded; Validation plan step 4 corrected (check_workitem_structure does not apply to a skill file) |
| 3 | Run the validation sequence (`rules/tool-gates.md` skill-size gate, `check_workitem_structure.py`) | Completed | 20261212-184535 | 20261212-185220 | Step 3e: run_validation_gates.py all pass (skill-size, skills references, heading cycles); check_skill_size.py exit 0 with headroom 0 B; awaiting the end-of-batch full suite. Docs: N/A: no docs/00_index.md task-scope mapping for a skill file End-of-batch full suite: 19388 passed, 22 failed (21 baselined, 1 host-dependent audit restore test tracked by the testfail001 Plan; none in this batch's files); coverage N/A: no file under scripts/ changed |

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
- **Related target files**: `skills/issue-creator/workflow.md`
