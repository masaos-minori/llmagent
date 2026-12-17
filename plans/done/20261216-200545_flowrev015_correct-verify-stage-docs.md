## Goal
- Make three agent documents and one code comment state what the code does: the `verify` stage is a required-but-empty hook (`verify_fn` returns `None`), and turn-end work belongs to the Orchestrator's `_execute_turn` bracket.

## Priority
High

## Scope
- **In-Scope**: Reword the `verify` row of the stage table in `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`; move the turn-end attribution and fix the `plan_fn`/`verify_fn` sentence in `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`; add one clause to the summary in `docs/23_agent/agent_02_runtime-architecture.md`; replace the stale `workflow_loader.py:49` reference in the comment of `scripts/agent/workflow_engine_adapter.py`.
- **Out-of-Scope**: Implementing verification in `verify_fn`; removing `verify` from `_REQUIRED_STAGES` or `config/workflows/default.json`; changing the retry loop or `retryable` defaults; editing the ADR; the stale lazy-import claim in `services/workflow_schema.py` (sibling item flowrev016); the `plan` row wording of the stage table (see UNK-02).
- **Dependencies**: Sequencing only, no hard wait: the sibling item flowrev016 (drop-stale-import-claim) also corrects a stale claim about `workflow_loader`; the two land in either order, and the owner may land them together or in sequence to keep the docs consistent. No other Issue or Plan is named by the Issue.

## Background
- `scripts/agent/workflow_engine_adapter.py` defines `verify_fn` inside `_run_turn_entry`'s caller as an explicit no-op returning `None` (lines 169-172). The engine runs `plan`, `execute`, `verify` in sequence; the stage exists because `scripts/agent/workflow/workflow_loader.py` `_REQUIRED_STAGES = {"plan", "execute", "verify"}` (line 58) is enforced at load time (lines 133-137).
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:110` says `verify` is "LLM verifies execution results", while its own section at lines 119-123 says the stage runs only because the engine signature requires it and `turn_end` is emitted by the bracket, not by the stage.
- `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:77` labels the turn-end step `[Within WorkflowEngine's verify stage]`, yet line 78 says "(same _execute_turn bracket)"; line 84 says "`plan_fn` and `verify_fn` cover turn start and end".
- The ADR `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` (line 66, line 223) only states the state sequence and that a task completes after its `verify` stage runs; it does not claim LLM verification.

## Problem
- A maintainer who trusts `agent_03_03:110` may add an LLM call to `verify_fn`, changing turn cost, latency, and the retry semantics of a stage configured `retryable: false`, `timeout_sec: 10`. The overview page also tells readers that turn-end work is part of the stage, contradicting the bracket ownership that the code and `agent_03_03:121-123` state. The adapter comment cites `workflow_loader.py:49`, which is the `_StageJson.retryable` field, not `_REQUIRED_STAGES`.

## Reason for Change
- The false claim sits on the mandatory-turn pipeline page that `agent_02_runtime-architecture.md:46` points to, and the stale comment line reference keeps misleading readers after the docs are fixed.

## Implementation Intent
- Reword to match code and say plainly that `verify` is a required-but-empty hook, phrased as behavior ("no verification work runs in this stage today") rather than a code walkthrough, so `check_docs_content_policy.py` stays green.
- Corrected understanding (replaces the Issue's stale claim): `plan_fn` is ALSO a no-op in the code (`async def plan_fn(): return None`, `scripts/agent/workflow_engine_adapter.py:143-144`) and `agent_03_01:45` already says "plan_fn does nothing". The Issue's suggested wording "`plan_fn` performs the once-per-turn bookkeeping" is therefore wrong and MUST NOT be written. The corrected `agent_03_01:84` sentence says that the once-per-turn entry step (steps 2-4) runs before the engine, that `plan_fn` and `verify_fn` are currently placeholder callbacks that do no work, and that turn-end work belongs to the `_execute_turn` bracket.
- Adapter comment: state the rule without a line number, naming `_REQUIRED_STAGES` in `workflow_loader.py` so it cannot go stale again.

## Requirements
- `REQ-001`: The `verify` row of the stage table in `agent_03_03` states that the adapter supplies an empty callback, the stage exists because the definition validator requires all three stage ids, and no verification work runs there today; the "Mandatory: Yes" cell is kept. The "Turn-End and Teardown Ownership" section and the table state the same rule.
- `REQ-002`: `agent_03_01` attributes the turn-end step to the `_execute_turn` bracket instead of the verify stage, and its `plan_fn`/`verify_fn` sentence names what each callback does (both are placeholders that do no work; turn-end work belongs to the bracket).
- `REQ-003`: `agent_02_runtime-architecture.md:46` adds one clause so the summary does not imply the three stages do equal work.
- `REQ-004`: The comment in `scripts/agent/workflow_engine_adapter.py` no longer cites `workflow_loader.py:49` and points at `_REQUIRED_STAGES` in `workflow_loader.py` without a line number; `verify_fn`'s body is unchanged.
- `REQ-005`: No behavior, `_REQUIRED_STAGES`, `config/workflows/default.json`, ADR text, or retry-semantics sentence (`agent_03_03:129`) changes, and all doc gates and the workflow tests stay green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Modify the comment at lines 170-171 only: drop `workflow_loader.py:49`, name `_REQUIRED_STAGES` in `workflow_loader.py` | The comment cites the `_StageJson.retryable` field line instead of the requirement it explains | REQ-004 / AC-4 | `verify_fn` at line 169-172 is `return None`; `scripts/agent/workflow/workflow_loader.py:49` is `retryable: bool` and `_REQUIRED_STAGES` is at line 58 (checked in Step 3) | `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_workflow_loader.py` | Verified |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify the `verify` row (line 110) of the stage table and align the opening sentence of "Turn-End and Teardown Ownership" (line 121) | Line 110 says "LLM verifies execution results", contradicting lines 121-123 | REQ-001, REQ-005 / AC-1, AC-5 | Line 110 holds the false row; lines 121-123 hold the correct rule; line 129 retry sentence matches `config/workflows/default.json` `retryable: false` (checked in Step 3) | `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Modify the step 6 annotation (line 77) and the `plan_fn`/`verify_fn` sentence (line 84) | Line 77 places turn end in the verify stage; line 84 says the callbacks cover turn start and end; line 45 already says `plan_fn` does nothing | REQ-002 / AC-2 | Lines 45, 77, 78, 84 read in Step 3; `plan_fn` returns `None` at `scripts/agent/workflow_engine_adapter.py:143-144` (checked in Step 3) | `tests/agent/workflow/test_no_workflow_bypass.py` | Verified |
| `docs/23_agent/agent_02_runtime-architecture.md` | Add one clause to line 46 | The summary implies the three stages do equal work | REQ-003 / AC-3 | Line 46 reads "executes the plan/execute/verify stages via the workflow engine" (checked in Step 3) | N/A: documentation row, covered by the doc gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/workflow_loader.py` | Source of `_REQUIRED_STAGES` (line 58) and the required-stages check (lines 133-137) that the comment and docs describe | REQ-001, REQ-004 |
| `config/workflows/default.json` | Confirms `verify` is `retryable: false`, `timeout_sec: 10` | REQ-001, REQ-005 |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | ADR constraint check: lines 66 and 223 do not describe LLM verification | REQ-005 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg "LLM verifies execution results" docs` returns no match, and the stage table and the "Turn-End and Teardown Ownership" section of `agent_03_03` state the same rule about `verify`; the "Mandatory: Yes" cell and the table row remain.
- `AC-2` (REQ-002): `rg "Within WorkflowEngine's verify stage" docs` returns no match, step 6 of `agent_03_01` is attributed to the `_execute_turn` bracket, and the `plan_fn`/`verify_fn` sentence no longer says they cover turn start and end.
- `AC-3` (REQ-003): `agent_02_runtime-architecture.md` line 46 carries a clause noting that `verify` is a required stage with no work of its own today.
- `AC-4` (REQ-004): `rg "workflow_loader.py:49" scripts` returns no match, and `git diff` of `scripts/agent/workflow_engine_adapter.py` touches only comment lines.
- `AC-5` (REQ-005): the doc gates pass (`check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_consistency.py --domain agent`, `check_docs_japanese.py`), `uv run pytest tests/agent/workflow` passes, and `git diff` shows no change to `verify_fn`'s body, `_REQUIRED_STAGES`, `config/workflows/default.json`, or the ADR.

## Tests
- No new tests: this is a documentation and comment change (REQ-001 to REQ-004). Run the existing `uv run pytest tests/agent/workflow` (REQ-005) to confirm the stage loop that the docs describe is unchanged; `tests/agent/workflow/test_workflow_engine.py` and `tests/agent/workflow/test_no_workflow_bypass.py` pin it. No test pins the edited doc phrases or the comment text (`rg` over `tests/` found none, checked in Step 3).

## Documentation Impact
- Yes: REQ-001, REQ-002, REQ-003 are the documentation change, in the Agent domain docs named in `Implementation Target Files` (located through `docs/00_index.md` "Document References by Task"). After the adapter comment edit, re-check generated reference summaries with `uv run python tools/generate_reference_table.py --check`; `rg "verifies" docs` found no other instance during Step 3.

## Assumptions
- A-1: `verify` is documented as a required-but-empty hook, with no dated statement that verification was "dropped" and no "not implemented yet" promise, because the Issue's AI Implementation Instruction directs aligning the docs to the no-op and the owner's intent is not recorded. Falsifiable: if the owner states that verification is planned, the wording gains "reserved for a future verification step".
- A-2: `plan_fn` is also documented as a placeholder in the `agent_03_01:84` sentence, because the code (`return None`) and `agent_03_01:45` agree; the Issue's "plan_fn performs the once-per-turn bookkeeping" is treated as stale. Falsifiable by reading `scripts/agent/workflow_engine_adapter.py:143-144`.
- A-3: The adapter comment drops the line number and names `_REQUIRED_STAGES` (the Issue's allowed option "state the rule without a line number"). Falsifiable: `rg "workflow_loader.py:49" scripts` returns no match and the symbol name matches `workflow_loader.py:58`.
- A-4: The Step 8b post-freeze overlap report found no other Frozen Plan sharing a target file, so no overlap judgment is needed. Falsifiable by re-running `finalize_plan.py --stage post-freeze`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `verify_fn` is intentionally an empty hook reserved for a planned verification step, and whether the three-stage requirement itself is still intended | No document records the owner's intent; the adapter comment only shows turn-end work moved to the bracket | Owner confirms; if verification is planned or dropped, add a dated statement in a follow-up documentation change. This Plan words the stage neutrally (A-1) so either answer needs only an additive clause | False |
| UNK-02 | The stage table `plan` row (`agent_03_03:108`, "Idempotency/bookkeeping only before execution; no LLM calls") may overstate `plan_fn`, which is also a no-op in code | Not part of the Issue's Required Changes; no owner decision whether to reword it | Report as a separate follow-up Issue after this Plan lands; not changed here | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Modify | Low: comment only, no executable change | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify | Low: documentation only | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Modify | Low: documentation only | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify | Low: documentation only | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B, selected only by the file count (4 target rows exceed the Path A limit of 3); there is no public or runtime-facing interface change and no schema change. Architecture analysis: the adapter edit is a comment, so no import or call-graph change (`lint-imports` not needed; imports untouched). Dependency graph: `verify_fn` is passed to `_run_turn_entry` and then to `self._workflow_engine.run(...)` (`scripts/agent/workflow_engine_adapter.py:175,235`); no other module reads the comment. Historical analysis (`git log --since=30.days`): churn is 3 for the adapter, 3 for `agent_03_03`, 5 for `agent_02`, 0 for `agent_03_01`. Operational dependency inspection: not applicable (no MCP server, DB, port, or dependency change).
- Consumer scan: not applicable (no persisted schema, public API, shared constant, or symbol removal or rename). Predictable fallout check: module size not affected (the adapter is 18527 B, below the 32768 B gate, and the edit is a comment of similar length); skill size not affected (no covered instruction file edited); pinned counts not affected (`rg` over `tests/` found no assertion on the edited phrases); tool inventory not affected; generated blocks: re-check with `generate_reference_table.py --check` after the comment edit.
- Validation quality baseline for the one Python target: `radon cc` reports only grade A methods in the adapter, `vulture --min-confidence 80` reports no finding, `bandit` reports no finding; the change adds no executable code. diff-cover: a comment-only edit adds no measurable changed line, so no coverage work is planned beyond the `rules/toolchain.md` section 7 threshold of 90% on changed lines, which is met trivially.
- Wording rule: phrase corrections as behavior (for example "no verification work runs in this stage today") and keep symbol names (`verify_fn`, `plan_fn`, `_execute_turn`, `_REQUIRED_STAGES`) spelled exactly as in source, as `check_docs_content_policy.py` and `check_docs_consistency.py --domain agent` require.
- ADR check (Constraints): ADR lines 66 and 223 do not describe LLM verification, so there is no ADR conflict and no ADR edit.

## Implementation steps
1. **Phase 1: Fix the stale reference in the adapter comment**
   - [ ] Edit the comment above `return None` in `verify_fn` so it names `_REQUIRED_STAGES` in `workflow_loader.py` with no line number (REQ-004; `scripts/agent/workflow_engine_adapter.py`)
2. **Phase 2: Correct the three documents**
   - [ ] Reword the `verify` row and align the ownership section opening (REQ-001, REQ-005; `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`)
   - [ ] Move the step 6 annotation to the `_execute_turn` bracket and replace the `plan_fn`/`verify_fn` sentence (REQ-002; `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`)
   - [ ] Add one clause to line 46 (REQ-003; `docs/23_agent/agent_02_runtime-architecture.md`)
3. **Phase 3: Validation and deployment hand-off**
   - [ ] Run the doc gates, `uv run pytest tests/agent/workflow`, `uv run python tools/check_docstrings.py`, `uv run python tools/generate_reference_table.py --check`, then `uv run python tools/run_validation_gates.py` (REQ-005; `scripts/agent/workflow_engine_adapter.py`)
   - [ ] Deploy hand-off: the change touches `scripts/`, so hand off to `skills/deploy/SKILL.md`; prerequisite is that the change is committed and pushed first, and deploying is the user's decision (approval gate) (REQ-004; `scripts/agent/workflow_engine_adapter.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Existing unit tests; docstring and reference checks | `uv run pytest tests/agent/workflow`, `uv run python tools/check_docstrings.py`, `uv run python tools/generate_reference_table.py --check`, `rg "workflow_loader.py:49" scripts` | Tests pass, checks clean, no match |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Doc gates plus phrase search | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py "docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md"`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain agent`, `uv run python tools/check_docs_japanese.py`, `rg "LLM verifies execution results" docs` | Gates pass, no match |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Doc gates plus phrase search | same gates with `check_docs_structure.py "docs/23_agent/agent_03_01_turn-processing-flow-overview.md"`, `rg "Within WorkflowEngine's verify stage" docs` | Gates pass, no match |
| `docs/23_agent/agent_02_runtime-architecture.md` | Doc gates | same gates with `check_docs_structure.py "docs/23_agent/agent_02_runtime-architecture.md"` | Gates pass |

## Risks
- **Risk**: The corrected wording could introduce an implementation-detail phrasing that `check_docs_content_policy.py --strict` rejects → **Mitigation**: phrase as behavior, keep symbol names exact, run the gate after each doc edit.
- **Risk**: Following the Issue's literal text "`plan_fn` performs bookkeeping" would create a new false claim, since `plan_fn` returns `None` → **Mitigation**: A-2 and REQ-002 prescribe the corrected sentence; AC-2 is checked against `scripts/agent/workflow_engine_adapter.py:143-144`.
- **Risk**: The owner may later confirm verification is planned, making "no work today" wording incomplete → **Mitigation**: neutral wording (A-1), UNK-01 tracks it; a later additive clause suffices.
- **Risk**: The sibling item flowrev016 edits claims about `workflow_loader` in another file, so the docs could briefly disagree → **Mitigation**: sequencing note in Scope; the two edits touch different files and either order is safe.
- **Risk**: A comment-only edit in `scripts/` triggers a deploy expectation → **Mitigation**: the deploy hand-off step states the commit-and-push prerequisite and leaves the decision to the user; the change has no runtime effect.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Fix the stale `workflow_loader.py:49` reference in the adapter comment (`scripts/agent/workflow_engine_adapter.py`) | Completed | — | 20261217-220852 |  |
| 2 | Correct the verify-stage wording in the three documents (`docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/23_agent/agent_02_runtime-architecture.md`) | Completed | — | 20261217-220852 |  |
| 3 | Run validation gates and workflow tests, then hand off deployment (`scripts/agent/workflow_engine_adapter.py`) | Completed | — | 20261217-220852 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-191252_01_scripts_agent_workflow_engine_adapter.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261217-191252_02_docs_23_agent_agent_03_03_turn-processing-flow-workflow-engine.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-191252_03_docs_23_agent_agent_03_01_turn-processing-flow-overview.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261217-191252_04_docs_23_agent_agent_02_runtime-architecture.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135115_flowrev015_correct-verify-stage-docs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-200545
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/23_agent/agent_02_runtime-architecture.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Issue Required Changes 3; Background (workflow_loader.py:49 vs :58) | `scripts/agent/workflow_engine_adapter.py` | 1, 3 | AC-4 | `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_workflow_loader.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes 1; Background (agent_03_03:110 vs 121-123) | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | 2 | AC-1, AC-5 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints; Acceptance Criteria; ADR check | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | 2 | AC-1, AC-5 | `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-002 | Issue Required Changes 2; Implementation Intent (agent_03_01:77, 84; corrected: plan_fn is also a no-op) | `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | 2 | AC-2 | `tests/agent/workflow/test_no_workflow_bypass.py` | Confirmed by repository evidence |
| REQ-003 | Issue Implementation Intent (agent_02:46) | `docs/23_agent/agent_02_runtime-architecture.md` | 2 | AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-191252 -->
