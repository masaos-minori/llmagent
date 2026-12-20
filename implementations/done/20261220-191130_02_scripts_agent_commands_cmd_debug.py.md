## Goal

Rewrite the no-subcommand branch comment in `/debug` to the display-only fact the flag actually has, so the comment no longer claims control over pipeline output (REQ-003). No behavior change.

## Scope
**Release unit**: decision and the two wording rows

Frozen row 2 of `plans/20261220-130728_cmdrev002_debug-mode-unused-flag.md`. One file is modified: this command module. The documentation row is sibling document seq 01; both land in one commit with the decision record carried by the Plan's Design section.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source: the comment is at `scripts/agent/commands/cmd_debug.py:57` and the toggle branch at `:58-64` (the writer lines `:59-60`), the `else` branch at `:65`; module size 2870 B, headroom 29898 B, outside the `ADR-019` 2 KB candidate rule. The Issue cited the comment at `:68` and the generation pass cited `:69`; the cmdrev001 procedure that landed first in this batch shortened the verbose branch above it, so the citations were re-taken at this cycle.
- Graph re-verified 2026-12-20 with `tools/scan_import_graph.py`: `agent.commands.cmd_debug` fan-in 1, fan-out 2 (`agent.commands.exceptions`, `agent.commands.mixin_base`), no cycle; the change adds no edge and removes none, so no `ADR-019` candidate status changes and `scripts/agent/commands/models.py` (1046 B, fan-in 1, fan-out 0, leaf, gated candidate at `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:231`) stays gated pending its own owner decision.
- Citation correction recorded in the Plan this cycle: the test pin ranges in `tests/agent/commands/test_cmd_debug.py` are `:60-65`, `:85-89`, `:91-96`; the fixture initialization line is `:22`. No test file is edited (REQ-004). The re-taken numbers are one lower than the generation pass because the cmdrev001 companion test dropped one import line above these pins.
- Overlap judgment (report-only, `check_plan_target_overlaps.py`): this file is also targeted by `plans/20261220-125947_cmdrev001_debug-placeholder-reason-rows.md`, whose procedure document removed the reason-row loop at `:56-62` and rewrote the comment at `:48-55`. That procedure executed first in this batch; this document touches `:57`, a different region reached after the verbose branch returns, so this is sequencing, not conflict.

## Design decisions

- The comment is rewritten to the consumer-scan fact, not to a promise of future behavior: the branch toggles the flag, the flag is display-only state read by no pipeline step, and `/stats` displays it (REQ-003, AC-3).
- The toggle behavior itself stays: the keep branch is the recorded decision (`REQ-001`, `UNK-01` recommended option); making the flag functional or removing it remains open for the owner and requires a separate Plan.

## Alternatives considered

- Rewriting the comment to name a pipeline consumer: rejected, no pipeline, retrieval, or workflow code reads the flag; the consumer scan finds only the writer, the two display reads (`scripts/agent/commands/cmd_config_stats.py:97`, `:143`), and the two declarations (`scripts/agent/context.py:111`, `scripts/agent/commands/models.py:38`).
- Removing the flag: rejected in this work because it deletes a pinned command form and would require rewriting three pins, four fixture lines, two field declarations, the display field, and the documentation rows.

## Implementation
### Target file
`scripts/agent/commands/cmd_debug.py`

### Procedure

Replace the comment line at `:57` with the display-only fact: the branch toggles the debug flag, which is display-only state that no pipeline step reads and that `/stats` displays.

### Method

Change only the comment line; the `if not sub:` block `:58-64` and the `else` branch `:65-67` stay as they are. The replacement must keep `ruff format` line length (max 88 chars including the 8-space indent) and stay English (`rules/coding.md`), and it must not read as a future-tense promise of pipeline behavior.

### Details

- Suggested form, two comment lines under the 88-char limit: `# No subcommand — toggle the debug flag; it is display-only state,` (74 chars with the 8-space indent) and `# no pipeline step reads it, /stats displays it` (59 chars with the indent).
- No import change, so the Import Layer contract edge count stays at 10 kept, 0 broken.

## Compatibility considerations

- No observable behavior change: the command still toggles the flag and prints ON or OFF, so no consumer of the removed string exists outside the comment; the existing pins assert exactly the kept behavior (`tests/agent/commands/test_cmd_debug.py:60-65`, `:85-89`, `:91-96`).
- `deploy.sh` impact: not applicable (rsynced file), per the Plan's Affected areas.

## Security considerations

- N/A: comment-only change; the command still reads no configuration, database, or content beyond what it already does.

## Rollback considerations

- N/A: revert the commit (single-commit release unit).

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Targeted tests | `uv run pytest tests/agent/commands/test_cmd_debug.py tests/agent/commands/test_cmd_config_char.py` | Green with no test edit (REQ-004, REQ-006) |
| Static checks | `uv run ruff format --check scripts/agent/commands/cmd_debug.py`, `uv run ruff check scripts/agent/commands/cmd_debug.py` | No new findings |
| Type check | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | Clean |
| Architecture | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken (no edge change) |
| Documentation consistency | `uv run python tools/check_docs_consistency.py` | Passes with the sibling rewritten row |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes |

## Completion criteria

- The comment states the display-only fact and carries no functional claim (AC-3).
- The toggle behavior is unchanged and all existing pins pass with no test file edited (AC-4).
- The comment and the sibling documentation row state the same purpose in one commit (AC-5).
- The named tests, the commands-domain consistency check, and the gates are green (AC-6).

## Out of Scope

- Making a pipeline step read the flag (functional branch, `UNK-01`).
- Removing the flag and its display field (alternative branch, requires a separate Plan).
- `ADR-019` merges in the commands package; `scripts/agent/commands/models.py` stays a gated candidate.
- The documentation row, handled by sibling document seq 01.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-213353 | 20261220-213949 | Decision recorded in the Plan's Design section (`REQ-001`) before this step executes Files: scripts/agent/commands/cmd_debug.py (comment line :57 rewritten) Comment :57 rewritten to the display-only fact; toggle block and else branch untouched. |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no test change under the keep branch (`REQ-004`); the pins are re-run unchanged |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-213949 | 20261220-213949 | ruff Pass, mypy Success (713 files), lint-imports 10 kept 0 broken, targeted pytest 32 passed, run_validation_gates Pass, release-unit full run pytest+diff-cover Pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the documentation row is sibling document seq 01 |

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
- **Requirement ID**: `REQ-003` (the comment states the display-only fact)
- **Source issue**: `issues/done/20261220-114227_cmdrev002_debug-mode-unused-flag.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-130728_cmdrev002_debug-mode-unused-flag.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-191130
- **Related target files**: `scripts/agent/commands/cmd_debug.py`
