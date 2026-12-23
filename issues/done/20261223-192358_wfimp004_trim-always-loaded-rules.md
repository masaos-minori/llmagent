# Remove dated measurements and rarely needed sections from the always-loaded rules

## Priority
Medium

## Summary
`routing.md` loads `rules/coding.md` and `rules/toolchain.md` with every code-changing skill. `rules/toolchain.md` is 18282 bytes and holds commit hashes, dated benchmarks and rationale an AI does not need at execution time. Reduce it to rules, and move the evidence and the rarely used sections out of the always-loaded path.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). `wc -c rules/toolchain.md rules/coding.md` gives 18282 and 7256 bytes (`Operationally observed`). `routing.md` "Always load alongside the skill" lists both files (`Explicit in code`). In `rules/toolchain.md` the mypy `--no-incremental` explanation (a commit SHA, a 2026-12-14 measurement, the mtime analysis and NC-022) is about 3 KB (lines 61-69), the cited-ADR and hook timing paragraph with HEAD hashes (lines 190-203) is about 1.6 KB, and the `repo_scan` list with "about 113 s" and the taxonomy and CI notes are about 1.3 KB (`Operationally observed`; the sizes are estimates from reading, not a script). `rules/coding.md` holds the Deprecation policy, Explicit sign-off gates, Bandit table, Type-coercion policy and Logging convention, which apply to plan writing or to specific files only (`Explicit in code`).

## Problem
Every implementation cycle reads these files in full. Most of the text is history or conditional, and it dilutes the rules that matter (for example "always pass `--no-namespace-packages`").

## Reason for Change
Input tokens are spent on every cycle, and measurement narrative goes stale (a dated timing is already out of date when the hardware or the suite changes).

## Implementation Intent
Keep in `rules/toolchain.md`: the ordered sequence, the commands, and one-line rules (for example "run mypy as written; do not add `--no-incremental` (owner decision NC-022)"). Move evidence to the document that already records the decision (`docs/00_governance/governance_03_issue-and-uncertainty-management.md` for NC-022) or delete it. Move the pre-commit and ADR run (section 8), the impact-radius check and the Documentation consistency section to the skills that use them, and make the `coding.md` conditional parts load only for plan writing or the matching files.

## Target Files or Areas
- `rules/toolchain.md`
- `rules/coding.md`
- `routing.md` ("Always load alongside the skill", "Conditional load")
- `rules/toolchain-extras.md` (dated CI-check proposal, lines near 98-127)

## Required Changes
- Replace the mypy paragraphs and the timing paragraphs with one-line rules; keep NC-022 as a pointer.
- Move impact-radius, section 8 and the Documentation consistency section to the loading skill (or to a conditional file) and update `routing.md`.
- Mark the conditional parts of `rules/coding.md` and load them conditionally.
- Report the before and after byte counts of the always-loaded set.

## Constraints
- Do not drop a rule; only evidence, history and measurements, and only where the rule stays stated.
- Cross-references to the moved sections stay valid (`uv run python tools/check_skills_references.py`).
- NC-022 stays registered and the hook entry stays unchanged.

## Acceptance Criteria
- The always-loaded set (`rules/coding.md` + `rules/toolchain.md` core) is smaller by at least 30 percent in bytes (`wc -c`), with the rules intact.
- No file in `skills/` or `rules/` references a section that no longer exists.
- `routing.md` states where each moved section loads.

## Testing Expectations
Not required: documentation-only change. Run `uv run python tools/run_validation_gates.py` and `uv run python tools/check_skills_references.py`.

## Documentation Impact
`routing.md` and the moved sections' new homes. If the evidence is kept, it goes to `docs/` in English per `rules/skill-runtime.md`.

## Out of Scope
- Changing commands or thresholds.
- The command ambiguity of section 6 (see issues/20261223-192357_wfimp003_one-full-suite-command.md).
- `rules/tool-gates.md` Notes columns.

## Dependencies
- issues/20261223-192357_wfimp003_one-full-suite-command.md edits section 6 and 7 of the same file; do it first.
- `issues/20261223-174407_wfeff007_skill-load-rule-dedup.md` touches the loading rules in `rules/skill-runtime.md`.

## Unresolved Questions
- Whether the owner wants the mypy evidence kept anywhere: `Needs confirmation` (NC-022 is the owner's decision).

## AI Implementation Instruction
Do not paraphrase a rule while moving it. Move or delete text verbatim, and keep each edit reviewable per file.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed sizes: `rules/toolchain.md` 18282 B and `rules/coding.md` 7256 B (25538 B), so a 30 percent cut is at least 7662 B. Section sizes: Type check 3148 B, impact radius 1142 B, section 8 1769 B, Documentation consistency 639 B; in `rules/coding.md`, deprecation 312 B, sign-off 604 B, bandit 714 B. The target is reachable only if moved conditional text counts.
- The measurement is already recorded in `NC-022` (status `open`), whose `Source File`, `Section` and `Line Number` point at the paragraphs to be removed; that entry has to be updated in the same change. The reason the flag stays (mtime and size cache check) is not in the entry and should move there.
- Section numbers 1-9 are cited across `rules/`, `skills/` and `tools/`; keep the numbering.
- Wrong reference: `rules/toolchain-extras.md` has 51 lines, so there is no dated text at lines 98-127.
- Recommendation for the open question: keep the evidence only in `NC-022`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192358
- **Related target files**: `rules/toolchain.md`, `rules/coding.md`, `routing.md`, `rules/toolchain-extras.md`
