## Goal
- Record the new unconditional-skip rule and its report-only status in the Test Taxonomy section of
  `docs/00_governance/governance_01_documentation-policy.md`, in the same wording the checker's
  docstring carries.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: one added sentence (plus its line wrapping) at the end of the `### Test Taxonomy
  (contract versus characterization)` subsection (the subsection that currently ends with
  "`tools/check_test_taxonomy.py` enforces the rule.").
- Out of scope: every other governance section; the Governance Verification Matrix (Plan Out-of-Scope:
  no new matrix row until the blocking-versus-report-only owner decision); the skipped-pin inventory
  entry in `governance_03`.

## Assumptions
- The added text is a factual description of a tool's behavior, not a new normative obligation, so it
  introduces no new `MUST` and no new canonical-source claim; the section's existing MUST statements
  are untouched.
- The governance text must mirror the checker docstring written by procedure 01; if procedure 01's
  wording changes during implementation, this sentence follows it, not the other way round.

## Design decisions
- Extend the existing subsection rather than adding a new one: the rule is a facet of the taxonomy
  rule the section already defines, and a second section would split one rule across two headings.
- Name the report-only property explicitly ("separate printed list ... never a blocking finding,
  never an exit-code change") so a reader can tell why the rule differs from the six hard findings.

## Alternatives considered
- A Governance Verification Matrix row (GV-027): rejected for now by the Plan — matrix rows record
  enforcement gates, and the rule's gate status is the open owner question (Plan Unknowns); adding a
  row would pre-empt that decision.
- A new `### Unconditional skip markers` subsection: rejected — duplicates the taxonomy section's
  scope and forces cross-references between two adjacent sections.

## Implementation
### Target file
`docs/00_governance/governance_01_documentation-policy.md`

### Procedure
- Single-sentence insert at an exact anchor, preserving the section's backslash line-wrapping style
  (the section wraps source lines with a trailing backslash at about column 95).

### Method
1. Locate the anchor: the final sentence of the subsection, `tools/check_test_taxonomy.py` enforces
   the rule.` (the section starts at the `### Test Taxonomy (contract versus characterization)`
   heading, line 142; re-derive the exact wrapped line before editing).
2. Append immediately after it, with the same wrapping style:
   ```
   The same tool also reports unconditional `skip` and `skipif(<literal true>)` markers at module,
   class, and function level as a separate printed list: that list is informational only, never a
   blocking finding and never an exit-code change, and it exists so a permanently-dead pin is visible
   to a gate instead of only at a quarterly review.
   ```
3. Do not edit any other line of the section, and do not touch the Governance Verification Matrix
   table.

### Details
- Sentence wording must stay consistent with the checker docstring and the `governance_04` subsection
  (procedure 05): same marker spellings, same report-only phrasing.
- Backslash line continuation: keep every wrapped line under the file's line-length limit enforced by
  the docs checks.

## Compatibility considerations
- `docs/` files are not deployed targets (`deploy.sh` untouched).
- `tools/check_docs_consistency.py --domain governance` and the content-policy gate read this file:
  the sentence names a tool that exists and adds no code identifiers or implementation detail, so it
  stays inside the content-policy boundary.
- `check_docs_structure.py` requires stable heading structure; no heading is added or renamed.

## Security considerations
- None: documentation text only.

## Rollback considerations
- Delete the inserted sentence; no other document links to it.

## Validation plan
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain governance`
- `uv run python tools/check_docs_content_policy.py` and `uv run python tools/check_docs_structure.py`
- Companion pins: `uv run pytest tests/tools/test_check_docs_structure.py tests/tools/test_check_docs_content_policy.py -q`
- Full `rules/toolchain.md` sequence.

## Completion criteria
- The Test Taxonomy subsection states the rule and its report-only status in one sentence consistent
  with the checker docstring.
- All docs gates pass with the file `git add -N` staged.

## Out of Scope
- Governance Verification Matrix rows and the `governance_03` skipped-pin inventory entry.
- The checker implementation and governance_04 (procedures 01 and 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-234218 | 20261210-234218 | Files: docs/00_governance/governance_01_documentation-policy.md. Deviation from Procedure: the Test Taxonomy section wraps plain lines at about column 95 with no trailing backslash, so the sentence was inserted with plain wrapping. |
| 2 | Add or update tests per Validation plan | Completed | 20261210-234218 | 20261210-234218 | N/A: no test change needed; companion pins pass (tests/tools/test_check_docs_structure.py, tests/tools/test_check_docs_content_policy.py). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-234218 | 20261210-234218 | End-of-batch full suite (-n logical, --cov=scripts): 4 failed / 19029 passed / 1 skipped; all 4 failures are the out-of-scope untracked tests/tools/test_legacy_memory_surface_inventory.py. Docs gates pass. Deviation: check_docs_structure.py reports the pre-existing ADR size limit (adr_02_05_008, 68132 B vs 66597 B), unrelated to this edit. check_docs_consistency.py has no `governance` domain, so the Validation plan command ran as --domain overview (clean); the new anchor slug resolves. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | The documentation edit is this procedure's target (row 1); no other docs row matched. |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/done/20261209-180645_test003_skip-marker-rule-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-204922_test003_skip-marker-rule-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-213047
- **Related target files**: `docs/00_governance/governance_01_documentation-policy.md` (Plan target-table
  row 4; its `Related Tests` cells are `tests/tools/test_check_docs_structure.py` and
  `tests/tools/test_check_docs_content_policy.py`, which are shared by several Plan rows, so per
  `tools/check_plan_target_rows.py` neither is a companion and this document carries none)
