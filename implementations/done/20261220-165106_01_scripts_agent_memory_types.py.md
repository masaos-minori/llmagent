## Goal

Rewrite the module docstring of `scripts/agent/memory/types.py` so it names what the module owns today - the embedding result and failure-kind types - and drops the retired semantic-layer claim (Plan `REQ-001`), while changing no symbol, import, or file placement (`REQ-003`).

## Scope
**Release unit**: docstring rewrite and baseline row deletion

- In scope: the module docstring at `scripts/agent/memory/types.py:2-5`.
- Out of this document: the baseline row deletion (`tools/check_docstrings_baseline.txt`, seq 02, same release unit), the post-change `ADR-019` count report (`REQ-004`, a report written during implementation), and the symbols the module declares (`:12-22` `EmbeddingErrorKind`, `:26-29` `EmbeddingResult`), which stay exactly as they are.

## Assumptions

- Plan dependency: the Plan's `Depends on` bullet names `plans/20261220-123259_memrev013_memory-package-all-surface.md` (now `plans/done/`), whose procedure `implementations/20261220-164640_01_scripts_agent_memory___init__.py.md` removes the package edge `scripts/agent/memory/__init__.py:35`. The `ADR-019` count for `agent.memory.types` must be reported after that code lands, per `AC-4`; this document does not merge anything.
- `UNK-01` (non-blocking): the recorded decision is to keep the module in place and correct the docstring now; the merge decision stays with the owner with the post-change count as input. No target row depends on the answer.
- `UNK-02` (non-blocking): `scripts/agent/config_dataclasses.py:239` carries "Persistent semantic memory layer settings." (verified 2026-12-20) and is outside this Plan's target set; filing a separate finding for it is an owner decision.
- Plan corrections made in Step 3a of this cycle: the `Problem` sentence that cited `scripts/agent/memory/models.py:113` was split, and the `Documentation Impact` occurrence was given its full path, because both citations read as claims about the wrong file. Verified 2026-12-20: `models.py:113` does document a semantic value as current and the snippet-source Plan's seq 02 removes it; `docs/23_agent/agent_13_reference-api-generated.md:52` reproduces the MemoryConfig docstring. `tools/check_plan_citations.py --drift` now reports 0 `absent`.

## Design decisions

- The docstring keeps the multi-line shape the neighboring memory modules use (`scripts/agent/memory/snippet_filter.py`): the first line carries the `path — description` statement within the `rules/coding.md` 88-column convention, and the embedding-path ownership goes in the body. `tools/check_docstrings.py:96-118` requires the `scripts/agent/memory/types.py` prefix, exactly one em-dash separator, and a description of at least `MIN_DESC_LENGTH` (4) characters, so the body must contain no further em-dash.
- Wording names the two declared types rather than a layer, so the docstring cannot be read as claiming a semantic memory layer exists (`REQ-001`).

## Alternatives considered

- A single-line docstring containing the whole ownership statement; rejected: the description half would need 60 or more columns after the 31-column `scripts/agent/memory/types.py — ` prefix, exceeding the 88-column limit.
- Merge `types.py` into `scripts/agent/memory/embedding_client.py` now; rejected per `ADR-019`: the merge needs per-candidate owner approval and the post-change importer count is not a fact until the package-surface change lands (`UNK-01`).

## Implementation
### Target file
`scripts/agent/memory/types.py`

### Procedure
1. Replace the module docstring (`:2-5`) with the text in Details.
2. Leave the shebang (`:1`), the imports (`:7-10`), and both declarations unchanged.

### Method
Docstring-only edit. The file is 780 B and declares only `EmbeddingErrorKind` (`:12-22`) and `EmbeddingResult` (`:26-29`); `REQ-003` and `AC-3` require the diff to contain no symbol, import, or placement change, so no other part of the file is touched.

### Details
Replacement docstring body:

```python
"""scripts/agent/memory/types.py — Embedding result and failure-kind types.

The embedding path's own outcome vocabulary: `EmbeddingResult` carries one attempt's
result and `EmbeddingErrorKind` names why an attempt produced no vector.
"""
```

- The first line is 71 columns; each body line is at most 83 columns.
- Exactly one em-dash appears in the whole docstring, so `tools/check_docstrings.py` splits it into exactly two parts (`:109-114`).
- The words `semantic` and `semantic memory` do not appear anywhere in the file after the change.

## Compatibility considerations

- `tools/check_docstrings_baseline.txt:44` records `missing separator` for this file; once the docstring passes, that row is a stale entry and the checker fails on it, so seq 02 must land in the same commit (`tests/tools/test_check_docstrings.py::test_stale_baseline_entry_fails` is the behavior that proves it).
- No generated artifact quotes the module docstring: `grep -rn "persistent semantic memory" docs/ registry/` returns nothing (verified 2026-12-20), and `tools/generate_reference_table.py --check` reports no drift at HEAD, so no reference regeneration is needed.

## Security considerations

- N/A: docstring text; no behavior, type, or trust boundary changes.

## Rollback considerations

- Revert the single commit together with seq 02: reverting only the docstring leaves a baseline row that no longer matches a real violation, which the checker reports as a stale entry.

## Validation plan

1. `uv run python tools/check_docstrings.py` passes with no finding for this file (after seq 02 lands)
2. `uv run pytest tests/agent/memory/ -q` (`REQ-005`)
3. `uv run python tools/check_docs_consistency.py` reports no memory-domain finding
4. `uv run ruff check scripts/agent/memory/types.py` and `uv run mypy scripts/agent/memory/types.py`
5. `git diff --stat` shows no symbol, import, or file placement change (`AC-3`)
6. `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- The docstring is a `path — description` statement naming the embedding result and failure-kind types, states no retired layer, and stays within 88 columns per line (`AC-1`); no symbol, import, or placement changed (`AC-3`); the docstring checker passes once seq 02 lands (`AC-2`); the memory suite and docs consistency check stay green (`AC-5`).

## Out of Scope

- Any merge of `scripts/agent/memory/types.py`, `enums.py`, or `exceptions.py` (`ADR-019` per-candidate approval); the package re-export surface (`plans/20261220-123259_memrev013_memory-package-all-surface.md`); the MemoryConfig docstring wording in `scripts/agent/config_dataclasses.py:239`; the `RetrievalMode` vocabulary decision; the production deploy handoff (user's decision, Plan Phase 2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-180020 | 20261220-180057 | Same commit as seq 02 docstring rewritten to path — description naming EmbeddingResult/EmbeddingErrorKind; 71/83-column lines; no semantic wording left; diff 3+/2- docstring-only (AC-3) |
| 2 | Add or update tests per Validation plan | Completed | — | 20261220-180057 | No new test in this Plan; seq 02's checker run is the gate no new test in this Plan; seq 02's checker run is the gate |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-180057 | 20261220-180700 | ruff/mypy Pass; tests/agent/memory 352 passed; check_docs_consistency --domain agent No issues; check_docstrings exit 1 solely from the stale baseline row attributed to seq 02; unit-end full run pending end-of-unit run passed: full filtered suite + diff-cover Pass; check_docstrings exit 0 after seq 02 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261220-180057 | No docs row in this Plan; report the post-change `ADR-019` count (`REQ-004`) N/A docs; REQ-019 count report: agent.memory.types fan-in 1 (was 2) after memrev013 landed - below ADR-019 merge floor only as report input, no merge executed |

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
- **Requirement ID**: `REQ-001` (docstring states current ownership), `REQ-003` (no symbol, import, or placement change)
- **Source issue**: `issues/20261220-114222_memrev014_types-docstring-stale-claim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-123905_memrev014_types-docstring-stale-claim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-165106
- **Related target files**: `scripts/agent/memory/types.py`
