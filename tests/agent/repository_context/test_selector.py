"""tests/agent/repository_context/test_selector.py

BM25 selection acceptance for the Repository Context package (REQ-003, Decision D4). Every
case runs through `select`, the entry point row 8 exposes; the two stages stay observable
because the exclusion reasons name the stage that dropped a candidate.

The smoke fixture is the corpus the Completion criteria name: two query terms with different
document frequency, so the fixture is meaningful for the FTS5 comparison. The expected order
is SQLite FTS5's own `bm25` order measured on the same fixture; the recorded alternative is
the order the Lucene idf variant produced before the alignment, kept as the fixture's
discriminativeness check. Asserted values are orders and counts, not score arithmetic.

Section costs are the exact counts the test supplies as the callback, not the length estimate:
the estimate is display-only, so the fill stage must not decide from it.
"""

from __future__ import annotations

import ast
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from agent.repository_context import select
from agent.repository_context.models import RepositoryContextSnapshot, SnapshotSection

pytestmark = pytest.mark.contract

_PACKAGE_ROOT = Path(__file__).resolve().parents[3] / "scripts"
_MODULE = _PACKAGE_ROOT / "agent" / "repository_context" / "selector.py"

# One fixture entry as (path, heading, authority, content).
_Entry = tuple[str, str, str, str]

SMOKE: tuple[_Entry, ...] = (
    (
        "docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md",
        "Ranking",
        "canonical",
        "ranking lives in the index",
    ),
    (
        "docs/23_agent/agent_11_01_memory-overview-and-modes.md",
        "Score",
        "observed",
        "ranking is above ranking and ranking in a long document when measured",
    ),
    (
        "docs/90_deployment/deploy.md",
        "Snapshot",
        "observed",
        "the snapshot is replaced atomically",
    ),
    ("docs/41_db/db_02_schema.md", "Floor", "observed", "idf clamps floors"),
    (
        "docs/23_agent/agent_08_02_configuration-llm-rag.md",
        "Configuration",
        "observed",
        "parameters are not config keys",
    ),
    (
        "docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md",
        "Query",
        "canonical",
        "idf appears once here while ranking ranking ranking ranking dominates a long document",
    ),
    ("docs/41_db/db_02_schema.md", "Content", "observed", "content rows hash"),
)

# Fixture positions (indexes into SMOKE) in the two top ranks.
SMOKE_QUERY = "idf ranking"
SMOKE_FTS_ORDER = (3, 5, 1, 0)
# Recorded from the Lucene form on the same fixture; the fixture must keep distinguishing
# the two forms, so this order must never become the asserted one.
SMOKE_LUCENE_ORDER = (5, 3, 1, 0)

# Budgets chosen from the fixture's recorded costs (6, 17, 8, 4, 7, 21, 4 in fixture order).
SMOKE_ALL_BUDGET = 1000
SMOKE_PARTIAL_BUDGET = 25

# Fixture costs in rank order are 4, 21, 17, 6: budget 25 takes the first two, and the
# same budget read in fixture order would have taken positions 0 and 1 instead.
SMOKE_RANK_SELECTED = (3, 5)

# The costs the exact-count callback reports for the fixture contents, in fixture order. The
# recorded alternative is the length estimate, which agrees with these numbers on the fixture;
# the case that separates the two paths overrides one cost rather than changing these.
SMOKE_EXACT_COSTS = {
    entry[3]: cost for entry, cost in zip(SMOKE, (6, 17, 8, 4, 7, 21, 4), strict=True)
}


def _exact_count(content: str) -> int:
    """Return the exact cost the callback reports for one fixture content.

    Contents outside the recorded map, such as the small fixtures the ranking cases build,
    cost their length: the recorded numbers exist to keep the budget assertions readable.
    """
    recorded = SMOKE_EXACT_COSTS.get(content)
    return recorded if recorded is not None else len(content)


def _snapshot(entries: tuple[_Entry, ...]) -> RepositoryContextSnapshot:
    """Return the snapshot a turn holds, built from fixture entries without file access."""
    return RepositoryContextSnapshot(
        sources=tuple(),
        sections=tuple(
            SnapshotSection(
                path=path,
                heading=heading,
                authority=authority,
                content=content,
                content_hash=f"hash-{position}",
            )
            for position, (path, heading, authority, content) in enumerate(entries)
        ),
    )


def _order(
    snapshot: RepositoryContextSnapshot, selected: tuple[SnapshotSection, ...]
) -> list[int]:
    """Map the selected sections back to fixture positions, by identity not content."""
    return [
        next(
            position
            for position, section in enumerate(snapshot.sections)
            if section is chosen
        )
        for chosen in selected
    ]


def _fts_order(entries: tuple[_Entry, ...], query: str) -> list[int]:
    """Return the fixture positions in SQLite FTS5's own bm25 order."""
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.execute("CREATE VIRTUAL TABLE smoke USING fts5(body)")
        for position, entry in enumerate(entries, start=1):
            connection.execute(
                "INSERT INTO smoke(rowid, body) VALUES (?, ?)", (position, entry[3])
            )
        rows = connection.execute(
            "SELECT rowid FROM smoke WHERE smoke MATCH ? ORDER BY bm25(smoke)",
            (" OR ".join(query.split()),),
        ).fetchall()
    return [row[0] - 1 for row in rows]


# ── step 1: constants, ranking, and the FTS5 comparison ───────────────────────


class TestRanking:
    """Ranking uses the approved constants and reproduces the persistent index's order."""

    def test_rank_order_matches_fts5_bm25_on_the_smoke_fixture(self) -> None:
        snapshot = _snapshot(SMOKE)
        result = select(
            snapshot, SMOKE_QUERY, SMOKE_ALL_BUDGET, exact_count=_exact_count
        )
        assert _order(snapshot, result.selected) == list(SMOKE_FTS_ORDER)
        assert _order(snapshot, result.selected) == _fts_order(SMOKE, SMOKE_QUERY)

    def test_the_smoke_fixture_still_separates_the_two_idf_forms(self) -> None:
        # The fixture is only meaningful for the comparison while the two forms disagree:
        # document frequency 2 and 3 out of 7 sections weight the terms differently.
        assert SMOKE_FTS_ORDER != SMOKE_LUCENE_ORDER
        snapshot = _snapshot(SMOKE)
        assert _order(
            snapshot,
            select(
                snapshot, SMOKE_QUERY, SMOKE_ALL_BUDGET, exact_count=_exact_count
            ).selected,
        ) == list(SMOKE_FTS_ORDER)

    def test_a_term_carried_by_every_section_contributes_nothing(self) -> None:
        # FTS5 clamps idf at zero, so a term in every section carries no weight and the
        # minimum-score rule drops those candidates at the no-match stage.
        entries = (
            ("docs/a.md", "One", "canonical", "snapshot alpha"),
            ("docs/b.md", "Two", "observed", "snapshot beta gamma delta"),
            ("docs/c.md", "Three", "observed", "snapshot epsilon"),
            ("docs/d.md", "Four", "observed", "snapshot zeta eta theta"),
        )
        snapshot = _snapshot(entries)
        result = select(
            snapshot, "snapshot", SMOKE_ALL_BUDGET, exact_count=_exact_count
        )
        assert result.selected == ()
        assert result.snapshot.candidate_count == 0
        assert result.snapshot.exclusion_reasons == ("no-match:4",)
        # FTS5 still reports those rows as matches, so membership is the documented
        # divergence from the order comparison above; only the order is required to agree.
        assert len(_fts_order(entries, "snapshot")) == 4

    def test_terms_are_casefolded(self) -> None:
        snapshot = _snapshot(SMOKE)
        lowered = select(
            snapshot, SMOKE_QUERY, SMOKE_ALL_BUDGET, exact_count=_exact_count
        )
        raised = select(
            snapshot, SMOKE_QUERY.upper(), SMOKE_ALL_BUDGET, exact_count=_exact_count
        )
        assert _order(snapshot, lowered.selected) == _order(snapshot, raised.selected)

    def test_an_empty_query_produces_no_candidates(self) -> None:
        snapshot = _snapshot(SMOKE)
        result = select(snapshot, "", SMOKE_ALL_BUDGET, exact_count=_exact_count)
        assert result.selected == ()
        assert result.snapshot.candidate_count == 0


# ── step 3: authority preference is a tie-breaker only ─────────────────────────


class TestAuthorityTieBreak:
    """Authority orders equal-scoring candidates; it never changes a score (Decision D4)."""

    def test_canonical_ranks_above_observed_on_equal_scores(self) -> None:
        # The observed candidate is placed first in the snapshot, so a result that puts
        # canonical first cannot have come from snapshot position. The rest carry no query
        # term, so they score 0 and are not candidates.
        entries = (
            ("docs/tie.md", "Observed", "observed", "alpha alpha beta gamma"),
            ("docs/tie.md", "Canonical", "canonical", "alpha alpha beta gamma"),
            ("docs/tie.md", "Other", "observed", "delta epsilon"),
            ("docs/tie.md", "Other", "observed", "zeta eta theta iota"),
            ("docs/tie.md", "Other", "observed", "kappa lambda mu nu"),
            ("docs/tie.md", "Other", "observed", "xi omicron pi"),
        )
        snapshot = _snapshot(entries)
        assert _order(
            snapshot,
            select(
                snapshot, "alpha", SMOKE_ALL_BUDGET, exact_count=_exact_count
            ).selected,
        ) == [1, 0]

    def test_equal_scores_and_equal_authority_use_snapshot_position(self) -> None:
        entries = (
            ("docs/tie.md", "First", "canonical", "alpha alpha beta gamma"),
            ("docs/tie.md", "Second", "canonical", "alpha alpha beta gamma"),
            ("docs/tie.md", "Other", "observed", "delta epsilon"),
            ("docs/tie.md", "Other", "observed", "zeta eta theta iota"),
            ("docs/tie.md", "Other", "observed", "kappa lambda mu nu"),
            ("docs/tie.md", "Other", "observed", "xi omicron pi"),
        )
        snapshot = _snapshot(entries)
        assert _order(
            snapshot,
            select(
                snapshot, "alpha", SMOKE_ALL_BUDGET, exact_count=_exact_count
            ).selected,
        ) == [0, 1]

    def test_authority_does_not_promote_a_lower_score(self) -> None:
        # On the smoke fixture the observed candidate scores above a canonical one; the
        # tie-break must not lift the canonical candidate above it.
        snapshot = _snapshot(SMOKE)
        ranked = _order(
            snapshot,
            select(
                snapshot, SMOKE_QUERY, SMOKE_ALL_BUDGET, exact_count=_exact_count
            ).selected,
        )
        assert ranked.index(1) < ranked.index(0)


# ── step 4: the per-turn budget, filled in rank order ──────────────────────────


class TestBudgetFilling:
    """A section that does not fit the budget is dropped whole (UNK-03)."""

    def test_the_budget_is_filled_in_rank_order(self) -> None:
        snapshot = _snapshot(SMOKE)
        result = select(
            snapshot, SMOKE_QUERY, SMOKE_PARTIAL_BUDGET, exact_count=_exact_count
        )
        assert _order(snapshot, result.selected) == list(SMOKE_RANK_SELECTED)
        assert result.snapshot.selected_count == 2
        assert result.snapshot.candidate_count == 4

    def test_a_section_that_does_not_fit_is_dropped_whole(self) -> None:
        snapshot = _snapshot(SMOKE)
        result = select(
            snapshot, SMOKE_QUERY, SMOKE_PARTIAL_BUDGET, exact_count=_exact_count
        )
        # No truncation: every selected section is the fixture entry unchanged, so a
        # dropped section leaves no partial block behind.
        for position in SMOKE_RANK_SELECTED:
            entry = SMOKE[position]
            chosen = snapshot.sections[position]
            assert chosen in result.selected
            assert chosen.content == entry[3]
            assert chosen.path == entry[0]
            assert chosen.authority == entry[2]

    def test_no_merge_keeps_each_selected_section_separate(self) -> None:
        snapshot = _snapshot(SMOKE)
        result = select(
            snapshot, SMOKE_QUERY, SMOKE_PARTIAL_BUDGET, exact_count=_exact_count
        )
        assert len(result.selected) == 2
        positions = _order(snapshot, result.selected)
        # Two neighbours in rank order are still two entries, never one joined block.
        assert positions == [3, 5]
        assert result.selected[0] is snapshot.sections[3]
        assert result.selected[1] is snapshot.sections[5]

    def test_a_zero_budget_selects_nothing_and_counts_every_candidate(self) -> None:
        snapshot = _snapshot(SMOKE)
        result = select(snapshot, SMOKE_QUERY, 0, exact_count=_exact_count)
        assert result.selected == ()
        assert result.snapshot.selected_count == 0
        assert result.snapshot.candidate_count == 4
        assert result.snapshot.exclusion_reasons == ("no-match:3", "budget:4")

    def test_the_fill_decision_follows_the_callback_not_the_length_estimate(
        self,
    ) -> None:
        # One recorded cost is changed so it disagrees with the length ratio for the top-ranked
        # section: that section no longer fits the same budget, so a result that still selected
        # it could only have come from the estimate path.
        costs = dict(SMOKE_EXACT_COSTS)
        costs[SMOKE[3][3]] = 30
        snapshot = _snapshot(SMOKE)
        result = select(
            snapshot, SMOKE_QUERY, SMOKE_PARTIAL_BUDGET, exact_count=costs.__getitem__
        )
        assert _order(snapshot, result.selected) == [5]
        assert result.snapshot.selected_count == 1
        assert result.snapshot.exclusion_reasons == ("no-match:3", "budget:3")

    def test_without_the_callback_the_stage_fills_nothing_and_records_the_fail_closed_reason(
        self,
    ) -> None:
        snapshot = _snapshot(SMOKE)
        result = select(snapshot, SMOKE_QUERY, SMOKE_PARTIAL_BUDGET)
        assert result.selected == ()
        # Ranking is unchanged: the candidates are still counted, only the fill fails closed.
        assert result.snapshot.candidate_count == 4
        assert result.snapshot.selected_count == 0
        assert result.snapshot.exclusion_reasons == (
            "no-match:3",
            "exact-count-unavailable:4",
        )

    def test_the_fail_closed_reason_needs_a_candidate_to_report_on(self) -> None:
        # A term carried by every section has an idf at the FTS5 zero floor, so no candidate
        # reaches the fill stage and the stage has nothing to decide on: it records nothing.
        entries = (
            ("docs/a.md", "One", "canonical", "snapshot alpha"),
            ("docs/b.md", "Two", "observed", "snapshot beta"),
        )
        snapshot = _snapshot(entries)
        result = select(snapshot, "snapshot", SMOKE_PARTIAL_BUDGET)
        assert result.selected == ()
        assert result.snapshot.candidate_count == 0
        assert result.snapshot.exclusion_reasons == ("no-match:2",)

    def test_exclusion_reasons_name_the_stage_and_the_count(self) -> None:
        snapshot = _snapshot(SMOKE)
        result = select(
            snapshot, SMOKE_QUERY, SMOKE_PARTIAL_BUDGET, exact_count=_exact_count
        )
        assert result.snapshot.exclusion_reasons == ("no-match:3", "budget:2")
        for reason in result.snapshot.exclusion_reasons:
            stage, count = reason.split(":")
            assert stage in ("no-match", "budget", "exact-count-unavailable")
            assert count.isdigit()
        # The two stages together account for what was dropped; the selected sections are the
        # remainder, so the counts do not add up to the fixture size.
        assert (
            sum(
                int(reason.split(":")[1])
                for reason in result.snapshot.exclusion_reasons
            )
            == len(SMOKE) - result.snapshot.selected_count
        )


# ── Decision D3: the turn records its counters on a copy ───────────────────────


class TestCountersOnACopy:
    """The snapshot a turn holds is never mutated."""

    def test_the_held_snapshot_keeps_its_counters(self) -> None:
        snapshot = _snapshot(SMOKE)
        result = select(
            snapshot, SMOKE_QUERY, SMOKE_PARTIAL_BUDGET, exact_count=_exact_count
        )
        assert result.snapshot is not snapshot
        assert snapshot.candidate_count == 0
        assert snapshot.selected_count == 0
        assert snapshot.exclusion_reasons == ()
        assert result.snapshot.candidate_count == 4
        assert result.snapshot.selected_count == 2

    def test_the_copy_carries_the_same_sections_as_the_held_snapshot(self) -> None:
        snapshot = _snapshot(SMOKE)
        result = select(
            snapshot, SMOKE_QUERY, SMOKE_PARTIAL_BUDGET, exact_count=_exact_count
        )
        assert result.snapshot.sections == snapshot.sections


# ── step 1 scope: no file access and no persistence in this module ─────────────


class TestModuleBoundary:
    """Ranking reads only the snapshot it is handed."""

    def test_the_module_reads_no_file_and_persists_nothing(self) -> None:
        tree = ast.parse(_MODULE.read_text(encoding="utf-8"))
        modules: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                modules.append(node.module)
            elif isinstance(node, ast.Import):
                modules.extend(alias.name for alias in node.names)
        forbidden = {
            "os",
            "pathlib",
            "sqlite3",
            "tempfile",
            "agent.db",
            "agent.repository_context.loader",
            "agent.repository_context.framing",
            # The estimate path is display-only, so the selector must not read it here.
            "shared.token_estimation",
        }
        assert sorted(set(modules) & forbidden) == []
        assert sorted(modules) == [
            "__future__",
            "agent.repository_context.models",
            "collections",
            "collections.abc",
            "dataclasses",
            "math",
        ]

    def test_the_parameters_are_module_level_constants_not_configuration_keys(
        self,
    ) -> None:
        # `docs/23_agent/agent_08_02_configuration-llm-rag.md:45` keeps the BM25 parameters
        # out of configuration, so they must be literal values assigned at module level.
        tree = ast.parse(_MODULE.read_text(encoding="utf-8"))
        constants = {
            target.id: node.value
            for node in tree.body
            if isinstance(node, ast.Assign)
            for target in node.targets
            if isinstance(target, ast.Name)
        }
        assert isinstance(constants["K1"], ast.Constant) and isinstance(
            constants["B"], ast.Constant
        )
        assert (constants["K1"].value, constants["B"].value) == (1.2, 0.75)
