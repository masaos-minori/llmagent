## Goal
- Give the depth minimum its single home: `_INT_MINIMUMS` gains the key and the comment above the dict names it (REQ-005).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- No test asserts rejection of a negative depth anywhere today, so this is new coverage, not a repair (plan Tests).
- Cross-plan overlaps on this file are compatible (plan Assumptions): the two Frozen RRF and SQLite plans register different keys in the same dict; the collected-count baselines quoted in the plan are per-cycle measurements and shift when those plans land.
- The loop at `scripts/shared/config_validator.py:148-167` checks only the keys present in the dict, so adding a key cannot change a result for a config without that key.

## Design decisions
- One entry, no second sign check anywhere; the crawl path executes the rule through the validator call row 3 adds.
- The comment at `scripts/shared/config_validator.py:30-32`, which lists which keys must be at least 1 and which may be 0, gains the key rather than a new comment block.

## Alternatives considered
- N/A: no alternative; the plan's Design names this module the owner of numeric minimums.

## Implementation
### Target file
`scripts/shared/config_validator.py`

### Procedure
- Add the depth key with value 0 to `_INT_MINIMUMS` at `scripts/shared/config_validator.py:33-42`.
- Name it in the comment at `scripts/shared/config_validator.py:30-32` as a key that may be 0.

### Method
- One dict entry plus one comment line; no logic change.

### Details
- The dict currently holds eight keys, and `config/crawler.toml:7-11` already records that numeric equality for the crawler is checked by this module, which is the precedent the plan cites.

## Compatibility considerations
- No test pins the number of keys in the dict, so adding one key moves no pinned count; the mirror test row 5 gains the key and the parametrized families collect five new cases.
- The file is 10923 B, below the 32768 B gate, and sits at 100 percent measured coverage over the filtered suite.

## Security considerations
- N/A.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared/test_config_validator.py -q` after row 5 lands: 86 collected cases against the recorded baseline 81 passed (AC-4).
- `uv run python tools/check_contract_drift.py` and `tools/check_generated_blocks.py` see no change, because `rg -n "_INT_MINIMUMS" docs/ tools/` finds no generated citation of the dict.

## Completion criteria
- `"max_depth": 0` is the only place in `scripts/` that states this bound's minimum, the comment names it, and the parametrized families cover it through the mirrored dict.

## Out of Scope
- The crawl-path call that executes the rule (row 3); the mirrored dict (row 5); the negative-value case (row 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the dict entry and name it in the comment | Pending | — | — | |
| 2 | Add or update tests per Validation plan (row 5 mirror) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-005` (the rule stated exactly once in `_INT_MINIMUMS`)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `scripts/shared/config_validator.py`
