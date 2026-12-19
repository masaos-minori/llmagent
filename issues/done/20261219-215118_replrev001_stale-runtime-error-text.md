# Stale `_init_components()` error text and docstring after the rename to `bind()`

## Priority
Low

## Summary
`scripts/agent/repl_input_loop.py` raises `RuntimeError` messages naming `_init_components()` in `_dispatch_line` and `_repl_loop`, but the method is now `bind()`; `scripts/agent/factory.py`'s docstring still references `AgentREPL._init_components()`.

## Background
`Explicit in code`: the three RuntimeError texts and the `factory.py` docstring line name `_init_components()`; the bound method in `repl_input_loop.py` is `bind()`. No method named `_init_components` exists (`Confirmed by repository evidence`).

## Problem
The error messages name a method that no longer exists, so operators and tests matching on message text chase a name that cannot appear in a traceback (`Explicit in code`, Confidence High).

## Reason for Change
Message/documentation drift after a rename; one-pass fix.

## Implementation Intent
Align the three RuntimeError texts and the `factory.py` docstring with `bind()`.

## Target Files or Areas
- `scripts/agent/repl_input_loop.py`
- `scripts/agent/factory.py`

## Required Changes
- Replace `_init_components()` in the three RuntimeError messages with `bind()`.
- Update the `factory.py` docstring reference.

## Constraints
Check whether any test asserts the current message text before changing it.

## Acceptance Criteria
- No reference to `_init_components()` remains in these files.

## Testing Expectations
Existing tests; update any test asserting the message text.

## Documentation Impact
None beyond the docstring line.

## Out of Scope
The binding logic itself.

## Dependencies
None.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Text-only change; do not alter the guard conditions.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215118
- **Related target files**: `scripts/agent/repl_input_loop.py`, `scripts/agent/factory.py`
