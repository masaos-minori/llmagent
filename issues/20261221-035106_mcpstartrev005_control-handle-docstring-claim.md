# Reword the created_epoch_for handle claim to name the handle it reuses

## Priority
Low

## Summary

`created_epoch_for`'s docstring says "It never opens a second store handle", but the same module's `configure_control` does open a second process-level handle (measured `store_handles=2`). The sentence reads as a process-level claim, which can hide the dual-handle issue during future review.

## Background

`scripts/mcp_servers/control_api.py` `created_epoch_for` docstring states "It never opens a second store handle"; `configure_control` in the same module runs `_control_store = open_dedup_store(dedup_config)`, and an instrumented run measured two store handles per process. The function's true claim is narrower: it reuses the module's `_control_store` rather than opening its own.

## Problem

A locally-true sentence is read as a global guarantee, obscuring the open dual-handle question.

## Reason for Change

Docstring claims should be scoped to what they assert; the repository tracks this class of claim drift as its own failure mode.

## Implementation Intent

Reword to name the reused handle (`_control_store`) and explicitly reference the dispatcher's separate handle, so the process-level shape is stated accurately regardless of how the dual-handle decision lands.

## Target Files or Areas

- `scripts/mcp_servers/control_api.py` (`created_epoch_for` docstring)

## Required Changes

- The docstring scopes the no-new-handle claim to the function and names both process handles.

## Constraints

- If `issues/20261221-035103_mcpstartrev002_dedup-dual-store-handles.md` collapses the process to one handle, the wording must still hold; prefer wording that survives either outcome.

## Acceptance Criteria

- The docstring no longer makes an unscoped process-level handle claim.

## Testing Expectations

None (docstring-only).

## Documentation Impact

The docstring itself.

## Out of Scope

The handle-count decision itself (`issues/20261221-035103_mcpstartrev002_dedup-dual-store-handles.md`).

## Dependencies

- `issues/done/20261214-174013_mcpsrvrev013_correct-size-gate-docstrings.md` (landed) — precedent for docstring claim correction as its own small item.

## Unresolved Questions

- None.

## AI Implementation Instruction

One docstring paragraph.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-035106
- **Related target files**: `scripts/mcp_servers/control_api.py`
