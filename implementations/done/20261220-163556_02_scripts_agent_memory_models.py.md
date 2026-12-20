## Goal

Make `MemorySnippet` carry only `text` and `score` by deleting the unread `source` field and its value comment, and rewrite the `text` comment so it names the label the redaction module actually applies (Plan `REQ-002` field set, `REQ-003` label ownership).

## Scope
**Release unit**: field removal and its test alignment

- In scope: the `MemorySnippet` dataclass body at `scripts/agent/memory/models.py:110-114`.
- Out of this document: the production call path that supplied the value (`scripts/agent/memory/injection.py`, seq 03), the field-set test (`tests/agent/memory/test_memory_docs_examples.py`, seq 04), the remaining test consumers (seq 07, seq 08), and the label implementation itself (`scripts/agent/memory/snippet_filter.py`, reference only).

## Assumptions

- Overlap reported by `tools/check_plan_target_overlaps.py`: `plans/20261220-124453_memrev015_models-duplicate-length-constants.md` also targets this file at `:15-19` (`SUMMARY_MAX_CHARS`). The designs are compatible, not a conflict: memrev015 edits the module-level length constants and their comment, this document edits the `MemorySnippet` body at `:110-114`. No ordering requirement between them.
- `REQ-001` is decided: removal, no reserved consumer. The Plan records no repository record reserving the field, and `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (`SHARED-003`) marks the semantic layer retired, which is why the `"semantic"` value is deleted rather than repurposed.
- Unknowns `UNK-01` (non-blocking): answered by the recorded decision (removal); no target row depends on a different answer.

## Design decisions

- The `text` comment names the label as a literal string plus the owning module name, without importing it: `scripts/agent/memory/models.py` imports only `shared.memory_defaults` and `agent.memory.enums` (verified 2026-12-20), and importing `agent.memory.snippet_filter` would add an import edge against `skills/DESIGN.md`'s import-layer contract for a comment-only need.
- Field ordering stays valid after the deletion: `text` (no default) precedes `score` (default `0.0`), so no dataclass "non-default after default" error appears, and `source`'s own default `""` disappears with it.

## Alternatives considered

- Narrow the value set to `"episodic"` and add a consumer that reads the field; rejected per the Plan's Design (`REQ-001`): the documented contract names two fields, production has zero readers (`rg "\.source\b" scripts/agent/memory/` finds only `scripts/agent/memory/injection.py:169` writing it), and the Issue forbids inventing a consumer.

## Implementation
### Target file
`scripts/agent/memory/models.py`

### Procedure
1. Delete the line `    source: str = ""  # "semantic" or "episodic"` (`:113`).
2. Rewrite the `text` field comment (`:112`) so it names the label the redaction module applies instead of the retired `[Semantic memory]` prefix example.
3. Leave the class docstring (`:110`), `score`, and the `Score semantics` comment (`:90`) unchanged.

### Method
Public-contract removal in one dataclass body. The class is re-exported by `scripts/agent/memory/__init__.py:31` and `:54`, so the removal propagates to every consumer; the Plan's consumer scan (`tools/scan_change_consumers.py --seed MemorySnippet`) enumerates them, and this Plan's rows 3-8 plus seq 08 of this procedure set are the complete affected set. `scripts/agent/memory/services.py:109` returns `list[MemorySnippet]` without reading a field, so it needs no change.

### Details
- New `text` line: `    text: str  # formatted text, prefixed by [Past observation] (snippet_filter.py)` — 83 columns, inside the `rules/coding.md` 88-column limit.
- The named label is `PAST_OBSERVATION_LABEL` at `scripts/agent/memory/snippet_filter.py:79`, whose value is `[Past observation]`; `label_as_past_observation` (`:89`) is what composes it onto the snippet text.
- After the change no `semantic` value vocabulary remains in the file: the only other match, `Score semantics` (`:90`), is a prose word about score comparability, not the retired layer.

## Compatibility considerations

- Runtime-facing contract change (Path B in the Plan's Design): any out-of-repository caller constructing `MemorySnippet(source=...)` raises `TypeError`. In-repository consumers that do so are `scripts/agent/memory/injection.py:160-171` (seq 03), `tests/agent/memory/test_injection.py:68` (seq 07), and `tests/agent/test_conversation_state_manager.py:297` (seq 08, fallout amendment 2026-12-20).
- No persistence or serialization reads the field: `dataclasses.asdict` is used only on audit events and RAG hits, never on `MemorySnippet` (verified 2026-12-20), so no stored payload or schema holds the value.
- Generated artifacts stay unchanged: `registry/manifests/memory_api.yaml:130-133` and `docs/23_agent/agent_11_04_memory-module-reference-generated.md:66` copy class name, signature, and summary only.

## Security considerations

- Removing the `"semantic"` value vocabulary closes the documentation-vs-code contradiction that `SHARED-003` records for the retired semantic layer; no redaction or truncation behavior lives in this file, so the PII rules are unaffected.

## Rollback considerations

- Revert the single commit. Rollback must also restore seq 03 and seq 04-08: the field-set test (`tests/agent/memory/test_memory_docs_examples.py:129`) is the lock that fails when the field is absent, so a partial revert breaks either the code or the tests.

## Validation plan

1. `uv run pytest tests/agent/memory/test_memory_docs_examples.py -q` after seq 04 lands (the field-set assertion is red until then, inside the same release unit).
2. `uv run pytest tests/agent/memory/ -q`
3. `uv run ruff check scripts/agent/memory/models.py` and `uv run mypy scripts/agent/memory/models.py`
4. `uv run lint-imports` (no new import edge)
5. `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- `dataclasses.fields(MemorySnippet)` yields exactly `{text, score}` (`AC-2`); no `"semantic"` value comment remains in the file; the `text` comment names `[Past observation]` and its owning module (`AC-3`); `AC-4`'s `rg "\.source\b|source=" scripts/agent/memory/ tests/agent/memory/` finds no `MemorySnippet` source use once seq 03, 04, 07, 08 land.

## Out of Scope

- `InjectionPolicy.format_prefix_episodic` and the legacy prefix constant (`scripts/agent/memory/models.py` `InjectionPolicy` body); the `RetrievalMode` vocabulary open item; `scripts/agent/memory/__init__.py`'s re-export surface; memory-package file merges gated by `ADR-019`; the production deploy handoff (user's decision, Plan Phase 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `source` field and rewrite the `text` comment | Completed | 20261220-173537 | 20261220-173627 | Ship with seq 03-08 in one release unit source field deleted; text comment names [Past observation] (snippet_filter.py) |
| 2 | Add or update tests per Validation plan | Completed | — | 20261220-173627 | Covered by seq 04, 07, 08 documents no new tests in this member; covered by seq 04, 07, 08 documents |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-173627 | 20261220-174619 | member gates Pass (ruff/mypy models.py/lint-imports 10 KEPT/bandit); targeted tests/agent/memory/: 25 failed 327 passed - allowed red in release unit: TypeError MemorySnippet(source=...) from injection.py:166 pending seq 03, field-set asserts pending seq 04 end-of-unit run passed: full filtered suite + diff-cover Pass (fail-under 90) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261220-173627 | Documentation row is seq 01 N/A: documentation row is seq 01 (already landed); no docs targets in this document |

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
- **Requirement ID**: `REQ-002` (`MemorySnippet` carries `text` and `score` only), `REQ-003` (`text` comment names the produced label)
- **Source issue**: `issues/20261220-114220_memrev012_snippet-source-field-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-122256_memrev012_snippet-source-field-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-163556
- **Related target files**: `scripts/agent/memory/models.py`
