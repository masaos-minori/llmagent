# Remove unused workflow re-exports and wrappers

## Priority
Low

## Summary
Four package re-exports are unused, one private helper has a forwarding method, and a comment is stale.

## Background
- No module imports `ArtifactRef`, `AttemptRecord`, `RetryPolicy`, or `StageDefinition` from the package.
- `StateStore._scalar_count` only forwards to `task_ops`.
- A comment in `models.py` says `reconciliation_required` has no writer, but `retire_replay_directives` writes it.

## Problem
Unused surface and a stale comment.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Drop the re-exports, move the count query into `task_ops`, and correct the comment and the ADR-019 launch-path note.

## Target Files or Areas
- `scripts/agent/workflow/__init__.py`
- `scripts/agent/workflow/state_store.py`
- `scripts/agent/workflow/task_ops.py`
- `scripts/agent/workflow/models.py`
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

## Required Changes
- Remove the re-exports and the wrapper.
- Add `get_execute_attempt_count` to `task_ops`, then refresh the agent API manifest and generated reference.
- Fix the comment, and record in ADR-019 that `deploy/start_agent.sh` and `deploy/setup_services.sh` also launch `agent.workflow.validate`.

## Constraints
- `workflow/validate.py` stays: it is a `python -m` entry point used by deploy scripts.

## Acceptance Criteria
- No unused re-export remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
ADR-019 note and the regenerated subpackage reference.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
The ADR file is shared with agentcmd003 and repl004.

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
- **Generated at**: 20261223-235212
- **Related target files**: `scripts/agent/workflow/__init__.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/task_ops.py`, `scripts/agent/workflow/models.py`, `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
