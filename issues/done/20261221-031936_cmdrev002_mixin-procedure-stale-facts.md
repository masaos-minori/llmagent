# Re-take the mixin-base procedure facts before its code pass

## Priority
Medium

## Summary
The open procedure `implementations/20261220-212246_01_scripts_agent_commands_mixin_base.py.md` records facts the landed cmdrev004 change invalidated: `TokenDisplay` now inherits `MixinBase` (the procedure says it "names the base only in a comment ... and does not inherit it"), fan-in is 8 (the procedure records 7), and the procedure prescribes a module docstring stating the composition "does not inherit the base" — wording that would write a false claim into shipped source if executed as written.

## Background
`scripts/agent/commands/token_display.py` now declares `class TokenDisplay(MixinBase)` with a runtime import of `agent.commands.mixin_base` (cmdrev004 landed on the inheritance branch; `implementations/done/20261220-194304_01_scripts_agent_commands_token_display.py.md` records the executed branch and the `_ContextMixin` base-order swap). `uv run python tools/scan_import_graph.py agent.commands.mixin_base` reports fan-in 8 with importers `cmd_debug`, `cmd_context`, `cmd_tooling`, `cmd_config_display`, `cmd_config_stats`, `token_display`, `cmd_session`, `cmd_mcp`. The open procedure (`view_workitem` status: open, Pending) records fan-in 7, seven inheriting modules, and prescribes a docstring whose text says "TokenDisplay does not inherit the base, so the rule is stated for the inheriting" classes. The procedure was generated before cmdrev004 landed.

## Problem
Executing the procedure as written would place a claim about the base's consumers into shipped source that is the opposite of the shipped state — the same class of stale-claim defect the procedure exists to remove.

## Reason for Change
Procedures are executed verbatim by implementation agents; stale verified-citations inside an open procedure are a live defect, not a documentation curiosity.

## Implementation Intent
Re-run `uv run python tools/scan_import_graph.py agent.commands.mixin_base` and re-take the inheriting-class list, then update the procedure's Background/verification rows and re-phrase the prescribed docstring rule as covering every CommandRegistry mixin class, `TokenDisplay` included. Keep the procedure's other decisions (docstring helper-claim fix per cmdrev010) intact.

## Target Files or Areas
- `implementations/20261220-212246_01_scripts_agent_commands_mixin_base.py.md`

## Required Changes
- Fan-in figure and inheriting-module list updated to the current scan.
- The `TokenDisplay` exception sentence removed or rewritten to match the inheritance state.
- The verification-table row (fan-in expectation) updated.

## Constraints
- If the owner keeps the base-free `TokenDisplay` contract branch open (see Unresolved Questions), the procedure wording must hold under the chosen branch; re-taking facts must happen after that decision, not before it silently flips.
- No production code change in this issue.

## Acceptance Criteria
- The procedure's cited fan-in, importer list, and `TokenDisplay` statements match the code at execution time.
- `uv run python tools/check_docs_consistency.py` stays clean.

## Testing Expectations
None (procedure-document update only).

## Documentation Impact
The procedure document itself; the prescribed mixin_base docstring wording when its code pass runs.

## Out of Scope
The cmdrev010 helper-claim fix content itself (tracked by the same procedure); the mixin merge candidates (ADR-019 rows).

## Dependencies
- `implementations/done/20261220-194304_01_scripts_agent_commands_token_display.py.md` (landed cmdrev004) — the change that invalidated the procedure's facts.
- `implementations/20261220-212246_01_scripts_agent_commands_mixin_base.py.md` (open, Pending) — the document to correct before its code pass.

## Unresolved Questions
- Whether the base-free `TokenDisplay` contract branch recorded as open in the cmdrev004 plan is still intended (`Needs confirmation`, owner decision; it decides the final docstring wording).

## AI Implementation Instruction
Document correction of the open procedure only; do not execute the procedure's code steps as part of this issue.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-031936
- **Related target files**: `implementations/20261220-212246_01_scripts_agent_commands_mixin_base.py.md`, `scripts/agent/commands/token_display.py`, `scripts/agent/commands/mixin_base.py`
