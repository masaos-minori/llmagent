# Consolidate duplicated test bodies across the posture, registry, and policy suites

## Priority
Medium

## Summary
Consolidate tests whose bodies are duplicated across files: the MCP `*_health_posture` family, the shared runtime-tool-registry pair, `test_tool_policy_comprehensive.py`, the server auth/endpoint copies, and the startup quartet. Reduce maintenance cost without dropping any pinned contract.

## Background
Found by a 2026-12-25 whole-suite analysis (AST intersection of `test_*` function names and normalized body text over all 790 files under `tests/`). Findings (all Explicit in code, confidence High):

- Byte-identical test bodies across files: `tests/mcp_servers/file/test_file_read_health_posture.py` / `test_file_write_health_posture.py` / `test_file_delete_health_posture.py` (3 bodies shared by pairs of the three files); `tests/mcp_servers/github/test_github_server_auth.py` and `tests/mcp_servers/shell/test_shell_server_auth.py` (3 bodies); `tests/mcp_servers/github/test_github_server_endpoints.py` and `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` (1 body).
- 11 posture files exist (`find tests/mcp_servers -name "test_*_health_posture.py" | wc -l` = 11); file pairs among them share 7-11 test names (`test_fingerprint_is_64_lowercase_hex`, `test_gate_refuses_bind_and_logs_reason_codes`, ...).
- `tests/shared/test_runtime_tool_registry.py` and `tests/shared/test_tool_routing_validation.py` share 23 test names and target the same module `shared.runtime_tool_registry`; sampled bodies are verbatim except one carries an `INV-005` docstring citation.
- `tests/agent/test_tool_policy_comprehensive.py` (83 test defs) shares 22 test names with `tests/agent/test_tool_policy.py` (271 test defs).
- `test_build_agent_config_requires_agent_toml` exists in four files: `tests/agent/test_startup.py:326`, `tests/agent/test_startup_config_error.py:37`, `tests/agent/shared/test_startup_validation_pipeline.py:274`, `tests/shared/test_config_loader.py:468`.

## Problem
The same contract is pinned in up to 11 copies. A contract change forces edits in every copy; divergent copies can silently drop a pin, and the duplicated names inflate the apparent test surface.

## Reason for Change
Maintenance cost scales with the number of copies. The 2026-12-25 hygiene cycles (`taudit001`, `taudit002`) already normalized markers and weak asserts in the same files, so consolidation cost is lowest now.

## Implementation Intent
Keep the pins, merge the copies. For the posture family, move the identical security-block assertions into one shared contract-assertion helper (or a parametrized shared test driven per server) while keeping server-specific posture values pinned in the per-server file; the merge must preserve every current assertion. Merge the registry pair into one file, keeping the `INV-005` citation on the merged pins (contract marker rules in `check_test_taxonomy.py`). Drop from `test_tool_policy_comprehensive.py` the tests whose bodies duplicate `test_tool_policy.py`. Fold the startup quartet's duplicate into the file that owns config-build behavior.

## Target Files or Areas
- the 11 `tests/mcp_servers/**/test_*_health_posture.py` files
- `tests/mcp_servers/github/test_github_server_auth.py`, `tests/mcp_servers/shell/test_shell_server_auth.py`
- `tests/mcp_servers/github/test_github_server_endpoints.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
- `tests/shared/test_runtime_tool_registry.py`, `tests/shared/test_tool_routing_validation.py`
- `tests/agent/test_tool_policy.py`, `tests/agent/test_tool_policy_comprehensive.py`
- `tests/agent/test_startup.py`, `tests/agent/test_startup_config_error.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/shared/test_config_loader.py`

## Required Changes
- Extract the shared posture assertions into one helper (or parametrized shared test) and re-point the posture files to it, keeping per-server-specific pins.
- Merge `test_tool_routing_validation.py`'s overlapping registry tests into `test_runtime_tool_registry.py` (or the reverse), preserving the `INV-005` citation.
- Remove `test_tool_policy_comprehensive.py`'s 22 duplicated-name tests after confirming each has a live counterpart in `test_tool_policy.py`.
- Collapse the four copies of `test_build_agent_config_requires_agent_toml` to one owner file.

## Constraints
- Do not change any file under `scripts/`.
- `check_test_taxonomy.py` must stay clean after the merge: contract pins keep their citations and markers.
- Merging must not delete the only pin of a server-specific value (per-server fingerprints and reason codes differ).

## Acceptance Criteria
- No byte-identical cross-file test bodies remain in the file groups listed in Background (re-run of the AST body scan reports 0 for them).
- The registry pair shares at most the non-overlapping remainder of test names, and the `INV-005` pin still exists.
- `test_tool_policy_comprehensive.py` and `test_tool_policy.py` share no test name whose bodies assert the same behavior.
- Targeted pytest runs for `tests/mcp_servers`, `tests/shared`, and `tests/agent` pass, and the validation gates are green.

## Testing Expectations
Targeted pytest per touched area after each file group, then the affected suites; `uv run python tools/check_test_taxonomy.py`; the standard validation gates at commit (diff-cover applies because test files change).

## Documentation Impact
N/A: test-local consolidation; no `docs/` content changes are expected.

## Out of Scope
Changing production code; changing which contracts are pinned; the no-assert remediation and mock-only review candidates from the same analysis (tracked separately); `tools/` coverage (see `20261225-194709_toolcov002_coverage-measure-tools.md`).

## Dependencies
N/A: none. The 2026-12-25 sibling check (`tools/view_workitem.py list --dir all --since 20261125 --grep ...`) found no open issue or in-flight plan touching these test files.

## Unresolved Questions
Whether the per-server posture files are an intentional pinning convention (owner decision: shared helper versus full parametrized consolidation). Whether `test_tool_policy_comprehensive.py` should remain as the home for future policy tests after deduplication.

## AI Implementation Instruction
Work one file group at a time and run the targeted suite after each group. Preserve every assertion when merging; if a copy turns out to pin a server-specific value the shared shape cannot express, keep that pin in the per-server file and report it instead of forcing the merge. Do not touch production code.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan; found during the 2026-12-25 test-suite analysis
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-194707
- **Related target files**: `tests/mcp_servers`, `tests/shared/test_runtime_tool_registry.py`, `tests/shared/test_tool_routing_validation.py`, `tests/agent/test_tool_policy.py`, `tests/agent/test_tool_policy_comprehensive.py`, `tests/agent/test_startup.py`, `tests/agent/test_startup_config_error.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/shared/test_config_loader.py`
