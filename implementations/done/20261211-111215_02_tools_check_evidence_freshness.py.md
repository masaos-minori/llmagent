## Goal
Add `record --write` that patches the Evidence revision value in the document (`REQ-001`).

## Scope
**Release unit**: evidence-write

## Assumptions
- `main` parses `command`, `doc`, `--also`, `--root` and, for `record`, prints `- **Evidence revision**: <sha>` after the dirty-file check and the `HEAD` read (lines 160-192).
- `_REVISION_RE` accepts only a 40-hex value, so the write uses its own pattern that matches the label line whatever its value (a template placeholder included).
- `tools._atomic_write` provides `atomic_write_text`, `add_dry_run_argument`, and `print_dry_run`; other tools of the same kind import them.

## Design decisions
- `--write` is valid only with `record`; the plain output stays unchanged without it.
- Refusals return 1 with a `refused:` message on stderr and write nothing.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/check_evidence_freshness.py`

### Procedure
1. Import `atomic_write_text`, `add_dry_run_argument`, and `print_dry_run` from `tools._atomic_write`.
2. In `main`, add the `--write` flag (`store_true`) and `add_dry_run_argument(parser)`.
3. In the `record` branch, after `head` is read: when `--write` is set, call a new helper `_write_revision(doc, sha, dry_run)` and return its status instead of printing only the line.
4. `_write_revision` (new): read the text with `_read`, replace the first line matching `^- \*\*Evidence revision\*\*:.*$` (multiline) with `- **Evidence revision**: <sha>`; when no line matches print `refused: no Evidence revision line in <doc>` to stderr and return 1; on `--dry-run` print the diff with `print_dry_run`; otherwise write atomically.
5. Reject `--write` with `check` (argparse error or exit 2).

### Method
- Keep the helper under 20 lines.

### Details
- New symbol: `_write_revision` (new). Size 7732 bytes before; measure after.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_check_evidence_freshness.py -q`; mutation check: make the helper return without writing and confirm the seq 01 test fails; `uv run ruff format` and `uv run ruff check` on the file; `uv run mypy tools/check_evidence_freshness.py`; `uv run bandit tools/check_evidence_freshness.py`. size gate.

## Completion criteria
- `record --write` updates the revision in place, refuses on a missing line or dirty cited files, and the default output is unchanged (`REQ-001`).

## Out of Scope
- The `check` command; any other field of the document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the flag, the import, and `_write_revision` (new) | Completed | 20261211-124223 | 20261211-124223 | Files: tools/check_evidence_freshness.py |
| 2 | Wire the `record` branch and reject `--write` with `check` | Completed | 20261211-124223 | 20261211-124223 |  |
| 3 | Run the tests and the mutation check | Completed | 20261211-124223 | 20261211-124223 |  |
| 4 | Run ruff, mypy, bandit, and the size gate | Completed | 20261211-130158 | 20261211-130158 | mutation check: removing the atomic_write_text call made test_record_write_replaces_only_the_revision_value fail; check --write exits 2; ruff, mypy, bandit and the size gate pass; release-unit: row maps to the validation-sequence row and stayed In Progress until the end-of-unit full suite (evidence-write and traceability-write combined): 19233 passed, 1 skipped; coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change) |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261211-104223_planfin001_plan-finalize-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105528_planfin001_plan-finalize-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111215
- **Related target files**: `tools/check_evidence_freshness.py`
