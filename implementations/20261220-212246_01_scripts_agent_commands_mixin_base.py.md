## Goal

Rewrite the two docstrings in `scripts/agent/commands/mixin_base.py` to state only what the module provides: the class docstring drops the shared-helper claim (REQ-001) and the module docstring states the single-declaration rule for the classes that inherit the base with the exception named (REQ-002); no behavior changes (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 1 of `plans/20261220-140136_cmdrev010_mixin-base-helper-claim.md`. One file is modified: this module, two docstring blocks. The row's Related Tests entry (`tests/agent/commands/test_command_blocking_offload.py`) is a comment-only mention at `:74`, not a pin, and is not a test target row, so there is no companion document and no test change in this pass.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `e15baa8d7`: module docstring claims at `scripts/agent/commands/mixin_base.py:3` ("all CommandRegistry mixin classes") and `:5` ("Each mixin inherits MixinBase"), class at `:19`, class docstring `:20-25` with the helper claim at `:24`, body annotations at `:27-28` (checked 2026-12-20).
- Module 823 B, outside the `ADR-019` candidate rule by fan-in 7 (graph at HEAD, matches the Plan's scan revision `bc8a76223`); the seven inheriting modules confirmed by grep: `cmd_config_display.py`, `cmd_config_stats.py`, `cmd_context.py`, `cmd_debug.py`, `cmd_mcp.py`, `cmd_session.py`, `cmd_tooling.py`; `TokenDisplay` names the base only in a comment at `scripts/agent/commands/token_display.py:26` and does not inherit it. No row for this file exists in `tools/check_module_size_baseline.txt`, so no baseline row change.
- No test pins either docstring; the only test reference is the comment at `tests/agent/commands/test_command_blocking_offload.py:74`, which is not a pin, so the harness comment stays valid without a change.
- The module docstring format gate is baseline-gated and the first line stays the module path, so the rewrite keeps the gate shape; the generated reference row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:51` already states only the annotation-base responsibility, so it is re-checked, not edited, and the manifest rows `registry/manifests/agent_api.yaml:104-107` are regenerated, not hand-edited.
- The wording states the exception so it holds under both branches of the open `cmdrev004` decision (Plan Assumptions); the `CliOutputPort()` default and its override by `CommandRegistry.__init__` are unchanged.

## Design decisions

- Execute the recommended removal branch (`UNK-01`): remove the claim, do not implement helpers; the class body is untouched (Plan Implementation Intent, AC-004).
- The module docstring states the rule for the classes that inherit the base and names the exception, so the wording is decision-independent while the `cmdrev004` decision is open (REQ-002, AC-002).

## Alternatives considered

- Implement a helper to make the claim true: rejected per the Implementation Intent; the choice is removal, no method, no annotation, no inheritance change.
- Assert "all mixins inherit" after the `cmdrev004` decision lands: rejected; the Plan takes the stated-exception wording so this row does not have to wait for the decision.

## Implementation
### Target file
`scripts/agent/commands/mixin_base.py`

### Procedure

Rewrite the module docstring lines `:3-6` and the class docstring lines `:20-25`; no other line changes, the class body at `:27-28` is untouched. Resulting module docstring:

```python
"""scripts/agent/commands/mixin_base.py

Common type-annotation base for the CommandRegistry mixin classes that inherit
it. Each class that inherits MixinBase declares the _ctx: AgentContext
annotation once here rather than repeating it in every mixin body; the composed
TokenDisplay does not inherit the base, so the rule is stated for the inheriting
classes only.
"""
```

Resulting class docstring:

```python
    """Shared annotation base for CommandRegistry mixins.

    Declares _ctx so all mixin subclasses satisfy the type checker without
    each repeating 'if TYPE_CHECKING: _ctx: AgentContext'.
    """
```

### Method

Docstring-only change; no code line changes, so no behavior can change and the commands suite must stay green (REQ-004, AC-004).

### Details

- The helper claim at `:24` is the line removed from the class docstring; the remaining class docstring states only what the class declares (AC-001).
- The exception sentence names `TokenDisplay` as the composed class that does not inherit, so the composition reads as an exception, not as a violation (Reason for Change).

## Compatibility considerations

- The seven inheriting modules read the base as annotations only; the change cannot affect them (Blast Radius).
- The comment at `tests/agent/commands/test_command_blocking_offload.py:74` describes the harness relying on the base annotation, which stays true; no test change.
- No documentation content change; the generated reference row and the manifest rows are re-checked and regenerated, not edited (Documentation Impact). The `ADR-019` status record is carried by row 2's document in the same pass.

## Security considerations

- N/A: docstring change only.

## Rollback considerations

- N/A: revert the commit; the docstrings and the ADR record land in the same pass.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Commands suite unchanged | `uv run pytest tests/agent/commands/` | Green (REQ-004, AC-004) |
| Gate check on the changed source file | `uv run python tools/run_validation_gates.py`; `uv run python tools/check_docs_consistency.py`; `uv run python tools/generate_reference_table.py --check` | Pass; no new lint or type-check findings; generated row `:51` stays consistent |
| Graph unchanged | `uv run python tools/scan_import_graph.py agent.commands.mixin_base` | fan-in 7, matching the status recorded in the ADR by row 2's document (REQ-003 cross-check) |

## Completion criteria

- No claim in the module names behavior the module does not provide (AC-001).
- The annotation rule matches the classes that inherit the base, including the one that does not (AC-002).
- No source behavior changes and the commands suite stays green (AC-004).

## Out of Scope

- The `ADR-019` status record (row 2, document seq 02); the `cmdrev004` `TokenDisplay` dependency decision; any merge of this module or of the mixins that inherit it.
- The output-port contract in `scripts/agent/output_port.py`; adding a helper, changing an annotation, or changing an inheritance.
- Hand-editing the generated reference table or the manifest.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: no refactoring; the docstring state was verified at the evidence revision and re-checked 2026-12-20 at HEAD `e15baa8d7` (Plan Phase 1) | N/A | — | — | N/A: preparation step |
| 2 | Rewrite the module and class docstrings per Implementation > Procedure (REQ-001, REQ-002) | Pending | — | — | Decision recorded in the Plan's Design section before this step executes |
| 3 | N/A: the plan's step 3 is the ADR record (row 2, document seq 02) | N/A | — | — | N/A: the other target row's document |
| 4 | Run the validation sequence (`rules/toolchain.md`) including the gates named in the Validation plan (REQ-004, REQ-003 cross-check) | Pending | — | — | Land with the row 2 ADR record in the same pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (remove the shared-helper claim), `REQ-002` (single-declaration rule for inheriting classes with the exception stated)
- **Source issue**: `issues/20261220-115804_cmdrev010_mixin-base-helper-claim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-140136_cmdrev010_mixin-base-helper-claim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-212246
- **Related target files**: `scripts/agent/commands/mixin_base.py`
