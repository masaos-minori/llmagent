## Goal

Replace the false "Max response size" row in `docs/22_mcp/mcp_01_system_overview.md`'s Major
Constraints table with an explicit statement that MCP responses are not size-bounded, so the
integrator-facing constraint table matches the shipped behavior (mcpsrvrev002 REQ-003).

## Scope
**Release unit**: delete + docs rewrite
Commit together with seq 01 (code/test deletion) and the other three docs; docs alone would
contradict the code, code alone would leave this table stale (Plan `## Release units`).
- In scope (this document): one table row at `:127`.
- Out of this document: every other row of the Major Constraints table and every other section of
  the file; the code deletion (seq 01).

## Assumptions

- Anchor verified at HEAD `7a5571834`: `docs/22_mcp/mcp_01_system_overview.md:127` is the table row
  `| Max response size | Fixed limit (\`MCP_MAX_RESPONSE_BYTES\`) | \`scripts/mcp_servers/server.py\` |`
  (byte-identical to the Plan's `:127` claim; the 001 docs edit did not shift this file).
- The replacement keeps the same `Constraint | Value | Source` table shape (Plan Risks mitigation:
  replacements follow the surrounding section shapes).
- The Source column names the live response builder (`scripts/mcp_servers/dispatch.py`'s
  `_to_call_tool_response`), the module that actually determines the payload size today.

## Design decisions

- Explicit unbounded statement rather than deleting the row: the acceptance criterion (AC-3) demands
  `rg "Max response size"` still report a statement, because a missing row would leave integrators
  without any size discipline at all in the table (Plan Design decision 3).
- Wording names the real boundary (the agent context budget bounds prompts, not tool responses) so
  the table states where size discipline exists and where it does not.

## Alternatives considered

- Delete the row silently: rejected — AC-3 requires a positive unbounded statement; a gap in a
  constraints table reads as "no constraint", which is true but unstated.
- Reword to "planned limit": rejected — no enforcement is planned; that would recreate a docs/code
  contradiction (UNK-01 owns any future enforcement decision).

## Implementation
### Target file
`docs/22_mcp/mcp_01_system_overview.md`
### Procedure
1. Replace the single table row at `:127` with:
   `| Max response size | No server-side bound: `/v1/call_tool` results are returned in full; the agent context budget bounds prompts, not tool responses | `scripts/mcp_servers/dispatch.py` (`_to_call_tool_response`) |`
2. Leave the table header, every other row, and all surrounding sections byte-identical.
### Method
Token-anchored single-row replacement: locate the row containing `Max response size` in the Major
Constraints table; edit that line only.
### Details

- The new row must not reintroduce any deleted symbol name: the words
  `MCP_MAX_RESPONSE_BYTES`, `_truncate_with_meta`, `TruncationResult` must not appear anywhere in
  the docs tree after seq 03-06 land (AC-3 grep).
- Half-width symbols only; existing table voice (declarative, no marketing).

## Compatibility considerations

- Docs-only edit; `generate_reference_table.py --check` must stay green (this table is hand-written,
  not generated — `rg registry/` shows no manifest references these names).
- `check_docs_consistency.py --domain mcp` cross-checks symbol references against `scripts/`: after
  seq 01 lands, any surviving `MCP_MAX_RESPONSE_BYTES` mention in this file would fail, which is the
  mechanism that makes the four docs part of the same release unit.

## Security considerations

- N/A: prose change only. The statement makes the absence of a size bound explicit, which is the
  honest operational information integrators need.

## Rollback considerations

- Revert this row with the 002 commit; a code-only rollback (keeping this row) would restore the
  contradiction in the opposite direction.

## Validation plan

- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_01_system_overview.md`,
  `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`
  — green (AC-6; run once for the batch after all docs rows land).
- AC-3 greps: `rg -n "MCP_MAX_RESPONSE_BYTES|_truncate_with_meta|TruncationResult" docs/` empty;
  `rg -n "Max response size" docs/22_mcp/mcp_01_system_overview.md` reports the unbounded statement.

## Completion criteria

- The file contains no reference to the deleted names and `rg "Max response size"` reports an
  explicit no-server-side-bound statement (AC-3).
- `git diff` on this file shows exactly one changed line.
- The docs gates for `docs/22_mcp/` are green.

## Out of Scope

- The code and test deletion (document seq 01); the other three documents (seq 04-06).
- Every other row/section of this file, and `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
  (verified: no truncation references at HEAD).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-130603 | 20261217-130603 | row :127 replaced with the unbounded-response constraint row; changed files: docs/22_mcp/mcp_01_system_overview.md |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: this row changes no test file |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-130603 | 20261217-130603 | docs gates green; check_docs_consistency --domain mcp clean; AC-3 greps pass (no deleted-symbol names; Max response size row present) |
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
- **Related target files**: `docs/22_mcp/mcp_01_system_overview.md`
