## Goal

Make the `_make_summary` default in `scripts/agent/memory/extract.py` read the shared definition instead of the literal `120`, so the extraction path and the DTO enforcement share one value (Plan `REQ-002`).

## Scope
**Release unit**: single definition, readers, and tests

- In scope: the import line `scripts/agent/memory/extract.py:28` and the default parameter at `:165`.
- Out of this document: the shared entry (seq 01), the DTO binding (seq 02), and the tests (seq 04), all in the same release unit; the call site `:225`, which already relies on the default and needs no edit.

## Assumptions

- Verified 2026-12-20: `:28` is `from shared.memory_defaults import MEMORY_MAX_EVENTS_PER_SESSION`, `:165` is `def _make_summary(content: str, max_chars: int = 120) -> str:`, and `:225` calls `_make_summary(content)` with no explicit argument, so replacing only the default reaches every production call.
- `scripts/agent/extract/` (the standalone extract package) does not define or import `_make_summary` (`rg _make_summary scripts/ tests/ tools/` finds only `agent/memory/extract.py` and its callers), so no other summary path exists.

## Design decisions

- Extend the existing `shared.memory_defaults` import (`:28`) with `MEMORY_MAX_SUMMARY_CHARS` rather than adding an import statement: the module already carries this edge (Plan graph record: `agent.memory.extract` fan-out 4 unchanged), keeping `uv run lint-imports` at 10 kept contracts (`REQ-006`).
- The default stays a name with the same value, not a required parameter: callers such as `:225` keep calling `_make_summary(content)` unchanged, which is what `REQ-002` asks for ("Use the shared definition as the `_make_summary` default").

## Alternatives considered

- Pass the shared value explicitly at each call site and drop the default; rejected: it widens the diff beyond the Plan's row, and the documented API of `_make_summary` (`:166` "Return the first sentence or first max_chars characters") is a module-private helper whose default is its contract.

## Implementation
### Target file
`scripts/agent/memory/extract.py`

### Procedure
1. Extend the import at `:28` to `from shared.memory_defaults import MEMORY_MAX_EVENTS_PER_SESSION, MEMORY_MAX_SUMMARY_CHARS` (names in the file's existing sorted order).
2. Replace `max_chars: int = 120` at `:165` with `max_chars: int = MEMORY_MAX_SUMMARY_CHARS`.
3. Leave `:225`, the docstring, and every other part of the file unchanged.

### Method
Default-value substitution inside one file. The evaluated default changes from the literal `120` to the shared entry's value `120` (seq 01), so truncation output is byte-identical; the ellipsis behavior (`:169` `content[:max_chars].rstrip() + "\u2026"`) is untouched.

### Details
- After the change the only `120` in the two consumers is gone (`AC-2`); `rg "120" scripts/agent/memory/models.py scripts/agent/memory/extract.py` reports nothing.
- Import ordering: `MEMORY_MAX_EVENTS_PER_SESSION` sorts before `MEMORY_MAX_SUMMARY_CHARS`, so the extension keeps ruff's `I` rules clean inside the single import line.

## Compatibility considerations

- No importer of `_make_summary` outside `scripts/agent/memory/extract.py` exists in `scripts/` or `tools/` (verified 2026-12-20); `tests/agent/memory/test_memory_extract.py` exercises extraction through public entry points, and its summaries are unaffected because the value is identical.
- seq 04's contract test reads this default through `inspect.signature`; the parameter name `max_chars` (`:165`) must not be renamed by any later edit.

## Security considerations

- N/A: no change to summary content, length outcome, or trust boundaries.

## Rollback considerations

- Revert the whole release unit together (seq 01-04): reverting only this document restores the literal while seq 04's contract test asserts the shared binding.

## Validation plan

1. `uv run pytest tests/agent/memory/test_memory_extract.py tests/agent/memory/test_memory_docs_examples.py -q`
2. `rg "120" scripts/agent/memory/models.py scripts/agent/memory/extract.py` finds no summary rule (`AC-2`)
3. `uv run lint-imports` stays 10 contracts KEPT, 0 broken (`REQ-006`)
4. `uv run ruff check scripts/agent/memory/extract.py` and `uv run mypy scripts/agent/memory/extract.py`
5. `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- `_make_summary`'s default resolves to `MEMORY_MAX_SUMMARY_CHARS` from `scripts/shared/memory_defaults.py`, the call at `:225` is unchanged, and the extraction default and DTO enforcement resolve to the same value as asserted by seq 04 (`AC-2`, `AC-4`).

## Out of Scope

- The shared entry (seq 01); the DTO binding and comment (seq 02); the tests (seq 04); `ExtractionPolicy` values and importance scoring; any `ADR-019` merge for this package.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-180915 | 20261220-181017 | Lands after or with seq 01 default now MEMORY_MAX_SUMMARY_CHARS; import wrapped by ruff format (single line would be 90 cols), sorted order kept; :225 call untouched |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-181017 | 20261220-181735 | ruff/mypy/lint-imports Pass; test_memory_extract+docs_examples 52 passed; rg 120 in both consumers: no match (AC-2). Procedure corrected in Step 3b: the companion file is test_memory_extract.py, not test_extract.py end-of-unit run passed: full filtered suite + diff-cover Pass |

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
- **Requirement ID**: `REQ-002` (the extraction path reads the single definition), `REQ-006` (no new import edge)
- **Source issue**: `issues/20261220-114223_memrev015_models-duplicate-length-constants.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-124453_memrev015_models-duplicate-length-constants.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-165520
- **Related target files**: `scripts/agent/memory/extract.py`
