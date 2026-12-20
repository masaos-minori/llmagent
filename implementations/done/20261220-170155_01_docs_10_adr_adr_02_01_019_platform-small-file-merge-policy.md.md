## Goal

Write the re-verified `ADR-019` confirmation for `agent/memory/retrieval_helpers` into the ADR's Implementation References with its scan revision, and record the artifacts a future merge must update, without executing any merge (Plan `REQ-001`, `REQ-002`, `REQ-003`).

## Scope
**Release unit**: ADR confirmation record

- In scope: one paragraph block inserted between `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:243` and the `### Rejected as candidates` heading (`:245`).
- Out of this document: the candidate row itself (`:234`), which is confirmed as recorded and is not adjusted; every source file, manifest row, and generated document (`AC-3`); the owner's per-candidate approval decision.

## Assumptions

- `UNK-01` (non-blocking): the recorded decision is confirm-and-report; no merge is executed. The owner confirms or overrides with the approval gate intact (`REQ-003`).
- `UNK-02` (non-blocking): the Plan's recommendation that a future merge replace the `RRF_K` alias with a direct read of `scripts/shared/memory_defaults.MEMORY_RRF_K` travels with any approval; this document records the merge-consequence list but takes no merge-time position beyond the recommendation.
- Verified 2026-12-20 (`tools/scan_import_graph.py agent.memory.retrieval_helpers agent.memory.retriever` at HEAD): fan-in 1, fan-out 2 (`agent.memory.models`, `shared.memory_defaults`), no cycle; the single production importer edge is `scripts/agent/memory/retriever.py:27` (`from agent.memory.retrieval_helpers import RRF_K, build_fts_query, rrf_merge`), with `RRF_K` read as the `rrf_k` default at `:260`. The counts match the ADR row, so `AC-1` reports no difference.
- Plan correction made in Step 3a of this cycle: the Analysis bullet naming the three test import paths now names each path's imported symbols, because the shared `RRF_K` qualifier read as a claim against the two `rrf_merge` imports (`tests/agent/memory/test_memory_retriever.py:25`, `tests/agent/memory/test_memory_docs_examples.py:22`). Verified 2026-12-20 against the three sources; `tools/check_plan_citations.py --drift` now reports 0 `absent`.
- Observation, not acted on (out of scope): the ADR carries two identical `## Implementation Notes` sections (`:163` and `:168`); this Plan's row does not touch them and the Plan's fallout record does not name them.

## Design decisions

- The confirmation goes in as a plain paragraph after `No merge is executed by this decision; each row needs owner approval.` (`:243`), inside the Approved-candidates subsection and before `### Rejected as candidates` (`:245`): Plan Design records "the confirmation line attaches to the retrieval_helpers row's context", the scan revision distinguishes the two readings, and the "Verified inventory at implementation time (2026-12-20, HEAD `074e87502`)" statement (`:224`) stays intact as the historical record.
- No new heading is added: the insertion is a paragraph inside an existing subsection, which keeps `tools/check_adr_structure.py` section checks and the ADR count pins (`tests/tools/test_check_adr_structure.py:299`, `:755` - pre-existing failures tracked by `issues/20261220-120055_adrpin001_adr-count-pins-fail.md`) unchanged by this edit (`REQ-004`).

## Alternatives considered

- Edit the table row's Note column to carry the confirmation; rejected: the row is the historical inventory at HEAD `074e87502`, and `REQ-001` says the record confirms the row "rather than adjusting it"; a scan-revision paragraph next to the table preserves both readings.
- Leave the ADR untouched and report the counts only in chat: rejected per the Plan's `REQ-001` - the confirmation must live in the ADR to make the row actionable for the owner's decision.

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Procedure
1. Insert the paragraph block (Details) after the line `No merge is executed by this decision; each row needs owner approval.` (`:243`), with a blank line before and after.
2. Change nothing else in the file: `:224` inventory statement, the candidate row `:234`, and all other sections stay byte-identical.

### Method
Documentation record edit only (`AC-3`): the diff touches this one file; no source file, manifest, or generated document changes, and no approval text is added. The graph itself is not affected by the record (Plan graph record).

### Details
Inserted block (wrapped at the ADR's ~88-column style):

```markdown
Re-verified 2026-12-20 at HEAD `6cb6370a6` with `tools/scan_import_graph.py`:
`agent.memory.retrieval_helpers` fan-in 1, fan-out 2 (`agent.memory.models`,
`shared.memory_defaults`), no cycle; the single production importer is
`agent.memory.retriever` (`scripts/agent/memory/retriever.py:27`, which reads
`RRF_K` at `:260`). This confirms the row above without adjusting it. A merge
would additionally update the test import paths
`tests/agent/memory/test_memory_retriever.py:25`,
`tests/agent/memory/test_memory_docs_examples.py:24`, and
`tests/agent/test_config_dataclasses.py:491-492`, the manifest rows
`registry/manifests/memory_api.yaml:134-143`, and the generated reference row
`docs/23_agent/agent_11_04_memory-module-reference-generated.md:67`, which
`tools/generate_reference_table.py` regenerates and no one hand-edits.
```

- The second citation line is 88 columns, the file's existing wrap width (`:224-225`); keep any wrap tweak inside 88.
- The block names the three test import paths with no per-path symbol claims, so it cannot read as asserting an import that does not exist.

## Compatibility considerations

- The ADR structure checker and the ADR file-name/count pins read headings and file names, not paragraph prose, so the insertion cannot move them (`REQ-004`); the tracked pre-existing pin failures stay as-is (Plan fallout record).
- Generated artifacts stay untouched: `agent_11_04_memory-module-reference-generated.md:67` and the manifest are named in prose only; `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_docs_consistency.py` must keep reporting no memory-domain drift (`AC-4`).

## Security considerations

- N/A: documentation record; no runtime or trust-boundary change.

## Rollback considerations

- Reverting the single commit restores the ADR to its pre-confirmation state; nothing else references the inserted block, so the revert is complete on its own.

## Validation plan

1. `uv run python tools/check_adr_structure.py` (exit as before the change; no new finding for this ADR)
2. `uv run python tools/check_docs_consistency.py` - no memory-domain finding
3. `uv run python tools/generate_reference_table.py --check` reports no drift
4. `uv run python tools/scan_import_graph.py agent.memory.retrieval_helpers agent.memory.retriever` at the landing commit, matching the recorded counts (`T-4`, `AC-1`)
5. `uv run pytest tests/agent/memory/ tests/agent/test_config_dataclasses.py -q` stays green unchanged (`AC-4`)
6. `uv run lint-imports` stays 10 contracts KEPT, 0 broken (`REQ-004`)
7. `uv run python tools/run_validation_gates.py` after staging (`AC-4`)

## Completion criteria

- The ADR's Implementation References carry the confirmation with scan revision `6cb6370a6` and counts fan-in 1, fan-out 2, no cycle (`AC-1`), name the three test import paths, the manifest rows with their line range, and the generated reference row with its regeneration rule (`AC-2`); the diff touches only the ADR file and adds no approval text (`AC-3`); the checkers and suites stay green (`AC-4`).

## Out of Scope

- Any merge, move, or rename; the other memory candidate modules (`enums.py`, `exceptions.py`, `types.py`); `scripts/agent/memory/__init__.py` as a package-identity file; the per-candidate approval decision; the `RRF_K` merge-time detail beyond recording the recommendation; the duplicate `## Implementation Notes` sections (`:163`, `:168`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-185251 | 20261220-185345 | paragraph block inserted between :243 and the Rejected heading; nothing else changed. Procedure corrected in Step 3b: scan revision updated to 6cb6370a6 (scan ran at landing HEAD after memrev011-015 landed; counts unchanged) and test_memory_docs_examples.py citation :22 -> :24 (memrev015 import shift) |
| 2 | Run the validation sequence (`rules/toolchain.md`), including the landing-commit graph re-run (`T-4`) | Completed | — | 20261220-185345 | check_adr_structure exit 0 with no adr_02_01_019 finding; check_docs_consistency --domain agent No issues; ref-table no drift; lint-imports 10 KEPT; pytest 456 passed; gates exit 0. Landing-commit graph re-run owed at commit time (counts pre-verified fan-in 1 fan-out 2, no cycle) |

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
- **Requirement ID**: `REQ-001` (re-verified counts with scan revision), `REQ-002` (merge-consequence artifact list), `REQ-003` (no merge, no approval text)
- **Source issue**: `issues/20261220-114224_memrev016_retrieval-helpers-merge-candidate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-124956_memrev016_retrieval-helpers-merge-candidate.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-170155
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
