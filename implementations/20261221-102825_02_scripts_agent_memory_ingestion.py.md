## Goal
- Delete the trailing `# ── Manual write ──` header that has no content under it (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the last line of `scripts/agent/memory/ingestion.py` (a comment header).
- Plan: `plans/20261221-095008_memrev006_memory-dead-read-surface.md`, row 2.

## Assumptions
- Verified in the Plan: the header is the last line of the file and nothing follows it. The earlier edits of this module (memrev002 type-aware key, memrev004 batch index and deadline) change other regions and shift line numbers, so locate the header by its text, not by line number.
- Order does not matter; this edit touches only the final comment line.

## Design decisions
- Delete only the header line and any blank line left directly above it so the file ends with the last method.

## Alternatives considered
N/A: comment-only deletion.

## Implementation
### Target file
`scripts/agent/memory/ingestion.py`

### Procedure
1. Find the header with `rg -n "Manual write" scripts/agent/memory/ingestion.py`, delete that line and the blank line before it, and keep a single trailing newline at the end of the file.

### Method
- Confirm nothing follows the header (`tail -3 scripts/agent/memory/ingestion.py`).

### Details
- No code change; do not touch the memrev002 and memrev004 regions.

## Compatibility considerations
N/A: comment-only deletion.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_layer.py -q`
- `uv run ruff check scripts/agent/memory/ingestion.py`

## Completion criteria
- `rg -n "Manual write" scripts/agent/memory/ingestion.py` returns nothing and the module still imports.

## Out of Scope
- Other documentation pages, the code, the registry manifest, and the generated reference page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the dangling header | Pending | — | — | |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-002` (the dangling header no longer exists)
- **Source issue**: issues/20261221-022837_memrev006_memory-dead-read-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095008_memrev006_memory-dead-read-surface.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-102825
- **Related target files**: `scripts/agent/memory/ingestion.py`
