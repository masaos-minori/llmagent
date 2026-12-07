# ops(shell-mcp): verify Firejail isolation and align readiness with execution prerequisites

## Priority
Medium

## Summary
Prove the production Firejail contract with real integration tests (CWD visibility, host-path isolation, network, file descriptors, execution identity) and make `/health`, `/v1/tools`, the Agent status display, and dispatch gating share one set of reason codes that reflect every static execution prerequisite. Work package 5 of 6 of the Shell MCP consolidation.

## Background
Evidence (Explicit in code, verified against master on 2026-12-02):
- The sandbox wrapper in `scripts/mcp_servers/shell/subprocess_runner.py` prefixes the command with `firejail --private --net=none --noroot --`; no whitelist, bind, or private-directory argument for the authorized CWD is added there.
- The shell server `/health` handler in `shell_server.py` reports unready when `sh` cannot be found by `shutil.which`, although execution uses `argv` through `create_subprocess_exec` and not a shell (Strongly implied by code; confirm no runtime dependency on `sh`).
- Unit tests that touch the sandbox mock `shutil.which` (`tests/mcp_servers/shell/test_shell_security_validation.py` patches the lookup target to report Firejail present or absent), so no test runs a real sandboxed process.
- The Security Posture builder in `shell_server.py` and the posture gate that refuses to bind when the posture is not validated exist; the posture does not yet include the execution prerequisites listed below.
- No Shell MCP service unit or container definition was found under `init.d/` or `conf.d/`.

Needs confirmation: the Firejail version policy in production; whether the Linux capability settings that allow `--noroot` and identity switching are defined anywhere in the repository; how the Agent status display obtains shell readiness.

## Problem
Nothing verifies that the production arguments isolate the filesystem and network as intended while still allowing the authorized CWD and the final execution identity. Health can report ready while every applied call fails, or while the sandbox contract is unverified, and it checks a dependency (`sh`) that may not be a runtime need while omitting real prerequisites: CWD policy, execution identity, command-contract coverage, executable resolution, dedup readiness, and Audit Writer readiness.

## Reason for Change
After the policy (issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md), the audit path (issues/20261202-145117_shellmcp003_shell-audit-writer-events.md), and the preview plan (issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md) exist, readiness must be derived from the same prerequisites or it will misreport. Priority Medium: operational readiness and test evidence for an existing sandbox, with no new bypass.

## Implementation Intent
- Real integration tests (skipped with an explicit reason where Firejail is unavailable) are the evidence for the sandbox contract; unit tests keep covering parsing and posture logic.
- Readiness is a function of the static prerequisites, computed once and used by `/health`, tool availability, Agent status display, and dispatch gating, with closed reason codes and counts that expose no sensitive paths or usernames.
- Distinguish a startup posture failure (the server does not bind) from a runtime degradation (the server is up, the tool is unavailable).

## Target Files or Areas
- `scripts/mcp_servers/shell/subprocess_runner.py`, `shell_server.py`, `shell_service_static_helpers.py`
- Security Posture implementation; MCP health implementation (`scripts/mcp_servers/health_response.py`, `scripts/shared/mcp_health_contract.py`); Agent status display (`scripts/agent/services/mcp_health.py`, `scripts/agent/services/mcp_tool_discovery.py`)
- `tests/mcp_servers/shell/test_shell_health_posture.py`, `test_shell_security_validation.py`, new Firejail integration tests
- Shell MCP service unit or container definition, Linux capability settings, production Firejail version policy, and the Firejail argument policy (locations `Unknown`)
- Audit Writer and dedup readiness interfaces (read-only dependency)

## Required Changes
### A. Firejail integration
- Test authorized CWD visibility, unauthorized host-path isolation, external network, loopback, DNS, and Unix-socket behavior, inherited file-descriptor handling, and the final execution identity inside Firejail.
- Define any required whitelist, bind, or private-directory arguments; validate the supported Firejail version and required options at startup.

### B. Health and availability
- Remove the `sh` check unless a real runtime dependency is documented.
- Include CWD policy, execution identity, command-contract coverage, executable resolution, dedup readiness, and Audit Writer readiness in readiness.
- Distinguish startup posture failures from runtime degradation; synchronize `/health`, `/v1/tools`, Agent status display, and dispatch gating.
- Return closed reason codes and counts without sensitive paths or usernames; add tests for every unavailable state and its documented recovery requirement.

## Constraints
- A disabled tool must not be LLM-visible by default.
- Reason codes are a closed vocabulary shared by health, availability, and dispatch.
- Integration tests must not depend on network access beyond what the test itself verifies, and must skip cleanly when Firejail or the required privileges are missing.
- Do not copy deployed paths or versions into design documents.

## Acceptance Criteria
- The authorized CWD is usable inside Firejail, unauthorized paths and prohibited network access are blocked, and the execution identity is correct inside the sandbox.
- A ready server satisfies every static execution prerequisite.
- A disabled tool is not LLM-visible by default.
- Health, availability, and dispatch share reason codes, and each unavailable state has a test.

## Testing Expectations
- Real Firejail integration tests for each item in section A, marked so they skip with a reason when Firejail is not installed or privileges are insufficient.
- Unit tests for every readiness input and reason code, and a consistency test that `/health`, `/v1/tools`, and dispatch agree for each state.
- Full validation per `rules/toolchain.md`, including the test taxonomy gate for the new integration marker.

## Documentation Impact
Update the shell operations documentation source for the sandbox contract, the Firejail version policy, the readiness prerequisites, the reason-code vocabulary, and operator recovery for each unavailable state; record Needs Confirmation items for unverified deployment settings.

## Out of Scope
- The command, environment, CWD, and identity policy itself (issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md).
- Audit event content (issues/20261202-145117_shellmcp003_shell-audit-writer-events.md).
- Replacing Firejail with another sandbox backend.

## Dependencies
- Depends on issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md, issues/20261202-145117_shellmcp003_shell-audit-writer-events.md, and issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md.
- Reads the Audit Writer readiness interface from `issues/20261201-182230_auditsql005_audit-ops-recovery-query.md` and dedup readiness from the existing dedup health metrics.
- Blocks issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md.

## Unresolved Questions
- 不明: the production Firejail version policy and whether the required capability settings are defined in the repository.
- 不明: location of the Shell MCP service unit or container definition (none found in `init.d/` or `conf.d/`).
- 不明: whether a runtime dependency on `sh` exists anywhere besides the health check.
- 不明: whether the CI environment can run real Firejail tests, or the integration tests are operator-run only.

## AI Implementation Instruction
- Do not weaken the sandbox arguments to make a test pass; report the failing isolation case instead.
- Keep readiness derivation in one place and reuse it from health, availability, and dispatch.
- Stop and report if deployment files cannot be located; do not invent unit files.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-145119
- **Related target files**: `scripts/mcp_servers/shell/subprocess_runner.py`, `scripts/mcp_servers/shell/shell_server.py`, `tests/mcp_servers/shell/test_shell_health_posture.py`, `tests/mcp_servers/shell/test_shell_security_validation.py`
