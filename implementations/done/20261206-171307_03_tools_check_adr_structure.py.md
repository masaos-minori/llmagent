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
- Live content passes both new rules today (Plan Step 2), corrected by Step 3a on 2026-12-06:
  AAL-021/022/023 are cited by pending bullets in
  `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md:489-491`. Live ADRs
  do cite AAL IDs in non-pending `### Approval Record` bullets —
  `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md:285-287` (AAL-004/005/020),
  `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:356-366`,
  `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:358-361` — so the
  recorded-approval condition must be gated on the entry still existing in the ledger, and those
  historical IDs have no Part 5 entry today, which is why the live run stays at 3 warnings
  (exit 0).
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
4. Add the new function to `collect_issues()` (chain term after
   `check_pending_approval_form(docs, _load_ledger_ids())`, before `check_decision_identifiers`)
   and add check (h) to the docstring's check list (the header count line changes from "Seven
   checks" to "Eight checks"). Item (f)'s wording also changes, because the recorded-approval
   condition lands inside that function: the docstring line for (f) must state both the pending
   citation and the recorded-approval condition, otherwise seq 06's row has no docstring source
   to mirror.

### Method

- Non-pending citation inside `### Approval Record` = approval recorded per the policy's
  removal condition; an entry still listed is approved-but-active.
- Reverse check direction completes the existing forward check (pending bullet → entry);
  together they enforce bidirectional consistency.

### Details

- Reuse `_LEDGER_ID_RE`, `_PENDING_BULLET_RE`, `_APPROVAL_RECORD_RE`; do not change
  `render_json` or `main`.
- `_ADR_FILE_RE` gains a capture group on the `NNN` part so the reverse check can derive the
  `ADR-NNN` name from the ADR filename; matching behaviour is unchanged and the tests that pin
  the pattern stay green.
- `load_ledger_entry_adrs` reads `_LEDGER_DOC` and delegates to `parse_ledger_entry_adrs` (the
  pure parser, Active Items scoped through `_ledger_active_item_lines`), so the parser is testable
  without live Part 5 content and each function stays below radon grade C. Active Items scoping is
  applied here to match REQ-005's "active ledger entry" wording.
- `check_pending_approval_form`'s fenced-aware Approval Record scan is factored into
  `_approval_record_lines(doc)`, used by both conditions, so the extended function measures
  radon C(11) rather than the C(12) it was before this procedure.
- Reverse-reference findings are reported against the ledger document at the entry heading line,
  the convention `check_referential_integrity` uses in the sibling checker, with the ADR name in
  the message.

### Companion test files

- `tests/tools/test_check_adr_structure.py`
  - Procedure: add valid and invalid fixtures for the reverse check (bidirectionally
    consistent fixture passes; entry without a citing pending bullet fails) and for the
    recorded-approval half (non-pending citation of an existing entry fails), following the
    existing per-check class pattern (REQ-006). Fixtures pass an explicit entry-id → ADR map
    argument, matching `check_pending_approval_form(docs, ledger_ids)`'s two-argument pattern, so
    they do not depend on live Part 5 content. The file's only live-document tests today are
    `TestLedgerIds.test_ledger_document_exists_and_lists_entries` (uses `_LEDGER_DOC`) and
    `TestAdrFileNamePattern.test_every_real_adr_file_matches`; `check_pending_approval_form` has
    no live-content test, and the new checks are not added as one. A parser-scoping test
    (`TestParseLedgerEntryAdrs`) covers the Active Items scope with in-memory lines, following
    `TestLedgerIds`'s pattern.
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
| Complexity and size | `uv run radon cc tools/check_adr_structure.py -s -n C`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | No new C-grade function; module stays below the 32768 B `tools/` gate and is not in either baseline |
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
| 1 | Add `check_reverse_references` (new), `load_ledger_entry_adrs` (new), the `check_pending_approval_form` extension, `collect_issues` wiring, and docstring item (h) | Completed | 20261206-181412 | 20261206-182716 | implemented; _ADR_FILE_RE gained the NNN capture group, Active Items scoping split into _ledger_active_item_lines, record scan factored into _approval_record_lines (function C(12) -> C(11)); docstring (f) wording and (h) added, header Seven->Eight |
| 2 | Add companion fixtures for both new check classes | Completed | — | 20261206-182716 | 56 tests pass (4 new reverse-reference cases, 3 recorded-approval cases, 3 parser-scoping cases) |
| 3 | Run the tool gates and targeted/impact-based test sequence | Completed | — | 20261206-184426 | as recorded earlier; end-of-batch run confirms it - same full-suite and diff-cover results as seq 01; one test added afterwards (test_pending_bullet_inside_a_fenced_block_does_not_count) covers the fenced-block skip in the reverse-citation scan. Remaining uncovered lines are the live-read wrapper and the main() wiring chain |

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
- **Source issue**: issues/done/20261127-085939_amem011_approval-ledger-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261206-164638_amem011_approval-ledger-checks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-171307
- **Related target files**: `tools/check_adr_structure.py`, `tests/tools/test_check_adr_structure.py`
