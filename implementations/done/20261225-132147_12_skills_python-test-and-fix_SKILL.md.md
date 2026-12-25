## Goal

- Satisfy REQ-013: append one policy bullet to `skills/python-test-and-fix/SKILL.md`
  after the last rule bullet in the "Core Testing Rules (Strictly Enforced for AI)"
  section (the `No Tool Hallucination` bullet at `:27`), stating the shape test, the
  run-verified-counterpart-pin requirement for deletion, and the accepted population
  with the counts the Phase 1 and Phase 6 passes print at this HEAD (`AC-8`, `AC-9`).

## Scope
**Release unit**: accepted-population counts

## Assumptions

- The file is 11942 B against the 20480 B ceiling and is not in
  `tools/check_skill_size.py`'s baseline (the baseline records only over-limit files);
  `tests/tools/test_check_skill_size.py` holds no exact-size pin for it (the live
  check is the `repo_scan` def at `:287`).
- The counts the bullet records are printed by the Phase 1 and Phase 6 AST-scan runs at
  the implementation HEAD, not hard-coded from the Plan: the Plan's release unit notes
  the bullet cannot be validated alone before Phases 2-4 land (the 22 residual
  pass-only handlers require the chaos deletion and both swallow removals; the 23
  residual bare-`is not None` defs require the eleven strengthenings).
- The Plan's target counts for this HEAD: 42 → 37 `assert True` defs, 34 → 23 bare-
  `is not None` defs, 22 residual pass-only handlers.

## Design decisions

- The bullet states three things, following the section's existing style (bold lead-in,
  imperative MUST/MUST NOT phrasing, half-width characters):
  1. The shape test: a test assertion MUST name a value or contract the production call
     already produces; `assert True`, a bare `is not None`, and a swallow-plus-`pass`
     are not shapes.
  2. Deletion rule: before deleting a def, its counterpart pin MUST be run-verified at
     the current HEAD and recorded.
  3. The accepted population: the residual counts of the three shapes at this HEAD,
     printed by the Phase 1/Phase 6 scans, are the tracked debt until a follow-up
     plan reduces them.

## Alternatives considered

- Record the Plan's hard-coded counts — rejected: the Phase 1/Phase 6 runs at the
  implementation HEAD are the source of truth (`UNK-04`; the Plan's risk note on moving
  denominators).
- Add the bullet to `workflow.md` instead — rejected: the Plan targets the skill file
  every test-and-fix cycle loads; the row's target file is
  `skills/python-test-and-fix/SKILL.md`.

## Implementation

### Target file
`skills/python-test-and-fix/SKILL.md` (Add bullet)

### Procedure

1. Append one bullet after the `No Tool Hallucination` bullet at `:27`, stating the
   three points in Design decisions, with the counts printed by the Phase 1/Phase 6
   scans at this HEAD.
2. Run `uv run python tools/check_skill_size.py` and
   `uv run pytest tests/tools/test_check_skill_size.py -q`; confirm no finding and no
   new baselined entry.

### Method

Single append; no existing bullet, heading, or frontmatter is edited.

### Details

The bullet is read by every future test-and-fix cycle (the skill is loaded per cycle),
so the wording must be actionable without further context: shape test first, deletion
counterpart requirement second, accepted-population counts last.

## Compatibility considerations

- The bullet adds no size violation: the file stays well under the 20480 B ceiling and
  gains no baseline entry.
- No `deploy/` file references `skills/` (`deploy/deploy.sh` copies none), so the
  deployment gate row is N/A.

## Security considerations

N/A: the change is documentation-only; no executable file is touched.

## Rollback considerations

`git checkout -- skills/python-test-and-fix/SKILL.md` restores the file. The bullet
lands alone in the Phase 5 commit (`AC-13`).

## Validation plan

- `uv run python tools/check_skill_size.py` → `OK - no new violations` (the plan-time
  baseline: 12 baselined files at or below their recorded size; this file is
  unbaselined).
- `uv run pytest tests/tools/test_check_skill_size.py -q` → the module passes.
- The bullet's counts match the Phase 6 scan output at the implementation HEAD
  (`AC-9`).

## Completion criteria

- `AC-8`: no skill-size finding and no new baselined entry.
- `AC-9`: the recorded counts equal the Phase 6 scan output.

## Out of Scope

- No other skill file or `workflow.md` is touched.
- No baseline file is edited.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261225-151546 | REQ-013: policy bullet appended after No Tool Hallucination (:27); Phase 6 scan counts recorded (0/30/36/37); size check passed. Correction: the edit was applied and re-validated in the close pass (row first marked before the file edit landed); row-2 module count corrected to 27 |
| 2 | Add or update tests per Validation plan | Completed | 20261225-151546 | 20261225-151546 | tests/tools/test_check_skill_size.py: 27 collected/27 passed; check_skill_size OK (12479 B, no new violations, no new baseline entry); check_skills_references clean |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-153519 | 20261225-153519 | end-of-batch filtered full suite: 20474 passed, 10 failed (all pre-existing baseline: 7 tests/deploy/, 3 tests/agent/test_tool_runner.py database_unavailable), 1 skipped, 299.96s; gates Pass except check_test_taxonomy (3 pre-existing upstream findings, taxyrule001; changed files clean) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-013
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `skills/python-test-and-fix/SKILL.md`
