## Goal
- Give the untagged two-space command message format one implementation in `CliOutputPort` by routing `write_success` and `write_no_data` through one private helper, record why these two lines carry no `OutputTag`, and pin the shared format with a test, with byte-identical output.

## Priority
Low

## Scope
- **In-Scope**: one private helper and two delegating bodies in `scripts/agent/commands/output_port.py`, one class-docstring sentence, and one parity test in `tests/test_output_port.py`.
- **Out-of-Scope**: adding or changing any `OutputTag`, collapsing the two public methods (both names stay), the `CLIView` forwarding layer and `WriterBase` (the collapse Plan), routing `write_kv` through the helper, and any caller rename.
- **Dependencies**: N/A: none. Sequencing-only: the CLIView collapse Plan deletes the `CLIView` wrappers of these two methods; the two Plans touch different files, so either order works.

## Background
`CliOutputPort.write_success` and `CliOutputPort.write_no_data` both execute `print(f"  {text}")` (`scripts/agent/commands/output_port.py:121-131`); the tagged neighbours use `OutputTag` (`write_error`, `write_validation_error`). Production callers: `cmd_context.py` (2 and 3 calls) and `cmd_session.py` (4 and 3 calls).

## Problem
Verification against the tree confirmed the duplicate body and corrected the Issue in four places. (1) The Issue's claim that the method names are consumed from the MCP-server side is not supported: `tests/mcp_servers/github/test_github_write_outcomes.py:304` is a test named `test_write_success_path_is_unchanged` about GitHub write operations and does not reference `OutputPort`, and `rg write_success write_no_data scripts/mcp_servers scripts/shared` finds nothing (the import contract also forbids `mcp_servers` from importing `agent`). Keeping both public names is still correct, but the reason is call-site intent and the 12 production calls, not a cross-layer consumer. (2) The merged-section comments the Issue cites at line 80 are at `output_port.py:45,97,165,222`; the helper must not disturb them. (3) The `CLIView` wrappers at `cli_view.py:225-231` need no edit here: the collapse Plan deletes them, and before that they delegate to the port unchanged, so `cli_view.py` is not a target. (4) The generated manifest lists classes only (`registry/manifests/agent_api.yaml:171` for `CliOutputPort`), and the generated summary is the first docstring line, which stays unchanged, so no generated file changes; `--check` is still run. The other tag asymmetry is confirmed: success and no-data lines are untagged by design, and nothing records that.

## Reason for Change
The spacing rule for untagged command output is stated twice and the tag-versus-untagged choice is undocumented.

## Implementation Intent
Add `_write_untagged(self, text)` to `CliOutputPort`, make both public methods call it, keep the method names, docstrings, and protocol members, and add one sentence to the class docstring: success and no-data lines are intentionally untagged and tags are reserved for the error, usage, warn, fatal, and context classes.

## Requirements
- `REQ-001`: `CliOutputPort` contains exactly one `print(f"  {text}")` for the untagged format, in `_write_untagged`, and `write_success` and `write_no_data` each delegate to it.
- `REQ-002`: Output is byte-identical (two-space indent, one trailing newline), no protocol member is removed or renamed, and no `OutputTag` value is added.
- `REQ-003`: The `CliOutputPort` class docstring records that success and no-data lines carry no tag.
- `REQ-004`: A test asserts, without `strip()`, that `write_success` and `write_no_data` each print exactly `"  <text>\n"` for the same input; the existing tests compare `captured.out.strip()` and therefore do not pin the indent.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/test_output_port.py` | Modify | Add the parity test | REQ-004; AC-3 | `tests/test_output_port.py:199-210` holds two tests that compare `captured.out.strip()`, so the indent is unpinned today (checked in Step 2) | itself | Verified |
| `scripts/agent/commands/output_port.py` | Modify | Add the private helper, delegate, extend the class docstring | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-4 | `scripts/agent/commands/output_port.py:110-131` (checked in Step 2) | `tests/test_output_port.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/cli_view.py` | `CLIView` forwards both methods (`:225-231`); not edited here | REQ-002 |
| `scripts/agent/output_tags.py` | `OutputTag` vocabulary; no value is added | REQ-002 |
| `scripts/agent/commands/cmd_session.py` | Production callers of both methods (7 calls) | REQ-002 |
| `scripts/agent/commands/cmd_context.py` | Production callers of both methods (5 calls) | REQ-002 |

## Acceptance Criteria
- AC-1: `rg -n 'print\(f"  \{text\}"\)' scripts/agent/commands/output_port.py` matches exactly one line (REQ-001).
- AC-2: `write_success` and `write_no_data` bodies each consist of one call to `_write_untagged` and the `OutputPort` protocol still declares both members (REQ-001, REQ-002).
- AC-3: `uv run pytest tests/test_output_port.py tests/test_cli_view.py tests/agent/commands -q` passes with the existing assertions unchanged and the new parity test collected (REQ-004).
- AC-4: the class docstring contains the untagged-lines sentence, and `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands/output_port.py`, and `uv run python tools/generate_reference_table.py --check` pass (REQ-003).

## Tests
- Add `test_untagged_messages_share_one_format`: for one input both methods print exactly `"  <text>\n"` with no `strip()` (REQ-004).
- Keep `test_clioutputport_write_success_prefix` and `test_clioutputport_write_no_data_prefix` unchanged; they compare the stripped text (REQ-002).
- Run `tests/agent/commands` before and after and compare outcomes (REQ-002).

## Documentation Impact
None expected (REQ-003): `rg -n "write_success|write_no_data|OutputTag" docs` finds only the generated reference rows for the classes, whose summaries do not change; the hand-written CLI chapters make no tag claim for these messages (checked in Step 2). Generated references regenerate through the documentation gates (`rules/tool-gates.md`).

## Assumptions
- The private helper is not part of the public surface, so no generated row changes.
- The CLIView collapse Plan and this Plan edit different files; whichever lands first, the other needs no change beyond a rebase of its test edits.
- `write_kv` keeps its own format; sharing only the indent was left open by the Issue and is not worth a second helper.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `write_kv` should share the indent through the helper | The Issue marks it `Needs confirmation`; the format differs | Left unchanged by this Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/test_output_port.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/output_port.py` | Modify | High | 0 | High (92% single author) | not applicable (rsynced) |

## Design
Path A (two targets; a private-helper extraction).

Architecture: no import change; `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg -n "write_success|write_no_data" scripts tests` lists the protocol and port definitions, the two `CLIView` wrappers, 12 production calls, and the tests. Consumer scan (a private helper is added; no public signature changes): not applicable beyond the rows.

Predictable fallout check: generated blocks, pinned counts, module size, skill size, and tool inventory are not affected.

Validation quality baseline (HEAD `655b82704`): `tests/test_output_port.py` has 41 tests; the two tests for these methods compare the stripped text. diff-cover: the helper lines are covered by the existing and new tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Test first**
   - [ ] Add the parity test; it passes against the current code (REQ-004; `tests/test_output_port.py`)
2. **Phase 2: Extraction**
   - [ ] Add `_write_untagged`, delegate both methods, extend the class docstring (REQ-001, REQ-002, REQ-003; `scripts/agent/commands/output_port.py`)
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-001, REQ-002, REQ-003, REQ-004; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/` | Unit | `uv run pytest tests/test_output_port.py tests/test_cli_view.py tests/agent/commands -q` | Pass; existing assertions unchanged |
| `scripts/`, `tests/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy --no-namespace-packages scripts/agent/commands/output_port.py`; `PYTHONPATH=scripts uv run lint-imports` | Clean; 10 kept, 0 broken |
| repository | Claim sweep and generator | `rg -n 'print\(f"  \{text\}"\)' scripts/agent/commands/output_port.py`; `uv run python tools/generate_reference_table.py --check` | One match; no drift |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: the helper changes spacing by one character → **Mitigation**: the new unstripped test pins the indent and the trailing newline.
- **Risk**: an `OutputPort` implementer elsewhere relies on the method bodies → **Mitigation**: `rg` finds no other implementer; the protocol and names are unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: test first (row 1) | Completed | — | 20261215-185004 |  |
| 2 | Phase 2: extraction (row 2) | Completed | — | 20261215-185004 |  |
| 3 | Phase 3: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-121220_02_scripts_agent_commands_output_port.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102128_replrev010_dedup-output-port-writes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-115408
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `tests/test_output_port.py`, `scripts/agent/commands/output_port.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Issue Testing Expectations (the Issue says existing tests assert exact strings; they strip, so a pin is added because the shared helper is the new contract) | `tests/test_output_port.py` | 1 | AC-3 | `tests/test_output_port.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Step 2 found two identical bodies | `scripts/agent/commands/output_port.py` | 2 | AC-1, AC-2, AC-4 | `tests/test_output_port.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints | `scripts/agent/commands/output_port.py` | 2 | AC-1, AC-2, AC-4 | `tests/test_output_port.py` | Explicit in issue |
| REQ-003 | Issue Implementation Intent | `scripts/agent/commands/output_port.py` | 2 | AC-1, AC-2, AC-4 | `tests/test_output_port.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-121220 -->
