## Goal

Rewrite the one stale `24576 B` size-gate sentence in `scripts/mcp_servers/dedup_gate.py`'s module docstring so it cites
`tools/check_module_size.py` instead of a hard-coded limit number (mcpsrvrev013 REQ-001/REQ-002/
REQ-003 for this file, REQ-004 across the unit) — docstring-only, no code change, no test change.

## Scope
**Release unit**: four docstring rewrites

Commit all four docstring rewrites of this Plan in one commit (Plan `## Release units`): the unit's
acceptance is `rg -n "24576" scripts` empty, which only the four edits together achieve. This
document covers exactly one of the four files; the other three are covered by this Plan's sibling
procedure documents (document seq 01 here).

- In scope (this document): the single docstring sentence rewrite in `scripts/mcp_servers/dedup_gate.py`.
- Out of this document: the three sibling files, and every other line of `scripts/mcp_servers/dedup_gate.py`.

## Assumptions

- Anchors revalidated at HEAD `2e05acd4e` (Plan Assumptions revalidation note); locate the edit by
  token, not by line number: the "24576 B" sentence is token-unique in `scripts/` (Plan Risks
  mitigation 1), and the file's remaining docstring text stays byte-identical.
- - The module's import-direction claim ("The module imports only shared/ and the standard
  library and never imports mcp_servers.dispatch") keeps its meaning and position byte-identical:
  Frozen Plan `mcpsrvrev004` recorded it as a constraint (REQ-001, Plan Assumptions).
- The obsolete number comes from the 24576-era gate; commit `8488752c6` raised the limit and no
  docstring followed (Plan Historical analysis), so the replacement names the checker rather than
  printing any new number (Plan Design decision 1).

## Design decisions

- Cite the checker, print no new number (Plan Design decision 1): writing "32768 B" here reproduces
  the exact drift being fixed; the checker's ALL OK line already prints the live limit (UNK-02
  verified moot).
- - `dedup_gate.py` states intent, not headroom (Plan Design decision 2): the sentence's job is to
  explain why the names live in the split module; the Issue bans writing any number there while
  `dispatch.py` measures 29384 B.
- House wording (Plan Design decision 4): the replacement follows the existing number-free pattern
  (`rag_pipeline_health_probe.py` "stays under the module-size gate", verified at revalidation
  `:9-10`) rather than inventing a new style.

## Alternatives considered

- Writing the current limit "32768 B" into the sentence: rejected — it recreates the hard-coded
  number this Plan removes (Plan Design decision 1).
- - Keeping the two-module claim but citing the 32768 B limit: rejected — the claim is checkably
  false in spirit for the dispatcher's headroom and re-hard-codes a drifting number (Plan Problem).
- Keeping the sentence untouched and adding a docstring-number checker instead: rejected — a new gate
  is a governance decision, explicitly out of scope (Plan Out-of-Scope).

## Implementation
### Target file
`scripts/mcp_servers/dedup_gate.py`
### Procedure
1. Rewrite the docstring sentence per the exact target wording in Plan Scope / Implementation
   Intent: replace "so the dispatcher and this
module both stay under the 24576 B size gate" with "so the dispatcher stays within the
`scripts/` module-size gate (`tools/check_module_size.py`)", leaving the same sentence's
import-direction claim byte-identical
2. Keep every other byte of `scripts/mcp_servers/dedup_gate.py` identical — the surrounding docstring sentences, all imports,
   and all code (docstring-only change (REQ-005)). Sweep: `rg -n "24576" scripts/mcp_servers/dedup_gate.py`
   reports no match; `rg -n "check_module_size" scripts/mcp_servers/dedup_gate.py` reports at least one citation (AC-1, AC-2).
### Method
One docstring sentence rewrite; no import, signature, behavior, or code change (REQ-005).
### Details

- - The sentence currently asserts a bound `dispatch.py` (29384 B at revalidation HEAD) already
  exceeds; the rewrite removes the false bound while keeping the split rationale (REQ-001).
- The change restores the docstring's job — explaining the split, not declaring headroom (Plan
  Problem / Design decision 2).

## Compatibility considerations

- Docstring-only change: no import, signature, behavior, or code change anywhere (REQ-005); the
  module's size changes only by the edited text length and stays far under the 32768 B gate.
- `deploy/deploy.sh` rsyncs `scripts/`; docstring text changes no service behavior, normal restart
  applies (Plan Operational dependency inspection).
- - The import-direction claim stays verbatim so later plans can keep relying on the split-module
  contract recorded by landed Plan `mcpsrvrev004`.

## Security considerations

- N/A: docstring-only change with no behavioral coupling (Plan Validation quality analysis).

## Rollback considerations

- Reverting only this file re-introduces one "24576" occurrence and leaves the release unit's AC-1
  unmet; revert the single 013 commit for the whole unit (Plan Release units).

## Validation plan

- Scoped: `rg -n "24576" scripts/mcp_servers/dedup_gate.py` empty; `rg -n "check_module_size" scripts/mcp_servers/dedup_gate.py` non-empty;
  `uv run python tools/check_docstrings.py` reports no new failure for `scripts/mcp_servers/dedup_gate.py` (none of the four
  files is baselined — Plan Background); `uv run ruff check scripts/mcp_servers/dedup_gate.py` clean (AC-2, AC-3, AC-4).
- Batch gates at end of the release unit (run once for the unit): `rg -n "24576" scripts
  -g '!__pycache__'` empty and `rg -n "24576" tools` unchanged (AC-1), `rg -n "check_module_size"
  <four target files>` one citation per file (AC-2), `uv run python tools/check_module_size.py`
  ALL OK, `uv run ruff check scripts`, `uv run mypy scripts`, `uv run pytest tests/mcp_servers -k
  "dedup" -q` (130), `uv run pytest tests/shared -k "dedup" -q` (171), `uv run pytest
  tests/mcp_servers tests/shared`, then `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- `scripts/mcp_servers/dedup_gate.py` contains no "24576" occurrence and cites `tools/check_module_size.py` at least once
  (AC-1, AC-2).
- - The import-direction sentence is byte-identical and the split rationale survives in one
  sentence (REQ-001). The rest of the file shows an empty diff beyond the rewritten sentence
  (REQ-005, AC-3).

## Out of Scope

- The three sibling files of this unit (this Plan's other procedure documents).
- All `tools/` occurrences of the number and `tools/TOOL_DESCRIPTIONS.md:271-272` (tools-domain
  change with its own drift gate, UNK-03); `tests/tools/test_run_validation_gates.py:1401` tools
  size pin; any module split or merge; raising or lowering `DEFAULT_LIMIT`; adding a
  docstring-number checker (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-220643 | 20261217-220643 | replaced the dispatcher-and-this-module 24576 B claim with the number-free checker citation keeping the import-direction sentence byte-identical |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no test changes (Plan Tests) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-220643 | 20261217-220643 | Scoped validation 2026-12-17: file has no 24576 occurrence cites check_module_size and the import-direction claim survives |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: no docs change (Plan Documentation Impact) |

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
- **Requirement ID**: REQ-001, REQ-004, REQ-005
- **Source issue**: `issues/20261214-174013_mcpsrvrev013_correct-size-gate-docstrings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-085003_mcpsrvrev013_correct-size-gate-docstrings.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-213211
- **Related target files**: `scripts/mcp_servers/dedup_gate.py`
