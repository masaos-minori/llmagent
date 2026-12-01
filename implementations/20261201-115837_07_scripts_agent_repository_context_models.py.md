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
`scripts/agent/repository_context/models.py` (new)

### Procedure
1. Define `SnapshotSourceEntry` (new): `path`, `authority`, `content_hash`, `content` (immutable).
2. Define `SnapshotSection` (new): source path, heading, authority, content, content hash.
3. Define `RepositoryContextSnapshot` (new): the tuple of entries plus the aggregate counters
   (source count, aggregate size, candidate count, selected count, exclusion reasons) that rows 14 to 16
   read.
4. Add module docstring stating the ownership rule from Decision D3.

### Method
- Follow the frozen-dataclass convention of `scripts/agent/services/models.py:180`, the nearest sibling
  pattern for read-only view dataclasses.

### Details
- Field order: identity fields first, then content, then hash, so consumers never read content before
  validating the entry shape.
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
| 1 | Add the three frozen dataclasses and the module docstring | Pending | — | — | — |
| 2 | Tests: covered through row 21 (`tests/agent/repository_context/test_loader.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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
