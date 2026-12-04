## Goal
- Update the recorded configuration inventory so the three new keys are part of the contract this test pins (`REQ-005` resolve the effective values and register the keys).

## Scope
**Release unit**: Configuration contract

- In scope: `tests/agent/test_config_effective_snapshot.py` only.

## Assumptions
- The three fields are registered as startup-only entries (row 3) and are written in `config/agent.toml` with values that differ from the `None` code default (row 6), so `_classify()` puts them in the `differing` group: `RECORDED_DIFFERING_COUNT` goes from 12 to 15 and `RECORDED_DIFFERING_FIELDS` gains `llm.llm_context_window_tokens` (new), `llm.llm_response_reserve_tokens` (new), `llm.llm_safety_margin_tokens` (new). `RECORDED_EQUAL_COUNT` stays 29.
- If the maintainer's values equal the code defaults, or a key is left out of `config/agent.toml`, the classification changes (equal or absent group); the recorded numbers must then be re-measured, not assumed. Needs confirmation, non-blocking: run the test after rows 1, 3 and 6 land and record the measured values.

## Design decisions
- The constants are the contract, so the change is a data edit in the test file; no new assertion or helper is introduced.

## Alternatives considered
- N/A: the plan names this file as the target row for the recorded inventory.

## Implementation
### Target file
`tests/agent/test_config_effective_snapshot.py`

### Procedure
1. Add the three field paths to `RECORDED_DIFFERING_FIELDS` (`tests/agent/test_config_effective_snapshot.py:45`) in the `llm.` group, keeping the existing alphabetical reading of that set.
2. Update `RECORDED_DIFFERING_COUNT` (`:44`) from 12 to the measured count (15 under the Assumptions above); leave `RECORDED_EQUAL_COUNT` (`:43`) unchanged unless the measurement says otherwise.
3. Keep the classification helper `_classify()` and the test body unchanged.

### Method
- Run `uv run pytest tests/agent/test_config_effective_snapshot.py -m integration -q` after rows 1, 3 and 6 land; set the constants to what the run reports.

### Details
- The test reads the real `config/agent.toml`, so it must not be updated before the config keys exist; otherwise the three fields land in the `absent` group and the assertion measures a different inventory.

## Compatibility considerations
- N/A: no importer reads these constants.

## Security considerations
- N/A: the test asserts counts and field paths only.

## Rollback considerations
- N/A: revert the commit; this row is part of the Configuration contract release unit.

## Validation plan
- `uv run pytest tests/agent/test_config_effective_snapshot.py -m integration` (plan Validation plan, row 2 and this row): 2 passed with the updated constants.
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- The recorded counts equal the measured inventory with the three new keys present, and the inventory test passes.

## Out of Scope
- The registry entries (row 3), the dataclass fields (row 1), the config file keys (row 6), the parity test table rows (test work per plan Phase 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three paths to `RECORDED_DIFFERING_FIELDS` and update `RECORDED_DIFFERING_COUNT` | Completed | 20261204-124242 | 20261204-143054 | Execute after rows 1, 3 and 6 land Blocked on the concrete values: the recorded counts depend on the numbers written into config/agent.toml (row 6), and no governed source registers a window value (UNK-02). Ask the user for the three integers; execute after rows 1, 3 and 6 land. Unblocked: the maintainer supplied the three integers on 2026-12-04 (window 16000, reserve 3200, margin 800). Measured inventory confirms 15 differing, 29 equal, 15 absent unchanged; the three keys land in the differing group because their code default is the None automatic-value marker. Deviation: executed after procedure 06, which writes the keys, per this row's Details. |
| 2 | Run the validation commands (`rules/tool-gates.md`, `rules/toolchain.md`) | Completed | 20261204-124242 | 20261204-143054 | Cannot run: the recorded inventory cannot be measured until row 1 is executed. pytest tests/agent/test_config_effective_snapshot.py -m integration: 2 passed with the updated constants. Fast gates pass. Module docstring updated to the measured counts, which is the same contract this file pins. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The recorded counts cannot be set without the values written into `config/agent.toml` (row 6). No governed source registers a window value: the plan holds only the ratios (UNK-02), `config/` has no window key, and `docs/` has no context-window statement. The three integers must come from the maintainer. | Yes | 20261204-143054 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (resolve the effective values and register the keys) / `AC-2`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `tests/agent/test_config_effective_snapshot.py`
