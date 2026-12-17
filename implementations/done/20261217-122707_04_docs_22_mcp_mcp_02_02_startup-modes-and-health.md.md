## Goal

Replace the "Response Truncation" section of `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
with a short "Response Size" statement (no server-side bound; the agent context budget bounds
prompts, not tool responses), removing the suffix format and response-metadata claims that no
shipped model can carry (mcpsrvrev002 REQ-003).

## Scope
**Release unit**: delete + docs rewrite
Commit together with seq 01 (code/test deletion) and the other three docs (Plan
`## Release units`).
- In scope (this document): the `## Response Truncation` section body (`:155-165` at HEAD) replaced
  by a `## Response Size` section.
- Out of this document: the startup-gate prose edited by mcpsrvrev001 (`:71` region, already
  committed); the Server-Specific Health Response Fields section and everything after; the code
  deletion (seq 01).

## Assumptions

- Anchor re-derived at HEAD `7a5571834` per the Plan's sequencing rule (mcpsrvrev001 landed first):
  the section runs from the heading `## Response Truncation` (`:155`) through the four bullets
  ending at `:165`, then blank `:166`, then the `---` separator (`:167`) before
  `## Server-Specific Health Response Fields` (`:169`). The Plan's `:155-169` range corresponds to
  heading through the separator; the separator itself stays.
- The `truncation` keyword tag at `:194` (Keywords block) stays: it is a topic tag, not a behavior
  claim, and the replacement section still uses the word "truncation" in its negation.
- Replacement wording names the real boundary (agent context budget bounds prompts, not tool
  responses) per the Plan's `## Docs` row; `scripts/agent/context_budget.py` exists and bounds
  prompts (Plan Reference Files).

## Design decisions

- Replace, not delete: leaving the spot empty would leave integrators with no size discipline
  statement on the response path at all; the Plan demands an explicit Response Size statement (Plan
  Design decision 3).
- Keep the section heading style (`##`-section prose, no code block): the false `[TRUNCATED: ...]`
  format block is removed entirely (AC-3 forbids a `[TRUNCATED:` block in this section).
- Name the behavior positively ("returned in full") rather than only negating the old limit, so the
  doc states the shipped contract instead of describing what was removed.

## Alternatives considered

- Rewrite the section to describe storage-side truncation (`mcp_dedup_rows.py` sentinel, MDQ
  `is_truncated`): rejected — those are out-of-scope, storage-side, and do not bound
  `/v1/call_tool`; mixing them into this response section would create a new confusion.
- Delete the section and its heading outright: rejected — AC-3 checks the Response Size statement
  exists in this file.

## Implementation
### Target file
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
### Procedure
1. Replace the section from the heading line `## Response Truncation` through the last bullet
   (the "`total_bytes` and `actual_visible_bytes` in the HTTP response metadata ..." line) with:

   ```text
   ## Response Size

   `/v1/call_tool` results are returned in full: the server applies no size bound and appends no
   truncation notice. The agent's context budget bounds prompts, not tool responses, so an
   oversized tool output reaches the agent unchanged.
   ```

2. Keep the blank line and the `---` separator that follow the section, and every other line of the
   file byte-identical (including the mcpsrvrev001 sentence in the readiness paragraph near `:71`).
### Method
Token-anchored section replacement: from the line `## Response Truncation` to the line before the
blank line that precedes the `---` separator before `## Server-Specific Health Response Fields`.
### Details

- The new section is 4 lines + heading; the removed section is 11 content lines — the file shrinks;
  no other heading numbers or table shapes change, so `check_docs_structure.py` sees one clean
  section swap.
- The removed claims include the only docs description of `total_bytes`/`actual_visible_bytes` as
  HTTP metadata; after seq 01 lands these names exist nowhere in `scripts/` either (the whole
  mechanism is deleted).

## Compatibility considerations

- Docs-only edit. This file was also edited by mcpsrvrev001 (already committed); this edit touches a
  disjoint region (`:155-166`) and must leave the `:71` readiness paragraph byte-identical.
- `generate_reference_table.py --check` must stay green (no manifest references this section).

## Security considerations

- N/A: prose only; the statement removes an aspirational size limit rather than weakening any
  enforced control (no control was ever enforced).

## Rollback considerations

- Revert with the 002 commit; keeping the old section while the helper is deleted (or vice versa)
  re-creates the docs/code contradiction in either direction.

## Validation plan

- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_02_02_startup-modes-and-health.md`,
  `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`
  — green (batch run after all docs rows land).
- AC-3: the section is a Response Size statement with no `[TRUNCATED:` format block;
  `rg -n "MCP_MAX_RESPONSE_BYTES|_truncate_with_meta|TruncationResult" docs/` empty.

## Completion criteria

- The file contains a `## Response Size` section with the unbounded statement and no `[TRUNCATED:`
  block, no deleted-symbol names, and the `---` separator before the next section is preserved
  (AC-3).
- The mcpsrvrev001 sentence (names `shared.security.startup_flow.enforce_posture_gate`) is unchanged.
- Docs gates for `docs/22_mcp/` green.

## Out of Scope

- The code and test deletion (document seq 01); the other three documents (seq 03, 05, 06).
- The readiness/posture-gate paragraph near `:71` and the posture block (`:114-126`) — owned by the
  already-landed mcpsrvrev001.
- The Keywords block (`:186-194`): topic tags stay as they are.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-130603 | 20261217-130603 | Response Truncation section replaced with Response Size; separator and mcpsrvrev001 sentence untouched; changed files: docs/22_mcp/mcp_02_02_startup-modes-and-health.md |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: this row changes no test file |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-130603 | 20261217-130603 | docs gates green; check_docs_consistency --domain mcp clean; AC-3 greps pass (no [TRUNCATED: block; no deleted-symbol names |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261217-130603 | 20261217-130603 | this row is the docs change |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261214-174002_mcpsrvrev002_resolve-response-truncation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-071755_mcpsrvrev002_resolve-response-truncation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-122707
- **Related target files**: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
