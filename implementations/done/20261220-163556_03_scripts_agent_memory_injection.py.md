## Goal

Stop the production path from supplying a `source` value: remove the `source` parameter of `MemoryInjectionService._build_snippets_from_hits`, the field write inside it, and the `"episodic"` argument passed by `on_user_prompt` (Plan `REQ-004`).

## Scope
**Release unit**: field removal and its test alignment

- In scope: `_build_snippets_from_hits` (`scripts/agent/memory/injection.py:149-172`) and its call site in `on_user_prompt` (`:203-206`).
- Out of this document: the dataclass field itself (`scripts/agent/memory/models.py`, seq 02), the field-set test (seq 04), `tests/agent/memory/test_injection.py` (seq 07), `tests/agent/test_conversation_state_manager.py` (seq 08), and the compatibility parameter of `_snippet_text` (removed from the source by the archived memrev011 Plan; `plans/20261220-121459_memrev011_snippet-text-compat-param.md`).

## Assumptions

- Cross-plan overlap on this file, reported by `tools/check_plan_target_overlaps.py`: the archived memrev011 Plan's procedure `implementations/20261220-162833_2_scripts_agent_memory_injection.py.md` removed the compatibility-name argument from the `_snippet_text` call that sits inside this document's edit region. The designs are compatible, not a conflict; `tools/compute_plan_dependency_order.py` recommends memrev011 first, and this document follows that order (verified 2026-12-20: memrev011 landed and its procedure is archived in `implementations/done/`). Line numbers below are the pre-change positions at HEAD `7a1e0d968`; targets were re-identified by construct name after memrev011 landed.
- `check_evidence_freshness.py check` reported the source Issue as `changed` because it moved to `issues/done/`; its content was re-read and the Plan's claims hold.

## Design decisions

- Only the value-supply path is removed: `_build_snippets_from_hits` keeps the label composition (`label_as_past_observation`) and the `score` carry-through, because the reduction stage ranks on `score` (`REQ-007`, `scripts/agent/memory/scoring.py` budget stage reads `text` and `score`).
- The method docstring (`:153-157`) already states the current rule (label ownership, score carry-through) and names no `source`, so it stays unchanged.

## Alternatives considered

- Keep the parameter and pass a constant `"episodic"` inside the method; rejected: `REQ-004` requires the production path to stop supplying a value, and a constant inside the method preserves a value no reader consumes.

## Implementation
### Target file
`scripts/agent/memory/injection.py`

### Procedure
1. Delete the `source: str,` parameter from the `_build_snippets_from_hits` signature (`:149-152`).
2. Delete the `source=source,` keyword from the `MemorySnippet(...)` construction inside its list comprehension (`:169`).
3. Delete the `"episodic",` argument from the `_build_snippets_from_hits` call in `on_user_prompt` (`:203-206`), leaving only the filtered-hit sequence argument.

### Method
Private-method signature change with one internal caller (verified 2026-12-20: `rg -n "_build_snippets_from_hits" scripts/` shows `:149` and `:203` only), so nothing outside this file changes except the companion tests that asserted the produced value.

### Details
- After the change the comprehension builds `MemorySnippet(text=label_as_past_observation(...), score=hit.score)`.
- `on_user_prompt`'s signature and return type (`-> list[MemorySnippet]`) are unchanged, so the public surface of the service does not move.

### Companion test files
- `tests/agent/memory/test_memory_layer.py`
  - Procedure: delete `assert {s.source for s in snippets} == {"episodic"}` (`:127`) from `test_returns_snippets_for_matching_query`; keep the length assertion (`:126`) and the `PAST_OBSERVATION_LABEL` prefix assertion (`:128`).
  - Validation: `uv run pytest tests/agent/memory/test_memory_layer.py -q`
- `tests/agent/memory/test_memory_injection_security.py`
  - Procedure: delete `assert snippets[0].source == "episodic"` (`:493`) from `test_canonical_snippets_carry_the_past_observation_label`; keep the text-equality assertion against `PAST_OBSERVATION_LABEL` (`:492`).
  - Validation: `uv run pytest tests/agent/memory/test_memory_injection_security.py -q`

## Compatibility considerations

- Test-facing only for callers: the method is private and the sole caller is in the same file. External behavior is unchanged apart from the produced `MemorySnippet` no longer carrying `source`, which is the contract change seq 02 documents.
- Log output is unchanged: this document does not touch the `logger.debug` calls at `:208-215`.

## Security considerations

- N/A: the PII redaction and truncation path (`self._snippet_text`, `label_as_past_observation`) is untouched; `REQ-004` removes a value, not a rule.

## Rollback considerations

- Revert together with seq 02, 04, 07, 08 as the Plan's single release unit; reverting only this document leaves `MemorySnippet(source=...)` construction against a class that no longer declares the field.

## Validation plan

1. `uv run pytest tests/agent/memory/test_memory_layer.py tests/agent/memory/test_memory_injection_security.py -q`
2. `uv run pytest tests/agent/memory/ -q`
3. `uv run pytest tests/agent/test_conversation_state_manager.py -q` (seq 08 must be applied for this to pass)
4. `uv run ruff check scripts/agent/memory/injection.py` and `uv run mypy scripts/agent/memory/injection.py`
5. `uv run python tools/run_validation_gates.py` after staging (`AC-5`), plus `rg "\.source\b|source=" scripts/agent/memory/ tests/agent/memory/` returning no `MemorySnippet` use (`AC-4`)

## Completion criteria

- `_build_snippets_from_hits` takes only `hits`; `on_user_prompt` passes only the filtered hits; the constructed `MemorySnippet` sets `text` and `score` only; the two companion assertions are gone; the budget-stage tests stay green unchanged (`REQ-007`).

## Out of Scope

- `_snippet_text`'s signature (archived memrev011 Plan); `trim_to_budget` and the reduction ranking; `MemorySnippet` itself (seq 02); the production deploy handoff (user's decision, Plan Phase 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-173742 | 20261220-173817 | After the memrev011 procedure of the same file source param, field write, and episodic argument removed; targets re-identified by construct name after memrev011 (stale finding corrected in Assumptions/Scope) |
| 2 | Update the two companion test files per Implementation > Companion test files | Completed | — | 20261220-173817 | companion assertions deleted in test_memory_layer.py and test_memory_injection_security.py |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-173817 | 20261220-174619 | member gates Pass (ruff/mypy injection.py/lint-imports/bandit); companion pair 106 passed; tests/agent/memory/ still red pending seq 04 (field-set test) and seq 07 (test_injection constructor); conversation_state_manager red pending seq 08 end-of-unit run passed; AC-4 rg clean; companion pair 106 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261220-173817 | Documentation row is seq 01 N/A: documentation row is seq 01 (already landed) |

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
- **Requirement ID**: `REQ-004` (production path stops supplying a `source` value), `REQ-007` (budget stage and ranking unchanged)
- **Source issue**: `issues/20261220-114220_memrev012_snippet-source-field-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-122256_memrev012_snippet-source-field-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-163556
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_injection_security.py`
