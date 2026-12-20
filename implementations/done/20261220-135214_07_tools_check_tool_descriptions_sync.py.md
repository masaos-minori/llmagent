# Procedure: tools/check_tool_descriptions_sync.py

## Goal

Add the `WEAK_VERB_TOOLS` entry for the renamed benchmark tool so `check_tool_descriptions_sync.py`'s naming gate accepts it (Plan row 7, discovered in Step 3a as additional target file; Plan Decision D5).

## Scope
**Release unit**: benchmark-tooling
- In scope: one entry appended to `WEAK_VERB_TOOLS` in `tools/check_tool_descriptions_sync.py`.
- Out of this document: the benchmark tool itself and its tests (Plan row 1, `implementations/20261220-135214_01_tools_run_embed_workers_benchmark.py.md`), the `tools/TOOL_DESCRIPTIONS.md` Index entry and the pinned tool-count sentence update (Plan row 3, `implementations/20261220-135214_03_tools_TOOL_DESCRIPTIONS.md.md`).

## Assumptions

- `run` is the documented weak verb in `tools/TOOL_DESCRIPTIONS.md` (`manage_*` and `run_*` tools are tolerated through `WEAK_VERB_TOOLS` with a reason; precedent: `run_tests_at_ref.py`, `run_tests_isolated.py`); the benchmark tool's registration follows that precedent (Operationally observed in the current dict, which holds seven entries).
- No test pins the dict's exact entries; the existing test pins only the word count in the `TOOL_DESCRIPTIONS.md` naming-convention sentence against `len(WEAK_VERB_TOOLS)` (Verified by test, `tests/tools/test_check_tool_descriptions_sync.py` AC-8 test), so the row 3 sentence must move from seven to eight in the same release unit.

## Design decisions

- One dict entry, reason phrased like the existing run_* entries: `"run_embed_workers_benchmark.py": "runs the embedding worker-count benchmark against the configured embed endpoint; ad hoc measurement utility"`. No logic change to `find_naming_violations()`.

## Alternatives considered

- Add `benchmark` to `ALLOWED_VERBS` and name the tool `benchmark_embed_workers.py`: rejected per Plan Decision D5 — it creates a new verb category in a taxonomy documented in `tools/TOOL_DESCRIPTIONS.md` for a single ad hoc tool.
- Rename to an already-allowed verb (e.g. `generate_*`): rejected per Plan Decision D5 — it misdescribes a measurement tool whose only generated artifact is its record.

## Implementation
### Target file
`tools/check_tool_descriptions_sync.py`

### Procedure
1. Append the entry above to `WEAK_VERB_TOOLS` in its dict literal, keeping the existing grouping (manage entries first, run entries after) and insertion in the run_* alphabetical position (before `run_refactor_validation.py`).

### Method
Single dict-literal edit; no function or CLI changes.

### Details
- The key must match the tool file name exactly (`run_embed_workers_benchmark.py`, without the `tools/` prefix), per the lookup `name not in weak_tools` in `find_naming_violations()`.
- The reason string must be non-empty: an entry with a blank reason is itself reported as an error (`find_naming_violations()`).

## Compatibility considerations

- The entry, the tool file (row 1), and the `TOOL_DESCRIPTIONS.md` entry plus the seven-to-eight count-sentence update (row 3) must land in the same commit: the pre-commit hook `tool-descriptions-sync` reports an undocumented tool and a naming violation otherwise, and the AC-8 count test fails if the dict grows while the sentence still says seven.
- Existing checker tests stay green without modification (no test pins individual entries).

## Security considerations

N/A: no security-relevant behavior changes.

## Rollback considerations

- Removing the dict entry (single line) reverts the gate tolerance; no other code depends on it.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/check_tool_descriptions_sync.py` | Unit (existing tests) | `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` | Green; the AC-8 pinned-count test passes once the row 3 sentence says eight |
| Naming gate end-to-end | Gate run after the release unit lands | `uv run python tools/check_tool_descriptions_sync.py` | Exit 0: no naming or documentation finding for the new tool |

## Completion criteria

- `WEAK_VERB_TOOLS` contains the entry with a non-empty reason and `check_tool_descriptions_sync.py` exits 0 with the benchmark tool present in `tools/`.

## Out of Scope

- The benchmark tool and its tests (Plan row 1), the `TOOL_DESCRIPTIONS.md` Index entry and count-sentence update (Plan row 3), and all Phase 2-4 rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-152706 | 20261220-152706 | Entry appended before `run_refactor_validation.py` with a non-empty reason. Lands in the same commit as the row 1 tool and the row 3 documentation (see Compatibility) |
| 2 | Add or update tests per Validation plan | N/A | — | — | Existing checker tests cover the behavior; no test change is needed (no test pins individual entries) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-152706 | 20261220-152706 | ruff format/check, mypy, `tests/tools/test_check_tool_descriptions_sync.py` 9 passed; sync check exit 0 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | The `TOOL_DESCRIPTIONS.md` count sentence is row 3's document |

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
- **Requirement ID**: `REQ-002` (tool-documentation gate passes with the new file)
- **Source issue**: issues/20261219-110332_embedw001_benchmark-embedding-worker-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-162036_embedw001_benchmark-embedding-worker-count.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-135214
- **Related target files**: `tools/check_tool_descriptions_sync.py`
