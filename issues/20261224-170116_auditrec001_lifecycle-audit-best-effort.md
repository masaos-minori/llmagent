# Make lifecycle audit records best-effort so an audit Writer outage does not fail non-side-effecting turns

## Priority
Medium

## Summary
Five Agent audit record types that the Agent operations documentation classes as best-effort are written on the fail-closed path in code: a refused append raises `AuditUnavailableError` instead of being counted and reported. Align the code with the documented and approved policy: lifecycle and telemetry records and the audit record of a non-side-effecting approval become best-effort (counted and reported, never a denial), while every record that belongs to a side-effecting operation stays mandatory.

## Background
Found during the ADR consistency review of 2026-12-24 (work instruction 04, ADR-018 and ADR-008). Labels follow `skills/DESIGN.md`; confidence is High for the code facts (read directly) and not runtime-verified.

Maintainer decision of 2026-12-24 (statement in the review session; no name recorded, as in the existing approval records): option A is chosen. Records that only describe the turn or workflow lifecycle, and the approval record of a non-side-effecting call, become best-effort. Records that belong to a side-effecting operation remain mandatory.

Prior decisions this issue builds on:
- Owner decision of 2026-12-04 (option C), recorded in `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` Decision Detail 7: a read-only operation is not audit-required; its record is best-effort, counted, reported, never a denial. The implementation procedure `implementations/done/20261204-112240_15_scripts_agent_tool_audit.py.md` states that the READ `tool_exec` path is "the only approved silent-skip exception". That sentence concerned silent skips of tool records; it did not decide the lifecycle records, which the documentation classes as best-effort. This issue extends the best-effort class to those records and therefore needs an ADR-018 approval-record amendment (see Documentation Impact).

Current behavior (all Explicit in code):
- `append_event` and `append_event_async` default to `mandatory=True` (`scripts/agent/tool_audit.py:253` and `:266`); with `mandatory=False` the refusal is counted and reported by `count_and_report` (`:95`) instead of raised.
- Only `audit_tool_exec` computes the flag: `mandatory = error_type != _ERROR_TYPE_DENIED and is_side_effecting(...)` (`:487`, passed at `:545`). Evidence: `rg -n "mandatory" scripts/agent/tool_audit.py`.
- Five writers use the default `mandatory=True`: `emit_turn_start` (`scripts/agent/audit_event_emitter.py:82`), `audit_approval` (`scripts/agent/tool_audit.py:379`), `audit_workflow_start` (`:402`), `audit_stage_completed` (`:427`), `write_round_exec` (`:580`). Evidence: `rg -n "append_event(_async)?\(" scripts/agent scripts/shared --glob '*.py'`.
- `emit_turn_end` (`scripts/agent/audit_event_emitter.py:149`) also uses the default. Its refusal is caught at `scripts/agent/orchestrator.py:216`, logged as a warning and passed to `on_error`; it is not passed to `count_and_report`, so it is reported but not counted.
- `emit_turn_start` is called inside the `try` of `Orchestrator._execute_turn` (`scripts/agent/orchestrator.py:174`) with no handler for `AuditUnavailableError` around it, so a refused append fails the turn, including a turn that makes no tool call.
- The session-title fallback record (`scripts/agent/commands/session_title.py:68`) is non-blocking by design (`:83` catches the refusal and warns) but is not counted either.

Documentation (Documentation only, unless noted): `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`, section "Mandatory and Best-Effort Records", names the `tool_exec` record of a side-effecting, non-denied call as the only mandatory record and lists `turn_start`, `turn_end`, `workflow_start`, `stage_completed`, `round_exec` and `tool_approval` as best-effort ("counted and reported with one warning"). The same section also says the writers catch nothing "with one approved exception", which does not describe the `turn_end` and session-title handlers above; the section is internally inconsistent as well as inconsistent with the code.

No test pins either behavior: `rg -n "turn_start|stage_completed|workflow_start" tests/agent/test_tool_audit.py` and the turn-level tests contain no assertion on a refused lifecycle append (Needs confirmation by the implementer: re-run the search across `tests/agent` before relying on this).

## Problem
While the Writer is unavailable, the documentation promises that non-side-effecting activity continues with counted and reported audit gaps. The code instead raises on the first lifecycle record, so a plain question-and-answer turn fails at `turn_start`, and a failure of `workflow_start` or `stage_completed` surfaces inside the workflow path. The `turn_end` and session-title refusals are reported but not counted, so the failure counter that the documentation names as the reconciliation point under-counts. Operators reading the documentation expect a degraded-but-running Agent; the code gives a stopped one.

## Reason for Change
The fail-closed rule exists to prevent side-effecting operations without audit evidence (ADR-018 INV-04, Decision Detail 7). That protection is already provided by the mandatory `tool_exec` record. Failing a turn that has no side effect because a lifecycle breadcrumb cannot be written is out of proportion, contradicts the documented policy, and removes the Agent's ability to keep answering during a Writer outage. The maintainer has chosen to resolve the conflict in favor of the documented policy.

## Implementation Intent
Introduce a single rule for when an Agent audit record is mandatory, and apply it at each writer:

- Lifecycle and telemetry records (`turn_start`, `turn_end`, `workflow_start`, `stage_completed`, `round_exec`) are best-effort: append with `mandatory=False`, so a refusal is counted and reported through `count_and_report` and never raised.
- `tool_approval` follows the operation it approves: mandatory when the operation is audit-required, best-effort otherwise. The operation type is already computed in `audit_approval` through `classify_operation_type`; reuse the same decision expression that `audit_tool_exec` uses (`is_side_effecting` and not denied) instead of a second rule.
- The session-title fallback record stays non-blocking and is routed through the same counted path, so its refusals are counted.
- The mandatory `tool_exec` path and its fail-closed behavior do not change.

Keep the change local to the Agent writers; no change to the Writer, the IPC protocol, or the MCP-side emitters.

## Target Files or Areas
- `scripts/agent/tool_audit.py` (`audit_approval`, `audit_workflow_start`, `audit_stage_completed`, `write_round_exec`, the shared append helpers)
- `scripts/agent/audit_event_emitter.py` (`emit_turn_start`, `emit_turn_end`)
- `scripts/agent/orchestrator.py` (the `turn_end` handler around line 216; simplify only if it becomes unreachable)
- `scripts/agent/commands/session_title.py` (the fallback record)
- `scripts/agent/workflow_engine_adapter.py` (call sites of `audit_workflow_start` at about line 348 and `audit_stage_completed` at about line 489)
- `tests/agent/test_tool_audit.py` and the orchestrator and adapter test modules
- `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` (approval-record amendment only; see Constraints)
- `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`

## Required Changes
- Pass `mandatory=False` at the five lifecycle and telemetry writers, and for `turn_end`, so a refused append is counted and reported and not raised.
- Make `audit_approval` choose `mandatory` with the same expression as `audit_tool_exec`, via a shared helper rather than a copied condition.
- Route the session-title fallback record through the counted path.
- Remove or simplify an exception handler only when the change makes it unreachable; keep behavior of every other failure (validation errors, programming errors) unchanged.
- Add the tests listed under Testing Expectations before changing the code (the new tests must fail first).
- Correct the "Mandatory and Best-Effort Records" section so that it states one rule consistently, including the single mandatory class and the lifecycle exceptions.
- Add a `Current Decision Approval (amendment)` entry to ADR-018 recording the maintainer decision of 2026-12-24 and its scope (Decision Detail 7 and INV-04 read as: audit-required means a record that belongs to a side-effecting operation).

## Constraints
- Safety: a side-effecting, non-denied operation must still be refused when its `tool_exec` record cannot be written (ADR-018 INV-04); no relaxation of that path.
- The counted-failure source must stay reconciled with the fail-closed decision (`_audit_failure_count` and `count_and_report` in `scripts/agent/tool_audit.py`): every best-effort refusal is counted exactly once and produces one warning, never a silent skip and never a reported success.
- ADR-018 is Accepted; its decision text changes only through the approval-record amendment above, not by editing the Decision Details without a recorded approval.
- Python 3.14, repository coding rules (`rules/coding.md`) and the import-layer contract apply; `audit_store` remains a leaf package.

## Acceptance Criteria
- With the audit client unavailable, a turn that makes no side-effecting call completes; `turn_start`, `workflow_start`, `stage_completed`, `round_exec` and `turn_end` refusals each increase `audit_failure_count()` by one and log one warning.
- With the audit client unavailable, a side-effecting, non-denied tool call is still refused with `AuditUnavailableError` and treated as denied.
- `tool_approval` is mandatory for an audit-required operation and best-effort for a read-only one, decided by the same helper as `tool_exec`.
- A session-title fallback refusal is counted and does not interrupt the session.
- `turn_end` refusals are counted (previously only logged).
- `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` states one consistent rule and matches the code; ADR-018 carries the amendment record.
- `uv run python tools/run_validation_gates.py` reports no Fail.

## Testing Expectations
- Unit tests (written first, observed failing): for each of the five lifecycle writers plus `turn_end`, a refused append does not raise and increments the counter once; for `audit_approval`, parametrize read-only versus side-effecting and approved versus denied.
- Regression test: a side-effecting `tool_exec` append refusal still raises `AuditUnavailableError` (existing assertions in `tests/agent/test_tool_audit.py` must keep passing unchanged).
- Orchestrator-level test: with a client that refuses every append, a no-tool turn returns its answer; with a side-effecting tool call in the turn, the call is denied.
- Run `uv run pytest tests/agent tests/audit_store tests/mcp_servers -q -k audit`, then `uv run mypy` and `uv run ruff check` on the changed files, and `uv run python tools/run_validation_gates.py` (also required by `AGENTS.md` Global Rule 9 because `docs/` changes).
- Manual verification is not required; the host cannot reach an LLM, so the turn-level behavior is verified with test doubles only.

## Documentation Impact
Yes. Update `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` ("Mandatory and Best-Effort Records") to a single consistent statement of which records are mandatory and which are best-effort, and what a refusal does in each case (intent, boundary, failure behavior). Record the 2026-12-24 maintainer decision in the ADR-018 approval record (amendment entry, no change to the existing Decision Details beyond what the approval states). Do not copy file lists or call-site tables into the documents (`skills/DESIGN.md` "Avoid implementation-reference duplication").

## Out of Scope
- The Audit Writer, the IPC protocol, capacity handling, and the maintenance commands.
- MCP-side audit emitters (`scripts/mcp_servers/`), which have their own counted-failure policy.
- Distinguishing a persisted, rejected, or unknown append after a lost acknowledgement (`issues/done/20261211-103015_auditack001_audit-append-uncertainty.md`).
- Changing which tools are side-effecting or the `classify_operation_type` rules.
- Adding new audit event types or changing event content.

## Dependencies
- Builds on `issues/done/20261211-103015_auditack001_audit-append-uncertainty.md` (completed; no ordering constraint) and the audit emission migration recorded in `plans/done/20261203-092459_auditsql003_audit-emission-migration.md`.
- Open issues and plans touching the same files: none found. Evidence: `rg -l -F -e "tool_audit.py" -e "audit_event_emitter" issues plans` returned only archived items under `issues/done/`.

## Unresolved Questions
- `tool_approval` of a denied side-effecting call: the stated default mirrors `audit_tool_exec` (denied calls are best-effort), but the maintainer's wording named only the read-only case. Needs confirmation: whether a denied side-effecting approval record should stay mandatory. 不明.
- How a refused `stage_completed` or `workflow_start` append currently propagates through the workflow engine (stage failure, retry, or turn failure) was not traced. Needs confirmation by the implementer before writing the regression tests.
- Whether any test already pins the current fail-closed behavior of a lifecycle record. A search of `tests/agent/test_tool_audit.py` found none; the rest of `tests/agent` was not searched exhaustively. Needs confirmation.
- Whether the orchestrator `turn_end` handler becomes unreachable after the change and can be removed, or must remain for other raise paths. Needs confirmation.

## AI Implementation Instruction
Follow `rules/coding.md` and `rules/toolchain.md`; load `python-test-and-fix` for the tests-first step. Write the failing tests first, then change the five writers and `emit_turn_end` to the best-effort path with the smallest edit, reuse a single helper for the mandatory decision, and leave the mandatory `tool_exec` path untouched. Do not refactor unrelated audit code, the Writer, or MCP emitters (`AGENTS.md` Global Rule 5). Edit ADR-018 only by adding the approval-record amendment; write docs in English and without file lists or per-call-site tables. Stop and ask if the stage or workflow propagation trace shows that a best-effort lifecycle record changes workflow retry behavior.

## Traceability
- **Workflow phase**: `issue-creator` (from the ADR consistency review of 2026-12-24, work instruction 04)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-170116
- **Related target files**: `scripts/agent/tool_audit.py`, `scripts/agent/audit_event_emitter.py`, `scripts/agent/orchestrator.py`, `scripts/agent/commands/session_title.py`, `scripts/agent/workflow_engine_adapter.py`, `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md`, `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`
