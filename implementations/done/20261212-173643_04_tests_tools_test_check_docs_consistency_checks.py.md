## Goal

Add failing fixtures to `tests/tools/test_check_docs_consistency_checks.py` that pin the internal
link-check gaps: links whose file part contains `/` are never resolved, and a basename collision
collapses (REQ-003). The fixtures stay red until Plan Phase 5 lands.

## Scope
**Release unit**: link-gaps

Modifies only `tests/tools/test_check_docs_consistency_checks.py`. Row 5
(`tools/_docs_consistency_lib.py`) owns the fix.

## Assumptions
- The module already builds tmp_path document trees and calls library check functions on a
  `DocFile` list; the new fixtures import `check_broken_internal_links` from
  `tools._docs_consistency_lib` (not currently imported, checked 20261212) and reuse that shape.
- Fixture trees place documents under a `docs/` root inside tmp_path, with repository-relative
  paths derived the way `tools/_docs_markdown.py` discovers them.

## Design decisions
- Five positive fixtures (broken nested link, broken `../` link, missing anchor on a nested link,
  broken nested target with an anchor, basename collision) plus one negative fixture (valid nested
  link), matching AC-3 exactly.
- The collision fixture creates two documents sharing one basename in different directories under
  the same docs root and asserts exactly one collision finding naming both relative paths.

## Alternatives considered
- Driving the whole `check_docs_consistency.py --domain` CLI: rejected — the Plan's Validation plan
  targets this unit module, and the CLI adds unrelated domain checks to the fixture.

## Implementation
### Target file
`tests/tools/test_check_docs_consistency_checks.py`

### Procedure
1. Add the valid-nested-link negative case: a document at `docs/a/b.md` linking `c.md` in the same
   directory and one linking `../d/e.md` that exists — no findings.
2. Add broken-target cases: a nested link and a `../` link whose file part resolves to no file —
  one ERROR finding each naming the linking document and line.
3. Add the anchor cases: a nested link with `#section` where the target exists but the heading slug
   is missing (anchor finding), and a nested link with `#section` whose target file is missing
  (target finding; the anchor must not silence it).
4. Add the basename-collision case and assert one finding naming both documents' relative paths.
5. Confirm every new fixture fails before Phase 5 and passes after (REQ-007, AC-3).

### Method
- Write documents with the module's existing `_mk_file`/tmp_path helpers extended to nested
  directories; do not add a second docs-tree builder.
- Name each test after the case and AC-3 (for example `test_broken_nested_link_reported_ac3` (new)).

### Details
- Anchor fixtures use heading text whose slug is computable by the checker's heading-slug logic;
  the missing-anchor slug differs by one word.
- Collision fixture basenames are identical (`collision.md` under two directories) and neither
  document links anything, so the collision finding is the only finding.

## Compatibility considerations
- Additive tests only; the link-domain fixtures currently in the module stay unchanged and must
  stay green after row 5 lands (AC-3's valid cases).
- New cases fail until row 5 lands; rows 4-5 land in one change set (release unit link-gaps).

## Security considerations
- N/A: synthetic tmp_path documents.

## Rollback considerations
- Revert this file's commit together with row 5.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q` before row 5 lands | only the new cases fail, naming AC-3 |
| 2 | `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q` after row 5 lands | all cases green |
| 3 | `uv run ruff check tests/tools/test_check_docs_consistency_checks.py` and `uv run mypy tests/tools/test_check_docs_consistency_checks.py` | clean |
| 4 | mutation check: revert row 5's link resolution and confirm the matching fixture fails | expected failure |

## Completion criteria
- All five positive cases and the negative case exist and pass after row 5 lands (AC-3, AC-7).
- Every pre-existing test in the module still passes.

## Out of Scope
- `tools/_docs_consistency_lib.py` changes (row 5) and quality-rule fixtures (row 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the nested, `../`, anchor, and broken-target fixtures and confirm they fail | Completed | 20261212-185634 | 20261212-185634 | REQ-003, AC-3 |
| 2 | Add the basename-collision fixture and confirm it fails | Completed | 20261212-185634 | 20261212-185634 | REQ-003, AC-3 |
| 3 | Run the validation sequence (`rules/toolchain.md`) after row 5 lands | Completed | 20261212-185634 | 20261212-185634 |  |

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
- **Requirement ID**: `REQ-003` (path-bearing links resolved and collisions reported), `REQ-007`
  (fixture fails before its fix)
- **Source issue**: `issues/20261210-092951_adrval001_adr-validator-gap-hardening.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-101139_adrval001_adr-validator-gap-hardening.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-173643
- **Related target files**: `tests/tools/test_check_docs_consistency_checks.py`
