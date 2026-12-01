## Goal
Own the reference-framing boundary: fixed boundaries around each injected section and escaping before the
payload is built (REQ-003; Decision D4).

## Scope
- New module inside the package: boundary construction and escaping of role-like headings, control
  characters, role tags, and Markdown fences.
- No selection, no file access, no persistence here.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The framing module writes boundaries and escapes; it does not call the conversation append path — the
  caller row (26) appends the framed block through the existing `memory_injection` path, reusing the
  trusted source at `scripts/agent/message_schema.py:20` and the `_memory_injected` ephemeral key
  (owner decision of 2026-12-01, Step 3a G4).
- `scripts/agent/message_schema.py` is a reference file; no new source is registered here.

## Design decisions
- The escape step is a boundary, not a filter applied after framing (Decision D4), so the escape happens
  on the entry content before the boundary text is assembled.
- Repository text is always reference data; the framing output never carries a System or Developer role
  marker of its own (`scripts/agent/message_schema.py:18` is the role-isolation boundary this module must
  not cross).
- The module exposes one entry point so no consumer can call the selector and format the result itself
  (plan Risks, instruction-isolation mitigation).

## Alternatives considered
- Escaping in the caller. Rejected by Decision D4: a consumer-side escape would let a future caller skip
  it, which is the failure the issue forbids.

## Implementation
### Target file
`scripts/agent/repository_context/framing.py` (new)

### Procedure
1. Add the fixed-boundary builder for one selected entry (path, heading, authority retained).
2. Add the escape step: role-like headings, control characters, role tags, and Markdown fences, applied
   before the boundary text is assembled.
3. Expose one public entry point returning the framed block; keep the helpers private.

### Method
- Keep boundary text as constants in this module so the boundary shape is stable across consumers and
  testable as a literal.

### Details
- The module stays under the 24576 B gate.
- The framed block is the only value this package returns to the turn payload.

## Compatibility considerations
- Additive; reached through the package public API (row 8) and consumed by row 26.
- The companion test row is row 23 (`tests/agent/repository_context/test_framing.py`), the only row that
  names it in Related Tests.

## Security considerations
- Instruction isolation is this module's responsibility (REQ-003, Acceptance Criteria): escaped content
  cannot form a role marker, a control character, or a fence that ends the boundary.
- Injected content is not appended to conversation history (Decision D4); the ephemeral key handling stays
  in the existing append path.

## Rollback considerations
Remove the module; nothing persisted is touched.

## Validation plan
- `uv run pytest tests/agent/repository_context/test_framing.py -v` — role-like headings, control
  characters, role tags, and fences are escaped; no injected content enters history (Validation plan row 5).
- Security-test pattern follows `tests/agent/test_secrets_masker.py`.
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- Every framed block is bounded by the fixed boundary, escaped content cannot cross it, and the framed
  output carries no role marker.

## Out of Scope
- Ranking and budget (row 11), the append call itself (row 26), the message schema (reference file).
- Any `docs/*.md` change (amem009).

### Companion test files
- `tests/agent/repository_context/test_framing.py` (new)
  - Procedure: add prompt-boundary and instruction-isolation cases, including the escaped forms of a
    role-like heading, a control character, a role tag, and a fence.
  - Validation: `uv run pytest tests/agent/repository_context/test_framing.py -v` (Validation plan row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the boundary builder, the escape step, and the single public entry point | Pending | — | — | — |
| 2 | Add or update tests per Validation plan (companion row 23) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/repository_context/framing.py`, `tests/agent/repository_context/test_framing.py`
