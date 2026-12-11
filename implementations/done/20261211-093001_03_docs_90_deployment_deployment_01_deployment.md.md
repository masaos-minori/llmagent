## Goal
State in the guide which configuration file the LLM readiness gate reads (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the single sentence in the `setup_services.sh` paragraph (line 159) that says the endpoints are "read from `config/agent.toml`".
- Out of scope: the binary-swap paragraph (line 267, another Plan), the `embed_url` wording elsewhere, the troubleshooting row (line 355, still correct).

## Assumptions
- Compatible overlap with the binswap001 Plan: different paragraph; re-read the file before editing.
- Docs are English and follow the Docs content policy (boundaries and operator steps only, no code inventory).

## Design decisions
- Replace only the parenthetical with the precedence: the deployed `agent.toml` (the directory named by `LLMAGENT_CONFIG_DIR`, otherwise `/opt/llm/config`) first, the checkout copy only when that file is absent.

## Alternatives considered
N/A: documentation sentence; the Plan fixed the content.

## Implementation
### Target file
`docs/90_deployment/deployment_01_deployment.md`

### Procedure
1. Edit line 159: change "(read from `config/agent.toml`)" to a clause saying the endpoints are read from the deployed `agent.toml` (the directory named by `LLMAGENT_CONFIG_DIR`, otherwise `/opt/llm/config`), falling back to the checkout `config/agent.toml` only when that file is absent.
2. Keep the mandatory/optional sentence and the `LLM_GATE_STRICT=1` sentence unchanged.

### Method
- Edit in place; do not reflow the paragraph.

### Details
- No heading, table, or link changes.

## Compatibility considerations
N/A: additive wording; the documented behavior of `agent-llm`, `embed-llm`, and `LLM_GATE_STRICT` is unchanged.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (and `--full` before closing the Plan) passes.

## Completion criteria
- The guide names the file that wins and keeps the documented mandatory/optional behavior (`REQ-005`).

## Out of Scope
- Any other paragraph of the guide.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the guide sentence | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 2 | Run the documentation gates | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261210-095557_llmgate001_llm-gate-config-root.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-090920_llmgate001_llm-gate-config-root.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093001
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`
