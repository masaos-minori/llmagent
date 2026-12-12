# Procedure 20261212-205331_01 — `tests/audit_store/test_maintenance_cli.py`

Plan: `plans/done/20261211-101641_testfail001_audit-restore-test-host-store.md` (table row 1)

## Goal

Make `test_restore_refused_before_opening_a_store_that_does_not_exist` (class `TestOfflineRestore`)
independent of the host's production audit store by writing a sandbox `writer.toml` whose
`store_path` is a non-existent file under `workdir` (REQ-001 to REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

Modifies only that one test method. Every assertion, the sibling tests (stale-sidecar at
lines 536-561, activation-order at line 563), and `test_no_configuration_file_leaves_the_writer_default`
are unchanged. No file under `scripts/` changes.

## Assumptions
- Verified 20261212: the module currently runs 36 passed on this host because `/opt/llm/db/audit.sqlite`
  is absent; the host dependence (`CONFIG_ENV_VAR` points at a `writer.toml` that is never written,
  so `resolve_config()` falls back to `WriterConfig()` and `DEFAULT_STORE_PATH`) is still present
  in the code and fails wherever that file exists.
- Writing only `store_path` is enough; the other keys default, exactly as the sibling tests do
  (`store_path = "<workdir>/audit.sqlite"` written with the file created; here the file stays unwritten).

## Design decisions
- Sandbox path `workdir / "absent.sqlite"`, never created: the pre-open check
  `if not store_path.is_file()` then raises the "recreates" refusal (`maintenance_cli.py` lines
  203-206) on every host.
- The assertion trio (`EXIT_REFUSED`, "recreates" in stderr, `opened == []`) stays byte-identical
  (REQ-002).

## Alternatives considered
- Skipping or marking the test: rejected — the fix is the same sandbox the sibling tests already use.
- Reading the default path and skipping when present: rejected — REQ-001 requires resolution
  inside the sandbox; a host probe would keep the nondeterminism.

## Implementation
### Target file
`tests/audit_store/test_maintenance_cli.py`

### Procedure
1. In `test_restore_refused_before_opening_a_store_that_does_not_exist`, after
   `monkeypatch.setenv(mod.CONFIG_ENV_VAR, str(workdir / "writer.toml"))`, add:
   `absent_store = workdir / "absent.sqlite"` and
   `(workdir / "writer.toml").write_text(f'store_path = "{absent_store}"\n')`
   (do not create `absent_store`).
2. Leave the rest of the method unchanged.

### Method
- Follow the sibling stale-sidecar test's config-writing pattern, minus the `store_path.touch()`.

### Details
- N/A: covered by Procedure.

## Compatibility considerations
- The test module is shared with unimplemented plans audout002/audout003/auditack001; the added
  two lines touch only this method, so overlap risk is limited to file-level merge adjacency.

## Security considerations
- N/A: test-only change; the test must not read, open, or write anything under `/opt/llm` (REQ-003).

## Rollback considerations
- Revert the commit; the test returns to its host-dependent form.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/audit_store/test_maintenance_cli.py -q -p no:randomly` | 36 passed |
| 2 | Mutation check: temporarily make the missing-store refusal unreachable in `scripts/audit_store/maintenance_cli.py` (revert after) | this test fails |
| 3 | `uv run ruff check tests/audit_store/test_maintenance_cli.py`; `uv run ruff format --check tests/audit_store/test_maintenance_cli.py` | clean |
| 4 | `git add -N` new files, then `uv run python tools/run_validation_gates.py` | applicable gates Pass |

## Step notes
- 20261212: implemented; see commit record for measured outcomes.
