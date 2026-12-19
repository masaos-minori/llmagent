## Goal

Add `TestGenerationCleanupHelpers` (new) to `tests/rag/ingestion/test_generation_lifecycle.py`: pin the leftover helper across the three temp kinds and another stem, pin the keep semantics, and pin the explicit retire-all semantics (REQ-005), with the two mutation checks recorded here (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `tests/rag/ingestion/test_generation_lifecycle.py` only.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: no test calls `cleanup_other_generations` directly today; leftover cleanup is only partly tested — `test_leftover_temp_removed_by_next_run` covers a chunk temp leftover, no test covers a manifest or pointer temp leftover (Plan Step 2 correction honored); `TestGenerationScopedLayout`, the atomic-write tests and the lifecycle tests pin the on-disk names and stay unmodified (REQ-004 via the seq 01/02 rows).
- Sequencing: the keep-semantics, retire-all (against today's accidental `keep=""` behavior expressed as the helper contract after seq 01 lands the `None` branch) and leftover-helper tests are written in phase 1 where runnable against the current code, and the helper-shape tests land with the seq 01/02 edits; the whole suite stays green at every commit in the batch (Plan phases 1-2).
- This row is a Plan target row, not a companion (no other row names this test file in this Plan; the chunkrev007 companion for the same file lives in that Plan's own procedure).

## Design decisions

- Direct helper tests (Plan Tests): the tests call `leftover_temp_files` and `cleanup_other_generations` directly, so the vocabulary contract is pinned independently of the splitter's control flow (REQ-005).
- The writer-to-recovery round trip (write a manifest temp through `temp_path_for`, recover it through `leftover_temp_files`) pins that helper and writer agree without naming literals (REQ-007).

## Alternatives considered

N/A: the Plan fixed the four-part test class (Tests section).

## Implementation
### Target file
`tests/rag/ingestion/test_generation_lifecycle.py`

### Procedure
1. Add `TestGenerationCleanupHelpers` (new) with the leftover test: create a chunk temp, a manifest temp and a pointer temp for one stem plus the same kinds for another stem, and assert `leftover_temp_files` returns exactly the three of the first stem (REQ-005).
2. Add the keep test: two generations of a stem plus an unrelated file; `cleanup_other_generations(chunk_dir, stem, keep_id)` removes the other generation's chunk files and manifest and keeps the named generation, the unrelated file, and other stems (REQ-005).
3. Add the retire-all test: the same fixture with `keep=None` removes every generation file and manifest of the stem and leaves unrelated files and other stems (REQ-005).
4. Add the round-trip test: build a manifest temp name through `temp_path_for`, write it, and assert `leftover_temp_files` finds it (REQ-007).
5. Run the two mutation checks with evidence recorded and restore (Plan Tests): change the manifest suffix constant — the round trip stays green because both sides read the constant; remove the `None` branch of `cleanup_other_generations` — the retire-all test fails (REQ-007).

### Method

One new test class using the module's existing tmp fixtures; `TestGenerationScopedLayout`, `test_leftover_temp_removed_by_next_run`, the atomic-write tests and the lifecycle tests stay unmodified (REQ-004).

### Details

Phase-1 runs: the keep-semantics test runs green against the current signature (passing a real id); the leftover and round-trip tests land together with the seq 01 helpers, keeping the suite green at every step of the batch.

## Compatibility considerations

No production code changes in this row; all kept tests pass unmodified throughout (REQ-004 via seq 01/02).

## Security considerations

N/A: tests only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_generation_lifecycle.py -q` — green at every phase step (Plan phases 1-2).
- Both mutation results recorded with restore confirmed clean (REQ-007, AC-3).
- `uv run pytest tests/rag/ingestion -q` — green (Plan phase 4, shared).

## Completion criteria

AC-2/AC-3: the leftover helper test covers all three temp kinds and another stem; the retire-all test fails under the stated mutation; all kept tests unmodified and green.

## Out of Scope

The helper implementations (seq 01), the call-site edits (seq 02), the docs sentence (seq 04), glob metacharacters in a stem (UNK-03), and the on-disk names themselves (UNCHANGED).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120144 | 20261219-120144 | TestGenerationCleanupHelpers added with the four tests per procedure steps 1 to 4, and the import block extended with the helper names. The keep and retire-all parts ran green against unchanged code in phase 1 before the seq 01 helpers existed. |
| 2 | Add or update tests per Validation plan (this row is the test update) | Completed | 20261219-120144 | 20261219-120144 | 20 passed at every phase step, kept tests unmodified per REQ-004. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120144 | 20261219-120144 | Mutation evidence recorded with restore clean, shared with seq 01, mutation 1 keeps the round trip green, the mutation 2 as stated is behaviorally neutral and the semantic flip fails the retire-all test, assert 0 == 6. check_contract_drift clean. Full batch gate recorded at batch close. |
| 4 | N/A: test-only row, no documentation change | N/A | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-005` (direct helper tests), `REQ-007` (mutation evidence); supports `REQ-004` via the kept unmodified tests
- **Source issue**: issues/20261215-004510_chunkrev010_generation-vocabulary-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190114_chunkrev010_generation-vocabulary-literals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231510
- **Related target files**: `tests/rag/ingestion/test_generation_lifecycle.py`
