## Goal

Remove the two unconsumed surfaces in `scripts/agent/commands/utils.py`: the `error` field the parser never sets (REQ-002, parser contract) and the `__all__` declared surface recorded as non-contract (REQ-003, no consumer), with the tests that lock the exception-based parse-failure mechanism and the field set added first (REQ-004).

## Scope
**Release unit**: decisions, tests, and the two removals

Frozen row 1 of `plans/20261220-132420_cmdrev005_utils-unconsumed-surface.md`. One file is modified: this module. Row 2 (`tests/agent/commands/test_command_arg_parsing.py`) qualifies as a companion of this row, so it is covered here and has no document of its own; the plan has no documentation row, so this is the only document of the pass.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `b2339ae3b`: `__all__` is `scripts/agent/commands/utils.py:17-21` (the Plan cited `:16-20`, which starts on the blank line), the `error` field is `:31` inside the `ParsedArgs` dataclass block `:24-31` (the Plan cited `:23-31`, where `:23` is the blank line before the decorator), and `parse_command_args` is `:34-58` (the Plan cited `:34-56`, which stopped before `return result` at `:58`). Module size 2711 B, headroom 30057 B.
- Post-removal size estimate: the `__all__` block and the field line are about 140 B, so the module lands near 2570 B, still above the `ADR-019` 2 KB candidate line, so no baseline row change. If a later edit pushes it under 2048 B, re-scan per `ADR-019`.
- `from dataclasses import dataclass, field` stays: `field` is still used by `positional` and `flags` at `scripts/agent/commands/utils.py:29-30`; only the `error` line is dropped.
- Consumer scan re-confirmed: the three production consumers import `parse_command_args` and `parse_int_arg` only (`scripts/agent/commands/cmd_context.py:26`, `scripts/agent/commands/cmd_session.py:28`, `scripts/agent/commands/db_session_ops.py:16`); a repository-wide search for `ParsedArgs` returns only this module and the two generated documentation rows, so nothing outside the module constructs it or reads the field, and no test pins the field list or `__all__` today (checked 2026-12-20).
- The `result.error` hits elsewhere in `scripts/` are different result types: `scripts/agent/startup_component_init.py:142-143` and `scripts/agent/mcp_call_recovery.py:203`. The Plan's other two examples are different constructs, `result.errors` plural at `scripts/agent/services/mcp_health.py:512-517` and `embed_result.error_kind` at `scripts/agent/memory/ingestion.py:240`; the conclusion that nothing reads `ParsedArgs.error` holds.
- Derived artifacts: the manifest rows for this module are `registry/manifests/agent_api.yaml:134-148` and the generated rows are `docs/23_agent/agent_14_reference-api-subpackages-generated.md:57-59`. `tools/generate_reference_table.py:322-346` (`_extract_public_top_level_symbols`) takes names from top-level definitions, not from `__all__`, so removing the block cannot change the rows; the field removal changes no signature or summary. Both are re-checked by the gate, not hand-edited.
- `tools/scan_reexport_usage.py` parses `__all__` blocks but is a read-only planning aid (`tools/TOOL_DESCRIPTIONS.md:180`), not a registered gate: `rules/tool-gates.md` has no row for it. The Issue's "no tool reads `__all__`" statement stays an observation.
- The non-contract decision follows the same-kind decision recorded for the memory package in this batch (`plans/done/20261220-123259_memrev013_memory-package-all-surface.md`, Design decision), which is already executed: `scripts/agent/memory/__init__.py` declares no surface today.
- No documentation quotes the field comment or names the removed surfaces (checked 2026-12-20), so the documentation-consistency check is a re-run, not a change.

## Design decisions

- Both surfaces are removed rather than given a consumer (REQ-001, decisions recorded in the Plan's Design section); `UNK-01` (`__all__` as contract) and `UNK-02` (a returned-error parse result) stay open with the owner, and the field-set test makes a reintroduced error field fail loudly.
- The parse-failure mechanism is the exception only: `CommandValidationError` raised by `parse_int_arg` and rendered as `[usage]` by `scripts/agent/commands/registry.py:145-159`; no error-returning path is added.

## Alternatives considered

- Keep `__all__` and name a consumer: recorded as the open contract branch in `UNK-01`, not executed; it would need a caller that star-imports the module, which none has.
- Keep the field as a return-error contract: rejected, it contradicts the single raise mechanism in `scripts/agent/commands/registry.py` and would need a new decision through a new Issue (`UNK-02`).

## Implementation
### Target file
`scripts/agent/commands/utils.py`

### Procedure

Delete the `__all__` block at `scripts/agent/commands/utils.py:17-21` (keep two blank lines between `logger = logging.getLogger(__name__)` at `:15` and the dataclass decorator at `:24`), and delete the `error` line at `:31`. No other line changes; no import is dropped, no behavior or raise path changes.

### Method

Deletions only. `ParsedArgs` keeps three fields, so `repr`, equality, and construction inside `parse_command_args` (`:40`) are unchanged apart from the missing field; callers that never touch the field are unaffected. The graph edge set is unchanged (fan-in 3, fan-out 1), so `uv run lint-imports` stays at 10 kept, 0 broken.

### Details

- Resulting module head:

  ```python
  """scripts/agent/commands/utils.py

  Shared utilities for command mixins.

  These helpers are used by multiple mixins and must not create circular imports.
  """

  from __future__ import annotations

  import logging
  from dataclasses import dataclass, field

  from agent.commands.exceptions import CommandValidationError

  logger = logging.getLogger(__name__)


  @dataclass
  class ParsedArgs:
      """Structured result of command argument parsing."""

      subcommand: str | None = None
      positional: list[str] = field(default_factory=list)
      flags: dict[str, str | bool] = field(default_factory=dict)
  ```

- The `__all__` block and the `error` field line (which carries the `# None = parse success` comment) are the only textual changes; the module docstring and both function docstrings are untouched. No doc, tool, or manifest row quotes the comment text.

### Companion test files
- `tests/agent/commands/test_command_arg_parsing.py`
  - Procedure: add the raise-path test (an invalid numeric argument reaches the caller as `CommandValidationError` and no parsed result carries an error value, REQ-004) and the field-set regression test asserting the field names are exactly `subcommand`, `positional`, `flags`, following the retired-symbol scan pattern of `tests/tools/test_removed_memory_surface_scan.py`; existing pins stay green.
  - Validation: `uv run pytest tests/agent/commands/test_command_arg_parsing.py` green with the two added tests; the field-set test defines the shape the removal then satisfies.

## Compatibility considerations

- `tests/agent/commands/test_command_arg_parsing.py` imports `parse_int_arg` at `:18`; the new tests add the `parse_command_args` import and the module-level import of `dataclasses` without changing existing cases.
- No test pins the field list or the declared surface today, so no orphaned pin remains; the new field-set test becomes the pin.
- The three production consumers import by name and never read the field, so no command behavior or `[usage]` rendering changes; the deploy hand-off for this module is the user's decision per the Plan's Phase 4 approval gate.

## Security considerations

- N/A: no path, content, secret, or network value is read; the change is a field and a name-list removal.

## Rollback considerations

- N/A: revert the commit; the tests and the removals land in one commit as the Plan's release unit, so a revert restores both together.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Argument parsing, behavior unchanged | `uv run pytest tests/agent/commands/test_command_arg_parsing.py` | Green; `subcommand`/`positional`/`flags` filled as today, raise path unchanged, the two new tests pass (REQ-004) |
| Commands suite | `uv run pytest tests/agent/commands/` | Green with the two added tests (REQ-006) |
| Derived artifacts | `uv run python tools/generate_reference_table.py --check` | Passes without hand edits (REQ-005) |
| Documentation consistency | `uv run python tools/check_docs_consistency.py` | Green, no documentation change (REQ-006) |
| Architecture | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken (REQ-006) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes (REQ-006) |

## Completion criteria

- `ParsedArgs` has no field the parser never sets and the parser has no error-returning path (AC-2).
- The module declares no public name list, so no unconsumed declared surface remains (AC-3).
- The raise-path test passes and the field-set test asserts exactly `subcommand`, `positional`, `flags`, so a returned-field parse result form fails the tests (AC-4).
- The manifest and generated rows stay consistent through the gate without hand edits (AC-5).
- ruff, mypy, the commands suite, the documentation checks, `uv run lint-imports`, and the validation gates pass for this module (AC-6).

## Out of Scope

- `CommandParseError`, the next Issue in this batch, which stays unmerged with this decision.
- The `[usage]` rendering in `scripts/agent/commands/registry.py:145-159` and any merge in the commands package under `ADR-019`; `scripts/agent/commands/utils.py` is above the size limit and recorded as outside the candidate rule, so no merge is proposed.
- The memory package's `__all__` surface, already executed in `plans/done/20261220-123259_memrev013_memory-package-all-surface.md`.
- Any change to the three consumers or to the derived artifacts by hand.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the raise-path test and the field-set regression test in the companion file, before the removals (REQ-004) | Completed | 20261220-222532 | 20261220-222532 | Plan Phase 2 order: the field-set test defines the target shape the removal then satisfies Files: tests/agent/commands/test_command_arg_parsing.py Two tests appended before the removals; the field-set test failed against the pre-change module (1 failed, 31 passed), defining the target shape; raise-path test passed pre-change. |
| 2 | Remove the `error` field line and the `__all__` block in the target file (REQ-002, REQ-003) | Completed | 20261220-222532 | 20261220-222532 | Companion of Plan row 1; covered by this document Both tests green after the removals: 32 passed in this file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the gates named in the Validation plan | Completed | 20261220-222532 | 20261220-222532 | Decision record lands in the Plan's Design section before this step (REQ-001) __all__ block and error field line removed; ruff Pass, mypy Success 713 files, lint-imports 10 kept 0 broken, commands suite 474 passed, reference-table check no drift, docs consistency No issues found, fast gates Pass, end-of-unit full run pytest+diff-cover Pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no documentation content change; derived artifacts are re-checked, not hand-edited (REQ-005) |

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
- **Requirement ID**: `REQ-002` (remove the field the parser never sets), `REQ-003` (remove the unconsumed declared surface)
- **Source issue**: `issues/20261220-114230_cmdrev005_utils-unconsumed-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-132420_cmdrev005_utils-unconsumed-surface.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-195514
- **Related target files**: `scripts/agent/commands/utils.py`, `tests/agent/commands/test_command_arg_parsing.py`
