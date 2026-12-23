## Goal
- Replace the four local `_annotate_tool` copies of the file and git servers with one shared helper that attaches only the availability fields, remove the per-entry `server_key` literal that `build_tools_response()` already overwrites, and use the module `*_SERVER_KEY` constants in the touched `list_tools` functions, without changing the parsed `/v1/tools` response of any of the four servers.

## Priority
Low

## Scope
- **In-Scope**: one helper `with_availability` next to `build_tools_response()` in `scripts/mcp_servers/server.py`; its use in `file/read_server.py`, `file/write_server.py`, `file/delete_server.py`, and `git/git_server.py`; the module constant instead of the string literal in each touched `build_tools_response(...)` call; a characterization test of the `/v1/tools` body of the four servers, written first.
- **Out-of-Scope**: the other six servers' tools endpoints; `_build_security_posture` and `list_tools` beyond the annotation step; audit emission (the file audit boundary Plan); the class attribute `server_key = "git"` at `scripts/mcp_servers/git/git_server.py:599`, a literal that duplicates `GIT_SERVER_KEY` outside `list_tools`; any change to availability semantics; documentation (see Documentation Impact).
- **Dependencies**: N/A: none. The file audit boundary Plan edits `call_tool` and the audit helpers of the write and delete servers, and the server-key declaration Plan edits the class attributes of the read server; this Plan edits `_annotate_tool` and `list_tools`. The regions are separate and no order is required.

## Background
Verified at current source (Step 2).
- The four copies: `scripts/mcp_servers/file/read_server.py:138-146`, `write_server.py:144-152`, `delete_server.py:146-154`, and `scripts/mcp_servers/git/git_server.py:347-355`. The three file copies are identical but for the literal key; the git copy first computes `enabled` and `reason` with `_git_tool_availability(cfg, tool["name"])`. Each `list_tools` then passes the same literal to `build_tools_response(..., "<key>", ...)`: `read_server.py:159`, `write_server.py:165`, `delete_server.py:167`, `git_server.py:371` (checked in Step 2).
- Issue Unknown resolved: the per-entry `server_key` is redundant. `build_tools_response()` builds every entry as `{**t, "server_key": server_key}` (`scripts/mcp_servers/server.py:530`), so the value it sets always wins, and the annotated entry goes straight into that call. `docs/22_mcp/mcp_07_tool_schema_export_policy.md:51` already says `server_key` is "Added by `build_tools_response()`". No other code reads the per-entry key between the two steps (the four `list_tools` bodies, checked in Step 2).
- Consequence for the response: removing the key from the annotation changes only the position of `server_key` inside each tool entry. Today the annotation puts it before `enabled`; a dict spread keeps an existing key's position, so after the change it comes after `disabled_reason`. The parsed JSON object is equal. The consumers read the body with `.json()` and look keys up by name (`tests/mcp_servers/git/test_tools_endpoint.py`, discovery in `scripts/agent/services/mcp_tool_discovery.py`), and a search for hashing of tool payloads (`tools_hash`, `manifest_hash`, `schema_hash`) in `scripts/` found none (checked in Step 2).
- The module constants exist at module level in all four modules: `FILE_READ_SERVER_KEY` (`read_server.py:50`), `FILE_WRITE_SERVER_KEY` (`write_server.py:67`), `FILE_DELETE_SERVER_KEY` (`delete_server.py:70`), `GIT_SERVER_KEY` (`git_server.py:91`) (checked in Step 2).
- The helper's home: `scripts/mcp_servers/server.py` already holds `build_tools_response()` and every one of the four modules imports from it (`git_server.py:76-83`), so no new import edge is created; `server.py` is 24365 B with 8403 B of headroom under the module-size limit reported by `tools/fill_affected_areas.py`, and the helper adds well under 1 KB (checked in Step 2).
- No test names `_annotate_tool` (`rg` over `tests/`). Existing tests read `enabled` and `disabled_reason` types and filtering for the file servers and git (`tests/mcp_servers/git/test_tools_endpoint.py:104-124,255-345`), but none compares a whole entry to an independently built expectation or asserts `server_key` for the file servers (checked in Step 2).
- Path B: 6 target rows, one of them in the shared server base.

- Correction (procedure phase, adversarial verification): the server-key declaration Plan has landed. `FileReadMCPServer`, `FileWriteMCPServer`, and `FileDeleteMCPServer` now declare `server_key = <CONSTANT>`, so no other open change remains in `read_server.py`; `git_server.py` still declares the literal `server_key = "git"` (Out-of-Scope). The annotation functions, `list_tools` bodies, and `server.py` lines cited above are unchanged.

## Problem
Four copies of one transformation carry the server key as a literal that must match a constant and the value passed to `build_tools_response()`, which overwrites it anyway; a change in one place can leave the others stale.

## Reason for Change
A small duplication with drift risk on a published field. It is a maintainability change with no behavior impact, so it is not time-sensitive.

## Implementation Intent
- Decision: drop the redundant `server_key` from the annotation instead of sharing it, as the Issue directs once the redundancy is confirmed. The shared helper then assembles only `enabled` and `disabled_reason`, so a key can no longer drift between the annotation and the `build_tools_response()` argument.
- Helper: `with_availability(tool: McpTool, enabled: bool, disabled_reason: str) -> dict[str, Any]` returning `{**tool, "enabled": enabled, "disabled_reason": disabled_reason}`, defined beside `build_tools_response()`. The git availability logic stays in `git_server.py`; its `list_tools` computes the pair and calls the helper.
- Replace the literal in each of the four `build_tools_response(...)` calls with the module constant.
- Characterization first: a new test builds the expected `/v1/tools` body for each of the four servers from `TOOL_LIST` and the availability facts, independently of the code under test, and compares it with the parsed response, for the enabled case and for the disabled case. It passes on the unchanged tree and after the change.
- The key-order difference is accepted and recorded (UNK-01); the characterization compares parsed objects and a second assertion pins that `server_key` is present, a string, and equal to the constant.
- Touch only the annotation step and the key argument of `list_tools`.

## Requirements
- `REQ-001`: A characterization test pins the parsed `/v1/tools` body of the four servers, enabled and disabled, against an independently built expectation, and passes before and after the change.
- `REQ-002`: One shared helper in `scripts/mcp_servers/server.py` assembles the availability fields, and no local `_annotate_tool` remains in the four modules.
- `REQ-003`: The per-entry `server_key` is removed from the annotation, and each touched `build_tools_response(...)` call passes the module `*_SERVER_KEY` constant, so no literal duplicating a constant remains in the touched `list_tools` functions.
- `REQ-004`: Availability semantics are unchanged; the parsed `/v1/tools` response of each of the four servers is equal before and after, in the enabled and the disabled-reason cases; only the key order inside a tool entry may differ.
- `REQ-005`: The import contract holds (`.importlinter`, no import cycle) and the existing tool schema and discovery tests pass without edit.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/test_tools_endpoint_annotation.py` | Create: characterization of the parsed `/v1/tools` body of four servers (enabled and disabled), plus a helper unit test | New file: no test compares a whole entry or asserts the file servers' `server_key` | REQ-001; REQ-004; AC-1; AC-3 | New file; endpoint code at `scripts/mcp_servers/file/read_server.py:151-165` and `scripts/mcp_servers/git/git_server.py:363-375`; neighbouring tests `tests/mcp_servers/git/test_tools_endpoint.py:104-124` (checked in Step 2) | itself | Verified |
| `scripts/mcp_servers/server.py` | Modify: add `with_availability` beside `build_tools_response` | One home for the shared assembly | REQ-002; AC-2 | `build_tools_response` at `scripts/mcp_servers/server.py:507-544`, the `server_key` overwrite at `:530` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Verified |
| `scripts/mcp_servers/file/read_server.py` | Modify: remove `_annotate_tool`, call the helper, pass `FILE_READ_SERVER_KEY` | Local copy and literal | REQ-002; REQ-003; AC-2; AC-4 | `scripts/mcp_servers/file/read_server.py:138-165` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Verified |
| `scripts/mcp_servers/file/write_server.py` | Modify: the same with `FILE_WRITE_SERVER_KEY` | Local copy and literal | REQ-002; REQ-003; AC-2; AC-4 | `scripts/mcp_servers/file/write_server.py:144-170` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Modify: the same with `FILE_DELETE_SERVER_KEY` | Local copy and literal | REQ-002; REQ-003; AC-2; AC-4 | `scripts/mcp_servers/file/delete_server.py:146-172` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify: remove `_annotate_tool`, compute the pair in `list_tools`, call the helper, pass `GIT_SERVER_KEY` | Local copy and literal | REQ-002; REQ-003; AC-2; AC-4 | `scripts/mcp_servers/git/git_server.py:347-375` (checked in Step 2) | `tests/mcp_servers/test_tools_endpoint_annotation.py`, `tests/mcp_servers/git/test_tools_endpoint.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/server.py` | `build_tools_response()` and the key overwrite | REQ-002; REQ-003 |
| `tests/mcp_servers/git/test_tools_endpoint.py` | Existing fixtures that configure the enabled and disabled cases for the file servers and git | REQ-001 |
| `tests/mcp_servers/test_tool_schema_contract.py` | Runtime contract over the same entries; must stay green | REQ-005 |
| `scripts/agent/services/mcp_tool_discovery.py` | The consumer of the response; confirms key lookup by name | REQ-004 |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | States that `build_tools_response()` injects `server_key` | REQ-003 |
| `.importlinter` | The import contract that must hold | REQ-005 |

## Acceptance Criteria
- AC-1 (REQ-001): the characterization test is green on the unchanged tree and after the change, for the four servers in the enabled and the disabled cases.
- AC-2 (REQ-002): no `_annotate_tool` remains in the four modules (`rg -n "_annotate_tool" scripts` returns no line), and the shared helper has one definition.
- AC-3 (REQ-004): the parsed `/v1/tools` body of each of the four servers equals the pre-change body, and `server_key` in every entry equals the module constant.
- AC-4 (REQ-003): no string literal equal to a `*_SERVER_KEY` constant remains in the touched `list_tools` functions.
- AC-5 (REQ-005): `tests/mcp_servers/test_tool_schema_contract.py`, `tests/mcp_servers/git/test_tools_endpoint.py`, and the discovery tests pass without edit; `lint-imports` and `tools/check_import_cycles.py` pass.

## Tests
- REQ-001, REQ-004: `tests/mcp_servers/test_tools_endpoint_annotation.py`, run green before any production edit and again after.
- REQ-002, REQ-003: the search check of AC-2 and AC-4, run once after the edit.
- REQ-005: `uv run pytest tests/mcp_servers tests/agent/services -q -k "tool or discovery or tools_endpoint"`, ruff, mypy, `lint-imports`.
- diff-cover: baseline recorded at implementation for `scripts/mcp_servers/server.py` and the four modules.

## Documentation Impact
None required. `docs/22_mcp/mcp_07_tool_schema_export_policy.md:51` already states that `server_key` is added by `build_tools_response()`, and the change makes that sentence strictly true; no other MCP document describes where the key is attached (`rg` over `docs/22_mcp`, checked in Step 2).

## Assumptions
- Overlap judgment (Step 8b): other Plans edit the same files in other regions, so no ordering is needed. The file audit boundary Plan edits `call_tool` and the audit helpers of the write and delete servers, and the server-key declaration Plan edits the class attributes of the read server; this Plan edits `_annotate_tool`, `list_tools`, and one import line of each module. Any order merges without text conflict.
- Post-freeze overlap result (Step 8b): the tool reported three overlaps, all compatible. On `scripts/mcp_servers/file/write_server.py` and `scripts/mcp_servers/file/delete_server.py` the file audit boundary Plan edits `call_tool` and the audit helpers, in regions this Plan does not touch. On `scripts/mcp_servers/file/read_server.py` the server-key declaration Plan adds one class attribute `server_key = FILE_READ_SERVER_KEY` and leaves `_annotate_tool` and `list_tools` alone; both Plans use the same module constant, so they agree. No `Depends on` bullet is needed.
- The `/v1/tools` body of the four servers is parsed with `.json()` by every consumer in the repository; none depends on key order within an object.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner accepts that `server_key` moves from before `enabled` to after `disabled_reason` in each served tool entry, which is a byte-level difference of the response but not a difference of the parsed object | The Issue asks for an identical response, and byte equality is stricter than the consumers need | Recommendation applied here: accept it, since every consumer parses the body and looks keys up by name, and the characterization compares parsed objects. If the owner requires byte equality, keep the key in the helper in its current position and take it from the constant, which keeps the single source but not the full simplification | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/test_tools_endpoint_annotation.py` | Create | Low: new test | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/mcp_servers/server.py` | Modify | High: the base module of every server; one function is added | 16 | High (98% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/read_server.py` | Modify | Medium: the annotation step of `/v1/tools` | 8 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_server.py` | Modify | Medium: the annotation step of `/v1/tools` | 11 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_server.py` | Modify | Medium: the annotation step of `/v1/tools` | 12 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_server.py` | Modify | Medium: the annotation step of `/v1/tools` | 15 | High (97% single author) | not applicable (rsynced) |

## Design
- Path B: six rows, one in the shared server base.
- Import edges: each of the four modules already imports from `mcp_servers.server`; `with_availability` is added to that import list, and `McpTool` is already imported by `server.py`. No new edge; `lint-imports` and `tools/check_import_cycles.py` confirm at implementation.
- Consumer scan: `_annotate_tool` has no caller outside its own module (`rg` over `scripts/` and `tests/`); the new helper is public in `server.py` and is used only by the four modules.
- Predictable fallout check: `server.py` keeps 8403 B of headroom after a helper of under 1 KB, and `git_server.py` (6596 B of headroom) shrinks by the removed function; the tool schema contract reads entries by name; the generated-reference tables carry no `/v1/tools` body; no test pins key order.
- Churn note: `server.py` changed 16 times and `git_server.py` 15 times in 30 days, so the implementation cycle starts from a fresh read of each file and rebases before the final check.
- Deploy hand-off: the Plan changes `scripts/`, so after implementation `skills/deploy/SKILL.md` is the next step; this Plan does not run it.
- Post-freeze overlap judgment (Step 8b): `finalize_plan.py --stage post-freeze` reported three overlaps, judged compatible (see Assumptions).

## Implementation steps
1. **Phase 1: Characterize before editing**
   - [ ] Write the four-server, enabled and disabled characterization and run it green on the unchanged tree (REQ-001; REQ-004; `tests/mcp_servers/test_tools_endpoint_annotation.py`).
2. **Phase 2: Shared helper**
   - [ ] Add `with_availability` beside `build_tools_response` and a unit test (REQ-002; `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_tools_endpoint_annotation.py`).
3. **Phase 3: Migrate the four modules**
   - [ ] Migrate the read, write, and delete servers (REQ-002; REQ-003; `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`).
   - [ ] Migrate the git server (REQ-002; REQ-003; `scripts/mcp_servers/git/git_server.py`).
4. **Phase 4: Verification and deploy hand-off**
   - [ ] Run the characterization, the existing tool and discovery tests, the static gates, and the diff-cover check (REQ-004; REQ-005; `scripts/mcp_servers/server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/git/git_server.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` (REQ-005; `scripts/mcp_servers/server.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_tools_endpoint_annotation.py` | Characterization on the four servers, unit test of the helper | `uv run pytest tests/mcp_servers/test_tools_endpoint_annotation.py -q` | Green before and after the change |
| Existing tool, schema, and discovery tests | Regression | `uv run pytest tests/mcp_servers/git/test_tools_endpoint.py tests/mcp_servers/test_tool_schema_contract.py tests/mcp_servers/test_tool_schema.py tests/agent/services -q` | All pass without edit |
| Static gates | Lint, types, security, imports | `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts/mcp_servers`, `uv run lint-imports`, `uv run python tools/check_import_cycles.py` | No new finding |
| Full gate set | Repository gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: a consumer outside the repository depends on the key order of a tool entry → **Mitigation**: none is known and the repository consumers parse by name; recorded as UNK-01 with a byte-preserving fallback.
- **Risk**: the helper changes the git disabled-reason path → **Mitigation**: git keeps `_git_tool_availability`, and the characterization covers an enabled and a disabled git configuration.
- **Risk**: another Plan edits the same server files → **Mitigation**: recorded in Assumptions; the regions differ.
- **Risk**: a change to the shared `server.py` affects the other six servers → **Mitigation**: the change only adds a function; the six servers do not call it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterize the `/v1/tools` bodies | Completed | 20261223-102029 | 20261223-102400 | Procedure 01 landed: tests/mcp_servers/test_tools_endpoint_annotation.py (14 endpoint pins, green on the unchanged tree); archived to implementations/done/ |
| 2 | Add the shared helper | Completed | 20261223-102600 | 20261223-103157 | Procedure 02 landed: with_availability in scripts/mcp_servers/server.py plus its unit test in the same test file |
| 3 | Migrate the four modules | Completed | 20261223-103300 | 20261223-104240 | Procedures 03-06 landed: _annotate_tool removed in the file read/write/delete and git servers; with_availability and the module key constants used instead |
| 4 | Verify and hand off to deploy | Completed | 20261223-104348 | 20261223-105048 | End-of-batch run (run_validation_gates.py --full --only pytest,diff-cover) passed: pytest Pass, diff-cover Pass (100% of the 3 measured added lines; scripts/mcp_servers/file/*_server.py are coverage-omitted by pyproject [tool.coverage.run]). Deploy hand-off (skills/deploy/SKILL.md) is the user's decision and was not run. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-092833_01_tests_mcp_servers_test_tools_endpoint_annotation.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261223-092833_02_scripts_mcp_servers_server.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-092833_03_scripts_mcp_servers_file_read_server.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261223-092833_04_scripts_mcp_servers_file_write_server.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261223-092833_05_scripts_mcp_servers_file_delete_server.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261223-092833_06_scripts_mcp_servers_git_git_server.py.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-100235_mcpconv008_tool-annotation-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-222837
- **Evidence revision**: 067f039f3b83a91d6845ebb0598a493863cdf546
- **Related target files**: `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/server.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (characterize the `/v1/tools` body of the four servers) and Testing Expectations (enabled and disabled) | `tests/mcp_servers/test_tools_endpoint_annotation.py` | 1, 2 | AC-1, AC-3 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Explicit in issue |
| REQ-004 | Constraints (response and availability semantics unchanged); key-order consequence measured from the dict spread at `server.py:530` | `tests/mcp_servers/test_tools_endpoint_annotation.py` | 1, 2 | AC-1, AC-3 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent (one shared helper next to `build_tools_response()`) and Acceptance Criteria (no local `_annotate_tool`); four copies located in Step 2 | `scripts/mcp_servers/server.py` | 2, 4 | AC-2 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent (one shared helper next to `build_tools_response()`) and Acceptance Criteria (no local `_annotate_tool`); four copies located in Step 2 | `scripts/mcp_servers/file/read_server.py` | 3, 4 | AC-2, AC-4 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent (module constants, redundant key removed); overwrite at `scripts/mcp_servers/server.py:530` | `scripts/mcp_servers/file/read_server.py` | 3, 4 | AC-2, AC-4 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent (one shared helper next to `build_tools_response()`) and Acceptance Criteria (no local `_annotate_tool`); four copies located in Step 2 | `scripts/mcp_servers/file/write_server.py` | 3, 4 | AC-2, AC-4 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent (module constants, redundant key removed); overwrite at `scripts/mcp_servers/server.py:530` | `scripts/mcp_servers/file/write_server.py` | 3, 4 | AC-2, AC-4 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent (one shared helper next to `build_tools_response()`) and Acceptance Criteria (no local `_annotate_tool`); four copies located in Step 2 | `scripts/mcp_servers/file/delete_server.py` | 3, 4 | AC-2, AC-4 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent (module constants, redundant key removed); overwrite at `scripts/mcp_servers/server.py:530` | `scripts/mcp_servers/file/delete_server.py` | 3, 4 | AC-2, AC-4 | `tests/mcp_servers/test_tools_endpoint_annotation.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent (one shared helper next to `build_tools_response()`) and Acceptance Criteria (no local `_annotate_tool`); four copies located in Step 2 | `scripts/mcp_servers/git/git_server.py` | 3, 4 | AC-2, AC-4 | `tests/mcp_servers/test_tools_endpoint_annotation.py`, `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent (module constants, redundant key removed); overwrite at `scripts/mcp_servers/server.py:530` | `scripts/mcp_servers/git/git_server.py` | 3, 4 | AC-2, AC-4 | `tests/mcp_servers/test_tools_endpoint_annotation.py`, `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (`.importlinter` holds) and AI Implementation Instruction (discovery tests unchanged) | N/A: verification only, no file row | — | AC-5 |  | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-092833 -->
