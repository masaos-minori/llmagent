# Make the binary swap report a mixed set when its own restore fails and state the real all-or-nothing scope

## Priority
Medium

## Summary
`tools/manage_binaries.py` replaces each binary with its own `os.replace` and relies on a compensating restore when one replacement fails, yet its docstring and the deployment guide call the swap and rollback "all-or-nothing". With a failure injected into both a replacement and the restore, the `bin` directory ends up with a mixed set of new and old binaries, and the tool reports only a bare error line. Report that state, point the operator at the retained previous set, and state the guarantee accurately, with tests for the failure points.

## Background
- `swap` copies the current set into `prev_dir`, then replaces each binary from the stage directory one file at a time (`_replace_files`: copy to `{name}.new`, `os.chmod`, `os.replace`); on `OSError` it restores from `prev_dir` and removes binaries that did not exist before (`tools/manage_binaries.py:274-343`). The restore call is not itself guarded (Explicit in code). `rollback` replaces the selected names with `_replace_files` and has no compensating path (`tools/manage_binaries.py:350-368`) (Explicit in code).
- The docstring says `swap` replaces the names "all-or-nothing" (`tools/manage_binaries.py:274-282`), and the guide says the `mcp_<server>` set's "swap and rollback are all-or-nothing" (`docs/90_deployment/deployment_01_deployment.md:265`) (Explicit in code and docs).
- Reproduced this cycle with two binaries (`agent`, `mcp_shell`), failures injected into `os.replace` in a scratch directory (Operationally observed):
  - one failure on the second replacement into `bin`: exit 1, the previous set restored, both old files in place;
  - failures on that replacement and on the first restore replacement: exit 1 with a single `error: injected failure ...` line, `agent` holding the new content and `mcp_shell` the old, and no message that the set is mixed.
- Existing tests cover the verification refusal that leaves `bin` untouched (`test_swap_failure_leaves_bin_dir_unchanged`), the ten names moving together on a clean swap and rollback (`test_unit_swap_and_rollback_move_the_ten_names_together`), and a clean rollback (`test_rollback_restores_previous_set`). None injects a failure between two replacements (Explicit in tests).
- `deploy/build_binaries.sh` stops on any non-zero swap exit and then prints `[FATAL] swap failed; ${BIN_DIR} was left unchanged or restored.` (`deploy/build_binaries.sh:678-684`), and its comment says an intermediate failure leaves `BIN_DIR` unchanged (`:676`). Both statements are false after the double failure above (Explicit in code). The script already stops correctly; only the message overstates.
- The previous set is still available after the double failure (`bin.prev` holds copies), so `bash deploy/build_binaries.sh --rollback` can recover; the tool does not say so (Derived from confirmed evidence).

## Problem
A double failure (for example a full disk or a permission error that persists across the replacement and the restore) leaves the running `bin` directory in a state no build ever produced, and the output does not tell the operator that it happened or how to recover. The documentation promises more than the code, which makes the operator trust a state they should inspect.

## Reason for Change
The multi-binary set is what the Agent and its MCP servers start from, and a mixed set can start with mismatched components. The condition needs two failures, so it is rare, and the data is recoverable from `bin.prev`. The mismatch between the stated and actual guarantee, and the missing report, are what make this Medium.

## Implementation Intent
Do not claim whole-set atomicity. State the guarantee as: each file is replaced atomically, a failed swap restores the previous set, and if that restore also fails the set can be mixed and the previous set is kept for a documented rollback. Make the tool report that state explicitly (exit code, message naming `prev_dir`), and give `rollback` the same report on failure. Keep checks, freshness decisions, and build behavior as they are.

## Target Files or Areas
- `tools/manage_binaries.py`
- `deploy/build_binaries.sh`
- `tests/tools/test_manage_binaries.py`
- `docs/90_deployment/deployment_01_deployment.md`

## Required Changes
- Catch a failure of the restore step in `swap` and of `_replace_files` in `rollback`, print that the set may be mixed, name `prev_dir` and the rollback command, and return the failure exit code.
- Add tests with injected `os.replace` failures: a failure on a later replacement with a successful restore (previous set in place), and failures on the replacement and the restore (reported mixed state, `prev_dir` intact).
- Correct the `swap` docstring and the guide sentence to the actual guarantee.
- Change the build script's swap failure message and its preceding comment so they no longer promise that `BIN_DIR` is unchanged or restored; the script already exits on a non-zero swap and keeps doing so.

## Constraints
- Checksum, structural, and freshness checks, the `.prev` retention, and the exit codes for existing outcomes stay unchanged.
- Do not introduce a directory-swap or symlink scheme in this issue; if whole-set atomicity is wanted, it is a separate design.
- Tests use scratch directories only.
- `docs/` text is English and follows `skills/DESIGN.md` Docs content policy.

## Acceptance Criteria
- After injected failures on a replacement and on the restore, the tool exits non-zero, states that the set may be mixed, and names `prev_dir`; `prev_dir` still holds the full previous set.
- After an injected failure on a replacement with a working restore, the previous set is in place and the exit code is the existing failure code.
- `rollback` reports a failed replacement the same way.
- The docstring and the guide describe the same guarantee, and no text claims whole-set atomicity.
- `uv run pytest tests/tools/test_manage_binaries.py -q` passes, with the new tests failing before the change.

## Testing Expectations
- Unit tests with `os.replace` injection in `tests/tools/test_manage_binaries.py`, following its binary and stage helpers.
- Mutation check: remove the new handling and confirm the mixed-state test fails.
- Tool validation per `routing.md` "Adding a new tool": `ruff format`, `ruff check`, `mypy`, `bandit` on the file, and the tools size gate (`uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`).
- `uv run python tools/run_validation_gates.py --full`.

## Documentation Impact
`docs/90_deployment/deployment_01_deployment.md` states, as operator boundaries, the per-file and whole-set guarantees and the recovery step after a reported mixed set.

## Out of Scope
- A true whole-set atomic swap.
- Build, metadata, and freshness logic, and the Nuitka build steps of `deploy/build_binaries.sh` (only its swap failure message changes).
- Service startup and readiness gates.
- Changing the number or names of the binaries.

## Dependencies
- N/A: none. No open issue targets `tools/manage_binaries.py`; re-verify the line numbers before editing.

## Unresolved Questions
- Whether a whole-set atomic scheme is wanted at all, or the stated guarantee suffices (`不明`; this issue assumes the latter).
- Whether the `.info` metadata files can be left inconsistent by the same double failure (`Needs confirmation`; the injected case had no info files).

## AI Implementation Instruction
Do not change the swap strategy. Add the failure report and tests first, then correct the wording. Keep the diff to the four target files. Use scratch directories for injection. Run the tool validation sequence and report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-095630
- **Related target files**: `tools/manage_binaries.py`, `deploy/build_binaries.sh`, `tests/tools/test_manage_binaries.py`, `docs/90_deployment/deployment_01_deployment.md`
