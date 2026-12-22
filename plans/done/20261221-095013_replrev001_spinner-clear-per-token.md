## Goal
- Make the CLI spinner line clear happen only when a spinner was actually active, and give the clear width a single shared owner, so the streaming answer line is no longer blanked per token.

## Priority
Medium

## Scope
- **In-Scope**: moving the clear print inside the spinner-active guard in `CLIView.stop_spinner`; one shared clear-width constant read by the view clear and the port progress clear; byte-capture tests for the two cases.
- **Out-of-Scope**: spinner glyph choice, progress-message text, the `[warn]`/`[fatal]` prefixes, and the output-port tag format owners settled by replrev010; the `write_progress` 24-column content pad (a content width, not a clear width; see Assumptions).
- **Dependencies**: replrev009 (archived, landed) defines the CLIView-to-port delegation shape this Plan must keep; no open dependency.

## Background
`scripts/agent/factory.py` wires the LLM token callback to `CLIView.write_token` (`factory.py:105`, `on_token=view.write_token`), which calls `self.stop_spinner()` then `CliOutputPort.write_token` (`cli_view.py:88-91`). `CliOutputPort.write_token` accumulates the answer on one line (`output_port.py:172-174`). In `CLIView.stop_spinner`, the stop-event set is guarded by the spinner task being live, but `print("\r" + " " * 40 + "\r", end="", flush=True)` sits outside that branch and runs on every call (`cli_view.py:131-136`). The clear width has three independent owners: 40 in `CLIView.stop_spinner` (`:136`), 32 in `CliOutputPort.clear_progress` (`output_port.py:198`), and a 24-column pad in `CliOutputPort.write_progress` (`:194`). The cliview documentation states that token output stops the spinner first (`docs/23_agent/agent_07_02_cli-and-commands-cliview.md:41`) and that the spinner's terminal-control writes bypass the port (`:47`).

## Problem
Every token rewrites columns 0-39 of the accumulating answer line before appending the token, so a streaming answer flickers and the leading part of the line is repeatedly destroyed and re-overwritten. The same fix removes a constant per-token write on a hot path. The three different clear widths cannot be kept visually consistent. All three literals are present in current source as the Issue states (confirmed in Step 2).

## Reason for Change
The clear is correct once per spinner lifecycle but wrong per token; the shipped streaming output depends on column position in a way no test pins down. The duplicate width literals are the same output-format ownership problem already settled for untagged writes by replrev010.

## Implementation Intent
Keep the documented behavior "token output stops the spinner first", make the line clear happen only when a spinner was actually active, and keep one width constant shared by the view clear and the port's progress clear. No change to the spinner animation itself.

## Requirements
- `REQ-001`: `CLIView.stop_spinner` emits the clear sequence only when the spinner task was live at the call.
- `REQ-002`: The clear width has one definition shared by the view clear and the port's progress clear; both read it.
- `REQ-003`: Tests assert that a token written while no spinner is active performs no clear print, and a single token written while the spinner is active produces exactly one clear, and a token written after the spinner task has exited (awaited past one 0.1 s animation tick) produces none.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/output_port.py` | Modify: define the single clear-width constant (REQ-002 owner) read by `CliOutputPort.clear_progress` | REQ-002 requires one definition; the port owns output-format formats per the replrev010 ownership precedent | REQ-002 | `scripts/agent/output_port.py` `clear_progress` hardcodes 32 spaces at `:198` (checked in Step 2) | `tests/test_output_port.py` | Verified |
| `scripts/agent/cli_view.py` | Modify: move the clear print in `CLIView.stop_spinner` inside the spinner-active branch and read the shared constant | REQ-001 requires the clear only when the spinner was live; the print at `:136` currently runs unguarded | REQ-001; REQ-002 | `scripts/agent/cli_view.py` `stop_spinner` `:133-136`: guard at `:133`, unguarded print at `:136`; call sites `write_token` `:90`, `write_progress` `:111`, `start_spinner` `:116` (checked in Step 2) | `tests/test_cli_view.py` | Verified |
| `tests/test_cli_view.py` | Modify: add byte-capture tests for the no-spinner token case and the exactly-one-clear active case | REQ-003; existing tests assert content presence only, not the absence of clear bytes, and `test_clear_progress` `:146-149` pins a `>= 32` lower bound | REQ-003 | `tests/test_cli_view.py` `test_write_token` `:112-115`, `test_stop_spinner_is_idempotent` `:325-332`, `test_write_token_stops_spinner` `:336-347` (checked in Step 2) | itself | Verified |
| `tests/test_output_port.py` | Modify: pin that `CliOutputPort.clear_progress` emits the shared constant width | REQ-003; `test_clioutputport_clear_progress` `:275-279` patches `print` and asserts nothing, so the shared owner is not pinned | REQ-003 | `tests/test_output_port.py` `test_clioutputport_clear_progress` `:275-279` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/factory.py` | Names the token callback wiring (`on_token=view.write_token`, `:105`) that makes the per-token clear a hot path; not modified | REQ-001 |
| `scripts/agent/startup_component_init.py` | Wires `on_llm_wait_end=self._view.stop_spinner` (`:126`); consumer-scan candidate: its behavior is consistent because the clear still runs whenever a spinner was active; not modified | REQ-001 |
| `docs/23_agent/agent_07_02_cli-and-commands-cliview.md` | Holds the documented statements the fix must keep accurate (`:41` spinner stops before tokens, `:47` spinner writes bypass the port); no change required | REQ-001 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Consumer-scan candidate at `:318` names `McpServerStarter` for the startup retry policy, not spinner output; not affected | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): With no spinner active, `CLIView.write_token` writes the token only, with no blanking bytes.
- AC-2 (REQ-001): With the spinner active, the first stop emits the clear; once the spinner task has exited (at most one 0.1 s animation tick later), further tokens emit no clear, so the clear is no longer per token.
- AC-3 (REQ-002): The width constant has one definition; the view and the port both read it.
- AC-4 (REQ-003): Targeted cli_view/output_port tests pass and `uv run ruff check` reports no finding on the changed files.

## Tests
- REQ-003: targeted pytest on `tests/test_cli_view.py` and `tests/test_output_port.py`, including a byte-capture assertion for the no-spinner token case.
- REQ-003: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.
- Pins checked in Step 3: `tests/test_cli_view.py:149` (`len(captured.out) >= 32` lower bound, passes under the recommended width; see Unknowns), `tests/test_output_port.py:42` (protocol method-name inventory, unaffected), `tests/test_cli_view.py:331` (`count("\r") >= 3` on the active-spinner idempotency case, still satisfied because the spinner task is live at each call there).

## Documentation Impact
Verify the cliview documentation sentence stays accurate after the fix (`agent_07_02 :41`); no new documentation content. The statement is behavior-level ("token output stops the spinner first") and remains true; no doc file is a modification target.

## Assumptions
- The recommended shared width value is 40: it fully covers every line the clears blank, preserves the existing view clear behavior, and keeps the `tests/test_cli_view.py:149` lower-bound pin green; the owner may override with 32 or 24 (see Unknowns; 24 would break that pin, 32 would not fully cover the view clear).
- Adversarial finding (Step 3a): `stop_spinner` keys its guard on `not self._spinner_task.done()`, and `_spinner_task` is never reset to `None` after a stop (`scripts/agent/cli_view.py:50`, `:129`, `:133`); the task stays not-done until `_spin` wakes from its `0.1 s` sleep, so repeated calls inside that window each still clear. Recommended decision: keep the guard as designed (the defect is a clear per token for the whole stream, which the guard removes after at most one tick) and state the window in AC-2; resetting `_spinner_task` to `None` would give a strict single clear but changes the `tests/test_cli_view.py:331` `count("\r") >= 3` pin, so it is not taken here. Tests must `await asyncio.sleep(0.15)` between the active-case token and the post-stop token.
- The `write_progress` 24-column pad is a content width, not a clear width; the Issue's Required Changes scope covers only the clear width, so the pad stays as is unless the owner decides otherwise.
- The constant lives in `scripts/agent/output_port.py` because the port owns output-format formats per the replrev010 precedent, and `cli_view.py` already imports `agent.output_port` (no new dependency edge).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which clear width value the owner wants as the single constant (40, 32, or 24); the Issue requires one owner, not one value (`Needs confirmation`, carried from Step 2) | No owner decision recorded | Owner decision. Recommended: 40 (covers all clears, keeps the `tests/test_cli_view.py:149` pin green). This changes only the emitted width, not which row or symbol is touched, so this Plan proceeds on the recommendation | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/output_port.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/cli_view.py` | Modify | Medium | 4 | High (97% single author) | not applicable (rsynced) |
| `tests/test_cli_view.py` | Modify | Low | 3 | High (95% single author) | not applicable (rsynced) |
| `tests/test_output_port.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3 Path B): `cli_view.py` depends on `output_port.py`; the constant is defined in the port and read by the view (existing import edge `from agent.output_port import ...`), so no new import edge and no contract change for the 15 `agent.output_port` importers and 15 `agent.cli_view` importers, none of which read the width literals.
- Consumer scan (`stop_spinner`, `clear_progress` via `tools/scan_change_consumers.py`): internal cli_view call sites (`write_token` `:90`, `write_progress` `:111`, `start_spinner` `:116`) change visible behavior only for the no-active-spinner case, which is the intended fix; `startup_component_init.py:126` callback keeps its behavior when a spinner is active; the `adr_02_01_004:318` candidate is not affected (retry policy, not spinner output).
- Predictable fallout: module sizes `cli_view.py` 6034 B and `output_port.py` 8163 B, far below the 32768 B gate, so no split row; pinned counts — `tests/test_cli_view.py:149` is a lower bound that passes under the recommended value, `tests/test_output_port.py:42` is a name inventory, unaffected; no tool inventory or generated-block change.
- Historical analysis: 30-day churn 4 (`cli_view.py`), 3 (`test_cli_view.py`), 2 (`test_output_port.py`), 1 (`output_port.py`).
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. `pip-audit` not required (no dependency upgrade). Persisted-schema check: not applicable.

## Implementation steps
1. **Phase 1: Shared constant (Core Logic)**
   - [ ] Define the single clear-width constant in `scripts/agent/output_port.py` and make `CliOutputPort.clear_progress` read it (REQ-002).
2. **Phase 2: Guard move (Core Logic)**
   - [ ] Move the clear print in `CLIView.stop_spinner` inside the spinner-active branch and make it read the shared constant (REQ-001; REQ-002; `scripts/agent/cli_view.py`).
3. **Phase 3: Tests**
   - [ ] Add the no-spinner token byte-capture test and the exactly-one-clear active test (REQ-003; `tests/test_cli_view.py`).
   - [ ] Add the clear-width assertion reading the shared constant (REQ-003; `tests/test_output_port.py`).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run targeted pytest on `tests/test_cli_view.py` and `tests/test_output_port.py` and the fast validation gates for the changed files (REQ-003; `scripts/agent/output_port.py`, `scripts/agent/cli_view.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/cli_view.py` | Unit (byte capture) | `uv run pytest tests/test_cli_view.py` | No-spinner token writes no clear bytes; active-spinner stop emits exactly one clear |
| `scripts/agent/output_port.py` | Unit | `uv run pytest tests/test_output_port.py` | `clear_progress` emits the shared constant width |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff and mypy clean; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: `start_spinner` previously cleared a residual line even when no spinner was active; after the move it no longer does, so a leftover progress line could remain visible → **Mitigation**: the intended behavior is exactly this change (clear only when a spinner was live); `write_progress` and the spinner animation overwrite the current line, and the new tests pin the case.
- **Risk**: choosing a width below the existing view clear width shrinks the blanking coverage → **Mitigation**: proceed on the recommended value 40 per Assumptions until the owner overrides.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Define the shared clear-width constant in the port | Completed | — | 20261222-114349 |  |
| 2 | Move the clear inside the spinner-active guard | Completed | — | 20261222-114349 |  |
| 3 | Add the two test-module assertions | In Progress | — | — |  |
| 4 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-101045_01_scripts_agent_output_port.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261222-101045_02_scripts_agent_cli_view.py.md | 2,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-010538_replrev001_spinner-clear-per-token.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-095013
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/output_port.py`, `scripts/agent/cli_view.py`, `tests/test_cli_view.py`, `tests/test_output_port.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; unguarded clear verified at `scripts/agent/cli_view.py:136` | `scripts/agent/cli_view.py` | Phase 2 | AC-1, AC-2 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes; three width owners verified at `scripts/agent/cli_view.py:136`, `scripts/agent/output_port.py:194`, `:198` | `scripts/agent/output_port.py` | Phase 1 | AC-3 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-003 | Testing Expectations; unpinned byte behavior verified at `tests/test_output_port.py:275-279` | `tests/test_cli_view.py` | Phase 3 | AC-4 | Validation plan row 1 | Explicit in issue |
| REQ-003 | Testing Expectations; unpinned clear width at `tests/test_output_port.py:275-279` | `tests/test_output_port.py` | Phase 3 | AC-4 | Validation plan row 2 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-101045 -->
