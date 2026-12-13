## Goal
- Answer the `mypy` hook's `--no-incremental` question with measurement instead of assumption: record what the flag costs, what verdict difference it actually prevents, and keep the hook unchanged while the remaining speed decision is registered as an owner item.

## Priority
Low

## Scope
- **In-Scope**:
  - Record the four measured mypy runs on the live file set (with and without `--no-incremental`, at a fresh cache and at a warm cache) with commands, wall times, exit codes and verdict text, on a named host and date, in `rules/toolchain.md` section 2.
  - Record the reason for keeping the flag in the same section: the commit that introduced it, the cache-validity rule the measurements establish, and the fact that CI has never carried the flag.
  - Register the remaining owner decision (accept a cache-trusted hook verdict for the measured saving, or keep the cold run) as `NC-022` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 2.
- **Out-of-Scope**:
  - Any change to `.pre-commit-config.yaml`: the hook entry, its flags, its position in the hook list, `pass_filenames: false` and `types: [python]` stay as they are.
  - Any change to CI's mypy step (`.github/workflows/ci.yml:27`) or to the `mypy` gate command (`tools/_validation_gate_toolchain.py:45-57`).
  - Speeding mypy up by narrowing the scanned files, moving or clearing the cache directory, switching to `dmypy`, or splitting the hook; any other hook.
  - Editing the archived Plan that produced this Issue; its `UNK-05` record stays as it was written.
- **Dependencies**: N/A: none.
  - **Depends on**: N/A: no ordering dependency. `rules/toolchain.md` is also a target of the `cancelexec001` Plan, and that overlap is judged compatible in `Assumptions` (different sections of the same file), so it is an overlap note, not an ordering edge.

## Background
- The hook entry is `uv run mypy --no-namespace-packages --no-incremental` (`.pre-commit-config.yaml:18-22`). CI runs `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (`.github/workflows/ci.yml:27`) with no incremental flag, and `rules/toolchain.md:59-64` documents that CI-shaped command as the primary type-check step while naming only `--no-namespace-packages` as the CI-parity requirement; the same sentence notes the hook "adds `--no-incremental`" without giving a reason.
- The flag arrived in commit `56f41cc4f3b4c02934dd07c59984bb56e94d1155` (2026-07-17, "ci: run mypy pre-commit hook via project venv without incremental cache"), which replaced the `mirrors-mypy` remote hook with the current local hook. Its message states the reason the repository docs never carried: "avoiding both the dependency mismatch and incremental-cache staleness across pre-commit's stash/restore cycle for unstaged files". `git log -S "--no-incremental" -- .pre-commit-config.yaml` returns that one commit, and no file under `docs/` or `rules/` records a reason for the flag (`rg -n "no-incremental"` matches `rules/toolchain.md:64`, the hook config, one drift-test fixture, and archived procedure logs).
- The same question is already on record as `UNK-05` of the archived Plan whose timing work produced this Issue (`plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md:114`), whose adopted recommended option was "leave the hook unchanged and report it as a follow-up item, because removing it changes whether the hook's verdict matches CI".

## Problem
- The Issue's cost framing is stale. `mypy` is not the single slowest hook: `rules/toolchain.md:165-168` records `check-compat-shims` 24.97 s and `mypy` 24.56 s at `6004242a7` on 2026-12-13, 0.41 s apart and inside run-to-run noise, and the re-measurement on 2026-12-13 at HEAD `e6e0a5861` on the same 4-thread `Intel(R) N100` host gave 24.43 s and 24.48 s for `uv run pre-commit run mypy --all-files` (exit 0 both times; 24.74 s and 24.67 s at the earlier HEAD `43f827d898`). The Issue's 21.29 s is the 2026-12-12 `b8f2ccf25` figure.
- The Issue's Unresolved Question — whether the flag exists for CI parity or for cache correctness — is answered by measurement: cache correctness. CI has never passed the flag, so the hook is stricter than CI rather than divergent from it, and removing the flag would make the two invocations identical. `rules/toolchain.md:64`'s parity contract names `--no-namespace-packages`, not the incremental flag.
- What the flag prevents is reproducible. mypy 2.1.0 reuses a cached file while its mtime and size are unchanged, so a content change that preserves both yields a clean verdict from a warm cache and an error from `--no-incremental`: in the probe at `/tmp/opencode/mypyhook_probe2.py` the warm incremental run exited 0 ("Success: no issues found in 2 source files") while `--no-incremental` exited 1 with `src/b.py:3: error: "Unused "type: ignore" comment [unused-ignore]"`. Changing either mtime or size is detected: the repeat of that probe that kept mtime fixed but changed the size (32 B to 63 B) exited 1 from the warm run as well. The diverging error class is the `warn_unused_ignores` verdict `rules/toolchain.md:64` names as the CI-parity-sensitive one, and the scanned set holds 28 `# type: ignore` comment occurrences in 12 files at HEAD `e6e0a5861`. The pair was reproduced on 2026-12-13 by `/tmp/opencode/mypyhook_probe4/probe_cache.py`, which held mtime and size fixed: the warm run exited 0, `--no-incremental` exited 1 with `src/b.py:1: error: Unused "type: ignore" comment  [unused-ignore]`, and holding mtime while changing the size (29 B to 27 B) exited 1 from the warm run as well.
- What the flag costs is also reproducible. On the live file set (`pyproject.toml:127`: `scripts/`, `tests/eventbus`, `tools`; 731 source files at HEAD `e6e0a5861`, down from 745 at `43f827d898` through the tool retirements in `d21ed3071` and `7f3cdd262`) the fresh-cache costs are the same with and without the flag (23.82 s and 24.01 s with it, 24.06 s without it, measured at HEAD `e6e0a5861`) and the warm incremental run is 0.53 s: keeping the flag forgoes about 23.5 s on every commit that triggers the hook, and the repository's own gate path already runs mypy incrementally on the same file set (`tools/_validation_gate_toolchain.py:45-57`, measured 0.53 s warm at HEAD `e6e0a5861` with the same clean verdict, exit 0).
- The historical scenario the introducing commit names does not reproduce on this host. pre-commit's stash cycle is `git checkout -- .` followed by `git apply` (`.venv/lib/python3.14/site-packages/pre_commit/staged_files_only.py:23`, `:81`, `:86`), both of which rewrite the file and advance its mtime. In the throwaway-repo probe at `/tmp/opencode/mypyhook_probe3.py` a warm-cache hook run detected the change (`unused-ignore`, exit 1) in 0.33 s with the same verdict as `--no-incremental`, but that probe drove the hook with `pre-commit run mypy --all-files`, and `--all-files` makes pre-commit skip `staged_files_only` entirely, so its stash path was never exercised. The stash path was re-probed on 2026-12-13 by `/tmp/opencode/mypyhook_probe5/probe.py` through `pre-commit run mypy`, the staged-files-only mode `git commit` uses: with a warm incremental cache, a staged size-preserving change and an unrelated unstaged edit that forced the stash and restore, the hook reported `unused-ignore` and exited 1 in 0.34 s, the verdict matched `--no-incremental`, and the unstaged edit was restored. The mechanism behind that result is that `git checkout -- .` restores from the index rather than from `HEAD`, so the staged content stays in the working tree with the mtime its own write advanced, in both the stashed and the unstashed case.

## Reason for Change
- The Issue asks for a decision on the largest commit-time costs, and the decision now has an evidence base: the flag's purpose is identified, its cost is quantified, and its protection is demonstrated. Recording that evidence is what makes the remaining speed trade-off an owner decision instead of an unmeasured one, and the governance rules require that an open owner question be registered in the inventory rather than left as prose (`docs/00_governance/governance_01_documentation-policy.md:138`, `docs/00_governance/governance_04_documentation-checks.md:44`, `:339`, rule `GV-008`).

## Implementation Intent
- Keep the hook exactly as it is and change only what is read: replace the unexplained flag with a recorded reason, a cost figure and a verdict-parity statement in the canonical toolchain document, and move the open speed question into the Needs Confirmation inventory as `NC-022`. No configuration, CI or gate change is part of this Plan, because the measured answer to the Issue is "the flag has a demonstrated purpose" and the Issue itself reserves removal for the owner.

## Requirements
- `REQ-001`: record the with-flag and without-flag comparison on the live file set at a fresh cache and at a warm cache — command, wall time, exit code and verdict text for each run, with the host and date named — and state that the four verdicts are identical.
- `REQ-002`: record the cache-validity finding: mypy 2.1.0 reuses a cached file while mtime and size are unchanged, a change that preserves both is not detected by a warm run, a change that alters either is detected, and the undetected case is the `warn_unused_ignores` verdict class.
- `REQ-003`: record the pre-commit stash-and-restore result: with a warm incremental cache the hook path through `pre-commit run mypy` (staged-files-only mode, the mode `git commit` uses) reported the same verdict as `--no-incremental` and restored the unstaged edit, so the mechanism named in the introducing commit did not reproduce on this host.
- `REQ-004`: keep `.pre-commit-config.yaml:18-22`, CI's mypy step and the `mypy` gate command byte-identical, including their flags, order and file filters.
- `REQ-005`: record in `rules/toolchain.md` section 2 the flag's reason, the introducing commit, the fresh-versus-warm cost pair, the verdict-parity result, and a pointer to the owner item, inside the file's 20,480 B ceiling and without changing the command line documented there or the section 6 hook-cost record.
- `REQ-006`: register the owner decision as `NC-022` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 2 `Active Items` with all fifteen fields the section requires and `Status: open`.
- `REQ-007`: keep every existing gate-parity, governance and size checker green without adding a new test module.

## Implementation Target Files
**Freeze status**: Frozen (`rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze) — Initial validation ran on every row at Step 8b; the pre-freeze checks
(`tools/finalize_plan.py --apply`) passed, and the overlap report
(`tools/check_plan_target_overlaps.py`: one finding on `rules/toolchain.md`, judged
compatible in `Assumptions`) passed. Re-checked at HEAD `e6e0a5861`, where the report
is clean because the overlapping `cancelexec001` Plan is archived.)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | section 2 records why `--no-incremental` stays, the commit that introduced it, the fresh-versus-warm cost pair, the identical-verdict result, and a pointer to the owner item; the documented command line, the section 6 hook-cost paragraph and the size ceiling are left as they are | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-007`, `AC-1`, `AC-2`, `AC-3`, `AC-4`, `AC-5`, `AC-7` | section 2 (`:59-64`) already names the flag with no reason and already states the CI-parity rule for `--no-namespace-packages`; section 6 (`:165-173`) already records `mypy` 24.56 s and `check-compat-shims` 24.97 s at `6004242a7`, so section 2 gains only the fresh-versus-warm pair and the verdict result, not a second copy of the hook list; `tools/check_skill_size.py --headroom rules/toolchain.md` reports 15,512 B against the 20,480 B limit (4,968 B headroom) and `rules/toolchain.md` has no row in `tools/check_skill_size_baseline.txt`, so growth stays permitted under the limit (checked in Step 3) | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | add `NC-022` to Part 2 `Active Items`, after the `NC-021` entry and before `## Part 3`, with the fifteen fields Part 2 requires and `Status: open` | `REQ-006`, `REQ-007`, `AC-6` | Part 2 states the fifteen required fields at `:242` and the Status, Priority and Blocking vocabularies at `:246-262`; the highest registered id is `NC-021` (`:442-459`) and `## Part 3` starts at `:460`, so the new entry is inserted between them; `uv run python tools/check_needs_confirmation_inventory.py` reports "No issues found." with exit 0 today (checked in Step 3) | `tools/check_needs_confirmation_inventory.py` (checker, run directly: `rg -l "needs_confirmation" tests/` reports no pytest module for it) | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.pre-commit-config.yaml` | rows 18-22 hold the hook whose entry `uv run mypy --no-namespace-packages --no-incremental` (`:20`), `pass_filenames: false` (`:22`) and `types: [python]` (`:23`) `REQ-004` keeps unchanged | `REQ-004` |
| `.github/workflows/ci.yml` | `:27` is CI's mypy step, which has never carried the flag and is the reference for the parity statement `REQ-001` records | `REQ-001`, `REQ-004` |
| `pyproject.toml` | `:125-133` is the `[tool.mypy]` block both invocations read (`files = ["scripts/", "tests/eventbus", "tools"]`, `python_version = "3.13"`, `warn_unused_ignores = true`) and `:134-143` the two overrides; `:129` is the `scripts/agent\.py` exclusion | `REQ-001`, `REQ-002` |
| `tools/_validation_gate_toolchain.py` | `:45-57` is the `mypy` gate command, identical to CI's and without the flag; it is the evidence that the repository already trusts an incremental mypy run in its gate path | `REQ-004`, `REQ-005` |
| `tests/tools/test_run_validation_gates.py` | `:157` asserts a `mypy` gate exists in the mapping, and `:470-481` shows the drift checker treats `uv run mypy --no-incremental` as a non-tool hook entry, so nothing pins the flag and no test changes | `REQ-007` |
| `tools/_validation_gate_drift.py` | the drift report the `validation-gates-drift` hook runs and that must stay green while the hook entry stays unchanged | `REQ-007` |
| `.gitignore` | `:181-184` gitignores `.mypy_cache/`, `.dmypy.json` and `dmypy.json`, the artifacts the incremental modes read and write | `REQ-002` |
| `plans/done/20261212-214456_hookperf001_hook-and-suite-timing.md` | `:114` is `UNK-05`, the earlier record of this question and its adopted recommended option, and `:32` is the HEAD re-measurement whose hook costs this Plan re-confirms | `REQ-001` |
| `tools/check_skill_size.py` | `:51-60` names `rules/*.md` among the covered instruction files with a 20,480 B limit and `:88-115` is the ceiling logic that reports a violation only above the limit or above a baselined ceiling | `REQ-005` |
| `tools/check_needs_confirmation_inventory.py` | `:78-95` are the field regexes and `:184-251` the Part 2 entry parser that the `NC-022` row must satisfy, and `:253-330` the stale-marker and untracked-marker checks that must stay clean | `REQ-006`, `REQ-007` |
| `docs/00_governance/governance_04_documentation-checks.md` | section 3 (`:81-100`) documents what the inventory check enforces and `:339` is rule `GV-008`, the review rule the new entry's metadata is measured against | `REQ-006` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the Plan's record names the four runs with their exact commands, wall times, exit codes and verdict text, on the `Intel(R) N100` 4-thread host on 2026-12-13 at HEAD `e6e0a5861`, and states that all four verdicts were identical (`Success: no issues found in 731 source files`, exit 0).
- `AC-2` (`REQ-002`): the record states mypy 2.1.0's validity rule as measured — reuse while mtime and size are unchanged, detection when either changes — with both exit codes and the `unused-ignore` error text, and names the 28 `# type: ignore` comment occurrences in 12 files as the affected population.
- `AC-3` (`REQ-003`): the record states that a real `pre-commit run mypy` (staged-files-only mode) in a throwaway repository with a warm incremental cache reported the same verdict as `--no-incremental` (exit 1, `unused-ignore`) in 0.34 s and restored the unstaged edit, and that the mechanism named in `56f41cc4f3` did not reproduce on this host.
- `AC-4` (`REQ-004`): `git diff --exit-code .pre-commit-config.yaml .github/workflows/ci.yml` reports no change, and `tools/_validation_gate_toolchain.py` is untouched in the commit's diff.
- `AC-5` (`REQ-005`): `rules/toolchain.md` section 2 carries the reason, the commit id, the fresh-versus-warm pair and the parity result, the command line printed in section 2 is byte-identical to before, section 6's hook-cost paragraph is unchanged, and `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` reports the file at or below 20,480 B.
- `AC-6` (`REQ-006`): `uv run python tools/check_needs_confirmation_inventory.py` reports no issues with exit 0, and the `NC-022` entry carries all fifteen Part 2 fields with `Status: open`.
- `AC-7` (`REQ-007`): `uv run pre-commit run --all-files`, `uv run python tools/run_validation_gates.py`, `uv run pytest tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py tests/tools/test_check_tool_descriptions_sync.py` and `uv run python tools/check_workitem_structure.py --file plans/20261213-170138_mypyhook001_measure-the-mypy-hook.md` all exit 0.

## Tests
- `REQ-007`: no new test module. The hook's parity tests read `.pre-commit-config.yaml` and must stay green unchanged: `tests/tools/test_run_validation_gates.py` (113 nodes, including the gate-mapping presence check at `:157` and the non-tool-hook-entry parametrization at `:470-481`) and `tests/tools/test_no_compatibility_policy_gate.py`.
- `REQ-006`: `uv run python tools/check_needs_confirmation_inventory.py` is the checker that validates the new inventory row; no pytest module covers it.
- `REQ-005`: `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` bounds the edit to the covered-instruction-file ceiling.

## Documentation Impact
- Yes, two documents, driven by `REQ-005` and `REQ-006`. `rules/toolchain.md` section 2 is the canonical toolchain contract and gains the flag's reason and measurements. The owner-facing open question goes to the governance document `docs/00_index.md:87` names for unconfirmed claims (Issue and Uncertainty Management, Part 2 inventory). `docs/00_index.md` itself needs no new row: both targets are already listed there (`docs/00_index.md:19`, `:87`).

## Assumptions
- Measurements are on the same host `rules/toolchain.md:165` names: `Intel(R) N100`, `nproc` 4, 2026-12-13, repository HEAD `e6e0a5861`, mypy 2.1.0 (compiled) from the project venv.
- The cache-validity rule is established by observed behaviour (the probe pair that changed size but held mtime, against the pair that held both), not by reading mypy's source; the on-disk layout observed was `.mypy_cache/3.13/cache.N.db` with a `files2(path, mtime, data)` table holding 9,139 rows at filing and 9,145 at HEAD `e6e0a5861`.
- The working tree's `.mypy_cache` (40 MB) is already warm for the current tree: a warm incremental run of the documented gate command took 0.53 s with a clean verdict at HEAD `e6e0a5861`, so keeping `--no-incremental` forgoes a cache benefit that is actually available today rather than a hypothetical one.
- Compatible overlap, judged at Step 8b and re-checked at HEAD `e6e0a5861`: `rules/toolchain.md` was also a modification target of the `cancelexec001` Plan, whose row for this file reads "refresh the section 6 five-slowest-tests timing statement with the re-measured value for this node and the re-sorted list"; that Plan is now archived at `plans/done/20261213-151930_cancelexec001_the-mdq-cancellation-drain.md` and `tools/check_plan_target_overlaps.py` reports no finding for this file today. This Plan writes only section 2, that Plan writes only section 6, `rg -n "no-incremental"` reports no match in that Plan document, and neither record is an input to the other, so the two designs do not contradict each other and no ordering follows from the overlap. The only shared constraint is the 20,480 B covered-instruction-file ceiling, with 4,968 B of headroom today and both edits measured in hundreds of bytes, so neither Plan approaches it.
- `NC-022` is the next free id: Part 2's registered entries end at `NC-021`, and the inventory documents resolved items as removed rather than closed, so ids are not reused.
- Keeping the flag is the recommended option this Plan acts on, matching the Issue's own Constraint and AI Implementation Instruction (owner confirmation precedes any removal) and the `UNK-05` recommended option already adopted in the archived Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the undetected-change case is reachable through this repository's real tooling, which would need a write that preserves both mtime and size (a tool that restores mtimes, a filesystem with 1 s mtime granularity, or a git configuration that skips rewriting a file) | Every write path measured here advanced mtime: the probe that held mtime and size is the only reproducible case, and the pre-commit stash and restore path rewrote the file. Other hosts, filesystems and git configurations were not measured | The owner decision recorded as `NC-022` states the risk as the measured case; a follow-up measurement on any host that restores mtimes would narrow it | False |
| UNK-02 | Whether the same verdict pair holds on CI's runner | CI always checks out a fresh tree, so a warm-cache comparison cannot be produced from this host, and the Issue itself lists this as unresolved | Not measured in this Plan (the Issue places it out of reach); `NC-022` records it as part of what the owner decision covers | False |
| UNK-03 | Whether the measured saving applies to a typical commit rather than only to the full-tree worst case | `rules/toolchain.md:168-170` measures 5.116 s for a docs-only staged set that skips the mypy hook, and the hook triggers on staged `types: [python]` changes only, but no per-commit trigger rate is recorded anywhere | The recorded text states the saving as per-trigger, matching the existing cost record in section 6; no measurement is required to keep the text true | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Medium: it is the canonical type-check contract every procedure and every gate transcription is checked against, so an inaccurate sentence here propagates into procedures; no code path executes it | 15 | 1 (two spellings of one author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low: one inventory entry in the highest-churn governance ledger in this window; a wrong entry is caught by `tools/check_needs_confirmation_inventory.py` and by rule `GV-008` review | 65 | 1 (two spellings of one author) | not applicable (rsynced) |

## Design
- Where each fact goes: `rules/toolchain.md` section 2 carries the decision-relevant facts (the flag's reason, the commit that introduced it, the fresh-versus-warm pair, the identical-verdict result and the `NC-022` pointer) because section 2 is where the mypy flags and the CI-parity rule are already stated (`:59-64`). Section 6 (`:165-173`) already records the per-hook wall times, so this Plan adds no duplicate timing list there; it leaves section 6 untouched so the two records stay independently checkable.
- What the recorded reason is, in the form the evidence supports: the flag makes the hook re-check every scanned file from scratch, which is the only mode measured to catch a content change that preserves mtime and size; it is not required for CI parity, because CI (`.github/workflows/ci.yml:27`), the gate (`tools/_validation_gate_toolchain.py:45-57`) and the documented primary command (`rules/toolchain.md:59`) all run mypy incrementally today. The asymmetry the record must state plainly is that the hook is the only strict path left.
- Where the decision stays open, and why that is the correct resting place: keeping the flag is a ~23.5 s-per-trigger cost accepted for a protection demonstrated only by an artificially mtime-preserving write. That is an owner judgement about verification strictness, not an implementation finding, so it belongs in the Needs Confirmation inventory with the measurement attached, and the repository text records the current choice and its reason rather than an unexplained flag.
- Why no code change is proposed: the Issue's Out-of-Scope list forbids cache placement, scan narrowing and hook splitting, the Issue's Constraint reserves removal for the owner, and the gate-parity tests plus `tools/_validation_gate_drift.py` show nothing in the enforcement layer depends on the flag. A Plan that changed the hook would be acting on an unapproved owner decision.
- Shape of the `NC-022` entry: `Source File` `rules/toolchain.md`, `Section` "2. Type check", `Line Number` the line the Plan's own edit lands on, `Question` whether the hook keeps the cold run or accepts the measured warm-cache verdict, `Evidence` the commit and the probe verdict pair, `Impact` the ~23.5 s per trigger against the demonstrated stale-verdict class, `Required Action` the owner records the choice, `Status` open, `Assigned To` maintainer, `Last Reviewed` the filing date, `Priority` Low, `Related NC` None, `Resolution Target` the recorded decision in `rules/toolchain.md` section 2 plus the hook entry, `Blocking` None.

## Implementation steps
The two record phases run in the order of the `Implementation Target Files` rows (row 1
first), because the `NC-022` `Line Number` field is the line the section 2 edit lands on: the
inventory entry is written after the toolchain edit it points at.

1. **Phase 1: Record the reason and the measurements**
   - [ ] Rewrite the flag sentence in `rules/toolchain.md` section 2 so it names the introducing commit, states that CI and the gate run mypy incrementally, records the identical verdicts and the 23.82 s / 24.01 s with-flag, 24.06 s fresh without-flag, 0.53 s warm pair measured at HEAD `e6e0a5861` on the 2026-12-13 `Intel(R) N100` run, records the mtime-and-size validity rule and the pre-commit stash-path result, and points at `NC-022`; keep the section 2 command line byte-identical (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`; `rules/toolchain.md`)
   - [ ] Run `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` before and after the edit and confirm the ceiling is unchanged and the file stays at or below 20,480 B (`REQ-005`, `REQ-007`)
2. **Phase 2: Register the owner decision**
   - [ ] Add the `NC-022` entry to `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 2 `Active Items`, between the `NC-021` entry and `## Part 3`, with the fifteen fields Part 2 requires and a `Line Number` read from the edited `rules/toolchain.md` (`REQ-006`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Run `uv run python tools/check_needs_confirmation_inventory.py` and require the "No issues found." result with exit 0 (`REQ-006`, `REQ-007`)
3. **Phase 3: Verification**
   - [ ] Confirm the frozen boundary held: `git diff --exit-code .pre-commit-config.yaml .github/workflows/ci.yml` reports no change and `tools/_validation_gate_toolchain.py` is absent from the commit's diff (`REQ-004`)
   - [ ] Re-measure the hook with `uv run pre-commit run mypy --all-files` and record the wall time against the 24.56 s figure in `rules/toolchain.md:165-168`; no document edit follows unless the figure moves beyond run-to-run noise (`REQ-001`)
   - [ ] Run `uv run pre-commit run --all-files`, `uv run python tools/run_validation_gates.py` and `uv run pytest tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py`; all must exit 0 (`REQ-007`)
   - [ ] Deployment check: `N/A: no code, service, schema or deployment file changes; the two edited documents are rsynced by `deploy.sh` with no service restart and no `init_db.sh` step`

### Release units
N/A: no release unit: each phase passes validation alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Governance consistency (inventory structure and metadata) | `uv run python tools/check_needs_confirmation_inventory.py` | `No issues found.`, exit 0; `NC-022` parses with all fifteen fields and `Status: open` |
| `rules/toolchain.md` | Size budget for a covered instruction file | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | at or below the 20,480 B ceiling with a positive headroom and the same ceiling value reported before and after |
| `rules/toolchain.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Applicable gate run for a docs-only diff | `uv run python tools/run_validation_gates.py` | every applicable gate `Pass`, exit 0 |
| `.pre-commit-config.yaml` (read-only boundary) | Hook-set integrity after a documents-only change | `uv run pre-commit run --all-files` | every hook `Passed` or `Skipped`, exit 0, with `mypy` still `Passed` |
| `tests/tools/test_run_validation_gates.py`, `tests/tools/test_no_compatibility_policy_gate.py` | Existing gate-parity regression suite | `uv run pytest tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py` | all nodes pass, exit 0 |

## Risks
- **Risk**: recording a reason makes the flag look permanent and closes the speed question the Issue opened. → **Mitigation**: the recorded text names the cost, names the only demonstrated benefit, and points at `NC-022`, whose `Required Action` is the owner's decision; the inventory keeps the item open until that decision is written back.
- **Risk**: a stale timing record. The hook costs recorded in `rules/toolchain.md:165-168` are already revision- and host-specific, and this Plan adds another measurement line. → **Mitigation**: the new text names the revision, host and date in the same sentence form the existing record uses, adds no second copy of the section 6 hook list, and Phase 3 re-measures the hook before the Plan closes.
- **Risk**: `rules/toolchain.md` is the file the `cancelexec001` Plan also edits, so two Plans editing one covered instruction file can conflict. → **Mitigation**: the overlap is recorded as compatible in `Assumptions` with the section each Plan writes named, the 4,968 B headroom is recorded, and the Plan ordering tool reports the overlap as a note rather than an ordering edge.
- **Risk**: the high-churn inventory document (65 commits in 30 days) can collide with unrelated edits to `NC-` numbering. → **Mitigation**: `NC-022` is chosen from the highest registered id at filing time (`NC-021`), and `tools/check_needs_confirmation_inventory.py` is run immediately after the edit rather than at Plan close.
- **Risk**: the plan's central claim rests on three single-host probes. → **Mitigation**: each measurement is reported with its command, exit code and probe path under `/tmp/opencode/` so it can be re-run, `UNK-01` states what was not measured, and no code behaviour changes, so a wrong measurement costs a corrected document line, not a broken pipeline.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: record the reason, commit id, cost pair and parity result in `rules/toolchain.md` section 2, with the size check before and after | Pending | — | — | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005` |
| 2 | Phase 2: register `NC-022` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` and run the inventory checker | Pending | — | — | `REQ-006` |
| 3 | Phase 3: verify the frozen boundary, re-measure the hook, and run the full pre-commit, gates and parity suites | Pending | — | — | `REQ-004`, `REQ-007` |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| NC-022 | 1 | Needs Confirmation inventory entry (owner decision) | open | maintainer | — |
| implementations/20261213-233323_01_rules_toolchain.md.md | 1,2 | Procedure | Pending | — | — |
| implementations/20261213-233323_02_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261212-215343_mypyhook001_measure-the-mypy-hook.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-170138
- **Evidence revision**: e6e0a5861199b055cc8da9d0a2fcfd95cb7acdef
- **Related target files**: `rules/toolchain.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` rows 1-2 and `Acceptance Criteria` row 1; measured 2026-12-13 at HEAD `e6e0a5861` on the 4-thread `Intel(R) N100` host: 23.82 s and 24.01 s with `--no-incremental` at a fresh and a warm cache dir, 24.06 s incremental at a fresh cache, 0.53 s incremental warm, every run exit 0 with `Success: no issues found in 731 source files` | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-7 | `uv run pre-commit run mypy --all-files` | Confirmed by repository evidence |
| REQ-002 | Issue `Unresolved Questions` row 1; `/tmp/opencode/mypyhook_probe2.py` warm incremental exit 0 versus `--no-incremental` exit 1 with `src/b.py:3: error: Unused "type: ignore" comment [unused-ignore]` when mtime and size are preserved, and exit 1 from the warm run when only mtime is preserved and the size changes | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-7 | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` versus the same command with `--no-incremental` | Confirmed by repository evidence |
| REQ-003 | Commit `56f41cc4f3b4c02934dd07c59984bb56e94d1155` message; `/tmp/opencode/mypyhook_probe5/probe.py` reports exit 1 with `unused-ignore` in 0.34 s from a warm-cache `pre-commit run mypy` (staged-files-only mode) on a staged size-preserving change, matching `--no-incremental`, with the unstaged edit restored; `/tmp/opencode/mypyhook_probe3.py` reached the same verdict but through `--all-files`, which skips the stash | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-7 | `uv run python /tmp/opencode/mypyhook_probe5/probe.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Constraints` rows 1-2; `.pre-commit-config.yaml:18-22`; `.github/workflows/ci.yml:27`; `tools/_validation_gate_toolchain.py:45-57` | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-7 | `git diff --exit-code .pre-commit-config.yaml .github/workflows/ci.yml` | Explicit in issue |
| REQ-005 | Issue `Documentation Impact`; `rules/toolchain.md:59-64` names the flag with no reason while stating the `--no-namespace-packages` parity rule, and `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` reports 15,512 B against the 20,480 B limit | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-7 | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | Explicit in issue |
| REQ-007 | Issue `Testing Expectations`; `tests/tools/test_run_validation_gates.py:157` asserts the `mypy` gate exists and `:470-481` shows the drift checker treats `uv run mypy --no-incremental` as a non-tool hook entry | `rules/toolchain.md` | 1 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-7 | `uv run pytest tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py -q` | Explicit in issue |
| REQ-006 | Issue `Required Changes` row 3 (`Needs Confirmation item for the owner`); `docs/00_governance/governance_03_issue-and-uncertainty-management.md:242` lists the fifteen fields, `:442-459` is `NC-021`, `:460` starts `## Part 3`; `docs/00_governance/governance_04_documentation-checks.md:339` is rule `GV-008` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 2 | AC-6 | `uv run python tools/check_needs_confirmation_inventory.py` | Explicit in issue |
| REQ-007 | Issue `Testing Expectations`; `tests/tools/test_run_validation_gates.py:157` asserts the `mypy` gate exists and `:470-481` shows the drift checker treats `uv run mypy --no-incremental` as a non-tool hook entry | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 2 | AC-6 | `uv run pytest tests/tools/test_run_validation_gates.py tests/tools/test_no_compatibility_policy_gate.py -q` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-233323 -->
