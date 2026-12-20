## Goal

Align the `[usage]` rendering list in `scripts/agent/commands/registry.py` with the exception classes the command layer can actually produce: remove the import at `:42` and the tuple entry at `:152`, update the docstring at `:146`, and pin the tuple contents with the companion contract test (REQ-003, REQ-005); the rendering behavior for the retained classes is unchanged.

## Scope
**Release unit**: decision, the two source removals, the docs row, and the two tests

Frozen row 2 of `plans/20261220-133103_cmdrev006_command-parse-error-unused.md`. One file is modified: this module. Row 4 (`tests/agent/commands/test_command_registry_consistency.py`) is named by exactly this row, so it qualifies as a companion and is covered by the Companion test files section below; it has no document of its own. All rows land in one commit per the Issue's instruction.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `345ed8980`: the import block is `scripts/agent/commands/registry.py:40-44` with the name at `:42`, the docstring line is `:146`, and the tuple is `:152`; module size 7597 B, headroom 25171 B (checked 2026-12-20, all three citations confirmed).
- Post-change size estimate: the import line (22 B), the docstring name (about 20 B), and the tuple name (about 19 B) are dropped, so the module lands near 7536 B; no baseline row change, and the module was never an `ADR-019` candidate at this size.
- The tuple after the change is `(CommandValidationError, CommandDispatchError)`; `UnknownSubcommandError` is a subclass of `CommandDispatchError` and keeps rendering as `[usage]` through the same isinstance branch, so no behavior change (AC-3).
- Existing rendering pins pass unchanged: `tests/agent/commands/test_command_registry_dispatch.py:61-77` (assertions at `:75-77`) and `tests/agent/commands/test_command_registry_consistency.py:250-268` (assertions at `:267-268`); no test names the removed class today, so `T-1` becomes the first tuple-content pin.
- Graph at HEAD `345ed8980`: `agent.commands.registry` fan-in 3, fan-out 11 with `agent.commands.exceptions` among the edges; removing an imported name changes no edge, so `uv run lint-imports` stays at 10 kept, 0 broken.
- `tests/agent/commands/test_command_registry_consistency.py` is tracked unclassified in `tools/test_taxonomy_baseline.txt:26`; adding one test method keeps the module unclassified, so no baseline change is expected; the added test carries its requirement citation in the docstring, following the existing `REQ-004` citation style at `:251`.

## Design decisions

- Execute the recommended removal branch (`REQ-001`, `UNK-01`); the tuple names only exception classes with a raise site in the command layer, and the usage-error behavior for `CommandValidationError` is unchanged.
- The tuple pin reads the module source through `ast`, not through runtime introspection, because the tuple is a literal inside `_emit_command_error` and exposes no runtime object to inspect; the companion module already validates consistency from source and signatures.

## Alternatives considered

- Keep the tuple entry as defensive coverage: rejected under `skills/DESIGN.md:76`, a class with no raise site cannot reach the branch, and the pin would name a class that does not exist after the removal.

## Implementation
### Target file
`scripts/agent/commands/registry.py`

### Procedure

Delete the `CommandParseError,` line at `:42` from the import block; rewrite the docstring line at `:146` to name only retained classes; rewrite the tuple at `:152` to `(CommandValidationError, CommandDispatchError)`. No other line changes.

### Method

Three single-name deletions in one module; the isinstance branch and the `[usage]` rendering path are otherwise untouched.

### Details

- Resulting fragment:

  ```python
  from agent.commands.exceptions import (
      CommandDispatchError,
      CommandValidationError,
  )
  ```

  docstring line at `:146` becomes:

  ```python
        ``CommandValidationError``/``CommandDispatchError`` (and
  ```

  and the tuple becomes:

  ```python
          (CommandValidationError, CommandDispatchError),
  ```

### Companion test files
- `tests/agent/commands/test_command_registry_consistency.py`
  - Procedure: add one test method to the existing `TestCommandErrorContract` class that parses `scripts/agent/commands/registry.py` with `ast`, extracts the tuple literal in `_emit_command_error`, and asserts the names are exactly `CommandValidationError` and `CommandDispatchError`, the classes with a raise site in the command layer (REQ-005); the method docstring carries the requirement citation in the existing style.
  - Validation: `uv run pytest tests/agent/commands/test_command_registry_consistency.py tests/agent/commands/test_command_registry_dispatch.py` green; the existing pins pass with no edit other than the added test (AC-5).

## Compatibility considerations

- `tests/agent/commands/test_command_modules_import.py` imports the module at runtime; the import block stays valid after the name deletion, so no change is expected there.
- The class deletion in `scripts/agent/commands/exceptions.py` lands in the same commit (row 1 document seq 01); the import, docstring, and tuple must be gone before the retired-name scan test runs, which the single-commit release unit guarantees.

## Security considerations

- N/A: no path, content, secret, or network value is read; the change is a name deletion from an import block, a docstring, and a tuple.

## Rollback considerations

- N/A: revert the commit; the change lands in one commit as the Plan's release unit, so a revert restores the class, the references, and the tests together.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Rendering tuple matches producers | `uv run pytest tests/agent/commands/test_command_registry_consistency.py tests/agent/commands/test_command_registry_dispatch.py` | Green; `[usage]` rendering for `CommandValidationError` unchanged (REQ-003, T-1, T-3) |
| Commands suite | `uv run pytest tests/agent/commands/` | Green with the added test (REQ-006) |
| Architecture | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken (REQ-006) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes (REQ-006) |

## Completion criteria

- The `[usage]` rendering list names exactly `CommandValidationError` and `CommandDispatchError` (with subclasses), and the usage-error behavior for `CommandValidationError` is unchanged (AC-3).
- The new contract test passes and pins the tuple contents (AC-5).

## Out of Scope

- `scripts/agent/commands/exceptions.py` (row 1, document seq 01), the docs row (row 3, document seq 03), and the retired-name scan test (row 5, document seq 05).
- Any change to the rendering behavior itself; any `ADR-019` merge in the commands package.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the import name, the docstring name, and the tuple entry per Implementation > Procedure (REQ-003) | Completed | 20261220-235252 | 20261221-000143 | Decision recorded in the Plan's Design section (`REQ-001`) before this step executes; `:42`, `:146`, `:152` rewritten, module 7533 B (estimate 7536 B), no baseline row change |
| 2 | Add the tuple-content contract test in the companion file per the Companion test files section (REQ-005) | Completed | 20261220-235531 | 20261221-000143 | Companion `tests/agent/commands/test_command_registry_consistency.py`; one method added to `TestCommandErrorContract`; existing pins pass unchanged; no taxonomy baseline change |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the gates named in the Validation plan | Completed | — | 20261221-000143 | Rendering pins green; commands suite green with the added test; lint-imports 10 kept 0 broken; gates pass; full filtered suite + diff-cover pass once for the plan group |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the docs row is handled by the row 3 document |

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
- **Requirement ID**: `REQ-003` (align the rendering list), `REQ-005` (tuple-content test in the companion)
- **Source issue**: `issues/20261220-114231_cmdrev006_command-parse-error-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-133103_cmdrev006_command-parse-error-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-205635
- **Related target files**: `scripts/agent/commands/registry.py`, `tests/agent/commands/test_command_registry_consistency.py`
