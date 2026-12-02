# Redaction, Size Enforcement, and Past-Observation Labeling

## Goal

Enforce redaction and snippet size on the canonical path and label injected events as past observation rather
than current policy (`REQ-006`, `REQ-010`).

## Scope
**Release unit**: Extraction and persistence paths

- Only `scripts/agent/memory/snippet_filter.py` changes: the redaction scope, the size rule, and the
  past-observation label.
- The injection call that uses the label is the `scripts/agent/memory/injection.py` row; extraction calls the
  redaction owned here.

## Assumptions

- `snippet_filter.py` is not a legacy-token owner in the fence inventory, so this document must not name
  `memory_links`, `memory_jsonl_dir`, `JsonlMemoryStore`, or `import_from_jsonl`.
- The approved injected snippet size is not defined by this Plan (`UNK-03`); the value is recorded by the Agent
  spec during the amem009 pass, and the existing `truncate_snippet` default is not changed to an invented number.
- The companion test row is the record that pins the redaction and size behavior, so the assertions land in the
  same commit as this row.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-03`: the injected-event count and size limits keep the existing builder defaults (`memory_max_inject_episodic` = 3, `memory_max_content_chars` = 500).

## Design decisions

- Redaction ownership stays in this module: extraction and injection call it, and no duplicate credential or PII
  pattern list is added to another module.
- The past-observation label is a prefix rule in this module, so the labeling cannot differ between the caller that
  builds the block and the caller that injects it.
- Injection content is excluded from conversation history; this row only produces the labeled text, and the history
  decision stays in `scripts/agent/memory/injection.py`.

## Alternatives considered

- Put the past-observation label in `InjectionPolicy` prefixes only: rejected, `REQ-010` names the labeling as the
  same rule the redaction module owns, and two prefixes would drift.

## Implementation
### Target file
`scripts/agent/memory/snippet_filter.py`

### Procedure

- Add the past-observation label helper (`PAST_OBSERVATION_LABEL` (new)) and apply it to canonical event snippets.
- Keep `filter_pii`, `truncate_snippet`, `neutralize_snippet_text`, and `build_memory_block` behavior unchanged,
  and apply them to the canonical shape.
- Keep `FilteredSnippet` and `TruncatedSnippet` unchanged.

### Method

- One added label rule; the existing pattern lists and the control-character handling are not extended.

### Details

- The size rule is applied to canonical events with the approved value once the Agent spec records it, so the
  existing 500-character default remains the fallback until then.
- The header-lookalike pattern is what keeps a persisted snippet from being read as a system header; no new pattern
  is added.
  - Step 3b deviation (2026-12-02, maintainer decision): the label is expressed as the constant plus the helper
    `label_as_past_observation` (new) that applies it, because the injection row reads "the label helper from
    `snippet_filter.py`"; the constant alone would leave the prefix composition in the caller and the two definitions
    could drift.
  - Step 3b observation (2026-12-02): the canonical DTO shortens content at `CONTENT_MAX_CHARS` and appends the
    ellipsis, so a stored event can read as 501 characters while the injected-size rule keeps the default 500; the size
    rule still bounds what is injected, so no change is made here.

### Companion test files
- `tests/agent/memory/test_snippet_filter.py`
  - Procedure: add the canonical-path cases for secrets, personal data, snippet length, and the past-observation
    label, keeping the existing redaction assertions.
  - Validation: `uv run pytest tests/agent/memory/test_snippet_filter.py`, which asserts redaction, size
    enforcement, and the label on the canonical path.
  - Step 3b deviation (2026-12-02, maintainer decision): the added cases are `TestCanonicalPath` with 5 assertions
    (32 passed). They apply the module functions to text read from a canonical event and to the label rule; the
    injection service is not called here, because the build-path call is the injection row's scope.
  - Step 3b deviation (2026-12-02): the reference table is regenerated with `--manifests` for the new symbols, and the
    generated docs block is committed with this row.

## Compatibility considerations

- `scripts/agent/memory/injection.py` reads the prefix values from `InjectionPolicy`, so the label added here must
  match the policy the injection row uses.

## Security considerations

- Secrets and unnecessary personal data are refused here; the size rule is what keeps a full log or full code out of
  the injected context.

## Rollback considerations

- N/A: revert the commit; the label rule is additive.

## Validation plan

- `uv run pytest tests/agent/memory/test_snippet_filter.py`
- `uv run pytest tests/agent/memory/test_memory_injection_security.py`
- Expected: redaction and size enforcement apply to canonical events, and injected events carry the
  past-observation label.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- Canonical snippets are redacted, bounded by the approved size, and labeled as past observation.

## Out of Scope

- The approved count and size values (`UNK-03`), the history-exclusion decision (`injection.py`), and the
  documentation of the labeling rule (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `PAST_OBSERVATION_LABEL` (new) and apply it to canonical snippets | Completed | 20261202-142627 | 20261202-142627 | scripts/agent/memory/snippet_filter.py. PAST_OBSERVATION_LABEL set to '[Past observation]' and label_as_past_observation (new) added. Existing functions and dataclasses unchanged. Size rule keeps the 500 default (UNK-03 unresolved). |
| 2 | Add the canonical-path cases to the companion test | Completed | 20261202-142627 | 20261202-142627 | TestCanonicalPath added (5 cases): API key and personal data redaction on canonical content and summary, size rule, label as prefix, labeled snippet framed as data. 32 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-144104 | 20261202-144104 | ruff format/check, mypy (4 errors unchanged: injection 2 until seq 23, memory_data_ops 2), lint-imports 9 kept, bandit, module size, config comment length, reference table regenerated for the new helper, test taxonomy, docstrings, db separation all pass. Impact-selected run: 34 failed / 124 passed; the failures are test_memory_retriever's 34 cases owned by seq 47. Full suite and diff-cover deferred to the end of the release unit. End-of-unit run (release unit B): 35 failed / 17296 passed, all failures attributable to seq 47 plus the docs size ceiling re-accepted at 40860; diff-cover 90% (snippet_filter.py 100%). |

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
- **Requirement ID**: `REQ-006` (redaction of secrets and personal data), `REQ-010` (injection limits, past-observation labeling, and history exclusion)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/snippet_filter.py`, `tests/agent/memory/test_snippet_filter.py`
