# crawlrev006: Delete the dead max-body-bytes default and its rollback claim

## Goal
- Remove the unreferenced `_DEFAULT_MAX_BODY_BYTES` constant and its false "rollback path" comment from `http_fetcher.py`, completing the required-key split that crawlrev003 landed.

## Priority
Low

## Scope
- **In-Scope**: deletion of the constant and its two-line comment in `scripts/rag/ingestion/http_fetcher.py` (Issue instruction: single-constant deletion, one comment adjustment at most — no surviving comment is needed, see Design).
- **Out-of-Scope**: how the bound is enforced (open crawlrev004 Plan owns that); the required-key contract itself (unchanged); docs wording (Step 3 confirmation found it accurate — see Background and Assumptions).
- **Dependencies**: crawlrev003-config (landed) — the required-vs-optional split that made the constant dead.
  - **Depends on**: none — no open Plan or Issue changes a file or contract this Plan's target row depends on; the `fetch_html`-region Plans (crawlrev001/002/004) edit inside the class, this Plan deletes a module-level constant above it.

## Background
Verified at current source (`ce4c9bee2`):
- `scripts/rag/ingestion/http_fetcher.py:42-44` defines `_DEFAULT_MAX_BODY_BYTES = 2097152` under the comment "the default keeps the rollback path (an old config file) running"; `rg "_DEFAULT_MAX_BODY_BYTES"` over `scripts/`, `tests/`, `tools/`, `docs/` matches only the definition line — no consumer exists (checked in Step 2).
- `scripts/rag/ingestion/crawler.py` lists `max_body_bytes` in `_REQUIRED_KEYS` (`:42-51`) and reads `int(cfg["max_body_bytes"])` (`:89`), so a config without the key raises at the parse point before `HttpFetcher` is constructed — the comment's rollback claim is false (checked in Step 2).
- `tests/rag/ingestion/test_crawler_config_validation.py` pins the required-key behavior with `max_body_bytes` present in every fixture (`:32`, `:86`, `:104`); no test imports the constant (checked in Step 3).
- Doc confirmation (Issue's Documentation Impact): `docs/21_rag/rag_05_01-configuration-reference.md:33` states both address-policy keys are "required keys at construction", and the bullet's "default `2097152`" names the shipped operational value in `config/crawler.toml:67`, matching the same-document convention for the other required key (`allowed_private_hosts`, "Default empty", `:34`) — no fallback-mechanism claim survives, so no doc edit is needed (checked in Step 3).

## Problem
A dead constant plus an actively false comment: the next config change could assume old configs still load through the default.

## Reason for Change
Crawlrev003's required-vs-optional split made the default unreachable; the leftover constant and comment are its residue, and stale claim text is a tracked failure mode in this repository.

## Implementation Intent
Delete the constant and its comment (Issue instruction). No replacement comment is written: no rollback story is intended, and the parse-time refusal is already documented in `rag_05_01`'s required-keys wording and `rag_05_04-error-handling-reference.md`.

## Requirements
- `REQ-001`: `scripts/rag/ingestion/http_fetcher.py` no longer contains `_DEFAULT_MAX_BODY_BYTES` or the "rollback path" comment; no production code or comment claims a fallback default for `max_body_bytes`.
- `REQ-002`: `max_body_bytes` stays a required config key with unchanged behavior: the constant is already unreferenced, so deletion changes no runtime path.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Delete the dead constant and its false rollback comment | REQ-001, REQ-002 | constant at `:44` with comment at `:42-43`; sole `rg` hit is the definition (checked in Step 2) | `tests/rag/ingestion/test_crawler_config_validation.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/crawler.py` | `_REQUIRED_KEYS` (`:42-51`) and `int(cfg["max_body_bytes"])` (`:89`) — the unchanged contract that made the constant dead | REQ-002 |
| `tests/rag/ingestion/test_crawler_config_validation.py` | existing config-validation pins that stay green unmodified | REQ-002 |
| `docs/21_rag/rag_05_01-configuration-reference.md` | confirmation the Issue asks for: required-key wording at `:33`, shipped-value wording convention at `:34-35` — accurate unmodified | REQ-001 |
| `plans/20261222-190401_crawlrev004_post-download-body-cap.md` | owns how the bound is enforced (Issue's Out-of-Scope); shares the module but edits inside the class | REQ-002 |

## Acceptance Criteria
- `AC-1`: `rg "_DEFAULT_MAX_BODY_BYTES"` returns nothing and no false rollback comment remains in `http_fetcher.py` (REQ-001).
- `AC-2`: The existing config-validation pins in `tests/rag/ingestion/test_crawler_config_validation.py` stay green (REQ-002).

## Tests
- The Issue pins the test posture: none beyond lint and the existing config-validation tests. Run `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q` once as the no-new-tests regression sanity (constant deletion cannot alter it: the constant has no consumers); no new test cases are added.

## Documentation Impact
None expected and confirmed in Step 3: `rag_05_01` documents `max_body_bytes` as a required key (`:33`) and its "default `2097152`" names the shipped value under the same convention as the other required key's "Default empty" (`:34`), so no doc row is targeted; the docs-consistency gate covers any residual claim drift.

## Assumptions
- The Step 8b overlap reports of the crawlrev001/002/004 Plans flag `scripts/rag/ingestion/http_fetcher.py` as shared; judged compatible: this Plan deletes the module-level constant at `:42-44`, above the class those Plans edit inside (`fetch_html`, `_request_with_retry`); no ordering need, but whichever lands first, the others' symbol anchors are unaffected.
- The docs' "default `2097152`" wording is judged an accurate shipped-value statement rather than a fallback claim, per the same-page required-keys sentence (`rag_05_01:33`) and the `allowed_private_hosts` precedent; the Issue's confirmation requirement is therefore satisfied without a doc edit. An owner who reads the wording as stale can fold a reword into the crawlrev004 Plan's bullet rewrite without conflict.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Low: deletion of an unreferenced module constant; no runtime path touches it | 6 | High (100% single author) | not applicable (rsynced) |

## Design
Path A classification (1 target file, no behavior change, no interface or schema change). Direct-verification inspection:
- Route: pure deletion (Issue's first alternative in Required Changes). The Issue's second alternative — restate the comment to the true contract — is rejected: the Issue's own AI Implementation Instruction caps this at "one comment adjustment at most" and no rollback story is intended; the parse-time refusal is already documented (`rag_05_01:33`/`:40`, `rag_05_04-error-handling-reference.md`), so a surviving comment would restate existing docs without a consumer.
- Predictable fallout check (Step 3): sole `rg` hit is the definition (Step 2 evidence); no test, tool, or doc imports or cites it; `registry/manifests/invariant_coverage.yaml` has no `max_body_bytes` rows — not affected; the module shrinks (size gate unaffected); deleting an unreferenced constant also removes a dead-code finding surface.
- Validation quality baseline (recorded at `ce4c9bee2` with the crawlrev001 cycle): full parallel suite with the section 7 marker filter and `--cov=scripts` — 20326 passed, 1 skipped; coverage TOTAL 97%; `diff-cover coverage.xml --compare-branch=master` reports no changed lines on the clean tree. The deletion produces no new executable lines; the `--fail-under=90` gate applies to the remaining diff hunks (a pure deletion adds no uncovered changed lines).

## Implementation steps
1. **Phase 1: Core Logic**
   - [ ] Delete `_DEFAULT_MAX_BODY_BYTES` and its two-line comment from `scripts/rag/ingestion/http_fetcher.py` (REQ-001, REQ-002; `scripts/rag/ingestion/http_fetcher.py`)
2. **Phase 2: Verification**
   - [ ] Run `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q`, `rg "_DEFAULT_MAX_BODY_BYTES"` (AC-1), then `uv run python tools/run_validation_gates.py` and the `rules/toolchain.md` section 7 diff-cover sequence; deploy check: no `deploy.sh` change needed (the changed `scripts/` file is rsynced) (REQ-001, REQ-002; `scripts/rag/ingestion/http_fetcher.py`)

### Release units
N/A: no release unit — a single validated deletion.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Static check plus existing config-validation pins | `rg -n "_DEFAULT_MAX_BODY_BYTES" scripts/ tests/ docs/` (no hits), `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q` | Constant and comment gone (AC-1); config-validation pins green (AC-2) |
| All changed files | Static gates and diff coverage | `uv run python tools/run_validation_gates.py`, then `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ruff/mypy clean; docs consistency clean for the RAG domain; diff-cover unaffected by a pure deletion (baseline 97% TOTAL recorded in Design) |

## Risks
- **Risk**: deleting the constant could break a consumer not visible to `rg` (e.g. dynamic getattr) → **Mitigation**: no string reference to the name exists in `scripts/`, `tests/`, `tools/`, or `docs/` (Step 2 evidence, all `rg` variants); mypy reports the name as unresolved after deletion if any annotation referenced it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: constant + comment deletion | Completed | — | 20261223-072437 |  |
| 2 | Phase 2: verification | Completed | — | 20261223-072437 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-200824_01_scripts_rag_ingestion_http_fetcher.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-045600_crawlrev006_dead-default-body-bound.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-191443
- **Evidence revision**: ce4c9bee2aba9ebf9eef5b2d75835f809f6ff2b7
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes + Summary; constant and comment verified at `scripts/rag/ingestion/http_fetcher.py:42-44` and sole `rg` hit confirmed over `scripts/`, `tests/`, `tools/`, `docs/` (checked in Step 2) | `scripts/rag/ingestion/http_fetcher.py` | 1, 2 | AC-1 | `tests/rag/ingestion/test_crawler_config_validation.py` | Confirmed by repository evidence |
| REQ-002 | Constraints; required-key contract verified at `scripts/rag/ingestion/crawler.py:42-51` `:89` and pinned at `tests/rag/ingestion/test_crawler_config_validation.py:32` `:86` `:104` (checked in Step 2/3) | `scripts/rag/ingestion/http_fetcher.py` | 1, 2 | AC-2 | `tests/rag/ingestion/test_crawler_config_validation.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-200824 -->
