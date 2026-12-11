## Goal
Make the gate read the Agent's configuration: `REQ-001` (deployed `agent.toml` first, checkout second), `REQ-002` (print the path and name it in the `[FATAL]` message), `REQ-003` (semantics, variables, exit codes unchanged).

## Scope
**Release unit**: llm-gate-path

- In scope: the LLM gate block of `deploy/setup_services.sh` (the comment above it, `read_llm_base`, the missing-URL check).
- Out of scope: retry/strict logic, the Event Bus and workflow blocks.

## Assumptions
- `LLMAGENT_CONFIG_DIR` is exported by `deploy/start_agent.sh` (the `export LLMAGENT_CONFIG_DIR` line) and honored by `scripts/shared/runtime_paths.py`; the existing Event Bus gate tests already set it to the sandbox config directory that also holds the sandbox `agent.toml`, so they resolve the same file after the change.
- The deployed directory is `${LLMAGENT_CONFIG_DIR:-/opt/llm/config}`; the checkout copy is used only when that directory has no `agent.toml`.
- shellcheck is not installed locally; CI runs it (`.github/workflows/deploy-scripts-lint.yml`).

## Design decisions
- The override replaces the `/opt/llm/config` directory (not a third candidate) so a sandbox without a deployed file reaches the checkout copy even on a host that has `/opt/llm/config/agent.toml`.
- The path is chosen once, before `read_llm_base`, and passed to it as `sys.argv[1]` as today.

## Alternatives considered
- A new `AGENT_CONFIG_PATH`-style override variable: rejected, it would make the existing Event Bus tests read the deployed file on this host.
- Three-step list (override, `/opt/llm/config`, checkout): rejected, the checkout case would be untestable on a host with a deployed file.

## Implementation
### Target file
`deploy/setup_services.sh`

### Procedure
1. After the `LLM_GATE_STRICT` assignment (line 105), add the path resolution: `LLM_CONFIG_DIR="${LLMAGENT_CONFIG_DIR:-/opt/llm/config}"`; if `[[ -f "${LLM_CONFIG_DIR}/agent.toml" ]]` set `LLM_GATE_CONFIG` (new) to it, else to `"${REPO_ROOT}/config/agent.toml"`.
2. Print the path in Japanese echo text, for example `echo "LLM 設定ファイル: ${LLM_GATE_CONFIG}"`.
3. In `read_llm_base`, replace the last argument `"${REPO_ROOT}/config/agent.toml"` with `"${LLM_GATE_CONFIG}"` and update its comment.
4. In the missing-URL `[FATAL]` message, replace the fixed `config/agent.toml` with `${LLM_GATE_CONFIG}` and keep `(memory_embed_url/llm_url)`.
5. Update the block comment (lines 96-100) to say the keys are read from the resolved file.

### Method
- Quote every expansion; use the `[[ -f ... ]]` style of the Event Bus block (lines 186-190).

### Details
- Keep the existing `echo` texts of the gate (Japanese) and the English `[FATAL]` and `[WARN]` lines unchanged except the named path.
- New variable names: `LLM_CONFIG_DIR` (new), `LLM_GATE_CONFIG` (new).

## Compatibility considerations
- Same exit codes and retry variables. A host where operators edit only the checkout and never redeploy will now be gated on the deployed file: intended (Plan risk 3), visible through the printed path.

## Security considerations
N/A: a read-only path choice; no secret handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `bash -n deploy/setup_services.sh`.
- `uv run pytest tests/deploy/test_setup_services_llm_gate.py tests/deploy/test_setup_services_eventbus.py tests/deploy/test_setup_services_audit_writer.py -q`, then `uv run pytest tests/deploy -q`.
- Mutation check: restore the repository-only path and confirm the precedence test fails.
- shellcheck result in CI after the push.

## Completion criteria
- The gate probes the URLs of the deployed `agent.toml` when it exists and of the checkout copy otherwise, prints the path, names it in the `[FATAL]` message, and all `tests/deploy` tests pass (`REQ-001` to `REQ-003`).

## Out of Scope
- Retry/strict semantics, other config reads, deploying to `/opt/llm` (a user decision via `skills/deploy/SKILL.md` after commit and push).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the path resolution and the printed path | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 2 | Pass the resolved path to `read_llm_base` and the `[FATAL]` message; update comments | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 3 | Run `bash -n` and the `tests/deploy` tests | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |
| 4 | Mutation check and handoff note for the deploy skill (user decision) | Completed | 20261211-095409 | 20261211-095409 | Validated 2026-12-11; full suite: 2 failures unrelated to this change (audit_store restore test fails on HEAD too; mdq test passes alone) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261210-095557_llmgate001_llm-gate-config-root.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-090920_llmgate001_llm-gate-config-root.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093001
- **Related target files**: `deploy/setup_services.sh`
