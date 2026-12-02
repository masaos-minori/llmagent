# cleanup(shell-mcp): replace obsolete tests and remove stale implementation-history documentation

## Priority
Low

## Summary
After the policy, outcome, audit, preview, and readiness changes land, replace the tests that preserve superseded unsafe behavior with fail-closed contract tests, remove duplicate or unused shell code, and make the current shell documentation, docstrings, and configuration comments describe only the current specification, fixing generated documentation at its source. Work package 6 of 6 of the Shell MCP consolidation.

## Background
Evidence (Explicit in code and tests, verified against master on 2026-12-02):
- Tests intentionally preserve behavior that issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md and its siblings supersede: uncontracted command pass-through (`tests/mcp_servers/shell/test_shell_command_arg_contract.py`, section "uncontracted commands pass through"), a request-level `PATH` override case (`test_shell_command_env.py`), the empty-allowlist pass-through recorded in `test_shell_mcp_service.py`, and the raw audit fields and dedicated audit-file behavior covered by the shell endpoint and service tests.
- Two timeout-kill code paths coexist: a public unconditional-SIGKILL method and a private policy-aware method on `SubprocessRunner`, plus a `ShellService` wrapper that delegates to the public one. Whether any caller still needs the unconditional variant is not established (Needs confirmation).
- Internal requirement and acceptance identifiers still appear in shell source comments (for example a docstring in `shell_server.py` that cites an acceptance ID), and similar plan or provenance markers exist in tests and configuration comments (the exact set must be found by search).
- Shell documentation source lives in `docs/22_mcp/` (the file covering File write, File delete, and Shell is `mcp_04_02_file-write-file-delete-shell.md`); the MCP aggregate document and generated references are produced by generators.
- Related archived cleanups: `issues/done/20260816-160000_shell_subprocess_runner_dead_code_cleanup.md` and `issues/done/20260816-160000_shell_server_shutil_import_hoist.md` (re-verify what remains).

## Problem
After the earlier work packages, existing tests would require unsafe or superseded behavior and would block the new contract. The implementation retains duplicate timeout helpers and possibly unused constructor state. Source comments, configuration comments, tests, and current documentation carry internal requirement identifiers, plan names, migration narratives, dates, and resolved alternatives that do not define the current contract, which `skills/DESIGN.md` forbids in current-specification documentation.

## Reason for Change
Cleanup is safe only after the behavior it removes has been replaced, so it runs last. Priority Low: no new capability and no independent risk; it prevents stale tests and documents from contradicting the final contract.

## Implementation Intent
- Tests enforce only the current specification; unsafe characterization tests are replaced, not deleted without a replacement.
- Remove code only after caller analysis shows it unused.
- Documentation, docstrings, and comments state the current contract; generated documents are corrected at their source (manifest, generator, schema, or source docstring) and regenerated.

## Target Files or Areas
- `tests/mcp_servers/shell/`
- `scripts/mcp_servers/shell/subprocess_runner.py`, `shell_service.py`, `shell_server.py`
- Source Markdown under `docs/22_mcp/` (shell sections)
- MCP aggregate-document generator, generated-reference manifests and tests, Markdown lint and internal-link configuration, and the current-specification-only checker (locations `Unknown` until located by search)

## Required Changes
- Replace unsafe characterization tests with fail-closed contract tests; remove obsolete audit-file tests.
- Remove duplicate or unused timeout helpers and unused constructor state after caller analysis.
- Remove internal requirement and acceptance identifiers, plan names, migration narratives, dates, and resolved alternatives from current documentation, docstrings, and configuration comments.
- Preserve current schema versions, stable error codes, state names, and approved ADR invariants.
- Update source documentation under `docs/22_mcp/`; fix generated documentation through manifests and generators.
- Run Markdown lint, internal-link checks, current-specification-only checks, and generated-document drift checks.
- Link the separate shared Runtime Tool Registry diagnostics issue that affects `status="production"` (see Unresolved Questions).
- Verify that no removed shell setting, audit file, or unsafe behavior remains in current guides or examples.

## Constraints
- Do not hand-edit generated documentation.
- Remove obsolete content rather than relocating a migration narrative into another current document.
- No behavior change beyond removing dead code proven unused.
- Documentation is written in English (`skills/DESIGN.md`).

## Acceptance Criteria
- No test requires unsafe or superseded behavior.
- Duplicate or unused helpers are removed.
- Current documentation contains no implementation-history narrative or internal requirement identifiers.
- Removed settings and audit files are absent from current guides and examples.
- Generated documentation is updated from its source, and Markdown, link, and generated-reference checks pass.

## Testing Expectations
- Run the shell test directory, the full validation sequence in `rules/toolchain.md`, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_consistency.py` for the touched domains, and a search for the removed names before and after.
- A caller-analysis note (search results) for every removed helper.

## Documentation Impact
This issue is the documentation synchronization for the shell tool: current-specification-only wording, stable error codes, outcome vocabulary, the single audit path, preview semantics, and the sandbox and readiness contract, with generated references regenerated from source.

## Out of Scope
- New shell capabilities, policy changes, or audit changes (earlier work packages).
- Documentation outside the shell sections, except where a generated reference requires regeneration.
- The shared Runtime Tool Registry diagnostics and MCP-wide dedup issues themselves.

## Dependencies
- Depends on issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md, issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md, issues/20261202-145117_shellmcp003_shell-audit-writer-events.md, issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md, and issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md.
- Overlaps `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md` (removal of `audit_log_path` and audit-file instructions) and `issues/20261201-180802_editdocs004_docs-editorial-cleanup.md`; re-run the search across `docs/` at execution time instead of assuming their results.

## Unresolved Questions
- 不明: the separate Runtime Tool Registry diagnostics issue (a status such as `production` treated as a disabled reason) and the MCP-wide dedup re-dispatch issue were not found in `issues/` or `issues/done/` by search; they are described only in the source note. They must be filed separately, with evidence, before this issue can link them.
- 不明: whether the unconditional-kill method on the runner has any caller besides the `ShellService` wrapper.
- 不明: the full set of internal identifiers and plan names in shell comments and tests (enumerate by search before editing).
- 不明: which module generates the shell sections of the MCP aggregate document.

## AI Implementation Instruction
- Remove only what caller analysis proves unused; keep every approved invariant and stable code.
- Fix generated output at its source and regenerate; never patch generated files by hand.
- Stop and report if an earlier work package has not landed, because the replacement tests would not pass.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-145120
- **Related target files**: `tests/mcp_servers/shell/`, `scripts/mcp_servers/shell/subprocess_runner.py`, `scripts/mcp_servers/shell/shell_service.py`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
