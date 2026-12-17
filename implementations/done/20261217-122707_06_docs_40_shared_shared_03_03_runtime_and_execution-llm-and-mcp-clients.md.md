## Goal

Drop the false truncation clause from the `ToolCallResult` contract sentence in
`docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`, describing the output as
returned from the server (mcpsrvrev002 REQ-003; a verification addition the Issue's docs sweep missed).

## Scope
**Release unit**: delete + docs rewrite
Commit together with seq 01 (code/test deletion) and the other three docs (Plan
`## Release units`).
- In scope (this document): one clause inside the `ToolCallResult` sentence at `:27`.
- Out of this document: every other sentence of the file; the code deletion (seq 01).

## Assumptions

- Anchor verified at HEAD `7a5571834`: `:27` contains "a frozen dataclass carrying the tool output
  (truncated if > `MCP_MAX_RESPONSE_BYTES`), an error flag, ...".
- The clause is false against the code: `rg -n "truncat" scripts/shared/transport_dto.py
  scripts/shared/http_transport.py scripts/shared/tool_transport_invoker.py` returns zero matches at
  HEAD (Plan Background re-verified) — `ToolCallResult` never truncates.
- Replacement wording: "carrying the tool output as returned by the server (no server-side
  truncation)," — keeps the sentence's list structure byte-identical outside the clause.

## Design decisions

- State the positive contract ("as returned by the server") with a short parenthetical rather than
  deleting the parenthetical silently: the sentence defines the DTO contract for agent-side readers,
  and the parenthetical is where those readers looked for the size rule.
- Do not extend the correction to name the unbounded behavior at length: `mcp_02_02` (seq 04) owns
  the Response Size statement; this file only has to stop attributing a nonexistent behavior to the
  DTO (Plan Design decision 4).

## Alternatives considered

- Delete the parenthetical with no replacement ("carrying the tool output, an error flag, ..."):
  acceptable but weaker — a reader could re-assume a bound elsewhere; the negation costs two words.

## Implementation
### Target file
`docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`
### Procedure
1. In the `ToolCallResult` sentence at `:27`, replace the exact substring
   `(truncated if > \`MCP_MAX_RESPONSE_BYTES\`)` with `(no server-side truncation)`.
2. Leave the rest of the sentence and the whole file otherwise byte-identical.
### Method
Token-anchored substring replacement inside one line; no other line of the file changes.
### Details

- This is the file's only reference to `MCP_MAX_RESPONSE_BYTES` (verified `rg -n` at HEAD: one match
  at `:27`), satisfying its share of the AC-3 docs sweep (`rg "truncated if"` empty).

## Compatibility considerations

- Docs-only edit in the `docs/40_shared/` domain: the docs consistency run for this file is
  `check_docs_consistency.py --domain shared` (Plan verification correction: the Issue's suggested
  `--domain agent` is the wrong domain per `rules/tool-gates.md`).

## Security considerations

- N/A: prose correction only.

## Rollback considerations

- Revert with the 002 commit; the clause names a constant that seq 01 deletes, so code and this doc
  must move together.

## Validation plan

- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`,
  `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain shared`
  — green (batch run after all docs rows land).
- AC-3: `rg -n "truncated if" docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`
  empty; the whole-docs deleted-symbol grep empty.

## Completion criteria

- The file contains no `MCP_MAX_RESPONSE_BYTES` reference and no "truncated if" clause (AC-3).
- `git diff` on this file shows exactly one changed line.
- Docs gates for `docs/40_shared/` (shared domain) green.

## Out of Scope

- The code and test deletion (document seq 01); the other three documents (seq 03, 04, 05).
- `scripts/shared/transport_dto.py`, `scripts/shared/http_transport.py`,
  `scripts/shared/tool_transport_invoker.py` — read-only evidence, byte-identical.
- Every other contract sentence in this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-130603 | 20261217-130603 | clause replaced with (no server-side truncation); changed files: docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: this row changes no test file |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-130603 | 20261217-130603 | docs gates green; check_docs_consistency --domain shared clean; AC-3 greps pass (truncated if empty) |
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
- **Related target files**: `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`
