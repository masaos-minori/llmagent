## Goal

Make `scripts/mcp_servers/mdq/parser.py` state the fence-content exclusion in its own feature list, so the module, the two tool descriptions, and the canonical MDQ document state the same subset (`REQ-001`, the fence decision stated in one place; `AC-1`).

## Scope
**Release unit**: N/A: not part of a release unit

- One bullet is added to the module docstring's feature list; no parsing behavior changes.
- The plan's Phase 1 golden tests (row 08) already pin the behavior this statement describes, so this row follows them.

## Assumptions

- The documented exclusion is the plan default (plan UNK-01): fence content stays out of the searchable section body. This row states it; it does not change it, because the issue excludes behavior changes.
- The exclusion is implemented at lines 107-110 (`if in_fence:` then `continue`), so the statement describes existing behavior rather than a planned behavior.
- `tools/check_docstrings_baseline.txt` line 186 records `mcp_servers/mdq/parser.py` as `empty description`; the change adds content to the description, so the entry stays valid and the docstring gate stays green. Verified 20261130: the baseline entry is at line 186 and `check_docstrings.py` reports no new violation.
- The module is 11189 B, below the 24576 B gate in `tools/check_module_size.py` (Step 3b correction 20261130: the plan's Predictable-fallout note records 9551 B, which is the size at plan time; the current size is 11189 B. Both are below the gate, so the conclusion is unchanged).

## Design decisions

- State the exclusion inside the existing feature list rather than as a new section: the feature list is the module's stated scope, and `docs/22_mcp/mcp_04_04_mdq.md` already states the same rule in its Markdown Compatibility Scope table.
- Word the bullet as the consequence for retrieval, not as an implementation note, because `AC-1` compares three sources that a client can read.

## Alternatives considered

- `N/A: docstring-only change.` Making fence content searchable is the owner decision recorded as plan UNK-01; that is a behavior change owned by another plan.

## Implementation
### Target file
`scripts/mcp_servers/mdq/parser.py`

### Procedure
1. In the Supported Markdown features list (heading at line 9, bullets lines 10-19; Step 3b correction 20261130: the procedure recorded 9-16, which was the list at plan time — the frontmatter bullet now spans lines 15-18), add one bullet after the fenced-code bullet (line 11) that states the section-body exclusion.

### Method

- Order: the golden tests in row 08 are written first (plan Phase 1), so this wording is checked against tests that already pin it, and the descriptions in row 02 are aligned after it (plan Phase 2).
- The wording has to match what `docs/22_mcp/mcp_04_04_mdq.md` states, so `uv run python tools/check_docs_consistency.py --domain mcp` cannot show a doc-versus-code divergence on this point.

### Details

- Wording: `- Content inside a fence is not part of the section body, so it is not indexed and not searchable.`
- The existing bullet at line 11 keeps the heading rule (`#` inside fences are not headings); the added bullet covers the body exclusion, which is the part the feature list never stated.

## Compatibility considerations

- No test asserts docstring content in this module, and `tools/check_docstrings.py` checks only the path prefix, the separator, and that the description is non-empty.
- `tests/mcp_servers/mdq/test_mdq_service.py` and `tests/mcp_servers/mdq/test_parser.py` continue to pass unchanged, which is what confirms no behavior moved.

## Security considerations

- `N/A: docstring text only.`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

- `uv run python tools/check_docstrings.py`
- `uv run pytest tests/mcp_servers/mdq/test_parser.py tests/mcp_servers/mdq/test_mdq_service.py`
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- The feature list states the section-body exclusion (`AC-1`).
- The parser statement, the two tool descriptions (row 02), and `docs/22_mcp/mcp_04_04_mdq.md` (row 06) agree on the same subset (`AC-1`).
- The four fence-language golden tests in row 08 pass, so the statement matches the behavior.

## Out of Scope

- The tool descriptions (`scripts/mcp_servers/mdq/mdq_tools.py`, row 02) and the canonical document (`docs/22_mcp/mcp_04_04_mdq.md`, row 06).
- The fence-handling loop itself: no behavior change is in scope for this row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261130-142131 | 20261130-142131 | Plan Phase 2 Step 3b corrections applied before writing: recorded size 9551 B is 11189 B at current HEAD, and the recorded feature-list range 9-16 is heading line 9 with bullets 10-19. Bullet inserted after line 11 with the plan's wording. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Assertions live in row 08; this row adds none N/A for this row: assertions live in row 08; this row adds none. Targeted run tests/mcp_servers/mdq/test_parser.py + test_mdq_service.py 91 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261130-142131 | 20261130-142131 | check_docstrings OK (263 grandfathered, baseline entry line 186 unchanged); check_module_size OK; ruff format/check clean; check_docs_consistency --domain mcp: no issues; full suite passes at the Phase 2 boundary; diff-cover N/A: docstring text only, no executable line changed. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A for this row: the documentation change is row 06 |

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
- **Requirement ID**: REQ-001 (the fence decision stated in one place), AC-1
- **Source issue**: `issues/20261119-142132_mdqmcp010_mdq-release-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-203046_mdqmcp010_mdq-release-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-095153
- **Related target files**: `scripts/mcp_servers/mdq/parser.py`
