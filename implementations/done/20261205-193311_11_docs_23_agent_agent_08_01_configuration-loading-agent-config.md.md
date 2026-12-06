## Goal

Make the configuration reference list only the keys `config/agent.toml` defines, and state the live keys as live.

## Scope
**Release unit**: documentation symbol references

Plan step 6 (Phase 6) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 11): Modify — remove the `_link_duplicates()` reference, remove the rows for configuration keys that no
longer exist, and correct the rows that describe live keys as retired.

## Assumptions

- `memory_max_inject_semantic` (`config/agent.toml:128`) and `memory_min_importance` (`:130`) are live keys, so
  their rows are stale claims about live keys, not retired-key rows (Plan finding).
- `memory_jsonl_dir`, `memory_retention_days`, `memory_max_pinned` are defined in no configuration file at HEAD, so
  their table rows have no producer and are removed.
- `memory_min_importance` is `0.5` at HEAD, while the table shows `0.3`, so the default value is also stale.
- `_link_duplicates()` is not defined under `scripts/`, so the symbol reference is removed rather than re-marked.

## Design decisions

- Retired configuration keys that the fence test still asserts as absent must not reappear as current keys; the
  document may name them only as historical record with a marker.

## Alternatives considered

- Keeping the retired-key rows with an "absent" note: rejected, because `check_docs_consistency.py` compares the
  key list against `config/agent.toml` and reports the mismatch, and the row's purpose is the key inventory.

## Implementation
### Target file
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Procedure

Delete the rows for `memory_jsonl_dir` (`:200`), `memory_retention_days` (`:210`) and `memory_max_pinned` (`:211`);
rewrite the rows for `memory_max_inject_semantic` (`:201`) and `memory_min_importance` (`:203`) as live keys with
their HEAD values; remove the `_link_duplicates()` reference at `:204`; and correct `:60`, which lists retired keys
among the current Memory keys.

### Method

Take the key list from `config/agent.toml` at HEAD, keep only the keys it defines, and move any retired-name mention
into a sentence carrying a marker from `tools/_docs_consistency_lib.py`.

### Details

Lines to correct: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:60`, `:200`, `:201`, `:203`,
`:204`, `:211`, `:212`. `docs/23_agent/agent_08_03_configuration-tools-memory.md:70` already carries a `retired`
marker and is a reference row.

Step 3a findings recorded before execution:
- The Assumptions line numbers for the last two rows are off by one at HEAD: `memory_retention_days` is `:211` and
  `memory_max_pinned` is `:212`; `:60` and the other rows are confirmed.
- The claim that the default value is stale does not hold for the Code default column: `0.3` is the code default at
  HEAD (`scripts/agent/config_dataclasses.py:231`), and the `0.5` in `config/agent.toml:130` is the configured value,
  which this table has no column for. The row keeps `0.3` and names `0.5` as the agent.toml value.
- The reading component for `memory_max_content_chars` (`memory store`) has no consumer at HEAD, only
  `config_section_builders.py` and `config_dataclasses.py`, so it is a stale claim outside this row's change scope and
  is reported here, not changed.
- `memory_min_importance` and `memory_max_inject_semantic` are live keys with no applying consumer
  (`config_section_builders.py`, `config_validators.py`, `cmd_config_display.py` only), so their rows state the reader
  and the absence of a consumer instead of the retired claim.
- `:60` lists only keys `config/agent.toml` defines after the change; the retired names are removed rather than kept
  with a marker, because `tests/agent/test_removed_config_keys_rejected.py` asserts the keys are rejected by config
  loading and the table's purpose is the key inventory.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain agent` and `tools/check_compat_shims.py --check-doc-symbols`;
cited by 11 files in `docs/`. The compat-shims tests evaluate the whole `docs/` set, so they change state only when
rows 2, 6, 7, 10, 11, 12, 14-18 are all done.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent`: 0 errors and 0 warnings.
- `uv run python tools/check_compat_shims.py --check-doc-symbols`: 0 issues for this file (AC-006).
- `uv run pytest tests/tools/test_check_compat_shims.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

The key table contains only keys `config/agent.toml` defines, no live key is described as retired, no undefined
symbol is named, and the agent domain and compat-shims checks report no findings (AC-002, AC-003, AC-006).

## Out of Scope

`docs/23_agent/agent_08_03_configuration-tools-memory.md` (reference row); `config/agent.toml`, which is not changed
by this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the three retired-key rows and rewrite `:201`, `:203`, `:204`, `:60` per Procedure/Method/Details | Completed | 20261205-234226 | 20261205-234226 | Plan step 6, frozen row 11; release unit "documentation symbol references" removed the rows for memory_jsonl_dir, memory_retention_days and memory_max_pinned; rewrote memory_max_inject_semantic and memory_min_importance as live keys with their reading components and the absence of a consumer; the _link_duplicates reference is replaced by _canonical_dedup_threshold in agent/memory/ingestion.py; :60 now lists only keys config/agent.toml defines |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain agent`, `check_compat_shims.py --check-doc-symbols`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Completed | 20261205-234226 | 20261205-234226 | `rules/tool-gates.md` docs and compat rows documentation-only case. check_compat_shims --check-doc-symbols reports no issue for this file and 1 warning from row 12. check_docs_consistency --domain agent reports 14 findings, none from this file, so the 0-findings state is confirmed at the end-of-unit run. Structure passes and gates pass. tests/tools/test_check_compat_shims.py still fails 2 tests for row 12 |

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
- **Requirement ID**: `REQ-002` (current-state claims match `scripts/` and `config/agent.toml` at HEAD); `AC-002`, `AC-003`, `AC-006`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
