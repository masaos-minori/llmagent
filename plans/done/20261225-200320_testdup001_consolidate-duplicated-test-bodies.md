## Goal
- Consolidate the duplicated test bodies found across the MCP posture/auth/endpoint files, the shared registry pair, the agent tool-policy pair, and the startup quartet into shared helpers or single canonical copies, without dropping any pinned contract.

## Priority
Medium

## Scope
- **In-Scope**: shared posture-contract helper plus the 11 posture driver files; shared auth-contract helper plus the github/shell auth pair; removal of the byte-identical endpoint copy; merge of the `shared.runtime_tool_registry` test pair; behavioral dedup of `test_tool_policy_comprehensive.py` against `test_tool_policy.py`; conditional dedup of the startup quartet; status-row update of the test-suite audit report.
- **Out-of-Scope**: any change under `scripts/`; the `test_*_security_validation.py` suites (same audit finding, separate surface); which contracts are pinned; the no-assert remediation and mock-only review candidates from the same analysis; `tools/` coverage (owned by the toolcov002 Issue).
- **Dependencies**: N/A: none. The audit report's gating note (the posture surface owned by `mcpsrv001`-`mcpsrv007`, do not start before they close) is satisfied: all seven plans are archived in `plans/done/` as of 2026-12-24 (checked in Step 3). No active Plan overlaps these files (checked in Step 3).

## Background
Found by a 2026-12-25 whole-suite analysis and re-verified claim by claim in this cycle's Step 2 (AST name/body comparison per file; corrected numbers below supersede the Issue's Background):

- Byte-identical bodies: the posture trio `tests/mcp_servers/file/test_file_read_health_posture.py` / `test_file_write_health_posture.py` / `test_file_delete_health_posture.py` share 2 bodies (`test_empty_allowed_dirs_makes_the_posture_unvalidated`, `test_health_returns_503_when_the_posture_is_not_validated`; the Issue's "3 bodies shared by pairs" overcounted pair counts — corrected); `tests/mcp_servers/github/test_github_server_auth.py` and `tests/mcp_servers/shell/test_shell_server_auth.py` share 3 bodies (`test_non_empty_token_imports`, `test_requests_require_the_token`, `test_unset_variable_fails_fast`); `tests/mcp_servers/github/test_github_server_endpoints.py` and `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` share 1 body (`test_unknown_tool_returns_error_result`) (checked in Step 2).
- 11 posture files exist (`find tests/mcp_servers -name "test_*_health_posture.py"` lists them; confirmed). Pairwise name overlap among them ranges 2-11, not the Issue's 7-11 (corrected; `docs/test_suite_audit_report.md` finding F-006 records the same cluster).
- `tests/shared/test_runtime_tool_registry.py` (62 test defs) and `tests/shared/test_tool_routing_validation.py` (25 test defs, 2 tests unique to it) share 23 test names; 21 of the 23 shared bodies are AST-identical, 2 differ; both target `shared.runtime_tool_registry`; the `INV-005` citation appears only in `test_tool_routing_validation.py` (checked in Step 2).
- `tests/agent/test_tool_policy_comprehensive.py` (83 test defs) shares 22 test names with `tests/agent/test_tool_policy.py` (271 test defs); 0 of the 22 bodies are AST-identical — the duplication is behavioral, not textual (checked in Step 2). The ADR-cited `TestClassifyOperationType` exists in both files with different method sets, so dropping shared names does not touch the ADR-cited tests (checked in Step 2).
- `test_build_agent_config_requires_agent_toml` exists at the cited lines in four files (`tests/agent/test_startup.py:326`, `tests/agent/test_startup_config_error.py:37`, `tests/agent/shared/test_startup_validation_pipeline.py:274`, `tests/shared/test_config_loader.py:468`; confirmed), but the four bodies all differ — these are same-name tests written per module context, not literal copies; consolidation is conditional on behavioral subsumption (checked in Step 2).

## Problem
The same contract is pinned in up to 11 files. A contract change forces edits in every copy; divergent copies can silently drop a pin, and duplicated names inflate the apparent test surface (audit finding F-006: 383 test-def names recur suite-wide, this cluster largest).

## Reason for Change
Maintenance cost scales with the number of copies. Correction to the Issue: `taudit001`/`taudit002` did not touch the files of this Issue (`git log --since 2026-12-24` on representative targets returns nothing), so the "already normalized in the same files" claim is refuted; the rationale stands on copy count and on the audit report's own follow-up action T-007 (checked in Step 2).

## Implementation Intent
Keep every pin, merge the copies. Add shared contract-helper modules under `tests/mcp_servers/` (the established `_*.py` test-helper convention, precedent `tests/mcp_servers/_auth_headers.py` imported by 59 files) and reduce the per-server files to thin drivers that keep server-specific constants and pins; merge the registry pair into one file; drop behaviorally subsumed duplicates from `test_tool_policy_comprehensive.py` and the startup trio after per-copy behavior comparison. No production file changes.

## Requirements
- `REQ-001`: The 11 MCP posture files share their contract assertions through one helper `tests/mcp_servers/_health_posture_contract.py`; each driver keeps its server-specific constants, values, and doc-cited test names.
- `REQ-002`: The github/shell server-auth pair shares its 3 identical bodies through one helper `tests/mcp_servers/_server_auth_contract.py` parameterized by module/env-var/token; each file keeps its non-shared tests.
- `REQ-003`: The byte-identical `test_unknown_tool_returns_error_result` exists in exactly one endpoints file; the copy is removed from `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`.
- `REQ-004`: The registry pair's 23 shared-name tests live in `tests/shared/test_runtime_tool_registry.py`; the `INV-005` citation survives on the merged pins; the 2 bodies that differ keep all assertions from both variants.
- `REQ-005`: From `tests/agent/test_tool_policy_comprehensive.py`, the shared-name tests whose assertions are subsumed by their `test_tool_policy.py` counterparts are removed; ADR-cited classes are never touched; behaviorally distinct copies are kept with a recorded reason.
- `REQ-006`: `test_build_agent_config_requires_agent_toml` consolidation: the owner file is `tests/agent/test_startup_config_error.py`; a copy in `tests/agent/test_startup.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, or `tests/shared/test_config_loader.py` is removed only if subsumed by the owner's pin, otherwise kept with a recorded reason.
- `REQ-007`: The test-suite audit report's F-006/T-007 rows reflect this consolidation (and correct the stale "mcpsrv001-mcpsrv007 open" note).
- `REQ-008`: Every merge preserves all current assertions; `tools/check_test_taxonomy.py` stays clean; the targeted suites and validation gates stay green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status | Implementation steps |
|---|---|---|---|---|---|---|----------------------|
| `tests/mcp_servers/_health_posture_contract.py` | Create shared posture contract-assertion helper | New module holding the assertions shared across the posture drivers | `REQ-001` / `AC-1` | Precedent helper convention `tests/mcp_servers/_auth_headers.py` imported via `from tests.mcp_servers._auth_headers import` (checked in Step 3) | `tests/mcp_servers/file/test_file_read_health_posture.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`, `tests/mcp_servers/file/test_file_write_health_posture.py` | Verified| 1 |
| `tests/mcp_servers/file/test_file_read_health_posture.py` | Modify to delegate shared assertions to the helper | Shares 2 identical bodies with the write/delete trio | `REQ-001` / `AC-1` | `test_empty_allowed_dirs_makes_the_posture_unvalidated`, `test_health_returns_503_when_the_posture_is_not_validated` identical in the trio (checked in Step 2) | `itself` | Verified| 2 |
| `tests/mcp_servers/file/test_file_write_health_posture.py` | Modify to delegate shared assertions to the helper | Shares the same 2 bodies; keeps the doc-cited file-write pins | `REQ-001` / `AC-1` | Same trio-identical bodies; cited as proof in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (checked in Step 3) | `tests/mcp_servers/_health_posture_contract.py` | Verified| 2 |
| `tests/mcp_servers/file/test_file_delete_health_posture.py` | Modify to delegate shared assertions to the helper | Shares the same 2 bodies | `REQ-001` / `AC-1` | Same trio-identical bodies (checked in Step 2) | `itself` | Verified| 2 |
| `tests/mcp_servers/file/test_file_health_posture.py` | Modify to delegate shared assertions to the helper | Fourth posture file of the file server; participates in the shared-name cluster | `REQ-001` / `AC-1` | In the `find tests/mcp_servers -name "test_*_health_posture.py"` 11-file list (checked in Step 3) | `itself` | Verified| 2 |
| `tests/mcp_servers/git/test_git_health_posture.py` | Modify to delegate shared assertions to the helper | Shares 8-9 test names with github/shell posture files | `REQ-001` / `AC-1` | Pair overlap measured 8-9 names (checked in Step 2) | `itself` | Verified| 2 |
| `tests/mcp_servers/github/test_github_health_posture.py` | Modify to delegate shared assertions to the helper | Shares 8 test names with git/shell posture files | `REQ-001` / `AC-1` | Pair overlap measured 8 names (checked in Step 2) | `itself` | Verified| 2 |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Modify to delegate shared assertions to the helper | Shares up to 9 test names; doc-cited posture evidence file | `REQ-001` / `AC-1` | Cited in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`; overlaps measured (checked in Step 2) | `itself` | Verified| 2 |
| `tests/mcp_servers/web_search/test_web_search_health_posture.py` | Modify to delegate shared assertions to the helper | Posture driver in the shared-name cluster | `REQ-001` / `AC-1` | In the 11-file posture list (checked in Step 3) | `itself` | Verified| 2 |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Modify to delegate shared assertions to the helper | Posture driver in the shared-name cluster | `REQ-001` / `AC-1` | In the 11-file posture list (checked in Step 3) | `itself` | Verified| 2 |
| `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Modify to delegate shared assertions to the helper | Posture driver in the shared-name cluster | `REQ-001` / `AC-1` | In the 11-file posture list (checked in Step 3) | `itself` | Verified| 2 |
| `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Modify to delegate shared assertions to the helper; keep mdq-specific parser pins | Doc-cited mdq posture evidence; shares only the low-overlap names | `REQ-001` / `AC-1` | Cited in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` and `docs/22_mcp/mcp_04_04_mdq.md`; min pair overlap 2 (checked in Step 2) | `itself` | Verified| 2 |
| `tests/mcp_servers/_server_auth_contract.py` | Create shared server-auth contract helper | Holds the 3 auth bodies parameterized by module/env-var/token | `REQ-002` / `AC-1` | Both auth files drive identical bodies from module-level `_MODULE`/`_ENV_VAR` constants (checked in Step 2) | `tests/mcp_servers/github/test_github_server_auth.py`, `tests/mcp_servers/shell/test_shell_server_auth.py`, `itself` | Verified| 3 |
| `tests/mcp_servers/github/test_github_server_auth.py` | Modify to delegate the 3 shared auth bodies to the helper | 3 bodies byte-identical with the shell auth file | `REQ-002` / `AC-1` | `test_non_empty_token_imports`, `test_requests_require_the_token`, `test_unset_variable_fails_fast` (checked in Step 2) | `tests/mcp_servers/_server_auth_contract.py` | Verified| 3 |
| `tests/mcp_servers/shell/test_shell_server_auth.py` | Modify to delegate the 3 shared auth bodies to the helper | Same 3 shared bodies | `REQ-002` / `AC-1` | Same bodies; `_MODULE = "mcp_servers.shell.shell_server"`, `_ENV_VAR = "MCP_SHELL_AUTH_TOKEN"` template shape (checked in Step 2) | `itself` | Verified| 3 |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Remove the duplicated `test_unknown_tool_returns_error_result` copy | Server-agnostic body duplicated from the github endpoints file | `REQ-003` / `AC-1` | AST-identical body vs `tests/mcp_servers/github/test_github_server_endpoints.py` (checked in Step 2) | `itself` | Verified| 4 |
| `tests/shared/test_runtime_tool_registry.py` | Modify to absorb the 23 shared-name registry tests | Canonical home for `shared.runtime_tool_registry` pins | `REQ-004` / `AC-2` | 62 defs; 23 shared names with routing file, 21 AST-identical bodies (checked in Step 2) | `itself` | Verified| 5 |
| `tests/shared/test_tool_routing_validation.py` | Remove its 23 shared-name tests; keep its 2 unique tests | Duplicate home of the same module's pins | `REQ-004` / `AC-2` | 25 defs, 2 unique; `INV-005` citation present only here (checked in Step 2) | `itself` | Verified| 5 |
| `tests/agent/test_tool_policy_comprehensive.py` | Remove the 22 shared-name tests whose assertions are subsumed by `test_tool_policy.py` | Behavioral duplicate set (0 textual copies) | `REQ-005` / `AC-3` | 22 shared names, 0 identical bodies; ADR-cited `TestClassifyOperationType` methods differ across files (checked in Step 2) | `itself` | Verified| 6 |
| `tests/agent/test_startup.py` | Remove `test_build_agent_config_requires_agent_toml` if subsumed by the owner file | Same-name copy with a distinct body | `REQ-006` / `AC-4` | Defined at `:326`; body hash differs from the owner file (checked in Step 2) | `itself` | Verified| 7 |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Remove `test_build_agent_config_requires_agent_toml` if subsumed by the owner file | Same-name copy with a distinct body | `REQ-006` / `AC-4` | Defined at `:274`; body hash differs (checked in Step 2) | `itself` | Verified| 7 |
| `tests/shared/test_config_loader.py` | Remove `test_build_agent_config_requires_agent_toml` if subsumed by the owner file | Same-name copy with a distinct body | `REQ-006` / `AC-4` | Defined at `:468`; body hash differs (checked in Step 2) | `itself` | Verified| 7 |
| `docs/test_suite_audit_report.md` | Update the F-006 and T-007 status rows | Report rows go stale once the posture cluster is consolidated; the "mcpsrv001-mcpsrv007 open" note is already stale | `REQ-007` / `AC-6` | F-006 line and T-007 line exist; `mcpsrv001`-`mcpsrv007` present in `plans/done/` (checked in Step 3) | `itself` | Verified| 8 |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_tool_policy.py` | Counterpart whose assertions must subsume any removed comprehensive test | `tests/agent/test_tool_policy_comprehensive.py`, `REQ-005` |
| `tests/agent/test_startup_config_error.py` | Owner of the `build_agent_config` missing-agent.toml pin | `REQ-006` |
| `tests/mcp_servers/github/test_github_server_endpoints.py` | Canonical home of the unknown-tool pin | `REQ-003` |
| `tests/mcp_servers/_auth_headers.py` | Helper import-convention precedent | `tests/mcp_servers/_health_posture_contract.py`, `REQ-001` |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | ADR test-matrix rows cite `test_tool_policy_comprehensive.py`; must stay valid | `REQ-005` |
| `docs/10_adr/adr_01_index.md` | Evidence confirmation table cites `TestClassifyOperationType` | `REQ-005` |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Cites `tests/mcp_servers/file/test_file_write_health_posture.py` as proof | `REQ-001` |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Cites `test_mdq_health_posture.py` and `test_shell_health_posture.py` as proof | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-003`): `tests/mcp_servers/_health_posture_contract.py` and `tests/mcp_servers/_server_auth_contract.py` exist; each shared body enumerated in Background exists exactly once (in the helper or its single canonical file); the 11 posture drivers and the 2 auth files keep their non-shared tests and server-specific constants; `uv run pytest tests/mcp_servers -q` shows no new failure against the plan-time baseline.
- `AC-2` (`REQ-004`): `tests/shared/test_tool_routing_validation.py` contains exactly its 2 unique tests (`test_apply_policy_keeps_declared_tier_and_sets_visibility`, `test_apply_policy_never_overrides_declared_tier`); `tests/shared/test_runtime_tool_registry.py` contains the 23 merged pins (the 2 divergent bodies merged into the union of assertions); an `INV-005` citation appears in the merged file; both files pass.
- `AC-3` (`REQ-005`): the shared-name count between `tests/agent/test_tool_policy.py` and `tests/agent/test_tool_policy_comprehensive.py` drops to only names with a recorded keep-reason comment; every removed name has its assertions recorded as subsumed in the commit message; `TestClassifyOperationType` methods in both files are unchanged; `uv run pytest tests/tools/test_check_adr_invariant_matrix.py -q` passes.
- `AC-4` (`REQ-006`): `test_build_agent_config_requires_agent_toml` remains in `tests/agent/test_startup_config_error.py` unchanged; each of the three other copies is removed or annotated with a keep-reason comment; the four-file occurrence drops accordingly.
- `AC-5` (`REQ-008`): the targeted suites pass with no new failure against `tools/known_test_failures_baseline.txt`; `uv run python tools/check_test_taxonomy.py` prints `test taxonomy: no findings`; the pytest collected-test delta equals the recorded removals (no helper file is collected).
- `AC-6` (`REQ-007`): the F-006 and T-007 rows of the test-suite audit report record this consolidation and correct the stale `mcpsrv001`-`mcpsrv007` open note.

## Tests
- The consolidation targets test code; the drivers themselves are the tests. Each new helper branch (per-server parameterization in `tests/mcp_servers/_health_posture_contract.py`; per-module/env-var/token parameterization in `tests/mcp_servers/_server_auth_contract.py`) is exercised by the existing server-specific driver tests (`REQ-001`, `REQ-002`).
- Helper files use the `_` prefix convention so pytest does not collect them; `AC-5` verifies the collected-test delta equals the recorded test removals (`REQ-008`).
- Removals under `REQ-005` and `REQ-006` add no new tests; subsumption is verified by per-test assertion comparison before removal, and the surviving counterpart tests must keep passing.

## Documentation Impact
Required: the test-suite audit report (`docs/test_suite_audit_report.md`; absent from `docs/00_index.md`'s and `routing.md`'s task tables — it is a dated report artifact) gets its F-006 finding row and T-007 action row updated, and its stale "open `mcpsrv001`-`mcpsrv007` Plans" gating note corrected (`REQ-007`). The proof citations in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` stay valid because every cited file is kept; no update needed there.

## Assumptions
- `tests/` is importable as a package from test files (precedent: `from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS`, imported by 59 files, checked in Step 3).
- A test body that is AST-identical and driven by module-level constants (e.g. `_MODULE`, `_ENV_VAR`) behaves identically when those constants are passed as helper parameters (checked in Step 2 for the auth pair).
- Keeping a file at the same path keeps doc/ADR citations of that file valid; only test-name removals inside a cited class would break the ADR evidence rows, and those classes are untouched.
- No `scripts/` or `tools/` file changes are required; this Plan is test-suite- and report-only.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which of the 22 shared-name tests in `tests/agent/test_tool_policy_comprehensive.py` are behaviorally subsumed by their `tests/agent/test_tool_policy.py` counterparts (0 are textual copies) | Per-test assertion-set comparison of the 22 pairs | Phase 2 step: AST assertion comparison per pair; remove only fully subsumed tests with the subsuming counterpart recorded in the commit message; keep the rest with a keep-reason comment | False |
| UNK-02 | Which of the three non-owner `test_build_agent_config_requires_agent_toml` copies are subsumed by the owner file `tests/agent/test_startup_config_error.py` (all four bodies differ) | Per-copy assertion-set comparison against the owner test | Phase 2 step: compare each copy's assertions to the owner test's; remove subsumed copies, annotate the rest with keep reasons | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/_health_posture_contract.py` | Create | Medium: consumed by 11 posture drivers | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_read_health_posture.py` | Modify | Low: single-file test driver | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_write_health_posture.py` | Modify | Low: single-file test driver | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_delete_health_posture.py` | Modify | Low: single-file test driver | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_health_posture.py` | Modify | Low: single-file test driver | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_health_posture.py` | Modify | Low: single-file test driver | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_github_health_posture.py` | Modify | Low: single-file test driver | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_health_posture.py` | Modify | Low: single-file test driver; doc-cited evidence | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/web_search/test_web_search_health_posture.py` | Modify | Low: single-file test driver | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Modify | Low: single-file test driver | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Modify | Low: single-file test driver | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Modify | Low: single-file test driver; doc-cited evidence | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/_server_auth_contract.py` | Create | Medium: consumed by the auth pair | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_github_server_auth.py` | Modify | Low: single-file test driver | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/shell/test_shell_server_auth.py` | Modify | Low: single-file test driver | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify | Low: test deletion only | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_runtime_tool_registry.py` | Modify | Low: shared tests absorb pins | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_tool_routing_validation.py` | Modify | Medium: ADR-adjacent INV-005 citation moves | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_policy_comprehensive.py` | Modify | Medium: ADR test matrix cites this file | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup.py` | Modify | Low: test deletion only | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify | Low: test deletion only | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_config_loader.py` | Modify | Low: test deletion only | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/test_suite_audit_report.md` | Modify | Low: report status rows only | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture: helpers are test-suite-internal modules following the established `tests/mcp_servers/_*.py` convention (precedent `tests/mcp_servers/_auth_headers.py`, imported by 59 files; checked in Step 3). The import-linter contracts in `.importlinter` cover `scripts/` packages only and list no `tests` contract (checked in Step 3), so new test-side imports cannot violate the layer contract. No `scripts/` file changes.
- Helper granularity: one helper per contract family (`_health_posture_contract.py` for the 11 posture drivers, `_server_auth_contract.py` for the auth pair), not one shared mega-helper; each driver keeps its server handle, constants, doc-cited test names, and server-specific pins. Server-specific values are passed as helper parameters (auth files already template bodies over module-level `_MODULE`/`_ENV_VAR`, checked in Step 2).
- Registry merge: `tests/shared/test_runtime_tool_registry.py` (62 defs) is the canonical home; `tests/shared/test_tool_routing_validation.py` keeps only `test_apply_policy_keeps_declared_tier_and_sets_visibility` and `test_apply_policy_never_overrides_declared_tier`; the `INV-005` docstring citation moves onto the merged pins. The 2 shared names whose bodies differ are merged as the union of both variants' assertions.
- Behavioral dedup (policy pair, startup quartet): bodies are not textual copies, so removal is decided per test by assertion-subsumption comparison (UNK-01, UNK-02), never by name match alone.
- Predictable fallout check (results):
  - Module size gate: not affected — no `scripts/` or `tools/` file gains code; `uv run python tools/check_module_size.py` baseline prints `ALL OK` (checked in Step 5).
  - Known-failure baseline: not affected — zero hits for the target test names/files in `tools/known_test_failures_baseline.txt` (checked in Step 3).
  - Doc pins: the posture/auth files cited as proof in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` are kept at their paths, so citations stay valid (reference rows already listed).
  - ADR matrix: `docs/10_adr/*` cite `tests/agent/test_tool_policy_comprehensive.py` paths and `TestClassifyOperationType` methods; both file path and the cited class methods are kept, so `check_adr_invariant_matrix.py` stays green (checked in Step 3/5).
  - Consumer scan: `tests/tools/test_check_adr_invariant_matrix.py` mentions `test_shell_server_auth.py` only in a docstring (no file reads); not affected (checked in Step 3).
  - Pinned counts: no inventory, list, or count constant references the posture/auth/policy test files (grep over `docs/`, `rules/`, `config/`, `.github/` returned no pinned count; checked in Step 3).

## Implementation steps
1. **Phase 1: Posture helper**
   - [ ] Create `tests/mcp_servers/_health_posture_contract.py` with the shared posture assertions (`REQ-001`)
2. **Phase 2: Posture drivers**
   - [ ] Replace the shared bodies in `tests/mcp_servers/file/test_file_read_health_posture.py`, `tests/mcp_servers/file/test_file_write_health_posture.py`, `tests/mcp_servers/file/test_file_delete_health_posture.py`, `tests/mcp_servers/file/test_file_health_posture.py`, `tests/mcp_servers/git/test_git_health_posture.py`, `tests/mcp_servers/github/test_github_health_posture.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`, `tests/mcp_servers/web_search/test_web_search_health_posture.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`, `tests/mcp_servers/cicd/test_cicd_health_posture.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py`, with helper calls, keeping server pins (`REQ-001`)
3. **Phase 3: Auth helper**
   - [ ] Create `tests/mcp_servers/_server_auth_contract.py`; delegate 3 shared bodies from `tests/mcp_servers/github/test_github_server_auth.py` and `tests/mcp_servers/shell/test_shell_server_auth.py` (`REQ-002`)
4. **Phase 4: Endpoint copy**
   - [ ] Remove `test_unknown_tool_returns_error_result` from `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` (`REQ-003`)
5. **Phase 5: Registry merge**
   - [ ] Move the 23 shared-name tests from `tests/shared/test_tool_routing_validation.py` into `tests/shared/test_runtime_tool_registry.py` as unions keeping `INV-005` (`REQ-004`)
6. **Phase 6: Policy dedup**
   - [ ] Remove subsumed copies from `tests/agent/test_tool_policy_comprehensive.py` after per-pair assertion comparison; annotate keeps (`REQ-005`; UNK-01)
7. **Phase 7: Startup dedup**
   - [ ] Remove subsumed `test_build_agent_config_requires_agent_toml` copies from `tests/agent/test_startup.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/shared/test_config_loader.py` versus the owner file; annotate keeps (`REQ-006`; UNK-02)
8. **Phase 8: Audit report**
   - [ ] Update `docs/test_suite_audit_report.md` F-006/T-007 rows and the stale mcpsrv gating note (`REQ-007`)
9. **Phase 9: Verification**
   - [ ] Run the targeted suites, taxonomy and ADR-matrix checks, full pytest against the known-failure baseline, and `run_validation_gates.py` (`REQ-008`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| The 11 posture drivers, auth pair, endpoints pair, registry pair, policy pair, startup quartet (12 files + posture suite) | Unit | `uv run pytest tests/mcp_servers -q` plus the `tests/shared` and `tests/agent` target files | All pass; collected-test count drops only by the recorded removals | 899 passed, 1 warning in 10.42 s (2026-12-25, targeted run at plan time) |
| `tests/agent/test_tool_policy_comprehensive.py` ADR citations | Integration (checker) | `uv run pytest tests/tools/test_check_adr_invariant_matrix.py -q` | 97+ pass, no cited-path findings | 102 passed in 0.52 s (2026-12-25) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` 20850 passed, 12 skipped, 72 warnings in 1191.64 s (2026-12-25 full run at plan time; `tools/known_test_failures_baseline.txt` holds no entry for these files) |
| Taxonomy of edited test files | Static check | `uv run python tools/check_test_taxonomy.py` | `test taxonomy: no findings` | `test taxonomy: no findings` (2026-12-25) |
| Module size gate (regression guard) | Static check | `uv run python tools/check_module_size.py` | `ALL OK` unchanged (no `scripts/` change in this Plan) | `ALL OK - every scripts/ module is at most 32768 B.` (2026-12-25) |

## Risks
- **Risk**: helper abstraction silently drops a server-specific pin → **Mitigation**: drivers keep their test names and doc-cited pins (target rows record them); `AC-5` collected-test-delta check catches unintended losses; targeted suite run per phase.
- **Risk**: removing a "duplicate" policy or startup test loses behavior not present in the surviving counterpart (0 textual copies; bodies differ) → **Mitigation**: per-pair assertion comparison before removal (UNK-01/UNK-02); keeps annotated with reasons; corrections capped at 3 cycles.
- **Risk**: merged registry file exceeds readability or the divergence-merge (`2` bodies kept as union) introduces contradictory assertions → **Mitigation**: merge as additive assertions, run `tests/shared` suites immediately after the merge step.
- **Risk**: helper files accidentally collected by pytest (double-running the contract) → **Mitigation**: `_` prefix convention excludes them from collection; verified by the `AC-5` collected-test delta.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tests/mcp_servers/_health_posture_contract.py` | Completed | — | 20261226-020938 | Phase 1; `REQ-001` |
| 2 | Delegate shared posture bodies in the 11 driver files (steps column 2) | Completed | — | 20261226-020938 | Phase 1; `REQ-001` |
| 3 | Create `tests/mcp_servers/_server_auth_contract.py`; delegate the auth pair | Completed | — | 20261226-020938 | Phase 1; `REQ-002` |
| 4 | Remove endpoint duplicate from `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Completed | — | 20261226-020938 | Phase 1; `REQ-003` |
| 5 | Merge registry pair (steps column 5) | Completed | — | 20261226-020938 | Phase 2; `REQ-004` |
| 6 | Behavioral dedup of `tests/agent/test_tool_policy_comprehensive.py` | Completed | — | 20261226-020938 | Phase 2; `REQ-005`; UNK-01 |
| 7 | Startup quartet conditional dedup (steps column 7) | Completed | — | 20261226-020938 | Phase 2; `REQ-006`; UNK-02 |
| 8 | Update `docs/test_suite_audit_report.md` F-006/T-007 rows | Completed | — | 20261226-020938 | Phase 3; `REQ-007` |
| 9 | Run targeted suites, taxonomy/ADR checks, full pytest baseline, gates | Completed | — | — | Phase 3; `REQ-008` Phase 3; carried out post-rebase on 20261226; full unfiltered pytest baseline 21604 passed 12 skipped, the 2 workitem-gate findings it reported (this row and the test_workitem_route direct-default alignment) fixed same day |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-230717_01_tests_mcp_servers__health_posture_contract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-230717_03_tests_mcp_servers_file_test_file_write_health_posture.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-230717_04_tests_mcp_servers_file_test_file_delete_health_posture.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-230717_05_tests_mcp_servers_file_test_file_health_posture.py.md | 2 | Procedure | Superseded | — | — |
| implementations/20261225-230717_06_tests_mcp_servers_git_test_git_health_posture.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-230717_07_tests_mcp_servers_github_test_github_health_posture.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-230717_09_tests_mcp_servers_web_search_test_web_search_health_posture.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-230717_10_tests_mcp_servers_rag_pipeline_test_rag_pipeline_health_posture.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-230717_11_tests_mcp_servers_cicd_test_cicd_health_posture.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-230717_12_tests_mcp_servers_mdq_test_mdq_health_posture.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-230717_13_tests_mcp_servers__server_auth_contract.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-230717_14_tests_mcp_servers_github_test_github_server_auth.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-230717_15_tests_mcp_servers_shell_test_shell_server_auth.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-230717_16_tests_mcp_servers_rag_pipeline_test_rag_pipeline_server_endpoints.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261225-230717_17_tests_shared_test_runtime_tool_registry.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-230717_18_tests_shared_test_tool_routing_validation.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-230717_19_tests_agent_test_tool_policy_comprehensive.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261225-230717_20_tests_agent_test_startup.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261225-230717_21_tests_agent_shared_test_startup_validation_pipeline.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261225-230717_22_tests_shared_test_config_loader.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261225-230717_23_docs_test_suite_audit_report.md.md | 8 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-194707_testdup001_consolidate-duplicated-test-bodies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 20:03
- **Evidence revision**: c8da4c121a4cde5e7052ee0f775a40045579324a
- **Related target files**: `tests/mcp_servers/_health_posture_contract.py`, `tests/mcp_servers/file/test_file_read_health_posture.py`, `tests/mcp_servers/file/test_file_write_health_posture.py`, `tests/mcp_servers/file/test_file_delete_health_posture.py`, `tests/mcp_servers/file/test_file_health_posture.py`, `tests/mcp_servers/git/test_git_health_posture.py`, `tests/mcp_servers/github/test_github_health_posture.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`, `tests/mcp_servers/web_search/test_web_search_health_posture.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`, `tests/mcp_servers/cicd/test_cicd_health_posture.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py`, `tests/mcp_servers/_server_auth_contract.py`, `tests/mcp_servers/github/test_github_server_auth.py`, `tests/mcp_servers/shell/test_shell_server_auth.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`, `tests/shared/test_runtime_tool_registry.py`, `tests/shared/test_tool_routing_validation.py`, `tests/agent/test_tool_policy_comprehensive.py`, `tests/agent/test_startup.py`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/shared/test_config_loader.py`, `docs/test_suite_audit_report.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/_health_posture_contract.py` | 1 | AC-1 | `tests/mcp_servers/file/test_file_read_health_posture.py`, `tests/mcp_servers/shell/test_shell_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/file/test_file_read_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/file/test_file_read_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/file/test_file_write_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/file/test_file_write_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/file/test_file_delete_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/file/test_file_delete_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/file/test_file_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/file/test_file_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/git/test_git_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/git/test_git_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/github/test_github_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/github/test_github_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/shell/test_shell_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/shell/test_shell_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/web_search/test_web_search_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/web_search/test_web_search_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Explicit in issue |
| REQ-001 | Background (first and second bullets: posture trio and 11-file cluster) | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Explicit in issue |
| REQ-002 | Background (first bullet: github/shell auth pair) | `tests/mcp_servers/_server_auth_contract.py` | 1 | AC-1 | `tests/mcp_servers/github/test_github_server_auth.py`, `tests/mcp_servers/shell/test_shell_server_auth.py` | Explicit in issue |
| REQ-002 | Background (first bullet: github/shell auth pair) | `tests/mcp_servers/github/test_github_server_auth.py` | 1 | AC-1 | `tests/mcp_servers/github/test_github_server_auth.py` | Explicit in issue |
| REQ-002 | Background (first bullet: github/shell auth pair) | `tests/mcp_servers/shell/test_shell_server_auth.py` | 1 | AC-1 | `tests/mcp_servers/shell/test_shell_server_auth.py` | Explicit in issue |
| REQ-003 | Background (first bullet: endpoints pair) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 1 | AC-1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-004 | Background (third bullet: registry pair) | `tests/shared/test_runtime_tool_registry.py` | 2 | AC-2 | `tests/shared/test_runtime_tool_registry.py` | Explicit in issue |
| REQ-004 | Background (third bullet: registry pair) | `tests/shared/test_tool_routing_validation.py` | 2 | AC-2 | `tests/shared/test_tool_routing_validation.py` | Explicit in issue |
| REQ-005 | Background (fourth bullet: tool-policy pair) | `tests/agent/test_tool_policy_comprehensive.py` | 2 | AC-3 | `tests/agent/test_tool_policy_comprehensive.py` | Explicit in issue |
| REQ-006 | Background (fifth bullet: startup quartet) | `tests/agent/test_startup.py` | 2 | AC-4 | `tests/agent/test_startup.py` | Explicit in issue |
| REQ-006 | Background (fifth bullet: startup quartet) | `tests/agent/shared/test_startup_validation_pipeline.py` | 2 | AC-4 | `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |
| REQ-006 | Background (fifth bullet: startup quartet) | `tests/shared/test_config_loader.py` | 2 | AC-4 | `tests/shared/test_config_loader.py` | Explicit in issue |
| REQ-007 | Derived in plan analysis (Step 3 consumer scan: audit report F-006/T-007 rows and stale mcpsrv gating note) | `docs/test_suite_audit_report.md` | 3 | AC-6 | N/A | Derived from confirmed evidence |
| REQ-008 | Derived in plan analysis (verification requirement) | N/A: verification only, no file row | 3 | AC-5 | `tools/check_test_taxonomy.py`; full pytest run; collected-test delta audit | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-230717 -->
