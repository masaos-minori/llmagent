# Resolve the three held suppression-allowlist entries and their stale markers

## Priority
Low

## Summary
Three `scripts/` files stay in `DEFAULT_ALLOWLIST` because their suppression markers have no verifiable reason: two markers are obsolete and four deferred imports have no recorded justification. Remove the obsolete markers, decide the four imports, and drop the three entries.

## Background
`plans/done/20261224-223904_taudit005_suppression-allowlist-pruning.md` justified the six verifiable sites and kept these three entries (Design item 8). The allowlist skips a file entirely, so it also hides new violations in these files.

## Problem
- `scripts/eventbus/route_helpers.py:15` has `# noqa: F401` on a `TYPE_CHECKING` import and `scripts/mcp_servers/github/github_server.py:65` has `# noqa: F821`; `uv run ruff check --select F401,F821` reports nothing for either file with the marker removed (measured 2026-12-25).
- `scripts/eventbus/ack_route.py:88,191` and `scripts/eventbus/route_helpers.py:171,217` have `# noqa: PLC0415` deferred imports. `PLC0415` is not an enabled rule (`pyproject.toml` selects `E,W,F,I,UP,BLE001`), so these markers suppress nothing. No import cycle back to the importer exists (grimp, measured), no test patches them, and no comment gives a reason.

Obsolete markers mislead readers, and the three allowlist entries mask any new unjustified suppression in those files.

## Reason for Change
The allowlist is meant to shrink; these entries are the remainder that needs a decision rather than a comment.

## Implementation Intent
Delete the two obsolete markers (they suppress nothing). For the four deferred imports, either move them to module level if no cycle or startup-cost reason exists, or add a true em-dash reason. Then remove the three entries from `DEFAULT_ALLOWLIST` and update the comment above it.

## Target Files or Areas
- `scripts/eventbus/route_helpers.py`, `scripts/eventbus/ack_route.py`, `scripts/mcp_servers/github/github_server.py`
- `tools/check_suppression_justification.py` (`DEFAULT_ALLOWLIST` and its comment)
- `rules/coding.md` (the accepted-entry class for held `scripts/` entries)

## Required Changes
- Remove the two obsolete markers.
- Decide the four deferred imports.
- Remove the three allowlist entries and the held-class text.

## Constraints
- Moving an import to module level must not change import-order effects at startup; check with `uv run lint-imports` and the eventbus tests.

## Acceptance Criteria
- The empty-allowlist run no longer reports these three files.
- `DEFAULT_ALLOWLIST` has 33 entries.
- eventbus and github server tests pass.

## Testing Expectations
`PYTHONPATH=scripts uv run lint-imports`; `uv run pytest tests/eventbus tests/mcp_servers -q`; ruff and mypy on the three files; the suppression check with an empty allowlist file.

## Documentation Impact
`rules/coding.md` Suppression governance (the held class).

## Out of Scope
Other allowlist entries; the test-file entries.

## Dependencies
N/A: none

## Unresolved Questions
Whether the deferred imports hide a startup-cost reason (unknown; not measured).

## AI Implementation Instruction
Verify each import's reason before moving it; do not invent a justification. Run the validation gates before committing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan; reported in the closing notes of `plans/done/20261224-223904_taudit005_suppression-allowlist-pruning.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164932
- **Related target files**: `scripts/eventbus/route_helpers.py`, `scripts/eventbus/ack_route.py`, `scripts/mcp_servers/github/github_server.py`, `tools/check_suppression_justification.py`, `rules/coding.md`
