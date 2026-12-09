"""tests/tools/test_check_adr_preservation.py — Tests for the ADR content-preservation comparison."""

from __future__ import annotations

from tools.check_adr_preservation import compare

_BASE = """---
title: "ADR-999: Demo"
---

# ADR-999: Demo

## Decision

The service MUST NOT bypass the engine. See Decision Detail #5.

## Invariants

- INV-01: A caller MUST NOT bypass the engine.
- INV-02: State is persisted.
- INV-03: The engine keeps its state (ADR-008 DD-06).

## Known Deviations

Not applicable

## Related ADRs

- ADR-001: Engine

## Implementation References

- `scripts/x.py` (`run()`)
- Tests: `tests/test_x.py::test_run`
"""


def _messages(new: str) -> list[tuple[str, str]]:
    return [(i.severity, i.message) for i in compare("adr.md", _BASE, new)]


def test_identical_text_has_no_issues() -> None:
    assert _messages(_BASE) == []


def test_whitespace_only_change_has_no_issues() -> None:
    assert _messages(_BASE.replace("\n\n", "\n\n\n")) == []


def test_reworded_invariant_is_an_error() -> None:
    new = _BASE.replace("State is persisted.", "State is kept.")
    assert ("ERROR", "INV-02 text changed") in _messages(new)


def test_removed_invariant_is_an_error() -> None:
    new = _BASE.replace("- INV-02: State is persisted.\n", "")
    assert ("ERROR", "INV-02 removed") in _messages(new)


def test_removed_test_citation_is_an_error() -> None:
    new = _BASE.replace("- Tests: `tests/test_x.py::test_run`\n", "")
    messages = _messages(new)
    assert ("ERROR", "test citation removed: tests/test_x.py::test_run") in messages


def test_changed_related_adr_is_an_error() -> None:
    new = _BASE.replace("ADR-001: Engine", "ADR-002: Other")
    severities = {sev for sev, msg in _messages(new) if "Related ADRs" in msg}
    assert severities == {"ERROR"}


def test_changed_known_deviations_is_an_error() -> None:
    new = _BASE.replace("Not applicable", "Known Issue X-1")
    assert ("ERROR", "section 'Known Deviations' text changed") in _messages(new)


def test_changed_decision_and_weaker_keyword_are_warnings() -> None:
    new = _BASE.replace(
        "MUST NOT bypass the engine.", "should not bypass the engine.", 1
    )
    warnings = [msg for sev, msg in _messages(new) if sev == "WARNING"]
    assert any("'Decision'" in m for m in warnings)
    assert any("MUST NOT count decreased" in m for m in warnings)


def test_changed_h2_sequence_is_an_error() -> None:
    new = _BASE.replace("## Known Deviations", "## Deviations")
    assert ("ERROR", "H2 heading sequence changed") in _messages(new)


def test_decision_detail_citation_forms_compare_equal() -> None:
    new = _BASE.replace("Decision Detail #5", "DD-05")
    assert _messages(new) == []


def test_added_attribution_is_a_warning() -> None:
    new = _BASE.replace("Decision Detail #5", "ADR-008 DD-05")
    assert (
        "WARNING",
        "citation DD-5 gained an attribution it did not have; "
        "provide a sentence-level mapping",
    ) in _messages(new)


def test_decision_heading_is_not_a_citation() -> None:
    # `## Decision` followed by the first item number is not a citation.
    base = _BASE.replace(
        "The service MUST NOT bypass the engine. See Decision Detail #5.",
        "5. The engine owns its state. See Decision Detail #5.",
    )
    assert compare("adr.md", base, base) == []


def test_item_line_self_citation_kept_as_written_has_no_issues() -> None:
    # An item's own identifier is not a citation in either written form, so the rewrite
    # keeps a positional self-citation as written and the pass reports nothing.
    base = _BASE.replace(
        "The service MUST NOT bypass the engine. See Decision Detail #5.",
        "5. Decision Detail #5: The engine owns its state. See Decision Detail #5.",
    )
    assert compare("adr.md", base, base) == []


def test_added_attribution_does_not_move_an_existing_one() -> None:
    # A number cited twice in the base, once attributed and once not: rewriting every
    # citation to the attributed form must not read the gained ones as the change of the
    # attribution the base already had.
    base = _BASE.replace(
        "See Decision Detail #5.",
        "See Decision Detail #5 and ADR-008 DD-05.",
    )
    new = base.replace(
        "See Decision Detail #5 and ADR-008 DD-05.",
        "See ADR-008 DD-05 and ADR-008 DD-05.",
    )
    messages = _messages(new)
    assert ("ERROR", "attribution for citation DD-5 changed or removed") not in messages
    assert (
        "WARNING",
        "citation DD-5 gained an attribution it did not have; "
        "provide a sentence-level mapping",
    ) in messages


def test_changed_number_is_an_error() -> None:
    new = _BASE.replace("ADR-008 DD-06", "ADR-008 DD-07")
    assert ("ERROR", "INV-03 text changed") in _messages(new)


def test_changed_attribution_is_an_error() -> None:
    changed = _BASE.replace("ADR-008 DD-06", "ADR-006 DD-06")
    assert (
        "ERROR",
        "attribution for citation DD-6 changed or removed",
    ) in _messages(changed)
    removed = _BASE.replace("(ADR-008 DD-06)", "(DD-06)")
    assert (
        "ERROR",
        "attribution for citation DD-6 changed or removed",
    ) in _messages(removed)


_DOC = """---
title: "Demo"
---

# Demo

## API

POST /publish returns 200 or 422. See `scripts/eventbus/app.py`.

<!-- AUTO-GENERATED: x -->
| a |
<!-- END AUTO-GENERATED -->
"""


def _generic(new: str) -> list[tuple[str, str]]:
    from tools.check_adr_preservation import compare_generic

    return [(i.severity, i.message) for i in compare_generic("d.md", _DOC, new)]


def test_generic_identical_has_no_issues() -> None:
    assert _generic(_DOC) == []


def test_generic_autogen_edit_is_an_error() -> None:
    assert ("ERROR", "AUTO-GENERATED block changed") in _generic(
        _DOC.replace("| a |", "| b |")
    )


def test_generic_front_matter_change_is_an_error() -> None:
    assert ("ERROR", "front matter changed") in _generic(
        _DOC.replace('title: "Demo"', 'title: "Other"')
    )


def test_generic_unbalanced_fence_is_an_error() -> None:
    assert ("ERROR", "unbalanced fenced code block") in _generic(_DOC + "```\n")


def test_tokens_collects_endpoints_status_and_paths() -> None:
    from tools.check_adr_preservation import tokens

    assert tokens(_DOC) == {
        "POST /publish",
        "status 200",
        "status 422",
        "scripts/eventbus/app.py",
    }


# --- opt-in history cleanup marker -------------------------------------------------

_MARKER = "<!-- adr-history-cleanup: Alternatives Considered -->"
_CLEAN_BASE = (
    _BASE.replace("## Decision", "## Status\n\nAccepted\n\n## Decision", 1).replace(
        "## Known Deviations",
        "## Alternatives Considered\n\nOption A was rejected.\n\n## Known Deviations",
        1,
    )
    + "\n## Approval\n\n### Approval Record\n\n- **Approved By**: repository owner\n"
)


def _marked(text: str, marker: str = _MARKER) -> str:
    return text.replace("Accepted\n", f"Accepted\n\n{marker}\n", 1)


def _without_alternatives(text: str) -> str:
    return text.replace("## Alternatives Considered\n\nOption A was rejected.\n\n", "")


def _clean_messages(new: str) -> list[tuple[str, str]]:
    return [(i.severity, i.message) for i in compare("adr.md", _CLEAN_BASE, new)]


class TestHistoryCleanupMarker:
    def test_removal_without_the_marker_is_still_an_error(self) -> None:
        new = _without_alternatives(_CLEAN_BASE)
        assert ("ERROR", "H2 heading sequence changed") in _clean_messages(new)

    def test_removal_with_the_marker_has_no_issue(self) -> None:
        new = _marked(_without_alternatives(_CLEAN_BASE))
        assert _clean_messages(new) == []

    def test_shortening_with_the_marker_has_no_issue(self) -> None:
        new = _marked(_CLEAN_BASE.replace("Option A was rejected.", "Rejected."))
        assert _clean_messages(new) == []

    def test_invariant_change_is_still_an_error_with_the_marker(self) -> None:
        new = _marked(_without_alternatives(_CLEAN_BASE)).replace(
            "State is persisted.", "State is kept."
        )
        assert ("ERROR", "INV-02 text changed") in _clean_messages(new)

    def test_approval_change_is_still_an_error_with_the_marker(self) -> None:
        new = _marked(_without_alternatives(_CLEAN_BASE)).replace(
            "repository owner", "someone else"
        )
        assert ("ERROR", "section 'Approval' text changed") in _clean_messages(new)

    def test_known_deviations_change_is_still_an_error_with_the_marker(self) -> None:
        new = _marked(_without_alternatives(_CLEAN_BASE)).replace(
            "Not applicable", "One open deviation"
        )
        assert ("ERROR", "section 'Known Deviations' text changed") in _clean_messages(
            new
        )

    def test_decision_change_is_still_a_warning_with_the_marker(self) -> None:
        new = _marked(_without_alternatives(_CLEAN_BASE)).replace(
            "bypass the engine. See", "skip the engine. See"
        )
        severities = {sev for sev, msg in _clean_messages(new) if "'Decision'" in msg}
        assert severities == {"WARNING"}

    def test_marker_naming_a_protected_section_is_an_error_and_exempts_nothing(
        self,
    ) -> None:
        new = _marked(_CLEAN_BASE, "<!-- adr-history-cleanup: Approval -->").replace(
            "repository owner", "someone else"
        )
        messages = _clean_messages(new)
        assert (
            "ERROR",
            "history-cleanup marker names a section that cleanup may not touch: Approval",
        ) in messages
        assert ("ERROR", "section 'Approval' text changed") in messages

    def test_marker_naming_an_unknown_section_is_an_error(self) -> None:
        new = _marked(_CLEAN_BASE, "<!-- adr-history-cleanup: Nonsense -->")
        assert any(
            sev == "ERROR" and msg.endswith(": Nonsense")
            for sev, msg in _clean_messages(new)
        )

    def test_mixed_marker_strips_only_the_permitted_section(self) -> None:
        marker = "<!-- adr-history-cleanup: Alternatives Considered, Approval -->"
        new = _marked(_without_alternatives(_CLEAN_BASE), marker)
        messages = _clean_messages(new)
        assert ("ERROR", "H2 heading sequence changed") not in messages
        assert any(msg.endswith(": Approval") for _sev, msg in messages)
