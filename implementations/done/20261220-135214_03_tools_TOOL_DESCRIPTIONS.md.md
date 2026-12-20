# Procedure: tools/TOOL_DESCRIPTIONS.md

## Goal

Register the new benchmark tool in `tools/TOOL_DESCRIPTIONS.md` (Index entry and description) and keep the pinned weak-verb count sentence in sync, so `tools/check_tool_descriptions_sync.py` passes with the new file (Plan REQ-002, row 3).

## Scope
**Release unit**: benchmark-tooling
- In scope: one Index table row for the new tool and the seven-to-eight update of the naming-convention sentence in `tools/TOOL_DESCRIPTIONS.md`.
- Out of this document: the tool file and its tests (Plan row 1, `implementations/20261220-135214_01_tools_run_embed_workers_benchmark.py.md`) and the `WEAK_VERB_TOOLS` entry (Plan row 7, `implementations/20261220-135214_07_tools_check_tool_descriptions_sync.py.md`).

## Assumptions

- The Index entry (File / Category / Purpose row) is the "description" REQ-002 asks for; the file has no per-tool prose section requirement for a new tool of an existing category (`Validation runner`, where the `run_tests_*` siblings are registered).
- The sentence "the seven tools that start with `manage` or `run` are listed in `WEAK_VERB_TOOLS`" is pinned by a test comparing its word-number with `len(WEAK_VERB_TOOLS)` (`tests/tools/test_check_tool_descriptions_sync.py`, AC-8 test): adding the row 7 entry makes it stale unless this sentence says "eight" (Verified by test).

## Design decisions

- Index row placed in the `Validation runner` group at its alphabetical position (before `run_refactor_validation.py`), matching the group-then-alphabetical order the group currently shows; Category `Validation runner` matches the sibling ad hoc runners (`run_tests_at_ref.py`, `run_tests_isolated.py`).
- The Purpose text states the scratch-only guard and the probe-first abort, because those are the tool's safety contracts a future caller must see without opening the file.

## Alternatives considered

- Adding a new `## ` prose section for the tool: rejected — the file registers tools through Index rows plus domain prose sections only for grouped families; a single new runner needs only the Index row (REQ-002 wording: "Index entry and description").

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Insert the new Index row into the `Validation runner` group before the `run_refactor_validation.py` row: File `run_embed_workers_benchmark.py` (new), Category `Validation runner`, Purpose describing: scratch-only embedding worker-count benchmark; probes the configured embed endpoint first and aborts non-zero with a named reason; measures a seeded chunk corpus at worker counts 1/4/8 through `ChunkFactory`; writes a per-count JSON record under /tmp/opencode/; rejects scratch paths under /opt/llm.
2. In the Naming convention line, change "the seven tools that start with `manage` or `run`" to "the eight tools".

### Method
Two text edits in one file; no tool logic changes.

### Details
- The Index File cell must use the exact backticked name `run_embed_workers_benchmark.py` — `check_tool_descriptions_sync.py` cross-checks backticked `*.py` names in this file against live `tools/*.py` files.
- The count sentence edit and the row 7 dict entry are one logical change: `tests/tools/test_check_tool_descriptions_sync.py` fails if either lands alone.

## Compatibility considerations

- Same-commit landing with Plan rows 1 and 7 (hook `tool-descriptions-sync` reports an undocumented tool; the AC-8 count test pins the sentence): covered by the benchmark-tooling release unit.
- No other count or inventory sentence in this file references the tool set sizes; `check_docs_*` gates do not cover `tools/TOOL_DESCRIPTIONS.md` (it is not a `docs/` file), the inventory gate is `check_tool_descriptions_sync.py` itself.

## Security considerations

N/A: documentation-only edit.

## Rollback considerations

- Remove the Index row and restore "seven": reverts cleanly with the row 1 and row 7 changes.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Tool inventory gate | `uv run python tools/check_tool_descriptions_sync.py` | Exit 0 once rows 1 and 7 have landed: no undocumented-tool, stale, or naming finding |
| Pinned count sentence | Unit | `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` | Green: word-number equals `len(WEAK_VERB_TOOLS)` after the row 7 entry |

## Completion criteria

- The Index names the tool with Category `Validation runner` and a Purpose covering probe-first abort and the scratch guard; the naming-convention sentence says eight; both gate commands pass.

## Out of Scope

- The tool file and its tests (row 1), the `WEAK_VERB_TOOLS` entry (row 7), and everything in Plan Phases 2-4.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-152706 | 20261220-152706 | Index row inserted before the `run_refactor_validation.py` row; "seven" changed to "eight". Lands in the same commit as rows 1 and 7 (see Compatibility) |
| 2 | Add or update tests per Validation plan | N/A | — | — | The pinned-count test already exists; no test change needed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-152706 | 20261220-152706 | `check_tool_descriptions_sync.py`: No issues found (exit 0); `tests/tools/test_check_tool_descriptions_sync.py` 9 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is the documentation |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261219-110332_embedw001_benchmark-embedding-worker-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-162036_embedw001_benchmark-embedding-worker-count.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-135214
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
