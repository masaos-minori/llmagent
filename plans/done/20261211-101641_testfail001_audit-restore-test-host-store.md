## Goal
- Make `test_restore_refused_before_opening_a_store_that_does_not_exist` independent of the host's production audit store by sandboxing the store path, so it passes on a host where `/opt/llm/db/audit.sqlite` exists and where it does not.

## Priority
Medium

## Scope
- **In-Scope**: write a `writer.toml` into the test's sandbox directory whose `store_path` is a non-existent file under that directory; keep every assertion; check the other tests of the module for the same dependence on the default store path.
- **Out-of-Scope**: the refusal order or messages of the restore command and any file under `scripts/`; cleaning or moving the production store; the mdq flaky-test Issue's target (testfail002).
- **Dependencies**: N/A: none. No open Issue or Plan targets this test file.

## Background
- The test sets `SOCKET_ENV_VAR` and `CONFIG_ENV_VAR` (to `workdir / "writer.toml"`, a file it never writes), replaces `AuditStore` with a stand-in, calls `mod.main(["restore", "--backup-id", "job-1"])`, and expects `EXIT_REFUSED`, "recreates" in stderr, and no store opened (`tests/audit_store/test_maintenance_cli.py` lines 517-535).
- `resolve_config()` returns `WriterConfig()` defaults when the configuration file is absent (`scripts/audit_store/maintenance_cli.py` lines 87-92); the default `store_path` is `DEFAULT_STORE_PATH` (`/opt/llm/db/audit.sqlite`, `scripts/audit_store/writer_config.py`). The pre-open check `if not store_path.is_file()` (`maintenance_cli.py` lines 203-206) raises the "recreates" refusal only when that path is absent.
- On this host the file existed (installed 2026-12-09), so the command proceeded to `validate_candidate` and refused with `manifest for generation 'job-1' is missing or unreadable` (`scripts/audit_store/maintenance_restore.py` lines 85-89). The test failed alone, with `-p no:randomly`, and on a clean `HEAD` worktree (observed in Step 2). Re-measured 20261212: `/opt/llm/db/` no longer holds `audit.sqlite`, so the test currently passes here while the host dependence remains in the code (the test writes no `writer.toml`, so `resolve_config` returns the defaults); the fix still applies to every host where the production store exists or is later recreated.
- The sibling restore tests already write `writer.toml` with a sandboxed `store_path` (lines 547-551 and 571-574), and `test_no_configuration_file_leaves_the_writer_default` (line 469) tests defaults only, without a store, so only the one test depends on the host.

## Problem
The full test suite is red on any host where the Audit Writer is installed, for a reason unrelated to the code under test, and it leaves the missing-store refusal unverified there.

## Reason for Change
A test must give the same result for the same code on every host. The failure appeared in the 2026-12-11 full run (19116 passed, 2 failed) and is indistinguishable from a regression of the refusal order.

## Implementation Intent
Give the test the same sandbox configuration its siblings use: write `writer.toml` with a `store_path` that does not exist under `workdir`, keep the environment variable, and leave the assertions unchanged.

## Requirements
- `REQ-001`: The test MUST resolve its store path inside the sandbox (`workdir`) through a written `writer.toml`, so its result does not depend on `/opt/llm`.
- `REQ-002`: The assertions (`EXIT_REFUSED`, "recreates" in stderr, `opened == []`) MUST NOT change, and the test MUST still fail when the missing-store refusal becomes unreachable.
- `REQ-003`: No file under `scripts/` changes and nothing under `/opt/llm` is read, opened, or written by the test.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/audit_store/test_maintenance_cli.py` | Write a sandbox `writer.toml` (`store_path` under `workdir`, not created) in `test_restore_refused_before_opening_a_store_that_does_not_exist` | The test resolves the default production store path and fails where it exists | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | Lines 517-535 of the test; `resolve_config` and the pre-open check in `scripts/audit_store/maintenance_cli.py`; siblings at lines 547-551 and 571-574 (checked in Step 2) | `tests/audit_store/test_maintenance_cli.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/maintenance_cli.py` | `resolve_config` and the pre-open store check the test exercises | REQ-001, REQ-002 |
| `scripts/audit_store/writer_config.py` | Defines `DEFAULT_STORE_PATH` and the `store_path` key | REQ-001 |
| `scripts/audit_store/maintenance_restore.py` | Holds the manifest refusal the test reaches on a host with a store | REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001): the test passes on a host where `/opt/llm/db/audit.sqlite` exists (this host) and on a host where it does not.
- AC-2 (REQ-002): `uv run pytest tests/audit_store/test_maintenance_cli.py -q` passes (36 tests), and swapping the pre-open checks makes this test fail.
- AC-3 (REQ-003): the test touches only `workdir`; `git diff --stat` shows only the test file.

## Tests
- `REQ-001`, `REQ-002`: run the module with the default store present on this host.
- Mutation check: move the `store_path.is_file()` refusal after the manifest validation (or make it unreachable) and confirm this test fails.
- `uv run ruff check` and `uv run ruff format --check` on the file.

## Documentation Impact
N/A: test-only change; no `docs/*.md` requires updating.

## Assumptions
- Writing only `store_path` into `writer.toml` is enough: the other keys fall back to defaults, as in the sibling tests at lines 547-551.
- The refusal text "recreates" is produced only by the missing-store check (`maintenance_cli.py` line 205), so the assertion keeps its meaning.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether other tests under `tests/audit_store/` resolve `WriterConfig` defaults without a sandboxed path | Only `test_maintenance_cli.py` was searched | Out of this Plan's scope; a follow-up Issue if the full run shows another host-dependent failure | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/audit_store/test_maintenance_cli.py` | Modify | Low: one test in one module | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A (1 file, no interface, no schema), decided in Step 3. Python quality baseline: `N/A: no Python target under scripts/ or tools/`.
- Change sketch: before setting the environment, write `workdir / "writer.toml"` with `store_path = "<workdir>/absent.sqlite"` (the sibling tests use the same `store_path = "..."` line), leaving the file unwritten. No other test changes.
- Consumer scan and predictable fallout: no symbol, tool, instruction file, or count changes — not affected.

## Implementation steps
1. **Phase 1: Sandbox the store path**
   - [ ] Write the sandbox `writer.toml` in the test and run the module on this host (REQ-001, REQ-002, REQ-003; `tests/audit_store/test_maintenance_cli.py`)
2. **Phase 2: Verification**
   - [ ] Run the mutation check, ruff, and `uv run python tools/run_validation_gates.py` (REQ-002; `tests/audit_store/test_maintenance_cli.py`). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/audit_store/test_maintenance_cli.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_cli.py -q` | 36 passed with the production store present |
| `tests/audit_store/test_maintenance_cli.py` | Mutation check | Make the missing-store refusal unreachable, run the test, restore | The test fails |

## Risks
- **Risk**: the sandboxed `store_path` makes the test pass for the wrong reason → **Mitigation**: the assertion on "recreates" is produced only by the missing-store refusal, and the mutation check proves it.
- **Risk**: another host-dependent test exists elsewhere in `tests/audit_store/` → **Mitigation**: out of scope; recorded as UNK-01.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Sandbox the store path in the test | Completed | 20261212-210419 | 20261212-210419 | sandbox writer.toml with store_path workdir/absent.sqlite (never created); module 36 passed -p no:randomly |
| 2 | Mutation check, lint, and validation gates | Completed | 20261212-210419 | 20261212-210419 | mutation check confirmed (refusal made unreachable in maintenance_cli.py, test failed, script restored); ruff clean; fast validation gates Pass; tests/audit_store 520 passed; baseline quality gate 21 failed / 19417 passed (baseline-registered reds only) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-100603_testfail001_audit-restore-test-host-store.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-101641
- **Evidence revision**: 4d4c0bdf526d7910dfcf1b7c123af983fdfff19c
- **Related target files**: `tests/audit_store/test_maintenance_cli.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background | `tests/audit_store/test_maintenance_cli.py` | 1, 2 | AC-1, AC-2, AC-3 | Module run; delay or host check | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (keep assertions); Acceptance Criteria | `tests/audit_store/test_maintenance_cli.py` | 1, 2 | AC-1, AC-2, AC-3 | Mutation or module run | Explicit in issue |
| REQ-003 | Issue Constraints | `tests/audit_store/test_maintenance_cli.py` | 1, 2 | AC-1, AC-2, AC-3 | `git diff --stat`; validation gates | Explicit in issue |
