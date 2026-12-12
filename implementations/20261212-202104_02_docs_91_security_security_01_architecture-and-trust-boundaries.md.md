# Procedure 20261212-202104_02 — `docs/91_security/security_01_architecture-and-trust-boundaries.md`

Plan: `plans/done/20261211-101441_adrdev001_adr008-known-deviation-drift.md` (table row 2)

## Goal

Correct the Audit store sentence: the Audit Writer is implemented, the SHARED-009 citation is
removed, and the retention statement matches the audit maintenance surface (REQ-003, REQ-004).

## Scope
**Release unit**: Unit 2 `security-audit-store` (row 2 alone; one commit)

Modifies only the `**Audit store**` bullet at line 125. The `**Session diagnostics ...**` bullet,
the EventBus audit-functions sentence, and the trailing "(Explicit in code — ...)" citation list
stay unchanged.

## Assumptions
- `check_adr_preservation.py` compares `docs/10_adr` files by default; `security_01` is validated
  by the content-policy, quality, and consistency checkers instead (Plan Validation plan).
- The adrstat001 Plan landed first: ADR-018 states "the Audit Writer process, its IPC surface,
  and the client call sites are implemented in `scripts/audit_store/` (see db_10)"; the new
  sentence reuses that status wording (REQ-003 "wording identical to the adrstat001 Plan") in the
  single-sentence form `the Audit Writer process is implemented in \`scripts/audit_store/\``.

## Design decisions
- Keep the bullet's structure (one sentence per fact): writer status, append-only write path,
  retention/purge ownership, EventBus exclusion, explicit-code citation.
- The false claim "No application-level retention, rotation or cleanup exists: nothing deletes
  audit rows, and the retention work is a separate Issue" is replaced by the owned maintenance
  surface statement — `scripts/audit_store/retention.py` deletes contiguous prefixes per stream
  and the `purge` maintenance kind exists in `scripts/audit_store/maintenance_cli.py` (verified
  20261212: `maintenance_cli.py` line 4 lists `purge`).

## Alternatives considered
- Narrowing only the "not implemented yet" clause while keeping "nothing deletes audit rows":
  rejected — REQ-004 requires the retention statement to match the code.

## Implementation
### Target file
`docs/91_security/security_01_architecture-and-trust-boundaries.md`

### Procedure
1. Replace the first two sentences of the `**Audit store**` bullet — from `owned by the Audit
   Writer (ADR-018); the Writer process is not implemented yet (SHARED-009)` through `... the
   retention work is a separate Issue.` — with: `owned by the Audit Writer (ADR-018); the Audit
   Writer process is implemented in \`scripts/audit_store/\` (see \`docs/41_db/db_10_audit_store.md\`)
   and the store is append-only at the write path; retention and purge run through the Writer's
   maintenance surface (\`scripts/audit_store/retention.py\`, \`maintenance_cli.py\`).`
2. Leave the EventBus sentence and the explicit-code citation untouched; confirm with `git diff`
   that only line 125 changed.

### Method
- One targeted sentence replacement; the document is well under `MAX_SIZE` (25248 bytes,
  measured 20261212), so no size exception is involved.

### Details
- N/A: covered by Procedure.

## Compatibility considerations
- `check_docs_quality.py` and `check_docs_consistency.py` scan the live corpus on every markdown
  commit (docs-consistency pre-commit hook); the new sentence must keep them at exit 0 — it
  removes a stale claim and cites paths that exist.

## Security considerations
- The sentence is a security-overview claim about audit-row deletion; the replacement must not
  overstate guarantees: deletion happens only through the Writer's maintenance surface, which is
  what db_10 documents.

## Rollback considerations
- Revert the Unit 2 commit.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `git diff --stat` on the file | only line 125 changed |
| 2 | `rg "SHARED-009" docs` | no match |
| 3 | `uv run python tools/check_docs_content_policy.py --strict` | exit 0 |
| 4 | `uv run python tools/check_docs_quality.py` | exit 0 |
| 5 | `uv run python tools/check_docs_consistency.py --domain audit` (and the other seven domains) | exit 0 |

## Step notes
- 20261212: implemented in Unit 2.
