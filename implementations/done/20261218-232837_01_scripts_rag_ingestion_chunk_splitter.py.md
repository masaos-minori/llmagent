## Goal

Record the chunk allocation decision on the measurement subject `scripts/rag/ingestion/chunk_splitter.py`: re-measure the chunk-side module sizes after the batch's edits land, run the ingestion tests, and record the outputs in the Plan's Evidence — this procedure changes no file (REQ-001, REQ-002, REQ-003, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- No change: `scripts/rag/ingestion/chunk_splitter.py` is the measurement subject only (Plan row: "No change (measurement subject)").
- Record: the re-measured sizes and gate/test outputs in the Plan's Evidence section (`plans/done/20261217-190355_chunkrev013_chunk-strategy-module-split.md`).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims with re-measured values: `chunk_splitter.py` 29708 B (unchanged since the evidence revision — the earlier chunkrev procedures in this batch are documents, not code edits, so the module has not been touched yet), `chunk_english.py` 4995 B, `chunk_utils.py` 5866 B, `chunk_japanese.py` 8881 B, `pipeline_utils.py` 20510 B (the Plan's 18826 B figure is stale from the 20261218 merge batch, noted in the sibling pipeline_utils procedures); `check_module_size.py` reports ALL OK and `tools/check_module_size_baseline.txt` has no chunk module entry (verified live).
- Plan Background drift (verified): `chunk_preparation.py` no longer exists — it was merged into its concern owners in commit `c91936fb6`; `chunk_grouping.py` now measures 4445 B (Plan Background recorded 3615/4338 B for the pair). The Background's "neighbouring modules" sentence is a historical measurement; the decision itself (no merge, no split) is unaffected. The Plan needs no correction: its In-Scope text already says "re-measuring".
- UNK-01 recommendation taken (the Issue's conclusion stands): no merge of `chunk_english.py` into `chunk_utils.py` or `chunk_grouping.py`, no new module, no split of `chunk_splitter.py` — 3060 B headroom against the 32768 B gate today. UNK-02 (configuration seam) and UNK-03 (internal size target) stay owner decisions; UNK-02 would become a separate Issue only if the owner selects it.
- Sequencing: the Plan records the conclusion before the other chunk Plans are implemented (its Background), and the dependency tool reports it `Ready` at position 13 with no prerequisite; the measurement step, however, is executed last in this batch so the recorded numbers reflect the post-implementation state (Plan Background: the batch Plans grow and shrink `chunk_splitter.py` by small amounts).

## Design decisions

- Measurement-only procedure (Plan recommendation, UNK-01): the procedure's deliverable is recorded evidence plus a decision statement, not a code change (REQ-001).

## Alternatives considered

N/A: merging the small modules or splitting `chunk_splitter.py` are recorded and rejected in the Plan (UNK-01).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. After the other chunk Plans' procedures in this batch have been implemented, re-measure: `wc -c scripts/rag/ingestion/chunk_splitter.py scripts/rag/ingestion/chunk_english.py scripts/rag/ingestion/chunk_utils.py scripts/rag/ingestion/chunk_japanese.py scripts/rag/ingestion/pipeline_utils.py` and record the numbers (REQ-002).
2. Confirm no module was created or merged by the batch: `ls scripts/rag/ingestion/` shows the same module set as today plus no new chunk module (REQ-001, REQ-004).
3. Record in the Plan's Evidence section: the sizes, the gate result from the seq 02 procedure's run, the `uv run pytest tests/rag/ingestion -q` result, and the decision statement — no merge, no split, the configuration seam stays an owner decision for a separate Issue (REQ-003, REQ-004).

### Method

Measurement and recording only; no file under `scripts/rag/ingestion/` is created, modified or deleted by this procedure (REQ-001).

### Details

Today's pre-batch baseline for comparison: `chunk_splitter.py` 29708 B (3060 B headroom). If a batch edit pushes any module past the gate, the seq 02 gate run reports it and the executor must report, not resize (the gate violation would be a finding for the editing procedure, not this one).

## Compatibility considerations

No repository change; the ingestion tests must pass unchanged as part of the evidence (REQ-003).

## Security considerations

N/A: measurement and recording only.

## Rollback considerations

N/A: nothing to roll back (the Evidence record is additive text in the archived Plan).

## Validation plan

- `uv run pytest tests/rag/ingestion -q` — green; output recorded (REQ-003).
- `git status --short scripts/rag/ingestion` shows no change attributable to this Plan (Plan phase 2, REQ-001).
- `uv run python tools/run_validation_gates.py` — green (Plan phase context; the gate run itself is the seq 02 procedure).

## Completion criteria

- AC-1: `git status --short scripts/rag/ingestion` confirms this Plan changed nothing.
- AC-2: the gate reports no violation and no stale baseline entry for the chunk modules; sizes, gate and test outputs are recorded in the Plan's Evidence with the decision statement (REQ-004).

## Out of Scope

Any merge or split (UNK-01 decision taken: none), the configuration validation seam (UNK-02, separate Issue if the owner chooses), `chunk_grouping.py` (ingester batch), `content_extractor.py` and `language_resolver.py` (crawler batch), and `pipeline_utils.py` as a whole.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details (here: the measurement and recording steps; no file change) | Completed | 20261219-120148 | 20261219-120148 | Measurement-only cycle, no file changed by this procedure. Re-measured last in the batch after the code procedures of chunkrev009 to chunkrev014 landed, chunk_splitter.py 31248 B, chunk_english.py 5112 B, chunk_utils.py 5853 B, chunk_japanese.py 9380 B, pipeline_utils.py 21335 B. Headroom fell from 3060 B to 1520 B, still under the gate, reported as a watch item and not resized. ls scripts/rag/ingestion/ shows the same module set, no chunk module created or merged. Output recorded in the Plan, finding, the Plan has no Evidence heading, so the record is placed as a dated measurement block at the end of Background, which is where this Plan keeps its measurements. |
| 2 | N/A: measurement row, no tests added | N/A | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120148 | 20261219-120148 | pytest tests/rag/ingestion -q green, 627 passed. AC-1 verified, the changes under scripts/rag/ingestion are the four files edited by the other batch procedures, none attributable to this Plan, which wrote only to plans/done/. Fast gates green for the changed files. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-120149 | 20261219-120149 | Evidence recording happens in the archived Plan |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-001` (no file change), `REQ-002` (size gate evidence), `REQ-003` (test evidence), `REQ-004` (decision recorded)
- **Source issue**: issues/20261215-004513_chunkrev013_chunk-strategy-module-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190355_chunkrev013_chunk-strategy-module-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-232837
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`
