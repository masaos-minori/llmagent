## Goal

Keep the application-logs rule sentence in `mcp_06_05:55` exact after the rag exception is made explicit in code, by adding one exception clause to the rule that today states every server log as `<log_dir>/<server>-mcp.log` — the second docs half of Plan `REQ-004` (Issue Documentation Impact, Implementation Intent bullet 4).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 3 (new table test + docs). The code exception this clause documents is procedure 07; the catalog line aligned with it is procedure 16.

## Assumptions

- The verified current paragraph at `2b554fe44` states the rule as "A server's application log (`<log_dir>/<server>-mcp.log`) and the Agent's `agent.log` are operational logs..." followed by the audit-exclusion sentence; the exception clause is appended inside the same paragraph block after the audit-exclusion sentence, keeping the section's two-sentence rule text byte-identical ahead of it (plan row 83 evidence "verified verbatim").
- The clause documents, not resolves, the exception: the rag server's identity is `rag-pipeline-mcp` and its log file is `rag-mcp.log`, pinned by procedure 15's rag row and procedure 07's code comment (plan Design decision 4: no rename).
- Exactly one exception exists today: the eleven filenames in plan REQ-002 show every other server matches `<server>-mcp.log`, and `web-search-mcp.log`'s two-module sharing is not a naming exception (same `<server>` stem, one constant after procedures 11-13).

## Design decisions

- One appended sentence naming both spellings ("its log is `<log_dir>/rag-mcp.log`, not `<log_dir>/rag-pipeline-mcp.log`") rather than weakening the rule to "usually": the rule stays exact for the nine conforming servers and the exception becomes a named fact a future reader can grep (plan REQ-004 "one exception clause").
- Placement in the application-logs section (the rule's home) rather than duplicating prose in the catalog document (procedure 16 stays a placeholder-form edit): one owner per fact (plan Documentation Impact division).

## Alternatives considered

- Rewriting the rule as "`<log_dir>/<server>-mcp.log` except where a historical name is kept" — rejected: vaguer than naming the single exception, and the plan's Documentation Impact names one clause for rag specifically.
- Documenting the exception only in `mcp_04_03` (procedure 16) — rejected: that line names the filename but never states the naming rule, so the drift it encodes would stay invisible to readers of the rule document.

## Implementation
### Target file
`docs/22_mcp/mcp_06_05_reading-audit-logs.md`

### Procedure
1. Locate the Application logs section's rule paragraph (verified `:55`).
2. Append one exception sentence after the paragraph's audit-exclusion sentence, keeping the existing sentences byte-identical:

```text
The rag pipeline server is the single naming exception: its log file is
`<log_dir>/rag-mcp.log`, not `<log_dir>/rag-pipeline-mcp.log`.
```

3. Do not edit any other line of the document.

### Method
Before (paragraph tail):

```text
An audit record is not written to any application log, so a log file is never the source for audit evidence.
```

After (same paragraph, one appended sentence):

```text
An audit record is not written to any application log, so a log file is never the source for audit evidence. The rag pipeline server is the single naming exception: its log file is `<log_dir>/rag-mcp.log`, not `<log_dir>/rag-pipeline-mcp.log`.
```

### Details

- The three REQ-004 statements stay mutually consistent: procedure 07's code comment records the historical name, procedure 16's catalog line names the file in placeholder form, and this clause owns the rule-plus-exception sentence (plan Design decision 4, Implementation Intent bullet 4).
- Wording avoids claiming the file is "wrong": the clause names the exception as a fact, matching the no-rename decision operators depend on (plan Constraints bullet 1: the eleven filenames are operational facts).

## Compatibility considerations

- No command, port, or filename text elsewhere in the document changes; only this paragraph grows (plan row 83).

## Security considerations

N/A: documentation wording only.

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- After the edit (this file): `rg -n "naming exception" docs/22_mcp/mcp_06_05_reading-audit-logs.md` reports the new clause once; the rule sentence itself is unchanged in `git diff` (only an appended sentence appears) (plan AC-3 shape).
- Batch gate: the four docs checkers for this document and the single `uv run python tools/run_validation_gates.py --full` run at the end of the release unit are green (plan AC-3, AC-5).

## Completion criteria

- The Application logs paragraph states the naming rule plus the single named rag exception, and the file's diff touches only that paragraph (plan row 83).
- `docs/22_mcp` now names `rag-mcp.log` in placeholder form in both the catalog and the rule document, consistent with the code constants (plan REQ-004).

## Out of Scope

- The catalog `Logs:` line edit (procedure 16) and the code comment (procedure 07).
- The table test (procedure 15).
- Any `skills/` document that mentions `file-mcp.log` (plan Reference Files row: stale example recorded as UNK-04, untouched).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the exception-clause edit per Procedure/Method/Details | Completed | 20261218-073530 | 20261218-073559 | Plan step 3 Files: docs/22_mcp/mcp_06_05_reading-audit-logs.md (documentation-only Step 4 member) documentation-only member: single documented edit applied |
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
- **Requirement ID**: `REQ-004` (rag exception explicit: one exception clause at the application-logs rule)
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-000423
- **Related target files**: `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
