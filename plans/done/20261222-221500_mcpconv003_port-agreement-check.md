## Goal
- Add a check that, for every MCP server, the integer `http_port` declared in its class equals the port of the `url` in the matching `[mcp_servers.<key>]` section of `config/agent.toml`, with an explicit key mapping and a failure message that names the server and both ports.

## Priority
Medium

## Scope
- **In-Scope**: one new test module in `tests/mcp_servers/` that compares the two port sources through `mcp_launcher.discover_server_metadata()` and the repository `config/agent.toml`, with negative tests for a mismatched port, a server without a section, and a section without a server; one checklist line in `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` that names the check as the verification of the port step, without stating any port number.
- **Out-of-Scope**: moving the port into one configuration source; checking host, scheme, or reachability; the LLM endpoint agreement (`tests/mcp_servers/test_llm_endpoint_agreement.py`); editing `config/agent.toml`, any server module, `registry/manifests/mcp_endpoints.yaml`, or `tools/generate_reference_table.py`; the fixed-port table of `tests/mcp_servers/file/test_mcp_tools_validation.py` (see Design).
- **Dependencies**: N/A: none. The inventory helper of the mcpconv002 Plan may supply the server list if it lands first, and the mcpconv001 and mcpconv006 Plans add one line each to the same checklist file; none of that is an ordering requirement.

## Background
Verified at current source (Step 2).
- Every server class sets `http_port` as an integer literal (`scripts/mcp_servers/shell/shell_server.py:439`, `mdq/mdq_server.py:571`, `web_search/web_search_server.py:440`, `cicd/cicd_server.py:482`, `rag_pipeline/rag_pipeline_server.py:354`, `git/git_server.py:601`, `github/github_server.py:366`, `file/read_server.py:198`, `file/delete_server.py:307`, `file/write_server.py:306`), and `config/agent.toml` carries `url = "http://127.0.0.1:<port>"` in each `[mcp_servers.<key>]` section (`:310-396`) (checked in Step 2).
- Operationally observed on 2026-12-22 by running `discover_server_metadata()` against `tomllib.load(config/agent.toml)`: the ten code ports and the ten URL ports are equal (cicd 8012, file_delete 8008, file_read 8005, file_write 8007, git 8014, github 8006, mdq 8013, rag_pipeline 8010, shell 8009, web_search 8004), no server lacks a section, and no section lacks a server (checked in Step 2).
- Issue Unknown resolved: no existing check compares the two. Searched `tests/` and `tools/` for `http_port` (only synthetic ports in `test_config_isolation_fail_closed.py:37,107`, `test_config_permission_cross_server.py:69`, `test_startup.py:352`, `test_production_security_regression.py:127`, and the shell pin at `test_mcp_launcher.py:37`), `registry/manifests/mcp_endpoints.yaml` (generated), and `tools/generate_mcp_inventory.py` (reads the configuration only). `tools/generate_reference_table.py::_load_server_ports` (`:155-172`) reads ports from `agent.toml` alone, so the generated port table never sees the code value (checked in Step 2).
- A third copy of three ports exists and is not covered by this Issue: `tests/mcp_servers/file/test_mcp_tools_validation.py::_MCP_SERVERS` (`:34`, shell 8009, cicd 8012, mdq 8013), whose comment says each port "must match" the server's `http_port` (checked in Step 2).
- Key mapping facts: the launcher key is hyphenated (`file-read`, `rag-pipeline`, `web-search`) while the `agent.toml` section key is underscored (`file_read`, `rag_pipeline`, `web_search`); `ServerMeta` has no `server_key` because four keys are module constants (`scripts/mcp_launcher.py:34-41`, `:44-56`). For all ten servers the `agent.toml` section key equals `own_config_file` without the suffix `_mcp_server.toml`; the checks of the mcpconv001 Plan enforce that equality. `tools/generate_reference_table.py:175-190` derives a third mapping (config key to code directory) by its own rule (checked in Step 2).
- `rules/env.md:29` already states that the port has two sources of truth, the server class `http_port` and the `agent.toml` URL; this Plan adds the check, not a new rule (checked in Step 2).
- A test of this kind has a precedent in the same directory: `tests/mcp_servers/test_llm_endpoint_agreement.py` (marker `pytest.mark.contract`, a shared assertion helper whose message names both files and both values, drift proved from fixture copies) (checked in Step 2).
- Path A: 2 target rows.

## Problem
The port exists in two places. A mismatch makes a server unreachable for the Agent and shows up at runtime as a dispatch error, not as a test or startup failure.

## Reason for Change
Each new server adds a second copy of the number, and the new-server checklist does not name this step. It is operational risk without evidence of a current mismatch, so it is not time-sensitive.

## Implementation Intent
- Decision: implement as a test, not a tool. The same directory holds the closest precedent (`test_llm_endpoint_agreement.py`); a tool would also need a `tools/TOOL_DESCRIPTIONS.md` row, a validation-gate mapping, and tool tests, which is three more files for a check that runs in the normal test suite. The trade-off, that the Agent cannot run it without pytest, is accepted.
- The test reads the committed `config/agent.toml` (never `/opt/llm`) and takes the server list from `discover_server_metadata()`.
- The key mapping is an explicit, documented function: `section key = own_config_file with the suffix _mcp_server.toml removed`. A config file name without that suffix is a finding that names the server, not a silent fallback.
- A shared assertion helper builds findings as three separate lists: port mismatches (server, code port, `agent.toml` port), servers with no section, and sections with no server. One failure message lists every finding.
- Negative tests run the same helper on synthetic inputs (a dict of discovered servers and a TOML text in `tmp_path`), never by editing shipped files.
- Add one checklist line after the `[mcp_servers.<key>]` line: set `http_port` equal to the port of the `url`, verified by the port agreement test.

## Requirements
- `REQ-001`: For every discovered server, the `http_port` equals the port of its `[mcp_servers.<key>]` `url`, with the section key derived by the explicit config-file-stem rule.
- `REQ-002`: A server with no section, and a section with no server, are reported as separate findings; a section without a usable `url` is a finding, not a skip.
- `REQ-003`: A failure names the server and both ports; negative tests cover a mismatched port, a server without a section, and a section without a server.
- `REQ-004`: The check reads the repository `config/agent.toml`, does not require `/opt/llm`, writes no port number into any `docs/*.md`, and changes no port value or server module.
- `REQ-005`: The new-server checklist names the check as the verification of the port step.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/test_port_agreement.py` | Create: new contract test with the explicit key mapping, the three finding lists, and three negative tests | New file: no test compares `http_port` with the `agent.toml` URL port | REQ-001; REQ-002; REQ-003; REQ-004; AC-1; AC-2; AC-3; AC-4 | New file; discovery at `scripts/mcp_launcher.py:159` (`ServerMeta.http_port`, `own_config_file` at `:34-41`); `[mcp_servers.*]` sections at `config/agent.toml:310-396`; precedent `tests/mcp_servers/test_llm_endpoint_agreement.py:1-60` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify: add one checklist line for the port step that names the check, with no port number | The checklist has no port step | REQ-005; AC-5 | Checklist lines at `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md:16-23`; port wording rule at `skills/mcp-server-add/SKILL.md:36-38` (checked in Step 2) | N/A: documentation-only row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_launcher.py` | `discover_server_metadata()` and `ServerMeta` are the code-side source | REQ-001 |
| `config/agent.toml` | The configuration-side source (`[mcp_servers.<key>]` `url`); read only | REQ-001; REQ-004 |
| `tests/mcp_servers/test_llm_endpoint_agreement.py` | Style, marker, and fixture-copy precedent for a configuration agreement test | REQ-003 |
| `tests/mcp_servers/test_mcp_launcher.py` | Pins the launcher keys and the shell port; must stay green | REQ-001 |
| `tools/generate_reference_table.py` | Shows the port table reads `agent.toml` only, so it cannot catch this drift | REQ-001 |
| `tests/mcp_servers/file/test_mcp_tools_validation.py` | Third copy of three ports; recorded in Design, not changed | REQ-001 |
| `skills/mcp-server-add/SKILL.md` | States the port derivation and the rule that docs carry no port number | REQ-005 |

## Acceptance Criteria
- AC-1 (REQ-001): the test passes on the current tree for all ten servers.
- AC-2 (REQ-002): it fails for a synthetic server with no section and for a synthetic section with no server, reporting them as separate findings, and for a section without a `url`.
- AC-3 (REQ-003): it fails for a synthetic mismatched port, and the message names the server, the code port, and the `agent.toml` port.
- AC-4 (REQ-004): the test reads only `config/agent.toml` from the repository, and `git diff --stat -- scripts config` is empty.
- AC-5 (REQ-005): the checklist names the check once, in the port step, and no port number appears in any `docs/*.md` change.

## Tests
- REQ-001, REQ-002, REQ-003: `tests/mcp_servers/test_port_agreement.py` (shipped pair plus three negative cases and the unusable-`url` case, on synthetic data).
- REQ-004: `git diff --stat -- scripts config`; `uv run python tools/check_docs_content_policy.py --strict` through the validation gates for the docs row.
- Marker: `pytestmark = pytest.mark.contract`, as in the precedent; `uv run python tools/check_test_taxonomy.py` confirms it.
- diff-cover: baseline `N/A: no scripts/ Python target`.

## Documentation Impact
Yes, small (REQ-005): the new-server checklist, located through the MCP row of `docs/00_index.md` "Document References by Task". State that the class `http_port` must equal the `agent.toml` URL port and that the port agreement test verifies it. Do not state any port number (`skills/DESIGN.md` Docs content policy). `rules/env.md` is not changed.

## Assumptions
- The test uses `discover_server_metadata()` directly; if the mcpconv002 helper lands first, the implementer may switch to it, which adds its omission guard but changes no assertion.
- A server whose literals the discovery cannot read is skipped by the discovery (`scripts/mcp_launcher.py:183-193`). The new test does not guard that; the omission guard of the mcpconv002 Plan covers it. Recorded here so the gap is visible.
- Overlap judgment (Step 8b): the `server_key` declaration Plan (mcpconv001) and this Plan both add one line to the new-server checklist: that Plan after the `own_config_file` line, this Plan after the `[mcp_servers.<key>]` line. The lines are separate and the designs do not contradict each other, so the overlap is compatible and needs no ordering.
- The section key rule (config file stem) is explicit in the test and, for the ten servers, equals the key the mcpconv001 test asserts.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `check_test_taxonomy.py` accepts the `contract` marker on this module without a baseline row | The taxonomy rules for a new contract module were not run | Run `uv run python tools/check_test_taxonomy.py` in the implementation cycle and follow its output | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/test_port_agreement.py` | Create | Low: new test only; reads two shipped sources | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify | Low: one checklist line | N/A | N/A | not applicable (rsynced) |

## Design
- Path A direct verification (2 rows): one new test module and one documentation line; no `scripts/`, `config/`, or interface change.
- Import edges: the test imports `mcp_launcher` as `tests/mcp_servers/test_mcp_launcher.py` does, and `tomllib`; no server module is imported.
- Consumer scan: no symbol is added to or removed from production code; nothing to scan.
- Predictable fallout check: no module-size gate applies to a test file; no `tools/*.py` is added, so no `TOOL_DESCRIPTIONS.md` row; no `skills/` or `rules/` text is added; no test pins a count of tests in `tests/mcp_servers`; `docs/22_mcp/mcp_06_12` is not a generated-reference domain. Not affected.
- The `test_mcp_tools_validation.py` port table (shell, cicd, mdq) stays unchanged: it is a deliberate subset for subprocess runs. Because the new check proves code and `agent.toml` agree, that table can be checked against either; recorded as a possible follow-up, not a row here.
- Post-freeze overlap judgment (Step 8b): `finalize_plan.py --stage post-freeze` reported one overlap on the checklist file, judged compatible (see Assumptions).

## Implementation steps
1. **Phase 1: Add the check**
   - [ ] Implement the explicit key mapping, the three finding lists, the shipped-pair test, and the negative tests (REQ-001; REQ-002; REQ-003; REQ-004; `tests/mcp_servers/test_port_agreement.py`).
2. **Phase 2: Document the check**
   - [ ] Add the port-step checklist line that names the check (REQ-005; `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`).
3. **Phase 3: Verification**
   - [ ] Run the new test, `tests/mcp_servers/test_mcp_launcher.py`, the taxonomy check, and the fast gates (REQ-001; REQ-004; `tests/mcp_servers/test_port_agreement.py`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`). No deploy step: no `scripts/` or `config/` file changes.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_port_agreement.py` | Contract test on the shipped pair, unit tests on synthetic inputs | `uv run pytest tests/mcp_servers/test_port_agreement.py -q` | Passes on the tree; each synthetic case fails the helper with the named finding |
| `tests/mcp_servers/test_mcp_launcher.py` | Existing pins, unchanged | `uv run pytest tests/mcp_servers/test_mcp_launcher.py -q` | Green without edit |
| Test taxonomy | Static check | `uv run python tools/check_test_taxonomy.py` | No finding for the new module |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Documentation gates | `uv run python tools/run_validation_gates.py` | Docs structure and content-policy gates pass; no port number appears |

## Risks
- **Risk**: the discovery silently skips a server, so it escapes the comparison → **Mitigation**: recorded in Assumptions; the mcpconv002 omission guard closes it, and the shipped-pair test asserts ten servers so a drop is visible.
- **Risk**: a future server whose config file name does not end in `_mcp_server.toml` breaks the key rule → **Mitigation**: the rule reports it as a finding that names the server, and the mcpconv001 test enforces the name.
- **Risk**: a section that uses another transport has no `url` and is flagged → **Mitigation**: the finding states the section and that it has no `url`; the owner then decides whether such a section is exempt, which is a visible, reviewed change.
- **Risk**: the check is a test, so an operator without pytest cannot run it → **Mitigation**: accepted in Implementation Intent; the test runs in the normal suite and CI.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the port agreement test with its negative cases | Completed | — | 20261223-001910 |  |
| 2 | Add the port-step checklist line | Completed | — | 20261223-001910 |  |
| 3 | Run the test, the launcher pins, the taxonomy check, and the gates | Completed | — | 20261223-001910 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-000722_1_tests_mcp_servers_test_port_agreement.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-000722_2_docs_22_mcp_mcp_06_12_new-mcp-server-addition-checklist.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-100230_mcpconv003_port-agreement-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-221500
- **Evidence revision**: 067f039f3b83a91d6845ebb0598a493863cdf546
- **Related target files**: `tests/mcp_servers/test_port_agreement.py`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (comparison with an explicit key mapping); code ports and `agent.toml` sections compared on 2026-12-22 (Background) | `tests/mcp_servers/test_port_agreement.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/test_port_agreement.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent (findings reported separately); discovery skips at `scripts/mcp_launcher.py:183-193` | `tests/mcp_servers/test_port_agreement.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/test_port_agreement.py` | Explicit in issue |
| REQ-003 | Required Changes (negative tests) and Acceptance Criteria (message names the server and both ports) | `tests/mcp_servers/test_port_agreement.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/test_port_agreement.py` | Explicit in issue |
| REQ-004 | Constraints (repository file, no `/opt/llm`, no port in docs, no port change) | `tests/mcp_servers/test_port_agreement.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/test_port_agreement.py` | Explicit in issue |
| REQ-005 | Documentation Impact (checklist as the verification of the port step) | `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | 2, 3 | AC-5 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-000722 -->
