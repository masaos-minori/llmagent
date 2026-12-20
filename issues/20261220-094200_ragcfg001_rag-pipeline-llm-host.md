# Point the rag pipeline MCP server's LLM endpoint at the agent-llm host it shares with the Agent

## Priority
High

## Summary
`config/rag_pipeline_mcp_server.toml` sends its LLM traffic to a host that does not answer, while
`config/agent.toml` names a different, healthy LLM host, so the deployed rag pipeline MCP server
reports `llm_url: unreachable`, `ready: false`, and its RAG tools are dead at runtime. Align the rag
server's LLM endpoint with the host the Agent already uses, and add the config agreement that lets
the two files drift today.

## Background
- `config/rag_pipeline_mcp_server.toml` declares `llm_url = "http://192.168.11.197:8080"`. (Explicit
  in code)
- `config/agent.toml` declares `llm_url = "http://192.168.11.228:8080"`, set by `5d1610cdb`
  (2026-11-17, "point llm_url at the healthy agent-llm host 192.168.11.228") after a host failure.
  (Explicit in code)
- The `192.168.11.197` value in the rag config originates from `d3e441fa6` (2026-07-05, "update
  llm_url endpoint"); the November migration updated `agent.toml` but not this file. No document or
  deploy script names the `197` host. (Explicit in code for the commits, Verified by search for the
  absence elsewhere)
- `f57033105` (2026-12-19) edited the same rag config for capacity thresholds without touching the
  endpoint. (Explicit in code)

## Problem
Probing the deployed server directly: its `/health` body reports `status: degraded`, `ready: false`,
`dependencies: {"llm_url": "unreachable"}`, and no host on `192.168.11.197:8080` answers, while
`192.168.11.228:8080` answers healthy. (Operationally observed, 2026-12-20) The rag pipeline server
is a required server in `config/agent.toml`, so its tools (`rag_run_pipeline` and siblings) are
unusable in production until its endpoint is corrected.

## Reason for Change
Production currently runs a required MCP server against a dead endpoint, so every RAG tool call fails
at runtime. The two config files encode the same infrastructure dependency independently, and the
last host migration updated only one of them; without an agreement, the next migration produces the
same silent divergence. Whether the `197` host is permanently retired or only down right now changes
the remedy only in confirmation, not in direction: the shared host the Agent uses is the intended
endpoint per `5d1610cdb`.

## Implementation Intent
Treat the Agent's LLM endpoint as the single infrastructure fact and make the rag pipeline server
read the same one rather than restating a second copy. The minimal change is to name the same host
the Agent's LLM client names in `config/rag_pipeline_mcp_server.toml`; the durable change is a config
level agreement so the two cannot drift: the shared-leaf config layer or a contract test that reads
both files and asserts they resolve the same LLM base URL. Do not introduce a new config resolution
mechanism beyond what `scripts/shared/mcp_config.py` already supports (its environment-variable
indirection is the existing pattern for values that must stay aligned).

## Target Files or Areas
- `config/rag_pipeline_mcp_server.toml`
- `config/agent.toml` (the value to match, read only)
- `scripts/shared/mcp_config.py` (config parsing and env indirection, read only)
- `tests/` config-agreement coverage near the existing config-isolation tests
  (`tests/mcp_servers/test_config_isolation_*.py` as the pattern)
- `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` (behavior-level description of the rag server's
  dependencies, if its dependency statement needs the alignment recorded)

## Required Changes
- Set the rag pipeline server's LLM endpoint to the host `config/agent.toml` declares for the Agent's
  LLM client.
- Add a config agreement check asserting the two files resolve the same LLM base URL, so a future
  host migration that updates only one file fails in CI.
- Confirm the corrected endpoint is reachable in production before closing (a live health probe
  against the rag server showing `llm_url` no longer `unreachable` and `ready: true`).

## Constraints
- Do not move any other rag pipeline setting; the capacity values in the same file are owned by
  `f57033105` and are correct as they stand.
- Keep `embed_url` as it is unless the probe shows it also diverges; it already names the same host
  as `agent.toml`'s `memory_embed_url`. (Explicit in code; re-verify against production)
- The agreement check must compare resolved values (after environment-variable indirection), not raw
  literals, so an indirect value is not falsely flagged.
- Config files must not contain secrets; endpoint URLs only. (See `skills/DESIGN.md`, "No secrets in
  output")

## Acceptance Criteria
- The deployed rag pipeline server's `/health` reports `llm_url` reachable and `ready: true` under the
  corrected config. (Manual probe)
- The two config files resolve the same LLM base URL, and the new agreement check fails in CI when
  one file's LLM endpoint is changed alone. (Verified by the new test)
- `rag_run_pipeline` and the sibling RAG tools succeed against the corrected endpoint in a production
  check. (Manual probe; exact tool behavior to be confirmed by the plan)

## Testing Expectations
- Contract test: both configs resolve the same LLM base URL, including the environment-indirection
  case, following the pattern of `tests/mcp_servers/test_config_isolation_*.py`.
- Regression: the rag server's health dependency probe reports the LLM URL reachable under the new
  config (extend the existing rag health tests near `tests/mcp_servers/rag_pipeline/`).
- Existing suites must stay green: `tests/mcp_servers/rag_pipeline/` and the fast validation gates.
- Manual: one production probe of the rag server `/health` after the config is deployed.

## Documentation Impact
If `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` describes the rag server's external dependencies,
record at intent level that the LLM endpoint is shared with the Agent and must resolve to the same
host. Keep it intent-level: intent, boundaries, failure behavior, and an operational note. Do not add
literal host addresses, ports, or config snippets to documentation.

## Out of Scope
- The startup readiness proof mismatch, tracked separately (see Dependencies).
- Any change to the rag pipeline stages, capacity thresholds, or embedding behavior.
- Relocating or decommissioning the `192.168.11.197` host itself; this issue only stops the
  configuration from depending on it.
- Migrating `agent.toml`'s own endpoint.

## Dependencies
- Related to `issues/20261220-094043_mcpready001_shell-readiness-capability-proof.md`: shell is the
  first MCP server the Agent starts, so its readiness fix is investigated first; this issue is what
  keeps the next required server (rag pipeline) healthy. They are independent in content and can be
  planned in parallel.

## Unresolved Questions
- Whether `192.168.11.197:8080` is permanently retired or temporarily down. The November 2026
  `agent.toml` migration and the absence of any `197` reference outside the rag config imply
  retirement, but no document states it. (Needs confirmation)
- Whether the startup poll currently accepts this degraded server through the legacy-body fallback
  (the probe showed the shared contract proves its required capability from the legacy `ready`
  handling despite `ready: false` in the body), or refuses it. This determines whether the runtime
  failure is the whole blast radius or startup also refuses it. (Needs confirmation; relevant to
  scoping, not to the fix direction)
- Whether the deployed production copy of the rag config ever differed from the repository copy at
  deploys before this investigation. (Needs confirmation)

## AI Implementation Instruction
Change only the rag config's LLM endpoint and add the config agreement check; do not touch the rag
pipeline stages or the shared readiness contract. Resolve environment indirection before comparing
values. Run the rag MCP server suite and the fast validation gates, then verify with one production
health probe of the rag server before declaring done. Do not deploy or restart production services
without explicit approval.

## Traceability
- **Workflow phase**: `issue-creator` (filed from a deploy hand-off incident investigation)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-094200
- **Related target files**: `config/rag_pipeline_mcp_server.toml`, `config/agent.toml`,
  `scripts/shared/mcp_config.py`, `tests/mcp_servers/rag_pipeline/`,
  `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`
