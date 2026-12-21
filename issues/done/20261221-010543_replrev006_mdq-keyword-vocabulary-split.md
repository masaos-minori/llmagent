# Make one MDQ keyword vocabulary decide MDQ vs RAG and restore the documented config override

## Priority
Medium

## Summary
The per-turn classification path uses two different MDQ keyword sets — the classifier routes on an 11-term set while the validator demotes the result on a 5-term set — and the documented `mdq_rag_mode` config override reads a config field that does not exist. Merge the classifier into `mode_classification.py` per the approved ADR-019 candidate and make the override real or remove it from the documentation.

## Background
`scripts/agent/mdq_rag_classifier.py` `classify_query` matches `_MDQ_KEYWORDS` of 11 terms including `"table of contents"`, `"toc"`, and `"heading"`. `scripts/agent/mode_classification.py` `_validate_classification` re-checks with a 5-term `_MDQ_KEYWORDS` (`"structure"`, `"outline"`, `"schema"`, `"definition"`, `"reference"`). `classify_and_inject_mode` (called from `scripts/agent/workflow_engine_adapter.py`) therefore resolves a query like "show the table of contents of api.md" to MDQ and then logs "MDQ classification may be incorrect: no structural keywords found" and overrides to the RAG hint. The same function reads the config override via `getattr(ctx.cfg, "mdq_rag_mode", None)`, but `scripts/agent/config_dataclasses.py` declares no `mdq_rag_mode` field and `config/agent.toml` has no such key, so the branch is always inert, while `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` documents it as the prioritized path ("If `ctx.cfg.mdq_rag_mode` is anything other than `\"auto\"`, that setting is prioritized"). `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` already records `agent/mdq_rag_classifier.py` (1317 B, fan-in 1) as an approved merge candidate into `agent/mode_classification.py` with docs-citation conditions.

## Problem
A structurally-worded query the classifier correctly identifies is silently downgraded to the RAG hint by a narrower vocabulary owned by a different module, and the operator-facing config escape hatch documented for mode control cannot be exercised at all. Two vocabularies in one turn path will keep drifting; the docs overstate a live config feature.

## Reason for Change
The merge that fixes the vocabulary split is already an approved, recorded candidate; this finding supplies the behavioral evidence the merge was decided without. The dead config read is a doc/code mismatch `check_docs_consistency.py` does not cover.

## Implementation Intent
Execute the approved ADR-019 merge: fold `mdq_rag_classifier.py` into `mode_classification.py` with one MDQ keyword set (owner to decide which vocabulary is canonical), update every citation the ADR requires (`docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`, `docs/01_overview/overview_01_02-arch-pipelines.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`). Then either add `mdq_rag_mode` to `AgentConfig` and `config/agent.toml` so the documented override works, or delete the override read and the documented claim.

## Target Files or Areas
- `scripts/agent/mdq_rag_classifier.py` (merged away)
- `scripts/agent/mode_classification.py`
- `scripts/agent/config_dataclasses.py` and `config/agent.toml` (override decision)
- `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/01_overview/overview_01_02-arch-pipelines.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`
- tests importing `mdq_rag_classifier`

## Required Changes
- One MDQ keyword set with one owner; validation and classification read the same set.
- Module merge with import updates and manifest/doc regeneration per ADR-019 conditions.
- Config override made real (field + toml key) or removed from code and docs together.

## Constraints
- Classification behavior for queries that both vocabularies agree on must not change.
- `/mdq` slash command stays removed (`issues/done/20261014-095505_mdq001_remove-the-mdq-slash-command.md`).
- The merge must keep `mdq_rag_classifier`'s module docstring rationale (record it in the merged module before deletion).
- ADR-019 conditions: docs-cited candidate requires the doc-reference updates in the same change.

## Acceptance Criteria
- `rg "_MDQ_KEYWORDS" scripts/agent` shows one definition.
- A test asserts "table of contents"-style queries keep the MDQ mode end-to-end through `classify_and_inject_mode`.
- Either `config/agent.toml` carries `mdq_rag_mode` and the override path is tested, or neither the code nor the documentation mentions the override.
- `uv run python tools/check_docs_consistency.py --domain agent` and `agent_13` regeneration report no drift.

## Testing Expectations
Targeted pytest on the mode-classification and turn-flow classification tests; merge-affected import tests updated. No full-suite run in this issue.

## Documentation Impact
Required: ADR-019 names the doc citations this merge must update; the turn-flow overview's `mdq_rag_mode` sentence must match the shipped decision.

## Out of Scope
The MDQ/RAG boundary rules themselves (`docs/22_mcp/mcp_05_04_mdq-rag-boundary.md` semantics stay); RAG hint injection downstream of mode choice; other ADR-019 candidates.

## Dependencies
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` — the approved candidate and its merge conditions.
- `issues/done/20261014-095505_mdq001_remove-the-mdq-slash-command.md` (landed) — the verified reason the classifier module itself survived.

## Unresolved Questions
- Which keyword vocabulary is canonical (the 11-term classifier set or the 5-term validator set) (`Needs confirmation`, owner decision; the 11-term set is the behavior the classifier currently ships).

## AI Implementation Instruction
Do the merge and the vocabulary decision first; keep the config-override decision as a separate step in the same procedure. Regenerate the API inventory after the merge. If the boundary docs contain claims the merged code cannot support, stop and report rather than rewording the docs silently.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-010543
- **Related target files**: `scripts/agent/mdq_rag_classifier.py`, `scripts/agent/mode_classification.py`, `scripts/agent/config_dataclasses.py`, `config/agent.toml`, `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`
