## Goal

Correct the two `tools/TOOL_DESCRIPTIONS.md` rows that describe `tools/check_plan_citations.py` so the
inventory states what the tool accepts and reports after Plan row 1 lands: a Plan or Issue document as the
operand, the accepted citation extensions, and both out-of-range finding classes (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

Modifies only `tools/TOOL_DESCRIPTIONS.md`, the two existing rows for this tool: the `Index` row at
`tools/TOOL_DESCRIPTIONS.md:158` (Work item group) and the Work Items detail row at
`tools/TOOL_DESCRIPTIONS.md:402` (the number recorded when the procedure was written was one lower; an unrelated row was added above it). No new row is added and no other tool's row is touched.

## Assumptions
- The tool is already inventoried, so `tools/check_tool_descriptions_sync.py` passes before and after this
  row; its coverage rule triggers on a `tools/` file being added or removed (`rules/tool-gates.md`), not on
  a behavior-text edit (verified against `tools/check_tool_descriptions_sync.py:2`, `:139-143`).
- The wording must follow the landed tool, not the Plan's draft wording: row 1 owns the finding labels, and
  this row describes them (`PAST END` is the label row 1's Method proposes).

## Design decisions
- Edit both rows in place rather than merge or split them: the `Index` table is the lookup surface
  `tools/find_tool.py` searches, and the Work Items table carries the operand and command form, so both
  must agree on the same three facts (operand kinds, extension list, finding classes).
- Name the extension list in the detail row only; the `Index` row states the accepted kinds in one clause,
  keeping the row readable for lookup (Plan REQ-003 "state the accepted document kinds").

## Alternatives considered
- Leave the rows and rely on the module docstring: rejected — `tools/TOOL_DESCRIPTIONS.md` is `tools/`'s
  inventory doc and the lookup surface for `tools/find_tool.py`; a row whose operand cell reads "one Plan
  file under plans/" understates the tool the Issue asks operators to run on an Issue.
- Add a third row describing an "Issue citation mode": rejected — the tool has one mode and one command; a
  second row would imply a subcommand that does not exist.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Rewrite the behavior cell of the Index-table row for this tool (`tools/TOOL_DESCRIPTIONS.md:158`).
2. Rewrite the Work Items detail row's operand cell and behavior cell (`tools/TOOL_DESCRIPTIONS.md:402`).
3. Leave every other row, column, and the table headers byte-identical.

### Method
- `Index` row cell (row 158), proposed text: `Read-only: prints the source lines a Plan or Issue document
  cites (\`path:LINE\` or \`path:LINE-LINE\`); a citation path must end in one of \`py\`, \`json\`, \`toml\`,
  \`md\`, \`yaml\`, \`sql\`, \`sh\`, \`yml\`, \`txt\`; names a cited path that does not exist, a start line past
  EOF, or a range whose end is past EOF as a finding; cited paths resolve against the repository root
  (\`--root\`); exit 1 on any finding, 0 otherwise, 2 usage or environment error`
- Detail row (row 402): operand cell `one Plan or Issue document`; behavior cell states the same extension
  list, the three finding classes with the labels the landed tool prints (`MISSING FILE`, `OUT OF RANGE`,
  and the end-of-range label row 1 lands), `Used at \`plan-to-implementation-procedure\` Step 3a and at
  \`issue-creator\` Step 9c`, and the command form `uv run python tools/check_plan_citations.py {plan-or-
  issue}.md [--root DIR]`.
- Each row stays a single physical line: both tables are pipe-delimited single-line rows, and a cell
  containing a literal newline breaks the table.

### Details
- Land this row after row 1 so the labels and operand text describe the landed tool (Plan Implementation
  steps Phase 3 follows Phase 2).
- Confirm the module docstring's `Usage` line row 1 writes and this row's command form name the same
  operand and options (Plan REQ-003; the consumer scan lists the docstring as the tool's inventory entry).
- `tools/find_tool.py` keyword lookup is unaffected by the wording, but the new keywords (`Issue`,
  citation extensions) are what a later cycle will search for.

## Compatibility considerations
- No code reads these rows except `tools/find_tool.py`, which prints matching lines: no parse contract
  breaks.
- `tools/detect_stale_references.py` takes one implementation procedure document (`proc_path`) and has no
  `--files` option; it does not read `tools/TOOL_DESCRIPTIONS.md`. The wording must still match the landed
  tool, so row 1 lands first and this row is checked by reading the two rows against the tool's output.
- `tools/TOOL_DESCRIPTIONS.md` is not rsynced by `deploy/deploy.sh` (it rsyncs `scripts/`, `registry/`,
  `docs/`), so no deployment change follows.

## Security considerations
- No new trust boundary: documentation text only.

## Rollback considerations
- Revert this file's commit. Independent of rows 1-3: a revert leaves the tool behavior described by the
  previous wording.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run python tools/check_tool_descriptions_sync.py` | exit 0 (inventory intact) |
| 2 | `uv run python tools/check_plan_citations.py issues/done/20261211-104231_issuecite001_check-issue-citations.md` and a read of the two rows against its labels | the labels, operand, and extension list in the rows match what the tool prints and accepts |
| 3 | `uv run python tools/find_tool.py citation` | prints the rewritten rows (the row text is searchable) |
| 4 | `git diff --stat tools/TOOL_DESCRIPTIONS.md` | exactly two changed lines |
| 5 | `uv run python tools/run_validation_gates.py` | every selected gate `Pass` |

## Completion criteria
- Both rows name a Plan or Issue document as the operand (AC-3).
- The detail row lists the accepted extensions and the three finding classes, and the command form matches
  the landed tool (AC-3).
- `check_tool_descriptions_sync.py` exits 0, the procedure document passes `detect_stale_references.py`, and
  exactly two lines of the file changed.

## Out of Scope
- Rows of any other tool, including `tools/check_procedure_line_citations.py` (Plan `D4`).
- Adding a `tools/` inventory row (none is needed: the tool is already inventoried).
- Changing `tools/check_plan_citations.py` itself (Plan row 1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `Index` behavior cell at row 158 | Completed | 20261212-184321 | 20261212-184331 | REQ-003 Step 3a/3b: the detail row number corrected to the current one; Validation plan step 2 (detect_stale_references --files, an option that does not exist) and the Compatibility claim corrected; Files: tools/TOOL_DESCRIPTIONS.md Files: tools/TOOL_DESCRIPTIONS.md (rows 158 and 402, 2 lines changed); labels, operand, and extension list compared with the landed tool output |
| 2 | Rewrite the Work Items detail row at row 402 (operand, extensions, finding classes, command form) | Completed | — | 20261212-184331 | REQ-003 Files: tools/TOOL_DESCRIPTIONS.md (rows 158 and 402, 2 lines changed); labels, operand, and extension list compared with the landed tool output |
| 3 | Run the validation sequence (`check_tool_descriptions_sync.py`, the label comparison, `run_validation_gates.py`) | Completed | 20261212-184331 | 20261212-185220 | check_tool_descriptions_sync.py exit 0; run_validation_gates.py pass; documentation-only/no code: coverage N/A; docs: N/A: no docs/00_index.md task-scope mapping for tools/TOOL_DESCRIPTIONS.md Re-run after correcting the procedure text: run_validation_gates.py all pass; targeted tests (find_tool, tool descriptions sync) 23 passed; awaiting the end-of-batch full suite End-of-batch full suite: 19388 passed, 22 failed (21 baselined, 1 host-dependent audit restore test tracked by the testfail001 Plan; none in this batch's files); coverage N/A: no file under scripts/ changed |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: `issues/20261211-104231_issuecite001_check-issue-citations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-212410_issuecite001_check-issue-citations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-213915
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
