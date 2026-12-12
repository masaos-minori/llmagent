# Give the ADR preservation check an explicit mode for an intended status edit

## Priority
Low

## Summary
`check_adr_preservation.py` proves that a shortening kept the content, so a deliberate correction of an implementation-status item always reports ERROR. An Issue used it as an acceptance criterion for exactly such a correction, and the Plan had to accept three expected ERRORs by hand. Add an explicit, justified allowance so an intended edit can be verified without reading the report manually.

## Background
- The tool compares Related ADRs and Implementation References items by exact text and the Known Deviations and Approval sections by section text; a changed item is an ERROR (`tools/check_adr_preservation.py` lines 285-330) and its docstring describes the purpose as proving that a size reduction kept the content (Explicit in code).
- The adrstat001 Issue required "no ERROR" from the tool while also requiring the status text of three items to change; the implementation reported exactly three item ERRORs and one section WARNING, matched by hand to the expected list (Operationally observed, commit `8394ad7d7`).
- `rules/tool-gates.md` row 55 lists the tool for "shortened or reworded without intending to change decisions"; `docs/00_governance/governance_01_documentation-policy.md` says a rule conflict is reported for maintainer approval (Explicit in docs).

## Problem
The check cannot distinguish an intended, approved item edit from lost content, so its result for status corrections needs manual interpretation and the acceptance criteria that cite it can contradict the change they gate.

## Reason for Change
The same situation arises for every ADR status correction (several are queued), and the manual matching is error-prone.

## Implementation Intent
Add `--expect-change ITEM_PREFIX` (repeatable, each with a required `--reason`) that downgrades only the named items to a reported `EXPECTED` finding, keeps all other findings as before, and fails when an expected change did not occur. Document the use in the tool-gates row.

## Target Files or Areas
- `tools/check_adr_preservation.py`
- `tests/tools/test_check_adr_preservation.py`
- `rules/tool-gates.md`

## Required Changes
- Add the option with a mandatory reason and an unused-expectation failure.
- Add tests: expected item change, unexpected extra change, expectation without a change.
- Update the tool-gates row and the `tools/TOOL_DESCRIPTIONS.md` row.

## Constraints
- Default behavior and exit codes stay unchanged.
- The option never applies to `## Approval`, invariants, or decisions (those stay protected).
- `tools/check_adr_preservation.py` is 18573 bytes; `rules/tool-gates.md` is a covered file (check headroom).

## Acceptance Criteria
- An expected item change passes with a printed reason; any other change still fails.
- An unused `--expect-change` fails.
- The tool-gates row documents the option.

## Testing Expectations
Unit tests in the named test modules that fail before the change and pass after it, a mutation check (revert one change and confirm its test fails), Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data). `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md`.

## Documentation Impact
`rules/tool-gates.md` and `tools/TOOL_DESCRIPTIONS.md` rows.

## Out of Scope
- Changing which ADR sections are protected.

## Dependencies
- N/A: none.

## Unresolved Questions
- Whether Known Deviations section text edits should also be allowable with the option (`不明`; they require owner approval, so the proposal excludes them).

## AI Implementation Instruction
Keep every default behavior. Protected sections must stay protected. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104230
- **Related target files**: `tools/check_adr_preservation.py`, `tests/tools/test_check_adr_preservation.py`, `rules/tool-gates.md`
