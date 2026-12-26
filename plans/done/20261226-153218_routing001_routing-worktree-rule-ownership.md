## Goal
- Replace the cycle-start worktree paragraph in `routing.md` with one load bullet that points to `rules/workflow-lifecycle.md` "Session worktree and claim", so the rule has one owner and the universal default load (`AGENTS.md` + `routing.md`) shrinks from 193 lines to 191 lines without losing the pointer every writing cycle needs.

## Priority
Medium

## Scope
- **In-Scope**: the 3 lines (two text lines and one blank line) that `cc7f8b834` added to `routing.md` after the "Always load alongside the skill" bullets; one new bullet in the "Conditional load" list of `routing.md`; recording the owner decision and the boundary check that decided it.
- **Out-of-Scope**: the batch-run row added by `b6514eb75` (a task-to-skill mapping that `routing.md` owns); the meaning, claim format, or branch naming of the worktree rule; other non-mapping text in `routing.md` ("Documentation row exception", "Tools and pipeline layout"); any change under `scripts/`, `tests/`, or `docs/`; the deferred document-sync prompts item of the earlier `prompts/05_skills.md` run.
- **Dependencies**: N/A: none. The sibling check found only completed work (the worktree enforcement plan and the earlier default-load reductions), which is context, not a dependency.

## Background
- The universal default load is loaded before any skill is chosen (`AGENTS.md` Global Rule 2 and Context Loading Flow). It measured 189 lines when the `prompts/05_skills.md` run started and 193 on the current `master` (`wc -l AGENTS.md routing.md`, 110 + 83; `git show 97bd6fd77:routing.md | wc -l` gives 79). `AGENTS.md` did not change in between; the whole increase is in `routing.md`.
- Two commits grew `routing.md`: `cc7f8b834` added 3 lines (the paragraph in scope here) and `b6514eb75` added 1 line (a batch-run mapping row, out of scope).
- The paragraph was added on purpose (`plans/done/20261226-075400_sesstree001_enforce-per-session-worktree.md`, procedure `implementations/done/20261226-085708_02_routing.md.md` "Point every writing cycle to the rule"): the worktree route used to be reached only at commit time, after files had already changed in the shared tree, so the pointer must reach every writing cycle.
- The canonical text already exists in `rules/workflow-lifecycle.md`, section "Session worktree and claim" (When, Claim, Own claim, Release, Not merged).
- Precedent for trimming the universal load: `issues/done/20261219-180135_wfopt002_step0-load-scope.md` and `plans/done/20261223-194615_wfimp004_trim-always-loaded-rules.md`.
- Ownership model (`prompts/05_skills.md` "Canonical Ownership Model"): `routing.md` owns task-to-skill and source-to-document mappings and what to load; `AGENTS.md` holds repository-wide constraints every task needs; `rules/*.md` holds workflow rules loaded selectively.

## Problem
- `routing.md` restates a normative constraint ("takes its worktree before the first write") that `rules/workflow-lifecycle.md` owns, so a later change to the rule can leave the two statements different. Evidence label: Documentation only.
- Every future cycle-start rule has the same easy home in `routing.md`, so the universal default load can keep growing by a few lines per rule. Evidence label: Needs confirmation (one case so far; a risk, not an observed trend).

## Reason for Change
The universal default load is paid by every task. The growth so far is small, so there is no urgency, but the question returns at the next `prompts/05_skills.md` run, where this paragraph is a Step 1 candidate. Deciding the owner now keeps the rule reachable by every writing cycle, which the completed worktree plan requires.

## Implementation Intent
- Keep the pointer reachable by every writing cycle; do not delete it.
- Keep the normative text in `rules/workflow-lifecycle.md` only; `routing.md` keeps a load pointer that adds no requirement of its own.
- Express the pointer in the form `routing.md` already uses for "load this when": one bullet of the "Conditional load" list.
- Change nothing else in `routing.md`, `AGENTS.md`, or any skill file.

## Requirements
- `REQ-001`: `routing.md` MUST NOT restate the worktree rule's requirement; the paragraph that says a cycle "takes its worktree before the first write" is removed, and the normative text stays only in `rules/workflow-lifecycle.md` "Session worktree and claim".
- `REQ-002`: `routing.md` MUST keep exactly one pointer that every cycle writing files reaches through `AGENTS.md` Global Rule 2: a bullet of the "Conditional load" list that names `rules/workflow-lifecycle.md` and the section "Session worktree and claim".
- `REQ-003`: The universal default load (`wc -l AGENTS.md routing.md`) MUST NOT exceed 193 lines, and the before and after values MUST be recorded.
- `REQ-004`: The owner decision and the boundary check that decided it MUST be recorded (in `Design` of this Plan and in the commit message).

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `routing.md` | Modify: delete the two-line worktree paragraph and its blank line after the "Always load alongside the skill" bullets, and add one bullet to the "Conditional load" list. | The paragraph restates the rule that `rules/workflow-lifecycle.md` owns and is the only non-mapping text that grew the universal default load (`REQ-001`, `REQ-002`, `REQ-003`). | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` / `AC-1`, `AC-2`, `AC-3`, `AC-4`, `AC-5` | The paragraph `A cycle that writes files first reads the "Session worktree and claim" section` is at lines 62-63 of `routing.md` and appears nowhere else outside `plans/`, `implementations/`, and `issues/` (`rg -n 'takes its worktree before the first write'`); the "Conditional load" bullet list is at lines 69-79; `AGENTS.md` Global Rule 2 makes `routing.md` the mandatory second read of every task (checked in Step 3) | N/A: an instruction file; `tools/check_skills_references.py` and `tools/check_skills_heading_cycles.py` check it, and no `tests/` file pins its content | Verified |

### Direct route details
- `routing.md`: location: the paragraph between the "Always load alongside the skill" bullets and the line `Exception: issue-to-plan and plan-to-implementation-procedure produce documents only`, and the top of the "Conditional load" bullet list; method: delete the paragraph and its blank line, then add the bullet `` - `rules/workflow-lifecycle.md` section "Session worktree and claim" — a cycle that writes files, before its first write `` as the first bullet of the list; validation: `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`, `uv run python tools/check_skill_size.py`, `wc -l AGENTS.md routing.md`.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/workflow-lifecycle.md` | Owns the normative text of the worktree rule, section "Session worktree and claim"; the new bullet must name it exactly. | `REQ-001`, `REQ-002` |
| `AGENTS.md` | Global Rule 2 makes `routing.md` the second read of every task; it is also the line counted in the universal default load. | `REQ-002`, `REQ-003` |
| `plans/done/20261226-075400_sesstree001_enforce-per-session-worktree.md` | States why the pointer must reach every writing cycle. | `REQ-002` |
| `prompts/05_skills.md` | Defines the Canonical Ownership Model and the `AGENTS.md` vs. `rules/*.md` boundary test used for the decision. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'takes its worktree before the first write' routing.md` prints nothing, and `rules/workflow-lifecycle.md` still contains the section `## Session worktree and claim`.
- `AC-2` (`REQ-002`): `rg -n 'Session worktree and claim' routing.md` prints exactly one line, and it is a bullet of the "Conditional load" list that names `rules/workflow-lifecycle.md`.
- `AC-3` (`REQ-003`): `wc -l AGENTS.md routing.md` reports a total of at most 193 (expected 191), and the before and after values are in the final report.
- `AC-4` (`REQ-004`): the `Design` section records Option A, the boundary check that decided it, and the rejected options; the commit message states the owner decision.
- `AC-5` (`REQ-001`, `REQ-002`): `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` each report `No issues found`, and `uv run python tools/check_skill_size.py` reports no new violation.

## Tests
- No pytest file changes: the target is an instruction file and no test pins its content (`rg -n 'Session worktree|takes its worktree' tests tools --glob '*.py'` found nothing; checked in Step 3).
- The checkers named in `Validation plan` are the tests for `REQ-001` to `REQ-003`; `REQ-004` is checked by reading `Design` and the commit message.

## Documentation Impact
N/A: no `docs/*.md` change is required; the change is limited to `routing.md`, an instruction file. The affected information is intent and boundaries (which file owns the worktree rule and which only points to it), recorded in `Design`.

## Assumptions
- The 2-line reduction is a cleanup, not a defect fix: the universal load grew by 4 lines in total and 3 of them are in scope. If the universal load is later treated as a hard budget, the priority of follow-ups rises.
- A bullet in the "Conditional load" list is as reachable as the standalone paragraph, because every cycle reads the whole of `routing.md` (`AGENTS.md` Global Rule 2); placing the bullet first in the list is a judgment call made here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an agent notices a bullet in the "Conditional load" list as reliably as the removed standalone paragraph before its first write. | No observation of an agent session after the change; no tool measures it. | Judge from the next sessions that write files; if a writing cycle skips the claim, move the bullet back to a standalone line (a follow-up Issue, not part of this Plan). | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `routing.md` | Modify | Low | N/A | N/A | not applicable (not rsynced) |

## Design
Decision: Option A of the Issue. `routing.md` keeps one load bullet; the normative text stays in `rules/workflow-lifecycle.md`.

Boundary check (`prompts/05_skills.md` "The `AGENTS.md` vs. `rules/*.md` boundary test"):
- Universality check decided the owner of the normative text: the rule presupposes workflow machinery ("a cycle", "claim", "release"), so it belongs to `rules/*.md`, where it already is. The text is not moved.
- The pointer is a "load this when" statement, which is what `routing.md` owns ("what to load"); the "Conditional load" list is its existing form for it.
- Reach: `AGENTS.md` Global Rule 2 and `CLAUDE.md` make `routing.md` the mandatory second read of every task, so a bullet in `routing.md` reaches every cycle that writes files (checked in Step 3: `rg -n 'routing.md' AGENTS.md CLAUDE.md prompts/*.md`).

Rejected options:
- Option B (move the pointer to `AGENTS.md`): fixes nothing the boundary check cares about and does not shrink the universal load, because `AGENTS.md` is read on every task as well.
- Option C (a line in each writing skill's Step 0): adds a line to every writing skill's default load, and a writing skill without the line (for example `skills/batch-review`) would miss the rule.

Predictable fallout check (checked in Step 3):
- Module size: not affected (no `scripts/` or `tools/` file gains code).
- Skill size: `routing.md` is 9014 B against a 20480 B limit (headroom 11466 B) and shrinks.
- Pinned counts: not affected (no `tests/` assertion on `routing.md` content or length was found).
- Tool inventory: not affected (no tool is added or removed).
- Generated blocks: not affected.

Bullet text (one line, in the form of the neighbouring "Conditional load" bullets): `` `rules/workflow-lifecycle.md` section "Session worktree and claim" — a cycle that writes files, before its first write ``. It names the section and the trigger and adds no requirement; the requirement is the section's "When" line. The `See <file path>, section "<heading>".` format of the Issue's acceptance criterion is applied in the list's own form (file path, quoted heading), because the list is the established way `routing.md` points to a rule section.

## Implementation steps
1. **Phase 1: Replace the paragraph with a load bullet**
   - [ ] Delete the two-line paragraph and its blank line after the "Always load alongside the skill" bullets, and add the one bullet as the first item of the "Conditional load" list (`REQ-001`, `REQ-002`; `routing.md`)
2. **Phase 2: Verification**
   - [ ] Measure `wc -l AGENTS.md routing.md`, run the reference and cycle checkers and `check_skill_size.py`, and record the before and after values (`REQ-003`, `REQ-004`; `routing.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `routing.md` | Reference integrity | `uv run python tools/check_skills_references.py` | `No issues found` | `No issues found` (run in Step 5) |
| `routing.md` | Cycle check | `uv run python tools/check_skills_heading_cycles.py` | `No issues found` | `No issues found` (run in Step 5) |
| `routing.md` | Size gate | `uv run python tools/check_skill_size.py` | no new violation | `OK - no new violations` (run in Step 5) |
| `routing.md` | Universal default load | `wc -l AGENTS.md routing.md` | total at most 193 (expected 191) | 193 (run in Step 5) |
| `routing.md` | Duplicate removed | `rg -n 'takes its worktree before the first write' routing.md` | no output | one match, line 63 (run in Step 3) |
| `routing.md` | Single pointer | `rg -n 'Session worktree and claim' routing.md` | one line, in the "Conditional load" list | one match, line 62 (run in Step 3) |

## Risks
- **Risk**: A bullet in the "Conditional load" list is easier to overlook than the standalone paragraph, so a writing cycle may start writing in the shared tree. → **Mitigation**: the bullet is the first item of the list and names the trigger ("before its first write"); `UNK-01` records the follow-up if a cycle skips the claim; the earlier text is recoverable from `cc7f8b834`.
- **Risk**: Another session edits `routing.md` at the same time (`cc7f8b834` and `b6514eb75` came from parallel sessions), so the change conflicts. → **Mitigation**: work in the claimed worktree on the latest `origin/master`, keep the diff to two hunks, and publish through a pull request.
- **Risk**: A checker reads the new bullet as a new cross-file edge and reports a cycle or a wrong-file citation. → **Mitigation**: the paragraph already created the same `routing.md` to `rules/workflow-lifecycle.md` edge; run `check_skills_references.py` and `check_skills_heading_cycles.py` after the edit, and revert the edit if either fails.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the worktree paragraph with one bullet of the "Conditional load" list (`REQ-001`, `REQ-002`; `routing.md`) | Completed | — | — |  |
| 2 | Measure the default load and run the reference, cycle, and size checkers (`REQ-003`, `REQ-004`; `routing.md`) | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152357_routing001_routing-worktree-rule-ownership.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-153218
- **Evidence revision**: 23d50b0806d314db6a2ed14c88322c234813dfe9
- **Related target files**: `routing.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem; Required Changes | `routing.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4, AC-5 | `rg -n 'takes its worktree before the first write' routing.md` prints nothing | Confirmed by repository evidence |
| REQ-002 | Constraints; Implementation Intent | `routing.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4, AC-5 | `rg -n 'Session worktree and claim' routing.md` prints one line in the Conditional load list | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `routing.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4, AC-5 | `wc -l AGENTS.md routing.md` total at most 193 | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria | `routing.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4, AC-5 | `Design` section and commit message record Option A and the boundary check | Explicit in issue |
