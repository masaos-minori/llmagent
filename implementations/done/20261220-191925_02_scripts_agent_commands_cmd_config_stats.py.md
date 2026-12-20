## Goal

Rewrite the `_cmd_stats` docstring so it names only the rows the method emits, removing the cache-hit claim, and keep every printed row and its formatting unchanged (REQ-003).

## Scope
**Release unit**: help string, docstring, and the tie test

Frozen row 2 of `plans/20261220-131402_cmdrev003_stats-help-unprinted-rows.md`. One file is modified: this command module, and only its docstring. The help string is sibling document seq 01 and the tie test is sibling document seq 03; all three land in one commit.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source: the docstring is at `scripts/agent/commands/cmd_config_stats.py:103`, the method is `scripts/agent/commands/cmd_config_stats.py:102-158` and its printed rows run through the latency block at `:154-158` (the Plan cited `:104-150`, corrected this cycle); module size 6968 B, headroom 25800 B, outside the `ADR-019` 2 KB candidate rule.
- The printed rows observed at HEAD are: session id, turns, tool calls, tool errors, LLM reconnects, heartbeat timeouts, partial completions, parse errors, compression, fallback truncation, memory mode and embed skips, Repository Context aggregate state, input and output tokens, debug mode, the consistency hint, and latency only when samples exist. `scripts/agent/commands/models.py:18-40` carries no cache-hit or RAG-hit field, confirmed by reading the dataclass.
- Overlap judgment (report-only, `check_plan_target_overlaps.py`): this file is also targeted by `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`, whose recommended branch removes the latency display block at `:148-158`, the snapshot build at `:98`, and the `LatencySnapshot` import at `:19`. That is a different region from the docstring at `:103`, so the two are compatible — sequencing, not conflict, in the recommended order. The group list chosen here excludes latency so the docstring stays accurate under either order.

## Design decisions

- The docstring names the same six groups as the sibling help string (turns, tool calls, error counts, token counts, memory embedding state, Repository Context aggregate state) so help, docstring, and documentation agree in one commit (REQ-005, AC-5).
- Row-level detail beyond those groups is not enumerated: the Plan's Documentation Impact forbids adding a list of printed rows, and the tie test, not prose, is the enforcement point.

## Alternatives considered

- Keeping latency in the docstring: rejected for the reason recorded in Assumptions; the row exists only when samples exist and the batch plan for the producer removes it.

## Implementation
### Target file
`scripts/agent/commands/cmd_config_stats.py`

### Procedure

Replace the docstring at `:103` with the six groups the method emits; do not touch the method body.

### Method

Change only the docstring. Keep the module's existing docstring style and keep each line under the 88-char `ruff format` limit; the printed rows and their formatting are unchanged, so the characterization tests in `tests/agent/commands/test_cmd_config_char.py` stay green without edit (REQ-005).

### Details

- The replacement docstring, measured at the current 8-space indent (81, 82, and 35 chars, all under 88):
  - `"""Print session statistics rows for the groups the method prints: turns,`
  - `tool calls, error counts, token counts, memory embedding state, Repository`
  - `Context aggregate state."""`
- The comment block at `:136-138` (aggregate state only, read-only accessor; cited as `:135-137` at generation, off by one line, corrected this cycle) is not part of the docstring and stays unchanged.

## Compatibility considerations

- No test pins the docstring content; the new tie test in sibling document seq 03 becomes the pin.
- The printed output is byte-for-byte unchanged, so the existing `/stats` characterization tests (`tests/agent/commands/test_cmd_config_char.py:249-282`) pass without edit.

## Security considerations

- N/A: docstring change; the read-only accessor path and the aggregate-only rule at `:136-138` are untouched.

## Rollback considerations

- N/A: revert the commit (three-row release unit).

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Characterization tests | `uv run pytest tests/agent/commands/test_cmd_config_char.py` | Existing `/stats` output tests green, no format change (REQ-005) |
| Contract test | `uv run pytest tests/agent/commands/` | Green; the new class ties the docstring to the printed rows |
| Static checks | `uv run ruff format --check scripts/agent/commands/cmd_config_stats.py`, `uv run ruff check scripts/agent/commands/cmd_config_stats.py` | No new findings |
| Type check | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | Clean |
| Architecture | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken (no edge change) |
| Documentation consistency | `uv run python tools/check_docs_consistency.py` | Green with the documentation row unchanged (GV-023) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes |

## Completion criteria

- The docstring names only rows the method emits and contains no cache-hit or RAG-hit group (AC-3, AC-4).
- No printed row or its format changes (AC-3).
- The docstring and the sibling help string state the same purpose in one commit (AC-5).
- The commands suite, GV-023, and the gates are green (AC-6).

## Out of Scope

- The help string (sibling document seq 01) and the tie test (sibling document seq 03).
- The latency display block, the snapshot build, and the `LatencySnapshot` import, which belong to `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`.
- Adding any statistics counter, including retrieval or cache counters.
- `scripts/agent/commands/models.py`, a gated `ADR-019` candidate not touched here.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-214137 | 20261220-215101 | Decision recorded in the Plan's Design section (`REQ-001`) before this step executes Files: `scripts/agent/commands/cmd_config_stats.py` Docstring :103 replaced with the six groups; method body and the comment block :138-140 untouched. |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: the tie test is sibling document seq 03; this row is docstring only |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-215101 | 20261220-215101 | Same sequence as sibling seq 01; existing /stats characterization tests pass unchanged. |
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
- **Requirement ID**: `REQ-003` (the docstring names only emitted rows)
- **Source issue**: `issues/done/20261220-114228_cmdrev003_stats-help-unprinted-rows.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-131402_cmdrev003_stats-help-unprinted-rows.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-191925
- **Related target files**: `scripts/agent/commands/cmd_config_stats.py`, `tests/agent/commands/test_cmd_config_char.py`
