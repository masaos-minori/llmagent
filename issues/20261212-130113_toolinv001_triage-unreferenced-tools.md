# Triage the tools that no skill, rule, doc, or test references

## Priority
Low

## Summary
Inventory the `tools/` scripts that are referenced by no skill, prompt, rule, doc, routing file, or test, record a keep, archive, or remove decision for each with evidence, and apply the decisions the maintainer confirms.

## Background
Verified against master at 7f6e7ee35 (labels per `skills/DESIGN.md`):
- `Explicit in data` (rg over `skills/`, `prompts/`, `rules/`, `docs/`, `AGENTS.md`, `routing.md`, `CLAUDE.md`, run on 2026-12-12): 68 of the 143 public `tools/*.py` scripts are not referenced there; 33 of them are also referenced by no other tool and no test file by name (`tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py` excluded from that count). They remain listed in `tools/TOOL_DESCRIPTIONS.md` and are checked by `tools/check_tool_descriptions_sync.py`.
- `Explicit in data` (sample of 20 of those, `git log`): each was added in a single commit, all between 2026-11-14 and 2026-12-11. Examples are one-shot migration helpers such as `tools/fix_helper_defs.py`, `tools/replace_stub_dns_pins.py`, `tools/retarget_http_lifecycle_integration_tests.py`, and `tools/normalize_test_args_hash.py`.
- `Explicit in docs`: `tools/TOOL_DESCRIPTIONS.md` says tools are created under the `AGENTS.md` three-repetitions rule, so a script written for one bulk edit is expected to be retired once that edit lands; `issues/done/20261130-094857_wiio003_workitem-status-close-consolidation.md` already records a group of tools that serve only an untracked memo-driven batch flow.
- `Explicit in code`: `tools/amend_plan_batch.py` (runs `amend_plan.py` once per JSON record) and `tools/fill_blast_radius.py` (builds on `fill_affected_areas.py`) are in the unreferenced set although the tools they wrap are used by skills.
- `Needs confirmation`: whether each script's originating migration is finished, and whether a recent addition is still needed by an open Plan or procedure.

## Problem
Scripts whose job is done stay in the main tool directory, in `tools/TOOL_DESCRIPTIONS.md`, and in the sync check, which makes the tool surface look larger than the set that is actually part of the workflow and makes it harder to find the tool that is.

## Reason for Change
Each new one-shot tool is added to the same pile, and no rule says when it leaves. The cost is search noise and description upkeep rather than a failure, and the recent dates show most of them may still be needed, so the timing is not urgent.

## Implementation Intent
Produce the inventory with a reproducible command, classify each script (workflow tool, shared helper, finished one-shot migration, thin wrapper over a used tool), and propose a disposition with the evidence. Apply only the dispositions the maintainer confirms. Where the decision is a rule rather than a list (for example "a one-shot migration script leaves `tools/` after its Plan is archived"), record the rule in the place the maintainer chooses and apply it to the confirmed scripts.

## Target Files or Areas
- The unreferenced scripts under `tools/` (list produced by the implementation; not copied here)
- tools/TOOL_DESCRIPTIONS.md and tools/check_tool_descriptions_sync.py
- Any archive location decided for finished one-shot scripts (name: Unknown)

## Required Changes
- Add the reproducible inventory command and its result to the change description.
- Classify every unreferenced script and attach evidence (originating Plan or issue, last use, whether the migration is finished).
- Get the maintainer's confirmation of the dispositions, then apply them (remove, archive, or keep with a reason).
- Update `tools/TOOL_DESCRIPTIONS.md` and the sync check expectations for each removed or moved script.
- Record, if the maintainer wants one, the rule for when a one-shot script leaves `tools/`.

## Constraints
- No file is removed or moved before the maintainer confirms its disposition; removing several files needs explicit confirmation (`AGENTS.md` Policy).
- Scripts owned by the sibling issues (issues/20261212-130111_procchk001_unify-procedure-check-runners.md, issues/20261212-130112_citetool001_consolidate-citation-tools.md) are excluded from this inventory until those land.
- Git history preserves removed scripts; use `git mv` for any archive move.

## Acceptance Criteria
- Every unreferenced script has a recorded classification with evidence.
- Each confirmed disposition is applied, and no removed script is referenced anywhere in the repository.
- If an archive directory is used, mypy, ruff, pre-commit, and the sync check treat it consistently, with the result recorded.
- `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
- Tests for any tool whose behavior changes (none expected); existing `tests/tools/` pass after removals.
- mypy over `tools`, the sync check, the size gate, and the gate runner.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows for removed or moved scripts, and the chosen retirement rule if one is recorded. Documentation states intent and boundary only, not a file list.

## Out of Scope
- Changing the behavior of any script that is kept.
- Removing a script that a skill, rule, doc, or test references.
- Redesigning the tool naming convention.

## Dependencies
- Depends on, order not required but the overlap must be excluded: issues/20261212-130111_procchk001_unify-procedure-check-runners.md and issues/20261212-130112_citetool001_consolidate-citation-tools.md (they decide the scripts they cover).

## Unresolved Questions
- Which of the recently added one-shot scripts are still needed by an open Plan or procedure? `不明`; requires the originating Plan of each.
- Should finished one-shot scripts be removed or archived, and where? `不明`; the maintainer decides. Whether an archive directory is accepted by the mypy scope, the sync check, and pre-commit is `Needs confirmation`.

## AI Implementation Instruction
Produce the inventory and the proposed dispositions first and stop for confirmation. Do not delete or move any script before the maintainer confirms it. Keep each removal or move reviewable on its own.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261212-130113
- **Related target files**: tools/TOOL_DESCRIPTIONS.md, tools/check_tool_descriptions_sync.py
