# Correct three statements in the MCP and Agent configuration documents

## Priority
Low

## Summary
A review of `docs/22_mcp/` found two inaccurate statements (`mcp_06_03` and `mcp_05_03`), and the same review found one dated statement in `agent_08_04` that is derivable from the registry. Correct them in one documentation change.

## Background
- Review scope: the 39 files of `docs/22_mcp/`. Mechanical checks were clean (`uv run python tools/check_docs_structure.py "docs/22_mcp/*.md"`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py`); every cited path exists; every anchor link resolves; the closed health reason vocabulary of `mcp_06_10` equals `HEALTH_DEGRADED_REASON_CODES` in `scripts/shared/mcp_health_contract.py`; every `server.*` check id named in the docs exists in code (ad hoc scripts of this review, Derived). Tool-level chapters `mcp_04_01`, `mcp_04_02`, `mcp_04_03`, `mcp_04_05`, and the mdq tool surface of `mcp_04_04` were not compared with code line by line.
- Finding 1 (`docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md` line 22): the text says `A required=false subprocess server that fails to start is therefore not reached by that rule, because the subprocess phase aborts first`. `scripts/shared/mcp_config.py` (the `ValueError` at lines 188 to 192) rejects `required = false` together with `startup_mode = "subprocess"` at config load, so no such server can exist; `docs/22_mcp/mcp_06_02_mcpserverconfig-fields-agenttoml-mcp_servers.md` (lines 58 to 59) states the rejection correctly. The two documents do not agree on whether the combination is representable (Explicit in code: `rg -n "required=false is not supported" scripts/shared/mcp_config.py`).
- Finding 2 (`docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` line 63): the startup security validation table is introduced as covering the security-boundary settings of shell-mcp, git-mcp, cicd-mcp, and github-mcp, but `scripts/mcp_servers/git/git_security.py` (lines 177 to 197) also reports `server.read_only_mode` (`not_applicable` when `read_only=true`, otherwise `ok`) and `server.protected_branch_config` (`ok`), and neither is in the table. The shell checks `server.sandbox_contract`, `server.sandbox_option_support`, and `server.sandbox_version_policy` are also absent; the sandbox contract is described in `mcp_05_02` (line 69) and its reason codes in `mcp_06_10`, so only the check ids are missing from the table. `read_only` is a high-impact setting (`mcp_06_08`).
- Finding 3 (`docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` line 73): the sentence `No server is classified non-required in registry/component_mandatoriness.yaml as of 2026-11-10` carries a date; the fact is derivable from the registry (all ten rows of the table at lines 61 to 70 are `required`). A dated snapshot goes stale silently. This file is outside the reviewed folder; it was found while comparing `mcp_06_03` with it.
- Adversarial note for the implementer: `agent_08_04` also states that `ADR-004 Decision Group 7 and INV-09 currently describe behavior no configuration triggers`; keep that statement, only the date wording is in scope.
- Adversarial verification (2026-12-24, issue-to-plan): all three findings are confirmed. Finding 1: `mcp_06_09` and `mcp_06_02` are consistent with the rejection; only `mcp_06_03` line 22 is not. Finding 2 is wider than first stated but the fix stays small: `REQUIRED_CHECK_IDS` in `scripts/shared/security/posture_contract.py` requires 17 check ids that no document names (shell `server.sandbox_contract`, `sandbox_option_support`, `sandbox_version_policy`, `capability_support`; git `read_only_mode`, `protected_branch_config`; cicd `backend_available`; the rag-pipeline, mdq, and web-search checks; and `common.own_config_only` and `common.published_tools`). `mcp_05_03` already says the table is limited to the boundary settings of four servers and that other checks exist, so only the shell and git ids inside that stated scope are a gap; the others are covered by the generic sentence and need no change. Finding 3: the date is the only dated wording in that sentence; the registry file itself carries no date.

## Problem
Two chapters describe behavior or coverage inaccurately, and one statement is a dated snapshot of a registry fact.

## Reason for Change
Low: each error misleads only a reader of that paragraph, but they are cheap to fix.

## Implementation Intent
- `mcp_06_03`: replace the sentence by one that says `McpServerConfig` rejects `required = false` for a subprocess server at config load (ADR-004 Exceptions), so the subprocess start phase never meets a non-required server.
- `mcp_05_03`: add rows for `server.read_only_mode` and `server.protected_branch_config` (git-mcp), and for the three shell sandbox check ids, or state in the sentence after the table that checks which never report `failed` or `warning` are not listed. Decide after re-reading the code; prefer the explicit sentence if it keeps the table a boundary-settings table.
- `agent_08_04`: drop the date and refer to the registry file as the source (for example `No server is classified non-required in registry/component_mandatoriness.yaml`), keeping the rest of the sentence.

## Target Files or Areas
- `docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md`
- `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`
- `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`

## Required Changes
- Apply the three rewordings; re-read each paragraph first and confirm each finding at the time of editing (line numbers are as of the review).

## Constraints
- Documents in English; no file rename; no code change; no ADR change.

## Acceptance Criteria
- `mcp_06_03` no longer implies that a non-required subprocess server can be configured.
- `mcp_05_03` either lists the git-mcp checks or states which checks the table omits and why.
- `agent_08_04` carries no date for the registry classification.
- `uv run python tools/check_docs_structure.py "docs/22_mcp/*.md"`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_consistency.py --domain agent`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
The three files above.

## Out of Scope
- The hard-coded server counts (`10 servers`, `seven servers`) in `mcp_02_02`, `mcp_06_01`, and `mcp_08`: they are accurate today.
- The generated-looking file names of `mcp_06_02` and `mcp_06_03`.
- Other findings tracked by the Agent documentation issue `agentdoc001` (`agent_04_03`, `agent_07_01`, `agent_11_01`).

## Dependencies
- N/A: none (independent of `agentdoc001`, which edits other files of `docs/23_agent/`; if both are planned, apply them in either order because they touch different files).

## Unresolved Questions
- Whether the tool-level chapters of `docs/22_mcp/` agree with the code in detail is 不明; they were not compared.

## AI Implementation Instruction
Edit the three files only. For `mcp_05_03`, re-read `git_security.py` and the shell static helpers before choosing between adding rows and adding the explicit sentence.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-133844
- **Related target files**: `docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`
