# Add a repo_scan rule to tools/check_test_taxonomy.py

## Priority
Medium

## Summary
Nothing pins the `repo_scan` marker set. `tools/check_test_taxonomy.py` governs only the
`characterization` and `contract` markers (`TAXONOMY_MARKERS` at `:77`), so a live-reading def added without
the marker, or a decorator that gates no collected def, passes every gate. Add one rule to the taxonomy gate
that reports both directions, and cover the four checkers the rule sentence cannot vouch for as hooks or gates.

## Background
Filed from the frozen-and-completed `taudit001` Plan (`UNK-04`;
`plans/done/20261224-154209_taudit001_repo-scan-marker-normalization.md`, Phase 9, 2026-12-25). That Plan
normalized the marker: it rewrote the `repo_scan` note in `rules/toolchain.md` section 6 to state one testable
boundary (a def reads the live repository tree; a def that reads only a `tmp_path`-built or fixture copy is
excluded), added `@pytest.mark.repo_scan` to the 27 unmarked live-reading defs, and moved the one decorator
that gated the private helper `_headroom` in `tests/tools/test_check_skill_size.py` onto the live def
`test_live_repository_passes_with_the_recorded_baseline`. Measured end state:
`uv run pytest tests/ -m repo_scan --collect-only -q` collects `79/20664 tests collected (20585 deselected)`;
the decorator inventory is 56 decorator lines in 38 files. The corrected set satisfies the boundary, but no
gate re-checks it: `tools/test_taxonomy_baseline.txt` records counts for `characterization` and `contract`
only, and `rg -n repo_scan .pre-commit-config.yaml tools/_validation_gate_defs.py` reports no match.

## Problem
Two drift directions are unguarded. First, a new def that reads the live repository without the decorator is
invisible to `-m repo_scan`, which is exactly how the 27-def gap in `taudit001` Problem A arose: membership was
decided by what a commit happened to record, not by any check. Second, a decorator on a def that collects to
zero tests (the `_headroom` case) reports a marker count the tree does not honor; `taudit001` Problem B showed
`uv run pytest tests/tools/test_check_skill_size.py -m repo_scan --collect-only -q` reporting `no tests ran`
while the file carried 1 decorator line.

## Reason for Change
The `taudit001` cycle just proved the drift is real and cheap to fix: 27 live-reading defs had accumulated
without the marker because membership was decided by what each commit happened to record, and the one
decorator that gated a private helper reported a count the tree did not honor. The boundary text and the
passing counts (56 decorator lines / 79 collected tests) are fresh from that Plan, so the rule lands against
a measured baseline now; later, the same measurements must be re-derived from a tree that has already drifted.

## Implementation Intent
Extend `tools/check_test_taxonomy.py` with a `repo_scan` rule in both directions, using the boundary now stated
in `rules/toolchain.md` section 6 as the detection predicate:

1. unmarked live-reading def: a collected `test` def whose body reaches the live repository tree
   (`REPO_ROOT`/`Path(__file__)`-anchored globs and `rglob`, checker `main()` calls that resolve their own
   repository root, `pytestmark`/`parametrize` sources that enumerate the tree) and carries no
   `repo_scan` marker — report it;
2. decorator that gates no collected def: every `@pytest.mark.repo_scan` line must gate a def that collects at
   least one test — report a decorator on a helper or on a def that collects zero tests.

The rule must reuse the existing taxonomy-gate structure (finding list, baseline file, exit codes) so it lands
as one more entry in `TAXONOMY_MARKERS` or an equivalent rule block, and the baseline file must record the
current counts (56 decorator lines, 79 collected tests) as the passing state.

## Coverage evidence to carry
`taudit001` Problem C names four checkers whose marked defs have neither a pre-commit hook nor a validation
gate, so a regression in their live pins is caught only by the marked-selection run: `check_canonical_document_prose`,
`memory_package_surface_scan`, `no_compatibility_policy_gate`, and the in-process runner exercised by
`tests/tools/test_inprocess_checks.py`. The new rule's companion test module should pin at least one finding
and one pass case for each of the four, so the rule text and the gate agree on their live defs.

## Target Files or Areas
- `tools/check_test_taxonomy.py` (new rule)
- `tools/test_taxonomy_baseline.txt` (baseline counts for the new rule)
- `tests/tools/test_check_test_taxonomy.py` (companion tests for the rule; check whether the module exists)
- `rules/toolchain.md` section 6 (boundary text is the detection predicate; no edit expected, citation only)

## Required Changes
- Implement both detection directions per Implementation Intent.
- Record the current passing counts in the baseline file.
- Add companion tests covering the four named checkers' live defs plus one synthetic finding per direction.
- Re-measure `uv run pytest tests/ -m repo_scan --collect-only -q` and the decorator inventory before and
  after, and record the delta (expected: no delta; the rule is read-only).

## Constraints
- The rule is read-only: it must not modify any marker or test def.
- The detection predicate must match the `rules/toolchain.md` section 6 boundary exactly; a def reading a
  `tmp_path`-built tree is not a finding (the boundary's exclusion clause).
- Keep the gate fast enough to stay in the default validation run; a full-tree AST scan per run is acceptable
  (the existing taxonomy gate already scans the tree).

## Acceptance Criteria
- A new live-reading def without the decorator produces a finding (demonstrated in the companion test with a
  fixture tree, not by adding a real unmarked def).
- A decorator on a def that collects zero tests produces a finding (demonstrated the same way).
- `uv run python tools/check_test_taxonomy.py` passes on the live tree and its output reports the
  `repo_scan` rule with counts `56` decorator lines / `79` collected tests (re-derived at implementation HEAD).
- The four Problem C checkers are named in the companion test module docstring or a test id.

## Testing Expectations
New companion tests in `tests/tools/test_check_test_taxonomy.py` (or extension of the existing module): one
pass case, one finding case per direction, both driven by temporary fixture trees. Mark any live-tree def the
companion tests add with `@pytest.mark.repo_scan` per the boundary rule.

## Documentation Impact
None expected beyond the baseline file. If the rule adds a new output line to the gate's report, update
`tools/TOOL_DESCRIPTIONS.md` for `check_test_taxonomy` in the same change.

## Out of Scope
- Changing what any existing taxonomy rule reports.
- Marking or unmarking any def (the set is pinned by `taudit001`; drift is this Issue's detection target, not
  its fix target).
- The `integration`, `production_paths_allowed`, and `security_contract` marker families.

## Dependencies
`plans/done/20261224-154209_taudit001_repo-scan-marker-normalization.md` (done, archived): its boundary text
and measured counts are this rule's predicate and baseline.

## Unresolved Questions
- Whether detection direction 1 (unmarked live-reading def) should use the AST heuristic from `taudit001`'s
  105-def candidate scan or a narrower glob-anchored predicate: the heuristic reported 78 rejected candidates
  and 7 false positives, so the Plan must decide and measure. Needs confirmation at Plan time.

## AI Implementation Instruction
Read `plans/done/20261224-154209_taudit001_repo-scan-marker-normalization.md` Problem A-D and the section 6
boundary note first; they define the predicate and the rejected-def corpus. Run `tools/check_test_taxonomy.py`
and its companion module before and after; the live-tree result must stay green. Do not touch any `@pytest.mark.repo_scan`
line; the rule is read-only.

## Traceability
- **Workflow phase**: `code-implementation` (follow-up Issue filed from the `taudit001` batch cycle, `UNK-04`)
- **Source issue**: issues/20261224-111432_taudit001_repo-scan-marker-normalization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-154209_taudit001_repo-scan-marker-normalization.md
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-123350
- **Related target files**: `tools/check_test_taxonomy.py`, `tools/test_taxonomy_baseline.txt`, `tests/tools/test_check_test_taxonomy.py`, `rules/toolchain.md`