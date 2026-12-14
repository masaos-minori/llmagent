## Goal

- Add one condition to the name collection in `tools/check_plan_target_rows.py` (plan
  `20261214-005404_rowself001_target-rows-self-reference` row 1) so a token equal to the row's own `File Path` is
  never recorded as a reference, which makes the tool follow the companion rule it quotes (`REQ-001`, own-path
  exclusion), keeps a row named by exactly one other row a companion (`REQ-002`, companion still counted), and
  leaves the `itself` marker, the printed formats, and exit `0` unchanged (`REQ-003`, unchanged output contract).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14 at HEAD `17baa1e2d`: 73 lines, 2,400 B, no
  row in `tools/check_module_size_tools_baseline.txt`; `named_by` is built at line 43, the cell is split and recorded
  at lines 45 to 47 with the literal `itself` skip, the companion decision reads `refs` at line 60 and prints at
  lines 61 to 63, and `main` is at radon complexity `C`.
- The Plan pins evidence at `6791522e395f49911626fb98fd74a12a15d8f2bb`, which `git cat-file` cannot resolve, so every
  figure here is a live measurement at the current HEAD (Plan, Step 3a finding).
- The Plan reports `companion test rows: 0` for itself, and its own row 2 qualifies as a companion under
  `skills/plan-to-implementation-procedure/SKILL.md` condition (2), so this cycle generates 2 documents (rows 1 and
  3) with row 2 covered here as a companion (Plan, Step 3a finding).
- The pre-change captures for the characterization run are in the batch scratch directory under /tmp/opencode (one
  pre file per active Plan), and the scratch probe reproduces the bug today.

## Design decisions
- Fix the collection, not the decision: exclusion happens where names are recorded, so the existing
  `len(refs) == 1` test becomes the rule's condition unchanged (Plan D1).
- `itself` keeps its meaning of a self-reference that is not a companion; the literal skip stays and a self-name
  written as a path is skipped by the same reasoning (Plan D2).
- Output contract untouched: every printed prefix, the `,`/`;` cell split, the duplicate detection, and exit `0`
  stay; the fix is one added condition inside the existing loop, keeping `main` at grade `C` (Plan D6).

## Alternatives considered
- Filtering own references at the companion decision — rejected: it leaves a self-name inflating any other use of
  `named_by` and splits the same rule across two places (Plan D1).
- Warning in `tools/finalize_plan.py` instead of documenting the convention — rejected: it would add a spawn, a
  warning contract, its tests, and a second description row; that documentation belongs to row 3, procedure
  `20261214-175552_03` (Plan D3).

## Implementation
### Target file
`tools/check_plan_target_rows.py`

### Procedure
- Phase 1 of the Plan: the added condition and the docstring bullet.

### Method
- In the loop that records names, skip a token equal to the row's own `File Path` in addition to the literal
  `itself`, so `named_by` holds only other rows (`REQ-001`).
- Update the module docstring's companion bullet to state that a row's own path never makes it a companion
  (`REQ-001`, `REQ-002`, `REQ-003`).

### Details
- The change adds one comparison condition; no printed prefix, exit code, or duplicate-detection behavior moves
  (`REQ-003`, Plan D6).
- The effect on the two batch Plans is the intended direction: their self-naming test rows become companions of
  their code rows, lowering their future document counts by one (Plan, Assumptions).

### Companion test files
- `tests/tools/test_check_plan_target_rows.py`
  - Procedure: add the three nodes T-001 to T-003 through the existing `_row` and `_run` helpers — a self-naming
    Plan, a real companion with a self-naming cell, and the mixed `itself` case — keeping the seven existing
    functions and `test_the_itself_marker_is_ignored` unedited (Plan D4).
  - Validation: `uv run pytest tests/tools/test_check_plan_target_rows.py -q -p no:randomly` exits 0.

## Compatibility considerations
- The only importer is the module's own test file, at line 13; no CI, hook, script, or Plan cycle consumes its
  stdout programmatically (Plan, consumer scan).
- Its two description rows in `tools/TOOL_DESCRIPTIONS.md` already phrase the companion as "named by exactly one
  other row" and become accurate rather than stale, so neither row is edited (Plan D5, UNK-01).
- The change moves active Plans toward the rule instead of breaking a stored expectation: no archived or active Plan
  relies on the current counting (Plan, Assumptions).

## Security considerations
- N/A: read-only markdown analysis, no network, database, or credential access; `uv run bandit -q -c pyproject.toml`
  reports no issue (Plan, Validation quality baseline).

## Rollback considerations
- N/A: revert the commit; the pre-change captures are the reference for a byte-for-byte comparison.

## Validation plan
- Unit suite: `uv run pytest tests/tools/test_check_plan_target_rows.py -q -p no:randomly` exits 0 with the seven
  existing functions unedited plus the three new nodes (AC-1 to AC-3, AC-5).
- Characterization: run the tool over the five active Plans and diff each output against its pre-change capture in
  the batch scratch directory under /tmp/opencode; the `itself`-using and companion-free Plans must be identical and the
  self-naming test rows of the two batch Plans must become companions, recorded in Notes (T-005).
- Scratch reproduction: the probe after the change shows row 1 no longer a companion of itself, with
  `companion test rows: 1` and `documents to generate: 3` (AC-1, AC-2).
- Gates: `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`,
  `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`,
  and `uv run python tools/run_validation_gates.py` (AC-5, T-006).

## Completion criteria
- A Plan whose `tests/` rows name only themselves reports `companion test rows: 0` and one document per row (AC-1).
- A row named by exactly one other row is still printed as that row's companion and subtracted from the count
  (AC-2).
- The `itself` behavior, every printed format, and exit `0` are unchanged (AC-3).
- The three new nodes pass and the seven existing ones are unedited (AC-5).

## Out of Scope
- The `itself` convention wording in `templates/plan.md`, which is procedure `20261214-175552_03`.
- `skills/plan-to-implementation-procedure/SKILL.md`, which the Issue's `Constraints` forbid touching, and the
  description rows in `tools/TOOL_DESCRIPTIONS.md` (Plan D5).
- Regenerating the procedure documents of the affected Plans, which have none yet (Issue `Out-of-Scope` row 1).
- `deploy/deploy.sh`: no change needed, it syncs `scripts/`, `registry/`, `tests/`, `docs/` only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: skip a token equal to the row's own path and update the docstring bullet | Completed | 20261215-074407 | 20261215-074407 | REQ-001 to REQ-003 condition added inside the existing loop; docstring bullet states the own-path exclusion; printed prefixes, cell split, duplicate detection and exit 0 unchanged; main stays radon C |
| 2 | Companion tests: T-001 to T-003 through `_row`/`_run`, seven existing functions unedited | Completed | 20261215-074407 | 20261215-074407 | REQ-005 three nodes added through _row/_run; git diff shows 43 insertions and no deletions, so the seven existing functions are unedited; 10 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the characterization diff against `pre_*.txt` | Completed | 20261215-074407 | 20261215-074417 | T-005, T-006 ruff format/check, mypy, module size (2681 B, not baselined), bandit, run_validation_gates, check_tool_descriptions_sync all pass; characterization: rowself001, ciparity001, testsel001, doc003, planbase001, replrev001 byte-identical, basecmp001 0->2 companions (documents 6->4), reqtrace001 0->1 (documents 4->3); probe4 row 1 no longer self-companion, companion test rows 1, documents 3 full suite 19703 passed 1 skipped, one new failure: tests/mcp_servers/test_mcp_dispatch_concurrency.py::TestLeaseHeartbeat::test_lease_renewed_while_the_handler_runs, passes alone three times and compare_test_baseline reports passes alone, so it is recorded as a flaky occurrence under issues/20261215-064740_flaky001_flaky-full-suite-nodes.md class 2, not entered in the baseline |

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
- **Requirement ID**: `REQ-001` (own-path exclusion from the companion references), `REQ-002` (a row named by
  exactly one other row is still a companion), `REQ-003` (the `itself` marker and the unchanged output contract)
- **Source issue**: `issues/20261213-170618_rowself001_target-rows-self-reference.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-005404_rowself001_target-rows-self-reference.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-175552
- **Related target files**: `tools/check_plan_target_rows.py`, `tests/tools/test_check_plan_target_rows.py`
