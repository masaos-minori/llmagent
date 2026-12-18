## Goal

Add the package shebang to `scripts/rag/ingestion/etag_manager.py` without touching its docstring text or body (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `9eb36c169`: superseded on history only — the ingestrev002 batch `710cc9f1b` edited this file's body after the evidence revision `632771286`; the anchors still hold, re-measured live: line 1 is the docstring opener `"""scripts/rag/ingestion/etag_manager.py` with no shebang, and the body line "ETag manager for document freshness tracking." follows. A `head -1` sweep over `scripts/rag/ingestion/*.py` still finds exactly two modules without a shebang: this file and `document_manager.py` (plan Step 2 correction, re-confirmed — the Issue named only one). File is 6596 B.
- The file is baselined `missing separator` in `tools/check_docstrings_baseline.txt`; because the docstring text is not changed here, the baseline entry stays valid and the baseline file must remain unchanged (REQ-005).
- Cross-batch: the ingestrev002 batch `20261218-103626` and the ingestrev003 batch `20261218-104852` edit this file's class docstrings and body in earlier statements (plan Target Files row): this row adds one line at the top; compatible in any landing order.

## Design decisions
- One added line: `#!/usr/bin/env python3` before the docstring opener (REQ-004). No docstring rewrite — the verification found the missing shebang, not a wrong description, and the Issue's Out-of-Scope keeps the `ETagManager` docstrings with the ingestrev002/003 plans.

## Alternatives considered
- Rewriting the docstring to the em-dash standard while touching line 1: rejected (UNK-01; would stale the baseline entry and duplicate the ingestrev003 batch's ownership of the class docstrings).

## Implementation
### Target file
`scripts/rag/ingestion/etag_manager.py`

### Procedure
- Insert the shebang as line 1; touch nothing else in the file.

### Method
- Plan Phase 1; run the AC-3 shebang sweep and the docstring gate in Phase 2.

### Details
- Shebang on a module invoked through imports is convention only; no runtime effect (plan Assumptions).

## Compatibility considerations
- `tests/rag/ingestion/test_ingester_etag_guard.py` passes unmodified — no behavior change (plan Target Files row).
- `ruff` accepts the shebang line on an otherwise unchanged file.

## Security considerations
N/A: one-line convention change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/etag_manager.py` | shebang read-back | `head -1 scripts/rag/ingestion/*.py | sort | uniq -c` | One shebang line for every module (AC-3) |
| Docstring gate | baseline integrity | `uv run python tools/check_docstrings.py`; `git diff tools/check_docstrings_baseline.txt` | No new violation, no stale entry; baseline unchanged (AC-4) |
| Diff purity | one line | `git diff scripts/rag/ingestion/etag_manager.py` | Shebang line only (AC-4) |
| Behavior | regression | `uv run pytest tests/rag/ingestion -q` | Green, count unchanged (AC-6) |

## Completion criteria
- The module starts with the package shebang, its docstring and body are byte-identical otherwise, and the gate, baseline and test counts are unchanged (REQ-004, AC-3, AC-4).

## Out of Scope
- The `ETagManager` docstrings (ingestrev002 and ingestrev003 plans); the docstring text of this file; the em-dash standard and baseline (UNK-01); `document_manager.py` (seq 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | N/A: one-line convention row, no tests added by this Plan | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs read back only; no doc row |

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
- **Requirement ID**: `REQ-004` (shebang parity); `REQ-005` (docstring text unchanged, baseline unchanged)
- **Source issue**: issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181129_ingestrev011_module-docstring-class-miscount.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-122911
- **Related target files**: `scripts/rag/ingestion/etag_manager.py`
