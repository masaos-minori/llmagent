## Goal

Lock the single definition from the test side: keep `tests/agent/memory/test_memory_docs_examples.py` asserting truncation against the shared binding rather than a restated literal, and add a contract test asserting that the extraction default and the DTO enforcement resolve to the same value (Plan `REQ-004`).

## Scope
**Release unit**: single definition, readers, and tests

- In scope: a new test method in `class TestEpisodicEventSchema` (`:48-124`) and the import block (`:9-24`).
- Out of this document: the three production edits (seq 01-03, same release unit) and the existing assertion at `:103`, which already asserts against the `SUMMARY_MAX_CHARS` binding and needs no edit.

## Assumptions

- Cross-plan region overlap, compatible and sequenced: this file is also targeted by `implementations/20261220-163556_04_tests_agent_memory_test_memory_docs_examples.py.md` (memrev012), which edits `class TestMemorySnippetSchema` (`:125-144`) for the `MemorySnippet.source` removal. This document touches `TestEpisodicEventSchema` and the imports only. Verified 2026-12-20 that the two regions do not intersect.
- Verified 2026-12-20: `:17` already imports `SUMMARY_MAX_CHARS` from `agent.memory.models` and `:103` asserts `len(event.summary) == SUMMARY_MAX_CHARS + 1`, so "assert the truncation against the single definition" is satisfied through the binding seq 02 rewires; the new work is the tie test. `tests/agent/test_config_dataclasses.py:491-501` stays the untouched content-rule control (Plan fallout record).

## Design decisions

- The contract test reads the extraction default through `inspect.signature(_make_summary).parameters["max_chars"].default` and compares it, together with `SUMMARY_MAX_CHARS`, to `MEMORY_MAX_SUMMARY_CHARS`: comparing the three names directly is what "resolve to the same value" means, and a behavioral length check on `_make_summary("x" * 300)` would re-derive the value instead of tying the bindings.
- The test lives in `TestEpisodicEventSchema` next to `test_summary_and_content_use_the_length_rule` (`:96-104`), because the DTO enforcement side of the tie is that class's subject.

## Alternatives considered

- A new test file for the contract: rejected - the Plan's row names this file as the fourth target, and splitting would add an unlisted file to the release unit (`AGENTS.md` Global Rule 5).

## Implementation
### Target file
`tests/agent/memory/test_memory_docs_examples.py`

### Procedure
1. Add `import inspect` to the stdlib import block (`:9-10`).
2. Add `from agent.memory.extract import _make_summary` and `from shared.memory_defaults import MEMORY_MAX_SUMMARY_CHARS` to the import block (`:12-24`, first-party group).
3. Add the contract test method to `class TestEpisodicEventSchema` (`:48-124`), after `test_summary_and_content_use_the_length_rule` (`:96-104`), with the body in Details.
4. Leave `:103` and every other test unchanged.

### Method
Test addition. The new method fails (ImportError) until seq 01-03 land, so it lands in the same commit as the release unit; no existing assertion changes behavior.

### Details
New method:

```python
    def test_summary_rule_has_one_definition(self):
        default = inspect.signature(_make_summary).parameters["max_chars"].default
        assert SUMMARY_MAX_CHARS == MEMORY_MAX_SUMMARY_CHARS
        assert default == MEMORY_MAX_SUMMARY_CHARS
```

- Import placement keeps ruff's `I` rules clean: `inspect` after `dataclasses` in the stdlib block; `agent.memory.extract` after `agent.memory.enums` alphabetically; `shared.memory_defaults` after the `agent.*` block.
- `_make_summary` is private but the test package already imports private helpers elsewhere in `tests/agent/memory/` (`tests/agent/memory/test_mapper.py:14` imports `_floats_to_blob`), so importing it here follows the domain's test convention.

## Compatibility considerations

- memrev012's procedure on this file (its seq 04) changes `TestMemorySnippetSchema` lines; both edits can land in either order, with the imports merged if both add import lines (memrev012's seq 04 removes no import this document relies on).
- `tests/agent/test_config_dataclasses.py` content pins (`:491-501`) stay green untouched: `CONTENT_MAX_CHARS` keeps its binding to `MEMORY_MAX_CONTENT_CHARS` (seq 02 step 4).

## Security considerations

- N/A: test code; no runtime behavior change.

## Rollback considerations

- N/A as a standalone revert: this document is the release unit's gate; revert seq 01-04 together.

## Validation plan

1. `uv run pytest tests/agent/memory/test_memory_docs_examples.py -q`
2. `uv run pytest tests/agent/memory/ tests/agent/test_config_dataclasses.py -q` (`AC-5`)
3. `uv run ruff check tests/agent/memory/test_memory_docs_examples.py` and `uv run mypy tests/agent/memory/test_memory_docs_examples.py`
4. `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- The new method asserts `SUMMARY_MAX_CHARS` and the `_make_summary` default both equal `MEMORY_MAX_SUMMARY_CHARS` and passes (`AC-4`); `:103` keeps asserting against the binding rather than a literal (`REQ-004`).

## Out of Scope

- The production edits (seq 01-03); the `TestMemorySnippetSchema` changes memrev012 owns; every other test file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the contract test per Implementation > Procedure/Details | Completed | 20261220-181118 | 20261220-181735 | Same commit as seq 01-03 inspect+_make_summary+MEMORY_MAX_SUMMARY_CHARS imports added per ruff I grouping; contract test added after test_summary_and_content_use_the_length_rule; :103 untouched |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261220-181735 | ruff format/check + mypy Pass; docs_examples 18 passed (17+1 new); AC-5 memory+config_dataclasses 456 passed; unit-end full filtered suite + diff-cover Pass |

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
- **Requirement ID**: `REQ-004` (assert against the single definition; contract test ties both consumers)
- **Source issue**: `issues/20261220-114223_memrev015_models-duplicate-length-constants.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-124453_memrev015_models-duplicate-length-constants.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-165520
- **Related target files**: `tests/agent/memory/test_memory_docs_examples.py`
