# Publish the shell capability the catalog requires so MCP startup can prove readiness

## Priority
High

## Summary
The shell MCP server publishes a capability block that never carries the capability name the tool
catalog declares as its `required_capability`, so the Agent's startup readiness proof can never
succeed and `bash deploy/start_agent.sh` aborts before any other MCP server starts. Make the shell
server declare the capability the catalog names for it, published from the same readiness derivation
it already runs, and add the agreement check that currently lets the two names drift unnoticed.

## Background
- `config/tool_catalog.toml` declares `capabilities = ["shell.execution"]` and
  `required_capability = "shell.execution"` for `[server.shell]`. (Explicit in code)
- The startup poll proves readiness as `readiness_from_report(report, required_capability).proven(
  required_capability)`, with `required_capability` resolved from the catalog by the caller
  (`scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_health_checker.py`). (Explicit in code)
- `scripts/mcp_servers/health_response.py` builds the capability block from the `prerequisites`
  mapping when a server supplies one, so the published names are the prerequisite names only. Shell
  is the only server that takes that path (`prerequisites=_shell_prerequisites(...)` in
  `scripts/mcp_servers/shell/shell_server.py`); mdq and github instead pass a `capabilities` map that
  carries their catalog name (`MDQ_CAPABILITY` in `scripts/mcp_servers/mdq/health_check.py`,
  `github.operations` in `scripts/mcp_servers/github/github_server.py`). (Explicit in code)
- Reading the deployed production body directly: the shell `/health` report carried
  `audit_writer_readiness`, `command_contract_coverage`, `cwd_policy`, `dedup_readiness`,
  `executable_resolution`, `execution_identity`, `resource_limits` — no `shell.execution` — while
  `body_ready` was `true` and `status` was `ok`. Running the shipped contract against that same body
  with `shell.execution` reports `proven=False`. (Operationally observed, 2026-12-20)
- The other probed servers (`git`, `file_read`, `file_write`, `file_delete`, `web_search`) answer with
  a legacy body that carries no capability block, so the contract's legacy fallback reads their
  required capability through the `ready` flag and `proven=True`. Shell is the only probed server
  whose body is non-legacy. (Operationally observed, 2026-12-20)
- Readiness has been proof-driven since `54bc8a282` (2026-11-26, "prove MCP readiness from the
  declared capability block"), and the catalog read moved to the shared helper in `c4cff25e6`
  (2026-12-15). The last successful MCP post-startup health checks in `/opt/llm/logs/agent.log` are
  dated 2026-11-17, before that change. (Explicit in code for the commits, Operationally observed for
  the log)
- `docs/22_mcp/mcp_08_tool_capability_naming_convention.md` states that the server declares the
  capabilities its tools provide and the Agent derives which one is required, and names GitHub as the
  production server that declares it. (Documentation only)

## Problem
Agent startup aborts at the first MCP server. `/opt/llm/logs/agent.log` records, twice on 2026-12-20,
`MCP subprocess 'shell' failed to start after retry: shell: general: did not become healthy within
30s`, while the shell server itself was listening and reported `status: ok`, `ready: true`. (
Operationally observed) The poll never accepts it because the name the proof looks for is absent from
the body, so a healthy server is refused at startup.

## Reason for Change
Production startup is currently blocked: the deployed revision cannot start the Agent, so the pending
`skills/deploy/SKILL.md` hand-off steps of the `plans/done/20261219-22*` and `plans/done/20261219-23*`
plans cannot be completed. The failure is silent about its cause — the log names only a timeout, not
the missing capability name — so each occurrence costs a full 30s attempt plus a retry before an
operator can see what was refused. The catalog name, the server's published names, and the poll's
proof are not covered by any test that pairs them, which is why the mismatch survived three weeks of
CI runs.

## Implementation Intent
Keep the single readiness derivation as the only source of the state, and make the shell server publish
the capability identifier the catalog names for it alongside the prerequisite entries it already
publishes — the shape mdq and github use, where the declared capability carries the state the
derivation produced and the prerequisite entries keep carrying their explainable reason codes. The
second half is the missing agreement: a check that reads each catalog entry's `required_capability`
and confirms the owning server publishes that name, or records explicitly that the server is on the
legacy-body path. Do not change how the poll proves readiness, and do not change the shared
derivation's prerequisite vocabulary.

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_server.py`
- `scripts/mcp_servers/health_response.py`
- `scripts/mcp_servers/mdq/health_check.py` and `scripts/mcp_servers/github/github_server.py`
  (the existing pattern to match, read only)
- `scripts/shared/mcp_health_contract.py` (vocabulary and parsing rule, read only)
- `config/tool_catalog.toml` (the declared name, read only)
- `tests/mcp_servers/shell/`, `tests/agent/test_http_lifecycle_health_check.py`,
  `tests/agent/test_startup_mcp_lifecycle.py`
- `docs/22_mcp/mcp_08_tool_capability_naming_convention.md`

## Required Changes
- Publish the catalog capability name for shell in the `/health` capability block, with the state the
  existing derivation produces, so the startup proof reads a name the body carries.
- Keep the existing prerequisite entries and their reason codes in the same block; the added name is
  not a replacement for them.
- Confirm the shell tool's capability metadata in `config/tool_catalog.toml` names the same identifier,
  so tool availability and the readiness proof agree.
- Add a cross-cutting agreement check over `config/tool_catalog.toml` and the MCP servers: every
  `required_capability` is either published by the owning server or explicitly exempt as a
  legacy-body server.
- Make the startup failure name the reason it refused (which capability state it could not prove),
  within the existing masked-and-truncated stderr shape, so a future mismatch is diagnosable from the
  log rather than only from a timeout. Assess this as a small companion change; drop it if it needs a
  new contract field.

## Constraints
- Readiness semantics stay as they are: only `ok` proves a required capability; `degraded` and
  `unavailable` must not (see `docs/22_mcp/mcp_08_tool_capability_naming_convention.md`).
- Do not weaken the proof by removing `required_capability` from the catalog or by marking shell
  non-required.
- The published block must stay inside the shared contract's state and reason-code vocabularies; the
  producer emits the shape the Agent parses, so an out-of-vocabulary name or code must fail at the
  producer.
- Do not change the poll timeout, the retry count, or the derived-token environment the child receives.
- Health payloads must keep reporting numbers and states only, never an allowlist entry, path, or
  username.
- Production startup is shared infrastructure: verify against a real `bash deploy/start_agent.sh` run,
  not only against a synthetic body.

## Acceptance Criteria
- A live shell `/health` body carries the catalog capability name, and reading it through
  `readiness_from_report(..., <catalog required_capability>).proven(<same name>)` returns `True` while
  the prerequisite entries and counts are still present. (Verified by the new test plus a manual probe)
- `bash deploy/start_agent.sh` records the shell subprocess as ready instead of
  `did not become healthy within 30s`, and the post-startup health checks pass for shell.
- When a prerequisite the capability needs is refused, the published capability state is not `ok` and
  the poll still refuses readiness: the fix must not turn a degraded server into a ready one.
- The new agreement check fails in CI when a catalog `required_capability` is renamed or a server stops
  publishing it, and passes for every exemption it records.

## Testing Expectations
- Unit: the shell health payload shape (published capability name, states, reason codes, counts) built
  from a known prerequisite set.
- Contract: the catalog-and-server agreement check across every `[server.*]` entry.
- Regression: the startup poll accepts a body produced by the shell server and refuses it when a
  prerequisite is refused or the audit writer is unavailable.
- Existing suites must stay green: `tests/mcp_servers/shell/`, `tests/agent/test_http_lifecycle_health_check.py`,
  `tests/agent/test_startup_mcp_lifecycle.py`, plus the fast validation gates.
- Manual: start the Audit Writer and `bash deploy/start_agent.sh` in production and confirm the shell
  readiness log line; capture only masked log excerpts.

## Documentation Impact
Update the capability naming convention's status note so it names which production servers declare a
capability and which remain on the legacy-body path, and record the failure behavior in the startup and
health documentation: a required server whose declared capability is not proven is refused at startup,
and the reason is reported. Keep it intent-level: intent, boundaries, failure behavior, and an operational
note. Do not add capability tables, payload examples, per-file descriptions, implementation-location
mappings, or literal port numbers.

## Out of Scope
- Making the servers that currently answer with legacy bodies (`git`, `file_read`, `file_write`,
  `file_delete`, `web_search`, `rag_pipeline`, `cicd`, `mdq`) publish a capability block.
- Changing the shared readiness derivation, the prerequisite vocabulary, or the health reason vocabulary.
- The `rag_pipeline` LLM endpoint mismatch, tracked separately (see Dependencies).
- Changing startup timeouts, retry policy, or the MCP child environment.
- The audit-writer availability semantics, which behave as designed (an unreachable writer is reported
  `unavailable`).

## Dependencies
- `issues/20261220-094104_ragcfg001_rag-pipeline-llm-host.md`: depends on it in order, not in content.
  Shell is the first server the Agent starts, so this issue must be resolved first; `rag_pipeline` is
  the next server that would then fail its readiness check. Complete this issue, then that one, before
  declaring production startup healthy.
- Blocks the pending `skills/deploy/SKILL.md` hand-off step of
  `plans/done/20261219-231518_replrev001_stale-runtime-error-text.md` and the other
  `plans/done/20261219-22*` / `plans/done/20261219-23*` plans whose changed `scripts/` files cannot be
  verified end-to-end while the Agent cannot start.

## Unresolved Questions
- Whether the intended fix is a per-server declared capability (the pattern mdq and github use) or an
  Agent-side rule that proves readiness from the prerequisite derivation when a server declares no
  capabilities. The naming convention document supports the first reading; confirm before implementing.
  (Needs confirmation)
- Whether `cicd` also fails its startup readiness in a real Agent launch. The reproduction used a
  restricted environment that omitted `GITHUB_TOKEN` (its `credential_env` value in `config/agent.toml`)
  and the server refused to bind with `server.github_credential:auth_token_missing`; the Agent does pass
  declared credential names, so this is likely a reproduction artifact. (Needs confirmation)
- Whether `mdq` and `github` readiness hold in the current production configuration; neither was probed
  in this investigation. (Needs confirmation)
- Whether the deployed production catalog is identical to the repository copy at every deploy: this
  check compared a repository catalog against a production body. (Needs confirmation)

## AI Implementation Instruction
Change the shell server's published capability set only; do not touch the poll, the derivation, or the
other servers. Reuse the state the existing derivation already produced instead of computing a second
state in the health handler. Keep the prerequisite entries and counts in the body. Run the shell health,
lifecycle, and startup suites, then the fast validation gates, and stop and report if the shared
contract's vocabulary rejects the new name instead of loosening the vocabulary. Do not deploy or restart
production services without explicit approval.

## Traceability
- **Workflow phase**: `issue-creator` (filed from a deploy hand-off incident investigation)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-094043
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`,
  `scripts/mcp_servers/health_response.py`, `scripts/mcp_servers/mdq/health_check.py`,
  `scripts/mcp_servers/github/github_server.py`, `scripts/shared/mcp_health_contract.py`,
  `config/tool_catalog.toml`, `tests/mcp_servers/shell/`,
  `tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_startup_mcp_lifecycle.py`,
  `docs/22_mcp/mcp_08_tool_capability_naming_convention.md`
