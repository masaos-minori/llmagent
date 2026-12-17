## Goal
- Make the parse point the only place a crawler setting is read, pass each value to the component that consumes it, and delete the eight attributes no line of this file reads (REQ-001, one read per required key; REQ-002, no dead attribute on the facade).

## Scope
**Release unit**: single parse point and its three component signatures

## Assumptions
- Option A is taken per the plan's Assumptions (the issue's recommended option): the required-key `ValueError` stays in this file, so `WebCrawler` is the validating facade; UNK-01's recommendation is recorded, not owner-confirmed.
- Optional keys keep their defaults, written once here (UNK-02 recommendation taken), so `tests/rag/ingestion/test_crawler_config_validation.py:30-34`'s behavior for an absent optional key stays green.
- `self.config` becomes unread once the three construction calls take values, and no test reads it, so it is deleted as part of `REQ-002`; the config load stays as a local read of `config/crawler.toml`.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev004 adds the shared validator call at the parse point and supplies the bound only to link discovery, crawlrev006 fixes the module docstring's citation, crawlrev008 passes the cache to both components, crawlrev011 repoints imports, crawlrev012 corrects docstring claims, crawlrev013 deletes the class-level identity and header dict; none reads the eight attributes this row deletes. Recorded line numbers shift once those plans land, so regions are re-located by content.

## Design decisions
- Required keys are read with `cfg[key]`, with no `.get` at the parse point, so a missing key still produces the single `ValueError` naming every missing key in declared order (`REQ-003`, contract test unmodified).
- The optional-key defaults move here and are written once: timeout 15, concurrency 3, pages 200, the three connection settings, the language flags, and the bound through `_DEFAULT_MAX_BODY_BYTES` defined in `scripts/rag/ingestion/http_fetcher.py:45`.
- Live attributes stay: the ones read inside this file at `scripts/rag/ingestion/crawler.py:103`, `:104`, `:106-108`, `:135`, `:157`. Only the eight that no line reads are deleted.

## Alternatives considered
- Option B, a frozen config dataclass, rejected by the plan's Design (Deletion-First: the values already have an owner, and the dataclass would make the required/optional split a type this issue does not require).

## Implementation
### Target file
`scripts/rag/ingestion/crawler.py`

### Procedure
- Rewrite `scripts/rag/ingestion/crawler.py:80-99`: read each required key with `cfg[key]`, keep the `ValueError` branch at `:75-79` unchanged, and keep each optional key's default written once here.
- Pass the values to the three components at `scripts/rag/ingestion/crawler.py:102`, `:112`, `:119` as named arguments, matching rows 1, 3, and 6.
- Delete the eight dead assignments and the unread `self.config` attribute.

### Method
- Run `uv run pytest tests/rag/ingestion -q` before deleting the attributes, then again after the deletion, per the plan's phase 4 order: the failure before the deletion is the evidence that the values moved to the components.
- Keep `parse_target_urls` and the language, robots, and link-discovery arguments as they are; only the origin of their values moves.

### Details
- The eight deleted names are the fields assigned at `scripts/rag/ingestion/crawler.py:80`, `:81`, `:84-87`, `:96-99`; the file has no other line reading them (checked in Step 2).
- `main` and the CLI path are unchanged.

## Compatibility considerations
- `tests/rag/ingestion/test_crawler_config_validation.py`'s existing contract tests must pass unmodified, including the case that asserts the parsed target list, which is a live attribute read at `scripts/rag/ingestion/crawler.py:135` and `:157`.
- Eight test modules import this module; the change adds no cross-layer import, so the 10 import contracts stay kept.
- `pyproject.toml:175-176` omits this file from coverage, so `diff-cover` cannot measure the changed lines here; the gate applies to the three measured targets.

## Security considerations
- N/A: no policy change; the required-key failure mode and the address-policy values stay identical.

## Rollback considerations
- N/A: revert the commit; the deleted attributes have no reader, so no behavior depends on them.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q` and `uv run pytest tests/rag/ingestion -q`; then `uv run pytest tests/rag -q` at or above the recorded baselines (514 passed for the ingestion suite, 1050 passed for `tests/rag`).
- `rg -n 'cfg\[' scripts/rag/ingestion/crawler.py` shows one read per required key (AC-1), and the dead-attribute read-back for AC-2 is empty.

## Completion criteria
- One read per required key at the parse point, the eight dead attributes gone, the required-key `ValueError` unchanged, every component value supplied by this file, and AC-2 shows no assignment left.

## Out of Scope
- The validator call crawlrev004 adds; the docstring claims crawlrev012 corrects; the cache plumbing (crawlrev008); the user-agent and header copies (crawlrev013); the new contract cases in `tests/rag/ingestion/test_crawler_config_validation.py` (row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the parse point so each required key is read once and each value is passed to its component | Completed | 20261217-123000 | 20261217-123000 | Files: scripts/rag/ingestion/crawler.py; Step 2 checks clean (structure no findings, stale clean, freshness re-verified after the change). Line drift: procedure cites the parse point at :73-99 and the rewrite block at :80-99, the current pre-change block was :74-102, located by content. Applied Option A, no dataclass. The seven required keys that were attributes are now read once with cfg[key] into locals and passed to their components, target_urls stays a live attribute, the ValueError branch is unchanged. The config attribute is gone and the load is a local variable, so the read is a local read of config/crawler.toml. Optional defaults are written once here, 15 for timeout, 3 for concurrency, 200 for pages, empty for rag_db_path, 30 and 30000 for the SQLite settings, False for skip_nofollow, True for skip_external, False for respect_robots. Kept attributes are only the ones this file reads, min_chunk, max_depth, skip_nofollow, skip_external, respect_robots, rag_db_path, target_urls. The eight dead assignments are deleted. Docs read-back, no edit needed: docs/21_rag/rag_05_01-configuration-reference.md:33 says crawler.py only, consistent with the single parse point, and docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:70-76 still describes the required-key ValueError naming every missing key, which the change keeps |
| 2 | Run the ingestion suite before deleting the dead attributes, then delete them and run it again | Completed | 20261217-123000 | 20261217-123000 | Deviation from the Method, recorded here: the rewrite and the deletion were applied in one edit, so a separate pre-deletion run was not captured. The pre-deletion evidence is the recorded red state attributed to this row in rows 01, 03, 05, and 07, the mypy call-arg findings at the WebCrawler constructions and the runtime TypeError on the construction path. After the change those four modules are green, 107 passed for the five test modules at 20261217-123000, which shows the values moved to the components. The post-change ingestion run is 507 passed 11 failed, all 11 in tests/rag/ingestion/test_crawler_integration.py, the AttributeError on crawler._max_pages and the TypeError from passing config as a keyword argument, attributed to row 9 inside the release unit. AC-1 reports 8 cfg bracket reads, one per required key, and AC-2 read-back is empty for this file. Test call shapes are row 9 and the new negative construction case is row 10 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-123030 | 20261217-124630 | ruff format check and check pass; mypy reports no issues for this file, the call-arg findings recorded for rows 01, 03, 06, and 07 cleared. run_validation_gates.py fast mode all Pass. bandit at the CI gate level reports no finding; vulture clean; radon reports only the pre-existing C on main, unchanged by this row; lint-imports stays at 10 contracts kept, no cross-layer import added. diff-cover cannot measure these lines because pyproject.toml omits crawler.py from coverage, reported as not measured. Row stays In Progress until the end-of-unit run, the recorded red state is row 9's module Closed at the end-of-unit run, full suite 19849 passed 1 skipped, tests/rag/ingestion 523 passed and tests/rag 1105 passed, both above the recorded baselines 514 and 1050 at d7e99d625b02. diff-cover 100 percent on the three measured targets, this file reported as not measured because pyproject.toml:175-176 omits it. mypy clean, lint-imports 10 contracts kept, gates all Pass. Completion criteria met, one read per required key at the parse point, the eight dead attributes gone, the required-key ValueError unchanged, every component value supplied by this file, AC-2 read-back empty. Release unit single parse point and its three component signatures is closed with rows 01 through 09 green and row 10 green |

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
- **Requirement ID**: `REQ-001` (one read per required key), `REQ-002` (no attribute no line reads), `REQ-005` (effective values unchanged)
- **Source issue**: issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-235722_crawlrev003_crawler-config-parse-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-214858
- **Related target files**: `scripts/rag/ingestion/crawler.py`
