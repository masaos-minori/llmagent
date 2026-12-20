## Goal

Bind `SUMMARY_MAX_CHARS` in `scripts/agent/memory/models.py` to the shared definition instead of restating `120`, and rewrite the `:15-18` comment so it states only the current rule and names no module that does not carry it (Plan `REQ-002`, `REQ-003`, `REQ-005`).

## Scope
**Release unit**: single definition, readers, and tests

- In scope: the import line `scripts/agent/memory/models.py:11`, the comment block `:15-18`, and the binding `:19`.
- Out of this document: the shared entry itself (seq 01, same unit), the extraction default (seq 03), the tests (seq 04), and the construction-time truncation at `:80-81`, which must not change (`REQ-005`).

## Assumptions

- Cross-plan region overlap, compatible and sequenced: `scripts/agent/memory/models.py` is also targeted by `implementations/20261220-163556_02_scripts_agent_memory_models.py.md` (memrev012), which removes `MemorySnippet.source` at `:110-114`. This document changes `:11` and `:15-19` only. Apply either order first; when both land, the file carries both edits. Verified 2026-12-20 that the two regions do not intersect.
- Verified 2026-12-20: `:11` already imports `MEMORY_MAX_CONTENT_CHARS` from `shared.memory_defaults`, `:19` is `SUMMARY_MAX_CHARS = 120`, and the only reader of `SUMMARY_MAX_CHARS` in `scripts/` is `:81`; `docs/23_agent/agent_11_03_memory-module-reference.md` and `docs/23_agent/agent_08_03_configuration-tools-memory.md` carry no `120` literal to update (`grep "120"` returns nothing).

## Design decisions

- Reuse the existing import line (`:11`) by extending it with the second name rather than adding a new import statement: the module already has the `shared.memory_defaults` edge (Plan graph record: `agent.memory.models` fan-out 2 unchanged), so no new import-graph edge is created (`REQ-006`).
- The comment names only what currently carries each rule - the shared entries - because `REQ-003` forbids naming a module that does not carry the rule; the retired justification ("restated here because the canonical path must not import from the legacy `types.py`", `:17-18`) is deleted rather than reworded, since after seq 01-03 nothing is restated.

## Alternatives considered

- Keep the comment and append "now shared": rejected - `AC-3` fails if the comment still names `extract.py` as carrying `120 chars` after seq 03 replaces that literal; a comment that tracks another module's internals is the drift this Plan removes.

## Implementation
### Target file
`scripts/agent/memory/models.py`

### Procedure
1. Extend the import at `:11` to `from shared.memory_defaults import MEMORY_MAX_CONTENT_CHARS, MEMORY_MAX_SUMMARY_CHARS`.
2. Replace the comment block `:15-18` with the two-line comment in Details.
3. Replace `SUMMARY_MAX_CHARS = 120` (`:19`) with `SUMMARY_MAX_CHARS = MEMORY_MAX_SUMMARY_CHARS`.
4. Leave `CONTENT_MAX_CHARS = MEMORY_MAX_CONTENT_CHARS` (`:20`) and the truncation calls (`:80-81`) untouched.

### Method
Binding substitution inside one file. `scripts/agent/memory/models.py` is 3978 B, outside `ADR-019`'s 2 KB candidate rule either way (Plan fallout record). `REQ-005` and `AC-5`: the enforced lengths stay 500 and 120 because the shared entry equals the removed literal, and seq 01 must land before or in the same commit as this document - `MEMORY_MAX_SUMMARY_CHARS` (new) does not exist before seq 01.

### Details
Replacement comment and binding:

```python
# Length rules the canonical DTO enforces: the content limit is the schema bound
# (`MEMORY_MAX_CONTENT_CHARS`) and the summary limit is the shared memory default.
SUMMARY_MAX_CHARS = MEMORY_MAX_SUMMARY_CHARS
```

- Comment lines stay within the `rules/coding.md` 88-column limit (first line 82 columns).
- `rg "120" scripts/agent/memory/models.py scripts/agent/memory/extract.py` finds no summary rule after step 3 (`AC-2`); `120` survives only in `scripts/shared/memory_defaults.py` (seq 01).

## Compatibility considerations

- Importers of `SUMMARY_MAX_CHARS` are unaffected by name: `tests/agent/memory/test_memory_docs_examples.py:17` imports it and keeps working through the new binding; `scripts/agent/memory/extract.py` never imported it (verified 2026-12-20, it restates its own default until seq 03).
- The memrev012 procedure on the same file (its seq 02) removes `MemorySnippet.source`; `tests/agent/memory/test_memory_docs_examples.py` changes for that removal come from memrev012's seq 04, not from this document.

## Security considerations

- N/A: no change to which fields are truncated or to the enforced lengths (`REQ-005`); snippet redaction and neutralization stay in `scripts/agent/memory/snippet_filter.py`, untouched.

## Rollback considerations

- Revert the whole release unit together (seq 01-04): reverting only this document restores the `120` literal while seq 04's contract test asserts the shared binding, leaving the suite red.

## Validation plan

1. `uv run pytest tests/agent/memory/test_memory_docs_examples.py tests/agent/memory/test_memory_layer.py -q`
2. `uv run pytest tests/agent/test_config_dataclasses.py -q` (the content-rule control stays unchanged, Plan fallout record)
3. `rg "120" scripts/agent/memory/models.py scripts/agent/memory/extract.py` finds no summary rule (`AC-2`)
4. `uv run lint-imports` stays 10 contracts KEPT, 0 broken (`REQ-006`)
5. `uv run ruff check scripts/agent/memory/models.py` and `uv run mypy scripts/agent/memory/models.py`
6. `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- `SUMMARY_MAX_CHARS` resolves to `MEMORY_MAX_SUMMARY_CHARS` (new) from `scripts/shared/memory_defaults.py` and no `120` summary literal remains in the two consumers (`AC-2`); no comment in `scripts/` names a module that does not carry the rule (`AC-3`); construction-time truncation lengths are unchanged (`AC-5`).

## Out of Scope

- The shared entry (seq 01); the extraction default (seq 03); the tests (seq 04); the content limit value and its configured-bound relationship; `MemorySnippet.source` and its value set (memrev012); the package `__all__` re-export surface (memrev013); any `ADR-019` merge for this package.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-180842 | 20261220-180900 | Lands after or with seq 01 import extended, comment rewritten to current rule only, binding now MEMORY_MAX_SUMMARY_CHARS (new); truncation calls untouched |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-180900 | 20261220-181735 | ruff/mypy/lint-imports Pass; docs_examples+memory_layer+config_dataclasses 165 passed; rg 120 in models.py: no match (extract.py pending seq 03); unit-end full run pending end-of-unit run passed: full filtered suite + diff-cover Pass; rg 120 clean in both consumers |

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
- **Requirement ID**: `REQ-002` (DTO reads the single definition), `REQ-003` (comment states only the current rule), `REQ-005` (truncation behavior unchanged)
- **Source issue**: `issues/20261220-114223_memrev015_models-duplicate-length-constants.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-124453_memrev015_models-duplicate-length-constants.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-165520
- **Related target files**: `scripts/agent/memory/models.py`
