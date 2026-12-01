## Goal
Replace the fast-mode gate that runs the stage tool's `list` by one that runs the viewer's `list` (`REQ-001`: the in-flight status gate runs through `tools/view_workitem.py`, under the name `view_workitem_list` (new), with unchanged patterns and mode).

## Scope
**Release unit**: gate-rule-pair

- In scope: the one `Gate` entry named `manage_workitem_stage_list` in `tools/_validation_gate_defs.py`.
- The drift check compares this table with the `rules/tool-gates.md` row, which the seq 02 procedure changes; the two procedures are one unit and are validated together after seq 02.

## Assumptions
- The gate's `source` stays `SOURCE_ROUTING`, its `mode` stays `MODE_FAST`, and its `patterns` stay `plans/**` and `implementations/**` (Plan Design).
- The checker id derived from the new command is `view_workitem:list`; no other gate runs `tools/view_workitem.py`, so the id is unique (verified against the gate table in Step 3a).
- The gate keeps the runtime placeholders `<kind>` and `<status>`, so it stays hidden from the default summary as before.
- Only the Issue names the old gate; no test or document does (`rg` over the repository, excluding `done/`).
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Rename the gate to match the tool it runs; keep its position in the routing table so the table order stays the order of `rules/tool-gates.md`.

## Alternatives considered
N/A: a one-entry rename and command swap specified by the Plan.

## Implementation
### Target file
`tools/_validation_gate_defs.py`

### Procedure
1. In the `Gate` entry named `manage_workitem_stage_list`, change `name` to `view_workitem_list` (new) and the script path in `command` from `tools/manage_workitem_stage.py` to `tools/view_workitem.py`.
2. Leave `list`, `--kind`, `<kind>`, `--status`, `<status>`, `source`, `mode`, and `patterns` as they are.

### Method
- The resulting command is `uv run python tools/view_workitem.py list --kind <kind> --status <status>`.

### Details
- Do not touch the neighbouring `manage_workitem_stage_detect_stale` gate.

## Compatibility considerations
The gate id changes from `manage_workitem_stage:list` to `view_workitem:list`; the drift check compares ids, so the `rules/tool-gates.md` row must change in the same unit (seq 02).

## Security considerations
N/A: a command string in a static table.

## Rollback considerations
N/A: revert the commit, together with seq 02.

## Validation plan
- `uv run ruff format tools/_validation_gate_defs.py`, `uv run ruff check tools/_validation_gate_defs.py`, `uv run mypy tools/_validation_gate_defs.py`, `uv run bandit tools/_validation_gate_defs.py`.
- After seq 02: `uv run pytest tests/tools/test_run_validation_gates.py -v` and `uv run python tools/run_validation_gates.py drift`.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.

## Completion criteria
- The table has no gate `manage_workitem_stage_list` and has `view_workitem_list` (new) with the viewer command and unchanged patterns, mode, and source.
- ruff, mypy, and bandit are clean; the drift test and `drift` command pass once seq 02 is in.

## Out of Scope
- Editing `rules/tool-gates.md` (seq 02) or any other gate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-102859 | 20261201-110427 | Files: tools/_validation_gate_defs.py Gate renamed to view_workitem_list, command swapped; ruff, mypy, bandit pass |
| 2 | Run the drift and gate tests per Validation plan (after seq 02) | Completed | 20261201-110427 | 20261201-110427 | No new test: the existing drift tests are the check Drift tests red until seq 02 (expected, in unit); after it tests/tools/test_run_validation_gates.py 117 passed, run_validation_gates.py drift OK |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-110427 | 20261201-110427 | Unit full suite: attempt 1 17096 passed, 2 failed (mdq); attempt 2 17095 passed, 3 failed (mdq 1, eventbus 2); different tests each run, all pass in isolation and per module (81 passed), none import a file this unit changed; classified unrelated load-dependent failures (runs took 744-772 s vs 373 s earlier), recorded and continued; diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-001` (the in-flight status gate runs the viewer)
- **Source issue**: issues/20261201-090710_wkitem003_retire-stage-list-show.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-100952_wkitem003_retire-stage-list-show.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-101508
- **Related target files**: `tools/_validation_gate_defs.py`
