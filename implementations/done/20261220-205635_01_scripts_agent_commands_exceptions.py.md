## Goal

Remove the never-raised `CommandParseError` class from the command-layer exceptions (REQ-002); the decision, recorded as the recommended removal branch, precedes the change (REQ-001).

## Scope
**Release unit**: decision, the two source removals, the docs row, and the two tests

Frozen row 1 of `plans/20261220-133103_cmdrev006_command-parse-error-unused.md`. One file is modified: this module. The Plan's test row `tests/tools/test_command_error_kind_scan.py` is named by rows 1 and 3, so it does not qualify as a companion of this row and has its own document in this pass; all rows land in one commit per the Issue's instruction.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `345ed8980`: the class is `scripts/agent/commands/exceptions.py:9` with its docstring at `:10`, the block ends before `CommandValidationError` at `:13`, and `:11-12` are the two blank lines between classes (the Plan cited the class line only). Module size 1036 B, headroom 31732 B; no row for this file exists in `tools/check_module_size_baseline.txt`, so no baseline row change (checked 2026-12-20).
- Post-removal size estimate: the class block is about 117 B, so the module lands near 919 B, below the `ADR-019` 2 KB candidate line but fan-in 7 keeps it outside the candidate rule regardless of size, so the recorded status does not change.
- The removal is pure deletion: no `raise CommandParseError` exists anywhere in `scripts/` or `tests/` (repository-wide grep), the three retained classes keep their raise sites (`scripts/agent/commands/utils.py:80-88`, `scripts/agent/commands/cmd_session.py:196-206`, `scripts/agent/commands/cmd_mcp.py:431`), and no test names the class.
- Graph at HEAD `345ed8980`: `agent.commands.exceptions` fan-in 7, fan-out 0, no cycle; the seven consumers import retained names only, so removing one class adds no edge and changes no import.

## Design decisions

- Execute the recommended removal branch (`REQ-001`, `UNK-01`): the batch decision in the `cmdrev005` Plan already locks `CommandValidationError` as the parse-failure mechanism, no repository record states a parse-versus-usage distinction, and `skills/DESIGN.md:76` forbids treating dead code as active behavior; the keep-and-wire branch stays open with the owner.

## Alternatives considered

- Keep the class and wire a raise site: recorded as the open branch in `UNK-01`, not executed; it would contradict the batch decision and require rewriting the raise-path test the preceding Plan adds.

## Implementation
### Target file
`scripts/agent/commands/exceptions.py`

### Procedure

Delete lines `:9-12` (the class line, its docstring, and the two blank lines before the next class); `CommandValidationError` at `:13` becomes the first class after the imports. No other line changes.

### Method

Deletion only. The three retained exception classes are unchanged, the module docstring and the `from __future__ import annotations` line are unchanged, and no behavior change is possible because the class has no raise site and no test.

### Details

- Resulting module head:

  ```python
  """scripts/agent/commands/exceptions.py

  Domain exceptions for built-in slash-command handlers.
  """

  from __future__ import annotations


  class CommandValidationError(ValueError):
      """Raised when parsed command arguments fail domain validation."""
  ```

- The module stays outside the `ADR-019` candidate rule under the fan-in condition; no baseline row change.

## Compatibility considerations

- The `scripts/agent/commands/registry.py` references (import, docstring, tuple) are removed by `implementations/20261220-205635_02_scripts_agent_commands_registry.py.md` in the same commit; the hand-maintained docs row and the derived artifacts are handled by row 3's document and the regeneration gate.
- No test names the class, so no orphaned pin remains; the new scan test in row 5 becomes the absence pin.

## Security considerations

- N/A: no path, content, secret, or network value is read; the change is a class deletion.

## Rollback considerations

- N/A: revert the commit; the tests, removals, and docs row land in one commit as the Plan's release unit, so a revert restores the class and its references together.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Retained classes unchanged | `uv run pytest tests/agent/commands/` | Green; the three retained exception classes behave as today (REQ-002) |
| Retired-name scan | `uv run pytest tests/tools/` | Green; `CommandParseError` absent from the scan roots (REQ-005, the row 5 document) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes (REQ-006) |

## Completion criteria

- `CommandParseError` no longer exists in `scripts/` and the three retained exception classes are unchanged (AC-2).
- No new exception class exists (AC-1, decision recorded in the Plan's Design section).

## Out of Scope

- The `scripts/agent/commands/registry.py` alignment (row 2, document seq 02), the docs row (row 3, document seq 03), and both tests (rows 4 and 5).
- Any `ADR-019` merge in the commands package; `scripts/agent/commands/exceptions.py` is outside the candidate rule by fan-in, so no merge is proposed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the class block per Implementation > Procedure (REQ-002) | Completed | 20261220-235247 | 20261221-000143 | Decision recorded in the Plan's Design section (`REQ-001`) before this step executes; lines `:9-12` deleted, module 921 B (estimate 919 B), no baseline row change |
| 2 | Tests per Validation plan | N/A | — | — | N/A: this row's test is the row 5 scan test, which is not a companion (named by two rows) and has its own document |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the gates named in the Validation plan | Completed | — | 20261221-000143 | Commands suite green; retired-name scan green; gates pass; mypy CI invocation clean; lint-imports 10 kept 0 broken; full filtered suite + diff-cover pass once for the plan group |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the docs row is handled by the row 3 document; derived artifacts are regenerated, not hand-edited |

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
- **Requirement ID**: `REQ-002` (remove the never-raised class)
- **Source issue**: `issues/20261220-114231_cmdrev006_command-parse-error-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-133103_cmdrev006_command-parse-error-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-205635
- **Related target files**: `scripts/agent/commands/exceptions.py`
