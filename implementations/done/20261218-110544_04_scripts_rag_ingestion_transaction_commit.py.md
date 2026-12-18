## Goal

Make the two local-file decisions in `scripts/rag/ingestion/transaction_commit.py` ask the shared rule (REQ-003, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the file is unchanged since the evidence revision `632771286`; both literals hold: the stale-guard skip `and not url.startswith("file://")` at `:68` (inside `not force and ... and ETagManager(self._db, doc_id).is_stale_incoming(...)`) and the incoming-metadata write gate `if not (url.startswith("file://") or force):` at `:81` (the comment at `:77-80` explains file:// and force replaces always write incoming metadata).
- Landing order: after seq 01 of this batch (the rule exists). The ingestrev003 batch `20261218-104852` seq 04 has landed (commit `6bf1c3e2d`); its `insert` call-site edit sits below `:81` and the re-verification at HEAD confirms both anchors (`:68`, `:81`) are unchanged by it.
- The file imports nothing from `rag.utils` today; the new edge `rag.ingestion` -> `rag.utils` matches the existing pattern.

## Design decisions
- Only the operand text changes at both sites; the boolean short-circuit order and the `force` operand stay exactly as written (plan Risk 2 mitigation), so the stale-guard behavior for `file://`, HTTP and force payloads is bit-for-bit unchanged.

## Alternatives considered
- Collapsing the two conditions into one helper: rejected — the two sites guard different actions (guard skip vs metadata write) and the plan explicitly keeps the surrounding decision logic intact.

## Implementation
### Target file
`scripts/rag/ingestion/transaction_commit.py`

### Procedure
- Add `from rag.utils import is_local_file_url` to the import block (ruff isort order).
- Replace `url.startswith("file://")` at `:68` with `is_local_file_url(url)` (new).
- Replace `url.startswith("file://")` at `:81` with `is_local_file_url(url)` (new).
- No other statement, comment or import changes.

### Method
- Plan Phase 2; the existing stale-guard tests in `tests/rag/ingestion/test_ingestion_freshness.py` (file://, HTTP, force) run unmodified.

### Details
- After the change `rg -n "startswith\(\"file://\"" scripts/rag/ingestion/transaction_commit.py` reports nothing (AC-3).

## Compatibility considerations
- `commit`'s signature and the `ETagManager` guard calls are untouched; the call-site edits the 003 batch makes to `insert` sit below this row's statements (no conflict; recorded in the plan's Assumptions).

## Security considerations
N/A: predicate substitution; transaction boundaries unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/transaction_commit.py` | commit-level integration | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py -q` | Green; local-file cases unchanged (AC-3) |
| Readback | rg | `rg -n "startswith\(\"file://\"" scripts/rag/ingestion/transaction_commit.py` | No hits (AC-3) |
| Types | Static | `uv run mypy scripts`; `uv run ruff check`; `uv run radon cc` | Green; complexity unchanged |

## Completion criteria
- Both decision sites call `is_local_file_url` (new); the stale-guard tests pass unmodified (AC-3).

## Out of Scope
- The rule (seq 01); the `insert` call-site edit and freshness guard restructure (ingestrev003 batch); docs (seq 08-10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | N/A: covered by existing freshness tests | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |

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
- **Requirement ID**: `REQ-003` (both sites use the rule); `REQ-004` (no literal remains)
- **Source issue**: issues/20261214-215048_ingestrev004_file-url-predicate-sites.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175949_ingestrev004_file-url-predicate-sites.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-110544
- **Related target files**: `scripts/rag/ingestion/transaction_commit.py`
