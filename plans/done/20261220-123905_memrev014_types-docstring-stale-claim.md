## Goal
- Correct the module docstring of `scripts/agent/memory/types.py` so it names what the module owns today, the embedding result and failure-kind types, instead of a retired semantic layer, and keep the docstring checker's exception baseline in step with the rewrite.

## Priority
Low

## Scope
- **In-Scope**: the module docstring of `scripts/agent/memory/types.py`, the `tools/check_docstrings_baseline.txt` exception row for that file, and the post-change graph-count report.
- **Out-of-Scope**: any symbol, import, or file placement change; any merge of `types.py`, `enums.py`, or `exceptions.py`, each gated by `ADR-019`'s per-candidate approval; the package re-export surface and its graph-count consequence, tracked by the package-surface Plan; the `RetrievalMode` vocabulary decision; the `MemoryConfig` docstring wording outside the memory package, recorded as an observation below.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) supplies the candidate rule and the approval gate. The count report depends on the package-surface Plan landing first, because the package is one of the module's two importers; recorded as the `Depends on` bullet.
  - **Depends on**: `plans/20261220-123259_memrev013_memory-package-all-surface.md` | phase all | the candidate-count report for `agent.memory.types` changes when the package stops importing the module, so the count must be reported after that Plan lands.

## Background
- `scripts/agent/memory/types.py:4` states "Data types for the persistent semantic memory layer." (checked in Step 2).
- The module defines `EmbeddingErrorKind` (`:12-22`) and `EmbeddingResult` (`:26-29`; the Issue cites `:25-29` counting the `@dataclass` decorator, which is correct), both used by the embedding path: `scripts/agent/memory/embedding_client.py:19` imports them, and the package re-exports them through `scripts/agent/memory/__init__.py:35` (checked in Step 2).
- `scripts/agent/memory/types.py` is 780 B; `tools/scan_import_graph.py` at HEAD `7a1e0d968` reports `agent.memory.types` fan-in 2, the package itself plus `embedding_client.py`, so it is outside `ADR-019`'s exactly-one-production-importer candidate rule at the current count (checked in Step 2).
- `tools/check_docstrings_baseline.txt:44` carries `agent/memory/types.py | missing separator` as a checker exception: the current docstring is a two-line block without the `path — description` separator required by `tools/check_docstrings.py` (checked in Step 2). Rewriting the docstring in the required form removes the reason for the exception, so the baseline row must be deleted in the same change.
- Correction to the Issue's claim: the Issue states the docstring is the only place in the memory package describing a semantic layer as current. Verified false at HEAD `7a1e0d968`: `scripts/agent/memory/models.py:113` documents a semantic value as current, and that field is removed by the snippet-source Plan. Outside the package, `scripts/agent/config_dataclasses.py:239` carries "Persistent semantic memory layer settings." as the MemoryConfig docstring, which the generated reference reproduces at `docs/23_agent/agent_13_reference-api-generated.md:52`. Within the memory package the claim holds only after the snippet-source Plan lands; this Plan changes neither file.

## Problem
The docstring names a layer that no longer exists, so the module's owner and purpose read as a legacy artifact, and it is one of two places inside the memory package that still describe the semantic layer as current, the other being the `MemorySnippet.source` comment tracked by the snippet-source Plan. The docstring is also the only memory-module docstring without the repository's `path — description` form, held on the checker exception list.

## Reason for Change
The wording is the last active description of a retired design inside the memory package source. Correcting it keeps the module's responsibility statement consistent with the canonical memory model, and moving it to the required form removes an exception the only remaining reason for which is the stale wording itself.

## Implementation Intent
Rewrite the module docstring as a one-line responsibility statement in the `path — description` form, naming the types the module owns. Delete the baseline exception row for the file. Change no symbol, import, or file placement, and report the `ADR-019` count after the package-surface Plan lands rather than acting on it.

## Requirements
- `REQ-001`: the module docstring states the current ownership, the embedding result and failure-kind types used by the embedding path, in one line in the `path — description` form, and names no retired layer.
- `REQ-002`: `tools/check_docstrings_baseline.txt` no longer carries an exception row for `scripts/agent/memory/types.py`, because the rewritten docstring passes `tools/check_docstrings.py`.
- `REQ-003`: no symbol, import, or file placement changes in this Plan.
- `REQ-004`: the `ADR-019` status for `agent.memory.types` is reported from a scan run after the package-surface Plan lands, not from the docstring claim.
- `REQ-005`: the memory domain documentation consistency check, the memory suite, and the docstring checker pass with no new findings.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/types.py` | Modify | Rewrite the module docstring to the current responsibility in the `path — description` form. | `REQ-001` | `scripts/agent/memory/types.py:4` stale claim, `:12-22` and `:26-29` the owned types, 780 B (checked in Step 2). | `tests/tools/test_check_docstrings.py` | Verified |
| `tools/check_docstrings_baseline.txt` | Modify | Delete the exception row for `scripts/agent/memory/types.py`; the rewritten docstring passes the checker, so the exception has no remaining reason. | `REQ-002` | `tools/check_docstrings_baseline.txt:44` records `missing separator` for this file at HEAD `7a1e0d968` (checked in Step 2). | `tests/tools/test_check_docstrings.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/embedding_client.py` | Only production importer (`:19`), read only; the responsibility statement names its consumer. | `scripts/agent/memory/types.py`, `REQ-001` |
| `scripts/agent/memory/__init__.py` | Sub-module list entry (`:15`) already names the module by responsibility, "Runtime types", not by layer; read only. The package-surface Plan rewrites the list, and its entry for this module must stay consistent with the corrected statement. | `scripts/agent/memory/types.py`, `REQ-001` |
| `tools/check_docstrings.py` | Defines the `path — description` form (`:96-98`) that `REQ-002` satisfies. | `tools/check_docstrings_baseline.txt`, `REQ-002` |
| `docs/23_agent/agent_13_reference-api-generated.md` | Generated reference, read only, re-checked not edited; `:52` reproduces a `MemoryConfig` docstring wording from outside this Plan's scope. | `REQ-001`, `AC-4` |
| `scripts/agent/config_dataclasses.py` | `:239` carries a semantic-layer wording outside the memory package; recorded as an observation, not changed here. | Problem correction |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | `SHARED-003` states the retired layers are historical record, the basis for `REQ-001`. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the docstring names the types the module owns, states no retired layer, and is a one-line `path — description` statement.
- `AC-2` (`REQ-002`): `tools/check_docstrings_baseline.txt` has no row for `scripts/agent/memory/types.py` and `uv run python tools/check_docstrings.py` passes.
- `AC-3` (`REQ-003`): no symbol, import, or file placement changed in the diff.
- `AC-4` (`REQ-004`): the reported `ADR-019` count for `agent.memory.types` comes from a `tools/scan_import_graph.py` run at the commit the change lands in, after the package-surface Plan.
- `AC-5` (`REQ-005`): `tests/agent/memory/` stays green, the memory-domain documentation consistency check passes, and there are no new lint findings.

## Tests
- `T-1` (`REQ-002`): `uv run python tools/check_docstrings.py` reports no finding for `scripts/agent/memory/types.py` after the rewrite and the baseline row is deleted.
- `T-2` (`REQ-005`): `uv run pytest tests/agent/memory/`, `uv run python tools/check_docs_consistency.py` for the memory domain, `uv run ruff check scripts/agent/memory/types.py`, and `uv run python tools/run_validation_gates.py`.
- `T-3` (`REQ-004`): `uv run python tools/scan_import_graph.py agent.memory.types` run after the package-surface Plan lands; the count is recorded in the implementation report.

## Documentation Impact
No `docs/*.md` content change: the claim lives in the source docstring, which is the place to fix. The generated reference table is a derived artifact and is re-checked with `uv run python tools/generate_reference_table.py --check`, not hand-edited. No documentation page restates the memory package module list with the semantic-layer wording; the only generated occurrence (`docs/23_agent/agent_13_reference-api-generated.md:52`) comes from a `MemoryConfig` docstring outside this Plan's target set.

## Assumptions
- The docstring rewrite uses the one-line `path — description` form already used by every other memory module, so the checker exception is the only consequence beyond wording.
- The responsibility statement names the embedding path as the consumer, not the retrieval stage as an importer, because only `embedding_client.py` imports the module at HEAD `7a1e0d968`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `types.py` should stay as its own module or merge into `embedding_client.py` once the package-surface decision lands and the count drops to one production importer. | The decision cannot be taken from the current count; `ADR-019` requires per-candidate owner approval either way. | Recommended option recorded in Design: keep the module in place, correct the docstring now, and hold the merge decision for the owner with the post-change count as input. Owner confirms or overrides; no target row depends on the answer. | False |
| UNK-02 | Whether the semantic-layer wording in `scripts/agent/config_dataclasses.py:239` and its generated reference row should be corrected in a separate finding. | Nothing records an owner decision; the memory package review scope excludes files outside `scripts/agent/memory/`. | Recorded as an observation in Problem; recommended to file separately if the owner wants the wording aligned. Not acted on here. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/types.py` | Modify | Low | 2 | High (96% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low | 20 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A classification: 2 target files, docstring text and a baseline data row only, no public or runtime-facing interface change, no schema change.
- Validation quality baseline at HEAD `7a1e0d968`: `tools/scan_import_graph.py` reports `agent.memory.types` fan-in 2, fan-out 0, no cycle touching it; `tools/check_docstrings.py` reports the file as a baseline exception (missing separator); `uv run python tools/generate_reference_table.py --check` reports no drift. `diff-cover` has no changed `scripts/` behavior lines to measure, so the changed docstring is covered by the checker run rather than by test coverage.
- Dependency graphing: `agent.memory.types` fan-in 2 at HEAD, the package (`scripts/agent/memory/__init__.py:35`) and `scripts/agent/memory/embedding_client.py`. The package edge is removed by the package-surface Plan; after that the module is a single-importer candidate at 780 B, and `ADR-019` names `embedding_client.py` as its target, but the merge itself requires per-candidate owner approval and a passing `uv run lint-imports` run. This Plan changes no edge, so the graph is unaffected by the change itself; the count is re-scanned after the package-surface Plan and only reported.
- Predictable fallout check: module size — no recorded size baseline row for `scripts/agent/memory/types.py` in `tools/check_module_size_baseline.txt`; the file is a candidate only per `ADR-019`'s rule, which this Plan does not execute; skill size — no covered instruction file changes; pinned counts — the baseline row `tools/check_docstrings_baseline.txt:44` is itself a pin and is a target row; tool inventory — no tool added or removed; generated blocks — no generated text quotes the module docstring, so the reference table needs no regeneration; documentation consistency — memory-domain check runs with no claim to update.
- Design decision (`UNK-01`, alternatives): keeping the module and correcting the docstring was chosen over moving it into `embedding_client.py`, because the current count (two importers, package included) is outside the candidate rule, `ADR-019` gates any merge on per-candidate approval, and the post-change count is not yet a fact. The alternative, merge now, is not viable without owner approval; the alternative of leaving the docstring as-is preserves the retired-layer claim, which this Plan exists to remove.

## Implementation steps
1. **Phase 1: Core change**
   - [ ] Rewrite the module docstring of `scripts/agent/memory/types.py` to the one-line `path — description` responsibility statement (`REQ-001`; `scripts/agent/memory/types.py`).
   - [ ] Delete the `agent/memory/types.py` exception row from `tools/check_docstrings_baseline.txt` (`REQ-002`; `tools/check_docstrings_baseline.txt`).
2. **Phase 2: Verification & Deployment**
   - [ ] Run `uv run python tools/check_docstrings.py`, `tests/agent/memory/`, the memory-domain documentation consistency check, ruff, and `uv run python tools/run_validation_gates.py`; the diff must contain no symbol, import, or file placement change (`REQ-003`, `REQ-005`; `scripts/agent/memory/types.py`, `tools/check_docstrings_baseline.txt`).
   - [ ] After the package-surface Plan lands, re-run `uv run python tools/scan_import_graph.py agent.memory.types` and record the count and candidate status in the implementation report; do not execute any merge (`REQ-004`; `scripts/agent/memory/types.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/agent/memory/types.py` change; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-5`; `scripts/agent/memory/types.py`).

### Release units
**Unit**: docstring rewrite and baseline row deletion | **Phases**: 1 | **Reason**: the docstring checker passes only when the rewritten docstring and the deleted baseline row land in the same commit; the rewrite alone would be reported as drift from the baseline.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/types.py` | Static docstring check | `uv run python tools/check_docstrings.py` | No finding for the file after the baseline row is deleted. |
| `scripts/agent/memory/` | Regression, memory suite | `uv run pytest tests/agent/memory/` | Green; no behavior change. |
| `scripts/agent/memory/types.py` | Static checks | `uv run ruff check scripts/agent/memory/types.py` | No new findings. |
| `agent.memory.types` | Graph report after dependency | `uv run python tools/scan_import_graph.py agent.memory.types` | Count recorded post-dependency; no merge executed. |
| `docs/23_agent/agent_13_reference-api-generated.md` | Generated-block freshness | `uv run python tools/generate_reference_table.py --check` | No drift. |

## Risks
- **Risk**: the corrected count after the package-surface Plan lands makes `types.py` a single-importer candidate, which could be read as approval to merge it → **Mitigation**: `REQ-004` requires reporting the count only; `ADR-019`'s per-candidate approval gate and a passing `lint-imports` run stay prerequisites, and `UNK-01` keeps the merge decision with the owner.
- **Risk**: the baseline row deletion could be forgotten, leaving the checker silent on a file it should now pass → **Mitigation**: the baseline row is a target row and `T-1` runs the checker after deletion.
- **Risk**: the responsibility statement could name the retrieval stage as a consumer, overstepping the evidence → **Mitigation**: the statement names only the embedding path, the sole production importer at HEAD.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the docstring and delete the baseline row (`REQ-001`, `REQ-002`) | Completed | — | 20261220-180709 | `scripts/agent/memory/types.py`, `tools/check_docstrings_baseline.txt` |
| 2 | Run checker, tests, gates, and the post-dependency graph report (`REQ-004`, `REQ-005`) | Completed | — | 20261220-180709 | `scripts/agent/memory/types.py` |
| 3 | Deploy hand-off | Pending | — | — | `scripts/agent/memory/types.py` |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-165106_01_scripts_agent_memory_types.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261220-165106_02_tools_check_docstrings_baseline.txt.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114222_memrev014_types-docstring-stale-claim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-123905
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `scripts/agent/memory/types.py`, `tools/check_docstrings_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background and Required Changes; `scripts/agent/memory/types.py:4` (checked in Step 2) | `scripts/agent/memory/types.py` | Phase 1 | AC-1 | T-1 | Confirmed by repository evidence |
| REQ-002 | Predictable fallout evidence; `tools/check_docstrings_baseline.txt:44`, `tools/check_docstrings.py:96-98` (checked in Step 2) | `tools/check_docstrings_baseline.txt` | Phase 1 | AC-2 | T-1 | Confirmed by repository evidence |
| REQ-003 | Required Changes; no symbol, import, or file placement change (checked in Step 2) | N/A: verification only, no file row | Phase 2 | AC-3 | — | Confirmed by repository evidence |
| REQ-004 | Required Changes and Acceptance Criteria; `agent.memory.types` fan-in 2 at HEAD `7a1e0d968` (checked in Step 2); depends on the package-surface Plan | N/A: verification only, no file row | Phase 2 | AC-4 | T-3 | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; memory suite and checker (checked in Step 2) | `scripts/agent/memory/types.py` | Phase 2 | AC-5 | T-2 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-165106 -->
