## Goal
- Make `uv run python tools/generate_reference_table.py --check --type rag` exit 2 with the message `--type rag has no contract manifests` instead of `KeyError: 'rag'`, and make `check_drift` safe for a domain absent from `MANIFESTS_BY_DOMAIN`, without changing any other exit code or message and without growing the module past its size-gate ceiling.

## Priority
Medium

## Scope
- **In-Scope**: a `--check` parser guard for domains absent from `MANIFESTS_BY_DOMAIN`; a non-raising manifest lookup in `check_drift`; two pinning tests; the `--check` row text in `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: registering a `rag` manifest or guarded doc block; the `--manifests` guard (already correct, including its rejection of `agent_subpackages`); drift semantics for manifest-bound domains; `rules/tool-gates.md`; any `docs/*.md` file; the bandit gate failure (ci001) and the docs workflow PyYAML failure (ci003).
- **Dependencies**: N/A: none. Independent of the sibling CI issues ci001 and ci003.

## Background
- Reproduced this cycle at HEAD `911065c79`: `--check --type rag` exits 1 with `KeyError: 'rag'` at `tools/generate_reference_table.py:1187`; `--check` exits 0 (`No drift found`); `--type rag --dry-run` exits 0 and prints the RAG table; `--manifests --type rag` exits 2 with `--type rag has no contract manifests`.
- `DOMAIN_GENERATORS` (`:419`) has nine domains; `MANIFESTS_BY_DOMAIN` (`:535`) and `DOMAIN_DOCS` (`:452`) both omit `rag` only. The default gate (`--check` without `--type`) iterates `DOMAIN_DOCS` and is unaffected (`rules/tool-gates.md:45`, `generate_reference_table_check` in `tools/_validation_gate_defs.py:440`).
- `--check --type agent_subpackages` exits 0 today although `MANIFESTS_BY_DOMAIN["agent_subpackages"]` is the empty tuple `()` (it renders from the `agent_api` manifest). `--manifests --type agent_subpackages` exits 2 for the same empty tuple.
- `tools/generate_reference_table.py` is 53657 B and is baselined at exactly 53657 B in `tools/check_module_size_tools_baseline.txt`; the baseline "only shrinks" (`rules/tool-gates.md:22`), so any net growth of the tool fails the tools size gate as a regression.

## Problem
- A documented flag combination crashes with an unhandled exception and exit 1, indistinguishable from a real drift report.

## Reason for Change
- `--type rag` and `--check --type` are both advertised, so the combination is a supported path that fails; per-domain gate use is unsafe until it is rejected cleanly.

## Implementation Intent
- Reject the combination at the parser with the existing message shape and exit 2, and degrade `check_drift` to an empty manifest list for an unmanifested domain so the function is safe by itself.
- The guard tests membership (`domain not in MANIFESTS_BY_DOMAIN`), not emptiness, so the doc-backed `agent_subpackages` stays accepted.
- Keep the net size of the tool at or below 53657 B by tightening only the text of the two touched definitions (`check_drift` docstring, `--check` help).

## Requirements
- `REQ-001`: `--check --type {domain}` for a domain absent from `MANIFESTS_BY_DOMAIN` calls `parser.error(f"--type {domain} has no contract manifests")` (exit 2, message names the domain, no traceback).
- `REQ-002`: `check_drift` looks the domain up in `MANIFESTS_BY_DOMAIN` without raising, so `check_drift(["rag"])` returns a list.
- `REQ-003`: Existing behavior is preserved: `--check`, `--check --type deployment`, `--check --type agent_subpackages`, `--type rag --dry-run`, and `--manifests --type rag` keep their exit codes and messages; `--check` writes nothing; no `rag` entry is added to `MANIFESTS_BY_DOMAIN` or `DOMAIN_DOCS`.
- `REQ-004`: The new behavior is pinned by tests that fail without the fix: the CLI rejection (exit 2, domain named) and a direct `check_drift` call on an unmanifested domain.
- `REQ-005`: `tools/TOOL_DESCRIPTIONS.md` states which domains `--check` accepts (doc-backed, manifest-bound domains) and that a print-only domain such as `rag` is rejected.
- `REQ-006`: The tool's net size does not exceed 53657 B, so `check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no regression.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/generate_reference_table.py` | Add the `--check` guard in `main`, change the lookup in `check_drift` to a non-raising form, tighten the touched docstring/help text to stay size-neutral | `:1187` subscripts `MANIFESTS_BY_DOMAIN[domain]`; `main` (`:1302-1309`) holds the parser but `_run_check` (`:1233`) does not (checked in Step 3) | REQ-001, REQ-002, REQ-003, REQ-006; AC-1, AC-2, AC-3, AC-6 | `--check --type rag` raised `KeyError: 'rag'`; `rag` absent from `MANIFESTS_BY_DOMAIN` at `:535` (checked in Step 2) | `tests/tools/test_generate_reference_table.py`, `tests/tools/test_tool_cli_convention.py` | Verified |
| `tests/tools/test_generate_reference_table.py` | Add a direct `check_drift(["rag"])` pin in `TestCheckDrift` | `TestCheckDrift` (`:491`) covers only manifested domains | REQ-002, REQ-004; AC-2, AC-5 | Existing `check_drift` calls at `:445-528` use `deployment` only (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `tests/tools/test_tool_cli_convention.py` | Add the CLI pin: `main(["--check", "--type", "rag"])` exits 2 and names `rag` | The file already pins `main([])` exit 2 for this tool (`test_generate_reference_table_requires_type`, `:78`) (checked in Step 3) | REQ-001, REQ-004; AC-1, AC-5 | `capsys` plus `pytest.raises(SystemExit)` pattern at `:78-85` | `tests/tools/test_tool_cli_convention.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Update the `generate_reference_table.py` row (`:295`) to state which domains `--check` accepts | Row documents `--check` as optionally combined with `--type` without the print-only exception (checked in Step 3) | REQ-005; AC-4 | `tools/TOOL_DESCRIPTIONS.md:295` | `tools/check_tool_descriptions_sync.py` | Verified |

Rules: one row per file; paths in backticks; row order is implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_module_size_tools_baseline.txt` | Ceiling of 53657 B for the tool; only shrinks, MUST NOT be edited by this change | REQ-006 |
| `tools/_validation_gate_defs.py` | Gate mapping `generate_reference_table_check` must stay valid | REQ-003 |
| `rules/tool-gates.md` | Line 22 (size gate, baseline only shrinks) and line 45 (the `--check` gate command) | REQ-003, REQ-006 |

## Acceptance Criteria
- AC-1 (REQ-001): `uv run python tools/generate_reference_table.py --check --type rag` exits 2, stderr names `rag`, no traceback.
- AC-2 (REQ-002): `check_drift(["rag"])` returns a list without raising.
- AC-3 (REQ-003): exit codes and messages are unchanged before vs after for `--check` (0), `--check --type deployment` (0), `--check --type agent_subpackages` (0), `--type rag --dry-run` (0, RAG table printed), `--manifests --type rag` (2).
- AC-4 (REQ-005): the `tools/TOOL_DESCRIPTIONS.md` row states the accepted domains and the `rag` rejection; `uv run python tools/check_tool_descriptions_sync.py` passes.
- AC-5 (REQ-004): the two new tests fail before the fix (mutation: remove the guard, observe `KeyError`) and pass after it.
- AC-6 (REQ-006): `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no regression for the tool.

## Tests
- REQ-001, REQ-004: CLI pin in `tests/tools/test_tool_cli_convention.py`.
- REQ-002, REQ-004: direct pin in `tests/tools/test_generate_reference_table.py`.
- REQ-003: targeted run of both modules plus the before/after exit-code table in the report.
- REQ-006: tools size gate command.

## Documentation Impact
- `tools/TOOL_DESCRIPTIONS.md` (REQ-005) is the only documentation change. `rules/tool-gates.md` and `docs/*.md` are not changed: the gate command (`--check`, no `--type`) and the `--type rag` row are unaffected. Documentation target selection: `N/A` for `docs/` (tool contract is documented in `tools/TOOL_DESCRIPTIONS.md`).

## Assumptions
- `check_drift` returning `[]` for an unmanifested domain is acceptable because the parser guard is the user-facing rejection (the Issue's own recommendation); a future domain added to `DOMAIN_GENERATORS` before its manifest registration is rejected by the parser rather than silently reported.
- The guard lives in `main` because only `main` holds `parser` (`_run_check` takes `args` only), which avoids a signature change.
- Overlap judgment (Step 8b, compatible): `tools/TOOL_DESCRIPTIONS.md` is also a target of the memc006 and test001 Plans. They edit other rows of that table (the `check_docs_consistency.py` row and the `check_conftest_integrity.py` row); this Plan edits only the `generate_reference_table.py` row, so the three edits are disjoint and order-independent.
- Other print-only domains: `rag` is the only domain in `DOMAIN_GENERATORS` absent from `MANIFESTS_BY_DOMAIN` today (8 of 9 present; `agent_subpackages` is present with an empty tuple).
- Companion test rows (re-checked this cycle): `tools/check_plan_target_rows.py` reports 0 companion rows, so rows 2 and 3 each get their own procedure document. The rows' `Related Tests` cells repeat their own path, which the tool counts as a second namer; independently of that, `tools/append_plan_work_items.py` allows at most one companion per document, and row 1 has two test rows, so neither can be carried as a companion.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the guard plus lookup change can stay at or below 53657 B by tightening only the `check_drift` docstring and `--check` help text | Net bytes not measured; guard estimated at about 150-200 B, tightenable text about 250 B | Measure with `wc -c` after the edit; if still above 53657 B, stop and request a Plan amendment (an additional target row, scope change needing approval); do not raise the baseline | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/generate_reference_table.py` | Modify | Low: `main` and `check_drift` only; importers `tools/check_contract_drift.py`, `tools/_validation_gate_defs.py`, `tests/tools/test_generate_reference_table.py` (checked in Step 3) | 8 commits | High | not applicable (rsynced) |
| `tests/tools/test_generate_reference_table.py` | Modify | Low: one added test | 7 commits | High | not applicable (rsynced) |
| `tests/tools/test_tool_cli_convention.py` | Modify | Low: one added test | N/A: not in the 30-day log | N/A | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: one table row, read by `tools/check_tool_descriptions_sync.py` | 128 commits | High | not applicable (rsynced) |

## Design
- Findings recorded from Step 2 and Step 3 (all checked against source or by command): (1) the Issue's line numbers (`:1187`, `:419`, `:452`, `:535`, `:1252-1255`, `:1283-1299`) match; (2) the Issue's guard hint is refined: `agent_subpackages` has `MANIFESTS_BY_DOMAIN` entry `()` and `--check --type agent_subpackages` exits 0, so the guard MUST test `not in`, not emptiness; (3) the Issue's constraint "size limits stay satisfied" is binding, not incidental: the tool sits at its baseline ceiling (53657 B) and the baseline only shrinks.
- Change shape in `main`: when `args.check` and `args.type` is set and not in `MANIFESTS_BY_DOMAIN`, call `parser.error(f"--type {args.type} has no contract manifests")` before `_run_check`. In `check_drift`: `MANIFESTS_BY_DOMAIN.get(domain, ())`.
- Consumer scan (`tools/scan_change_consumers.py`): candidates are ADR citations of `TestCheckDrift::test_live_docs_have_no_drift` and the generated docs; none depends on the changed behavior. not affected: `docs/10_adr/*`, generated docs (their guarded blocks are produced by `--manifests`/`--type`, not by `--check`).
- Predictable fallout: tools size gate (addressed by REQ-006); `tools/TOOL_DESCRIPTIONS.md` sync (target row 4); `rules/tool-gates.md` rows unaffected; no tool added or removed.
- Import layer: no new import; no `.importlinter` contract concerns `tools/`.

## Implementation steps
1. **Phase 1: Guard and safe lookup**
   - [ ] Record the before exit codes of the five commands in AC-3 and the tool's byte size (REQ-003, REQ-006; `tools/generate_reference_table.py`)
   - [ ] Add the `--check` guard in `main` and the non-raising lookup in `check_drift`; tighten the touched docstring/help text so the file does not grow (REQ-001, REQ-002, REQ-006; `tools/generate_reference_table.py`)
2. **Phase 2: Pin the behavior**
   - [ ] Add the direct `check_drift(["rag"])` test (REQ-002, REQ-004; `tests/tools/test_generate_reference_table.py`)
   - [ ] Add the CLI exit-2 test (REQ-001, REQ-004; `tests/tools/test_tool_cli_convention.py`)
3. **Phase 3: Documentation**
   - [ ] Update the `generate_reference_table.py` row (REQ-005; `tools/TOOL_DESCRIPTIONS.md`)
4. **Phase 4: Verification (tools only; no deploy)**
   - [ ] Run the targeted tests, the mutation check, the five commands, the tools size gate, `uv run python tools/check_tool_descriptions_sync.py`, and `uv run python tools/run_validation_gates.py --full` (REQ-001 to REQ-006; `tools/generate_reference_table.py`). No `scripts/` or `config/` file changes, so no `skills/deploy/SKILL.md` hand-off is required.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/generate_reference_table.py` | Unit + CLI | `uv run pytest tests/tools/test_generate_reference_table.py tests/tools/test_tool_cli_convention.py -q` | all pass, new tests included |
| `tools/generate_reference_table.py` | Mutation | remove the guard, run the new CLI test | fails with `KeyError`, then restore |
| `tools/generate_reference_table.py` | Command | the five commands of AC-3 | codes unchanged except `--check --type rag` = 2 |
| `tools/generate_reference_table.py` | Size gate | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | no regression |
| `tools/TOOL_DESCRIPTIONS.md` | Sync check | `uv run python tools/check_tool_descriptions_sync.py` | pass |
| all targets | Full | `uv run python tools/run_validation_gates.py --full` | pass (ruff, mypy, bandit on `tools/generate_reference_table.py`, coverage per `rules/toolchain.md` section 7) |

Quality baseline (Step 5, recorded before the change): `radon cc` for the tool: `check_drift` B (7), `_run_check` A (5), `main` A (3), worst function `_config_ownership_entries` D (24) untouched; `vulture --min-confidence 80`: no findings (exit 0); `bandit` on the file: Low 0, Medium 0, High 0. diff-cover baseline not recorded: the coverage run covers `scripts/` only (`--cov=scripts`), and no `scripts/` file changes.

## Risks
- **Risk**: net growth of the tool above 53657 B fails the tools size gate → **Mitigation**: measure after the edit, offset only inside the touched definitions, and stop for a Plan amendment instead of raising the baseline (UNK-01).
- **Risk**: a guard keyed on empty manifests would reject `agent_subpackages` and change an exit-0 invocation → **Mitigation**: key on `not in MANIFESTS_BY_DOMAIN`; AC-3 pins `--check --type agent_subpackages` at 0.
- **Risk**: `check_drift` returning `[]` for an unknown domain hides a mis-registration → **Mitigation**: the parser guard rejects every unmanifested `--type` on the CLI path; the direct test documents the library behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Guard and safe lookup in `tools/generate_reference_table.py` | Completed | — | 20261210-213147 |  |
| 2 | Pin the behavior in the two test modules | Completed | — | 20261210-213147 |  |
| 3 | Update the `tools/TOOL_DESCRIPTIONS.md` row | Completed | — | 20261210-213147 |  |
| 4 | Verification (targeted tests, mutation, size gate, full gates) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-191817_01_tools_generate_reference_table.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261210-191817_02_tests_tools_test_generate_reference_table.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-191817_03_tests_tools_test_tool_cli_convention.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-191817_04_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-070304_ci002_reference-table-check-type-rag-keyerror.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-092043
- **Evidence revision**: 911065c79fdafe136e183dbd51b0d073e831f119
- **Related target files**: `tools/generate_reference_table.py`, `tests/tools/test_generate_reference_table.py`, `tests/tools/test_tool_cli_convention.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; `:1187` reproduction | `tools/generate_reference_table.py` | 1 | AC-1 | CLI pin, five-command table | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (CLI pin) | `tests/tools/test_tool_cli_convention.py` | 2 | AC-1, AC-5 | CLI pin | Explicit in issue |
| REQ-002 | Issue Implementation Intent | `tools/generate_reference_table.py` | 1 | AC-2 | direct pin | Explicit in issue |
| REQ-002 | Issue Required Changes (direct pin) | `tests/tools/test_generate_reference_table.py` | 2 | AC-2, AC-5 | direct pin | Explicit in issue |
| REQ-003 | Issue Acceptance Criteria; `agent_subpackages` probe | `tools/generate_reference_table.py` | 1, 4 | AC-3 | five-command table | Confirmed by repository evidence |
| REQ-004 | Issue Testing Expectations | `tests/tools/test_generate_reference_table.py` | 2 | AC-5 | mutation check | Explicit in issue |
| REQ-004 | Issue Testing Expectations | `tests/tools/test_tool_cli_convention.py` | 2 | AC-5 | mutation check | Explicit in issue |
| REQ-005 | Issue Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-4 | `tools/check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-006 | Issue Constraints; baseline entry at 53657 B | `tools/generate_reference_table.py` | 1, 4 | AC-6 | tools size gate | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-191817 -->
