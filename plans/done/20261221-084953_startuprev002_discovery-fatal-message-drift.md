## Goal
- Rewrite the MCP tool discovery stage's unexpected-exception fatal message and its broad-catch justification in `scripts/agent/startup_validation.py` so both state the fail-closed outcome the pipeline actually enforces (startup aborts), removing text that promises a degraded-but-live session.

## Priority
Medium

## Scope
- **In-Scope**: the discovery-stage handler in `scripts/agent/startup_validation.py` — the message string at `:289` and the `noqa: BLE001` justification comment at `:288`
- **Out-of-Scope**: any change to whether startup aborts (Issue Out of Scope; ADR-004 decision unchanged); discovery retry policy; the severity classification of individual discovery findings; the MCP server health paths; the pipeline and `_finish_validation_stage`; test assertions (search record shows none pins the old wording)
- **Dependencies**: N/A: none (ADR-004 is a contract reference, not an ordering dependency)

## Background
- Fact (HEAD `6177a79e2`, verified 2026-12-21): `scripts/agent/startup_validation.py:288-294` — the discovery-stage handler reads `except Exception as exc:  # noqa: BLE001 — a broad catch prevents one failing MCP server discovery from aborting the whole startup sequence` (the justification claims a non-aborting catch), builds `msg = f"MCP tool discovery failed: {exc}. No MCP tools will be available this session."` (promises a degraded session), and records it through `pipeline.add_fatal("mcp_tool_discovery", msg, remediation="Check MCP server connectivity and configuration.")`.
- Fact: the code that runs after the handler contradicts both statements. The same stage block comments state the fail-fast rule (`:265-271`, "ADR-004 Decision #14: a FATAL discovery finding always routes through pipeline.add_fatal() unconditionally ... Discovery fails closed"), `:296-298` returns early on any tool-discovery FATAL, and `StartupOrchestrator._finish_validation_stage` (`scripts/agent/startup.py:192-204`) displays outcomes and aborts when `pipeline.has_fatal` (the abort path continues into rollback). The sibling readiness handler at `:258-259` shows the repo's consistent justification shape: "an unexpected readiness-probe failure must be captured and reported as a pipeline fatal rather than crashing startup outright".
- Fact (test search): no test anywhere asserts the old phrases — a whole-tree search of "no MCP tools will be available" (case-insensitive) matches only `scripts/agent/startup_validation.py:289`, and `tests/agent/test_startup_validation.py:313-341` (`TestToolDiscoveryFatalSkipsRagCheck`) exercises discovery findings built from its own fixture text (`message="tool discovery failed"`) and asserts outcome existence/classification, not the handler's wording. `tests/agent/shared/test_startup_validation_pipeline.py` pins fatal aggregation semantics with its own strings. So the Issue's conditional test-update clause is not triggered and no new test is required (Issue Testing Expectations).
- Fact (docs search): `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:73` already describes the correct behavior — "an unexpected discovery exception is FATAL and aborts startup" — and the docs contain no degraded-session wording for MCP discovery, so the Issue's conditional documentation clause is not triggered.
- Fact: the phrase appears nowhere in `docs/`, `tests/`, `tools/`, `rules/`, or `skills/` (whole-tree search record above); `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` holds the fail-fast decision this Plan aligns the text with and is read-only here.
- Size record: `scripts/agent/startup_validation.py` is 15072 B with no entry in `tools/check_module_size_baseline.txt` (default ceiling 32768 B); a text-only edit is size-neutral.

- Re-verification (2026-12-21, HEAD `7a742b4be`, adversarial pass): the handler text at `startup_validation.py:288-289` and the remediation line are unchanged at the quoted lines.
## Problem
One handler contains two statements contradicted by the code that runs after it: the fatal message promises a session that continues with no MCP tools, and the suppression justification claims the catch prevents an abort, while the pipeline aborts startup with rollback on that fatal. A maintainer trusting the justification could "restore" the described behavior and weaken a fail-closed path; an operator reading the message expects a session that never starts.

## Reason for Change
The contradiction sits on a security-relevant fail-closed path directly beside the comment that states the ADR-004 fail-fast rule (Issue Reason for Change); it is a live misreading risk, not historical drift.

## Implementation Intent
Keep the shipped fail-closed behavior as the intended one (ADR-004) and make the text say so: the message states that startup is aborted and no session is created, and the justification states that the broad catch converts an unexpected discovery error into a classified pipeline FATAL instead of letting it escape the validation stage unreported. Text and comment changes only; the remediation line stays.

## Requirements
- `REQ-001`: The handler's fatal message states the actual outcome — startup aborts, no session is created — in English, without secrets or production paths, and the remediation line `Check MCP server connectivity and configuration.` is kept unchanged (Issue Required Changes and Constraints).
- `REQ-002`: The `noqa: BLE001` justification is rewritten to describe the conversion of an unexpected discovery error into a classified pipeline FATAL rather than a non-aborting continuation, keeping the suppression-governance format required by `rules/coding.md`.
- `REQ-003`: No behavior changes: the fatal/warning classification, the pipeline, `_finish_validation_stage`, the early-return skips, and the stage's ADR-004 comment block are untouched (Issue AI Implementation Instruction and Out of Scope); after the change no text in the module claims a degraded-but-live MCP discovery outcome.
- `REQ-004`: After the change, `rg` for the old "no MCP tools will be available this session" phrasing returns no match in `scripts/`, the targeted startup-validation tests pass unchanged, and `uv run python tools/check_skills_references.py` plus the fast validation gates report no finding (Issue Acceptance Criteria).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Modify the discovery-stage handler text only: rewrite the `:289` message to state the aborting outcome and the `:288` `noqa: BLE001` justification to describe the conversion to a pipeline FATAL; keep the remediation line and all control flow | The handler's message and justification contradict the fail-closed path that runs after them | REQ-001, REQ-002, REQ-003, REQ-004; AC-001..AC-004 | Handler `:288-294`, stage fail-fast comment `:265-271`, abort path `startup.py:192-204`, sibling justification `:258` — all quoted in Background; 15072 B, no baseline entry (checked in Step 3) | `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup.py` | `:192-204` `_finish_validation_stage` — proves the fatal terminates startup, the fact the new text must state | REQ-001, REQ-003 |
| `tests/agent/test_startup_validation.py` | `:313-341` confirms assertions pin classification, not the removed wording (read to confirm nothing breaks) | REQ-004 |
| `tests/agent/shared/test_startup_validation_pipeline.py` | fatal-aggregation semantics the unchanged pipeline contract relies on | REQ-004 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | the fail-fast decision the wording must match; read-only | REQ-003 |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | `:73` already states the aborting behavior; the Issue's conditional doc check against it | Documentation Impact |

## Acceptance Criteria
- `AC-001` (REQ-001): the handler message states that startup aborts and no session is created; the remediation kwarg is byte-identical; `rg -ri "no MCP tools will be available" scripts/` returns no match.
- `AC-002` (REQ-002): the justification names the conversion to a classified pipeline FATAL (no claim of preventing an abort); the `noqa: BLE001` suppression keeps its governance-shaped justification and lint passes.
- `AC-003` (REQ-003): the diff is text/comment-only inside the handler (no change to classification calls, pipeline, or early returns) and touches only `scripts/agent/startup_validation.py`.
- `AC-004` (REQ-004): `uv run pytest tests/agent/test_startup_validation.py tests/agent/shared/test_startup_validation_pipeline.py -v` passes unchanged; `uv run python tools/check_skills_references.py` and `uv run python tools/run_validation_gates.py` (fast) exit `0`.

## Tests
- No new tests (Issue Testing Expectations: a text-only change needs no new test; the search record shows no assertion pinned the old wording).
- Regression: `tests/agent/test_startup_validation.py` (including `TestToolDiscoveryFatalSkipsRagCheck`) and `tests/agent/shared/test_startup_validation_pipeline.py` pass unchanged (`REQ-004`).
- Targeted run plus fast gates: `uv run pytest tests/agent/test_startup_validation.py tests/agent/shared/test_startup_validation_pipeline.py -v`, then `uv run python tools/check_skills_references.py`, then `uv run python tools/run_validation_gates.py` (fast mode).

## Documentation Impact
N/A: no doc requires updating. The Issue's conditional applies only if `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` repeats the degraded-session wording; the Background search record shows it already states the aborting behavior (`:73`), and no other docs, rules, skills, or tools file contains the removed phrase.

## Assumptions
- Issue Unresolved Question (was a degraded zero-MCP session ever intended?) is resolved per the Issue's own Implementation Intent and the memo's owner-decision instruction: the current fail-closed behavior is treated as intended (ADR-004), and the text is aligned to it. If a degraded session is ever desired, that is a design change against ADR-004 to be filed separately, not implemented here.
- The new message states the outcome in operator terms ("startup is aborted; no session is created") rather than quoting the pipeline mechanism, keeping it free of secrets and production paths per the Issue Constraint.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | No blocking unknown remains: the Issue's design-intent question is resolved as an owner decision recorded in Assumptions | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Modify | TODO: author judgment | TODO | TODO | TODO |

## Design
Path A classification: a single-file text/comment change on an already-tested fail-closed path, with no control-flow decision left open; the only judgment (how to phrase the outcome) is constrained by ADR-004 and the Issue's wording rules.

- Message shape: `f"MCP tool discovery failed: {exc}. Startup is aborted; no session is created."` — preserves the leading classification phrase (useful for log grepping), states the actual outcome, and keeps the `{exc}` reason the operator needs; the remediation kwarg is untouched (Issue Required Changes).
- Justification shape for the `noqa: BLE001` comment: "an unexpected discovery-stage error must be captured and converted into a classified pipeline fatal rather than escaping the validation stage unreported" — this mirrors the sibling readiness handler's shipped justification (`scripts/agent/startup_validation.py:258`) so the module's three broad catches read with one consistent suppression-governance pattern (`rules/coding.md`).
- Why no test changes: assertions exercise classification and skip semantics with their own fixture strings (Background search record); keeping the leading "MCP tool discovery failed:" phrase stable also preserves the shape any log-based grep workflows rely on, and the removed sentence has zero references repo-wide.
- Predictable fallout check (Step 3): the removed phrase appears nowhere outside the handler (whole-tree search); docs already state the correct behavior; tool inventory and generated blocks `not affected`; `check_skills_references.py` is named by the Issue's acceptance criteria as the gate for the justification's `rules/coding.md` reference; no Frozen Plan targets this file (checked before writing this row order).
- Validation quality baseline: unit — the existing classification tests unchanged; integration — none added; production — none needed (text-only; deployment follows the standard `deploy/deploy.sh` rsync of `scripts/`).

## Implementation steps
1. **Phase 1: Handler text rewrite**
   - [ ] Rewrite the `:289` message to state the aborting outcome and the `:288` justification to describe the conversion to a classified pipeline FATAL, keeping the remediation line and control flow (`REQ-001`, `REQ-002`, `REQ-003`; File Path `scripts/agent/startup_validation.py`)
2. **Phase 2: Verification**
   - [ ] Run the targeted tests, `uv run python tools/check_skills_references.py`, `rg` for the old phrasing, and the fast gates (`REQ-004`, `AC-001..AC-004`; verification)

### Release units
N/A: no release unit (one text change validated by the targeted run and gates)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/startup_validation.py` | Regression, classification/skip semantics | `uv run pytest tests/agent/test_startup_validation.py tests/agent/shared/test_startup_validation_pipeline.py -v` | Pass unchanged |
| `scripts/agent/startup_validation.py` | Text contract | `rg -ri "no MCP tools will be available" scripts/` | No match |
| Changed files | Gates | `uv run python tools/check_skills_references.py`; `uv run python tools/run_validation_gates.py` | Exit `0` |

## Risks
- **Risk**: a maintainer later reads the new "aborts" wording as a bug and reintroduces a degraded path → **Mitigation**: the justification now names the classification conversion, the stage comment block (`:265-271`) already states the ADR-004 rule, and the pipeline tests pin the abort semantics.
- **Risk**: a hidden consumer greps the old sentence (log parsers) → **Mitigation**: the whole-tree search shows no reference in the repository; the leading classification phrase is preserved so generic grepping still matches.
- **Risk**: wording drifts from ADR-004 language → **Mitigation**: the new text restates only the outcome (abort, no session), which is the ADR's decision, and ADR-004 itself is not edited (Issue Constraint).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Handler text rewrite | Completed | — | 20261221-211521 |  |
| 2 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-210053_01_scripts_agent_startup_validation.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-235028_startuprev002_discovery-fatal-message-drift.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-084953
- **Evidence revision**: 7a742b4be3288f7ebb170dc145557e930b2f0f0c
- **Related target files**: `scripts/agent/startup_validation.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (message states startup aborts, no session; remediation kept) and Constraints (English, no secrets) | `scripts/agent/startup_validation.py` | 1 | AC-001, AC-002, AC-003, AC-004 | `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (justification describes conversion to a fatal) and Constraints (suppression governance format) | `scripts/agent/startup_validation.py` | 1 | AC-001, AC-002, AC-003, AC-004 | `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |
| REQ-003 | Issue Implementation Intent (no control-flow change) and AI Implementation Instruction (classification, pipeline, _finish_validation_stage untouched) | `scripts/agent/startup_validation.py` | 1 | AC-001, AC-002, AC-003, AC-004 | `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria and Testing Expectations (rg clean, targeted tests, check_skills_references, fast gates) | `scripts/agent/startup_validation.py` | 1 | AC-001, AC-002, AC-003, AC-004 | `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-210053 -->
