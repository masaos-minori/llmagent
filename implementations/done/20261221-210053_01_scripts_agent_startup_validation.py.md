## Goal
- Rewrite the discovery-stage `noqa: BLE001` justification and fatal message in `scripts/agent/startup_validation.py` so both state the fail-closed outcome the pipeline actually enforces (startup aborts, no session created), removing the degraded-session wording (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: no release unit (Plan: one text change validated by the targeted run and gates)

## Assumptions
- Issue Unresolved Question (was a degraded zero-MCP session ever intended?) is resolved as: the shipped fail-closed behavior is intended (ADR-004); the text is aligned to it (Plan Assumptions; owner-confirmation policy: proceed with the recommended proposal).
- Re-verification 2026-12-21 at HEAD `7a742b4be`: the handler text (`except Exception as exc:  # noqa: BLE001 — a broad catch prevents...`, the `msg = f"MCP tool discovery failed: {exc}. No MCP tools will be available this session."` line, and the remediation line) is unchanged at the quoted lines.
- Re-verification: the sibling readiness justification (`:258`, "an unexpected readiness-probe failure must be captured and reported as a pipeline fatal rather than crashing startup outright") and the ADR-004 stage comment block (`:265-271`) are unchanged.

## Design decisions
- Message shape `f"MCP tool discovery failed: {exc}. Startup is aborted; no session is created."` — keeps the leading classification phrase for log grepping, states the actual outcome, keeps the `{exc}` reason (Plan Design).
- Justification shape: "an unexpected discovery-stage error must be captured and converted into a classified pipeline fatal rather than escaping the validation stage unreported" — mirrors the sibling readiness handler's shipped justification so the module's broad catches read with one consistent suppression-governance pattern (Plan Design; `rules/coding.md`).

## Alternatives considered
- Changing the behavior to the degraded session the old text described: rejected — the Issue's Out of Scope and ADR-004 keep the abort as the intended behavior; a degraded session would be a separate design change (Plan Assumptions).

## Implementation
### Target file
`scripts/agent/startup_validation.py`

### Procedure
1. Replace the justification comment on the discovery handler line `except Exception as exc:  # noqa: BLE001 — a broad catch prevents one failing MCP server discovery from aborting the whole startup sequence` with `# noqa: BLE001 — an unexpected discovery-stage error must be captured and converted into a classified pipeline fatal rather than escaping the validation stage unreported` (REQ-002; AC-002).
2. Replace the message line `msg = f"MCP tool discovery failed: {exc}. No MCP tools will be available this session."` with `msg = f"MCP tool discovery failed: {exc}. Startup is aborted; no session is created."` (REQ-001; AC-001).
3. Keep byte-identical: the `pipeline.add_fatal("mcp_tool_discovery", msg, remediation="Check MCP server connectivity and configuration.")` call and its `remediation` kwarg, the whole `try` body, the early-return skip blocks, the ADR-004 stage comment block, and every classification call (REQ-003; AC-003).

### Method
- Two-line text/comment replacement inside one handler; no control-flow, call, or signature change.

### Details
- The new comment keeps the repo's suppression-governance shape (`noqa: BLE001 — <justification>`) required by `rules/coding.md`; `tools/check_skills_references.py` gates the reference (Plan Design validation-quality note).
- No test changes: `tests/agent/test_startup_validation.py:313-341` and `tests/agent/shared/test_startup_validation_pipeline.py` exercise classification and skip semantics with their own fixture strings; no assertion pins the old wording (Plan Background search record).

## Compatibility considerations
- The removed phrase appears nowhere in `docs/`, `tests/`, `tools/`, `rules/`, or `skills/` (whole-tree search record); `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:73` already states the aborting behavior, so no documentation file changes (Plan Documentation Impact).
- The leading classification phrase `MCP tool discovery failed:` is preserved for log-based grepping (Plan Design).
- Text-only edit is size-neutral (15072 B, no baseline entry); `check_module_size.py` applies as a gate but sees no growth.

## Security considerations
- The message embeds `{exc}` (server-side error text) as it already does; no new exposure surface. The new wording removes a promise that could tempt a maintainer to weaken a fail-closed path (Problem statement).

## Rollback considerations
- Revert the single commit; text-only change, no persisted state.

## Validation plan
- `uv run pytest tests/agent/test_startup_validation.py tests/agent/shared/test_startup_validation_pipeline.py -v` — pass unchanged (REQ-004; AC-004).
- `rg -ri "no MCP tools will be available" scripts/` — no match (AC-001).
- `uv run python tools/check_skills_references.py` and `uv run python tools/run_validation_gates.py` (fast) — exit 0 (REQ-004; AC-004).

## Completion criteria
- The handler message states the aborting outcome, the justification names the conversion to a classified pipeline FATAL, the remediation kwarg is byte-identical, the diff is text/comment-only inside the handler and touches only `scripts/agent/startup_validation.py`, the old phrase is absent from `scripts/`, and the targeted tests plus gates exit 0 (AC-001..AC-004).

## Out of Scope
- Any change to whether startup aborts, discovery retry policy, finding severity classification, the MCP server health paths, the pipeline and `_finish_validation_stage`, `scripts/agent/startup.py`, the ADR document, and test assertions (Plan Out of Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-21 21:45 | 2026-12-21 21:46 | `scripts/agent/startup_validation.py`: `noqa: BLE001` justification rewritten to the conversion-to-pipeline-fatal wording; message rewritten to `Startup is aborted; no session is created.`; remediation kwarg and control flow untouched |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-21 21:46 | 2026-12-21 21:48 | `pytest tests/agent/test_startup_validation.py tests/agent/shared/test_startup_validation_pipeline.py`: 55 passed unchanged; `rg -ri "no MCP tools will be available" scripts/`: no match; `check_skills_references.py`: no issues; ruff format/check pass; `run_validation_gates.py` fast: all gates pass |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004
- **Source issue**: `issues/20261220-235028_startuprev002_discovery-fatal-message-drift.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-084953_startuprev002_discovery-fatal-message-drift.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-210053
- **Related target files**: `scripts/agent/startup_validation.py`
