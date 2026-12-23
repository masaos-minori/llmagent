# Fold the single-use token display class into its mixin

## Priority
Low

## Summary
`TokenDisplay` has one subclass and no other user.

## Background
- `rg -n TokenDisplay scripts tests registry tools` finds only `cmd_context.py` and the manifest.

## Problem
A layer with no purpose.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Move its method into `_ContextMixin`.

## Target Files or Areas
- `scripts/agent/commands/cmd_context.py`
- `registry/manifests/agent_api.yaml`

## Required Changes
- Move the method and delete the class.
- Regenerate the manifest and reference.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No `TokenDisplay` reference remains outside the dated history in ADR-019.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Generated reference only.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-234950
- **Related target files**: `scripts/agent/commands/cmd_context.py`, `registry/manifests/agent_api.yaml`
