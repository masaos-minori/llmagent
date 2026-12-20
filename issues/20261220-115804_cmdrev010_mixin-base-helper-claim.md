# Remove the shared-helper claim from the mixin base that provides no helpers

## Priority
Medium

## Summary
`scripts/agent/commands/mixin_base.py` states that it provides shared helpers used across multiple mixins, and
that each mixin inherits it. The class declares two annotations and no helper, and one composed mixin does not
inherit it. Correct the two claims to what the module actually provides, and record its `ADR-019` status rather
than proposing a merge.

## Background
- `scripts/agent/commands/mixin_base.py:3-6` states that the module is the common type-annotation base for all
  `CommandRegistry` mixin classes and that "Each mixin inherits MixinBase so that the `_ctx: AgentContext`
  annotation is declared exactly once rather than repeated in every mixin body". The class docstring (`:18-24`)
  adds "Provides shared helpers used across multiple mixins". (Explicit in code)
- `MixinBase` has no methods: the class body is `_ctx: AgentContext` and `_out: OutputPort = CliOutputPort()`
  (`:26-28`). No helper exists in the module. (Explicit in code)
- Seven production modules inherit it (`tools/scan_import_graph.py` at HEAD `65db5dd16`, fan-in 7):
  `cmd_debug.py`, `cmd_config_display.py`, `cmd_context.py`, `cmd_session.py`, `cmd_config_stats.py`,
  `cmd_mcp.py`, `cmd_tooling.py`. `TokenDisplay` is the composed class that does not inherit it, which is a
  separate finding in this batch. (Confirmed by repository evidence)
- `ADR-019` candidate rule: a leaf module of 2 KB or less in `scripts/agent/` is a merge candidate only with
  exactly one production importer. `mixin_base.py` is 823 B with fan-in 7, so it is outside the candidate rule
  and the base must not be merged into any mixin. (Confirmed by repository evidence)
- The generated reference row (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:51`) states only
  the annotation-base responsibility, which matches the code; the extra claim is in the source docstring.
  (`registry/manifests/agent_api.yaml:104-107` records the class by file path.) (Explicit in code)

## Problem
The docstring describes a responsibility the module does not have. A reader who expects shared behavior from the
base looks for it and finds none, and the single-declaration rule the same docstring states is the rule that the
module itself cannot enforce for a class that does not inherit it. The helper claim is the shape of a base that
once carried behavior and now carries only annotations, so it reads as active behavior with no implementation.

## Reason for Change
The annotation rule is the module's actual contract: it exists so that `_ctx` and `_out` are declared once.
Keeping a helper claim makes the module's ownership ambiguous, and it is the kind of statement that survives
after the code it described is removed. Correcting it keeps the base's contract equal to what the base provides,
which is also what makes the composition exception readable as an exception rather than as compliance.

## Implementation Intent
Change the class docstring to the annotations the base declares, and change the module docstring so it states
the single-declaration rule for the classes that inherit the base rather than for every mixin. Do not add a
helper to the base: the choice is to remove the claim, not to implement it. Do not move the module, which stays
outside the candidate rule at the current count.

## Target Files or Areas
- `scripts/agent/commands/mixin_base.py` (`:1-6` module docstring, `:18-28` class docstring and body)
- `scripts/agent/commands/token_display.py` (read only, the composition exception referenced here)
- `registry/manifests/agent_api.yaml:104-107` and
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md:51` (read only, must stay consistent)

## Required Changes
- Remove the shared-helper claim from the class docstring.
- State the annotation rule for the classes that inherit the base, not for all mixins.
- Record the `ADR-019` status with the scan count at the commit the change lands in.
- Add no helper, change no annotation, and change no inheritance in this issue.

## Constraints
- `ADR-019` governs every merge and exempts `__init__.py` package-identity files; this module is outside the
  candidate rule at fan-in 7, so no merge may be executed here.
- The output-port default `CliOutputPort()` and the override by `CommandRegistry.__init__` must not change.
- `skills/DESIGN.md` import-layer contract must stay at 10 kept contracts, 0 broken.
- Documentation must state current behavior only; do not add a historical note about helpers the base used to
  carry.
- The generated reference table is a derived artifact and must be regenerated, not hand-edited.

## Acceptance Criteria
- No claim in the module names behavior the module does not provide.
- The annotation rule matches the classes that inherit the base, including the one that does not.
- The `ADR-019` status recorded for this module matches the scan count at the commit the change lands in.
- No source behavior changes and `uv run pytest tests/agent/commands/` stays green.

## Testing Expectations
- No behavior test: the change is a docstring correction with no observable behavior.
- Documentation consistency check for the commands domain (`tools/check_docs_consistency.py`) and the
  reference-table gate (`tools/generate_reference_table.py --check`).
- No new lint or type-check findings.

## Documentation Impact
No documentation content change: the claim is in the source docstring, which is the place to fix. The generated
reference row already states the correct responsibility, so it is re-checked rather than edited. No documentation
page describes base-class helpers.

## Out of Scope
- The `TokenDisplay` dependency decision tracked in the MRO issue of this batch.
- Any merge of `mixin_base.py` or of the mixins that inherit it.
- The output-port contract in `scripts/agent/output_port.py`.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the candidate rule and the
  exemptions.
- `issues/20261220-114229_cmdrev004_token-display-mro-coupling.md`, which decides whether the annotation rule
  holds for every mixin, so the wording here must be written after that decision or in a way that states the
  exception.

## Unresolved Questions
- Whether the base is intended to carry shared behavior in the future. Nothing in the repository states a plan
  for helpers, so the claim has no source. (Needs confirmation; it decides removal versus implementing the claim)

## AI Implementation Instruction
Change only the two docstrings in `scripts/agent/commands/mixin_base.py`. Do not add a method, do not change an
annotation, and do not move any file. State the current responsibility in the class docstring and run the commands
test suite, the documentation consistency check, and the reference-table check.

## Traceability
- **Workflow phase**: `python-code-review` (commands package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-115804
- **Related target files**: `scripts/agent/commands/mixin_base.py`, `scripts/agent/commands/token_display.py`,
  `registry/manifests/agent_api.yaml`,
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
