## Goal
- Add a contract test that fails when a server's `http_port` (code) and the port of its `[mcp_servers.<key>]` `url` in `config/agent.toml` disagree, and that reports a server without a section and a section without a server as separate findings (REQ-001, REQ-002, REQ-003, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new module `tests/mcp_servers/test_port_agreement.py` only.
- Not in scope: `config/agent.toml`, any server module, `scripts/`; host, scheme, or reachability checks; the LLM endpoint agreement test; the fixed-port table of `tests/mcp_servers/file/test_mcp_tools_validation.py`.

## Assumptions
- The server list comes from `mcp_launcher.discover_server_metadata()` (`ServerMeta.http_port`, `own_config_file`, `scripts/mcp_launcher.py:159`), the way `tests/mcp_servers/test_server_key_declaration.py` and `tests/mcp_servers/test_mcp_launcher.py` take it; no server module is imported. The shared inventory helper `tests/mcp_servers/_server_inventory.py` (mcpconv002, already merged) provides the same list with an omission guard, so this test calls its `discovered_servers()` and inherits the guard; no assertion differs.
- The section key is the config file stem: `own_config_file` with the suffix `_mcp_server.toml` removed. Checked on the current tree: all ten servers have a section under that key, no section lacks a server, and every `url` port equals the code port.
- The test reads only the repository `config/agent.toml` (`Path(__file__).resolve().parents[2] / "config" / "agent.toml"`), never `/opt/llm`, and writes no port number into any docs file.
- Plan UNK-01 (non-blocking): whether `check_test_taxonomy.py` accepts the `contract` marker here; the precedent `tests/mcp_servers/test_llm_endpoint_agreement.py` uses `pytestmark = pytest.mark.contract`, and the taxonomy check is run in this cycle.
- Overlap judgment: no other open Plan targets this file.

## Design decisions
- A test, not a tool: the closest precedent (`test_llm_endpoint_agreement.py`) lives in the same directory, and a tool would also need a `tools/TOOL_DESCRIPTIONS.md` row, a gate mapping, and tool tests.
- The comparison is one pure function over plain data (a mapping of key to code port, and the parsed `mcp_servers` table) that returns three finding lists, so the negative tests run the same function on synthetic data and never edit a shipped file.
- A section without a usable `url` (missing, not a string, or without a port) is a finding, not a skip, so a malformed section cannot hide a mismatch.
- A config file name without the `_mcp_server.toml` suffix is a finding that names the server, not a silent fallback.

## Alternatives considered
- Derive the section key by replacing characters in `server_key`: rejected, the stem rule is explicit and equals the key the mcpconv001 test asserts.
- Move the port into one configuration source: out of scope for this Plan.

## Implementation
### Target file
`tests/mcp_servers/test_port_agreement.py` (new)

### Procedure
1. Create the module with the docstring, the marker, and the helper functions below.
2. Add the shipped-pair test and the negative tests.
3. Run the module, the launcher tests, and the taxonomy check.

### Method
- Module docstring: purpose, the key rule, and `Source plan: plans/done/20261222-221500_mcpconv003_port-agreement-check.md`. Marker: `pytestmark = pytest.mark.contract`.
- Imports: `tomllib`, `urllib.parse.urlparse`, `pathlib.Path`, `pytest`, and `discovered_servers`, `config_key` from `tests.mcp_servers._server_inventory`.
- `section_key` (new): `section_key(own_config_file: str) -> str | None` returns the name with `_mcp_server.toml` removed, or `None` when the suffix is absent.
- `url_port` (new): `url_port(section: object) -> int | None` returns the port of `section["url"]` through `urlparse(...).port`, or `None` for a non-mapping section, a missing or non-string `url`, a malformed URL, or a URL without a port.
- `port_findings` (new): `port_findings(code_ports: dict[str, tuple[str, int]], sections: dict[str, object]) -> tuple[list[str], list[str], list[str]]`. `code_ports` (new) maps the section key to `(server module, http_port)`; the function returns the mismatch list (each text names the server, the code port, and the `agent.toml` port; a section without a usable port is listed here with the text `no usable url port`), the list of servers with no section, and the list of sections with no server.
- `assert_ports_agree` (new): `assert_ports_agree(code_ports, sections) -> None` calls `port_findings` (new) and fails with one message that lists every finding of the three lists under their own headings.
- `shipped_code_ports` (new): builds `code_ports` (new) from `discovered_servers()`; a server whose config file lacks the suffix is recorded under a key that cannot match any section so it shows as a finding naming the server.

### Details
- Sketch of the finding text: `f"{module}: http_port {code} in code but {toml} in config/agent.toml [mcp_servers.{key}]"`.
- The shipped test loads `config/agent.toml` with `tomllib` and passes `data["mcp_servers"]`.

### Companion test files
- N/A: the module is itself the test; its negative tests are in the same file.
  - `test_shipped_ports_agree`: the shipped pair passes (AC-1).
  - `test_mismatched_port_names_server_and_both_ports`: a synthetic `code_ports` (new) entry whose port differs from the synthetic section; the failure message contains the server module, the code port, and the toml port (AC-3).
  - `test_server_without_a_section_is_a_separate_finding` and `test_section_without_a_server_is_a_separate_finding`: each appears under its own heading and not under the other (AC-2).
  - `test_section_without_a_usable_url_is_a_finding`: a section with no `url`, and a section whose `url` has no port, are both reported (AC-2).
  - `test_config_name_without_the_suffix_names_the_server`: a server whose config file lacks the suffix is reported by module.
  - Negative tests build their TOML text in `tmp_path` or as inline dicts; no shipped file is edited.

## Compatibility considerations
- Test-only file; no public contract changes.

## Security considerations
- The test reads one repository config file and writes nothing outside `tmp_path`.

## Rollback considerations
- Revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_port_agreement.py` | Contract test on the shipped pair plus synthetic negatives | `uv run pytest tests/mcp_servers/test_port_agreement.py -q` | Passes; each negative case fails its check as designed |
| Launcher | Existing pins unchanged | `uv run pytest tests/mcp_servers/test_mcp_launcher.py -q` | Passes without edits |
| Taxonomy and static | marker, ruff, mypy | `uv run python tools/check_test_taxonomy.py`, `uv run ruff check tests/mcp_servers/test_port_agreement.py`, `uv run mypy tests/mcp_servers/test_port_agreement.py` | Clean |
| No production change | scope | `git diff --stat -- scripts config` | Empty |

## Completion criteria
- The test passes on the current tree for all ten servers (AC-1).
- It fails for a synthetic mismatch (naming server and both ports), a server without a section, a section without a server (reported separately), and a section without a usable `url` (AC-2, AC-3).
- It reads only the repository `config/agent.toml`, and `git diff --stat -- scripts config` is empty (AC-4).

## Out of Scope
- Moving the port into one configuration source; host, scheme, reachability; editing `config/agent.toml` or any server module; the `test_mcp_tools_validation.py` port table.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the helpers and the shipped-pair test described in Implementation > Procedure/Method/Details | Completed | 20261223-001909 | 20261223-001909 | test module implemented; ruff, format, mypy clean |
| 2 | Add the negative tests (Companion test files) | Completed | 20261223-001909 | 20261223-001909 | negative tests added: mismatch, no section, no server, unusable url, bad config name |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the taxonomy check | Completed | 20261223-001909 | 20261223-001909 | 21 tests pass with launcher tests; taxonomy clean; full suite 20398 passed, 3 failed (mdq, also fail at HEAD); scripts/config diff empty |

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
- **Requirement ID**: REQ-001 (http_port equals the `agent.toml` url port), REQ-002 (no section and no server are separate findings; an unusable url is a finding), REQ-003 (failure names the server and both ports; negative tests), REQ-004 (reads the repository config only; no port or server module changes)
- **Source issue**: issues/20261222-100230_mcpconv003_port-agreement-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221500_mcpconv003_port-agreement-check.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-000722
- **Related target files**: `tests/mcp_servers/test_port_agreement.py`
