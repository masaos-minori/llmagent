## Goal

- Replace the stale hook-duration clause at `skills/git-commit-and-sync/workflow.md:209` with the measured hook
  cost, in wording that fits the file's 23 B headroom (REQ-004, REQ-005; AC-3, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the clause "hooks can take over two minutes" in the `git commit` foreground paragraph at line 209.
- Out of scope: every other paragraph of the file, the Phase 8 push rule, and `.pre-commit-config.yaml`.

## Assumptions
- The clause is stale: `uv run pre-commit run --all-files` measured 66.005 s at HEAD `6004242a7` on 2026-12-13 on the
  `Intel(R) N100` host (exit 0, 27 hooks), and 55.670 s at `b8f2ccf25` on 2026-12-12, so "over two minutes" is
  contradicted by both measurements on this host. The 120 s limit the paragraph protects against is unchanged.
- Size state at HEAD: 22891 B, ceiling 22914 B (baseline), headroom 23 B. The clause being replaced is 31 B; the
  measured candidate replacement "hooks measured 66 s on this host on 2026-12-13" is 46 B, a 15 B growth, which
  leaves the file at 22906 B.
- The 66 s figure is rounded from 66.005 s because the two dominant hooks vary by more than 0.5 s between runs, and
  the more precise candidate wording (19 B growth) is kept only as a fallback if the owner asks for the exact value.
- `rules/tool-gates.md:44` requires the headroom check before and after the edit; UNK-03 records that no ceiling
  change is requested.

## Design decisions
- Wording states the measured value with its host and date rather than a worst-case bound, so the paragraph cannot
  go stale in the same way as the bound it replaces; the "use a background run only when that limit is exceeded"
  rule is kept verbatim.
- No new sentence and no new paragraph: the replacement is one clause substitution, which is what keeps the edit
  inside 23 B.

## Alternatives considered
- Keep a bound ("hooks take well under two minutes"): rejected, because REQ-004 requires the documented statement to
  match a named measurement rather than a bound.
- Drop the row and report the clause as a follow-up item if it does not fit the headroom (the Plan's UNK-03
  fallback): not needed, the measured candidate fits with 8 B to spare.
- Raise the 22914 B ceiling: rejected (UNK-03), because no ceiling change is requested and the baseline row is an
  owner-owned record.

## Implementation
### Target file
`skills/git-commit-and-sync/workflow.md`

### Procedure
- Run `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` and record the
  reported size, ceiling, and headroom before editing.
- Replace, at line 209, the clause `hooks can take over two minutes` with
  `hooks measured 66 s on this host on 2026-12-13`, leaving the surrounding sentence and the following sentence
  unchanged: the paragraph becomes "Run `git commit` in the foreground with the longest command timeout the
  environment allows (600000 ms in Claude Code): hooks measured 66 s on this host on 2026-12-13. Use a background
  run only when that limit is exceeded."
- Re-run `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` and confirm
  the file is at or below 22914 B.
- If a concurrent edit has already consumed headroom so the replacement does not fit, stop and report the row as
  blocked rather than raising the ceiling (UNK-03, Plan Risk 2).

### Method
- One exact-string substitution, verified by byte count before writing (`46 B - 31 B = +15 B`).

### Details
- N/A: no symbol, call site, or config key is involved.

## Compatibility considerations
- No behavior changes: documentation only.
- The skill's other timing statements and its Phase 8 push exemption are untouched, so the workflow contract
  (`skills/git-commit-and-sync/SKILL.md`, `rules/ai-execution.md` Execution policy) is unchanged.
- No test asserts on this file's content; `tests/tools/test_git_commit_sync_skill.py`-style structure checks are the
  `check_workitem_structure.py` and size gates listed in the Validation plan.

## Security considerations
- N/A: documentation-only row with no runtime effect.

## Rollback considerations
- `git revert` of the commit that writes this row restores the original clause; no baseline file or generated
  artifact is involved.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` before and after the
  edit: exit 0, reported size at or below 22914 B (AC-4).
- `uv run python tools/check_skill_size.py --headroom rules/toolchain.md skills/git-commit-and-sync/workflow.md`
  reports no finding for either target after both rows land (AC-4).
- `rg -n "take over two minutes" skills/git-commit-and-sync/workflow.md` returns no match (AC-3).
- `uv run python tools/detect_stale_references.py` and `uv run python tools/check_workitem_structure.py --file
  implementations/20261213-113724_02_skills_git-commit-and-sync_workflow.md.md --kind implementation-procedure`:
  exit 0.
- `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`: exit 0 (AC-5).

## Completion criteria
- Line 209 states the measured hook cost with its host and date instead of "hooks can take over two minutes" (AC-3).
- `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` reports no finding and
  the file stays at or below 22914 B (AC-4).
- `.pre-commit-config.yaml` is unchanged and no hook is dropped, reordered, or bypassed (AC-5).

## Out of Scope
- `.pre-commit-config.yaml`, hook commands, hook order, and hook bypass (REQ-006, AC-5).
- The hook costs themselves, which `mypyhook001` and `compatshim001` own.
- Raising the 22914 B size ceiling, and `tools/check_skill_size_tools_baseline.txt` (baseline-owner workflow only).

## Execution Status
- Cycle case: documentation-only (the target is a `skills/*/workflow.md` instruction file; see
  `skills/code-implementation/workflow.md` Step 4's documentation-only case).
- Companion tests: none.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261213-121555 | 20261213-121755 | Files: skills/git-commit-and-sync/workflow.md |
| 2 | Add or update tests per Validation plan | Completed | — | 20261213-123310 | No test row: no test asserts on this file's content N/A: no test change needed (documentation-only cycle; no test pins a timing statement) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-123359 | 20261213-123359 | documentation-only change; run_validation_gates.py exit 0 replaces the per-cycle test run. End-of-batch full suite: 4 failed / 19497 passed / 1 skipped in 329.60 s; compare_test_baseline.py exit 0 (4 known failures, 2 not run); pre-commit hooks exit 0 on the changed files. check_skill_size --headroom skills/git-commit-and-sync/workflow.md: 22906 B, ceiling 22914 B (baseline), headroom 8 B, no finding (AC-4). |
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
- **Requirement ID**: REQ-004, REQ-005 (AC-3, AC-4)
- **Source issue**: issues/done/20261211-104229_hookperf001_hook-and-suite-timing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-214456_hookperf001_hook-and-suite-timing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-113724
- **Related target files**: skills/git-commit-and-sync/workflow.md
