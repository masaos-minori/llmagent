# Implementation Procedure: docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md

## Goal
- Editorial pass on this document: split the confirmed long prose paragraphs at sentence boundaries and normalize
  heading depth to the level the document's contract grouping uses (`REQ-003`, `REQ-004`, `REQ-007`). Documentation
  only, no technical meaning change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-142205_healthdocs003_mcp-health-doc-rebuild.md` on this file:
  sequencing dependency — this pass runs after that Plan is implemented, and heading depth is normalized to the
  level its per-contract sections use; the pass may not reverse any wording that plan recorded.
- Confirmed long prose lines (re-verified 2026-12-02): `:20`, `:43`, `:57`, `:62`, `:72` plus `:73`, `:74`, `:80`,
  `:113`, `:123`, `:135`, `:139` — 13 lines in total, more than the Issue enumerated. The `statistics.--- Tool
  Scheduling ---` pattern at `:129-133` is inside a fenced block and is not a defect; fenced content is not
  reformatted.
- Confirmed heading-depth jumps: `## Health Reasons Priority` followed by `#### Degraded Reasons Are Not Stored`
  (`:38`), and `##` sections jumping to `####` at `:111` and `:115` while `###` siblings exist at the same level.
- No inbound heading anchors to this file were found in Step 2 (`REQ-004`, AC-003); re-check before renaming any
  heading.
- Migration wording (`replaced` at `:65`, `:232`, `:316`) is store-identity classification vocabulary and must not be
  removed (Plan Out-of-Scope).
- Defect lines may move after the preceding rewrite; apply each requirement to content present at implementation
  time (UNK-01). Where the preceding plan's per-contract section rebuild already normalizes the depth, this row is
  a verification-only no-change.
  Step 1 re-verification 2026-12-02 against the current file: the preceding healthdocs003 rewrite already satisfied
  both requirements, so this cycle is a verification-only no-change with no file modified. Searches over the current
  file: no prose paragraph over 200 characters (`REQ-003` satisfied); no `####` heading remains — all headings are
  `##` per contract with `###` subsections (`REQ-004` satisfied); the `statistics.--- Tool Scheduling ---` fenced
  block no longer exists in the current content (removed by the rewrite, not a defect to reformat); no joined
  links, no unfenced console output, no unformatted identifiers remain. Inbound-anchor re-check: no anchored links
  to this file exist in `docs/`; the heading text was not renamed. Migration vocabulary (`replaced`) retained
  (`Plan Out-of-Scope`). The `NC-004` registration recorded by the preceding plan remains in
  `governance_03` Part 2 and is not reversed.

## Design decisions
- Normalize to the document's contract grouping level (`##` per contract, `###` per subsection); heading text is not
  renamed, only depth is corrected, so inbound anchors cannot break (`REQ-004`).

## Alternatives considered
N/A: editorial pass with no technical meaning change; no design alternative.

## Implementation
### Target file
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`

### Procedure
- Re-run the Step 2 searches on this file and record which confirmed defects remain (step 1).
- Split the confirmed long prose paragraphs at sentence boundaries; normalize the three `####` jumps to the
  document's contract grouping level (step 2).

### Method
- Evidence locations at verification time (2026-12-02): long prose lines listed in Assumptions; heading lines `:38`,
  `:111`, `:115`.
- Read `docs/00_governance/governance_04_documentation-templates.md` for the structure the pass must not break
  (front matter, tail sections, heading usage); do not modify it (`REQ-004`, `REQ-007`).

### Details
- Do not reformat code blocks, tables, or front matter (`REQ-003`).
- Report the disconfirmed claims for this file (the fenced separator, unfenced console output, unformatted
  identifiers, joined links) as no-change (`REQ-006`).

## Compatibility considerations
- Keep the state/effect and availability-hint wording consistent with the routing-authority plan's ADR row, which
  links to this document.
- Front matter, generated guard blocks, and cross-document anchors are preserved (`REQ-007`).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` — internal-link
  reachability, pass (Validation plan row for this file, REQ-007).
- `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` — pass on the
  changed file (`rules/tool-gates.md` docs rows).
- Re-run the heading-depth scan after the restructure and re-check inbound anchors (AC-003).
- Re-run the fenced-block, separator, and identifier searches; report as no-change (REQ-006).

## Completion criteria
- No prose paragraph over 200 characters remains and heading depth in this file is consistent with no inbound anchor
  broken (AC-003).
- No contract term, state code, error code, or classification was altered (AC-004).
- Disconfirmed claims reported as no-change and all validation commands pass (AC-005).

## Out of Scope
- The audit runbook and the other documents that mention `audit.log` (report only).
- Any heading rename, and any content change to the fenced statistics block.
- Routing and dedup documents.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-183000 | 20261202-183500 | Re-verification against current content (post healthdocs003 rewrite): no prose >200, no heading-depth jump (all ## per contract, ### subsections), fenced statistics block absent, disconfirmed claims remain no-change. Verification-only, no file modified. |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | 20261202-183500 | 20261202-184000 | check_docs_structure.py pass (internal links reachable), check_docs_content_policy.py pass (pre-existing out-of-scope warning at 22_mcp/mcp_04_03:85), run_validation_gates.py pass. Heading-depth scan re-run: clean. Inbound anchors: none exist; none broken. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this document is the documentation change |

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
- **Requirement ID**: `REQ-003` (long paragraphs), `REQ-004` (heading depth), `REQ-006` (disconfirmed claims
  reported), `REQ-007` (preservation and gates)
- **Source issue**: `issues/20261201-180802_editdocs004_docs-editorial-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-143154_editdocs004_docs-editorial-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-155044
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
