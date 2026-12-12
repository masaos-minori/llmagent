## Goal

State in `docs/00_governance/governance_04_documentation-checks.md` what the matrix parser, the
internal link check, and the narrowed quality-rule exemptions now detect (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

Modifies only `docs/00_governance/governance_04_documentation-checks.md`. The detections described
are delivered by rows 2-3 (matrix), row 5 (links), and rows 5+7 (exemptions).

## Assumptions
- The document already has a section describing the docs checkers (lines 114-116 describe the old
  whole-line word exemption; line 151 lists "Internal `.md` link reachability", checked 20261212);
  the update extends those existing sections rather than adding a new top-level section.

## Design decisions
- Describe behavior and boundaries only (Plan Documentation Impact): what each checker reports and
  what stays exempt — no implementation internals, no line-number citations into `tools/` code.
- Replace the stale exemption description at lines 114-116 with the delivered shape: a Markdown
  table row, a history marker earlier in the same sentence, or an approved ADR record position.

## Alternatives considered
- N/A: documentation-only row.

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`

### Procedure
1. Matrix section: state that matrix cells split on unescaped pipes, that a row whose cell count
   differs from the header is reported with its file and line, and that a missing or empty index
   matrix is reported.
2. Link section (line 151 area): state that links containing a path are resolved relative to the
   linking document, a missing target is an error, anchors on resolved nested targets are checked,
   and two documents sharing a basename are reported as a collision.
3. Exemption section (lines 114-116): rewrite as the narrowed exemption and state that a line
   carrying only an incidental history word or `/session ` text on a prose line is now reported.

### Method
- Keep the document's existing voice and list style; update the existing paragraphs in place.

### Details
- N/A: covered by Procedure.

## Compatibility considerations
- The document is itself scanned by `check_docs_structure.py`, `check_docs_quality.py`, and
  `check_docs_content_policy.py --strict`; the new text must keep those clean (it cites no bare
  filenames or stale commands).

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run python tools/check_docs_structure.py --file docs/00_governance/governance_04_documentation-checks.md` | all checks pass |
| 2 | `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_content_policy.py --strict` | exit 0 |
| 3 | `uv run python tools/run_validation_gates.py` | applicable gates pass |

## Completion criteria
- The document names all three detections (matrix malformed rows and missing matrix; link
  resolution and collision; narrowed exemption with its three exempt shapes) and no longer describes
  the whole-line word exemption (AC-6).

## Out of Scope
- `tools/TOOL_DESCRIPTIONS.md` (unchanged per Plan Reference Files).
- Any ADR text change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the matrix, link, and exemption sections in place | Completed | 20261212-191529 | 20261212-191529 | assumption drift: lines 114-116 describe the compat removed-name allowlist (unchanged mechanism); the narrowed quality exemption was written as a new Custom-rules bullet in section 1 instead |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261212-191529 | 20261212-191529 |  |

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
- **Requirement ID**: `REQ-006` (governance document states the new detections)
- **Source issue**: `issues/20261210-092951_adrval001_adr-validator-gap-hardening.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-101139_adrval001_adr-validator-gap-hardening.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-173643
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
