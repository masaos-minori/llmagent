# Rename gen_nuitka_helpers_header to the full verb form and update the deploy scripts

## Priority
Low

## Summary
Rename `tools/gen_nuitka_helpers_header.py` to `tools/generate_nuitka_helpers_header.py`, matching the other `generate_*` tools, and update the deploy scripts that run it, keeping the ccache optimization working.

## Background
Filed from a naming review of `tools/` and its impact survey (2026-11-30). Verified against current master:
- Confirmed (`Explicit in code`): seven other tools use the full verb `generate_`; this one abbreviates it to `gen_`, which breaks the documented `<verb>_<target>.py` convention in `tools/TOOL_DESCRIPTIONS.md`.
- Confirmed (`Explicit in code`): `deploy/build_binaries.sh` runs the tool in an executable position (with the Python that can import Nuitka) and names it in two comments; `deploy/nuitka_ccache_wrapper.sh` names it in a comment; `tests/tools/test_build_binaries_script.py` imports it as a module; `tools/TOOL_DESCRIPTIONS.md` has one row. No archived record, CI workflow, pre-commit hook, or `tox.ini` entry names it.
- Confirmed (`Explicit in code`): if the generator cannot be run, `deploy/build_binaries.sh` prints a `[WARN]` line and continues (the build still succeeds but the cross-binary ccache hits are lost), so a missed reference after the rename fails silently rather than loudly.
- `deploy/deploy.sh` runs other tools from `tools/` (`manage_binaries.py`), so `tools/` is part of the deploy-time repository checkout.

## Problem
The abbreviated name is inconsistent with the other generator tools, and the only runtime caller sits in a deploy script where a stale path degrades quietly instead of failing.

## Reason for Change
Naming consistency only, with no functional defect. It is kept separate from the other renames because it touches deploy scripts and needs a different verification (a real build-script path, not only unit tests). Priority is Low.

## Implementation Intent
Rename with `git mv`, update the executable call and the comments in the deploy scripts and the test import, and update the tool description row, in one commit. Keep the tool's behavior and command-line interface unchanged. Verify the generator step of the build script actually runs after the rename, since a miss only produces a warning.

## Target Files or Areas
- tools/gen_nuitka_helpers_header.py (renamed)
- deploy/build_binaries.sh, deploy/nuitka_ccache_wrapper.sh
- tests/tools/test_build_binaries_script.py
- tools/TOOL_DESCRIPTIONS.md

## Required Changes
- Rename the tool with `git mv` and update its own docstring path.
- Update the executable call and both comments in `deploy/build_binaries.sh`, and the comment in `deploy/nuitka_ccache_wrapper.sh`.
- Update the import and any path in `tests/tools/test_build_binaries_script.py`.
- Update the `tools/TOOL_DESCRIPTIONS.md` row.

## Constraints
- Behavior and options of the tool stay identical.
- Do not change other behavior of the deploy scripts; keep their existing comment language as is except for the renamed path.
- A missed reference must not be able to hide behind the existing `[WARN]` fallback: the verification must show that the generator step succeeded.

## Acceptance Criteria
- [x] The tool is named `generate_nuitka_helpers_header.py` and `git log --follow` reaches the old name (verified 2026-11-30, commit bdb023689).
- [x] `rg gen_nuitka_helpers_header` finds no live reference.
- [x] `tests/tools/test_build_binaries_script.py` passes (22 passed), and `bash -n deploy/build_binaries.sh` and `bash -n deploy/nuitka_ccache_wrapper.sh` pass.
- [x] The generator step is exercised through the equivalent test `test_canonical_header_wiring_removes_the_ccache_masquerade`, whose stub answers only to the renamed path: the build script ran the renamed tool, passed its output on, and reported `HELPERS_CANON: on` with no warning. A direct run of the tool fails here only because Nuitka is not installed (`ModuleNotFoundError: No module named 'nuitka'`); the pre-rename tool fails identically.
- [x] `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
- Run the build-script test, the shell syntax checks, mypy over `tools`, ruff, and the gate runner.
- Run the generator step (the tool with `--out` to a scratch path) to prove the renamed path works; a full binary build is not required unless the maintainer asks for it.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` changes only in the tool name; the deploy script comments change only in the path.

## Out of Scope
- Renaming the other tools (issues/20261130-101303_toolname001_rename-four-tools.md).
- Changing the generator's behavior or the ccache design.
- Deploying to the production environment; this issue changes the repository only.

## Dependencies
- Independent of issues/20261130-101303_toolname001_rename-four-tools.md; both edit `tools/TOOL_DESCRIPTIONS.md`, so serialize the edits.
- No open issue or in-flight plan targets this tool or `deploy/build_binaries.sh` (checked on 2026-11-30).

## Unresolved Questions
- Resolved 2026-11-30: no deploy coupling. `deploy/deploy.sh` and `deploy/build_binaries.sh` run the tools from the repository checkout (`${REPO_ROOT}/tools/...`), not from a copied deployed location, so the tool and the script change together in one commit.
- Resolved 2026-11-30: the generator step is exercised without Nuitka through the stub-based wiring test (see the fourth acceptance criterion).
- `不明` (not run): a real Nuitka binary build in an environment that has Nuitka; the issue does not require it unless the maintainer asks.

## AI Implementation Instruction
Rename with `git mv`, change only the path in the deploy scripts, and search for every reference before and after. Prove that the generator step runs, since the build script treats a failure as a warning. Report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-101304
- **Related target files**: `tools/gen_nuitka_helpers_header.py` (now `tools/generate_nuitka_helpers_header.py`), `deploy/build_binaries.sh`, `deploy/nuitka_ccache_wrapper.sh`, `tests/tools/test_build_binaries_script.py`, `tools/TOOL_DESCRIPTIONS.md`
