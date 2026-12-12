## Goal

Extend `tools/check_plan_citations.py` so that an Issue document's `path:LINE` citations can be
checked mechanically before the Issue is filed: recognize `.sh`, `.yml` and `.txt` citations
(REQ-001, extend the citation extension whitelist), report a range citation whose end line is past
the end of the cited file (REQ-002, end-of-range finding), and state the accepted document kinds in
the module docstring (REQ-003, documentation of the tool's contract).

## Scope
**Release unit**: N/A: not part of a release unit

Modifies only `tools/check_plan_citations.py`. The behavior belongs to `REQ-001` (whitelist),
`REQ-002` (end-of-range finding) and `REQ-003` (docstring `Usage` line) of the source Plan; the test
module is a separate Plan row (`tests/tools/test_check_plan_citations.py`, row 2) and the description
rows are row 4, so neither is touched here.

## Assumptions
- `CITE` is used only inside `main` (the module has one regex constant and one call site), so widening
  it cannot change another tool's behavior. Verified against `tools/check_plan_citations.py:61`.
- The tool is not a pre-commit hook and not a row of `tools/run_validation_gates.py`, so newly visible
  citations in existing documents cannot fail a gate automatically (Plan Assumptions).
- `.importlinter` declares no contract over `tools/` for this module, so no architecture contract needs
  updating (Plan Design, architecture analysis).

## Design decisions
- Extend the inline extension alternation in `CITE` rather than introduce a shared grammar: the change
  stays confined to one constant, and the sibling `tools/check_procedure_line_citations.py` keeps its
  own optional-extension regex (Plan Design `D1`, `D4`).
- Report the end-of-range case as a finding instead of clamping: the printed slice stays as it is for
  an in-range citation, so the Plan-facing output format is unchanged (Plan Design `D2`).

## Alternatives considered
- Match any dot-bearing path segment (no extension whitelist): rejected — it would turn host:port text
  such as `http://192.168.11.228` with port `8080` into citations and findings.
- Extract a shared extension list into a new `tools/_citation_grammar.py` used by both citation tools:
  rejected for this Plan — the two regexes differ in shape (the sibling takes unbackticked paths and an
  optional extension) and that checker runs as a pre-commit hook, so merging widens the blast radius.
- Leave the clamp and only widen the whitelist: rejected — a `path:N-M` citation whose end is past EOF
  would keep printing as if valid, which is the class `REQ-002` exists to catch.

## Implementation
### Target file
`tools/check_plan_citations.py`

### Procedure
1. Add `sh`, `yml`, `txt` to the extension alternation in the `CITE` constant.
2. In `main`, before the clamp, detect an end line past the file's line count and report it as a
   finding; keep the existing `MISSING FILE` and start-of-range `OUT OF RANGE` branches and their
   wording unchanged.
3. Update the module docstring's `Usage` line so it names a Plan or Issue document rather than only a
   Plan.

### Method
- Current constant (the only citation grammar in the file), `tools/check_plan_citations.py:31-33`:

  ```text
  CITE = re.compile(
      r"`([A-Za-z0-9_./-]+\.(?:py|json|toml|md|yaml|sql)):(\d+)(?:-(\d+))?`"
  )
  ```

  The alternation to widen is `py|json|toml|md|yaml|sql`.
- Current clamp branch: `stop = min(int(end) if end else start, len(lines))`
  (`tools/check_plan_citations.py:81`). Keep `stop` for printing, and add a separate comparison of the
  requested end against `len(lines)` that prints the named citation and increments `findings`.
- Report the new class with a distinct label (`PAST END` (new)) so a filing operator can tell it apart
  from a start line past EOF; the start branch keeps `OUT OF RANGE` verbatim because the Plan's AC-2
  pins that wording.
- Exit codes stay as they are: `EXIT_FINDINGS` on any finding, 2 on a usage or environment error.

### Details
- The dedup key is `(path, match.group(0))`, so a widened regex may newly print citations that were
  previously ignored; that is intended and needs no dedup change.
- Keep the printed header `--- {path}:{start}-{stop} ({len(lines)} lines total)` byte-identical for
  in-range citations: the Plan's smoke criterion compares an archived Plan's output byte-for-byte
  (`plans/done/20261211-075616_gitreview002_git-write-outcome-evidence.md`: 9 citations, 1109 B re-measured at
  `ff3650131` before the edit (1167 B at `8adc2362d`; the cited sources changed in between), no
  `.sh`/`.yml`/`.txt` path among them, so none becomes newly visible). The comparison is against the output
  captured before the edit in this cycle, not against a recorded size.
- Measured consequence of widening, on the archived Source Issue: the visible citations go from one (the
  citation written bare for `tools/manage_binaries.py` lines 274-343, today's only `MISSING FILE`) to three
  (adding the two bare `.sh` citations), all `MISSING FILE` because a bare name resolves against `--root`
  while the files exist at `deploy/build_binaries.sh`, `tools/manage_binaries.py` and
  `deploy/start_agent.sh`. Locating a bare name in the tree is not part of this row (Plan `UNK-01`).
- The docstring's `Usage` line currently reads
  `uv run python tools/check_plan_citations.py plans/<plan>.md [--root DIR]`
  (`tools/check_plan_citations.py:13`); widen the operand text to a Plan or Issue document. The tool
  already accepts any path, so no parser change is needed.

## Compatibility considerations
- Callers pass a document path and read printed lines plus the exit code:
  `skills/plan-to-implementation-procedure/workflow.md:190` is the only workflow caller. Neither the
  argument grammar nor the success path changes.
- Documents that were silently clean can now report findings when they are checked, because `.sh`,
  `.yml` and `.txt` citations become visible. No document is rewritten by this row and the tool stays
  un-hooked, so this cannot break CI (Plan Risks, mitigation 1).
- `tools/TOOL_DESCRIPTIONS.md` must be updated in the same change set or
  `tools/check_tool_descriptions_sync.py` reports drift; that is Plan row 4, not this document.

## Security considerations
- No new trust boundary: the tool only reads files resolved under `--root` (default the repository
  root) and writes to stdout. `bandit` reports no finding on this module today.

## Rollback considerations
- One commit, no persisted state and no generated artifacts depend on the new behavior: revert the
  commit (`git checkout <sha> -- tools/check_plan_citations.py` for a narrow revert).

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/tools/test_check_plan_citations.py -q` | green only after row 2's tests and this change land together; the new cases fail before this change |
| 2 | `uv run ruff format tools/check_plan_citations.py && uv run ruff check tools/check_plan_citations.py` | clean |
| 3 | `uv run mypy tools/check_plan_citations.py` | no findings |
| 4 | `uv run bandit tools/check_plan_citations.py -c pyproject.toml` | no issues |
| 5 | `uv run python tools/check_plan_citations.py issues/done/20261211-104231_issuecite001_check-issue-citations.md` | exits 1 naming `build_binaries.sh`, `manage_binaries.py` and `start_agent.sh`, all `MISSING FILE`; before the change the same run names only `manage_binaries.py` |
| 6 | `uv run python tools/check_plan_citations.py plans/done/20261211-075616_gitreview002_git-write-outcome-evidence.md` | exit 0, output identical to the pre-change run captured in this cycle before the edit (9 citations printed, 1109 B at `ff3650131`, none with a `.sh`, `.yml` or `.txt` path) |

## Completion criteria
- A `.sh` citation prints its cited line and exits 0; an out-of-range `.sh` citation exits 1 and names
  the citation (AC-1).
- A `path:N-M` citation whose end is past EOF exits 1 and names the citation; the start-past-EOF case
  still prints `OUT OF RANGE` with its current wording (AC-2).
- `http://192.168.11.228` with port `8080` produces neither a printed line nor a finding.
- The module docstring names a Plan or Issue document as the operand (AC-3, docstring part).

## Out of Scope
- `tools/check_procedure_line_citations.py` and its separate grammar (Plan `UNK-02`).
- Bare file-name citations without a directory component (Plan `UNK-01`).
- Judging whether a printed line still means what the citing document claims (Plan Out-of-Scope).
- Rewriting any `issues/`, `plans/` or `implementations/` document to fix citations it names.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Widen the `CITE` extension alternation (`sh`, `yml`, `txt`) | Completed | 20261212-184045 | 20261212-184117 | REQ-001 Step 3b: archived-Plan baseline size re-measured and corrected in Validation plan step 6 and Details; stale check and evidence freshness clean; Files: tools/check_plan_citations.py Files: tools/check_plan_citations.py; ruff/mypy/bandit clean; smoke: issue run names 3 MISSING FILE, archived Plan output identical (1109 B); synthetic PAST END/OUT OF RANGE/host:port verified |
| 2 | Report an end-of-range citation instead of clamping, keeping the in-range printed slice byte-identical | Completed | — | 20261212-184117 | REQ-002 Files: tools/check_plan_citations.py; ruff/mypy/bandit clean; smoke: issue run names 3 MISSING FILE, archived Plan output identical (1109 B); synthetic PAST END/OUT OF RANGE/host:port verified |
| 3 | Widen the module docstring `Usage` operand to a Plan or Issue document | Completed | — | 20261212-184117 | REQ-003 Files: tools/check_plan_citations.py; ruff/mypy/bandit clean; smoke: issue run names 3 MISSING FILE, archived Plan output identical (1109 B); synthetic PAST END/OUT OF RANGE/host:port verified |
| 4 | Run the validation sequence (`rules/toolchain.md`, `routing.md` "Adding a new tool": ruff, mypy, bandit, live smoke run) | Completed | 20261212-184117 | 20261212-185220 | Step 3e gates passed; awaiting the end-of-batch full suite (plan batch). Docs: N/A: no docs/00_index.md task-scope mapping for tools/check_plan_citations.py End-of-batch full suite: 19388 passed, 22 failed (21 baselined, 1 host-dependent audit restore test tracked by the testfail001 Plan; none in this batch's files); coverage N/A: no file under scripts/ changed |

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
- **Requirement ID**: `REQ-001` (citation extension whitelist), `REQ-002` (end-of-range finding),
  `REQ-003` (tool contract documentation)
- **Source issue**: `issues/20261211-104231_issuecite001_check-issue-citations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-212410_issuecite001_check-issue-citations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-213915
- **Related target files**: `tools/check_plan_citations.py`
