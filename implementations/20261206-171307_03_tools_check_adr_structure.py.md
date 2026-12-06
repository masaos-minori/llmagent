# Implementation procedure for tools/check_adr_structure.py

## Goal

Add the reverse-reference check (REQ-005, every active ledger entry must be cited by a
pending bullet in the ADR it names) and the ADR-side half of REQ-004 (approval recorded in an
ADR's `### Approval Record` while the entry is still listed), both `ERROR`.

## Scope
**Release unit**: N/A: not part of a release unit

Modify only `tools/check_adr_structure.py` plus its companion test file. The entry-side half
of REQ-004 (recorded Approver/Date) is implemented by the sibling procedure (seq 01).

## Assumptions

- New findings are `ERROR` (Blocking), matching the existing check classes.
- Live content passes both new rules today (Plan Step 2): AAL-021/022/023 are cited by
  pending bullets in `adr_02_02_003`, and no live ADR cites an AAL ID outside a pending
  bullet, so the live run stays at 3 warnings (exit 0).
- `tests/tools/test_run_validation_gates.py`'s pinned `_ADR_GATES` mapping stays unchanged.

## Design decisions

- The reverse check lands as a new function `check_reverse_references` (new) fed by a small
  helper `load_ledger_entry_adrs` (new) that maps each Part 5 entry id to the ADR named by its
  ADR field bullet; extending `check_pending_approval_form` itself with the reverse direction
  would mix forward-existence and reverse-citation responsibilities.
- The REQ-004 ADR-side half stays inside `check_pending_approval_form` (new condition in the
  existing function): it already scans `### Approval Record` bullets and holds the ledger id
  set, so an AAL citation in a non-pending bullet is exactly a recorded approval.

## Alternatives considered

- N/A: a standalone ledger checker was rejected at plan level (Plan Design D1).

## Implementation
### Target file
`tools/check_adr_structure.py`

### Procedure

1. Add `load_ledger_entry_adrs` (new): parse the Part 5 section of the ledger document into
   entry id → ADR name (from the ADR field bullet), using `_LEDGER_DOC`.
2. Add `check_reverse_references` (new): for each active ledger entry, require a pending
   bullet in the named ADR's `### Approval Record`; report `ERROR` when the citation is
   missing (AC-05).
3. Extend `check_pending_approval_form`: a cited AAL ID found in a non-pending Approval Record
   bullet while the entry still exists in the ledger is reported `ERROR` (REQ-004 half).
4. Add the new function to `collect_issues()` and add check (h) to the docstring's check list
   (the header count line changes from seven to eight checks).

### Method

- Non-pending citation inside `### Approval Record` = approval recorded per the policy's
  removal condition; an entry still listed is approved-but-active.
- Reverse check direction completes the existing forward check (pending bullet → entry);
  together they enforce bidirectional consistency.

### Details

- Reuse `_LEDGER_ID_RE`, `_PENDING_BULLET_RE`, `_APPROVAL_RECORD_RE`; do not change
  `render_json` or `main`.

### Companion test files

- `tests/tools/test_check_adr_structure.py`
  - Procedure: add valid and invalid fixtures for the reverse check (bidirectionally
    consistent fixture passes; entry without a citing pending bullet fails) and for the
    recorded-approval half (non-pending citation of an existing entry fails), following the
    existing per-check class pattern; keep the live-ADR-file test green (REQ-006).
  - Validation: `uv run pytest tests/tools/test_check_adr_structure.py`; live run stays at
    3 warnings, exit 0.

## Compatibility considerations

- `tools/TOOL_DESCRIPTIONS.md` rows for both checkers are updated by the sibling procedure
  (seq 06); the docstring change must match the row text enforced by `check_tool_descriptions_sync.py`.

## Security considerations

- N/A: read-only documentation checker.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Step | Command | Expected outcome |
|---|---|---|
| Tool gates | `uv run ruff format tools/check_adr_structure.py`; `uv run ruff check tools/check_adr_structure.py --fix`; `uv run mypy tools/check_adr_structure.py`; `uv run bandit -c pyproject.toml tools/check_adr_structure.py` | Clean |
| Targeted tests | `uv run pytest tests/tools/test_check_adr_structure.py` | New fixtures pass per class; existing tests green |
| Impact-based run | `uv run pytest tests/tools/ -q`; `uv run python tools/check_test_taxonomy.py` | All green |
| Live run | `uv run python tools/check_adr_structure.py` | Stays at 3 warnings, exit 0 |

## Completion criteria

- A fixture with a one-directional mismatch fails at `ERROR`; a bidirectionally consistent
  fixture passes (AC-05).
- A fixture with a recorded approval still listed in the ledger fails at `ERROR` (AC-04).
- The live ADR files and live ledger produce no finding from the new checks; static gates are
  clean.

## Out of Scope

- Changing ADR content or ledger content (Plan Out-of-Scope).
- The entry-side half of REQ-004 (seq 01); documentation and tool-row updates (seq 05, seq 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `check_reverse_references` (new), `load_ledger_entry_adrs` (new), the `check_pending_approval_form` extension, `collect_issues` wiring, and docstring item (h) | Pending | — | — | |
| 2 | Add companion fixtures for both new check classes | Pending | — | — | `tests/tools/test_check_adr_structure.py` |
| 3 | Run the tool gates and targeted/impact-based test sequence | Pending | — | — | Live run must stay at 3 warnings |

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
- **Requirement ID**: REQ-005 (reverse reference direction), REQ-004 (ADR-side half, recorded approval); companion fixtures for REQ-006 (test fixtures per class)
- **Source issue**: issues/20261127-085939_amem011_approval-ledger-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-164638_amem011_approval-ledger-checks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-171307
- **Related target files**: `tools/check_adr_structure.py`, `tests/tools/test_check_adr_structure.py`
