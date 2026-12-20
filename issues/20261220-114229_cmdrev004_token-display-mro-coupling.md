# Make TokenDisplay's dependency on the shared mixin base explicit instead of a comment

## Priority
Medium

## Summary
`TokenDisplay` declares the output port as an annotation with a comment saying it is provided through the
method resolution order, but the class does not inherit the base that provides it. It works only because it
is composed with a `MixinBase` subclass. Make the dependency part of the type structure, or state the
composition requirement in a way a reader can verify, and keep the merge decision separate.

## Background
- `scripts/agent/commands/token_display.py:23` declares `_out: OutputPort  # provided by MixinBase via
  MRO` inside `class TokenDisplay`. `TokenDisplay` has no base class. (Explicit in code)
- `scripts/agent/commands/mixin_base.py` defines `MixinBase`, which declares `_ctx: AgentContext` and
  `_out: OutputPort = CliOutputPort()`, overridden by `CommandRegistry.__init__`. The module docstring
  states that each mixin inherits `MixinBase` so the annotation is declared exactly once rather than
  repeated in every mixin body. (Explicit in code)
- `scripts/agent/commands/cmd_context.py:43` composes the two: `class _ContextMixin(MixinBase,
  TokenDisplay)`. `cmd_context.py` is the only production importer of `token_display.py`
  (`:25`). (Explicit in code)
- `token_display.py` is 1685 B with exactly one production importer, so it is the `ADR-019` recorded
  candidate whose target is `cmd_context.py`
  (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`:233), gated on per-candidate owner
  approval. Re-verified at HEAD `65db5dd16` with `tools/scan_import_graph.py`: fan-in 1, fan-out 2
  (`agent.output_port`, `agent.services.models`), no cycle. (Confirmed by repository evidence)
- On its own, `TokenDisplay` has no value for `_out`: the annotation is a type-only declaration and the
  import of `OutputPort` is inside `TYPE_CHECKING` (`:6-8`), so calling `_print_token_line` on a
  standalone instance raises `AttributeError`. (Confirmed by repository evidence)
- `tests/agent/commands/test_cmd_context_refactor.py:12` imports `_token_source_label` from the module
  directly, so the module path is used by tests as well as by production. (Explicit in code)

## Problem
The dependency is expressed as a comment rather than as a relationship, so the class's contract depends on
how someone else composes it. The comment names a base the class does not inherit, which reads as a
contradiction, and the type checker accepts an attribute that has no value in the class that declares it.
It also creates a second place where the shared annotation rule of `mixin_base.py` is broken: `TokenDisplay`
re-declares `_out` instead of inheriting the single declaration.

## Reason for Change
The project states mixin dependencies through the shared base so they are declared once and are verifiable.
A comment that claims a base class is not the same mechanism, and it makes the merge decision harder to
read: the module's role in the package is described by how another class inherits it, not by what it
declares. Making the relationship explicit removes the contradiction without changing any output.

## Implementation Intent
Let `TokenDisplay` inherit `MixinBase`, so `_out` comes from the single shared declaration and the comment
is removed. This adds one import edge from `token_display.py` to `mixin_base.py` and changes no behavior:
the value of `_out` is still the one `CommandRegistry.__init__` supplies. If the owner prefers the module to
stay base-free, then state the composition requirement as the class contract and stop declaring the
attribute in the module that cannot provide it. Do not duplicate the annotation in `cmd_context.py`.

## Target Files or Areas
- `scripts/agent/commands/token_display.py` (`:23` the annotation, `:6-8` the type-only import, `:10` the
  mixin comment)
- `scripts/agent/commands/cmd_context.py` (`:25`, `:43` the composition, read only)
- `scripts/agent/commands/mixin_base.py` (the single shared declaration, read only)
- `tests/agent/commands/test_cmd_context_refactor.py:12`
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` (the candidate record, read only)

## Required Changes
- Record the decision: inherit the shared base, or state the composition requirement without declaring the
  attribute in this module.
- In the inheritance case: add the base and remove the comment and the local annotation.
- Verify the new import edge with `uv run lint-imports` and the graph scan, and report the changed fan-in
  of `mixin_base.py`.
- Do not move or merge the module in this issue.

## Constraints
- `ADR-019` governs this module as a recorded candidate with `cmd_context.py` as its target; per-candidate
  owner approval and a passing `uv run lint-imports` run remain mandatory, so this issue must not execute
  the merge.
- `skills/DESIGN.md` import-layer contract must stay at 10 kept contracts, 0 broken; the new edge must be
  checked, not assumed.
- `mixin_base.py` (823 B, fan-in 7) is outside the candidate rule, so the base must not be merged into any
  mixin.
- No behavior change: the output port value and the printed lines must stay identical.
- The annotation must be declared in exactly one place, as the `mixin_base.py` docstring states.

## Acceptance Criteria
- `TokenDisplay` either inherits the base that provides the attribute, or it declares no attribute that it
  cannot provide.
- No comment in the module claims a base class it does not inherit.
- `uv run lint-imports` reports 10 kept, 0 broken after the change, and the graph scan output for the new
  edge is recorded.
- `uv run pytest tests/agent/commands/` stays green with no output change.

## Testing Expectations
- Existing commands tests must stay green, including `tests/agent/commands/test_cmd_context_refactor.py`.
- Type check: the annotation must resolve through the base, so no new mypy finding appears in the module.
- Graph verification: `uv run python tools/scan_import_graph.py agent.commands.token_display
  agent.commands.mixin_base agent.commands.cmd_context` and `uv run lint-imports`.

## Documentation Impact
No documentation content change is required: the command documentation describes behavior, not class
composition. The `ADR-019` candidate record keeps its count as recorded, with the re-verified scan noted as
evidence; do not write an approval in the ADR from this issue.

## Out of Scope
- Executing the merge of `token_display.py` into `cmd_context.py`.
- The `/stats` and `/debug` findings in the same batch.
- Any change to `mixin_base.py` itself or to the other six mixin consumers.
- The output port contract in `scripts/agent/output_port.py`.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the candidate rule and the
  per-candidate approval gate.
- `skills/DESIGN.md` import-layer contract, which the new edge must satisfy.

## Unresolved Questions
- Whether `TokenDisplay` is intended to be a mixin at all, since it is the only composed class that does not
  inherit the shared base. (Needs confirmation; it decides inheritance versus an explicit composition
  contract)
- Whether the owner approves the recorded merge, which the ADR does not answer. (Needs confirmation)

## AI Implementation Instruction
Do not merge the module. Change only `token_display.py`, plus the graph and import-linter checks. Keep the
behavior identical and do not duplicate the annotation in `cmd_context.py`. If the module must stay
base-free, remove the comment and the local annotation instead of adding a base, and state the composition
requirement where the class is defined.

## Traceability
- **Workflow phase**: `python-code-review` (commands package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114229
- **Related target files**: `scripts/agent/commands/token_display.py`,
  `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/mixin_base.py`,
  `tests/agent/commands/test_cmd_context_refactor.py`,
  `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
