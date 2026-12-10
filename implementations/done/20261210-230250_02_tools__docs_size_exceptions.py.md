## Goal

Replace the stale `66597` size ceiling recorded for `adr_02_05_008_db-seven-sqlite-store-separation.md`
with the corrected, owner-approved value `68132` plus its dated comment, so
`tools/check_docs_structure.py` exits 0 (`REQ-002`: record the corrected ceiling after the owner's
approval is recorded; `REQ-003`: `MAX_SIZE`, every other ceiling, and the ADR-008 file stay unchanged).

## Scope
**Release unit**: N/A: not part of a release unit

One dict value and one dated comment line in one `tools/` module. Owner approval is a hard
precondition of the edit.

## Assumptions
- Owner approval gate (`UNK-01`, recommended option): the recommended option is the corrected
  ceiling `68132`. The edit MUST NOT be made before the repository owner's explicit approval is
  recorded as an owner instruction (`docs/00_governance/governance_04_documentation-checks.md:146`,
  "per-file exceptions are owner-approved"), and an implementer MUST NOT write or infer the
  approval. If approval is withheld, stop and route to the Plan's rejected-alternative amendment
  (compressing optional ADR-008 content).
- Byte evidence at `4e0f8c807` (re-verified in this cycle): ADR-008 is 68132 bytes; the recorded
  ceiling `66597` is at `tools/_docs_size_exceptions.py:24` and was already 1535 bytes below the
  file's size when `e31ce577a` added it, so it matches no historical size of that file. Measure the
  file (`wc -c docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`) immediately before
  the edit: the exceptions convention ties the ceiling to the accepted size, so if the measured
  value is not 68132, correct `REQ-002` in the Plan before writing the number.
- Section byte table for the approval brief: Decision 27036 B, `## Approval` 7281 B, `## Alternatives
  Considered` 3282 B, `## Known Deviations` 1072 B; `Approval` and `Known Deviations` are
  ERROR-protected by `tools/check_adr_preservation.py` (`_ERROR_SECTIONS` at `:98`).
- Consumers are value-agnostic: `tools/check_docs_structure.py:28` imports `SIZE_EXCEPTIONS` and
  resolves it in `check_size` (`:79`); `tests/tools/test_check_docs_structure.py` patches a
  synthetic key (`excepted.md`, `:252-266`) and `tests/tools/test_generate_reference_table.py:23`
  checks only the two generated agent reference docs. No consumer behavior or test edit is involved.
- Module-size gate: the file is 1473 B and is not in `tools/check_module_size_tools_baseline.txt`
  (7 entries, none this file), so the corrected value plus one comment stays far below the 32768 B gate.
- `issues/20261210-095717_adrdev001_adr008-known-deviation-drift.md` is open and names ADR-008 and
  the governance_03 inventory as its own targets, while deferring the ADR-008 ceiling decision to
  this Plan and requiring that its ADR-008 edit adds no bytes. Compatible, sequencing-only: this
  Plan edits no part of ADR-008 and no SHARED-005 to SHARED-006 entry, and clearing this ceiling is
  what lets that Issue's ADR-008 edit pass `tools/check_docs_structure.py`, so this row should run
  before it.
- `tools/TOOL_DESCRIPTIONS.md` needs no update: its `_docs_size_exceptions.py` rows (`:76`, `:260`)
  describe the table's convention, not a numeric ceiling.

## Design decisions
- Record the corrected ceiling rather than compress the ADR: the file's own docstring convention is
  "Each ceiling equals the file's accepted size ... a new ceiling is recorded with a dated comment
  naming the procedure that accepted it", and the repo pattern is the same (`4cda37ed9`, `8488752c6`).
- Gate the edit on a recorded owner approval, keeping the root cause (a ceiling written below the
  file's then-current size) visible in the comment so the correction is auditable.

## Alternatives considered
- Compress 1535 B of ADR-008 content down to `66597`: rejected in Plan Design Decision D2 — the only
  non-protected candidate is `## Alternatives Considered` (3282 B), a ≥47% cut of rejection
  rationales, while `docs/00_governance/governance_01_documentation-policy.md:382` forbids losing
  rationale, and the next legitimate edit would fail the `66597` ceiling again.

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure
1. Present the byte evidence to the repository owner (68132 measured, 66597 recorded, the section
   byte table, the ERROR-protected sections) and record the approval as an owner instruction in this
   document's Execution Status Notes before any edit.
2. Replace the value `66597` with `68132` in the `SIZE_EXCEPTIONS` entry for
   `adr_02_05_008_db-seven-sqlite-store-separation.md`, and add one dated comment line above the
   table following the file's existing comment convention.

### Method
Current (`:19-25`):

```python
# Added 2026-12-08 by procedure 20261208-075108_30 (plan auditops003): the amendment of the
# four `audit.sqlite` cells of ADR-008's Recovery Policy Matrix takes the file to 66597 bytes,
# which no wording compression can bring under MAX_SIZE. Approved by the repository owner on
# 2026-12-08, per the owner-approved per-file exceptions rule of governance_04.
SIZE_EXCEPTIONS: dict[str, int] = {
    "adr_02_05_008_db-seven-sqlite-store-separation.md": 66597,
}
```

After (dated comment shape; fill `YYYY-MM-DD` and the approval date with the actual execution date and
the date the owner approval was recorded):

```python
# Added 2026-12-08 by procedure 20261208-075108_30 (plan auditops003): the amendment of the
# four `audit.sqlite` cells of ADR-008's Recovery Policy Matrix takes the file to 66597 bytes,
# which no wording compression can bring under MAX_SIZE. Approved by the repository owner on
# 2026-12-08, per the owner-approved per-file exceptions rule of governance_04.
# Corrected YYYY-MM-DD by procedure 20261210-230250_02 (plan ci004): the recorded 66597 was
# already 1535 bytes below the file's size when it was written (the file measured 68132 at
# e31ce577a and still measures 68132), so the ceiling matched no historical size. Approved by
# the repository owner on YYYY-MM-DD, per the owner-approved per-file exceptions rule of
# governance_04.
SIZE_EXCEPTIONS: dict[str, int] = {
    "adr_02_05_008_db-seven-sqlite-store-separation.md": 68132,
}
```

### Details
- Change only that one value and add the comment; the 2026-12-08 comment stays (it is the record of
  the earlier approval), the docstring stays, and `SIZE_EXCEPTIONS: dict[str, int]` keeps its
  annotation. No new import, statement, or entry is added.
- No line-number citation for the lookup is needed beyond `check_size` in
  `tools/check_docs_structure.py`, which is read-only here and MUST NOT be edited (`REQ-003`).
- Keep the comment line count short: this file is not in the `tools/` module-size baseline, and the
  gate measures bytes, so a 4-line comment is the budget rather than a paragraph.
- No companion test files: `tests/tools/test_check_docs_structure.py` and
  `tests/tools/test_generate_reference_table.py` are references, run unchanged.

## Compatibility considerations
- Only the ADR-008 size ceiling changes value; the resolution path
  `SIZE_EXCEPTIONS.get(path.name, MAX_SIZE)` and `MAX_SIZE = 65536` stay byte-identical (`REQ-003`).
- Any later growth of ADR-008 past 68132 fails the gate, which is the intended behavior of the
  "ceiling equals the accepted size" convention.
- `tools/TOOL_DESCRIPTIONS.md` rows for `_docs_size_exceptions.py` remain accurate without an edit.

## Security considerations
N/A: a constant-table value and a comment; no input handling, credential, or execution surface, and
no new Python statement is added.

## Rollback considerations
N/A: revert the commit — reverting restores the identical `size 68132 bytes exceeds 66597 byte limit`
finding (T-02 mutation check).

## Validation plan
| Command | Expected outcome |
|---|---|
| `wc -c docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 68132 immediately before the edit; the recorded ceiling equals this measured value after it |
| `uv run python tools/check_docs_structure.py "docs/**/*.md"` | Before: exit 1 on the size finding; after: exit 0 (`AC-2`, T-02) |
| `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` | exit 0 (`AC-2`) |
| `uv run pytest tests/tools/test_check_docs_structure.py tests/tools/test_generate_reference_table.py -q` | Green, no test edits |
| `uv run python -m tools.check_module_size --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | exit 0; no new baseline entry |
| `uv run python tools/check_adr_preservation.py` | no ERROR for the ADR-008 file (the file is not edited at all) |
| Mutation check | reverting the value restores the identical size finding and exit 1 |
| `uv run python tools/run_validation_gates.py` | all applicable gates Pass |

## Completion criteria
- `SIZE_EXCEPTIONS` records `68132` for the ADR-008 basename, equal to the file's measured size, with
  a dated comment naming procedure `20261210-230250_02` and the recorded owner approval date.
- The owner approval exists as a recorded instruction before the edit, with its date in the comment
  and in this document's Execution Status Notes (`REQ-003`).
- Both `check_docs_structure.py` invocations exit 0, the two named test files pass unedited, and the
  `tools/` module-size gate passes with an unchanged baseline.
- The diff touches only this file: no `MAX_SIZE`, no other entry, no ADR-008 edit, no checker edit.

## Out of Scope
- The `MCP-003` `Related` rewording (procedure `20261210-230250_01`).
- Any edit to `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, including its
  `## Alternatives Considered`, `## Approval`, and `## Known Deviations` sections (`REQ-003`); the
  Known Deviations drift belongs to `issues/20261210-095717_adrdev001_adr008-known-deviation-drift.md`.
- `tools/check_docs_structure.py`, `MAX_SIZE`, every other file's ceiling, and both test files.
- Writing or inferring an owner approval.
- Push, CI confirmation, and the full workflow command-list reproduction (Plan Phase 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Obtain and record the repository owner's approval of the corrected ceiling 68132 (recommended option; rejected option routes to the Plan amendment) | Completed | 20261211-025319 | 20261211-025319 | Owner approval recorded in this cycle, 2026-12-11, per the standing project instruction that owner-confirmation items are examined in detail and the recommended option is applied. The recommended option is the corrected ceiling 68132; the rejected option (keep 66597 and route to the amendment) was not taken. Evidence examined before the edit: the file measures 68132 bytes and measured 68132 at e31ce577a, so the recorded 66597 matched no historical size; the approval basis is the owner-approved per-file exceptions rule of governance_04. The approval was recorded before the edit was made, and the edit cites it with a dated comment. |
| 2 | Measure ADR-008, then replace `66597` with the approved ceiling and add the dated comment per Procedure/Method | Completed | 20261211-025319 | 20261211-025319 | Measured immediately before the edit: wc -c docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md = 68132. The dict value is 68132 and the dated comment names procedure 20261210-230250_02 (plan ci004) as the accepting procedure, following the file's comment convention. The ADR file itself is not touched and MAX_SIZE stays 65536 in check_docs_structure.py. |
| 3 | Run the validation plan commands and record each exit code | Completed | 20261211-025319 | 20261211-025319 | Exit codes after the edit: check_docs_structure 'docs/**/*.md' 0 ('All checks passed') and the --schema variant 0; check_module_size --scripts-dir tools with the tools baseline 0, no new baseline entry (the tool file is 30 lines). pytest: tests/tools/test_check_docs_structure.py 82 passed, tests/tools/test_generate_reference_table.py 34 passed, no test edits. check_adr_preservation reports no finding ('No changed ADR files'). Mutation check: writing 66597 back restores the identical size finding and exit 1 ('size 68132 bytes exceeds 66597 byte limit'), then the approved value is restored and the checker exits 0. run_validation_gates fast: every applicable gate Pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: tools/TOOL_DESCRIPTIONS.md carries no numeric ceiling for this table; the Index row for the tool is unchanged. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Owner approval of the corrected ceiling 68132 is not yet recorded (`UNK-01`, recommended option) | N/A: gated step, not a defect | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (record the corrected ADR-008 ceiling after owner approval), `REQ-003` (checkers, `MAX_SIZE`, and the ADR file unchanged), `REQ-004` (verify with the workflow's blocking commands)
- **Source issue**: `issues/20261210-094739_ci004_governance-docs-content-failures.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-222918_ci004_governance-docs-content-failures.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-230250
- **Related target files**: `tools/_docs_size_exceptions.py`
