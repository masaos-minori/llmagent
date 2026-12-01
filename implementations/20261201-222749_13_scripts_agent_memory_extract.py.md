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

- Remove the Semantic keyword classification (`_classify_content`, `SEMANTIC_HITS_REQUIRED_STRONG`,
  `SEMANTIC_CONTENT_THRESHOLD`) and emit only the canonical event types.
- Add the per-session event limit field to `ExtractionPolicy` (new).
- Evaluate role, neighboring messages, turn structure, and structured tool outcomes; store no raw tool result,
  full log, or full code.
- Attach session, turn, and tool-call provenance to each event, and call the redaction owned by
  `scripts/agent/memory/snippet_filter.py`.

### Method

- Keep `MIN_CONTENT_CHARS`, `MIN_USER_CONTENT_CHARS`, and `MIN_TURNS` as the entry-threshold gates; the change is
  the decision, not the size thresholds.
- Japanese and English evidence is handled by the existing word-boundary rule: no language-specific branch is
  added, since the threshold is character-count based.
- Do not infer an unknown root cause: an event is emitted only from text that states it.

### Details

- `_make_summary` keeps its existing 120-character rule, which is what keeps the injected size within the approved
  snippet limit.
- `_make_entry_with_importance` and `_importance_from_content` are re-pointed at the canonical DTO's importance
  range; the semantic and episodic base tables are removed with the classification.
- The call site `scripts/agent/session_persister.py` (`on_session_stop` through the memory facade) stays where it
  is; only the behavior behind it changes.

### Companion test files
N/A: no companion for this row; the extraction test row (seq 44,
tests/agent/memory/test_memory_extract.py) has its own document.
## Compatibility considerations

- `tests/agent/memory/test_memory_extract.py` asserts the Semantic and Q&A extraction outcomes today, so that row
  must land with this one; the pipeline tests are in the same release unit.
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
| 1 | Remove the Semantic/Q&A classification and emit canonical event types | Pending | — | — | Value spellings follow `UNK-01` |
| 2 | Add the per-session event limit field to `ExtractionPolicy` (new) | Pending | — | — | `UNK-04`: key name and default recorded by the amem009 pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
