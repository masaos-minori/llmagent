# Define the small-file merge policy for `scripts/agent` and `scripts/mcp_servers` and decide the true candidates

## Priority
Medium

## Summary
The memo batch asks to consider merging files of 2 KB or less. Inventory found 30 such files under `scripts/agent` and 18 under `scripts/mcp_servers`; most are intentional Path C extraction splits documented under ADR-018, so only single-importer leaf modules are genuine merge candidates. Define the policy and decide the candidates with the owner.

## Background
Many ≤2 KB files exist because `python-refactoring` Path C splits named modules out of their owners (e.g. `tool_call_identity.py`, `commands/exceptions.py`, `memory/types.py`), and package `__init__.py` files exist for package identity (`Confirmed by repository evidence`). Importer counts from `grep` show most leaf data modules have 1–14 importers; a smaller set has 0–1 (`Explicit in code` for the counts, `Confirmed by repository evidence`).

## Problem
Merging small files indiscriminately would reverse recorded refactor decisions and can violate the import-layer contract (`Explicit in code` for the `.importlinter` rule); leaving them without a policy keeps the ambiguity.

## Reason for Change
The memo's explicit evaluation request; a decision record prevents both unnecessary merges and accidental re-splits later.

## Implementation Intent
Record a minimum-module-size policy exception for intentional Path C splits, list the true candidates (files with 0–1 importers, e.g. `agent/constants.py`, `agent/output_tags.py`, `agent/mdq_rag_classifier.py`, `agent/error_injection_service.py`, `agent/workflow/validate.py`, `agent/session_lifecycle.py`, `agent/tool_call_identity.py`), and get owner approval per candidate before any merge.

## Target Files or Areas
- `scripts/agent/` and `scripts/mcp_servers/` small files (inventory recorded in the plan)
- `.importlinter` contract definitions

## Required Changes
- Confirm the current importer counts against the actual import graph (not text grep alone).
- Decide the policy exception; approve or reject each candidate.

## Constraints
- No merge may create a higher-to-lower import-layer violation.
- `__init__.py` re-exports must be preserved or replaced with documented import changes.

## Acceptance Criteria
- A recorded policy decision; approved candidates listed with target module names.

## Testing Expectations
None beyond existing tests if merges are approved later; importlinter check must pass for any approved merge.

## Documentation Impact
The policy decision must be recorded (ADR or refactoring rule note), including why Path C splits are exempt.

## Out of Scope
Executing merges before owner approval; renaming public symbols.

## Dependencies
None.

## Unresolved Questions
Whether `agent/__main__.py` and `mcp_servers/mdq/__main__.py` entry points are exempt as entry points — `Needs confirmation`.

## AI Implementation Instruction
Policy/decision issue only; implement merges only after per-candidate owner approval.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215127
- **Related target files**: `scripts/agent/`, `scripts/mcp_servers/`
