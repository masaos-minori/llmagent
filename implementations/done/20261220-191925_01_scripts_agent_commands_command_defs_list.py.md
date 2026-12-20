## Goal

Make the `/stats` help string name only groups the handler prints, following the command documentation's wording, so `/help` no longer promises a RAG-hit counter (REQ-002).

## Scope
**Release unit**: help string, docstring, and the tie test

Frozen row 1 of `plans/20261220-131402_cmdrev003_stats-help-unprinted-rows.md`. One file is modified: this command definition list. The docstring row is sibling document seq 02 and the tie test is sibling document seq 03; all three land in one commit because the test asserts the post-change strings.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source: the help string is at `scripts/agent/commands/command_defs_list.py:51`, the single-source-of-truth claim at `:3` (the `Owns:` block at `:6-9`), and the GV-023 note at `:14-16` (the Plan cited `:3-8` and `:15-18`, corrected this cycle); module size 7548 B, headroom 25220 B, outside the `ADR-019` 2 KB candidate rule.
- The consumer scan re-confirmed the help string is consumed generically by `/help` rendering (`scripts/agent/commands/registry.py:87`, `_cmd_help`) and by `tests/agent/commands/test_command_defs.py:61-63` as a non-empty check; `tests/agent/commands/test_command_def_sync.py:82-90` checks command names only; the byte-for-byte pin at `tests/agent/commands/test_command_registry_consistency.py:45` covers the reserved-lines block, not the `/stats` row, so no existing test breaks.
- The documentation row `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:48` is read only and supplies the wording; it is not edited (Documentation Impact).
- `check_plan_target_overlaps.py` reports no cross-plan overlap on this file.

## Design decisions

- The named group set is the six groups that have a printed row under the contract fixture defined by sibling document seq 03: turns, tool calls, error counts, token counts, memory embedding state, Repository Context aggregate state.
- Latency is not named: the group has no printed row without samples, and `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md` (recommended branch) removes the latency display block, so naming it here would create a claim that plan later invalidates. This is the recorded decision for the overlap, reported to the owner with the sibling documents.

## Alternatives considered

- Naming latency as well: rejected, it is only printed when samples exist and the plan that removes the display block is already in this batch.
- Extending GV-023 to compare help strings: rejected by the Plan's recorded decision (`REQ-001`, `UNK-01`); the tie lives in the test.

## Implementation
### Target file
`scripts/agent/commands/command_defs_list.py`

### Procedure

Replace the `/stats` help string at `:51` with the six printed groups, following the documentation's wording, so no group without a printed row remains.

### Method

Keep the `CommandDef(...)` entry shape and the `handler="_cmd_stats"` wiring; only the `help` value changes. Write the value as two implicitly concatenated literals so each line stays under the 88-char `ruff format` limit.

### Details

- The replacement, measured at the current 8-space indent (82 and 70 chars, both under 88):
  - `help="Session statistics (turns, tool calls, error counts, token counts, "`
  - `"memory embedding state, Repository Context aggregate state)",`
- `/help` rendering behavior is unchanged: the string is printed as one line by `_cmd_help`, and the group names are the same words the documentation row uses.

## Compatibility considerations

- No test pins this string content (consumer scan), and the new test in sibling document seq 03 becomes the pin for the group set.
- No `docs/` page quotes the removed "RAG hits" wording; the repository-wide search for the string content found the definition and the Issue only.

## Security considerations

- N/A: help string wording change; the command still reads no content, path, or secret value.

## Rollback considerations

- N/A: revert the commit (three-row release unit).

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Contract test | `uv run pytest tests/agent/commands/test_cmd_config_char.py` | Green with the corrected help string (the new class fails on an unprinted group by construction) |
| Static checks | `uv run ruff format --check scripts/agent/commands/command_defs_list.py`, `uv run ruff check scripts/agent/commands/command_defs_list.py` | No new findings |
| Type check | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | Clean |
| Architecture | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken (no edge change) |
| Documentation consistency | `uv run python tools/check_docs_consistency.py` | Green with the documentation row unchanged (GV-023) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes |

## Completion criteria

- The help string names only groups with a printed row and contains no RAG-hit or cache-hit group (AC-2, AC-4).
- The changed string is in `scripts/agent/commands/command_defs_list.py`, the single source of truth, and `/help` rendering behavior is unchanged.
- Help, docstring, and documentation agree on the same groups (AC-5, sibling documents).
- The commands suite, GV-023, and the gates are green (AC-6).

## Out of Scope

- The `_cmd_stats` docstring (sibling document seq 02) and the tie test (sibling document seq 03).
- `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:48`, which is already correct.
- Extending `tools/check_docs_consistency.py` (GV-023); adding any counter.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-214137 | 20261220-215101 | Decision recorded in the Plan's Design section (`REQ-001`) before this step executes Files: `scripts/agent/commands/command_defs_list.py` Help string :51 replaced with the six printed groups (two concatenated literals, both under 88 chars). |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: the tie test is sibling document seq 03 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-215101 | 20261220-215101 | ruff Pass, mypy Success (713 files), lint-imports 10 kept 0 broken, targeted pytest 472 passed, check_docs_consistency --domain agent No issues found, fast gates Pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the documentation row is already correct and is not edited |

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
- **Requirement ID**: `REQ-002` (the help string names only printed groups)
- **Source issue**: `issues/done/20261220-114228_cmdrev003_stats-help-unprinted-rows.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-131402_cmdrev003_stats-help-unprinted-rows.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-191925
- **Related target files**: `scripts/agent/commands/command_defs_list.py`, `tests/agent/commands/test_cmd_config_char.py`
