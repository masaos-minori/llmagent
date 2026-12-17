## Goal

Delete the false "All servers: maximum response size (`MCP_MAX_RESPONSE_BYTES`, truncated)" bullet
from the Output and Resource Limits list of `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`,
keeping the per-server limits that are real (mcpsrvrev002 REQ-003; a verification addition the Issue's
docs sweep missed).

## Scope
**Release unit**: delete + docs rewrite
Commit together with seq 01 (code/test deletion) and the other three docs (Plan
`## Release units`).
- In scope (this document): deletion of the single bullet at `:46`.
- Out of this document: the section's lead sentence and the surviving per-server bullets; the code
  deletion (seq 01).

## Assumptions

- Anchor verified at HEAD `7a5571834`: `:46` is `- All servers: maximum response size (\`MCP_MAX_RESPONSE_BYTES\`, truncated).`
  as the first bullet of `## Output and Resource Limits` (`:42`), followed by the shell-mcp (`:47`)
  and file/github/cicd/git (`:48`) bullets.
- After deletion, the lead sentence ("Every limit below is set by the owning server; values are
  owned by the server config files and fixed code limits.") still describes the remaining bullets
  accurately — all surviving limits are per-server and real (verified at HEAD: `max_output_kb`,
  `max_read_bytes` etc. exist in server configs/code; no rewording needed).

## Design decisions

- Delete, not reword: unlike the `mcp_01` constraint table (which needs an integrator-facing
  statement per AC-3), this list is a limits inventory; a non-limit does not belong in an inventory,
  and the unbounded statement already lives in `mcp_01` and `mcp_02_02` (seq 03-04).
- No compensating bullet: adding "no response-size bound" here would duplicate the `mcp_02_02`
  Response Size section; the docs gates check symbol absence, not presence, for this file (AC-3
  greps only that `rg "maximum response size"` is empty).

## Alternatives considered

- Reword to "All servers: no response-size bound": rejected — a constraints inventory lists
  enforced limits; the absence claim belongs where integrators read it (seq 03-04).

## Implementation
### Target file
`docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
### Procedure
1. Delete the line `:46` (the bullet and its newline); the surviving bullets (`:47-48`) shift up and
   stay byte-identical, as do the section heading, lead sentence, and blank lines around them.
### Method
Token-anchored single-line deletion: the line containing `All servers: maximum response size`.
### Details

- The bullet is the file's only reference to `MCP_MAX_RESPONSE_BYTES` (verified `rg -n` at HEAD: one
  match at `:46`), so deleting it satisfies the file's share of the AC-3 docs sweep.

## Compatibility considerations

- Docs-only edit; no manifest or generated table references this bullet.
- `check_docs_consistency.py --domain mcp` would flag the symbol once seq 01 deletes it from
  `scripts/` — the reason this edit rides in the same commit.

## Security considerations

- N/A: prose only; removes a claimed limit that never existed.

## Rollback considerations

- Revert with the 002 commit; keeping the bullet while the constant is deleted breaks the
  consistency gate.

## Validation plan

- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`,
  `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`
  — green (batch run after all docs rows land).
- AC-3: `rg -n "maximum response size" docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` empty;
  `rg -n "MCP_MAX_RESPONSE_BYTES|_truncate_with_meta|TruncationResult" docs/` empty.

## Completion criteria

- The file contains no `maximum response size` line and no deleted-symbol names (AC-3).
- `git diff` on this file shows exactly one deleted line.
- Docs gates for `docs/22_mcp/` green.

## Out of Scope

- The code and test deletion (document seq 01); the other three documents (seq 03, 04, 06).
- The surviving per-server limit bullets and every other section of this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-130603 | 20261217-130603 | bullet :46 deleted; surviving bullets byte-identical; changed files: docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: this row changes no test file |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-130603 | 20261217-130603 | docs gates green; check_docs_consistency --domain mcp clean; AC-3 greps pass (maximum response size empty) |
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
- **Related target files**: `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
