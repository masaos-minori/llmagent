# Make `generate_reference_table.py --check --type rag` report a clear error instead of a traceback

## Priority
Medium

## Summary
`tools/generate_reference_table.py` accepts `rag` as a `--type` value and accepts `--check`, but the two
combined raise `KeyError: 'rag'`. Reject the combination the way `--manifests` already rejects it, so the
tool's documented option set never produces an unhandled exception.

## Background
- Confirmed by command on a clean tree: `uv run python tools/generate_reference_table.py --check --type rag`
  exits 1 with `KeyError: 'rag'` raised at `tools/generate_reference_table.py:1187`
  (`drifted += check_manifest_drift(list(MANIFESTS_BY_DOMAIN[domain]))`). The traceback, not a report
  line, is the only output (Operationally observed).
- The domain maps disagree: `DOMAIN_GENERATORS` (`:419`) lists nine domains including `rag`, while
  `MANIFESTS_BY_DOMAIN` (`:535`) lists eight and omits `rag`; `DOMAIN_DOCS` (`:452`) also omits `rag`.
  `rag` is a print-only domain: `--type rag` writes no guarded block and prints the table
  (`_run_domain`, `:1283-1299`) (Explicit in code).
- The same combination is already rejected for `--manifests`: `--manifests --type rag` exits 2 with
  `--type rag has no contract manifests` (`:1252-1255`). `--check` has no equivalent guard
  (Operationally observed, Explicit in code).
- The default gate invocation is unaffected: `--check` with no `--type` iterates `DOMAIN_DOCS`
  (`_run_check`, `:1234`) and prints `No drift found`, exit 0. That is the command `rules/tool-gates.md`
  line 45 and the CI `lint` job use, so no gate is currently red because of this defect
  (Operationally observed).
- Confirmed pre-existing: the KeyError reproduces at `HEAD` and at the pre-cycle base
  `70d4833ce`; it was not introduced by the `ragrem010` or `auditsql006` cycles (Operationally observed).
- `tools/TOOL_DESCRIPTIONS.md:294` documents `--check` as "(optionally with `--type`)", which currently
  promises a behavior the tool does not provide for `rag`.

## Problem
A documented flag combination crashes with an unhandled exception and a non-zero exit that is
indistinguishable from a real drift report. An operator who follows the documented option set sees a
traceback instead of either a drift verdict or a clear rejection, and cannot tell whether the reference
tables are healthy.

## Reason for Change
The tool advertises `--type rag` and advertises `--check` with `--type`, so the combination is a supported
path that fails. The defect surfaced while running the validation gates during the `ragrem010` cycle, where
the drift check was exercised per domain. Leaving it in place keeps a documented command in the
`rag`-adjacent workflow broken and makes future per-domain gate usage unsafe.

## Implementation Intent
Make the argument contract explicit for `--check`: a domain with no contract manifests is not a valid
`--check` target, and the tool says so in the same form it already uses for `--manifests`.

- Add the missing guard on the `--check` path so an unmanifested domain is rejected at the parser with the
  established message shape (`--type {domain} has no contract manifests`), keeping exit code 2 for an
  invalid invocation and exit codes 0/1 reserved for "no drift" and "drift found".
- Replace the unguarded `MANIFESTS_BY_DOMAIN[domain]` subscript in `check_drift` with a lookup that cannot
  raise, so a future domain added to `DOMAIN_GENERATORS` before it is registered in the manifest maps is
  reported rather than crashing.
- Keep `rag` print-only. Do not register a `rag` manifest or a `rag` guarded doc block in this issue.

## Target Files or Areas
- `tools/generate_reference_table.py`
- `tests/tools/test_generate_reference_table.py`
- `tests/tools/test_tool_cli_convention.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Add the `--check` guard for domains absent from `MANIFESTS_BY_DOMAIN`, mirroring the `--manifests` guard.
- Change `check_drift`'s manifest lookup so it cannot raise `KeyError` for an unmanifested domain.
- Pin the rejected combination in a test: `--check --type rag` exits 2 and names the domain in its message.
- Pin the unmanifested-domain behavior of `check_drift` directly, so the function itself is covered, not
  only the CLI path.
- Confirm `--check` with no `--type`, `--check --type deployment`, `--type rag`, and
  `--manifests --type rag` keep their current exit codes and messages.
- Update `tools/TOOL_DESCRIPTIONS.md` to state which domains `--check` accepts.

## Constraints
- Exit-code contract must stay: 0 = no drift, 1 = drift found, 2 = invalid invocation
  (`tests/tools/test_tool_cli_convention.py`).
- `--check` must keep writing nothing.
- No new domain, manifest, or guarded doc block; the `rag` reference table's rendering is unchanged.
- `tools/run_validation_gates.py` gate mapping for `tools/generate_reference_table.py` stays valid; the
  drift sub-check in `tools/_validation_gate_defs.py` keeps reporting all `rules/tool-gates.md` checkers
  mapped.
- `tools/check_module_size.py` limits for `tools/generate_reference_table.py` stay satisfied.

## Acceptance Criteria
- `uv run python tools/generate_reference_table.py --check --type rag` exits 2 with a message naming `rag`
  and no traceback.
- A direct call to `check_drift(["rag"])` in a test returns a list without raising.
- `uv run python tools/generate_reference_table.py --check` still prints `No drift found` and exits 0.
- `uv run python tools/generate_reference_table.py --type rag --dry-run` still prints the RAG config table.
- The new tests fail before the fix and pass after it.

## Testing Expectations
- New pins in `tests/tools/test_generate_reference_table.py` for the rejected `--check --type rag`
  combination and for `check_drift` on an unmanifested domain.
- Targeted run: `uv run pytest tests/tools/test_generate_reference_table.py tests/tools/test_tool_cli_convention.py -q`.
- Full suite through `uv run python tools/run_validation_gates.py --full`, which also runs the tool's own
  gate command.
- Mutation check: delete the new guard and confirm the new test fails with the KeyError.

## Documentation Impact
- `tools/TOOL_DESCRIPTIONS.md`: state that `--check` covers doc-backed, manifest-bound domains and that a
  print-only domain such as `rag` is rejected with an explanatory error.
- `rules/tool-gates.md`: no change. Its line 45 gate command (`--check` with no `--type`) and its line 48
  row (`--type rag`, no `--check`) are both unaffected.
- No `docs/*.md` change.

## Out of Scope
- Registering a `rag` contract manifest or a guarded `AUTO-GENERATED` block for a RAG document.
- The `--manifests` guard behavior, which is already correct.
- The bandit Security scan gate failure, tracked separately in
  `issues/20261210-065955_ci001_bandit-sql-gate-failure.md`.
- Any change to the drift semantics for manifest-bound domains.

## Dependencies
- N/A: none. `issues/done/` contains the manifest-system work that created these maps; re-verify the line
  numbers against current source if that tool is edited again before this issue is implemented.

## Unresolved Questions
- Whether the guard belongs in `_build_parser`/`_run_check` or in `check_drift` itself. The recommendation
  is both: the parser rejects the invalid invocation with exit 2, and `check_drift` degrades to an empty
  manifest list so the function is safe on its own.
- Whether other print-only domains are expected to appear in `DOMAIN_GENERATORS`. Needs confirmation;
  the fix should not assume `rag` is the only one.

## AI Implementation Instruction
Keep the diff to the tool, its two test modules, and `tools/TOOL_DESCRIPTIONS.md`. Do not change the drift
comparison logic, the manifest builders, or any guarded doc block. Reuse the existing
`parser.error(f"--type {args.type} has no contract manifests")` message shape rather than inventing a new
error type. Do not add a `rag` entry to `MANIFESTS_BY_DOMAIN` or `DOMAIN_DOCS`. Report the exit codes of
`--check`, `--check --type rag`, `--type rag --dry-run`, and `--manifests --type rag` before and after.

## Traceability
- **Workflow phase**: issue-creator (found while running the validation gates of the ragrem010 cycle)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-070304
- **Related target files**: `tools/generate_reference_table.py`, `tests/tools/test_generate_reference_table.py`, `tests/tools/test_tool_cli_convention.py`, `tools/TOOL_DESCRIPTIONS.md`
