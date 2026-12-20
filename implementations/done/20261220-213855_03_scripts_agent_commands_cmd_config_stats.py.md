## Goal

Remove the always-empty latency display: the display block, the snapshot build, and the unused import (REQ-002, REQ-003, REQ-008); and, as the companion test row covered by this document, add the display test the suite lacks in `TestCmdStats` — on the recommended branch, that `/stats` prints no latency section when the mapping is empty or absent (REQ-005, REQ-006; recommended branch recorded 2026-12-20, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 3 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`, plus its companion test row 8 (`tests/agent/commands/test_agent_cmd_config.py`, named only by this row). Two files are modified: this module (import `:19`, build `:98`, display block `:148-158`) and the companion test file (fixture `:46`, added test in `TestCmdStats` `:98`).

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: import `:19`, build `:98`, display block `:148-158` with the hardcoded `["llm"]` at `:150`, graph fan-in 1 fan-out 7 matching the plan's scan revision `bc8a76223`. Corrected 2026-12-21: the module is 7089 B at HEAD, not the recorded 6968 B; the plan's Predictable fallout figure is the stale one. At landing the module is 6545 B.
- No test contains the printed heading `Latency (mean / max, N samples)`, so no output pin moves; the existing `_cmd_stats()` output tests at `tests/agent/commands/test_agent_cmd_config.py` (`:99,110,122,142,152`) and `tests/agent/commands/test_cmd_config_char.py` (`:254,260,278`) stay green, the fixture assignments drop the mapping, and the added test is the new pin.
- The handler docstring at `:103` names latency; it is out of scope for this plan (separate `/stats` help-text issue of this batch, `cmdrev003`), and the ordering condition recorded in the plan's Assumptions (Step 8b) says that docstring must stop naming latency when this block is removed; the consequence is recorded in Risks, not changed here.
- No row in `tools/check_module_size_baseline.txt`; the module shrinks.

## Design decisions

- Execute the recommended removal branch; the display test locks the chosen shape at the display boundary (Decision D3): no latency section with an empty or absent mapping.
- The display stops reading one literal key by removal, not by rewriting the loop; the key-domain question dissolves with the removed code (REQ-003).

## Alternatives considered

- Keep the block and add a producer: rejected on the recorded branch; on the producer branch the display would read the mapping instead of the hardcoded key, and the added test would assert a recorded sample reaching the display.

## Implementation
### Target file
`scripts/agent/commands/cmd_config_stats.py`

### Procedure

In `scripts/agent/commands/cmd_config_stats.py`: drop LatencySnapshot from the import at `:19`, remove the `latency=...` build at `:98`, and remove the display block at `:148-158`; the other `/stats` rows do not change. In `tests/agent/commands/test_agent_cmd_config.py`: remove the fixture assignment at `:46` and add one test in `TestCmdStats` asserting that `/stats` prints no latency section when the mapping is empty or absent, in the same capsys style as the existing output tests.

### Method

Block deletion plus one added display-boundary test; the added test is the coverage the removed surface lacked.

### Details

- The added test is the pin named by REQ-005; it does not pin a heading string the code no longer prints.
- `AC-005`: the `[usage]` and the other `/stats` rows are unchanged.

### Companion test files
- `tests/agent/commands/test_agent_cmd_config.py`
  - Procedure: in `tests/agent/commands/test_agent_cmd_config.py`, drop the fixture assignment at `:46` and add one test in `TestCmdStats` asserting that `/stats` prints no latency section when the mapping is empty or absent, in the same capsys style as the existing output tests.
  - Validation: `uv run pytest tests/agent/commands/test_agent_cmd_config.py` passes; the existing output tests at `:99,110,122,142,152` stay green.

## Compatibility considerations

- The import, the build, and the display are removed in the same commit as the type (row 2), the state field (row 1), and the persister surface (row 4).
- `tests/agent/commands/test_cmd_config_char.py` fixture `:64` (corrected 2026-12-21; the recorded `:63` was stale at HEAD `7dd780828`) is covered by row 9; this document does not change that file.

## Security considerations

- N/A: display removal and one test addition.

## Rollback considerations

- N/A: revert the commit; the whole latency surface lands in one pass.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Added display test | `uv run pytest tests/agent/commands/test_agent_cmd_config.py` | Pass; asserts no latency section is printed with an empty mapping |
| Existing output tests | `uv run pytest tests/agent/commands/test_cmd_config_char.py` | Green |
| Gates | `uv run python tools/run_validation_gates.py` | Pass; no new lint findings, no unused import |

## Completion criteria

- The display block, the build, and the import no longer exist (AC-002).
- The added test shows an empty mapping cannot be presented as a report (REQ-005, AC-002).
- The other `/stats` rows are unchanged and the handler docstring `:103` is not touched (REQ-008, AC-005).

## Out of Scope

- The handler docstring at `scripts/agent/commands/cmd_config_stats.py:103` and the `/stats` help text (`cmdrev003` issue of this batch); the `debug_mode` field; the type removal (row 2); `tests/agent/commands/test_cmd_config_char.py` (row 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 4 | Remove the import, the build, and the display block per Procedure (REQ-002, REQ-003, REQ-008) | Completed | 2026-12-20 | 2026-12-21 | Landed at the pass commit as pinned at HEAD `7dd780828`: import `:19`, build `:98`, display block `:148-158` including the hardcoded `["llm"]`; the handler docstring `:103` was not touched (AC-005, the ordering condition for `cmdrev003` stays a consequence only); the other `/stats` rows are unchanged |
| 8 | Add the display test in `TestCmdStats` and drop the fixture assignment (REQ-005, REQ-006) | Completed | 2026-12-20 | 2026-12-21 | Companion row 8 covered by this document. Fixture assignment `tests/agent/commands/test_agent_cmd_config.py:46` removed; the added pin is `test_cmd_stats_prints_no_latency_section_for_an_empty_or_absent_mapping` at `tests/agent/commands/test_agent_cmd_config.py:252` in `TestCmdStats` (`:97`), capsys style, asserting no latency section for an empty or absent mapping |
| 9 | Run the validation sequence including this document's gates (REQ-008) | Completed | 2026-12-21 | 2026-12-21 | `uv run pytest tests/agent/commands/test_agent_cmd_config.py tests/agent/commands/test_cmd_config_char.py` green; no unused import (ruff check passes on the landed file); gates pass at the landing commit with the whole pass |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-005`, `REQ-006`, `REQ-008`
- **Source issue**: `issues/20261220-115805_cmdrev011_latency-stats-no-producer.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-213855
- **Related target files**: `scripts/agent/commands/cmd_config_stats.py`, `tests/agent/commands/test_agent_cmd_config.py`
