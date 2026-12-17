## Goal
- Record the depth range rule and where it is enforced in the `config/crawler.toml` section (REQ-005, REQ-007).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- The page's own statement at `:27` that config files own values while the validator owns the constraints is the reason the rule belongs here as a pointer to `scripts/shared/config_validator.py`, not as a value note (plan Design).
- Cross-plan overlap on this page is compatible with crawlrev006: this row writes only in the `config/crawler.toml` section (`:27-47`), while that plan's row writes elsewhere on the page. The RRF and SQLite plans edit the pipeline-config enumeration at `:68` and the key bullet at `:63`, which are different sections. Recorded line numbers shift once those plans land.
- `config/crawler.toml` itself is not edited; the NC-035 marker at `config/crawler.toml:49-50` and the shipped value at `:51` stay.

## Design decisions
- The section gains the range rule and the fact that the crawl path runs the shared validator that owns it, matching the precedent recorded at `config/crawler.toml:7-11` for numeric equality.

## Alternatives considered
- Writing the range into the config file as a comment; rejected by the plan's Documentation Impact: boundary semantics belong in the pipeline page and the configuration reference, not in a config comment.

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
- Add the depth minimum to the `config/crawler.toml` section (`docs/21_rag/rag_05_01-configuration-reference.md:27-47`), stating that a negative value is rejected at construction.
- Name the module that owns the constraint, `scripts/shared/config_validator.py`.

### Method
- One addition to the existing section; the BFS bounds sentence at `:33` gains the range for depth only.

### Details
- The equivalent validated-integer sentence at `:68` describes the pipeline config, not `crawler.toml`, and is not touched.

## Compatibility considerations
- `docs/00_index.md` names this page for RAG configuration parameters, so the documentation gate applies.
- The statement must match row 4's dict entry and row 3's call, which is AC-6.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` after `git add -N` on this file, per `rules/tool-gates.md`.
- Read-back against `scripts/shared/config_validator.py` and `scripts/rag/ingestion/crawler.py` (AC-6).

## Completion criteria
- The page states the depth range and names the module that enforces it for the crawl path, and `config/crawler.toml:49-50` is unchanged.

## Out of Scope
- The pipeline-config enumeration and key bullets other plans own; `config/crawler.toml`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the range rule and the enforcing module to the crawler configuration section | Completed | — | — | Verification findings: the crawler section cite :27-47 is :29-40 at HEAD and the sentence named as :33 is the first bullet; the equivalent validated-integer sentence cited at :68 is :68 and belongs to the pipeline config, so it was not touched as the procedure states. Applied: the bullet states the visited range as 0..max_depth inclusive for depth only, and the numeric minimums are stated with max_depth allowed 0, a negative value rejected at construction, and scripts/shared/config_validator.py named as the owner of the constraint executed by the constructor at the parse point |
| 2 | Read back the page against the code and run the documentation gates (`rules/tool-gates.md`) | Completed | — | — | Read back: the stated minimum matches _INT_MINIMUMS at scripts/shared/config_validator.py and the row 6 case that asserts ValueError naming max_depth; the shipped config keeps max_depth = 3 and the NC-035 marker is unchanged. Gates pass. The page links the error detail to rag_05_04, which row 12 rewrote to match |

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
- **Requirement ID**: `REQ-005` (the rule stated once and executed), `REQ-007` (documentation records where it is enforced)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
