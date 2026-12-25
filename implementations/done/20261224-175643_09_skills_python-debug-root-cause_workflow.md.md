## Goal

- Satisfy REQ-004: update the quoted filter string in
  `skills/python-debug-root-cause/workflow.md` (the wider-suite command at `:574`) so the
  skill's quoted copy of the documented filter matches the new rule text.

## Verification (adversarial, HEAD `a39a7fd9e`)

- Site and context current: `:572` block start, `:573` targeted module run, `:574` wider
  suite (trailing comment `# wider suite (see below)`), `:575-576` ruff/mypy lines (stay).
  Re-verified after HEAD's own `a39a7fd9e` commit touched `skills/`; positions unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The rule-text row (seq 01) lands the same exclusion in the same commit; the quote is a
  copy of the documented filter, so quote/rule divergence is the stale-claim failure mode.

## Design decisions

- Append ` and not benchmark` inside the quoted `-m` string at `:574`, keeping the command
  structure (`uv run pytest tests/ -n logical -m "..."`) and the trailing comment
  (`# wider suite (see below)`) intact.

## Alternatives considered

N/A: one quoted string, one mechanical edit.

## Implementation
### Target file
`skills/python-debug-root-cause/workflow.md`
### Procedure

1. Append `and not benchmark` to the quoted filter in the wider-suite command at
   `skills/python-debug-root-cause/workflow.md:574`.

### Method

- Text-level edit to one quoted string.

### Details

- Verified at HEAD `3ed3f89d0`: `:574` is the second line of the `bash` block starting at
  `:572`, carrying the trailing comment `# wider suite (see below)`; the block's other
  commands (`:573`, `:575-576`) are targeted runs and stay.

## Compatibility considerations

- None beyond the quote/rule alignment.

## Security considerations

N/A: no trust-boundary change; documentation text.

## Rollback considerations

N/A: revert the commit — one quoted string, no state.

## Validation plan

- `rg -c -F 'and not benchmark' skills/` → one hit in this file joins the others (AC-6).
- `rg -n -F 'and not production_paths_allowed and not repo_scan"' skills/` → no stale
  full-form quote remains (AC-6 negative search, with seq 06-08/10-11).

## Completion criteria

- The quoted string at `:574` ends at `and not benchmark"`; no other line changed.

## Out of Scope

- The other five quote sites (seq 06-08/10/11); `rules/toolchain.md` (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the quoted filter per Implementation > Procedure/Method/Details | Completed | 20261225 | 20261225 | |
| 2 | Run the validation sequence (`rules/toolchain.md` section 6/7 commands) | Completed | 20261225 | 20261225 | |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261224-111434_taudit003_benchmark-group-filter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-143410_taudit003_benchmark-group-filter.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-175643
- **Related target files**: `skills/python-debug-root-cause/workflow.md`