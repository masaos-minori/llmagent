## Goal

- Rewrite the one sentence in `skills/issue-to-plan/workflow.md` that tells the Plan author how to fill the
  `### Requirement Traceability` table, so it names `--insert` and `--columns` — the two options that write the
  table — while the file stays at or under its recorded size ceiling (`REQ-006`, the documentation record; `AC-6`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14 at HEAD `17baa1e2d`: 40,003 B against the
  ceiling recorded at `tools/check_skill_size_baseline.txt:18`, so headroom is 0 B; the sentence is line 482 of
  `skills/issue-to-plan/workflow.md`, and it is the only mention of the tool in the skill (Plan, Requirement
  Traceability row for this file).
- The rewrite pays for the added option names by dropping the duplicated column list at
  `skills/issue-to-plan/workflow.md:479-481`, which restates the canonical column-format template the sentence
  already cites; naming the two options is what the shrink pays for (Plan, Assumptions and D7).
- The named fallback is `skills/issue-to-plan/workflow-edge.md` (9,236 B against the 20,480 B limit, 11,244 B
  headroom); using it would be a second target file and must be reported as an additional-target-file discovery
  rather than done here (Plan D7, UNK-04).

## Design decisions
- Rewrite the existing bullet in place rather than adding a new one, because the file has 0 B of headroom (D7).
- Point at the canonical template instead of restating the column list, following the Context Loader Pattern in the
  header of `tools/check_skills_references.py` (D7).

## Alternatives considered
- N/A: revert the commit; the alternatives the Plan rejected (`--update-baseline`, editing the baseline file by
  hand) are owner actions and outside this document's scope.

## Implementation
### Target file
`skills/issue-to-plan/workflow.md`

### Procedure
- Phase 5 of the Plan, the skill half: one sentence rewrite plus the compensating shrink.

### Method
- At line 482, state that the mechanical columns come from the tool with `--insert` and `--columns`, and that the
  two author columns stay empty for the author to fill.
- Remove the duplicated column list at lines 479 to 481 and keep the reference to the canonical column-format
  template as the canonical source of the format.
- Measure with `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/workflow.md` before and
  after; the file must end at or under 40,003 B.

### Details
- No heading, no other bullet, and no other file in the skill changes.

## Compatibility considerations
- This is the file every issue-to-plan cycle loads, so the sentence must state the tool's current contract, not a
  forward-looking claim (Medium blast radius, Plan, Affected areas).
- `tests/tools/test_check_skill_size.py` is the gate that reads the recorded ceiling; no test pins the sentence's
  text (Plan, Predictable fallout check).

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/workflow.md` reports the file at or under
  40,003 B after the rewrite, and `uv run python tools/check_skill_size.py` exits 0 (AC-6, T-006).
- `uv run pytest tests/tools/test_check_skill_size.py -q -p no:randomly` exits 0.
- `uv run python tools/run_validation_gates.py` on the changed file after `git add -N` for the procedure docs.

## Completion criteria
- The sentence names both options and the fact that the author columns stay empty, and nothing else in the file
  changes (AC-6).
- The size gate passes with the file at or under its recorded ceiling (AC-6).

## Out of Scope
- Raising the recorded ceiling in `tools/check_skill_size_baseline.txt` (an owner action, Plan D7).
- Moving the sentence to `skills/issue-to-plan/workflow-edge.md` unless the measurement forces it, which would be an
  additional-target-file discovery to report.
- The tool code, the tool-description rows, and `templates/requirement-traceability.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the sentence at line 482 and remove the duplicated column list, then measure the headroom before and after | Completed | 20261215-073014 | 20261215-073014 | REQ-006; report if the fallback branch is needed bullet rewritten in place, the duplicated column list removed, the template reference kept; measured before 40,003 B and after 39,977 B; this procedure's Method had a duplicated fragment on its third line, removed |
| 2 | Run the documentation checkers: `tools/check_skill_size.py --headroom skills/issue-to-plan/workflow.md` and `tools/run_validation_gates.py` | Completed | 20261215-073014 | 20261215-073014 | `git add -N` the untracked procedure docs first check_skill_size.py --headroom reports 39,977 B against the 40,003 B ceiling (26 B headroom), check_skill_size.py exits 0, tests/tools/test_check_skill_size.py 27 passed, run_validation_gates.py passes on the changed file |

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
- **Requirement ID**: `REQ-006` (the documentation record for the whole-table behavior)
- **Source issue**: `issues/20261213-170617_reqtrace001_traceability-verification-reqs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-003839_reqtrace001_traceability-verification-reqs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-175551
- **Related target files**: `skills/issue-to-plan/workflow.md`
