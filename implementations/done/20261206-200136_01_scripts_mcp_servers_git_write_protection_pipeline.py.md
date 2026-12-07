# Implementation Procedure: `scripts/mcp_servers/git/write_protection_pipeline.py`

## Goal

Make the class docstring state the executed stage order (Stage 3 runs inside `run()`, after the Stage 4 snapshot) instead of claiming Stages 1-3 all run before pipeline construction.

## Scope
**Release unit**: N/A: not part of a release unit

Docstring-only change, Path A, single file. No runtime behavior change, no test change.

## Assumptions

- ADR-012 amendment (2026-12-06, line 204) is the authority for the executed order: Stage 1, Stage 2, then the Stage 4 snapshot, then Stage 3 inside `run()`.
- The stage numbers are labels, not execution sequence, so the corrected wording must not present Stage 3 as executing before Stage 4.
- No consumer reads the docstring programmatically (grep finds no reference to it), so no downstream text change is needed.

## Design decisions

- Rewrite the docstring's stage-order paragraph to name the two facts the issue states are in conflict: Stages 1 and 2 run before construction, Stage 3 runs as the first step inside `run()` because authorization evaluates the snapshot.
- Keep the existing sentence that stages 8-9 are handled after pipeline completion, since it is accurate.
- Do not renumber stages and do not reorder code.

## Alternatives considered

- Restate the ADR's full order `Stage 1 → 2 → 4 → 3 → 5 → 5b → 6 → 7` in the docstring. Rejected: the plan requires the docstring to agree with the invariant, not duplicate it, and the full chain would make the docstring longer than the current text.
- Add a `check_docstrings_baseline.txt` entry for this file. Rejected: `tools/check_docstrings.py` reports no new violations for the file today, and the corrected text is not longer than the current docstring.

## Implementation
### Target file
`scripts/mcp_servers/git/write_protection_pipeline.py`

### Procedure

1. Replace the second paragraph of the `WriteProtectionPipeline` class docstring (lines 148-151) so that Stages 1 and 2 are the stages handled before pipeline construction and Stage 3 is stated as executing inside `run()` after the Stage 4 snapshot.
2. Keep the serialization sentence (stages 8-9 handled after pipeline completion, concurrent writes serialized around the pipeline body).

### Method

Text replacement inside the class docstring:

- Current lines 144-146 (first paragraph) are consistent with ADR-012 INV-09 and are not changed.
- Current lines 148-151 (second paragraph): "Stages 1-3 (repo path validation, write guard, authorization) are handled before pipeline construction" is the false claim.
- Replacement wording, per the plan's REQ-001, names Stage 3 as the first step inside `run()` because authorization evaluates the snapshot captured by Stage 4.

### Details

- Current file size: 12,806 B, under the 32,768 B module-size limit; no `tools/check_module_size_baseline.txt` entry for this file.
- Module docstring (lines 2-9) makes no stage-order claim; `run()` line 172 is the Stage 3 site that the corrected paragraph must agree with.
- No test asserts the docstring content. The three assertions that lock the executed order are `recorded_stages.index("Stage 3") < recorded_stages.index("Stage 5")` at `tests/mcp_servers/git/test_git_security_compliance.py` lines 990, 1036, 1082; they must keep passing unchanged.

## Compatibility considerations

- No API, output, or contract change: the module is imported by the git server and by the test module only.
- No documentation edit is in scope. `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` Decision Detail #9 (line 63) and INV-09 (line 139), and `docs/22_mcp/mcp_04_05_git.md:98-100` already state the executed order.

## Security considerations

N/A: documentation text only. The guard behavior of Stages 1-3 is unchanged.

## Rollback considerations

Single-file text revert: `git checkout -- scripts/mcp_servers/git/write_protection_pipeline.py`. No baseline files are touched, so rollback is one path.

## Validation plan

- `uv run ruff format --check scripts/mcp_servers/git/write_protection_pipeline.py`
- `uv run ruff check scripts/mcp_servers/git/write_protection_pipeline.py`
- `uv run mypy scripts/mcp_servers/git/write_protection_pipeline.py`
- `uv run bandit -q -x tests scripts/mcp_servers/git/write_protection_pipeline.py`
- `uv run vulture --min-confidence 80 scripts/ tests/`
- `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -k TestCompletePipelineCoverage -q`
- `uv run pytest tests/mcp_servers/git -q`
- `uv run python tools/check_docstrings.py`
- `uv run python tools/check_module_size.py`
- `uv run python tools/check_docs_consistency.py --domain mcp --skip commandcontract commandcoverage commanddrift configkey conflisting crawlerconfig dbcount dbtable debugoutput diagnostics filerefs links portdrift portrange removedfiles schemadrift tooldrift`

The consistency checker's `filerefs` and `funcrefs` checks must still pass after the docstring rewrite.

## Completion criteria

- The class docstring names Stages 1 and 2 as pre-construction stages and Stage 3 as running inside `run()` after the Stage 4 snapshot.
- No test changes are needed.
- The validation sequence above passes with no new baseline entries.

## Out of Scope

- Reordering pipeline stages or moving the Stage 3 call.
- Changing the module docstring, which makes no stage-order claim.
- Renumbering stages in code or comments.
- Other files in `scripts/mcp_servers/git/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-095944 | 20261207-100007 | Files: scripts/mcp_servers/git/write_protection_pipeline.py; stale check clean; freshness re-verified docs/22_mcp/mcp_04_05_git.md:98-100 agrees |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change: the plan's REQ-003 is a docstring-only change |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-100007 | 20261207-101229 | gates pass (ruff/mypy/lint-imports/bandit/docstrings/module-size/docs-consistency mcp); ast-grep Not available (not installed); vulture: pre-existing findings, none in target file; targeted tests pass (testmon 5014 passed; -k TestCompletePipelineCoverage 3 passed; tests/mcp_servers/git 487 passed); full suite: 1 failed = pre-existing baselined failure tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry (Plan Validation plan, not caused by this change), 17659 passed; diff-cover N/A: no coverage-measurable changed lines (docstring only) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | No docs change (Plan Documentation Impact); the executed order is already stated in ADR-012 line 63 and `docs/22_mcp/mcp_04_05_git.md:98-100` |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261206-115659_adrfu001_pipeline-docstring-stage-order.md (archived at `issues/done/` after the plan cycle)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-190149_adrfu001_pipeline-docstring-stage-order.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-200136
- **Related target files**: scripts/mcp_servers/git/write_protection_pipeline.py
