# refactor(shell-mcp): align dry-run planning and public input schema with applied execution

## Priority
Medium

## Summary
Make `dry_run` preview use the same validated execution plan as applied execution, so a preview-approved request cannot be denied later by policy, and generate the published `shell_run` input schema from the request model that validates runtime calls so bounds and required fields cannot drift. Work package 4 of 6 of the Shell MCP consolidation.

## Background
Evidence (Explicit in code, verified against master on 2026-12-02):
- Preview in `ShellService` builds a text such as "Would execute: ... (cwd: ...)" from the request fields and does not create a subprocess; it does not show that the same normalized command, resolved executable, CWD, environment keys, and effective limits would pass applied execution. When no CWD is given the preview prints a placeholder.
- The `inputSchema` of `shell_run` in `scripts/mcp_servers/shell/shell_tools.py` is a hand-written dictionary. It declares `command` as required, omits the numeric bounds that `ShellRunRequest` enforces (`timeout_sec`, `max_output_kb`), and describes `timeout_sec` as bounded by server configuration.
- The tool metadata sets `preview_capability="dry_run"` and the tool is write-classified.
- `issues/done/20261117-224613_shellarg001_shellserver-allowlist-ignores-arguments.md` is archived and does not overlap.

Needs confirmation: how the Agent approval preview consumes the preview text, and whether the MCP discovery validator already compares schemas.

## Problem
A request can obtain a successful approval preview and fail later during dispatch, because preview skips executable resolution, CWD validation, environment policy, and effective limit clamping. The published schema is maintained separately from the Pydantic model, so bounds and required fields can drift, especially after command-input consolidation in issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md.

## Reason for Change
Approval is only meaningful when the previewed plan is the executed plan. This issue depends on the single validated plan from issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md and is Medium because it removes a usability and trust defect rather than a bypass: applied execution still enforces the policy.

## Implementation Intent
- One validated execution plan used by preview and applied execution; preview skips only process creation, the dedup terminal state, and side effects.
- Generate `inputSchema` from the request model's JSON schema, apply the MCP-compatible shape transformation if required, and merge runtime tool metadata separately.

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_models.py`, `shell_service.py`, `shell_tools.py`
- Agent approval-preview integration and its tests; MCP discovery schema tests and validator (exact files `Unknown`)
- Tool schema transformation helper and source documentation generator (locations `Unknown`)

## Required Changes
- Run command normalization and argument validation during preview; resolve and validate the executable and CWD during preview.
- Validate the environment key policy without displaying values; clamp and display the effective timeout, output, memory, sandbox, identity, and resource policies; mask sensitive values before rendering.
- Skip only process creation, dedup terminal state, and side effects.
- Generate `inputSchema` from `ShellRunRequest.model_json_schema()` with the MCP-compatible transformation; merge runtime tool metadata separately from the input schema.
- Add tests comparing the `/v1/tools` schema with the request model; regenerate source documentation from the same schema.

## Constraints
- Preview must cause no process, network, filesystem, or durable dedup side effect.
- Preview must not display environment values or other secrets.
- Do not weaken applied-execution validation to make the two match; the plan is shared.
- Generated documentation is regenerated from its source, never hand-edited.

## Acceptance Criteria
- A preview-approved request passes the same policy checks as applied execution, and a request denied on apply is denied in preview.
- Preview causes no process, network, filesystem, or durable dedup side effect.
- Published bounds and required fields equal the runtime validation.
- Generated documentation matches the public schema.

## Testing Expectations
- Preview-versus-apply parity tests over allowed and denied requests (command, executable, CWD, environment key, limits); a no-side-effect test (no process created, no dedup row written).
- A schema comparison test between `/v1/tools` and the request model; Agent approval-preview tests; documentation generator drift check; full validation per `rules/toolchain.md`.

## Documentation Impact
Update the shell tool documentation source (preview semantics, what preview does and does not execute, the schema source of truth) and regenerate the aggregate documents through the generator.

## Out of Scope
- Changing the policy itself (issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md).
- Outcome and error-code contract (issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md).
- Other MCP servers' schemas.

## Dependencies
- Depends on issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md.
- Blocks issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md.
- Re-verify the Agent approval-preview integration after `issues/20261201-182228_auditsql003_audit-emission-migration.md` changes approval events.

## Unresolved Questions
- 不明: the MCP-compatible transformation required from the Pydantic JSON schema (references, `anyOf` for the optional list), if any.
- 不明: whether the Agent approval preview parses the preview text or only displays it.
- 不明: which module generates the source documentation for the tool schema.

## AI Implementation Instruction
- Reuse the plan from issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md; do not add a second validation path for preview.
- Do not hand-edit generated documentation.
- Stop and report if the single validated plan does not exist yet.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-145118
- **Related target files**: `scripts/mcp_servers/shell/shell_models.py`, `scripts/mcp_servers/shell/shell_service.py`, `scripts/mcp_servers/shell/shell_tools.py`
