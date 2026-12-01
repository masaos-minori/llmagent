## Goal
Create the snapshot data types shared by the loader, selector, framing, and diagnostics paths (REQ-002,
REQ-003; Decision D3: the snapshot contract is the boundary these consumers share).

## Scope
- New file with three frozen dataclasses: `SnapshotSourceEntry` (new), `SnapshotSection` (new),
  `RepositoryContextSnapshot` (new).
- No validation, no file access, no selection logic in this module.
**Release unit**: N/A: not part of a release unit

## Assumptions
- Entries hold `path`, `authority`, `content_hash`, and immutable content; a section entry additionally
  holds `heading` (REQ-003), so the selector and framing modules consume entries without re-parsing.
- Authority membership is not re-checked here: the approved set is defined once in row 2 and enforced on
  the candidate path, and the plan asserts the constraint through the loader test (row 21), not through a
  models-only test.
  - Confirmed (Step 3a, 2026-12-01, owner decision): the plan's Phase 2 bullet for this row ("authority
    field restricted to the approved set") is read as a field-level statement — this module carries the
    field and its shape checks, while membership is enforced by row 2's validator and asserted through
    row 21's loader test. Reading it as an enforcement point here would require importing
    `agent.services.config_validators`, which Decision D1's dependency direction forbids.
- This module does not import `scripts/agent/services/`: Decision D1 keeps the package importing only
  `shared` and `agent` model modules, so the row 2 constant is not imported here.

## Design decisions
- Plain frozen dataclasses with no methods beyond `__post_init__` shape checks; ownership of content and
  hashes stays inside the snapshot (Decision D3, data ownership).
- Sections are stored as a tuple, not a list, so the immutability rule holds after the swap.

## Alternatives considered
- Reusing the row 1 configuration dataclasses as snapshot entries. Rejected: configuration entries hold
  limits and flags, while snapshot entries hold content and hashes, and the config models must stay
  unmutated by the loader.

## Implementation
### Target file
`scripts/agent/repository_context/models.py` — created by this cycle (declared new at plan freeze, so the
`(new)` marker is dropped now that the file exists; `tools/detect_stale_references.py` reads the marker as
the procedure's premise and reports `new_target_exists` once the file is present)

### Procedure
1. Define `SnapshotSourceEntry` (new): `path`, `authority`, `content_hash`, `content` (immutable).
2. Define `SnapshotSection` (new): source path, heading, authority, content, content hash.
3. Define `RepositoryContextSnapshot` (new): the tuple of entries plus the aggregate counters
   (source count, aggregate size, candidate count, selected count, exclusion reasons) that rows 14 to 16
   read.
   - Correction (Step 3a, 2026-12-01, owner decision): "the tuple of entries" is both collections —
     `sources: tuple[SnapshotSourceEntry, ...]` and `sections: tuple[SnapshotSection, ...]`. The loader
     records one entry per source, which is where REQ-002's per-source content hash lives, while the
     selector ranks sections (REQ-003), so a single collection cannot serve both consumers. Counters are
     stored fields, not derived properties, so the module keeps no methods beyond `__post_init__`.
   - Deviation (2026-12-01, owner decision, applied during row 11's cycle): a fourth frozen dataclass,
     `SelectionResult` (`selected: tuple[SnapshotSection, ...]`, `snapshot:` the counter-updated copy),
     lives in this module because the selector records the per-turn counters on a copy (the copy rule
     above) and consumers need the rank order and the counters together. Rows 12 and 26 read it through
     the package public API.
   - Finding (Step 3a, 2026-12-01): `candidate_count`, `selected_count`, and `exclusion_reasons` describe
     one turn's selection, while Decision D3 makes the active snapshot immutable after the swap, so the
     selector records them on a copy (`dataclasses.replace`) rather than on the held snapshot. Confirmed
     against row 11's procedure when that cycle runs.
4. Add module docstring stating the ownership rule from Decision D3.

### Method
- Follow the frozen-dataclass convention of `scripts/agent/services/models.py:180`, the nearest sibling
  pattern for read-only view dataclasses.

### Details
- Field order: identity fields first, then content, then hash, so consumers never read content before
  validating the entry shape.
- `heading` is empty for a plain-text paragraph (the loader splits plain text by paragraph) and `content`
  may be empty for an empty file, so the shape checks require only `path`, `authority`, and
  `content_hash`, plus tuple containers and non-negative counters.
- Shape-check messages name the field and the violated shape and never include a value, following the
  REQ-011 wording convention used by `scripts/shared/config_field_types.py` (`must be str, got list` /
  `must not be empty`). The three private helpers are local to this module; no shared primitive is added
  because `shared.config_field_types` rules cover config values, not snapshot data types.
- The module stays well under the 24576 B gate.

## Compatibility considerations
- Additive: no existing module imports this file until rows 8, 9, 11, 12 are in place.

## Security considerations
- No content value is printed by any dataclass here; diagnostics read only the counters
  (`skills/DESIGN.md` No secrets in output).

## Rollback considerations
Remove the file; the package has no persisted state.

## Validation plan
- `uv run pytest tests/agent/repository_context/test_loader.py -v` — the immutability and authority
  constraints are asserted through the candidate-build and swap path in row 21 (Validation plan row 3).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- The three dataclasses are frozen, hold only the fields named in Decision D3, and the loader test module
  can construct and swap them.

## Out of Scope
- Path, limit, secret, and validation rules (rows 2 and 9); selection and framing (rows 11 and 12).
- Any `docs/*.md` change (amem009).

## Traceability note
The companion test row (row 21, `tests/agent/repository_context/test_loader.py`) covers this document's
assertions; see row 21's own document for its procedure.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three frozen dataclasses and the module docstring | Completed | 20261201-150216 | 20261201-150216 | three frozen dataclasses with shape-check helpers; sources and sections both retained per owner decision |
| 2 | Tests: covered through row 21 (`tests/agent/repository_context/test_loader.py`) | N/A | — | — | N/A: row 21 owns tests/agent/repository_context/test_loader.py, which carries rows 7 and 8 assertions |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass except the stale-manifest gate; (new) marker dropped on the Target file row so detect_stale_references passes Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | — | — | N/A: no docs/ row in this Plan (amem009 owns it) |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/repository_context/models.py`
