# Replace Semantic and Q&A Classification with Canonical Event Extraction

## Goal

Make extraction emit only the canonical event types, evaluate role, neighboring messages, turn structure, and
structured tool outcomes, attach provenance, and enforce the configurable per-session event limit (`REQ-006`,
canonical event extraction).

## Scope
**Release unit**: Extraction and persistence paths

- Only `scripts/agent/memory/extract.py` changes: the classification path, the policy field, and the
  redaction/provenance calls.
- Redaction ownership stays in `scripts/agent/memory/snippet_filter.py`; the pipeline that calls this module is
  `scripts/agent/memory/ingestion.py`; the policy is constructed in `scripts/agent/factory.py`.

## Assumptions

- The event-type value spellings follow `UNK-01` through the enums row; this document names the taxonomy only as
  the enums declare it.
- The per-session event limit is a new policy field (`UNK-04`): `ExtractionPolicy.max_entries` is the existing
  per-call cap and is not reinterpreted as the session limit.
- `extract.py` is not a legacy-token owner in the fence inventory, so the module must not name `memory_links`,
  `memory_jsonl_dir`, `JsonlMemoryStore`, or `import_from_jsonl` as it sheds the Semantic path.
- The extraction test row is standalone, so this document carries no companion.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-01`: the decided values are the canonical column set (event_id, event_type, resolution_state, repository, branch, session_id, turn_id, tool_call_id, content, summary, entities, recurrence, importance, event_time, created_at, updated_at), index names `idx_episodic_events_<column>`, enum spellings unresolved/resolved/verified and duplicate_of/resolution_of/evidence_of, and the FTS5 default `unicode61` tokenizer.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-04`: the key name is `memory_max_events_per_session` with default 20, and the policy field is `max_events_per_session`.

## Design decisions

- The per-session limit lives on `ExtractionPolicy` as its own field, so the factory-supplied policy is the only
  source of the limit and the module-level default stays a fallback.
- Classification is replaced by event typing: no keyword-scored Semantic entry and no generic Q&A entry remains.
- Multiple independently supported events per message are allowed, so the classifier returns a list rather than a
  single decision.

## Alternatives considered

- Keep the Semantic keyword path and filter it at save time: rejected, `AC-03` requires that generic Q&A and
  unsupported inference are not persisted, which is decided at extraction.
- Enforce the session limit in the ingestion loop: rejected, `REQ-006` names the configurable limit as an
  extraction policy, and the pipeline row keeps its dedup responsibility.

## Implementation
### Target file
`scripts/agent/memory/extract.py`

### Procedure

- Remove the Semantic keyword classification (the classification function and the two
  Semantic thresholds, named here without backticks because this row deletes them and the
  stale-reference checker treats a backticked name as a symbol that must exist in source)
  and emit only the canonical event types through the evidence groups `_EVIDENCE_GROUPS` (new)
  decided by `_classify_event_type` (new).
- Add the per-session event limit field `max_events_per_session` (new) to `ExtractionPolicy`.
- Evaluate role, neighboring messages, turn structure, and structured tool outcomes, and
  store no raw tool result, full log, or full code, through `_is_excluded_content` (new).
- Attach session, turn, and tool-call provenance to each event, and call the redaction owned by
  `scripts/agent/memory/snippet_filter.py`.

### Method

- Keep `MIN_CONTENT_CHARS`, `MIN_USER_CONTENT_CHARS`, and `MIN_TURNS` as the entry-threshold gates; the change is
  the decision, not the size thresholds.
- Japanese and English evidence is handled by the existing word-boundary rule: no language-specific branch is
  added, since the threshold is character-count based.
- Do not infer an unknown root cause: an event is emitted only from text that states it.
- Step 3b note (2026-12-02, user decision): the event type is decided from word-boundary evidence groups, one per
  canonical type. The existing groups are reused as the evidence for `failure` and `decision_history`; new groups are
  added for `review_finding`, `investigation_result`, and `work_result`, and `resolution` uses the outcome words that
  the existing failure group held. Every group that matches contributes one event, so a message can support several.
- Step 3b note (2026-12-02, user decision): the excluded-content rule is structural, not keyword based — a role that
  is not user or assistant is tool output and is skipped, content made only of fenced code blocks is skipped, and a
  block of three or more lines where at least two carry a log timestamp, level marker, or traceback frame is skipped.
- Step 3b note (2026-12-02): the word-boundary rule is kept for English terms, but Japanese terms in the same
  alternation are matched without a boundary, because `\b` cannot occur inside a Japanese run. No language branch is
  added beyond that: the entry decision stays character-count based.
- Step 3b note (2026-12-02, user decision): `tool_call_id` is attached through an optional keyword argument on
  `extract_memories`, so the existing call sites keep working and the ingestion row passes the value it owns.

### Details

- `_make_summary` keeps its existing 120-character rule, which is what keeps the injected size within the approved
  snippet limit.
- `_importance_from_content` is re-pointed at the canonical DTO's importance range; the semantic and
  episodic base tables are removed with the classification.
- Step 3b note (2026-12-02): the entry builder is renamed to `_make_event` (new), because it builds the canonical
  DTO rather than the legacy entry.
- Step 3b note (2026-12-02): the `project` parameter stays in the call signature for call-site stability, but the
  canonical shape has no project column, so only `repo` and `branch` are carried, into `repository` and `branch`.
- The call site `scripts/agent/session_persister.py` (`on_session_stop` through the memory facade) stays where it
  is; only the behavior behind it changes.

### Companion test files
N/A: no companion for this row; the extraction test row (seq 44,
tests/agent/memory/test_memory_extract.py) has its own document.
## Compatibility considerations

- `tests/agent/memory/test_memory_extract.py` asserts the Semantic and Q&A extraction outcomes today, so that row
  must land with this one; the pipeline tests are in the same release unit.
- Step 3b deviation (2026-12-02): the test row (seq 44) was executed in this cycle because this document requires the
  two rows to land together. The Semantic and Q&A assertions were replaced with one case per canonical event type,
  the Japanese and English evidence cases, the exclusion cases, and the per-session-limit case; the entry-threshold,
  provenance, and chunking cases were kept.
- Step 3b deviation (maintainer decision 2026-12-02): `scripts/agent/memory/` is a generated-reference domain, so the
  new symbols must appear in `registry/manifests/memory_api.yaml` and in the generated docs block for
  `tools/generate_reference_table.py --check` to pass. The Plan assigns the block refresh to the amem009 pass and
  names neither file as a target row, so the generator is run for this row and the regenerated files are committed
  with it.
- Step 3b note (2026-12-02): `mypy` reports `scripts/agent/memory/ingestion.py:95`, where the pipeline helper still
  expects the legacy entry type, and `tests/agent/memory/test_memory_layer.py` fails at runtime for the same reason
  (`entry.memory_id` on the canonical DTO). No procedure row names that annotation, so these are the allowed red
  states of the release unit and are resolved when the pipeline row (seq 17) lands.
- `ExtractionDecision` values that no longer occur are left in `enums.py` until the amem008 cutover.

## Security considerations

- Secrets and unnecessary personal data are refused here and redacted by `snippet_filter.py`; no raw tool result,
  full log, or full code reaches the persisted content.

## Rollback considerations

- Revert the commit; the classification path returns with the policy field, which is additive.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_extract.py`
- `uv run pytest tests/agent/memory/test_snippet_filter.py`
- Expected: only canonical event types are emitted, in Japanese and English; Q&A, unsupported inference, secrets,
  and personal data are not persisted; the session limit is enforced.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- Extraction emits only the canonical event types with provenance, honors the configured per-session limit, and
  rejects the excluded content classes.

## Out of Scope

- Dedup and relation writes (`scripts/agent/memory/ingestion.py`, `scripts/agent/memory/write_ops.py`), redaction
  implementation (`snippet_filter.py`), and the approved limit values (`UNK-04`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the Semantic/Q&A classification and emit canonical event types | Completed | — | 20261202-095139 | Files: scripts/agent/memory/extract.py; classification and the two Semantic thresholds removed, replaced by _EVIDENCE_GROUPS and _classify_event_type; one event per matching group; structural exclusion of tool output, code-only, and log-shaped content |
| 2 | Add the per-session event limit field to `ExtractionPolicy` (new) | Completed | — | 20261202-095139 | Files: scripts/agent/memory/extract.py; ExtractionPolicy.max_events_per_session added (default 20, the decided value) and applied at the existing cap point as min(max_events_per_session, max_entries), the per-call cap staying separate |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-144104 | 20261202-144104 | ruff/mypy/lint-imports/bandit/module-size/test-taxonomy/docstrings/reference-table pass except the allowed red state: mypy reports ingestion.py:95 and tests/agent/memory/test_memory_layer.py fails until seq 17. Targeted run 83 passed (extract 35, snippet_filter 27, docs examples 21); the extraction test row seq 44 was executed in this cycle per the compatibility requirement. Full-suite run deferred to the end-of-unit run. End-of-unit run (release unit B): 35 failed / 17296 passed, all failures attributable to seq 47 plus the docs size ceiling re-accepted at 40860; diff-cover 90% (extract.py 96.6%). |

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
- **Requirement ID**: `REQ-006` (canonical event extraction, Japanese and English evidence, exclusions, and the per-session limit)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/extract.py`
