## Goal

Add exactly one non-pending `- **Current Decision Approval**:` bullet to the `### Approval Record`
of `docs/10_adr/adr_02_01_002_platform-config-isolation.md`, recording the maintainer decision that
promotes the ADR-002 INV-04 verification row to `Blocking` / `Partial`, in the same commit as the row
flip itself (`REQ-001`, `REQ-002`, `REQ-003`; `docs/00_governance/governance_01_documentation-policy.md:329`).

## Scope
**Release unit**: adr002-inv04-gate-promotion-and-approval-record

Plan Phase 2. This document and the five `adrr013` procedures
(`implementations/20261129-193507_01_...md` to `implementations/20261129-193507_05_...md`) are staged
and committed as one change: the flipped matrix row and the approval record that authorizes it must
not land in separate commits.

## Assumptions

- The insertion point is re-verified 2026-11-29: `### Approval Record` is
  `docs/10_adr/adr_02_01_002_platform-config-isolation.md:300`; its three `Current Decision
  Approval` bullets are `:305` (decision text as of 2026-10-13), `:306` (the amended INV-04
  contract), and `:307` (the `Non-Blocking` / `Not Verified` row-state claim). The new bullet goes
  directly after `:307`, before the blank line and the `This ADR's Accepted status ...` paragraph.
- This Plan is gated: `tools/plan_dependency_order.py` (re-run 2026-11-29) reports
  `gated, blocked by plans/20261129-175111_adrr013_adr002-inv04-gate-promotion.md phase all`, from
  this Plan's own `Depends on` marker (`plans/20261129-185343_adrr017_adr002-approval-record-bullet.md:18`).
  The owner chose to proceed, so every pending step below carries the gated marker; only the owner
  clears it.
- Overlap judgment (`tools/check_plan_target_overlaps.py`, re-run 2026-11-29): `adrr013` targets the
  same file. Judged **compatible**: `adrr013` procedure 02 edits only the `### Automated Tests` row at
  `:232`; this document adds one line at `:307`; no line is edited by both.
- Size: the file is 25082 B (measured 2026-11-29) against `MAX_SIZE = 32768`
  (`tools/check_docs_structure.py:41`); `SIZE_EXCEPTIONS` (`tools/_docs_size_exceptions.py:17`) has no
  `adr_02_01_002_platform-config-isolation.md` key, so one bullet needs no ceiling entry. Procedure
  02 of `adrr013` predicts 25572 B for its own line; this bullet adds roughly 700 B on top of that,
  still below the ceiling. Confirm the measured size after both edits.
- The ledger fact behind AC-002 was re-checked 2026-11-29: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
  contains 23 `#### AAL-NNN` headings and none of them is `AAL-030` or `AAL-032`, even though the two
  existing ADR bullets name those ids. So the new bullet cites no `AAL-NNN` id at all: it names the
  preceding bullet instead, which is what `AC-002` requires and what
  `tools/check_adr_structure.py` rule (f) (`:29-31`, `_PENDING_BULLET_RE` at `:190`,
  `check_pending_approval_form` at `:323-352`) leaves unrestricted for a non-pending bullet.
- `tools/check_adr_preservation.py` compares this file with `HEAD`: the `## Approval` H2 body is an
  ERROR section (`_ERROR_SECTIONS` at `:70`, section comparison at `:166-168`), so one
  `section 'Approval' text changed` ERROR is expected and is recorded in the commit message, not
  suppressed (`rules/tool-gates.md`; precedent
  `implementations/done/20261019-095521_01_docs_10_adr_adr_02_008_sqlite-4db-separation.md.md`). The
  checker adds a `test citation added` ERROR only for a backticked `path.py::node` reference
  (`_TEST_REF_RE` at `:61`, comparison at `:155-161`), which is why the bullet names the test file
  without a `::` node: those three ERRORs come only from `adrr013` procedure 02.

## Design decisions

- Use the non-pending `- **Current Decision Approval**:` form: the approval is already given, and the
  pending form would require a ledger entry that does not exist (`AC-002`).
- Match the wording shape of the three existing bullets (approving form, what it covers, the
  no-date/no-names sentence) so the record reads as one continuous history rather than a new style.
- Name the test file, not its node ids: the bullet's job is to record the approval, and the citations
  themselves live in the matrix row and the ADR body row written by `adrr013`.

## Alternatives considered

- Rewrite the `:307` bullet to state the new row state: rejected, the issue's Constraints and `AC-001`
  require `:305`-`:307` to stay byte-identical; they record what was approved at the time.
- Add a Part 5 AAL ledger entry for this approval: rejected by the `adrr015` decision
  (`issues/20261129-170033_adrr015_adr002-inv04-ledger-entry.md`) and by `docs/00_governance/governance_03_issue-and-uncertainty-management.md:448-458`
  (ledger entries register decision text awaiting approval, which this is not).

## Implementation
### Target file
`docs/10_adr/adr_02_01_002_platform-config-isolation.md`

### Procedure

1. Insert one line directly after `:307` (the third `Current Decision Approval` bullet), with the
   exact text in Method.
2. Touch no other line: `:302`-`:307` and the paragraph after the bullet list stay byte-identical, and
   `## Approval`, `### Required Reviewers`, `### Automated Tests` (except the `adrr013` procedure 02
   line), `## Known Deviations`, `## Invariants`, and front matter are unchanged.
3. Confirm the diff of this file is exactly one added line from this procedure (the `adrr013` line at
   `:232` is that Plan's change, not this one).

### Method

```text
# Insert after docs/10_adr/adr_02_01_002_platform-config-isolation.md:307:
- **Current Decision Approval**: Task-level approval decision by the repository owner, recorded through the `adrr013` gate-promotion plan and issue trail on 2026-11-29, covers the INV-04 verification row as Blocking and Partial with the `tests/agent/test_security_audit_config_isolation.py` boundary tests that row now cites and the remaining Agent-side MCP transport coverage gap it names, and supersedes the Non-Blocking and Not Verified row-state claim of the preceding `Current Decision Approval` bullet. No approval date is recorded because the task context gives none; individual reviewer names are not recorded.
```

### Details

- The bullet is one physical line, matching the shape of `:305`-`:307` (no wrapped continuation).
- `2026-11-29` is the decision date recorded by the issue trail, not an approval date field; the
  sentence that states no approval date is recorded stays, as in the existing bullets.
- No `AAL-NNN` id appears in the new text (`AC-002`). The phrase "the preceding `Current Decision
  Approval` bullet" identifies the superseded claim by position, which is stable even though the
  ledger no longer contains the id that bullet names.

## Compatibility considerations

- `tools/check_adr_structure.py` rule (f) is satisfied: the bullet is not a pending bullet, so no
  ledger citation is required.
- `tools/check_adr_preservation.py` findings for this file after the shared commit: one
  `section 'Approval' text changed` ERROR from this bullet, plus the three `test citation added`
  ERRORs from `adrr013` procedure 02. All four are named in the commit message.
- `tools/check_adr_reference.py` and `tools/check_known_deviation_sync.py` are unaffected: the bullet
  adds no Related ADR item, no Implementation Reference item, and no deviation entry.
- No `docs/00_index.md`-registered document needs a content update from this change (Plan
  `Documentation Impact`).

## Security considerations

`N/A: an approval record. The gate state it authorizes is enforced by tools/check_adr_invariant_matrix.py and the CI cited-test runner.`

## Rollback considerations

`N/A: revert the shared commit`, which removes the bullet together with the row flip it approves.

## Validation plan

1. `uv run python tools/check_adr_structure.py` -> exit 0 (AC-002).
2. `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_002_platform-config-isolation.md`
   -> exit 0, post-edit size under 32768 B (AC-003).
3. `uv run python tools/check_adr_reference.py` and `uv run python tools/check_known_deviation_sync.py`
   -> exit 0.
4. `git diff -- docs/10_adr/adr_02_01_002_platform-config-isolation.md` -> one added line from this
   procedure plus the one `adrr013` procedure 02 line; `:305`-`:307` unchanged (AC-001).
5. `uv run python tools/check_adr_preservation.py` (run on the uncommitted shared release unit) ->
   only the expected `section 'Approval' text changed` and `test citation added` findings, each named
   in the commit message (AC-004).
6. `uv run pytest tests/tools/test_check_adr_structure.py tests/tools/test_check_adr_preservation.py tests/tools/test_check_docs_structure.py -q`
   -> all pass.
7. `uv run python tools/run_validation_gates.py` -> all selected gates Pass.
8. After the shared commit: `git show --stat HEAD` shows this file plus the five `adrr013` target
   files in one commit (AC-004, AC-005).

## Completion criteria

- `### Approval Record` carries exactly four `Current Decision Approval` bullets; the first three are
  byte-identical to their pre-edit text and the fourth is the line in Method.
- The new bullet uses the non-pending form, cites no `AAL-NNN` id, and names the superseded row-state
  claim.
- The gates above exit 0, the preservation findings are recorded rather than suppressed, and the
  bullet is committed in the same commit as the five gate-promotion target files.

## Out of Scope

- `### Automated Tests` `:232` and every other section of this ADR (owned by `adrr013` procedures 01-05).
- `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`,
  `tools/_docs_size_exceptions.py`, `tests/test_run_cited_adr_tests.py` (AC-005: no other file is
  touched by this Plan).
- Any `## Known Deviations` entry, any Part 1 Known Issue entry, and any Part 5 AAL ledger entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the one approval-record bullet after `:307` | Completed | 20261129-201901 | 20261129-201901 | Gate cleared by the owner 2026-11-29 (marker referenced plans/20261129-175111..., now plans/done/; plan_dependency_order.py reports the Plan ready). Files: docs/10_adr/adr_02_01_002_platform-config-isolation.md. One Current Decision Approval bullet inserted after the three existing bullets; exception-approval bullet count unchanged (0); the bullet names no AAL-NNN id or FQN invariant. |
| 2 | Run the gates named in the Validation plan and commit with the expected preservation findings named | Completed | 20261129-201901 | 20261129-201901 | validation results: check_adr_structure passes without a new AAL-NNN citation; check_adr_preservation reports the approved Approval-section ERROR named in the commit message; landed in the same commit as adrr013 procedures 01-05 per the release unit. |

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
- **Requirement ID**: `REQ-001` (one approval bullet records the gate-promotion decision), `REQ-002` (non-pending form, no ledger id), `REQ-003` (existing bullets unchanged), `REQ-004` (same commit as the gate-promotion Plan)
- **Source issue**: issues/20261129-183033_adrr017_adr002-approval-record-bullet.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-185343_adrr017_adr002-approval-record-bullet.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-195417
- **Related target files**: `docs/10_adr/adr_02_01_002_platform-config-isolation.md`
