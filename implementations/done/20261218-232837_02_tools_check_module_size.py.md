## Goal

Run the module size gate `tools/check_module_size.py` as the verification of the chunk allocation decision and record its output in the Plan's Evidence — the gate itself is not modified (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- No change: `tools/check_module_size.py` is the gate to run (Plan row: "No change (gate to run)").
- Record: the gate output in the Plan's Evidence section (`plans/done/20261217-190355_chunkrev013_chunk-strategy-module-split.md`).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claim with a live run: `uv run python tools/check_module_size.py` prints "ALL OK - every scripts/ module is at most 32768 B." and `tools/check_module_size_baseline.txt` holds no chunk-module entry (the gate reports violations and stale baseline entries; neither exists for the chunk side today).
- `check_evidence_freshness.py` reports this Plan's evidence paths unchanged at this cycle; no Plan correction needed.
- Sequencing: run the gate once, after the other chunk Plans' code procedures in this batch have been implemented, so the recorded result covers the post-implementation state (sibling procedure `implementations/20261218-232837_01_...` carries the size measurements).

## Design decisions

- Gate-as-verification (Plan row): the procedure's deliverable is the recorded gate output, not a gate change; a violation would be a finding for the editing procedure, not a reason to move the threshold here (Plan Out-of-Scope keeps threshold questions — UNK-03 — open).

## Alternatives considered

N/A: the Plan records no alternative to running the gate; introducing a stricter internal target is UNK-03, left open.

## Implementation
### Target file
`tools/check_module_size.py`

### Procedure
1. After the batch's code procedures have been implemented, run `uv run python tools/check_module_size.py` and record the full output in the Plan's Evidence section (REQ-002).
2. Confirm the output shows no violation and no stale baseline entry for `chunk_splitter.py`, `chunk_english.py`, `chunk_utils.py`, `chunk_japanese.py` or `pipeline_utils.py` (AC-2).

### Method

One gate run plus evidence recording; no change to the gate or its baseline file (Plan row: "No change (gate to run)").

### Details

Today's reference output (20261218, pre-batch): "ALL OK - every scripts/ module is at most 32768 B." Any deviation after the batch is reported to the owner, not fixed by editing the gate here.

## Compatibility considerations

No repository change; `tools/check_module_size_baseline.txt` is untouched unless a violation appears (which would be reported, not auto-corrected).

## Security considerations

N/A: gate run and recording only.

## Rollback considerations

N/A: nothing to roll back (the Evidence record is additive text in the archived Plan).

## Validation plan

- `uv run python tools/check_module_size.py` — clean output recorded (REQ-002, AC-2).
- `uv run python tools/run_validation_gates.py` — green (Plan phase context).

## Completion criteria

AC-2: the recorded gate output shows no violation and no stale baseline entry for the chunk-side modules, and the gate and baseline file are unchanged.

## Out of Scope

Threshold-rule changes or a hard internal size target (UNK-03), any merge or split (UNK-01 decision taken: none), and the size measurements themselves (sibling procedure seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details (here: the gate run and recording; no file change) | Completed | 20261219-120149 | 20261219-120149 | Gate run after the batch code procedures landed, output "ALL OK - every scripts/ module is at most 32768 B.", recorded in the Plan with the sizes recorded by seq 01. No violation and no stale baseline entry for the five chunk-side modules, the gate and its baseline file unchanged.; full gate run at batch close, full suite green, diff-cover 90 percent pass, mypy green after the cast fix at the chunkrev011 seam, pre-commit green |
| 2 | N/A: gate-run row, no tests added | N/A | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120150 | 20261219-120150 | Fast gates green for the changed files; the full suite run is recorded at batch close. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-120150 | 20261219-120150 | Evidence recording happens in the archived Plan |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-002` (size gate clean, output recorded)
- **Source issue**: issues/20261215-004513_chunkrev013_chunk-strategy-module-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190355_chunkrev013_chunk-strategy-module-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-232837
- **Related target files**: `tools/check_module_size.py`
