# Re-confirm the plan-mode mixin merge candidate at the current HEAD

## Priority
Low

## Summary
`ADR-019` already records `scripts/agent/commands/cmd_tooling.py` as a single-importer merge candidate whose
target is `scripts/agent/commands/registry.py`. This issue re-verifies the count at the current HEAD and
records what a merge would require, including the module name and the test import path that stop matching
after the merge. It proposes no merge and grants no approval.

## Background
- `ADR-019` candidate rule: a leaf module of 2 KB or less in `scripts/agent/` or `scripts/mcp_servers/` is a
  merge candidate only with exactly one production importer, and per-candidate owner approval plus a passing
  `uv run lint-imports` run remain mandatory before any merge is executed
  (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`:73-76). The ADR's Implementation References
  record `agent/commands/cmd_tooling.py` (1349 B, 1 importer, target `agent/commands/registry.py`) in the
  approved-candidate table (`:222-234`). (Explicit in code)
- Re-verified at HEAD `65db5dd16` with `tools/scan_import_graph.py`: `agent.commands.cmd_tooling` has fan-in 1
  and fan-out 1 (`agent.commands.mixin_base`), and no cycle touches it. The single production importer is
  `scripts/agent/commands/registry.py:37`. (Confirmed by repository evidence)
- The module owns one handler, `_cmd_plan`, on `_ToolingMixin` (`scripts/agent/commands/cmd_tooling.py:16-38`).
  The module name says "tooling"; the content is plan mode, and the registry's mixin map states the same in
  one line (`scripts/agent/commands/registry.py:15`: `cmd_tooling.py — _ToolingMixin: /plan`). (Explicit in
  code)
- `CommandRegistry` composes the mixin at `scripts/agent/commands/registry.py:52-59`, and the class docstring
  of `registry.py` states that the mixin map must be kept in sync with the base class list (`:10-17`).
  (Explicit in code)
- Tests import the module by path: `tests/agent/commands/test_agent_cmd_tooling.py:12`, and
  `tools/test_taxonomy_baseline.txt:12` records that test module. (Explicit in code)
- `registry.py` is 7597 B, so the target is not itself a candidate; the merge moves content into a module far
  above the size limit. (Confirmed by repository evidence)

## Problem
The ADR's count is a snapshot at a different revision, and the decision depends on it: a second production
importer removes the module from the rule, and a zero-importer leaf makes it a dead-code review case. The name
mismatch is also part of the decision rather than a wording problem — a merge into `registry.py` resolves it by
removing the file, so a merge plan must say which names survive: the mixin class name, the handler, and the test
import path. Nothing records that today.

## Reason for Change
The review's merge findings are graph-based, not grep-based, so a confirmation at the current HEAD is what makes
the ADR row actionable. Recording the consequence list — the test import, the mixin map line, and the name that
describes a single handler — is the part the ADR does not carry, and it is the part that fails silently when a
merge happens without it.

## Implementation Intent
Read the current graph for this module, compare it with the ADR row, and record the result as evidence for the
owner's decision. If the count still matches, list the artifacts a merge must update. Do not merge, do not move
the module, and do not treat this issue as approval.

## Target Files or Areas
- `scripts/agent/commands/cmd_tooling.py` (the candidate, read only)
- `scripts/agent/commands/registry.py` (`:10-17` mixin map, `:37` the import, `:52-59` the composition)
- `scripts/agent/commands/mixin_base.py` (the base the module inherits, read only; fan-in 7, outside the rule)
- `tests/agent/commands/test_agent_cmd_tooling.py:12`, `tools/test_taxonomy_baseline.txt:12`
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` (the record this issue confirms)

## Required Changes
- Re-run `tools/scan_import_graph.py` for `agent.commands.cmd_tooling` and record the fan-in, fan-out, and cycle
  result against the ADR row.
- Record the artifacts a merge must update: the mixin map line in `registry.py`, the test import path, and the
  test taxonomy baseline row.
- Report the result to the owner; no code change follows from this issue until approval is recorded.

## Constraints
- No merge is executed by this issue; `ADR-019` keeps every candidate gated on per-candidate owner approval, and
  approval of the rule does not approve any individual merge.
- `skills/DESIGN.md` import-layer contract must stay at 10 kept contracts, 0 broken, re-run at each approved
  merge.
- Plan-mode blocking behavior is owned by the tool registry and must not change as part of any merge decision;
  this issue changes no behavior.
- A leaf module with zero production importers is a dead-code review case, not a merge case.
- Renaming the module without a merge is out of scope: the name and the merge are the same decision, and the
  decision is gated.

## Acceptance Criteria
- The scan output for this module at the commit the confirmation lands in matches, or explicitly corrects, the
  ADR row.
- The artifacts a merge must update are listed in the record, with the test import path.
- No source file is moved, renamed, or changed.

## Testing Expectations
- `uv run python tools/scan_import_graph.py agent.commands.cmd_tooling agent.commands.registry
  agent.commands.mixin_base` and its recorded output.
- `uv run lint-imports` must report 10 kept, 0 broken at the current HEAD as the baseline a future merge is
  compared against.
- No behavior test: the issue changes no code.

## Documentation Impact
The ADR's Implementation References must carry the re-verified count with its scan revision. The command
documentation describes `/plan` behavior and does not name the module, so it needs no change; the mixin map in
the source docstring is the place that names the file and is part of the merge consequence list.

## Out of Scope
- Executing any merge in the commands package.
- Plan-mode tool blocking behavior and the tool registry's safety tiers.
- `scripts/agent/commands/__init__.py` (41 B), exempt as a package-identity file.
- The `/debug` and `/stats` findings in the same batch.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`): the rule, the exemptions, and the
  approval gate.
- `ADR-003` for the tool-registry authority that plan mode depends on.

## Unresolved Questions
- Whether the owner approves this specific merge. The ADR records the rule and the inventory, not an approval,
  so the decision is still open. (Needs confirmation; owner decision required)
- Whether the module keeps a name that says "tooling" if the merge does not happen. Nothing in the repository
  states whether other tool-related handlers are intended to join this module. (Needs confirmation)

## AI Implementation Instruction
Do not move, merge, or rename any file. Run the graph scan, compare it with the ADR row, and write the result
plus the artifact list into the ADR's Implementation References. Do not write an approval here. If the count
differs from the ADR row, report the difference instead of adjusting the candidate list.

## Traceability
- **Workflow phase**: `python-code-review` (commands package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-115802
- **Related target files**: `scripts/agent/commands/cmd_tooling.py`, `scripts/agent/commands/registry.py`,
  `scripts/agent/commands/mixin_base.py`, `tests/agent/commands/test_agent_cmd_tooling.py`,
  `tools/test_taxonomy_baseline.txt`,
  `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
