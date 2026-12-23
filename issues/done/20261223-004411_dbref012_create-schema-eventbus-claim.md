# Correct the claims that create_schema initializes the eventbus schema

## Priority
Medium

## Summary
`db_03` and `rules/env.md` say `create_schema()` initializes four schemas; it initializes three.

## Background
Verification (2026-12-23, adversarial re-check): Corrected. The `db_03` sentence is wrong as stated, and `rules/env.md` (Database section) repeats it ("rag -> session -> workflow -> eventbus"). `db_07` section 11 and `deployment_01` are correct. Priority raised to Medium (non-critical document/code mismatch).

## Problem
`Explicit in code`: `create_schema.create_schema` calls the rag, session and workflow functions. The first paragraph of section 8 in `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` names eventbus too, contradicting a later bullet in the same section that says eventbus is created by the EventBus-owned tool.

## Reason for Change
An operator could believe the event bus database was recreated.

## Implementation Intent
Correct the sentence.

## Target Files or Areas
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
- `rules/env.md`

## Required Changes
- Name the three schemas in both places and point to `python -m eventbus.db_tools ensure` for the fourth.

## Constraints
- `docs/` stays in English; keep the language of `rules/env.md`.

## Acceptance Criteria
- Neither file says `create_schema()` creates the eventbus schema.

## Testing Expectations
- Run the docs checkers named in `routing.md`.

## Documentation Impact
This issue is the documentation change.

## Out of Scope
- Code changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Edit only the two inaccurate sentences.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004411
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `rules/env.md`
