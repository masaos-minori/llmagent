## Goal
- Fix the two exit-code weaknesses in `tools/check_procedure_mutations.py` that report success for
  broken specs: (1) a spec entry missing `file`, `edits`, or `tests` raises an uncaught `KeyError`
  (traceback, no exit code) where the docstring documents exit `2` for input errors; (2) any non-zero
  pytest exit is read as a caught mutation, so a spec naming a test file that no longer exists (pytest
  exit `4`) or collecting nothing (exit `5`) prints `caught` with checker exit `0`. Validate required
  spec keys before any file write (exit `2` with an `environment_error:` line), and treat pytest exits
  other than `0`/`1` as a distinct `runner_error` finding (exit `1`). Keep the restore guarantee intact
  for every new error path. Flip the two characterization pins to contract pins.

## Priority
Medium

## Scope
- **In-Scope**:
  - Add an up-front validation pass in `tools/check_procedure_mutations.py` that checks every spec entry
    carries the required keys `file`, `edits`, `tests`; a missing key returns exit `2` with an
    `environment_error:` line before any file is written.
  - Change the `caught` decision at `:93` so only pytest exit `1` (test failed) counts as caught; pytest
    exit `0` is survived; any other exit (`2`/`3`/`4`/`5`) is a `runner_error` finding (exit `1`), with
    the file restored by the existing `finally`.
  - Flip the two `@pytest.mark.characterization` defs in `tests/tools/test_check_procedure_mutations.py`
    to contract pins asserting the corrected behavior; update the module docstring's weakness note.
  - Update the `check_procedure_mutations.py` deviation row in `tools/TOOL_DESCRIPTIONS.md` (`:27`) and
    confirm the detail row (`:264`) and docstring (`:14-15`) match the fixed contract.
- **Out-of-Scope**:
  - Changing the spec JSON schema beyond required-key validation (`name` stays optional via `check.get`;
    `expect` is not read by the checker).
  - Running the checker from a gate or hook (a separate decision; no caller runs it automatically).
  - The `check_import_cycles.py` relative-import deviation (tracked separately in `impcyc001`).
- **Dependencies**: `N/A: none`
  - The source Plan `toolcheck001` is done and archived (`plans/done/`); the sibling `impcyc001` Issue
    is independent. No ordering dependency remains.

## Background
Measured during the `toolcheck001` companion-test cycle
(`plans/done/20261224-182309_toolcheck001_checker-companion-tests.md`, `UNK-01`), which filed this Issue
instead of freezing the behavior: the companion module `tests/tools/test_check_procedure_mutations.py`
pins both weaknesses as `@pytest.mark.characterization` defs
(`test_spec_entry_missing_a_key_raises_key_error`, `test_pytest_usage_failure_counts_as_caught`), and the
deviation is recorded in the exit-code deviation table of `tools/TOOL_DESCRIPTIONS.md` (`:27`). The
checker is the only thing that turns a procedure document's `Validation plan` mutation entries into a
verdict; it is invoked only by hand from a procedure cycle and appears in no gate, hook, or CI step.

## Problem
- A malformed spec entry (`check["file"]` at `tools/check_procedure_mutations.py:73`, `check["edits"]`
  in `_apply`'s argument at `:77`, `check["tests"]` in the runner argv at `:88`) raises `KeyError` out of
  `main`, so a caller that maps exit codes sees a traceback instead of the documented exit `2`.
- The `caught` decision at `tools/check_procedure_mutations.py:93` is `result.returncode != 0`: a
  nonexistent test path (pytest usage exit `4`) or a selection that collects nothing (exit `5`) is
  printed as `caught` and the checker exits `0` — a spec whose test targets have moved reports success
  while verifying nothing.

## Reason for Change
The verdict a procedure cycle gets from this checker is only as trustworthy as its failure reporting.
Both weaknesses make a broken spec look like a passed check, which is the one failure mode a validation
tool must not have. The docstring at `:14-15` already documents exit `2` for input errors, so the fix
makes the code match its own contract, and no caller distinguishes exit `1` from `2` today, so
reclassifying an error is caller-safe.

## Implementation Intent
Record the owner decision (FIX), then fix the checker: validate each spec entry's required keys before
any file write and return `2` with an `environment_error:` line, and treat pytest exits other than `0`/`1`
as a distinct `runner_error` finding (exit `1`) instead of `caught`. Update the two characterization pins
and the registry row to the decided behavior in the same change. The restore guarantee holds for every
new error path.

## Requirements
- `REQ-001`: A spec entry missing `file`, `edits`, or `tests` produces exit `2` with an
  `environment_error:` line, and no source file is written; validation happens before the mutation loop
  so a malformed spec never triggers a partial write.
- `REQ-002`: A pytest exit other than `0`/`1` (`2`/`3`/`4`/`5`) is reported as a `runner_error` finding
  (checker exit `1`), not `caught`; pytest exit `1` is caught, exit `0` is survived. The well-formed
  catch/miss verdict (exit `0` when every mutation is caught, `1` when one survives) is unchanged.
- `REQ-003`: The restore guarantee (`tools/check_procedure_mutations.py:6`, the `finally` at `:102-103`)
  holds for every new error path: a `runner_error` run restores the mutated file; the up-front
  key-validation path writes nothing.
- `REQ-004`: The two `@pytest.mark.characterization` defs in `tests/tools/test_check_procedure_mutations.py`
  flip to contract pins asserting the corrected behavior, and the module docstring's weakness note is
  updated; the module writes nothing outside its fixture roots.
- `REQ-005`: `tools/TOOL_DESCRIPTIONS.md`'s deviation row (`:27`) matches the fixed behavior (or is
  removed once the deviation is gone), the detail row (`:264`) and docstring (`:14-15`) state the fixed
  contract, and `uv run python tools/check_tool_descriptions_sync.py` reports `No issues found.`

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_procedure_mutations.py` | Add up-front required-key validation (exit `2`); change `:93` so only exit `1` is caught and other non-zero exits are `runner_error` (exit `1`) | A malformed spec raises `KeyError` (no exit code) and a usage failure reads as `caught`, both reporting success for a broken spec | REQ-001, REQ-002, REQ-003 | spec reads at `:73`/`:77`/`:88`; `caught = result.returncode != 0` at `:93`; restore `finally` at `:102-103`; docstring exit codes at `:14-15` | `tests/tools/test_check_procedure_mutations.py` | Pending |
| `tests/tools/test_check_procedure_mutations.py` | Flip the two characterization defs to contract pins; update the module docstring note | The pins freeze the defects; a fixed checker turns them into contract pins | REQ-004 | characterization defs at `:189` and `:205`; module docstring `:3-11` names both weaknesses | self | Pending |
| `tools/TOOL_DESCRIPTIONS.md` | Update the deviation row `:27` (or remove it once fixed); confirm detail row `:264` states the fixed contract | The deviation row documents both weaknesses as intended pending an owner decision | REQ-005 | deviation row at `:27`; detail row at `:264` | `tools/check_tool_descriptions_sync.py` | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/done/20261224-182309_toolcheck001_checker-companion-tests.md` | `UNK-01` records the measured weaknesses and the owner-decision deferral this Issue resolves | REQ-001, REQ-002 |
| `tools/run_validation_gates.py` | Confirms no caller distinguishes exit `1` from `2` (any non-zero maps to `Fail`), so reclassifying an error is caller-safe | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A spec entry missing `file`, `edits`, or `tests` produces exit `2` with an
  `environment_error:` line and leaves the target file untouched; the companion pin (parametrized over
  the three keys) asserts it.
- `AC-2` (`REQ-002`): A stubbed pytest exit `4` or `5` produces a `runner_error` finding with checker
  exit `1` (not `caught`); a stubbed exit `1` is still `caught` and exit `0` still `survived`; the
  companion pin (parametrized over `4`/`5`) asserts the `runner_error` outcome.
- `AC-3` (`REQ-003`): After a `runner_error` run the target file is restored to its original text; the
  up-front validation path writes nothing; the existing restore tests stay green.
- `AC-4` (`REQ-004`): `uv run pytest tests/tools/test_check_procedure_mutations.py -q` passes and the
  module writes nothing outside its fixture roots.
- `AC-5` (`REQ-005`): `tools/TOOL_DESCRIPTIONS.md`'s `check_procedure_mutations.py` rows match the fixed
  behavior and `uv run python tools/check_tool_descriptions_sync.py` reports `No issues found.`

## Tests
- `test_spec_entry_missing_a_key_exits_two_with_environment_error` (REQ-001, was characterization):
  parametrized over `file`/`edits`/`tests`; `mod.main(...)` returns `2`, stderr starts with
  `environment_error: `, target file untouched, `stub.calls == []`.
- `test_pytest_usage_failure_is_a_runner_error` (REQ-002, was characterization): parametrized over
  `4`/`5`; `mod.main(...)` returns `1`, output carries a `runner_error` finding, target file restored.
- `test_caught_mutation_exits_zero_with_the_caught_line` (REQ-002, unchanged): stub exit `1` → `caught`,
  exit `0` (regression guard).
- `test_survived_mutation_exits_one_with_the_finding` (REQ-002, unchanged): stub exit `0` → `survived`.
- Restore tests (`test_target_restored_after_a_caught_check`, `..._survived_check`,
  `..._when_the_runner_raises`) stay green (REQ-003).
- No new test module; the two existing pins are the regression surface (they flip to contract).

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` deviation row `:27` must move with the fix (REQ-005), driven by the
`check_tool_descriptions_sync` gate; the detail row `:264` already states exit `2` for input errors and
becomes accurate once fixed (confirm, do not rewrite unless the contract text changes). The checker
docstring at `:14-15` already documents the fixed contract. No `docs/*.md` update:
`docs/00_index.md`'s task-scope mapping does not cover a hand-run mutation checker. `N/A` for `docs/`.

## Assumptions
- The owner decision is FIX: a broken spec reporting success is the one failure mode a validation tool
  must not have, the docstring already documents exit `2`, and no caller distinguishes exit `1` from `2`.
- pytest exit codes are `0` pass, `1` tests failed, `2` interrupted, `3` internal error, `4` usage error,
  `5` no tests collected; only `1` (tests failed) means a mutation was caught.
- The checker has no automatic caller (hand-run from a procedure cycle), so reclassifying `4`/`5` from
  `caught` to `runner_error` changes only hand-run verdicts, not any gate.
- `name` is optional (`check.get("name") or "unnamed"` at `:72`) and `expect` is not read by the checker,
  so the required keys are exactly `file`, `edits`, `tests`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether to validate all entries up front (before any check runs) or per-entry inside the loop | The current code reads each key at first use (`:73`/`:77`/`:88`) | Prefer an up-front pass over all checks so a malformed spec never triggers a partial write (REQ-001 "before any file write"); a per-entry check inside the loop also satisfies the restore guarantee but allows check #1 to run before check #2's error is seen. Decide during implementation; up-front is the safer reading. | False |
| UNK-02 | Whether pytest exits `2`/`3` (interrupted/internal) should also be `runner_error` or stay distinct | The issue names `4`/`5` specifically | Treat any non-`0`/`1` exit as `runner_error` (the trustworthy rule); `4`/`5` are the tested cases, `2`/`3` fall under the same branch. Record the general rule so the pin is not over-fitted to `4`/`5`. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_procedure_mutations.py` | Up-front key validation; `caught` reclassification | Self-contained hand-run checker; stdlib only; no automatic caller | low | 1 | none |
| `tests/tools/test_check_procedure_mutations.py` | Flip 2 pins, update docstring | Test-only; fixture-driven (`ROOT_DIR` patched, `subprocess.run` stubbed), no nested run, no repo-tree write | low | 1 | none |
| `tools/TOOL_DESCRIPTIONS.md` | Deviation-row edit | Doc-sync gate only | low | 1 | none |

## Design
- **Task size**: Path A (3 target files; self-contained hand-run checker, no automatic caller, no
  cross-module architectural change).
- **Owner decision (resolves the issue's Unresolved Question)**: FIX, not re-document. Rationale: a
  broken spec reporting success is the one failure mode a validation tool must not have (the issue's
  Reason for Change); the docstring at `:14-15` already documents exit `2` for input errors, so the fix
  makes the code match its own contract; and no caller distinguishes exit `1` from `2` today
  (`run_validation_gates.py` maps any non-zero to `Fail`), so reclassifying an error is caller-safe.
- **Key-validation fix** (records the decision; exact code is the implementation's): before the mutation
  loop, iterate the checks and require `file`, `edits`, `tests` on each; on a missing key, print
  `environment_error: <name>: missing required key '<key>'` to stderr and return `2` without writing any
  file (UNK-01 prefers the up-front pass so a malformed spec never partially writes). This reuses the
  existing `environment_error:` + exit-2 pattern at `:54`/`:60`/`:65`.
- **`caught` reclassification** (records the decision): replace `caught = result.returncode != 0` at `:93`
  with a three-way outcome — exit `1` → caught; exit `0` → survived; any other exit → a `runner_error`
  finding (`runner_error: <name> (pytest exit <code>)`) appended to `findings`, checker exit `1`. The
  `runner_error` path stays inside the `try` so the `finally` at `:102-103` restores the file (REQ-003).
  The general "only exit `1` is caught" rule subsumes the tested `4`/`5` cases (UNK-02).
- **Pin flip**: the two characterization defs become contract pins. The missing-key pin asserts exit `2`
  + `environment_error:` + untouched file + no runner call; the usage-failure pin asserts a `runner_error`
  finding + exit `1` + restored file. The fixture helpers (`_check(drop=[...])`, `StubRunner(code=...)`)
  already support both, so the test change is assertion-level. The module docstring's "two measured
  weaknesses" note is rewritten to state the fixed contract.
- **Predictable fallout** (Step 3): `check_procedure_mutations.py` module size is far under the 32768 B
  gate; no pinned test count references the exit-code table; `TOOL_DESCRIPTIONS.md` doc-sync gate fires on
  the deviation-row edit (a target row). No skill-size or covered-instruction-file change. No `scripts/`
  Python change, so no diff-cover baseline is required.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Read `tools/check_procedure_mutations.py` in full and the two characterization defs; run
     `uv run pytest tests/tools/test_check_procedure_mutations.py -q` before any edit and confirm the
     current green state (REQ-004 baseline; `tools/check_procedure_mutations.py`).
2. **Phase 2: Core Logic Implementation**
   - [ ] Add the up-front required-key validation pass (exit `2` + `environment_error:`, no write) before
     the mutation loop (REQ-001, REQ-003; `tools/check_procedure_mutations.py`).
   - [ ] Change the `caught` decision so only pytest exit `1` is caught and any other non-`0`/`1` exit is
     a `runner_error` finding (exit `1`), inside the existing `try`/`finally` (REQ-002, REQ-003;
     `tools/check_procedure_mutations.py`).
   - [ ] Flip the two characterization defs to contract pins; update the module docstring note (REQ-004;
     `tests/tools/test_check_procedure_mutations.py`).
   - [ ] Update the deviation row in `tools/TOOL_DESCRIPTIONS.md`; confirm the detail row and docstring
     state the fixed contract (REQ-005; `tools/TOOL_DESCRIPTIONS.md`).
3. **Phase 3: Deployment & Verification**
   - [ ] Run `uv run pytest tests/tools/test_check_procedure_mutations.py -q` (all pins pass, module
     writes nothing outside fixture roots, REQ-004); run
     `uv run python tools/check_tool_descriptions_sync.py` (`No issues found.`, REQ-005); run the default
     validation gates. No deploy.sh impact (checker + tests + doc only).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/check_procedure_mutations.py` | Unit (fixture + stub) | `uv run pytest tests/tools/test_check_procedure_mutations.py -q` | all defs pass; 2 pins now contract; no write outside fixture roots | green today (2 characterization + restore/caught/survived defs) |
| `tools/TOOL_DESCRIPTIONS.md` | Doc-sync | `uv run python tools/check_tool_descriptions_sync.py` | `No issues found.` | in sync today |
| exit-code contract | Contract | inspect `:14-15` docstring vs fixed code | exit `2` for missing keys, `runner_error` for pytest `4`/`5` | docstring already states exit `2`; code deviates today |
| validation gates | Gate | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

## Risks
- **Risk**: The up-front validation rejects a spec that previously ran (a check missing only an
  optional key) → **Mitigation**: only `file`/`edits`/`tests` are required (the three the code reads);
  `name`/`expect` stay optional, so a previously-runnable spec is not newly rejected.
- **Risk**: Reclassifying pytest exit `2`/`3` as `runner_error` changes a verdict a procedure cycle
  relied on → **Mitigation**: exit `2`/`3` (interrupted/internal) are genuine runner failures, not
  caught mutations; reporting them as `runner_error` is the trustworthy behavior (UNK-02); the checker is
  hand-run, so a user sees the finding immediately.
- **Risk**: A new error path skips the `finally` and leaves a mutated file → **Mitigation**: the
  `runner_error` path stays inside the existing `try`/`finally`; the key-validation path writes nothing;
  the restore tests (AC-3) guard every path.

## Verification Record

### Verification Record (implementation 20261226-225925)
- **UNK-01 (validation placement)**: resolved as the up-front pass — the required-key loop runs after
  the non-empty-array check and before any mutation; a malformed spec never writes a file. A non-dict
  entry is also reported (`environment_error: check <index> is not an object`, exit `2`) instead of
  raising `AttributeError`.
- **UNK-02 (exit `2`/`3`)**: the general rule `returncode not in (0, 1) -> runner_error` is implemented;
  `4`/`5` are the pinned cases and share the branch.
- **Fixture outcomes**: the missing-key pin (parametrized `file`/`edits`/`tests`) asserts exit `2`, an
  `environment_error:` line naming the key, untouched file, and no runner call; the usage-failure pin
  (parametrized `4`/`5`) asserts exit `1`, a `runner_error: m (pytest exit <code>)` finding, no `caught`
  line, and a restored file. Companion module 18 passed, no characterization marker left.
- **Live CLI probe**: a spec entry missing `file` printed `environment_error: x: missing required key
  'file'` and exited `2`.
- **Registry**: the exit-code deviation-table row was deleted (both weaknesses gone); the detail row's
  exit sentence now names the runner error and the required-key input error; doc-sync reports
  `No issues found.`
- **Gates**: all fast validation gates Pass; mypy Success on the two changed sources; ruff clean.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Preparation: read the checker and the two characterization defs; baseline companion green | Completed | 20261226-230234 | 20261226-230234 | checker and the two characterization defs read in full; baseline companion green at 18 passed before any edit |
| 2 | Up-front key validation, three-way caught decision, pin flips, registry rows | Completed | 20261226-230234 | 20261226-230234 | up-front key validation (exit 2, no write), three-way caught decision with the runner_error finding inside the try/finally, two pins flipped to contract, deviation row deleted and detail row extended |
| 3 | Deployment and verification: companion run, doc-sync, gates | Completed | 20261226-230234 | 20261226-230234 | plan-level gate: companion 18 passed with the corrected pins and the restore tests green, doc-sync No issues found, fast validation gates all Pass; see the Verification Record |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-225925_01_tools_check_procedure_mutations.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261226-225925_03_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-124541_procmut001_check-procedure-mutations-exit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-182309_toolcheck001_checker-companion-tests.md
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-100608
- **Evidence revision**: d29dd5ad07db7421f6d3374c00a9d03daa73e6c4 — the 40-hex HEAD at which the evidence
  was verified
- **Related target files**: `tools/check_procedure_mutations.py`,
  `tests/tools/test_check_procedure_mutations.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-225925 -->
