# Assert Canonical Event Extraction in the Extraction Tests

## Goal

Make the extraction tests assert the canonical event types, Japanese and English evidence, the excluded content
classes, and the configurable per-session event limit (`REQ-013`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/agent/memory/test_memory_extract.py` changes.
- The behavior under test is owned by the `scripts/agent/memory/extract.py` row; the policy field it reads is declared
  there.

## Assumptions

- The canonical event-type value spellings follow `UNK-01` through the enums row; the test asserts the values that row
  declares rather than inventing one.
- The per-session limit value asserted is a fixture value, not the approved default, since `UNK-04` leaves the default
  to the Agent spec.
- The assertions that pin Semantic keyword classification and generic Q&A extraction are replaced, because that
  classification is removed by the extraction row; the entry-threshold assertions stay.
- `tests/` is not a scan root of the fence inventory test, so no fence enumeration changes.

## Design decisions

- Each canonical event type gets its own case rather than one combined assertion, so a regression in one type is
  reported separately.
- The Japanese and English cases assert the same decision path, since the threshold is character-count based and no
  language branch exists.

## Alternatives considered

- Keep the Semantic classification assertions as regression coverage: rejected, `AC-03` requires that generic Q&A and
  unsupported inference are not persisted, so the assertions that pin them must be removed with the classification.

## Implementation
### Target file
`tests/agent/memory/test_memory_extract.py`

### Procedure

- Replace the Semantic and Q&A classification cases with cases for each canonical event type.
- Add the Japanese and English evidence cases, the exclusion cases for generic Q&A, unsupported inference, secrets, and
  personal data, and the per-session limit case.
- Keep the entry-threshold cases (`MIN_CONTENT_CHARS`, `MIN_USER_CONTENT_CHARS`, `MIN_TURNS`) and the provenance
  assertions for session, turn, and tool-call identifiers.

### Method

- Case-level changes only; the history fixture helper and the call signature stay unchanged.

### Details

- The per-session limit case asserts that a session producing more events than the configured limit stops at the limit,
  and that the per-call `max_entries` cap is a separate assertion.

### Companion test files
- N/A: this row is its own implementation row.

## Compatibility considerations

- `tests/agent/memory/test_memory_layer.py` asserts the pipeline behavior over the same DTO, so the two rows must agree
  on the canonical event types.

## Security considerations

- N/A: test assertions only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_extract.py`
- `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py`
- Expected: only canonical event types are emitted in Japanese and English, the excluded classes are not persisted, and
  the configured session limit is enforced.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The extraction tests assert the canonical event types, both languages, the exclusions, and the per-session limit.

## Out of Scope

- The classification implementation (`scripts/agent/memory/extract.py`), the event-type values (`UNK-01`), and the
  approved limit default (`UNK-04`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the Semantic and Q&A cases with canonical event-type cases | Pending | — | — | Values follow `UNK-01` |
| 2 | Add the Japanese, English, exclusion, and per-session-limit cases | Pending | — | — | |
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
- **Requirement ID**: `REQ-013` (test coverage of canonical extraction behavior)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `tests/agent/memory/test_memory_extract.py`
