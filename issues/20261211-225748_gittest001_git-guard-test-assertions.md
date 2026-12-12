# Migrate the remaining Git MCP guard tests to condition-code assertions

## Priority
High

## Summary
Two Git MCP test modules still read guard rejections as message text, so 17 tests fail at HEAD
`196bf584a`. These 17 are the whole remaining red of `tests/mcp_servers/git/` and the only group
that keeps the CI step `Run cited ADR invariant tests` failing. Migrate
`tests/mcp_servers/git/test_git_security.py` (15) and
`tests/mcp_servers/git/test_git_approval_independence.py` (2) to read the `Rejection` condition
codes the delivered Git policy contract emits, keeping what each case verifies unchanged.

## Background
- `e1190b048 feat(mcp-git): give the Git server one policy contract and condition codes`
  (2026-12-11) changed the guard return shape from `(bool, str)` to `(bool, Rejection)`:
  `Rejection` is defined at `scripts/mcp_servers/git/errors.py:42`, the passed case returns the
  sentinel `OK_REJECTION` (`errors.py:55`), and `is_within_allowed_paths` now returns
  `tuple[bool, Rejection]` (`scripts/mcp_servers/git/git_security.py:55`). Explicit in code.
- `baa6c02a7 test(mcp-git): assert the gitreview006 contract through codes, not [DENIED] text`
  migrated seven test modules to code assertions, and `f1a36ca17 test(mcp-git): code-based pins,
  window and query cases, and two dispatch-pin stabilizations` (2026-12-12) continued the
  migration in the gitreview003 landing: `test_repository_state.py` now holds 0 `[DENIED]`
  literals (19 at `d78e85106`) and `test_git_service_dispatch.py` 5 (19 at `d78e85106`). The two
  modules in this issue were not part of either commit. Operationally observed (`git log`,
  `grep -c`).
- Measured at HEAD `196bf584a` on 2026-12-12: `uv run pytest tests/mcp_servers/git tests/audit_store`
  reports `17 failed, 1066 passed`, and `uv run python tools/compare_test_baseline.py` reports
  `known failures: 17`, `new failures: 0`. The 17 are already registered in
  `tools/known_test_failures_baseline.txt`, each with a reason naming
  `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`. Explicit in code (the
  baseline file).
- Plan `plans/done/20261211-072357_gitreview006_git-policy-config-contract.md` row 15
  (`:72`, `tests/mcp_servers/git/test_git_security.py`, `Frozen`) owns the responsibility
  "Replace exact-message assertions with code assertions and add the equivalent-spelling cases",
  and its Blocker Log entry at `:259` records that the row has no procedure document and its
  `[DENIED]` text assertions stay red (Resolved: no). Explicit in code (the Plan file).
- `tests/mcp_servers/git/test_git_approval_independence.py` is cited as a Blocking CI invariant:
  ADR-012 `INV-04` ("Git MCP validation does not assume or require Agent-side approval state")
  cites `::TestStageThreeWithoutApprovalState` and `::TestGitPackageHasNoApprovalDependency`
  (`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md:171`), and the index
  records the invariant as `Confirmed (... passing)` (`docs/10_adr/adr_01_index.md:240`).
  The cited class is currently failing, so the index claim is false at HEAD.

## Problem
- 17 tests fail deterministically (measured at HEAD `196bf584a` on 2026-12-12, and reproduced with
  `-p no:randomly`): `tests/mcp_servers/git/test_git_security.py` 15 of 17, and
  `tests/mcp_servers/git/test_git_approval_independence.py` 2 of 5.
- Passed-case pins compare a `Rejection` with a string: `AssertionError: assert Rejection(code='',
  detail='') == ''` at `test_git_security.py:20,25,30,35,40,102` and
  `test_git_approval_independence.py:72`.
- Rejected-case pins test membership in a non-container: `TypeError: argument of type 'Rejection'
  is not a container or iterable` from `assert "[DENIED]" in err` at
  `test_git_security.py:52,57,62,67,72,85,91,96,108`.
- `test_git_approval_independence.py:52` asserts `"protected branch" in reason` and raises the same
  `TypeError`. `:52` and `:72` are the only two assertion sites in that module that read the
  rejection value.
- `test_git_security.py` holds 9 `[DENIED]` literals (measured by `grep -c`), so the module's
  contract surface is message text rather than the registered codes.
- The guards behave correctly in every measured case: the rejections carry
  `path_not_allowed`, `protected_branch_denied`, `validation_error` as the contract specifies, so
  the failures are assertion-shape failures, not guard defects. Strongly implied by the captured
  tracebacks; confirm per case during implementation.

## Reason for Change
- CI is red and blocks the suite job: the `lint` job's step `Run cited ADR invariant tests`
  (`.github/workflows/ci.yml:60`, `.github/run_cited_adr_tests.py`) fails, so the full pytest job
  never runs. `master` CI has failed for at least 40 consecutive runs back to 2026-12-10
  (Operationally observed).
- Measured at HEAD `196bf584a` on 2026-12-12: `uv run python .github/run_cited_adr_tests.py` exits
  `1` with 136 groups passing and exactly one failing group,
  `tests/mcp_servers/git/test_git_approval_independence.py::TestStageThreeWithoutApprovalState`,
  which this Issue migrates. The step turns green when this Issue lands. Operationally observed.
- A Blocking ADR invariant (`docs/10_adr/adr_01_index.md:240`) is recorded as `Confirmed ...
  passing` while its cited test class fails: a documentation/code mismatch an implementer or
  reviewer can act on.
- These 17 are the only `tests/mcp_servers/git/` failures left, and the closed gitreview006 Plan
  records them as unfinished work it never carried a procedure for
  (`plans/done/20261211-072357_gitreview006_git-policy-config-contract.md:259`, rows 15 and 21,
  `Resolved: no`). Row 21 (`test_repository_state.py`) has since been satisfied by `f1a36ca17`;
  row 15 is still open and no open Plan or Pending procedure owns it. Leaving it unowned keeps the
  baseline file growing for every later Git MCP plan.

## Implementation Intent
- Change only the shape of the assertions, not what each case verifies: read `Rejection.code`
  against the closed Git vocabulary (`GIT_DOMAIN_ERROR_CODES` at
  `scripts/mcp_servers/git/errors.py:21`) and read the passed-case sentinel for allowed cases,
  following the pattern the migrated sibling already uses
  (`tests/mcp_servers/git/test_git_security_validation.py:150` asserts
  `rejection.code == "path_not_allowed"`).
- Keep the module responsibilities as they are: `test_git_security.py` stays the containment-rule
  surface of `is_within_allowed_paths`; `test_git_approval_independence.py` stays the ADR-012
  `INV-04` surface, so its cited class and test names are preserved.
- Record in the Plan which containment cases live in `test_git_security.py` and which live in
  `tests/mcp_servers/git/test_git_security_validation.py` and
  `tests/mcp_servers/git/test_git_security_compliance.py`, so one rule is not asserted in three
  modules.
- Preserve the distinct rejection reasons as data: the empty-allowlist case and the
  not-in-allowed-paths case are distinguished by their code and detail fields, not by message
  text.

## Target Files or Areas
- `tests/mcp_servers/git/test_git_security.py`
- `tests/mcp_servers/git/test_git_approval_independence.py`

## Required Changes
- Replace the passed-case pins that compare the rejection value with `""` (`test_git_security.py`
  `:20,25,30,35,40,102`; `test_git_approval_independence.py:72`) with an assertion on the passed
  form (`code == ""` or equality with the `OK_REJECTION` sentinel from
  `scripts/mcp_servers/git/errors.py`).
- Replace the 9 `"[DENIED]" in err` pins (`test_git_security.py` `:52,57,62,67,72,85,91,96,108`)
  with `rejection.code == "path_not_allowed"`, keeping each case's own reason as data.
- Replace `assert "protected branch" in reason` (`test_git_approval_independence.py:52`) with
  `rejection.code == "protected_branch_denied"`.
- Remove every `[DENIED]` literal from both modules so the grep gate in `Acceptance Criteria` is
  empty.
- Add only the equivalence cases the Plan confirms are still missing after the sibling-module case
  split is recorded (see `Unresolved Questions`).
- Re-run the module commands and the cited-ADR runner; record the before/after failure census in
  the Plan's `Execution Status`.

## Constraints
- MUST NOT modify production code under `scripts/mcp_servers/git/`: the `(bool, Rejection)` shape
  is the delivered contract (gitreview006 `REQ-005`). If a case stays red after migration, stop
  and report it instead of editing a guard.
- MUST NOT assert a condition code outside the closed vocabulary
  (`scripts/shared/error_codes.py`, mirrored by `scripts/mcp_servers/git/errors.py:19` and pinned
  by `tests/shared/test_error_codes.py`).
- MUST NOT rename, move, or delete the node ids cited at
  `docs/10_adr/adr_01_index.md:240` and
  `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md:171`.
- The 17 entries already sit in `tools/known_test_failures_baseline.txt`; MUST NOT add a second
  entry for the same test id. Remove them only through `compare_test_baseline.py --update` once they
  pass, and record the removal in the Plan's `Execution Status`.
- MUST NOT change the accepted-remote-form policy recorded at
  `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md:99`.
- Test intent is preserved: a migrated module may add cases but MUST NOT drop a rule the current
  module verifies.

## Acceptance Criteria
- `AC-1`: `uv run pytest tests/mcp_servers/git/test_git_security.py tests/mcp_servers/git/test_git_approval_independence.py`
  reports 0 failed (baseline at HEAD `196bf584a`: 17 failed).
- `AC-2`: `grep -rn "\[DENIED\]" tests/mcp_servers/git/test_git_security.py tests/mcp_servers/git/test_git_approval_independence.py`
  returns nothing.
- `AC-3`: in both modules every rejection assertion names a condition code or the passed sentinel;
  no assertion compares a rejection value with a string literal or tests membership in it.
- `AC-4`: `uv run python .github/run_cited_adr_tests.py` passes the
  `test_git_approval_independence.py` groups it cites, and `docs/10_adr/adr_01_index.md` `INV-04`
  reads as true again with no index edit.
- `AC-5`: the Plan that lands this Issue records in its `Execution Status` that it discharges
  gitreview006 row 15 (`plans/done/20261211-072357_gitreview006_git-policy-config-contract.md:72`)
  and the Blocker Log entry at `:259`; the archived Plan file itself is not edited.
- `AC-6`: the Plan records the containment-case split across the three sibling test modules, and
  no containment rule is asserted in more than one of them.

## Testing Expectations
- Unit: the two per-module `uv run pytest` commands from `AC-1`, plus
  `uv run pytest tests/mcp_servers/git/` for the directory-level census.
- Determinism: repeat the module runs with `-p no:randomly` and confirm the same result set.
- Mutation check: temporarily relax one guard (for example, make `is_within_allowed_paths` accept a
  sibling prefix), confirm the migrated code assertion fails, then revert.
- Documentation consistency: `uv run python .github/run_cited_adr_tests.py`, and confirm the cited
  node ids still exist in `docs/10_adr/adr_01_index.md`.
- Full sequence per `rules/toolchain.md`, including `uv run python tools/run_validation_gates.py`.
- Suite: `uv run pytest tests/ -n logical -m "not repo_scan"` (the canonical CI suite command,
  `rules/toolchain.md:115`). Expected: the 17 `tests/mcp_servers/git/` failures at HEAD `196bf584a`
  drop to 0, and `tools/compare_test_baseline.py` reports 17 fixed entries to remove.

## Documentation Impact
No documentation edit is expected while the cited node ids are preserved. Two statements must be
re-verified rather than assumed:
- the test-surface statements in `docs/22_mcp/mcp_04_05_git.md` stay accurate only if every rule the
  migrated modules verified is still covered;
- the ADR-012 `INV-04` rows in `docs/10_adr/adr_01_index.md` and
  `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` become true again through
  the test fix, not through an edit (ADR text is a decision record).
MUST NOT add a Known Issues or Needs-Confirmation entry for these failures: the fix, not the
record, is the outcome.

## Out of Scope
- Production code under `scripts/mcp_servers/git/`.
- `tests/mcp_servers/git/test_git_write_postconditions.py` and its remote-form fixture design,
  tracked by `issues/20261211-230212_gittest002_local-remote-postcondition-tests.md`. Those cases
  pass at HEAD `196bf584a`; the design question that Issue raises does not touch this Issue's two
  modules.
- The remaining `[DENIED]` pins in `tests/mcp_servers/git/test_git_service_dispatch.py` (5
  literals at `:143,198,257,312,500`, all passing at HEAD `196bf584a`), owned by the Pending
  procedures `implementations/20261211-131037_7_...`, `_3_...`, `_6_...`, `_4_...`.
- Reopening or re-freezing `plans/done/20261211-072357_gitreview006_git-policy-config-contract.md`.
- `tools/known_test_failures_baseline.txt` and `tools/compare_test_baseline.py`.

## Dependencies
- `plans/done/20261211-072357_gitreview006_git-policy-config-contract.md` — `blocks` in ownership
  terms: row 15 already owns `tests/mcp_servers/git/test_git_security.py`, so this issue's Plan
  MUST state that it executes the remaining half of that row rather than regenerate a gitreview006
  procedure. Order: Plan records the overlap, then implements.
- `implementations/20261211-131037_1_tests_mcp_servers_git_test_git_security_compliance.py.md` and
  `implementations/20261211-131037_2_tests_mcp_servers_git_test_git_security_validation.py.md`
  (both `Pending`) — `depends on`: land them first, or record the containment-case split before this
  issue edits the sibling modules, so one rule is not asserted in three modules.
- `issues/20261211-230212_gittest002_local-remote-postcondition-tests.md` — a sibling test-design
  Issue on `tests/mcp_servers/git/test_git_write_postconditions.py`, which passes at HEAD
  `196bf584a`. Neither blocks the other, and neither adds a known-failure baseline entry.

## Unresolved Questions
- `UNK-01` (`Needs confirmation`): does frozen gitreview006 row 15
  (`plans/done/20261211-072357_gitreview006_git-policy-config-contract.md:72`) require a new
  equivalent-spelling case in `test_git_security.py`, when
  `tests/mcp_servers/git/test_git_security_validation.py:120` already asserts that an equivalent
  spelling accepted at posture also passes at request time, and row 21's branch-normalization half
  is owned by the Pending procedure `implementations/20261211-131037_3_...`? Recommendation: no new
  case in `test_git_security.py` unless a path-spelling form (trailing slash, nested form) is not
  already covered there. Needs the owner's confirmation.
- `UNK-02` (不明): ownership shape — resume the archived Plan (generate its missing row-15 procedure)
  or let a new Plan own the file. `tools/check_plan_target_overlaps.py` compares only active
  `plans/*.md` and not `plans/done/` (its docstring), so it will not surface the collision; the
  owner must decide. Recommendation: a new Plan owns it and records the overlap by title in `Risks`,
  the way gitreview007 recorded its overlaps with the sibling Git MCP Plans.
- `UNK-03` (`Needs confirmation`): `test_git_security.py::TestComponentAwareContainment` (`:114-128`)
  asserts `PurePosixPath.relative_to()` semantics rather than the guard, so it passes while the
  guard surface fails. Recommendation: convert the two cases into guard-level containment cases, or
  record in the Plan why the stdlib-level check is kept. Needs the owner's confirmation.
- Assumption: every one of the 17 failures is an assertion-shape failure, not a guard defect
  (`Strongly implied by code` from the captured tracebacks, which show the expected codes). Confirm
  per case; any case that stays red after migration is reported, not worked around.

## AI Implementation Instruction
- Do not start until `UNK-01` and `UNK-02` are answered: the case split and the owning Plan decide
  which files change.
- Import `Rejection` and `OK_REJECTION` from `scripts/mcp_servers/git/errors.py` instead of
  constructing local literals, and keep each assertion explicit; do not add a helper that hides the
  code being asserted.
- Match the assertion style of the already-migrated siblings
  (`tests/mcp_servers/git/test_git_security_validation.py`,
  `tests/mcp_servers/git/test_git_security_compliance.py`); do not introduce a new label or
  assertion vocabulary.
- Keep the change confined to the two target files. Do not touch other test modules, the ADR text,
  or the Git MCP production modules.
- Preserve the cited ADR node ids; if a case must be restructured, keep the class and function names
  the ADR index cites.
- Report the before/after failure census for `tests/mcp_servers/git/` in the Plan's `Execution
  Status`, and stop and report any case that cannot be fixed without a production change.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-225748
- **Related target files**: `tests/mcp_servers/git/test_git_security.py`, `tests/mcp_servers/git/test_git_approval_independence.py`
