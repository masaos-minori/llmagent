## Goal
- Pass `--show-rows` through `tools/finalize_plan.py` to the overlap tool on the post-freeze stage only when the
  flag is set, without breaking the pinned call tuple or the positional call sites (REQ-006; AC-5).

## Scope
**Release unit**: red tests, shared field, and option

- In scope: the `show_rows` (new) keyword argument of `run()` (`tools/finalize_plan.py`:102-111) and `run_post_freeze()`
  (87-100), the option in `build_arg_parser()` (113-132), and the forwarding in `main()` (134-140).
- Out of scope: the pre-freeze stage (it does not run the overlap tool), the pinned call tuple itself, the exit-code
  mapping (the post-freeze stage always returns 0), and the overlap tool (row 3).

## Assumptions
- `run()` takes five positional arguments and the test module calls it positionally at 41, 55, 64, 72, 86, 102, 111,
  so the new argument is keyword-defaulted to `False` and every existing call passes unchanged.
- `test_post_freeze_reports_overlaps_without_failing` pins the exact call tuple
  `("check_plan_target_overlaps.py", "--plan", PLAN)`, so the flag string is appended only when the flag is set.
- Module size is 5435 B against `DEFAULT_LIMIT` 32768 B with no baseline row; radon max B (6) at `backtick_result()`,
  A (4) at `run_post_freeze()`, so the added argument and the conditional stay below the B threshold.
- Coverage is 93% with lines 39, 90-91, 139, 143 uncovered at HEAD; the flag-true branch is covered by row 6's test.

## Design decisions
- The option is forwarded on the post-freeze stage only, since the pre-freeze stage does not run the overlap tool
  (the Plan's Assumptions); no forwarding is added to any other stage.

## Alternatives considered
- Passing `--show-rows` unconditionally: rejected, the pinned call test asserts the tuple without the flag when the
  flag is unset, and the default runner behavior must not change.

## Implementation
### Target file
`tools/finalize_plan.py`

### Procedure
- Add `show_rows` (new), default `False`, as a keyword argument after the five positional parameters of `run()`, and
  pass it to
  `run_post_freeze()`.
- In `run_post_freeze()`, append `--show-rows` to the overlap-tool arguments only when the flag is set; the call stays
  `run_check(root, "check_plan_target_overlaps.py", "--plan", plan)` when it is not.
- Add `--show-rows` to `build_arg_parser()`, default off, and pass the parsed value to `run()` in `main()`.
- Keep the exit-code mapping as it is: the post-freeze stage always returns 0.

### Method
- One conditional list build rather than two call sites, so the pinned tuple stays the single default path.

### Details
- The option name in the forwarded arguments is the same string the overlap tool's parser defines (row 3).

## Compatibility considerations
- The seven positional call sites in `tests/tools/test_finalize_plan.py` pass unchanged; the pinned tuple test stays
  green (row 6 adds the flag-true case).
- `rules/tool-gates.md` row 63 and the workflow's Step 8 runner invoke the tool without the option, so the gate
  behavior is unchanged.
- `tools/TOOL_DESCRIPTIONS.md` rows 140 and 380 must name the option in the same change (row 7 of this Plan).

## Security considerations
- N/A: argument forwarding only; no shell, no path writes. `bandit` stays clean.

## Rollback considerations
- Revert the commit; the post-freeze stage reports overlaps without the cells again.

## Validation plan
- `uv run ruff format tools/finalize_plan.py`, `uv run ruff check tools/finalize_plan.py --fix`,
  `uv run mypy tools/finalize_plan.py`, `uv run bandit tools/finalize_plan.py`
- `uv run pytest tests/tools/test_finalize_plan.py` — red before this change and green after it
- Mutation check: revert the pass-through and confirm the pass-through test fails
- Coverage: `uv run pytest tests/tools/ --cov=tools --cov-report=term` (the flag-true branch moves from uncovered to
  covered, 93% before the change) and `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90`
- Live data smoke run: `uv run python tools/finalize_plan.py plans/20261212-192638_ovlap001_show-overlap-row-details.md --stage post-freeze --show-rows`
  reports no overlap for this Plan's own rows, exit 0; recorded with the command and the exit code
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py`

## Completion criteria
- `run()` and `run_post_freeze()` take the keyword-defaulted `show_rows` (new), the flag reaches the overlap tool only when
  set, the pinned tuple and the positional calls pass, and the exit code stays 0.

## Out of Scope
- The overlap tool's print path (row 3) and the catalog text (row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the keyword argument, the conditional forwarding, and the CLI option | Completed | 2026-12-13 | 2026-12-13 | `run(..., show_rows=False)` after the five positional parameters; `run_post_freeze()` one conditional list build; `main()` forwards the parsed value |
| 2 | Run the tool sequence, the mutation check, coverage, and the live smoke run | Completed | 2026-12-13 | 2026-12-13 | ruff/mypy/bandit clean; mutation (`if False:` on the flag branch) -> only the flag-set test fails; diff-cover 100%; live smoke: the Plan is archived, the run used `plans/done/20261212-192638_ovlap001_show-overlap-row-details.md --stage post-freeze --show-rows` -> `OK: ... has no overlap`, exit 0 |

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
- **Requirement ID**: `REQ-006` (`--show-rows` passed through on the post-freeze stage only when set)
- **Source issue**: issues/20261211-104225_ovlap001_show-overlap-row-details.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-192638_ovlap001_show-overlap-row-details.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-020357
- **Related target files**: `tools/finalize_plan.py`
