# Re-confirm the token-display merge candidate at the current HEAD

## Priority
Low

## Summary
`ADR-019` already records `scripts/agent/commands/token_display.py` as a single-importer merge candidate whose
target is `scripts/agent/commands/cmd_context.py`. This issue re-verifies the count at the current HEAD and
records what a merge would require, including the test that reaches the module through a private name and the
base-class decision that changes the graph before any merge. It proposes no merge and grants no approval.

## Background
- `ADR-019` candidate rule: a leaf module of 2 KB or less in `scripts/agent/` or `scripts/mcp_servers/` is a
  merge candidate only with exactly one production importer, and per-candidate owner approval plus a passing
  `uv run lint-imports` run remain mandatory before any merge is executed
  (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`:73-76). The ADR's Implementation References
  record `agent/commands/token_display.py` (1685 B, 1 importer, target `agent/commands/cmd_context.py`) in the
  approved-candidate table (`:222-234`). (Explicit in code)
- Re-verified at HEAD `65db5dd16` with `tools/scan_import_graph.py`: `agent.commands.token_display` has fan-in 1
  and fan-out 2 (`agent.output_port`, `agent.services.models`), and no cycle touches it. The single production
  importer is `scripts/agent/commands/cmd_context.py:25`. (Confirmed by repository evidence)
- Tests reach the module by path through a private name: `tests/agent/commands/test_cmd_context_refactor.py:12`
  imports `_token_source_label`. No production code uses that name outside the module. (Confirmed by repository
  evidence)
- The artifacts that name the file path are `registry/manifests/agent_api.yaml:129` and the generated reference
  row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:56`. (Explicit in code)
- The class declares its output port through a comment that names `MixinBase`, which it does not inherit; the
  dependency is recorded in a separate issue of this batch, and the choice there adds an import edge from this
  module to `agent.commands.mixin_base`, which changes this module's fan-out and `mixin_base.py`'s fan-in from 7
  to 8. (Explicit in code; the edge is a consequence of that decision, not a current fact)
- `cmd_context.py` is 9669 B, so the target is not itself a candidate. (Confirmed by repository evidence)

## Problem
The ADR's count is a snapshot at a different revision, and a changed count changes the treatment: a second
production importer removes the module from the rule, and a zero-importer leaf makes it a dead-code review case.
The approval also has no work plan for the artifacts that name the path, and the base-class decision is a
graph change that lands before any merge, so a merge plan written from the current inventory can be wrong in
two ways: it can assume a test import that must move, and it can assume fan-out that the base decision changes.

## Reason for Change
The review's merge findings are graph-based, not grep-based, so a confirmation at the current HEAD is what makes
the ADR row actionable. Recording the consequence list here is the part the ADR does not carry, and it is the
part that fails silently when a merge happens without it.

## Implementation Intent
Read the current graph for this module, compare it with the ADR row, and record the result as evidence for the
owner's decision. If the count still matches, list the artifacts a merge must update, and state that the
base-class decision must be resolved before the graph is re-read. Do not merge, do not move the module, and do
not treat this issue as approval.

## Target Files or Areas
- `scripts/agent/commands/token_display.py` (the candidate, read only)
- `scripts/agent/commands/cmd_context.py` (`:25`, `:43`: the single production importer and the composition)
- `scripts/agent/commands/mixin_base.py` (read only; the base the dependency decision concerns)
- `tests/agent/commands/test_cmd_context_refactor.py:12`
- `registry/manifests/agent_api.yaml:129`,
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md:56`
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` (the record this issue confirms)

## Required Changes
- Re-run `tools/scan_import_graph.py` for `agent.commands.token_display` and record the fan-in, fan-out, and
  cycle result against the ADR row.
- Record the artifacts a merge must update: the test import, the manifest row, and the generated reference row.
- Record that the base-class decision changes the graph, so the count used for approval must be read after it.
- Report the result to the owner; no code change follows from this issue until approval is recorded.

## Constraints
- No merge is executed by this issue; `ADR-019` keeps every candidate gated on per-candidate owner approval, and
  approval of the rule does not approve any individual merge.
- `skills/DESIGN.md` import-layer contract must stay at 10 kept contracts, 0 broken, re-run at each approved
  merge.
- A private name must not be part of a declared public surface; a test reaching a private name through the
  module path is a test-only consumer, not evidence of a contract.
- A leaf module with zero production importers is a dead-code review case, not a merge case.
- Token display output must not change: the merge decision changes file placement, not behavior.

## Acceptance Criteria
- The scan output for this module at the commit the confirmation lands in matches, or explicitly corrects, the
  ADR row.
- The artifacts a merge must update are listed in the record, with the test import path.
- The graph consequence of the base-class decision is recorded as a consequence, not as a current count.
- No source file is moved or changed.

## Testing Expectations
- `uv run python tools/scan_import_graph.py agent.commands.token_display agent.commands.cmd_context
  agent.commands.mixin_base` and its recorded output.
- `uv run lint-imports` must report 10 kept, 0 broken at the current HEAD as the baseline a future merge is
  compared against.
- No behavior test: the issue changes no code.

## Documentation Impact
The ADR's Implementation References must carry the re-verified count with its scan revision. The command
documentation describes what `/context` prints and does not name the module, so it needs no change; the manifest
row and the generated reference row are derived artifacts that must be regenerated, not hand-edited.

## Out of Scope
- Executing the merge of this module into `cmd_context.py`.
- The class-dependency decision recorded in the MRO issue of this batch.
- `scripts/agent/commands/__init__.py` (41 B), exempt as a package-identity file.
- The `/debug` and `/stats` findings in the same batch.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`): the rule, the exemptions, and the
  approval gate.
- `issues/20261220-114229_cmdrev004_token-display-mro-coupling.md`: the base decision changes the graph, so the
  approval count must be read after it.

## Unresolved Questions
- Whether the owner approves this specific merge. The ADR records the rule and the inventory, not an approval, so
  the decision is still open. (Needs confirmation; owner decision required)
- Whether `_token_source_label` should stay private with a test reaching it through the module path, or move to a
  name the module's owner exposes. The decision is a merge-time detail, not a current problem. (Needs
  confirmation)

## AI Implementation Instruction
Do not move, merge, or rename any file. Run the graph scan, compare it with the ADR row, and write the result
plus the artifact list into the ADR's Implementation References. Do not write an approval here, and do not record
the base-class edge as a current count. If the count differs from the ADR row, report the difference instead of
adjusting the candidate list.

## Traceability
- **Workflow phase**: `python-code-review` (commands package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-115803
- **Related target files**: `scripts/agent/commands/token_display.py`, `scripts/agent/commands/cmd_context.py`,
  `scripts/agent/commands/mixin_base.py`, `tests/agent/commands/test_cmd_context_refactor.py`,
  `registry/manifests/agent_api.yaml`,
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md`,
  `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
