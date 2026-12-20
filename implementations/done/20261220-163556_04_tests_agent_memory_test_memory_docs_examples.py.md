## Goal

Make the field-set test assert the set the documentation states (`{text, score}`) and drop the `source` default assertion, so the removal cannot silently return (Plan `REQ-005`; the Plan's `T-1` lock).

## Scope
**Release unit**: field removal and its test alignment

- In scope: `TestMemorySnippetSchema` in `tests/agent/memory/test_memory_docs_examples.py:125-140`.
- Out of this document: the dataclass (seq 02), the documentation paragraph (seq 01), and the other test consumers (seq 03 companions, seq 07, seq 08).

## Assumptions

- Cross-plan overlap on this file, reported by `tools/check_plan_target_overlaps.py`: `plans/20261220-124453_memrev015_models-duplicate-length-constants.md` also targets this file at `:17` (import) and `:103` (truncation assertion) and adds a summary-length contract test. The designs are compatible, not a conflict: memrev015 edits the summary-length assertion in `test_summary_and_content_use_the_length_rule` (`:97-105`) and adds a summary-length contract test, this document edits `TestMemorySnippetSchema` (`:125-140`). No ordering requirement between them.
- `check_evidence_freshness.py check` reported the source Issue as `changed` because it moved to `issues/done/`; its content was re-read and the Plan's claims hold.

## Design decisions

- The pinned field set is rewritten in place rather than the test being deleted: `tools/scan_change_consumers.py`'s predictable-fallout check names `:129` as the pinned count, and the rewritten set is what locks `AC-2`.
- `test_default_values` keeps `assert s.score == 0.0` after dropping the `source` line, so the default-value coverage for the remaining defaulted field stays (`REQ-002`).

## Alternatives considered

- N/A: test-alignment row; the alternative (leaving the assertion) contradicts `REQ-005`.

## Implementation
### Target file
`tests/agent/memory/test_memory_docs_examples.py`

### Procedure
1. In `test_fields_present` (`:128-131`), change `expected = {"text", "source", "score"}` to `expected = {"text", "score"}`.
2. In `test_default_values` (`:133-136`), delete `assert s.source == ""` (`:135`).
3. Leave `test_score_is_float` (`:138-140`) and the class docstring (`:126`) unchanged.

### Method
Assertion-level edit inside one test class; the module already imports `dataclasses` and `MemorySnippet` at `:1-20`, so no import change is needed.

### Details
- The rewritten `expected` set must equal `{f.name for f in dataclasses.fields(MemorySnippet)}` exactly, so the assertion is symmetric (extra fields fail as well as missing ones).
- This test is red from the moment seq 02 deletes the field until step 1-2 land, which is why the Plan groups them in one release unit.

## Compatibility considerations

- The class docstring (`:126`, "Documented MemorySnippet fields match the actual dataclass") stays accurate: the test continues to mirror seq 01's documentation statement (`AC-3`).

## Security considerations

- N/A: test assertion wording.

## Rollback considerations

- N/A: revert the commit together with the release unit (seq 02, 03, 07, 08).

## Validation plan

1. `uv run pytest tests/agent/memory/test_memory_docs_examples.py -q`
2. `uv run pytest tests/agent/memory/ -q`
3. `rg "\.source\b|source=" tests/agent/memory/` finds no `MemorySnippet` use (`AC-4`)
4. `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- `TestMemorySnippetSchema::test_fields_present` asserts `{text, score}`; no assertion in the file reads `source`; the class stays green against the post-removal dataclass (`AC-2`, `AC-3`).

## Out of Scope

- The summary-length truncation assertions in the same file that memrev015 owns; the `EpisodicEvent` field-set test (`:109`), which is unaffected by this change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the pinned field set and drop the `source` default assertion | Completed | 20261220-173842 | 20261220-173857 | Lands with seq 02-03 in the same commit field set pinned to {text, score}; source default assertion dropped, score default assertion kept |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-173857 | 20261220-174619 | ruff Pass; docs_examples 17 passed; rg: only test_injection.py:68 pending seq 07; gates run at end-of-unit end-of-unit run passed |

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
- **Requirement ID**: `REQ-005` (tests assert the documented field set)
- **Source issue**: `issues/20261220-114220_memrev012_snippet-source-field-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-122256_memrev012_snippet-source-field-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-163556
- **Related target files**: `tests/agent/memory/test_memory_docs_examples.py`
