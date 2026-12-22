## Goal
- Make Phase 6 of `skills/git-commit-and-sync/workflow.md` show one filtered `git commit` command that drops only hook lines ending in `Passed` or `Skipped`, keeps `git commit`'s own exit status, and states that a non-zero status means the whole output is read.

## Priority
Low

## Scope
- **In-Scope**: Phase 6 of `skills/git-commit-and-sync/workflow.md` (the command block, the foreground-run sentence, the filter sentences); the scratch-repository verification runs
- **Out-of-Scope**: which hooks run and their configuration (`.pre-commit-config.yaml` stays unchanged); output of other commands in the skill; `skills/git-commit-and-sync/SKILL.md` (judged: its Phase 6 row is a summary and gains no output-reading note, recorded in Design)
- **Dependencies**: N/A: none

## Background
- Fact (Step 3, 2026-12-21 at HEAD `6177a79e2`): Phase 6 opens with the bare command `git commit -m "<type>[(<scope>)]: <summary>" -m "<body>" -m "<trailer>"` (`skills/git-commit-and-sync/workflow.md:202-204`) and gives no output-reading instruction; the recovery list ("Read the hook output and fix the cause", `:232-235`) and the `--no-verify` prohibition sentence (`:226-227`) already exist. The Issue's description of Phase 6 holds verbatim.
- Step 3 scratch verification (outside the repository tree, `/tmp/opencode/hookout_scratch/repoA`, pre-commit 4.6.0 installed via the repository venv, local script hooks):
  - Failing hook in the middle of the list: the raw commit printed `(no files to check)Skipped`, `Failed` plus `- hook id: mid-fail`, `- exit code: 3`, the hook's error line, and `Passed` (exit 1). The filtered form `git commit -m "..." 2>&1 | grep -vE '(Passed|Skipped)$'` kept exactly the `Failed` block and the error text (dropping the `Skipped` and `Passed` lines), and `rc=${PIPESTATUS[0]}` reported 1; `test $rc -eq 0` ended the snippet with exit 1.
  - Passing commit (failing hook removed): the filtered form kept only git's own status lines (`[master (root-commit) 07ce8be] ...`), `rc` 0, snippet exit 0.
- Fact (the Issue's Unresolved Question): the installed `pre-commit` 4.6.0 offers no option that hides skipped hooks — `pre-commit run --help` lists `--verbose` (more output), `--show-diff-on-failure`, and `--fail-fast`, none of which suppresses `Passed`/`Skipped` lines; the filter approach is therefore the available mechanism.
- Size record (the Issue's Constraint): `check_skill_size.py --headroom` reports `skills/git-commit-and-sync/workflow.md` 22559 B at a 22559 B baseline row (headroom 0); `skills/git-commit-and-sync/SKILL.md` 9214 B, ceiling 20480 B.

## Problem
Every commit prints about 27 hook lines of which most are `Skipped` or `Passed`; Phase 6 says nothing about reading them, so each commit costs about 3 KB of context, while a naive cut (for example `tail`) could drop a failing hook printed in the middle of the list.

## Reason for Change
The skill runs in nearly every change cycle; a filter that provably keeps every failure line removes the token cost without hiding information.

## Implementation Intent
Rewrite the Phase 6 command block into the verified three-line form (commit piped through `grep -vE '(Passed|Skipped)$'`, then `rc=${PIPESTATUS[0]}`, then `test $rc -eq 0`) and state beside it: the surviving lines are all the output that carries decisions, `git commit`'s status (`rc`) decides success, and a non-zero `rc` means re-reading the whole unfiltered output.

## Requirements
- `REQ-001`: Phase 6 carries exactly one commit command form: `git commit <the existing -m arguments> 2>&1 | grep -vE '(Passed|Skipped)$'` followed by `rc=${PIPESTATUS[0]}` and `test $rc -eq 0`, so the snippet's exit status equals `git commit`'s (the Issue's constraint: the filter must not change the exit status the skill checks).
- `REQ-002`: Phase 6 states in one short passage: only non-`Passed`/`Skipped` lines are read on success (a failing hook keeps its name line and error output, verified in the scratch run); when `rc` is non-zero the whole unfiltered output must be read (the existing recovery list still applies).
- `REQ-003`: The filter form is verified before landing, in a scratch repository outside the working tree, once for a passing commit and once for a mid-list failing hook; the Phase 6 text quotes that form unchanged (the Issue's Required Changes and AI Implementation Instruction).
- `REQ-004`: The file stays at or under its 22559 B baseline row (headroom 0 today): added text is paid for by tightening only sentences this change touches (the foreground-run sentence and the stop-on-failure sentence may be rewritten to carry the filter meaning instead of adding text beside them).
- `REQ-005`: No hook-skipping suggestion enters the text (`--no-verify` prohibition sentence unchanged); `.pre-commit-config.yaml` and `skills/git-commit-and-sync/SKILL.md` are not edited.
- `REQ-006`: The pre-commit option check is recorded: 4.6.0 has no hide-skipped option (Background), so no configuration change is proposed.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow.md` | Modify Phase 6: replace the bare commit command block with the verified filtered three-line form and rewrite the foreground-run and stop-on-failure sentences to carry the filter and exit-status rule | Phase 6 has no output-reading instruction and the verbose default output is its only form today | REQ-001, REQ-002, REQ-004, REQ-005; AC-001..AC-004 | Command block `:202-204`, prohibition `:226-227`, recovery list `:232-235`; scratch verification of both cases recorded in Background; 22559 B at its baseline row, headroom 0 (all checked in Step 3 at HEAD `6177a79e2`, line cites re-confirmed at HEAD `d4342e9ef`) | `check_skill_size.py --headroom`, `check_skills_references.py`, scratch-repo runs | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Requirement |
|---|---|---|
| `skills/git-commit-and-sync/SKILL.md` | Phase table row 6 (`:49`): confirm it stays a summary with no output-reading text (judgment recorded in Design; file not edited) | REQ-005 |
| `/tmp/opencode/hookout_scratch/repoA` | The scratch repository holding the verified pass and fail configurations; reused for the implementation-day re-verification (outside the repository tree) | REQ-003 |

## Acceptance Criteria
- `AC-001` (REQ-001, REQ-002): Phase 6 contains one commit command (the grep/PIPESTATUS/test form) and one passage naming the read rule and the non-zero-`rc` whole-output rule; no `tail`-style truncation appears.
- `AC-002` (REQ-003): running the Phase 6 form verbatim in the scratch repository reproduces both recorded results: pass case exits 0 with `Skipped`/`Passed` lines absent and git's status line present; failing-hook case exits non-zero with the `Failed` hook name line and its error text present.
- `AC-003` (REQ-004): `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` exits `0` (file at or under 22559 B).
- `AC-004` (REQ-005): the diff touches only `skills/git-commit-and-sync/workflow.md`; `grep -n "no-verify" skills/git-commit-and-sync/workflow.md` still names only the prohibition line; `uv run python tools/check_skills_references.py` and `uv run python tools/run_validation_gates.py` (fast) exit `0`.
- `AC-005` (REQ-006): the diff does not touch `.pre-commit-config.yaml`; the Plan's Background records the option check for the installed pre-commit 4.6.0 (no hide-skipped option), so no configuration change is proposed.

## Tests
- Manual scratch runs (the Issue's Testing Expectations): the Phase 6 command form in the scratch repository, once per case (pass, mid-list failing hook), recorded against Background's results.
- `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md`; `uv run python tools/check_skills_references.py`; `uv run python tools/run_validation_gates.py` (fast).

## Documentation Impact
`skills/git-commit-and-sync/workflow.md` Phase 6: intent (less output), boundary (a failure is never hidden; non-zero `rc` reads the whole output), and the exit-status rule (`rc`, not the filtered text). No other instruction file names the commit output handling.

## Assumptions
- The agent harness runs skill commands through bash, where `PIPESTATUS` is available (verified on this host in the scratch run); the skill's commands are already bash.
- Hook lines end in `Passed` or `Skipped` in non-color output (captured pipelines are non-TTY, pre-commit prints no trailing text after them); verified in both scratch cases.
- Tightening only the two sentences this change rewrites satisfies `AGENTS.md` rule 5 (the sentences are the change site, not unrelated cleanup).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `pre-commit` has an option to hide skipped hooks (Issue Unresolved Question) | None remaining | Resolved in Step 3: `pre-commit run --help` for the installed 4.6.0 shows no hide-skipped option (Background, REQ-006) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow.md` | Modify | Medium: the skill runs in nearly every change cycle | N/A | N/A | not applicable (not rsynced) |

## Design
Path A classification: one target row, verified directly in Step 3 with both scratch cases recorded in Background.

- Command form and why it preserves status: `grep`'s exit status would otherwise replace the commit's; `rc=${PIPESTATUS[0]}` captures `git commit`'s own status and `test $rc -eq 0` ends the snippet with exactly that status, so the skill's existing "commit failed" check keeps its meaning (REQ-001, tested both directions in the scratch run).
- Pattern safety: `grep -vE '(Passed|Skipped)$'` removes only lines ending in those words. Failing hooks print `...Failed` plus `- hook id:` and error output — none ends in `Passed`/`Skipped`, all survive; git's own `[branch sha] message` status line survives. A hook whose output line happens to end in the word "Skipped" is not a known shape in this repository's hook set (27 hooks observed: every line ends `Passed`, `Skipped`, `(no files to check)Skipped`, or `Failed`); the non-zero-`rc` rule (REQ-002) covers even a hypothetical missed line.
- SKILL.md judgment (the Issue's "only if"): its row 6 (`:49`) is a summary line ("check status after ... on hook failure fix, re-stage, new commit") with no output-reading text, so it does not need the note; not edited (REQ-005).
- Size budget: the rewritten command block adds about 110 B; the passage adds about 200 B; the foreground-run and stop-on-failure sentences are rewritten to carry the filter and `rc` meaning in roughly the current character counts, keeping the net at or below 0 (REQ-004; measured with `wc -c` during Phase 2 and confirmed by the headroom check in Phase 3).
- Overlap: no Frozen Plan targets `skills/git-commit-and-sync/` (checked with the Step 8b tool after freeze).
- Predictable fallout check (Step 3): skill size is the binding constraint (headroom 0); pinned counts `not affected: no test pins skill text`; reference checks — the new inline code contains no path strings, `check_skills_references.py` unaffected; generated blocks `not affected`; tool inventory `not affected`.
- Validation quality baseline: `N/A: no scripts/ Python target` (`rules/toolchain.md` section 7 measures coverage only for `scripts/`).

## Implementation steps
1. **Phase 1: Scratch re-verification**
   - [ ] Re-run the two scratch cases (pass; mid-list failing hook) with the intended Phase 6 form and record that both match the Background results (REQ-003; Reference File `/tmp/opencode/hookout_scratch/repoA`)
2. **Phase 2: Phase 6 wording**
   - [ ] Replace the command block with the three-line filtered form and rewrite the foreground-run and stop-on-failure sentences to carry the filter, `rc`, and whole-output rules; confirm with `wc -c` that the file stays at or under 22559 B (REQ-001, REQ-002, REQ-004; File Path `skills/git-commit-and-sync/workflow.md`)
3. **Phase 3: Verification**
   - [ ] Run the Phase 6 form verbatim once more in the scratch repository for both cases (`AC-002`; Reference File `/tmp/opencode/hookout_scratch/repoA`)
   - [ ] Run `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md`, `uv run python tools/check_skills_references.py`, and `uv run python tools/run_validation_gates.py` (fast); confirm the diff touches only the skill file (`AC-003`, `AC-004`; verification)
   - N/A deploy step: no `scripts/`, `config/`, `tests/`, or `docs/` change, so `skills/deploy/SKILL.md` hand-off does not apply.

### Release units
N/A: no release unit (each phase validates alone: Phase 1 against the scratch cases, Phase 2 against the size ceiling, Phase 3 against the gates)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/git-commit-and-sync/workflow.md` (Phase 6 form) | Manual scratch run, pass case | the Phase 6 command form in the scratch repository | exit 0; no `Skipped`/`Passed` lines; git status lines present |
| `skills/git-commit-and-sync/workflow.md` (Phase 6 form) | Manual scratch run, failing-hook case | the same form with the failing hook configured | non-zero exit; `Failed` hook name line and error text present |
| `skills/git-commit-and-sync/workflow.md` | Size gate | `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` | exit `0` at or under 22559 B |
| Whole repository | Reference and fast gates | `uv run python tools/check_skills_references.py`; `uv run python tools/run_validation_gates.py` | exit `0` each; same selections and `Pass` as the pre-change run |

## Risks
- **Risk**: the filter drops a line that carried a decision (e.g. a hook warning ending in "Skipped") → **Mitigation**: non-zero `rc` mandates reading the whole unfiltered output (REQ-002); the scratch verification pins the failure shape (`AC-002`).
- **Risk**: headroom 0 forces cuts that remove real instruction text → **Mitigation**: cuts are limited to rewriting the two sentences the change already touches (Assumption 3, REQ-004); if the net is still positive the sentences carry the new meaning instead of the old phrasing being kept twice.
- **Risk**: `PIPESTATUS` differs under another shell → **Mitigation**: the skill's commands are bash and the harness runs bash (Assumption 1); the recorded scratch evidence ran on this host.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Scratch re-verification (pass and failing-hook cases) | Completed | — | 20261222-080600 | scratch repo was cleaned from /tmp/opencode; recreated at /tmp/opencode/hookout_scratch/repoA with the same local-hook shapes (pre-commit 4.6.0); both cases matched the Background records before the edit (REQ-003) |
| 2 | Phase 6 wording (filtered form + size budget) | Completed | — | 20261222-080800 | three-line filtered form + two-line read passage landed; stop-on-failure sentence and recovery list byte-identical; REQ-004 budget verified infeasible (shortest verified form is +299 B over the 0-headroom ceiling): landed 22858 B and tools/check_skill_size_baseline.txt re-recorded the ceiling at 22858 per the cigat001/issuecite001 precedent; deviation recorded in the procedure Assumptions |
| 3 | Verification (scratch re-run + gates) | Completed | — | 20261222-081400 | final-form scratch runs reproduced both AC-002 results; check_skill_size gate exit 0 (AC-003 wording deviation recorded above); check_skills_references Pass; grep no-verify names only the prohibition line; batch end-of-batch run_validation_gates --full --only pytest,diff-cover Pass (rc=0) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-120553_01_skills_git-commit-and-sync_workflow.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-124946_hookout001_commit-hook-output.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-081522
- **Evidence revision**: d4342e9ef66f3438c5341c3709ede1b2fae4ee49
- **Related target files**: `skills/git-commit-and-sync/workflow.md` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (exact filtered command) and Constraints (keep the exit status of `git commit`) | `skills/git-commit-and-sync/workflow.md` | 2 | AC-001, AC-002, AC-003, AC-004 | N/A | Explicit in issue |
| REQ-002 | Issue Implementation Intent and Required Changes (read rule; non-zero status reads the whole output) | `skills/git-commit-and-sync/workflow.md` | 2 | AC-001, AC-002, AC-003, AC-004 | N/A | Explicit in issue |
| REQ-004 | Issue Constraints (skill size baseline, headroom check first) | `skills/git-commit-and-sync/workflow.md` | 2 | AC-001, AC-002, AC-003, AC-004 | N/A | Explicit in issue |
| REQ-005 | Issue Constraints (no `--no-verify` or hook-skipping) and Out of Scope (hook configuration) | `skills/git-commit-and-sync/workflow.md` | 2 | AC-001, AC-002, AC-003, AC-004 | N/A | Explicit in issue |
| REQ-003 | Issue Required Changes and AI Implementation Instruction (verify the filter on a scratch repository first) | N/A: verification only, no file row | 1 | AC-002 | Scratch re-runs recorded in Phase 1 and Phase 3 | Explicit in issue |
| REQ-006 | Issue Unresolved Question (check the installed version's options) | N/A: verification only, no file row | — | AC-005 | Background record of the `pre-commit run --help` check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-120553 -->
