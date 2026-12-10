# Stop the stale-reference detector from resolving cited files inside the local mutants/ tree

## Priority
Medium

## Summary
`tools/detect_stale_references.py` falls back to a repository-wide basename search when a cited file path does not resolve directly, and its noise-directory list does not include the gitignored `mutants/` mutation-testing tree. A citation of a file that does not exist in the repository can therefore resolve to a stale copy under `mutants/` and be judged against that copy, so the verdict on a developer machine differs from the verdict in a fresh checkout. Exclude the mutation tree from that fallback and pin it with a fixture.

## Background
- Observed this cycle: a post-sync validation gate failed on `implementations/20261210-082637_3_docs_23_agent_agent_11_03_memory-module-reference.md.md` with `line_out_of_bounds: Lines 87-95 exceed pin_ops.py length (42)`. No `pin_ops.py` exists under `scripts/`; the only match is `mutants/scripts/agent/memory/pin_ops.py` (42 lines), which the detector treated as the cited file (Operationally observed).
- Cause: `_load_scoped_source` resolves a cited name directly, then, when that fails, accepts a single `rglob(basename)` hit that is not under a directory in `_NOISE_DIR_NAMES`. That set is `{.venv, .tox, .git, __pycache__, node_modules}` (`tools/detect_stale_references.py:199`, `:268-281`). The docstring says the fallback skips "vendored/build trees", but `mutants/` is not listed (Explicit in code).
- Reproduced in a scratch tree with one file `mutants/x/ghost.py` of two lines: `_load_scoped_source(<tree with mutants/>, "ghost.py", {})` returns the file content, and the same call on a tree without `mutants/` returns `None` (Operationally observed).
- `mutants/` is a gitignored local working copy created by mutation testing (`.gitignore:233-234`, `mutmut` in `pyproject.toml`), 22 MB on this machine and absent from a fresh checkout and from CI (Operationally observed). The behavior is therefore not reproducible outside the machine that ran mutation testing.
- Effect in both directions: a citation of a missing file gets a misleading line-bound mismatch instead of a not-found result, and a line range that fits the stale copy passes locally while the same procedure is judged without that file elsewhere (Derived from confirmed evidence).
- `tests/tools/test_detect_stale_references.py` already pins the noise-directory exclusion for `.venv` (`test_noise_directory_matches_excluded`, `test_presence_search_skips_noise_directories`); no case covers `mutants/` (Explicit in tests).
- `tools/check_module_size_tools_baseline.txt` records `detect_stale_references.py` at exactly 40884 bytes, the current size; the baseline only shrinks, so any net growth of the tool fails the tools size gate (Operationally observed).

## Problem
The same procedure document can pass or fail the stale-reference gate depending on whether the developer once ran mutation testing, and the failure message points at a file that is not part of the repository.

## Reason for Change
A validation gate must give the same result for the same tracked content. The divergence already blocked a push this cycle and was only resolved by rewording a document that was correct. Severity is moderate: no repository file is wrong, the gate is unreliable on machines that hold a `mutants/` tree.

## Implementation Intent
Treat the mutation-testing tree like the other build and vendored trees in the fallback search, without changing how directly resolvable paths or unambiguous fallbacks work. Keep the change at the responsibility of one list of excluded directory names and pin it with a fixture. The tool must stay at or below its recorded size.

## Target Files or Areas
- `tools/detect_stale_references.py`
- `tests/tools/test_detect_stale_references.py`

## Required Changes
- Add `mutants` to the excluded directory names used by the basename fallback, and check whether the other repository-wide scans in the same tool (`rglob` at the file-name, presence, and symbol searches) use the same list; if any of them does not, align it.
- Add a fixture with one stale copy under `mutants/` and no real file: the cited name is reported as not found, as in a fresh checkout; add a counter-fixture where a real file exists outside `mutants/` and still resolves.
- Offset the added bytes inside the touched definition or its comment so the tool does not grow past 40884 bytes, and measure before and after.

## Constraints
- The direct-path resolution and the single-candidate rule stay unchanged; an ambiguous or absent basename match remains "not found".
- Exit codes and the report format of the tool stay unchanged.
- `tools/check_module_size_tools_baseline.txt` is not edited: it only shrinks, so the fix must be size-neutral or a smaller tool.
- Do not delete or modify the local `mutants/` directory; it is the developer's untracked data.

## Acceptance Criteria
- With a stale copy of a cited file only under `mutants/`, the detector's result equals its result when `mutants/` is absent.
- A real file outside `mutants/` still resolves by basename when it is the single candidate.
- The new fixtures fail before the change and pass after it; `uv run pytest tests/tools/test_detect_stale_references.py -q` passes.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no regression.
- Re-running the detector on the procedure files changed by the sync (`uv run python tools/run_validation_gates.py --base 911065c79`) passes on a machine that has a `mutants/` tree.

## Testing Expectations
- Unit tests with `tmp_path` fixtures in `tests/tools/test_detect_stale_references.py`, following the existing noise-directory tests.
- Mutation check: remove the new name from the list and confirm the new fixture fails.
- Tool validation per `routing.md` "Adding a new tool" lighter sequence: `uv run ruff format` and `ruff check`, `uv run mypy tools/detect_stale_references.py`, `uv run bandit tools/detect_stale_references.py`, and a smoke run on live `implementations/` files.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` changes only if its row for this tool names the excluded directories; otherwise none. No `docs/*.md` change.

## Out of Scope
- Changing how the detector scopes citations, parses line ranges, or resolves sibling-procedure declarations.
- Moving or cleaning the `mutants/` directory, or changing the mutation-testing setup.
- The wording of the procedure that exposed the problem (already corrected in this cycle).

## Dependencies
- N/A: none. No open issue or plan touches this tool; re-verify the line numbers above against current source if the tool is edited first.

## Unresolved Questions
- Whether other repository-wide scans in the tool (presence and symbol searches) already skip `mutants/` through a separate list (`Needs confirmation`; only the basename fallback was traced, and the symbol search at `rglob("*.py")` uses the same noise set by reading).
- Whether a more general rule is wanted, such as skipping every gitignored directory instead of listing names (`不明`; the Issue assumes the smaller change).

## AI Implementation Instruction
Keep the diff to the tool and its test module. Measure the tool's byte size before editing and do not let it exceed 40884 bytes. Do not touch the `mutants/` directory. Reproduce the behavior with a fixture before fixing it, and report the commands and exit codes of the tests and the size gate.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: `implementations/20261210-082637_3_docs_23_agent_agent_11_03_memory-module-reference.md.md`
- **Generated at**: 20261210-094844
- **Related target files**: `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py`
