# Harden GitHub search qualifier checks against case and grouping

## Priority
Medium

## Summary
With `allow_global_search=false`, confirm and close two ways a search query could escape the appended repository scope: upper-case qualifiers and unbalanced parentheses.

## Background
`_resolve_search_query` (`github_service_security.py`) refuses caller `repo:`/`org:`/`user:` values outside the allowlist, then appends one `repo:` qualifier per allowed entry.

## Problem
`_REPO_QUALIFIER_RE` and `_OWNER_QUALIFIER_RE` are case-sensitive, so `REPO:other/x` is not inspected. The caller text is wrapped as `({text}) repo:...` without a balance check, so `a) OR (b` changes the grouping. Whether GitHub honours either form is Needs confirmation; no request was sent.

## Reason for Change
If GitHub treats qualifiers case-insensitively or evaluates the grouping, results can come from repositories outside `allowed_repos`.

## Implementation Intent
Match qualifiers with `re.IGNORECASE` and refuse unbalanced parentheses outside quoted phrases. Both only refuse more.

## Target Files or Areas
- `scripts/mcp_servers/github/github_service_security.py`
- `tests/mcp_servers/github/test_service_security.py`

## Required Changes
- Add `re.IGNORECASE` to both qualifier patterns.
- Refuse a query whose parentheses are unbalanced outside double quotes.
- Add tests for both.

## Constraints
Do not relax any existing refusal. `allow_global_search=true` stays pass-through.

## Acceptance Criteria
- `REPO:evil/x`, `Org:evil` and `a) OR (b` are refused under a restricted allowlist.
- Allowed qualifiers in any case and balanced or quoted parentheses still work.

## Testing Expectations
`uv run pytest tests/mcp_servers/github`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Note the refusals in the GitHub section of `docs/22_mcp/` if search scoping is described there.

## Out of Scope
Post-filtering search results.

## Dependencies
N/A: none

## Unresolved Questions
Needs confirmation: GitHub's handling of qualifier case and of parentheses for the search endpoints in use. The hardening is safe either way.

## Verification (20261225)
- Confirmed in current code. An unterminated quote and backslash-escaped quotes are also covered: the balance check must pass both with and without honouring backslash escapes.

## AI Implementation Instruction
Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. Fail closed.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210915
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`, `tests/mcp_servers/github/test_service_security.py`
