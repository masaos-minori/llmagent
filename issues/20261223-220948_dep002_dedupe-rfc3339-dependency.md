# Remove duplicate rfc3339-validator dependency entry

## Priority
Low

## Summary
Remove one of the two identical `"rfc3339-validator>=0.1.4"` lines from the
`dependencies` list in `pyproject.toml`, leaving the resolved dependency set unchanged.

## Background
- `pyproject.toml` declares the dependency twice: lines 15 and 18
  (`rg -n "rfc3339-validator" pyproject.toml` shows both).
- The lock file already resolves it once: a single `name = "rfc3339-validator"` entry
  (`rg -n "name = \"rfc3339" uv.lock` shows only line 3882), so the duplication has no
  effect on resolution today.
- The dependency is live, used implicitly: `scripts/eventbus/publish_route.py` builds a
  `jsonschema.FormatChecker()` whose date-time format registration requires the package,
  as the adjacent comment states ("Registration of the date-time checker requires
  rfc3339-validator, declared in pyproject.toml"), and
  `tests/eventbus/test_eventbus_publish_contract.py` asserts the date-time enforcement.
  No direct `import rfc3339...` exists anywhere (`rg -n "import rfc3339|from rfc3339"
  scripts/ tests/ tools/` returns nothing) because jsonschema discovers the package.

## Problem
A duplicated dependency declaration is a manifest hygiene defect. It also creates a
silent drift hazard: a future edit could relax or bump one line while the other keeps
the old constraint, and readers cannot tell which line is authoritative.

## Reason for Change
No time-critical trigger; the fix is trivial and safe. It is worth doing now because the
manifests are under review after the 2026-12-23 repository analysis.

## Implementation Intent
Delete exactly one of the two identical lines. Do not change the version constraint, do
not remove the dependency (it is required by the eventbus publish contract), and do not
regenerate the lock file — the resolved set is unchanged, so `uv.lock` must stay as-is.
If `uv lock --check` reports drift after the edit, stop and report instead of committing
a regenerated lock.

## Target Files or Areas
- `pyproject.toml` (the `dependencies` list)

## Required Changes
- Remove one of the two identical `"rfc3339-validator>=0.1.4"` lines from
  `pyproject.toml`.

## Constraints
- The resolved dependency set must not change; `uv.lock` must remain untouched.
- The dependency itself must not be removed — the eventbus publish route relies on
  jsonschema's date-time format registration.
- No other dependency lines may be reordered or reworded.

## Acceptance Criteria
- `rg -c "rfc3339-validator" pyproject.toml` reports 1.
- `git diff` shows exactly one deleted line in `pyproject.toml` and nothing else.
- `uv lock --check` passes and `git diff -- uv.lock` is empty.
- Validation gates pass: `uv run python tools/run_validation_gates.py`.

## Testing Expectations
No behavior change; the existing eventbus publish-contract tests cover the date-time
format enforcement and must keep passing as part of the validation gates.

## Documentation Impact
None — the `pyproject.toml` comment in `scripts/eventbus/publish_route.py` already
documents why the dependency exists, and no `docs/*.md` file mentions it.

## Out of Scope
- Any other dependency's version, order, or spelling.
- Removing the `rfc3339-validator` dependency itself.
- Lock file regeneration (only verification, per Constraints).
- Switching to a `jsonschema[format-*]` extra as an alternative declaration style.

## Dependencies
N/A: none (sibling check: no open issues exist; the archived
`plans/done/20261028-233320_ebpubat006_published-at-ownership.md` plan mentions
rfc3339 in the eventbus publish context but is completed and has no overlap with this
one-line deduplication).

## Unresolved Questions
N/A: none (both lines are identical, so removing either yields the same result).

## AI Implementation Instruction
Delete exactly one of the two identical `"rfc3339-validator>=0.1.4"` lines and touch no
other file. Verify with `uv lock --check` that the lock stays current; if it reports
drift, stop and report rather than regenerating. Run the validation gates. Do not
reorder, reformat, or reword any other part of `pyproject.toml`.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-220948
- **Related target files**: `pyproject.toml`