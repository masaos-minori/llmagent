## Goal

- Part 1 Option A in `scripts/rag/stages/search.py`: delete the runtime `import httpx as _httpx` and rewrite its only use as the string cast `cast("httpx.AsyncClient", http)`, then rewrite the `get_embedding` from-import comment to name the test seam it really protects, naming no cycle (REQ-001, REQ-002, REQ-003, REQ-004).

## Scope

**Release unit**: honest import placement

## Assumptions

- Verified at HEAD 146f02001: `:5` is `from __future__ import annotations`; `:15-16` is the guarded `if TYPE_CHECKING: import httpx` block; `:35` annotates `_search_all_queries`'s `http: httpx.AsyncClient | None`; `:47` reads `import httpx as _httpx  # lazy: avoids circular import at module level`; `:49-51` is the function-level `from rag.llm_client import (get_embedding, ...)` with the second lazy comment; `:58` and `:75` already use the string-cast form (`cast("list[RawHit]", ...)`); `:91` reads `return await get_embedding(q, cast(_httpx.AsyncClient, http), embed_url)`; `SearchStage.__init__`'s `http: httpx.AsyncClient | None = None` is at `:150`; file size 6882 B; `rg -c "cast\("` reports 3 in this file.
- `rg -n "_httpx" scripts/rag/stages/search.py` matches only `:47` and `:91` at HEAD, so deleting the alias strands nothing else (Plan Predictable fallout check).
- No cycle exists to preserve: the Issue's AST closure scan shows `rag.llm_client`'s import closure does not contain `rag.stages`, and `git log -S "from rag.stages" -- scripts/rag/llm_client.py` returns no commit (re-checked in this cycle's Frozen revalidation against the current `scripts/rag/llm_client.py`).
- No cross-plan `Gated` overlap applies: Plan Assumptions (step 8b overlap judgment) records `scripts/rag/stages/search.py` as overlapping no other Frozen Plan's target rows, and this cycle re-checked the target tables of every closed `piprev` Plan (`piprev001` to `piprev010`) - none has a target row for this file.

## Design decisions

- Adopt Option A over Option B (comments only): the `httpx` half is already proven green (mypy 513 clean, ruff clean, 1050 passed under the recorded patch), and leaving the runtime import keeps a name alive purely to spell a type (Plan Design decision 1).
- Keep the `get_embedding` from-import exactly where it is: its placement is load-bearing for the 21 `"rag.llm_client.get_embedding"` patch sites in `tests/rag/test_rag_stages.py` (verified 21 at HEAD), and only the comment changes (Plan Design decision 1, 4).

## Alternatives considered

- Option C (move `get_embedding` to module level): deferred to a follow-up with its measured cost - 21 patch-target strings must be rewritten in the same commit, and a source-only move produced exactly 11 loud test failures in the recorded probe (Plan Design decision 1; `UNK-02`).
- Renaming the seam comment to mention `rag.stages.search.get_embedding`: rejected - under Option A that name does not exist at module level, so the honest-looking wording would not describe what the tests patch (Plan Design decision 4).

## Implementation

### Target file
`scripts/rag/stages/search.py`

### Procedure

1. Re-locate by content (after the six sequenced Plans land): the function-level import block inside `_search_all_queries` - the `import httpx as _httpx` line and the `from rag.llm_client import (...)` line with its lazy comment - and the `get_embedding` call line holding `cast(_httpx.AsyncClient, http)` (Plan Phase 1).
2. Delete the `import httpx as _httpx` line and the blank line it leaves, and rewrite the call-site cast as `cast("httpx.AsyncClient", http)`, the string form `:58` and `:75` already use (Plan Phase 2, REQ-002, REQ-004).
3. Replace the `get_embedding` from-import comment with the seam sentence - `get_embedding` is imported here so `tests/rag/test_rag_stages.py` can patch `rag.llm_client.get_embedding` and have it apply to this module - naming no cycle (Plan Phase 2, REQ-003).
4. Land steps 2-3 as one commit, then run `uv run mypy scripts`, `uv run ruff check scripts/rag`, `uv run ruff format --check`, and `uv run pytest tests/rag -q` (Plan Phase 2).

### Method

- One comment rewrite plus an import deletion paired with the string-cast rewrite; splitting the deletion from the cast rewrite would leave an undefined name at the call site (Plan Dependency graphing), so the row is one commit.
- The string cast type-checks with no runtime import because `:5` postpones annotations and `:15-16` supplies `httpx` to the type checker; mypy 513-source-files-clean is the proof (AC-2).

### Details

- The words `circular` and `noqa` must appear nowhere in the file after the edit (REQ-001); add no `# noqa` marker - `pyproject.toml:112-120` already made import placement a deliberately unpoliced rule (Plan Historical analysis).
- Do not touch the `if TYPE_CHECKING:` block, the `http: httpx.AsyncClient | None` annotations, the two string casts at the leg call sites, or any body of `_search_all_queries` or `SearchStage` - only the import block, the one cast expression, and the one comment change (Validation plan).
- `radon cc` ranks stay unchanged: no function body changes in this row (Plan Validation quality baseline).

## Compatibility considerations

- The 21 `"rag.llm_client.get_embedding"`, 17 `"rag.stages.search.RagRepository"`, and 3 `"rag.stages.search.logger"` patch strings in `tests/rag/test_rag_stages.py` (counts verified at HEAD) keep injecting because the from-import placement is preserved; this commit touches no test file (Affected areas: Low blast radius).
- The three `patch("rag.stages.search._search_all_queries")` sites in `tests/rag/test_rag_pipeline_stage.py:161,183,216` keep working unchanged (Plan Reference Files).

## Security considerations

- No new input handling; the change is import placement and wording only (Plan Operational dependency inspection).

## Rollback considerations

- Reverting the commit restores the alias import, the alias-form cast, and the old comment together; no other file references `_httpx` (Predictable fallout check).

## Validation plan

- `rg -n "circular" scripts/rag/stages` and `rg -n "noqa" scripts/rag/stages/search.py` return no match (AC-1).
- `rg -n "^import httpx|import httpx as" scripts/rag/stages/search.py` and `rg -n "_httpx" scripts/rag/stages/search.py` return no match; `rg -n "cast\(\"httpx.AsyncClient\", http\)" scripts/rag/stages/search.py` returns exactly one match (AC-2).
- `uv run mypy scripts` reports "Success: no issues found in 513 source files" (AC-2, Validation plan).
- `uv run pytest tests/rag -q` passes at the step 1 baseline count (1050 at HEAD) with no changed assertion (Plan Phase 2).

## Completion criteria

- The file contains no `circular` or `noqa` text, no runtime `httpx` import, and exactly one string-form `cast("httpx.AsyncClient", http)`; the `from rag.llm_client import get_embedding` statement remains inside `_search_all_queries` with a comment naming the patch seam; mypy, ruff, and `tests/rag` are green (REQ-001 to REQ-004; AC-1, AC-2).

## Out of Scope

- Moving `get_embedding` to module level (Option C, `UNK-02`); the 21 patch-target rewrites; the `scripts/rag/ingestion/**` "avoid circular imports" comments and the 20 `noqa: E402` markers (`UNK-01`); the seam guard test (seq 02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import block and the call-site cast by content; capture the `tests/rag` 1050 baseline (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |
| 2 | Delete the `import httpx as _httpx` line and rewrite the call-site cast to the string form (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |
| 3 | Rewrite the `get_embedding` from-import comment to name the test seam (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |
| 4 | Run mypy, ruff check, ruff format check, and the `tests/rag` suite (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | executed in piprev011 commits 6b7d13d6c fe5cdc25f 36dd5e692 7ec5c2eb6 |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004
- **Source issue**: issues/done/20261214-204011_piprev011_false-lazy-import-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-120829_piprev011_false-lazy-import-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-022710
- **Related target files**: `scripts/rag/stages/search.py`

## Execution Result (2026-12-16)
- Verification at HEAD c917e6f88 confirmed the record's content anchors after the gated edits: the runtime `import httpx as _httpx` with the lazy comment sat at `:47`, the function-level `from rag.llm_client import (get_embedding, ...)` with the second lazy comment at `:49-51`, the call site `cast(_httpx.AsyncClient, http)` at `:91`, and the `TYPE_CHECKING` httpx guard at `:15-16`; `rg -n "_httpx"` matched only `:47` and `:91`, so deleting the alias stranded nothing. The plan's cited line numbers matched HEAD `146f02001` byte-for-byte in this file - the piprev011-targeted regions of `search.py` had not been touched by any closed Plan, as the Assumption predicted.
- Executed in Commit 1 (6b7d13d6c): the alias import line and the blank line it left were deleted, the call site became `cast("httpx.AsyncClient", http)` (the string form `:58` and `:75` already use), and the from-import comment was rewritten inside the same parenthesized statement to name the seam - imported at call time so `tests/rag/test_rag_stages.py` can patch `rag.llm_client.get_embedding` and have it apply to this module - naming no cycle (AC-1: `rg -n "circular|noqa|_httpx"` no match; AC-2: `rg -n "cast\(\"httpx.AsyncClient\", http\)"` exactly one match).
- Gates at this commit: `uv run mypy scripts` reported "Success: no issues found in 512 source files" (the plan recorded 513, one landed module of drift shared with the piprev010 record); `uv run ruff check scripts/rag` and `uv run ruff format --check` clean; `uv run pytest tests/rag -q` passed 1088 (the recorded baseline, no test file changed); `git diff -- tests/` was empty for this commit (REQ-009 commit structure).
