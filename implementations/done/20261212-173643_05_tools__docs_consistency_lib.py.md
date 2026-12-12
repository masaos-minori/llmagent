## Goal

Fix the internal link check in `tools/_docs_consistency_lib.py` to resolve path-bearing links
against the linking document, key documents by repository-relative path, and report basename
collisions (REQ-003); add the shared stale-mention exemption predicate that row 7 consumes
(REQ-004, REQ-005).

## Scope
**Release unit**: link-gaps

Modifies only `tools/_docs_consistency_lib.py`. Row 4's fixtures pin the link behavior; row 6's
fixtures pin the predicate; row 7 imports it. The exemption-gaps unit depends on this row.

## Assumptions
- `DocFile` already carries `rel_path` (used at `tools/_docs_consistency_lib.py` line 191), so
  repository-relative keying needs no change in `tools/_docs_markdown.py` (Reference File).
- The live corpus has 346 path-bearing `.md` links, none broken when resolved relative to the
  linking document, and zero duplicate basenames (re-measured 20261212), so neither the resolution
  change nor the collision scan adds a corpus finding today.
- Plan UNK-01 (recommended option approved 20261212): the exemption shape is a table row, or a
  marker earlier in the same sentence — not table rows only. UNK-02: the approved ADR record
  section check lives in the shared predicate and is pinned by a row 6 fixture.
- `is_historical_line` (line 70) and the docs-basename pattern `_DOCS_BASENAME_RE` (line 44, renamed from its bare-filename predecessor by commit 1f43c5ad6) stay byte-identical (Plan
  Out-of-Scope, memc006 boundary).

## Design decisions
- Link resolution: normalize `posixpath.join(dirname(doc.rel_path), file_part)`; a resolved path
  leaving the docs root stays out of scope (today's comment at line 198 keeps its intent). A bare
  file part (no `/`) additionally falls back to the unique basename match so existing bare links
  stay green; an ambiguous basename never falls back (the collision finding covers it).
- Keying and collisions: replace `paths_by_name = {f.name: f ...}` (line 168) with a
  repository-relative-path map built once per docs tree; any basename shared by two or more
  documents yields exactly one ERROR finding at scan time (file = alphabetically first relative
  path, line_no = 1, message names every colliding relative path) — pinned by row 4's fixture.
- Shared predicate `is_stale_mention_exempt()` (new): inputs are the document's lines, the 1-based
  line number, the match offset in that line, and the document's relative path; it exempts only
  when the line is a Markdown table row, a history marker occurs in the same sentence before the
  match offset, or the line lies inside a `## Approval` or `## Known Deviations` section of a
  `docs/10_adr/*.md` document or an `AUTO-GENERATED` block. Add `QUALITY_HISTORICAL_MARKERS` (new)
  holding the six members of `tools/check_docs_quality.py`'s local `_HISTORICAL_MARKERS` (lines
  59-61); the library's existing `_HISTORICAL_MARKERS` (line 45, feeds `is_historical_line`) stays
  untouched and is not reused — its membership is wider (`retired`, Japanese markers) and REQ-004
  keeps the six-member vocabulary.
  The helper is O(lines) per document at worst; docs files are small and each checker calls it
  once per matched line.

## Alternatives considered
- Resolving every link strictly relative with no basename fallback: rejected — existing corpus
  bare links that only match by basename would become new findings, contradicting the measured
  clean corpus.
- Reporting collisions only when a link hits them: rejected — AC-3 requires a finding from the
  collision itself, and eager scanning also protects the basename fallback from ambiguity.
- Keeping the exemption logic in `tools/check_docs_quality.py`: rejected — that file sits at its
  34267-byte baseline ceiling and can only shrink (REQ-005).

## Implementation
### Target file
`tools/_docs_consistency_lib.py`

### Procedure
1. In `check_broken_internal_links` (line 161), replace the basename map (line 168) with the
   relative-path map plus the basename-collision scan described above.
2. Replace the `if "/" in file_part: continue` skip (lines 197-198) with the relative resolution,
   unique-basename fallback for bare names, target lookup, and target-missing ERROR; anchors on a
   resolved target are checked against the target document's heading slugs, and an anchor never
   suppresses a missing-target finding. The same-page anchor branch (lines 190-196) stays.
3. Add `QUALITY_HISTORICAL_MARKERS` (new), the approved-record position check, and
   `is_stale_mention_exempt()` (new) as new module members; no existing function body other than
   `check_broken_internal_links` changes.
4. Stay under the 32768-byte gate (file is 21480 bytes, no baseline row).

### Method
- Use `posixpath.normpath` only (no filesystem realpath): links are checked against the docs tree
  as discovered, matching how `DocFile.rel_path` is produced.
- Type new helpers fully (the module is mypy-clean today).

### Details
- Sentence boundary for the marker check: reuse the module's existing `_SENTENCE_END_RE` (line 59)
  to find the sentence span around the match; the marker test looks only at the text between the
  span start and the match offset, case-insensitively, same as today's `stripped.lower()` membership
  test. `is_historical_line` (line 70) is not reused and stays untouched.
- Table-row test: the line's `lstrip()` starts with `|` (covers separator rows indirectly — they
  carry no stale pattern).
- Approved-record check needs section headings: track the last `## ` heading seen before the line
  while iterating; `## Approval` and `## Known Deviations` (exact, case-sensitive) mark the exempt
  span until the next `## ` heading. AUTO-GENERATED blocks are marked by their existing generated
  banner marker text in the line scan.

## Compatibility considerations
- Consumers are the docs consistency domain checkers and `tools/check_docs_quality.py`; issue
  fields and severity vocabulary are unchanged, so `tools/TOOL_DESCRIPTIONS.md` stays unchanged
  (Plan Reference Files).
- Collision output is new on a corpus measured to have zero duplicate basenames (20261212), so no
  pre-commit or CI redness is expected; any new finding is reported, not fixed here (Plan Risk).

## Security considerations
- N/A: repository Markdown text only; no path traversal outside the docs tree by design (resolved
  paths outside the docs root are skipped).

## Rollback considerations
- Revert this file's commit together with row 4 (release unit link-gaps); row 7 imports the new
  predicate and must be reverted in the same window if this row is rolled back.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q` | row 4 fixtures pass |
| 2 | `uv run python tools/check_docs_consistency.py` for each domain in `agent mcp rag deployment overview eventbus shared db` | each exits 0 |
| 3 | `uv run ruff check tools/_docs_consistency_lib.py` and `uv run mypy tools/_docs_consistency_lib.py` and `uv run bandit -q tools/_docs_consistency_lib.py` | no findings |
| 4 | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | no regression |
| 5 | mutation check: revert the resolution change or the predicate and confirm the matching fixture fails | expected failure |

## Completion criteria
- A broken nested link, a broken `../` link, a missing anchor on a nested link, and a basename
  collision each produce a finding; a valid nested link produces none (AC-3).
- `is_stale_mention_exempt()` (new) exempts exactly: a table row, a same-sentence earlier marker,
  and approved ADR record positions; an incidental word or `/session ` on a prose line is not
  exempt (AC-4 contract for row 7).
- All eight domains of the consistency checker still exit 0 on the live corpus (AC-7).

## Out of Scope
- `is_historical_line` and `_DOCS_BASENAME_RE` (memc006 Plan, closed; the pattern was renamed from its bare-filename predecessor by commit 1f43c5ad6).
- The quality-rule checker call site (row 7) and its fixtures (row 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the basename map with relative keying and the collision scan | Completed | 20261212-185634 | 20261212-185634 | REQ-003, AC-3 |
| 2 | Replace the `/` skip with document-relative resolution and anchor checks | Completed | 20261212-185634 | 20261212-185634 | REQ-003, AC-3 |
| 3 | Add the shared exemption predicate and marker set | Completed | 20261212-185634 | 20261212-185634 | REQ-004, REQ-005 |
| 4 | Verify with rows 4 and 6 fixtures and run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-185634 | 20261212-185634 |  |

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
- **Requirement ID**: `REQ-003` (path-bearing links resolved, collisions reported), `REQ-004`
  (shared narrowed exemption), `REQ-005` (size gate for the quality tool)
- **Source issue**: `issues/20261210-092951_adrval001_adr-validator-gap-hardening.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-101139_adrval001_adr-validator-gap-hardening.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-173643
- **Related target files**: `tools/_docs_consistency_lib.py`
