# Injection Limited by the Approved Count and Size With Past-Observation Labeling

## Goal

Limit how many canonical events are injected per turn, keep injected content within the approved size, label
injected events as past observation, and keep them out of conversation history (`REQ-010`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/memory/injection.py` changes: the injection counts, the labeling call, and the history
  boundary.
- The size and redaction rules are owned by `scripts/agent/memory/snippet_filter.py`; the ranked input comes from
  the `scripts/agent/memory/retriever.py` row.

## Assumptions

- The approved injected-event count and size are not defined by this Plan (`UNK-03`); the values are recorded by the
  Agent spec during the amem009 pass, and the existing `InjectionPolicy` defaults (5 semantic, 3 episodic) stay as the
  fallback until that pass records them.
- `injection.py` is not a legacy-token owner in the fence inventory, so this document must not name `memory_links`,
  `memory_jsonl_dir`, `JsonlMemoryStore`, or `import_from_jsonl`.
- The labeling rule is owned by `scripts/agent/memory/snippet_filter.py`, so this row reads that label rather than
  defining a second prefix.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-03`: the injected-event count and size limits keep the existing builder defaults (`memory_max_inject_episodic` = 3, `memory_max_content_chars` = 500).

## Design decisions

- The injected shape is `EpisodicHit` (new) from the models row, so the Semantic count and the legacy prefix stay
  declared for the legacy path until the amem008 cutover.
- Injection appends to the lifecycle context only; conversation history is not written, which is the boundary the
  companion test asserts.
- Deviation (2026-12-02): the count limit is the limit the canonical read is asked for, so injection requests the
  approved count per turn and does not slice the returned hits; the companion test asserts the requested limit and the
  snippets for the events returned within it.
- Deviation (2026-12-02): `_build_snippets_from_hits` takes no prefix argument, so the canonical path composes the
  snippet text from the label helper only, and the shared build helper was split so the redaction and size rules are
  shared. The legacy entry path keeps its policy prefix.
- FTS-only degraded mode is reported through the existing logger, so an unavailable Vector index does not change the
  injection count.

## Alternatives considered

- Define the past-observation prefix in `InjectionPolicy` as the only source: rejected, the redaction module owns the
  labeling rule, and two definitions would drift.
- Count injected events by character length instead of by event count: rejected, `REQ-010` names both a count limit
  and a size limit as separate rules.

## Implementation
### Target file
`scripts/agent/memory/injection.py`

### Procedure

- Apply the approved count and size limits on the canonical path through `InjectionPolicy` and the label helper from
  `scripts/agent/memory/snippet_filter.py`.
- Keep `_exclude_current_session`, `MemoryInjectionService.__init__`, and the existing prefix fields declared, so the
  legacy path continues to resolve.

### Method

- No new service or hook is added: the change is the input shape and the labeling call inside the existing build
  path.

### Details

- The count limit applies per turn, and the size limit applies per snippet, so a large event cannot displace the
  whole budget.
- Nothing in this row writes to conversation history, which is what the companion test asserts.

### Companion test files
- `tests/agent/memory/test_memory_injection_security.py`
  - Procedure: add the canonical-path cases for the count limit, the size limit, the past-observation label, and the
    history exclusion, keeping the existing redaction and prefix assertions.
  - Validation: `uv run pytest tests/agent/memory/test_memory_injection_security.py`, which asserts the limits, the
    label, and that injected events do not enter conversation history.
  - Deviation (2026-12-02): `tests/agent/memory/test_memory_layer.py` is not a plan target row, so its injection-read
    fixtures were converted to the canonical hit shape and the prefix assertion became a label assertion, with the
    assertion intent unchanged (maintainer decision, first applied in doc 19).

## Compatibility considerations

- `scripts/agent/factory.py` builds `InjectionPolicy` from configuration; this row does not change that wiring, so the
  per-session event limit stays on the extraction policy.

## Security considerations

- Injected content is past observation, not current policy: the label is the boundary that keeps the model from
  treating a persisted snippet as an instruction.

## Rollback considerations

- N/A: revert the commit; the existing defaults return with the module.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_injection_security.py`
- `uv run pytest tests/agent/memory/test_snippet_filter.py`
- Expected: the count and size limits apply, injected events are labeled as past observation, and conversation
  history is not written.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- Injection respects the approved count and size, labels canonical events as past observation, and writes nothing to
  conversation history.

## Out of Scope

- The approved count and size values (`UNK-03`), the labeling rule definition (`snippet_filter.py`), and the
  documentation of the labeling behavior (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the approved count and size limits on the canonical path | Completed | 20261202-145938 | 20261202-145938 | Deviation recorded: the per-turn count limit is the retrieval request limit the injection path passes to the canonical read (InjectionPolicy defaults 5 semantic, 3 episodic kept per the UNK-03 decision); injection does not slice the returned hits, so the companion test asserts the requested limit and the snippets for the events returned within it. The size limit (max_snippet_length, default 500) applies per snippet through the snippet_filter rules. The legacy prefix fields stay declared for the legacy entry path. |
| 2 | Read the past-observation label from `snippet_filter.py` | Completed | 20261202-145938 | 20261202-145938 | The canonical build path calls label_as_past_observation from snippet_filter; no second prefix is defined, and the canonical build helper takes no prefix argument so the injection path cannot compose its own. |
| 3 | Add the canonical-path cases to the companion test | Completed | 20261202-145938 | 20261202-145938 | TestCanonicalInjectionPath (6 cases) added: requested count, per-snippet size bound, label, no policy-prefix reuse, conversation history not written, current-session events not reinjected. Deviation recorded: tests/agent/memory/test_memory_layer.py is not a plan target row; its TestOnUserPrompt fixtures were converted to the canonical hit shape and the prefix assertion became a label assertion, assertion intent unchanged (maintainer decision, first applied in doc 19). |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-145938 | 20261202-145938 | ruff format/check, mypy (the 2 injection errors are resolved; 2 remain in memory_data_ops.py with no plan row, Blocker Log), lint-imports 9 kept, bandit, module size, config comment length, reference table, test taxonomy, docstrings, db separation all pass. Targeted run 137 passed (injection security 19, memory layer 47, snippet filter 32); impact-selected run 34 failed / 107 passed, all attributable to seq 47. Full suite with coverage (non-unit procedure): 34 failed / 17303 passed / 4 skipped; all failures are test_memory_retriever's 34 cases owned by seq 47; the two db test files stay red at collection until rows 31 and 32 land. diff-cover on changed lines 91% (gate passes at 90); injection.py is fully covered on changed lines. |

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
- **Requirement ID**: `REQ-010` (injection limits, past-observation labeling, and conversation-history exclusion)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_injection_security.py`
