# Resolve contradictions and stale instructions in rules/ and DESIGN.md

## Priority
Medium

## Summary
Five statements in `rules/`, `skills/DESIGN.md` and `AGENTS.md` conflict with each other or describe a mechanism that no longer exists. Make each one say one thing.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). (1) `rules/persisted-schema-change.md` lines 13-17 say the migration runner and registry were removed, while lines 28-29, 55 and 89 still instruct "register a migration step" (`Explicit in code`; `rg -n 'migration step|registered migration' rules/persisted-schema-change.md`). (2) The final-report status is `Validated | Blocked | Needs confirmation` in `rules/workflow-lifecycle.md` line 145 and `Completed | Awaiting approval | Blocked` in `rules/ai-execution.md` line 247 (`Explicit in code`; `rg -n 'Awaiting approval|Status: Validated' rules skills`). (3) `skills/DESIGN.md` line 130 forbids source line numbers in design documents, while Plans and procedures cite `file:line` (`Needs confirmation`: reported by a reviewer; the scope words of the DESIGN rule were not re-read). (4) `AGENTS.md` says to ask when anything is unclear, while the pipeline skills run unattended (`Needs confirmation`: the intended threshold is not stated in text). (5) `rules/toolchain.md` section 2 offers pyright as an "alternate" with no condition for when to run it (`Needs confirmation`).

## Problem
An AI can follow a stale instruction (item 1), report one of two vocabularies (item 2), or stall on an unstated threshold (item 4).

## Reason for Change
Each conflict is on a path every run crosses or a rule that rarely gets re-read, so the error is found late.

## Implementation Intent
Pick the canonical statement for each item, delete or re-point the other, and state the exception scope where an exception exists (for example "Plans and procedures are exempt from the line-number rule"). For item 4, define a threshold such as "ask only when two readings change the output".

## Target Files or Areas
- `rules/persisted-schema-change.md`
- `rules/workflow-lifecycle.md`, `rules/ai-execution.md`
- `skills/DESIGN.md`
- `AGENTS.md`
- `rules/toolchain.md` section 2

## Required Changes
- Item 1: delete or rewrite the items that describe the removed registry, and the historical finding table.
- Item 2: choose one status vocabulary and say which workflow uses `Awaiting approval`.
- Item 3: state the scope of the line-number prohibition.
- Item 4: propose a threshold and ask the owner to confirm it before editing `AGENTS.md`.
- Item 5: state when pyright runs, or that it does not run unless asked.

## Constraints
- `AGENTS.md` is the owner's top-level policy: item 4 is changed only with the owner's confirmation.
- Do not change the rule's intent, only its wording and scope.

## Acceptance Criteria
- No instruction in `rules/persisted-schema-change.md` refers to a mechanism that its Historical note says was removed.
- One status vocabulary is defined in one place and cited from the other.
- The DESIGN line-number rule names its scope.

## Testing Expectations
Not required: documentation-only change. Run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
The six files in Target Files or Areas only.

## Out of Scope
- Trimming the always-loaded rules (see issues/20261223-192358_wfimp004_trim-always-loaded-rules.md).
- Pipeline-skill contradictions (see issues/20261223-192401_wfimp007_pipeline-doc-contradictions.md).

## Dependencies
- issues/20261223-192358_wfimp004_trim-always-loaded-rules.md edits `rules/toolchain.md`; do item 5 after it.

## Unresolved Questions
- Item 3 and item 4 as stated in Background: `Needs confirmation`.
- Which status vocabulary the owner prefers: `Needs confirmation`.

## AI Implementation Instruction
Confirm items 3 to 5 by reading the text first; skip an item whose conflict does not hold and report it.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Item 1 confirmed (`rules/persisted-schema-change.md` recipe step 2, item 6 and the finding table still describe the removed registry).
- Item 2 confirmed: two vocabularies exist. Only `rules/ai-execution.md` and `rules/workflow-lifecycle.md` define them.
- Item 3 mostly refuted: the rule already says "in design documents". Work items are not design documents; one sentence naming the exemption is enough.
- Item 4 confirmed as unstated (`AGENTS.md` lines 19 and 27). Recommended threshold: ask when two readings would change the target or the output; otherwise record the chosen reading and continue.
- Item 5 mostly refuted: `skills/python-lint-typecheck/workflow.md` Step 6 already states the condition (changed files, only if available). `rules/toolchain.md` needs only a pointer to it.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192402
- **Related target files**: `rules/persisted-schema-change.md`, `rules/workflow-lifecycle.md`, `rules/ai-execution.md`, `skills/DESIGN.md`, `AGENTS.md`, `rules/toolchain.md`
