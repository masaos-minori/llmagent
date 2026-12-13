## Goal
Create the one public command that replaces the three runners: procedure paths or a Plan selector, with `--only`, `--quiet`, and `--gates`, and exit codes 0, 1, and 2 (`REQ-003`; `REQ-007` the behavior compared in the parity evidence).

## Scope
**Release unit**: retire-and-inventory

- In scope: `tools/check_procedures.py` only. Source: the frozen Plan `plans/20261213-095612_procchk001_unify-procedure-check-runners.md`.

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and reports `ready` from `tools/compute_plan_dependency_order.py`. Its evidence was re-verified in full in plan-to-implementation-procedure Step 3a (the `Evidence revision` line could not be parsed by `tools/check_evidence_freshness.py`): every cited line and symbol resolved, except the two corrections below.
- Corrections made to the Plan in Step 3a: (1) the size baseline row of `tools/detect_stale_references.py` is now 40812 B, equal to its size (`sizebase001` tightened it), so the file still cannot grow; (2) Phase 1 is not independently validatable, because a new tool file without a `tools/TOOL_DESCRIPTIONS.md` row fails `tools/check_tool_descriptions_sync.py` (probed with a throwaway file, then removed), so the release unit now covers Phases 1, 2, and 3 and every procedure of this Plan carries the unit name.
- Overlap judgment for `tools/TOOL_DESCRIPTIONS.md` and `tools/check_tool_descriptions_sync.py`: compatible with the frozen Plans `citetool001` (deletes three other rows, leaves `WEAK_VERB_TOOLS` unchanged), `toolinv001` (excludes this Plan's three runners, removes 15 other rows, leaves `WEAK_VERB_TOOLS` unchanged), and `adrpres001` (edits only the `check_adr_preservation.py` rows). The one shared write is the pinned weak-verb prose count: every implementer re-reads `len(WEAK_VERB_TOOLS)` before editing that line.
- The seq order follows the frozen table, so the test module (seq 04) comes after the code rows. The red-first intent of Plan Phase 1 is met as follows: the citation map entry (seq 02) is kept only after a manual equivalence run, and the permanent equivalence test lands in seq 04.
- The command is additive until seq 05-07 delete the old names; it must not import or call the old runners.

## Design decisions
- Subprocess use is limited to the `--gates` call with a fixed argv.

## Alternatives considered
N/A: the Plan's decisions D1-D5 fix the design.

## Implementation
### Target file
`tools/check_procedures.py` (new)

### Procedure
1. Create the CLI module with a docstring that gives usage and exit codes (0 no findings, 1 any finding, 2 usage or environment error), `main(argv)` returning an int, and the standard `SystemExit` entry.
2. Parse arguments: zero or more procedure paths; `--plan PLAN` with optional `--pattern GLOB`; `--only` limited to the names in `CHECK_NAMES` (new, from seq 01); `--quiet`; `--gates`. Paths and `--plan` are alternatives: neither, or both, is a usage error (exit 2).
3. Resolve the documents: explicit paths, or `select_documents` (new, from seq 01) for a Plan; a missing file, an unreadable Plan, or a `SelectionError` prints a message to standard error and returns 2.
4. For each document call `check_document` and print `format_results`; any non-zero check counts as a finding (return 1).
5. With `--gates`, after all checks, run `tools/run_validation_gates.py` once as a subprocess with the repository interpreter, print its output, and count a non-zero exit as a finding, exactly as `run_procedure_cycle_checks.py` does today (decision D5); keep its `# nosec` justification (fixed argv, no shell, output captured).

### Method
The CLI owns only argument parsing, document resolution, printing, exit-code computation, and the `--gates` subprocess; all check logic stays in the helper (decision `D4`). Import the helper after the `sys.path` guard.

### Details
- Output format and `--quiet` semantics are Plan decision `D2`; the intentional deviations from the retired runners (batch `clean:` line, per-document stale summary) are listed in the parity record of Plan Phase 2.
- The command name uses the allowed verb `check`, so `WEAK_VERB_TOOLS` needs no entry.
- Keep the file small and typed; do not import any checker module directly.

## Compatibility considerations
N/A: a new command; the retired names keep working until seq 05-07.

## Security considerations
N/A: no secret or network access; subprocess use, where present, follows the fixed-argv convention.

## Rollback considerations
N/A: delete the new file or revert the commit.

## Validation plan
- `uv run ruff format --check` and `uv run ruff check` on the file; `uv run mypy --no-namespace-packages` over the file with `tools`; `uv run bandit -c pyproject.toml` on the file.
- Manual smoke run on live content: `uv run python tools/check_procedures.py implementations/*.md --quiet` and `uv run python tools/check_procedures.py --plan <a Plan with several procedures>`: exit code and findings match what the three runners report (Plan Phase 2).
- `uv run python tools/run_validation_gates.py` (fast mode): every gate for the changed file passes, except that `check_tool_descriptions_sync` may report the new tool undocumented until procedure 09 of the same release unit lands (not a failure of this procedure).

## Completion criteria
- `tools/check_procedures.py` exists, implements the contract above, and passes the static checks.
- The two smoke runs complete with the expected exit codes on live content.

## Out of Scope
- Deleting the old runners (seq 05-07).
- The inventory rows (seq 09).
- Editing any skill workflow to call the new command (a follow-up of the Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tools/check_procedures.py` per Procedure | Completed | 20261213-115455 | 20261213-115656 | Step 2 clean; baseline: files of members 01-02 modified; member 3 of 9 Files: tools/check_procedures.py (new). Smoke runs: paths --quiet (exit 1 with the own-target note), --plan --only --quiet, no-args and missing-file exit 2, empty selection exit 0 Fix during member 04: main now passes REPO_ROOT to select_documents and check_document (found by the tests) |
| 2 | Run the static checks, the smoke runs, and gates per Validation plan | Completed | 20261213-115521 | — | ruff, mypy, bandit pass; smoke runs done; row stays In Progress until the end-of-unit run Phase 2 parity (REQ-007), run at HEAD dac2270bc in a temporary worktree against 18 open procedure documents: the three old runners gave 54 per-check results, all exit 0 (check_procedure_batch, run_procedure_cycle_checks) and OK for the stale summary; tools/check_procedures.py gave clean for all 18 (same pass-or-fail). Intentional output changes: (1) check_procedure_batch exited 1 and never printed clean even when every checker exited 0, because it printed any non-empty checker output as a finding; the new command exits 0 and prints clean; (2) the stale runner's per-document OK/FINDINGS summary is replaced by the per-check lines; (3) a Plan with no open documents prints a note and exits 0, as the stale runner did. Coverage of the new files from their tests: 97% (tools/_procedure_checks.py 66 stmts, tools/check_procedures.py 58) Full suite at unit end - 19517 passed and 5 failed (4 baseline plus test_check_repo_path_equivalence, which passes alone - a load-dependent flake unrelated to tools/). diff-cover reports no lines with coverage information because --cov=scripts excludes tools/ (own coverage 97 percent measured earlier). |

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
- **Requirement ID**: `REQ-003`, `REQ-007`
- **Source issue**: issues/20261212-130111_procchk001_unify-procedure-check-runners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-095612_procchk001_unify-procedure-check-runners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-114839
- **Related target files**: `tools/check_procedures.py`
