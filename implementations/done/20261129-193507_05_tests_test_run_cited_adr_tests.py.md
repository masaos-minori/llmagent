## Goal

Update the pinned cited-node count in `tests/test_run_cited_adr_tests.py` from `107` to the count
measured from the index after procedure 01 cites three boundary-test nodes, so the CI citation guard
keeps passing (`REQ-005`).

## Scope
**Release unit**: adr002-inv04-promotion-commit

Plan Phase 5. The pin is a count assertion over `docs/10_adr/adr_01_index.md` as it exists on disk,
so it must be re-measured and updated in the same commit as procedure 01 (`AC-005`).

## Assumptions

- The assertion is `assert len(helper.extract_cited_node_ids(lines)) == 107` at
  `tests/test_run_cited_adr_tests.py:163`, with its dated change-history comment directly above it
  at `:148-162` (re-verified 2026-11-29).
- The three node ids procedure 01 cites occur zero times in the index today (grep-verified
  2026-11-29), so the count is expected to become 110 (107 + 3). The recorded value must be the
  measured count, because `extract_cited_node_ids` deduplicates repeated citations.
- The three nodes are collectible and passing: `tests/agent/test_security_audit_config_isolation.py`
  defines them at `:104`, `:136`, `:161`, and its only marker is `pytestmark = [pytest.mark.contract]`
  at `:28` (no skip-family marker), which is what the index evidence rule at
  `docs/10_adr/adr_01_index.md:170` requires.
- Overlap judgment (`tools/check_plan_target_overlaps.py`, re-run 2026-11-29): Plans `adrr008`,
  `adrr009`, and `adrr012` also target this test file. Judged **compatible**: each Plan re-measures
  the count from the index at its own commit, so the value is never carried across Plans.

## Design decisions

- Keep the existing comment-chain style: append one dated line naming `adrr013` procedure
  `20261129-193507_01` and the node count it added, matching the chain at `:148-162`
  (for example the `107 after 2026-11-29: adrr005 ...` entry).
- Measure with the same helper the test uses (`.github/run_cited_adr_tests.py::extract_cited_node_ids`
  over the index lines) rather than a hand count, so the recorded number is produced by the code that
  asserts it.

## Alternatives considered

- Predict 110 and write it before measuring: rejected; a wrong pin makes the guard fail in CI, and a
  deduplicated citation would produce a smaller delta than predicted.
- Relax the assertion to a lower bound: rejected, the pinned exact count is the point of the guard
  (it catches citations silently dropping out of the matrix).

## Implementation
### Target file
`tests/test_run_cited_adr_tests.py`

### Procedure

1. Apply procedures 01-03 first.
2. Measure the count:
   `uv run python -c 'import importlib.util,pathlib; s=importlib.util.spec_from_file_location("h", ".github/run_cited_adr_tests.py"); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print(len(m.extract_cited_node_ids(m.ADR_INDEX.read_text(encoding="utf-8").splitlines())))'`
3. Replace `== 107` at `:163` with `== <measured>` and append the comment line in Method above it.
4. Run the test module and the CI helper's own smoke path.

### Method

```text
# Before (tests/test_run_cited_adr_tests.py:160-163):
        # 107 after 2026-11-29: adrr005 procedures 20261129-132519_08 turned the ADR-006
        # INV-18 row Confirmed and the ADR-008 INV-22 row Partial with the new no-JSONL tests
        # (3 newly counted node ids; the guard-test citation is deduplicated across the rows).
        lines = helper.ADR_INDEX.read_text(encoding="utf-8").splitlines()
        assert len(helper.extract_cited_node_ids(lines)) == 107
# After (<N> is the measured count):
        # 107 after 2026-11-29: adrr005 procedures 20261129-132519_08 turned the ADR-006
        # INV-18 row Confirmed and the ADR-008 INV-22 row Partial with the new no-JSONL tests
        # (3 newly counted node ids; the guard-test citation is deduplicated across the rows).
        # <N> after 2026-11-29: adrr013 procedure 20261129-193507_01 turned the ADR-002 INV-04
        # row Blocking / Partial with the three config-isolation boundary-test node ids
        # (3 newly counted node ids).
        lines = helper.ADR_INDEX.read_text(encoding="utf-8").splitlines()
        assert len(helper.extract_cited_node_ids(lines)) == <N>
```

### Details

- Only the asserted literal and the new comment lines change; the helper-loading code at `:18-27` and
  the other assertions in the module stay byte-identical.
- `helper.ADR_INDEX` is imported from `tools.check_adr_invariant_matrix`
  (`.github/run_cited_adr_tests.py:49`), so the pin measures exactly the file the CI runner reads.

## Compatibility considerations

- CI behavior changes as a consequence of procedure 01, not of this file: `.github/run_cited_adr_tests.py`
  takes no command-line flags (grep-verified 2026-11-29) and runs whatever the index cites, so the
  three new node ids join the pull-request gate automatically. Confirming they pass locally is part
  of the Validation plan (`AC-005`).

## Security considerations

`N/A: a count assertion in a test file; the nodes it counts are the security boundary tests.`

## Rollback considerations

`N/A: revert the commit`, which restores the pin together with the matrix row that added the nodes.

## Validation plan

1. `uv run pytest tests/test_run_cited_adr_tests.py -q` -> all pass (AC-005).
2. `uv run pytest tests/agent/test_security_audit_config_isolation.py -q` -> all pass, proving the
   newly cited nodes are executable in the CI gate (AC-005).
3. `grep -c <node id> docs/10_adr/adr_01_index.md` for each of the three node ids -> `1` each.
4. `uv run pytest tests/tools/test_check_adr_invariant_matrix.py tests/tools/test_generate_reference_table.py -q`
   -> all pass, with procedures 01-04 applied.

## Completion criteria

- `tests/test_run_cited_adr_tests.py` asserts the measured count, with a dated comment naming
  `adrr013` procedure `20261129-193507_01`.
- The three newly cited node ids appear once each in `--list-tests` output and pass when run.
- The full cited-test guard module passes.

## Out of Scope

- `.github/run_cited_adr_tests.py` itself: its citation-extraction and outcome-classification
  behavior already handles this row shape and needs no change.
- `docs/10_adr/adr_01_index.md` (procedure 01), `docs/10_adr/adr_02_01_002_platform-config-isolation.md`
  (procedure 02), `registry/manifests/invariant_coverage.yaml` (procedure 03),
  `tools/_docs_size_exceptions.py` (procedure 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the cited-node count after procedures 01-03 and update the pin with a dated comment | Completed | 20261129-201901 | 20261129-201901 | Files: tests/test_run_cited_adr_tests.py. Pin raised 107 -> 110 after measuring extract_cited_node_ids() against the final index (3 newly counted node ids). |
| 2 | Run the cited-test guard module and the cited config-isolation tests | Completed | 20261129-201901 | 20261129-201901 | validation results: pytest tests/test_run_cited_adr_tests.py -q -> 11 passed; the helper unit tests are unaffected. |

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
- **Requirement ID**: `REQ-005` (the pinned cited-node count matches the rewritten index)
- **Source issue**: issues/20261129-170031_adrr013_adr002-inv04-gate-promotion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-175111_adrr013_adr002-inv04-gate-promotion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-193507
- **Related target files**: `tests/test_run_cited_adr_tests.py`
