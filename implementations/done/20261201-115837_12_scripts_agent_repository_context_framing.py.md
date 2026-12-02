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
`scripts/agent/repository_context/framing.py` — created by this cycle (declared new at plan freeze, so the
`(new)` marker is dropped now that the file exists; `tools/detect_stale_references.py` reads the marker as
the procedure's premise and reports `new_target_exists` once the file is present)

### Procedure
1. Add the fixed-boundary builder for one selected entry (path, heading, authority retained).
   - Corrections (Step 3a, 2026-12-01, owner decisions):
     - Boundary literals: `[repository-context]` and `[/repository-context]` as the two constants; the
       header line is `path | heading | authority`, with an empty heading (a plain-text paragraph) left
       out. The heading is neutralized the same way content is; the path is reported as the loader
       recorded it.
     - Neutralization convention (replacement style, chosen over HTML-entity escaping): a role tag or
       ChatML-style control tag `<tag>` becomes `[tag]`; a fence run of three or more backticks or tildes
       collapses to `~~~`; control characters are dropped except newline; a heading line whose first word
       is a role name has its hash run bracketed (`# System x` becomes `[#] System x`, case-insensitive).
       The role set is
       the `ROLE_KEY_WHITELIST` roles (`message_schema.py:30`, confirmed) plus `developer` per Decision
       D4. These forms are the literals the companion test asserts when row 23 is generated.
        Rule added 2026-12-02 (owner ruling): two forms fall outside the convention and are not neutralized,
        so the companion test records them as characterization, not contract. A boundary literal inside
        content (`[repository-context]`, `[/repository-context]`) survives unchanged, so a framed block can
        carry a second marker inside the block; the boundary shape itself is unaffected. A hash run with no
        space after the role name (`#system x`) is not a heading line whose first word is a role name, so its
        hash run is not bracketed. Neither form changes the module; the test pins current behavior.
        The control-character branch tests `unicodedata.category(ch)` against `("Cc", "C1")`; "C1" is not a
        Unicode category, so that alternative is dead — `Cc` already covers the C0 and C1 ranges. Behavior is
        correct; recorded as a finding, no code change.
     - The public entry point is `frame(section) -> str`; per UNK-03 it takes one section, called once per
       selected section, and the caller joins the blocks.
   - Blocker (Step 2, 2026-12-01, owner decision): the companion test row 23 has no generated procedure
     document, so no test file is written in this cycle; the boundary and neutralization assertions stay
     open for row 23 when its procedure is generated. Resolved 2026-12-02: under the current
      `code-implementation` workflow this document's own `Companion test files` section is the test
      procedure, so the module was written in this cycle.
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
- `tests/agent/repository_context/test_framing.py` (declared new at plan freeze; the marker is dropped now
  that the file exists, written in the 2026-12-02 cycle)
  - Procedure: add prompt-boundary and instruction-isolation cases, including the escaped forms of a
    role-like heading, a control character, a role tag, and a fence.
  - Validation: `uv run pytest tests/agent/repository_context/test_framing.py -v` (Validation plan row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the boundary builder, the escape step, and the single public entry point | Completed | 20261201-154513 | 20261201-154513 | boundary constants + neutralization helpers private + single entry point frame; smoke verified all four neutralization forms and the role-marker-free output |
| 2 | Add or update tests per Validation plan (companion row 23) | Completed | 20261201-154513 | 20261202-074053 | test module written (32 cases, 30 contract + 2 characterization); fixed boundary, retained header, four neutralized forms, single entry point, and the two undefined forms pinned as characterization |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261202-074059 | fast gates pass except the stale-manifest gate; full sequence at batch end Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. 2026-12-02 cycle: ruff format/check, mypy, import contracts, bandit, workitem structure, stale-reference, test taxonomy, and the targeted test run pass; no module change, only the companion test. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | — | — | N/A: no docs/ row in this Plan (amem009 owns it) |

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
