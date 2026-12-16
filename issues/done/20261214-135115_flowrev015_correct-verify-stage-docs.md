# Correct the documents that describe the `verify` stage as LLM verification

## Priority
High

## Summary
Two agent documents state that the `verify` stage performs LLM verification or that turn-end processing happens inside it, while the code makes `verify_fn` an explicit no-op and assigns turn-end work to the Orchestrator's `_execute_turn` bracket - and the same page that carries the wrong claim also states the correct rule two lines later. Fix the contradicted wording in both documents and the stale line reference in the adapter comment.

## Background
Current code (authoritative):
- `scripts/agent/workflow_engine_adapter.py:169-172`:
  ```
  async def verify_fn() -> str | None:
      # The verify stage is required by workflow_loader.py:49; turn-end work
      # moved to the Orchestrator's _execute_turn bracket (see its plan). No-op.
      return None
  ```
  The stage callback returns `None` and performs no work.
- The stage exists because the definition validator requires it: `scripts/agent/workflow/workflow_loader.py:58` `_REQUIRED_STAGES = {"plan", "execute", "verify"}` and `:133-137` raise `WorkflowLoadError(f"required stages missing: ...")`. The adapter comment's `workflow_loader.py:49` points at the `_StageJson.retryable` field, not at `_REQUIRED_STAGES` - a stale line reference inside a comment that exists to explain the requirement.
- `scripts/agent/workflow/workflow_engine.py:283-295` runs `plan` -> `execute` -> `verify` through `_run_stage_with_retry(task, "verify", verify_fn)`; the engine does not know or care that the callback is empty.
- `config/workflows/default.json` declares `verify` with `timeout_sec: 10`, `retryable: false`.

Contradicted documentation:
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:110` (stage table): `| verify | LLM verifies execution results | Yes |`. The responsibility column describes behavior that no code performs.
- The same document at `:121-123` states the opposite: "The engine's `verify` stage runs because the engine signature requires it. Turn-end work and workflow teardown belong to the Orchestrator's `_execute_turn` bracket, not to the adapter:" followed by "`turn_end` is emitted by the bracket on every exit path, not by the `verify` stage." A single page therefore asserts both "verify verifies results" and "verify exists to satisfy the signature".
- `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:77` labels the turn-end step as happening inside the stage: `⑥ Turn End Processing  [Within WorkflowEngine's verify stage]`, while its own next line annotates that very step with "(same _execute_turn bracket)".
- `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:84`: "`plan_fn` and `verify_fn` cover turn start and end." Read with line 77, this tells the reader turn-end work runs in `verify_fn`; the code makes `verify_fn` a no-op and the bracket owns turn end.
- `docs/23_agent/agent_02_runtime-architecture.md:46` states `handle_turn()` "executes the plan/execute/verify stages via the workflow engine", which is accurate about the loop but leaves `verify`'s emptiness unexplained; it is the summary most readers reach first.
- The ADR was checked for this issue's constraint (2026-12-16): `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` says only that the basic states are `plan -> execute -> verify -> completed/failed` (line 66) and that a task is complete only after its `verify` stage runs (line 223); neither says `verify` performs LLM verification, so there is no ADR conflict with the corrected wording.
- The stage's retry semantics are documented consistently with code (`agent_03_03:129`, first draft 127: stages where `retryable` is `false` (default: `plan` and `verify`) run once), matching `config/workflows/default.json`.
(Explicit in code, Confidence: High.)

## Problem
This is not a missing detail; it is a normative statement about a mandatory pipeline stage that the implementation deliberately does not perform. A maintainer who trusts `agent_03_03:110` will look for, extend, or debug a verification step that does not exist - the most likely action being to add an LLM call into `verify_fn` because "the docs say verify verifies", which would change turn cost, latency, and the retry semantics of a stage currently configured `retryable: false`, `timeout_sec: 10`.

The overview page compounds it: `agent_03_01:77` places turn-end processing (audit `turn_end`, `current_turn_id = None`) inside the verify stage. Anyone reasoning about a halted or timed-out turn from that page will expect turn-end work to be retried or skipped with the stage, when the documented and implemented rule is that the bracket emits `turn_end` on every exit path.

Contradiction inside one page (`agent_03_03:110` versus `:121-123`) also makes the correct statement untrustworthy: a reader cannot tell which of the two the maintainer believes, and there is no Needs-Confirmation marker in either document recording the disagreement.

## Reason for Change
`flowrev010` and `flowrev015` are the documentation-integrity half of this review batch. This item is rated High because the false claim sits on the mandatory-turn pipeline page that other documents (`agent_02_runtime-architecture.md:46`) point to, and because closing it also removes the stale `workflow_loader.py:49` comment reference that will keep misleading readers after the docs are fixed.

## Implementation Intent
Reword to match the code, and say plainly that the stage is a required-but-empty hook:
- `agent_03_03:110` stage table: change the `verify` responsibility to the truth - the adapter supplies an empty callback; the stage exists because the definition validator requires all three ids, and no verification work runs there today. Keep the "Mandatory: Yes" cell (the validator makes it mandatory).
- `agent_03_01:77`: move the `[Within WorkflowEngine's verify stage]` annotation to the bracket, e.g. `[Orchestrator _execute_turn bracket]`, consistent with the "(same _execute_turn bracket)" note already on the next line.
- `agent_03_01:84`: replace "`plan_fn` and `verify_fn` cover turn start and end" with a sentence that names what each callback actually does (`plan_fn` performs the once-per-turn bookkeeping, `verify_fn` is currently a no-op placeholder, turn-end work belongs to the bracket).
- `scripts/agent/workflow_engine_adapter.py:170`: point the comment at `_REQUIRED_STAGES` (`scripts/agent/workflow/workflow_loader.py:58`) instead of `workflow_loader.py:49`, or state the rule without a line number so it cannot go stale again.
- `agent_02_runtime-architecture.md:46`: add one clause so the summary does not imply the three stages do equal work.

## Target Files or Areas
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` (lines 104-127)
- `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` (lines 70-85)
- `docs/23_agent/agent_02_runtime-architecture.md` (line 46)
- `scripts/agent/workflow_engine_adapter.py` (comment at 169-172)

## Required Changes
- Replace the `verify` stage's stated responsibility with the implemented behavior in all three documents.
- Move turn-end processing attribution from the verify stage to the `_execute_turn` bracket in `agent_03_01`.
- Fix the stale `workflow_loader.py:49` reference in the adapter comment.
- Keep the stage table's "Mandatory: Yes" and the retry semantics sentence at `agent_03_03:127` unchanged - both match code.
- If the owner decides instead that `verify` should perform verification (making the docs right and the code wrong), record that as an ADR/plan decision first; this issue is documentation-only and must not add behavior.

## Constraints
- Documentation-only change plus a comment edit: no change to `verify_fn`'s body, `_run_turn_entry`, `_execute_turn`, `_REQUIRED_STAGES`, or `config/workflows/default.json`.
- The ADR must be checked before rewording: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` is the authority for the mandatory-engine rule. If any ADR text describes what `verify` does, the docs must be aligned to the ADR rather than to the code, and `uv run python tools/check_adr_reference.py` / `check_adr_invariant_matrix.py` must stay green.
- After editing any `docs/*.md`, run the doc gates listed in `rules/tool-gates.md`: `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py <glob>`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain agent`, and `uv run python tools/check_docs_japanese.py`.
- `check_docs_content_policy.py` fails CI (`--strict`) on implementation-detail content: phrase the correction as behavior ("no verification work runs in this stage today") rather than as a code walkthrough, and let `verify_fn`'s docstring remain the implementation source.
- `check_docs_consistency.py --domain agent` cross-checks symbol references against `scripts/`: keep named symbols (`verify_fn`, `_execute_turn`, `_REQUIRED_STAGES`) spelled exactly as in source.
- Do not delete the stage table row: the stage is real and mandatory.

## Acceptance Criteria
- `rg "LLM verifies execution results" docs` returns no match.
- `rg "Within WorkflowEngine's verify stage" docs` returns no match, and the turn-end step in `agent_03_01` is attributed to the `_execute_turn` bracket.
- `rg "workflow_loader.py:49" scripts` returns no match.
- `agent_03_03`'s stage table and its "Turn-End and Teardown Ownership" section state the same rule about `verify`.
- All doc gates listed in the Constraints pass, and `uv run pytest tests/agent/workflow/test_no_workflow_bypass.py tests/agent/workflow/test_workflow_engine.py` stays green (they pin the engine's stage loop that the docs describe).

## Testing Expectations
- Run `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py "docs/23_agent/agent_03_01_turn-processing-flow-overview.md" "docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md"`, `uv run python tools/check_docs_content_policy.py`, and `uv run python tools/check_docs_consistency.py --domain agent` after the edits, then `uv run python tools/run_validation_gates.py`.
- Run `uv run pytest tests/agent/workflow` to confirm the described behavior is still what the tests assert (`test_workflow_engine.py` stage-loop assertions).
- `uv run python tools/check_docstrings.py` after touching `scripts/agent/workflow_engine_adapter.py` (read-only verification per `rules/tool-gates.md:52`).

## Documentation Impact
This issue is the documentation change. Affected files: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/23_agent/agent_02_runtime-architecture.md`. Also check `docs/01_overview/` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` for the same phrasing; `rg "verifies" docs` located no other instance during this review, but the generated reference summaries carry docstring text and should be re-checked with `uv run python tools/generate_reference_table.py --check` after the adapter comment edit.

## Out of Scope
- Implementing verification in `verify_fn` (a feature and ADR decision, not a doc fix).
- Removing the `verify` stage from the required set or from `config/workflows/default.json`.
- Changing the retry loop or `retryable` defaults.
- The `flowrev016` stale lazy-import claim in `services/workflow_schema.py`.

## Dependencies
- Its code-comment half (the `workflow_loader.py:49` reference) sits in the same batch as `issues/20261214-135116_flowrev016_drop-stale-import-claim.md`, the other stale-claim item; both edit claims about `workflow_loader`, so land them together or in sequence to keep the docs internally consistent.
- Blocked if the ADR turn out to describe `verify` as a verification stage: in that case the code, not the docs, is wrong and this issue must be reclassified.

## Unresolved Questions
- Needs confirmation: whether `verify_fn` is intentionally an empty hook reserved for a planned verification step. The comment ("turn-end work moved to the Orchestrator's `_execute_turn` bracket (see its plan)") shows a deliberate move away from the stage, but no document states that verification was dropped, and no Needs-Confirmation marker records it (`不明`). If verification was dropped, the docs need a dated statement of that decision; if it is pending, the docs should say "not implemented yet" instead of describing it as present.
- Needs confirmation: whether the three-stage requirement itself is still intended, given the third stage does nothing. Deleting it would touch `workflow_loader._REQUIRED_STAGES`, `config/workflows/default.json`, the ADR, and the stage-loop tests - out of scope here, but worth an explicit decision.

## AI Implementation Instruction
Rewrite the three doc passages so they match `verify_fn`'s no-op and the bracket's ownership of turn-end work, fix the adapter comment's stale line reference, and run every doc gate listed in the Constraints. Do not change any behavior, and if an ADR sentence conflicts with the corrected wording, stop and report the conflict instead of editing the ADR.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135115
- **Related target files**: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/23_agent/agent_02_runtime-architecture.md`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/workflow/workflow_loader.py`
