# Implementation Procedure: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

## Goal

Rewrite the stale error-mapping sentence at `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:80` to the real 403/404/422 mapping owned by `file/common.py::setup_exception_handlers` (Plan REQ-005: drop the "400 or 422" branch that never existed in code).

## Scope
**Release unit**: common.py + three servers + test file (+ docs in the same commit)

- One sentence rewrite; documentation-only.

## Assumptions

- Execution order: after procedures 01-05 — the Plan's Documentation Impact requires the code to exist before the docs wording lands, so the content-policy gate sees a real symbol (`setup_exception_handlers`).
- Anchor `:80` verified line-stable at HEAD `4cfb1ebab` (verbatim token: "Error mapping: `FileAuthorizationError` 403, `FileNotFoundError` 404, `FileValidationError` 400 or 422"); re-confirm by that token before editing.

## Design decisions

- Wording mirrors `mcp_04_01:126`'s github clause style (names the handler module) and matches the already-correct `mcp_04_02:24`/`:49` mapping: 403 / 404 / 422, one status per exception, naming the single registration owner in `file/common.py` called by each file server.

## Alternatives considered

- N/A: the "400" branch is stale prose — `git log -S "_make_error_handler(400)"` over `scripts/mcp_servers/file/` is empty (Plan Assumptions Q2); no behavior alternative.

## Implementation
### Target file
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

### Procedure

- Replace the bullet at `:80` with: "- Error mapping: `FileAuthorizationError` 403, `FileNotFoundError` 404, `FileValidationError` 422, registered once by `setup_exception_handlers` in `file/common.py` and called by each file server."

### Method

- Token-locate the bullet by "Error mapping: `FileAuthorizationError`" within the `read_text_file` section; single-line bullet replacement, no adjacent edits.

### Details

- `mcp_04_02:24`/`:49` must remain byte-identical (`Error mapping: 403 ...422 ...` wording); the registration owner is documented once, here.

## Compatibility considerations

- N/A: docs-only; `mcpsrvrev007`'s `:126` github clause lies below `:80` and stays untouched.

## Security considerations

- N/A: prose accuracy fix; no security surface.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `rg -n "400 or 422" docs/22_mcp` -> empty (AC-4).
- `git diff docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` -> empty (AC-4).
- Docs gates per `rules/tool-gates.md`: `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py "docs/22_mcp/*.md"`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain agent`.

## Completion criteria

- `mcp_04_01` states one status per file-domain exception (403/404/422, no 400 branch) and names the `file/common.py` registration owner; all docs gates pass on the edited document.

## Out of Scope

- `mcp_04_02:24`/`:49` (correct as-is), `mcp_04_01:126` (owned by `mcpsrvrev007`), code and test changes (procedures 01-05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `:80` error-mapping sentence per Procedure/Method/Details | Completed | 20261218-081910 | 20261218-081933 | REQ-005; execute after procedures 01-05 Files: docs/22_mcp/mcp_04_01_web-search-file-read-github.md; :80 rewritten |
| 3 | Run the docs checkers named in Validation plan (`rules/tool-gates.md`) | Completed | 20261218-085602 | 20261218-085602 | check_docs_quality: No issues (179 files); check_docs_structure docs/22_mcp: OK; check_docs_content_policy: only pre-existing warning at 21_rag/rag_03_04:53 (out of scope); check_docs_consistency --domain agent: No issues found |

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
- **Requirement ID**: REQ-005 (docs sentence to the real 403/404/422 mapping)
- **Source issue**: `issues/20261214-174009_mcpsrvrev009_share-file-exception-registration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-081630_mcpsrvrev009_share-file-exception-registration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-080407
- **Related target files**: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
