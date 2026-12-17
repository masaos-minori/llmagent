## Goal

Align the rag/cicd server-catalog document's `Logs:` line with the placeholder form the other six server documents use, by rewriting `mcp_04_03:48` to name `rag-mcp.log` as `<log_dir>/rag-mcp.log` — the docs half of making the rag naming exception explicit (Plan `REQ-004`; Issue Documentation Impact).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 3 (new table test + docs). The code exception it must keep consistent with is procedure 07; the rule sentence it complements is procedure 17.

## Assumptions

- The verified current line at `2b554fe44` is the only `Logs:` line in `docs/22_mcp` without the `<log_dir>/` placeholder form (plan row 82 evidence; the placeholder precedents `mcp_04_01:83` and `mcp_04_04:48` verified verbatim), so this is a consistency edit, not a new convention.
- The filename itself does not change: `rag-mcp.log` is an operational fact and the edit only adopts the placeholder prefix (plan REQ-002; Design decision 4 no-rename).
- Only the `- Logs:` bullet's log-name token is edited; the same line's audit text (Layer1/Layer2/Layer3 description) stays byte-identical.

## Design decisions

- Placeholder form `<log_dir>/rag-mcp.log` (angle-bracket directory placeholder, as in `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` and `docs/22_mcp/mcp_04_04_mdq.md`) rather than the literal `/opt/llm/logs/` path: the docs convention keeps the log root configurable in prose, matching the `LLMAGENT_LOG_DIR` redirect reality (plan row 82 responsibility).
- No mention of `rag-pipeline-mcp` is added to this line: the document already identifies the server as the rag pipeline; the exception explanation belongs to the application-logs rule document (procedure 17), keeping one owner per fact.

## Alternatives considered

- Writing both names in this line (`rag-mcp.log` ... not `rag-pipeline-mcp.log`) — rejected: duplicates the exception clause procedure 17 owns and grows the catalog line; the plan's Documentation Impact assigns one placeholder-form edit here.
- Leaving the line untouched since it is "not wrong" — rejected: plan row 82 and REQ-004 name this exact edit; the divergence between docs naming forms is what let the code drift (`:59` vs `:338`) look normal.

## Implementation
### Target file
`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`

### Procedure
1. Locate the rag section's `- Logs:` bullet (verified `:48`).
2. Replace the bare `` `rag-mcp.log` `` token with the placeholder form, leaving the rest of the bullet byte-identical:

```text
- Logs: `<log_dir>/rag-mcp.log` in the log directory. Audit: Layer1 `tool_exec`, ...
```

3. Do not edit any other line of the document.

### Method
Before:

```text
- Logs: `rag-mcp.log` in the log directory.
```

After:

```text
- Logs: `<log_dir>/rag-mcp.log` in the log directory.
```

### Details

- The rest of the bullet (the audit-layer description continuing on the same line) is preserved verbatim — only the log-name token gains the placeholder prefix (Assumptions bullet 3).
- The edit makes this line consistent with procedure 17's exception clause and procedure 07's code comment: one naming fact, three explicit statements (plan REQ-004's three-site explicitness: code comment, catalog line, rule clause).

## Compatibility considerations

- Operator-facing log name unchanged; the docs checker suite treats this as a placeholder-token edit with no cross-link impact (plan Validation: docs gates per edited document).

## Security considerations

N/A: documentation wording only.

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- After the edit (this file): `rg -n "Logs: " docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` shows the `<log_dir>/rag-mcp.log` form (plan AC-3 shape); the four docs checkers reported by `uv run python tools/run_validation_gates.py` for this document stay green (batch run after procedure 15).
- Batch gate: the single `uv run python tools/run_validation_gates.py --full` run at the end of the release unit is green (plan AC-3, AC-5).

## Completion criteria

- The document's rag `Logs:` line names `<log_dir>/rag-mcp.log` in the placeholder form, and the file's diff touches only that line (plan row 82).
- `rag-mcp.log` remains the only rag log filename named anywhere in `docs/22_mcp` (no rename introduced by this plan, plan AC-2).

## Out of Scope

- The application-logs rule clause in `docs/22_mcp/mcp_06_05_reading-audit-logs.md` (procedure 17).
- The code-side exception constant and comment (procedure 07).
- The six server documents already using the placeholder form (plan Reference Files: unchanged).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the placeholder-form edit per Procedure/Method/Details | Completed | 20261218-073500 | 20261218-073559 | Plan step 3 Files: docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md (documentation-only Step 4 member) documentation-only member: single documented edit applied |
| 2 | Run this file's grep gate per Validation plan | Completed | — | 20261218-073559 | docs gates: check_docs_quality Pass; check_docs_structure (both files) Pass; check_docs_content_policy: 1 pre-existing warning in docs/21_rag (untouched by this batch); check_docs_consistency --domain mcp Pass; check_docs_japanese Pass |
| 3 | Docs gates covered by the batch `run_validation_gates.py --full` run after procedure 15 | Completed | 20261218-073559 | 20261218-075436 | Batch mode: single full-suite run at end of the release unit closes at end-of-unit run end-of-unit: full suite 19915 passed / 1 skipped / 0 failed; coverage xml + diff-cover 92% >= 90 Pass; run_validation_gates.py --full all Pass (mypy 720 files, ruff, lint-imports 10 kept, bandit -ll, taxonomy, pre-commit, reference-drift, cited-adr-tests); 3 baseline diffs empty |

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
- **Requirement ID**: `REQ-004` (rag exception explicit: `<log_dir>/rag-mcp.log` placeholder form at the catalog `Logs:` line)
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-000423
- **Related target files**: `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`
