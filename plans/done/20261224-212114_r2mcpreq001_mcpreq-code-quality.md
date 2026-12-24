## Goal
- MCP request handlers are split, chain causes, and use Python idiom.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: `call_tool` handlers, `run_http`, `make_health_response`, `parse_markdown`, `dispatch_tool` (the open Plans mcpsrv001 to mcpsrv006 already restructure them); `rag_pipeline_health_probe` `caller: Any` (a test stub or an HTTP client).
- **Dependencies**: N/A: none

## Background
Sites were measured with ruff and an AST line count; see the source Issue.

## Problem
Long functions, idiom gaps, and dropped exception causes listed in the source Issue.

## Reason for Change
The owner asked to split long functions, apply Python idiom and type hints, make error handling explicit, and merge small files.

## Implementation Intent
Extract private helpers, chain causes, apply idiom, name constants; keep behavior.

## Requirements
- `REQ-001`: Each listed site is resolved or recorded as intentionally unchanged, with no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/audit.py` | Refactor audit.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/bounded_fetch.py` | Refactor bounded_fetch.py | Name the constant. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Refactor cicd_server.py | Name the constant. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/cicd/cicd_service_github_actions_job.py` | Refactor cicd_service_github_actions_job.py | Name the constant. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/cicd/cicd_service_guards.py` | Refactor cicd_service_guards.py | Split `validate_cicd_security` into one builder per check. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/control_api.py` | Refactor control_api.py | Split `build_reconcile` into gate and reconciler steps. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/dedup_gate.py` | Refactor dedup_gate.py | Apply the flatter idiom. Split the refusal results out of `_dedup_decision`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/file/common.py` | Refactor common.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/file/delete_service.py` | Refactor delete_service.py | Chain the exception cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/file/read_business.py` | Refactor read_business.py | Chain the exception cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/file/read_static_helpers.py` | Refactor read_static_helpers.py | Apply the flatter idiom. Use a comprehension or extend. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/file/write_service.py` | Refactor write_service.py | Apply the flatter idiom. Chain the exception cause. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/git/format_output.py` | Refactor format_output.py | Apply the flatter idiom. Use a comprehension or extend. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/git/git_ref_validation.py` | Refactor git_ref_validation.py | Name the constant. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Refactor git_server.py | Name the constant. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/git/repository_state.py` | Refactor repository_state.py | Apply the flatter idiom. Narrow `Any` where a concrete type exists. Split `verify_postcondition` per tool. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Refactor write_protection_pipeline.py | Extract timeout reconciliation from `run`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/git/write_reconciliation.py` | Refactor write_reconciliation.py | Name the constant. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/github/github_service_security.py` | Refactor github_service_security.py | Build the presence checks of `validate_github_security` through one helper. Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/mdq/index_decision.py` | Refactor index_decision.py | Extract the unchanged-file test from `decide_file`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/mdq/indexer.py` | Refactor indexer.py | Apply the flatter idiom. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Refactor mdq_server.py | Chain the exception cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/mdq/mdq_service.py` | Refactor mdq_service.py | Chain the exception cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/mdq/parser.py` | Refactor parser.py | Name the constant. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/mdq/search.py` | Refactor search.py | Split result formatting from `search_docs` and the SQL fetch from `_search_docs_structured`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | Refactor rag_pipeline_health_probe.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Refactor rag_pipeline_server.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/shell/shell_audit_details.py` | Refactor shell_audit_details.py | Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/shell/shell_execution_plan.py` | Refactor shell_execution_plan.py | Chain the exception cause. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Refactor shell_server.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/shell/shell_service_static_helpers.py` | Refactor shell_service_static_helpers.py | Chain the exception cause. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/shell/subprocess_runner.py` | Refactor subprocess_runner.py | Apply the flatter idiom. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/web_search/search_provider.py` | Refactor search_provider.py | Apply the flatter idiom. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |
| `scripts/mcp_servers/web_search/web_search_server.py` | Refactor web_search_server.py | Narrow `Any` where a concrete type exists. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/mcp_servers` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/audit.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests/mcp_servers` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests/mcp_servers`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Implementation result: os.path calls and the health probe caller annotation are kept.
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/audit.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/bounded_fetch.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/cicd/cicd_service_github_actions_job.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/cicd/cicd_service_guards.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/control_api.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/dedup_gate.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/file/common.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/file/delete_service.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/file/read_business.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/file/read_static_helpers.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/file/write_service.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/git/format_output.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/git/git_ref_validation.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/git/git_server.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/git/repository_state.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/git/write_reconciliation.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/github/github_service_security.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/mdq/index_decision.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/mdq/indexer.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/mdq/parser.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/mdq/search.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/shell/shell_audit_details.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/shell/shell_execution_plan.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/shell/shell_service_static_helpers.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/shell/subprocess_runner.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/web_search/search_provider.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: `call_tool` handlers, `run_http`, `make_health_response`, `parse_markdown`, `dispatch_tool` (the open Plans mcpsrv001 to mcpsrv006 already restructure them); `rag_pipeline_health_probe` `caller: Any` (a test stub or an HTTP client).

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor audit.py (`scripts/mcp_servers/audit.py`; REQ-001)
   - [x] Refactor bounded_fetch.py (`scripts/mcp_servers/bounded_fetch.py`; REQ-001)
   - [x] Refactor cicd_server.py (`scripts/mcp_servers/cicd/cicd_server.py`; REQ-001)
   - [x] Refactor cicd_service_github_actions_job.py (`scripts/mcp_servers/cicd/cicd_service_github_actions_job.py`; REQ-001)
   - [x] Refactor cicd_service_guards.py (`scripts/mcp_servers/cicd/cicd_service_guards.py`; REQ-001)
   - [x] Refactor control_api.py (`scripts/mcp_servers/control_api.py`; REQ-001)
   - [x] Refactor dedup_gate.py (`scripts/mcp_servers/dedup_gate.py`; REQ-001)
   - [x] Refactor common.py (`scripts/mcp_servers/file/common.py`; REQ-001)
   - [x] Refactor delete_service.py (`scripts/mcp_servers/file/delete_service.py`; REQ-001)
   - [x] Refactor read_business.py (`scripts/mcp_servers/file/read_business.py`; REQ-001)
   - [x] Refactor read_static_helpers.py (`scripts/mcp_servers/file/read_static_helpers.py`; REQ-001)
   - [x] Refactor write_service.py (`scripts/mcp_servers/file/write_service.py`; REQ-001)
   - [x] Refactor format_output.py (`scripts/mcp_servers/git/format_output.py`; REQ-001)
   - [x] Refactor git_ref_validation.py (`scripts/mcp_servers/git/git_ref_validation.py`; REQ-001)
   - [x] Refactor git_server.py (`scripts/mcp_servers/git/git_server.py`; REQ-001)
   - [x] Refactor repository_state.py (`scripts/mcp_servers/git/repository_state.py`; REQ-001)
   - [x] Refactor write_protection_pipeline.py (`scripts/mcp_servers/git/write_protection_pipeline.py`; REQ-001)
   - [x] Refactor write_reconciliation.py (`scripts/mcp_servers/git/write_reconciliation.py`; REQ-001)
   - [x] Refactor github_service_security.py (`scripts/mcp_servers/github/github_service_security.py`; REQ-001)
   - [x] Refactor index_decision.py (`scripts/mcp_servers/mdq/index_decision.py`; REQ-001)
   - [x] Refactor indexer.py (`scripts/mcp_servers/mdq/indexer.py`; REQ-001)
   - [x] Refactor mdq_server.py (`scripts/mcp_servers/mdq/mdq_server.py`; REQ-001)
   - [x] Refactor mdq_service.py (`scripts/mcp_servers/mdq/mdq_service.py`; REQ-001)
   - [x] Refactor parser.py (`scripts/mcp_servers/mdq/parser.py`; REQ-001)
   - [x] Refactor search.py (`scripts/mcp_servers/mdq/search.py`; REQ-001)
   - [x] Refactor rag_pipeline_health_probe.py (`scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`; REQ-001)
   - [x] Refactor rag_pipeline_server.py (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`; REQ-001)
   - [x] Refactor shell_audit_details.py (`scripts/mcp_servers/shell/shell_audit_details.py`; REQ-001)
   - [x] Refactor shell_execution_plan.py (`scripts/mcp_servers/shell/shell_execution_plan.py`; REQ-001)
   - [x] Refactor shell_server.py (`scripts/mcp_servers/shell/shell_server.py`; REQ-001)
   - [x] Refactor shell_service_static_helpers.py (`scripts/mcp_servers/shell/shell_service_static_helpers.py`; REQ-001)
   - [x] Refactor subprocess_runner.py (`scripts/mcp_servers/shell/subprocess_runner.py`; REQ-001)
   - [x] Refactor search_provider.py (`scripts/mcp_servers/web_search/search_provider.py`; REQ-001)
   - [x] Refactor web_search_server.py (`scripts/mcp_servers/web_search/web_search_server.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/mcp_servers -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD fb87250b3 |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A refactor changes behavior → **Mitigation**: keep messages, exception types, and ordering; run the existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refactor | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Deployment and verification | Completed | 2026-12-24 | 2026-12-24 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261224-212116_01_scripts_mcp_servers_audit.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_02_scripts_mcp_servers_bounded_fetch.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_03_scripts_mcp_servers_cicd_cicd_server.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_04_scripts_mcp_servers_cicd_cicd_service_github_actions_job.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_05_scripts_mcp_servers_cicd_cicd_service_guards.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_06_scripts_mcp_servers_control_api.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_07_scripts_mcp_servers_dedup_gate.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_08_scripts_mcp_servers_file_common.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_09_scripts_mcp_servers_file_delete_service.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_10_scripts_mcp_servers_file_read_business.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_11_scripts_mcp_servers_file_read_static_helpers.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_12_scripts_mcp_servers_file_write_service.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_13_scripts_mcp_servers_git_format_output.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_14_scripts_mcp_servers_git_git_ref_validation.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_15_scripts_mcp_servers_git_git_server.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_16_scripts_mcp_servers_git_repository_state.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_17_scripts_mcp_servers_git_write_protection_pipeline.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_18_scripts_mcp_servers_git_write_reconciliation.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_19_scripts_mcp_servers_github_github_service_security.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_20_scripts_mcp_servers_mdq_index_decision.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_21_scripts_mcp_servers_mdq_indexer.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_22_scripts_mcp_servers_mdq_mdq_server.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_23_scripts_mcp_servers_mdq_mdq_service.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_24_scripts_mcp_servers_mdq_parser.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_25_scripts_mcp_servers_mdq_search.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_26_scripts_mcp_servers_rag_pipeline_rag_pipeline_health_probe.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_27_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_28_scripts_mcp_servers_shell_shell_audit_details.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_29_scripts_mcp_servers_shell_shell_execution_plan.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_30_scripts_mcp_servers_shell_shell_server.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_31_scripts_mcp_servers_shell_shell_service_static_helpers.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_32_scripts_mcp_servers_shell_subprocess_runner.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_33_scripts_mcp_servers_web_search_search_provider.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212116_34_scripts_mcp_servers_web_search_web_search_server.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205527_r2mcpreq001_mcpreq-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-212114
- **Evidence revision**: 2c736be90b5f022f54f5176e8a211eb8f2cb78db
- **Related target files**: `scripts/mcp_servers/audit.py`, `scripts/mcp_servers/bounded_fetch.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions_job.py`, `scripts/mcp_servers/cicd/cicd_service_guards.py`, `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/file/common.py`, `scripts/mcp_servers/file/delete_service.py`, `scripts/mcp_servers/file/read_business.py`, `scripts/mcp_servers/file/read_static_helpers.py`, `scripts/mcp_servers/file/write_service.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/git_ref_validation.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/write_reconciliation.py`, `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/mdq/index_decision.py`, `scripts/mcp_servers/mdq/indexer.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `scripts/mcp_servers/mdq/parser.py`, `scripts/mcp_servers/mdq/search.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/shell/shell_audit_details.py`, `scripts/mcp_servers/shell/shell_execution_plan.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/shell_service_static_helpers.py`, `scripts/mcp_servers/shell/subprocess_runner.py`, `scripts/mcp_servers/web_search/search_provider.py`, `scripts/mcp_servers/web_search/web_search_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/audit.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/bounded_fetch.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_server.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_service_github_actions_job.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_service_guards.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/control_api.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/dedup_gate.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/common.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/delete_service.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/read_business.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/read_static_helpers.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/file/write_service.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/format_output.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_ref_validation.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_server.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/repository_state.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/write_protection_pipeline.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/write_reconciliation.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_service_security.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/index_decision.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/indexer.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/mdq_server.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/mdq_service.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/parser.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/search.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_audit_details.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_execution_plan.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_service_static_helpers.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/subprocess_runner.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/web_search/search_provider.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/web_search/web_search_server.py` | 1 | AC-1 | `tests/mcp_servers` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-212116 -->
