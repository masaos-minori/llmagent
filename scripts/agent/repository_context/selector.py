#!/usr/bin/env python3
"""scripts/agent/repository_context/selector.py — In-memory BM25 selection.

Ranks the snapshot sections and fills the per-turn token budget in rank order (REQ-003).
The parameters are the approved FTS5 constants recorded as module-level constants, so the
in-memory ranking matches the required persistent index without persisting anything
(Decision D4), and the idf is FTS5's own form rather than the Lucene variant, so the match
holds for a multi-term query and not only a single term. There is no top-k cutoff and the
minimum score is 0 (owner decision of 2026-12-01, UNK-02). Authority preference is a
tie-breaker only, never a score multiplier, and the message role is decided by the framing
module (Decision D4).

No file access, no persistence, no framing here, and no merge in the first
implementation (UNK-03): every selected section is handed to framing individually.
The per-turn counters are recorded on a copy of the snapshot, never on the held one
(Decision D3). Consumers import `select` through the package public API (`__init__.py`).

The fill stage decides only on the exact token count it is given as a callback; the length
estimate is display-only, so without the callback the stage fills nothing and records the
fail-closed reason instead of deciding from an estimate.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable
from dataclasses import replace

from agent.repository_context.models import (
    RepositoryContextSnapshot,
    SelectionResult,
    SnapshotSection,
)

# Approved FTS5 constants, recorded as module-level constants by the owner decision of
# 2026-12-01 (UNK-02); the ADR line that fixes in-memory BM25 does not name the values. Not
# configuration keys (docs/23_agent/agent_08_02_configuration-llm-rag.md:45).
K1 = 1.2
B = 0.75

# Stage names the budget and ranking steps record; the diagnostics rows read them as
# counts and stage names, never as content excerpts.
_NO_MATCH = "no-match"
_BUDGET = "budget"
# Recorded when the fill stage had no exact count to decide on. The estimate path is
# display-only, so the stage cannot name a `budget` drop it never measured.
_EXACT_COUNT_UNAVAILABLE = "exact-count-unavailable"

# Tie-break order on equal scores only (Decision D4). The approved authority set itself
# is defined once by the validator that enforces it (row 2); this map orders the tie, it
# does not redefine membership, and the package must not import the services layer
# (Decision D1), so the order lives here.
_TIE_ORDER = {"canonical": 0, "observed": 1}


def _tokenize(text: str) -> list[str]:
    """Return the ranking terms for one section: casefolded whitespace terms."""
    return text.casefold().split()


def rank_sections(
    snapshot: RepositoryContextSnapshot, query: str
) -> list[SnapshotSection]:
    """Rank the snapshot sections with BM25; the minimum score of 0 drops non-matching ones.

    Sections already carry path, heading, and authority from the loader split, so ranking
    reads no file. A term carried by every section has an idf at the FTS5 zero floor and
    contributes nothing, so a section matching only such a term scores 0 and is dropped by
    the minimum-score rule. Ties are ordered by authority preference, then by the snapshot
    order, so the result is deterministic.
    """
    docs = [_tokenize(section.content) for section in snapshot.sections]
    query_terms = _tokenize(query)
    if not snapshot.sections or not query_terms:
        return []
    total_docs = len(docs)
    avg_dl = sum(len(doc) for doc in docs) / total_docs
    doc_freq = Counter(term for doc in docs for term in set(doc))
    scores: list[float] = []
    for doc in docs:
        score = 0.0
        term_freq = Counter(doc)
        doc_len = len(doc)
        for term in query_terms:
            tf = term_freq.get(term, 0)
            if not tf:
                continue
            df = doc_freq[term]
            # FTS5's idf, not the Lucene `log(1.0 + ...)` variant: the two give different
            # relative term weights, so the ranking diverges for a multi-term query. FTS5
            # computes idf as log((N - n + 0.5) / (n + 0.5)) and never lets it go below the
            # zero floor, so a term present in every document contributes nothing here.
            idf = math.log((total_docs - df + 0.5) / (df + 0.5))
            if idf <= 0.0:
                continue
            denominator = tf + K1 * (1.0 - B + B * doc_len / avg_dl)
            score += idf * (tf * (K1 + 1.0)) / denominator
        scores.append(score)
    order = sorted(
        range(total_docs),
        key=lambda index: (
            -scores[index],
            _TIE_ORDER.get(snapshot.sections[index].authority, len(_TIE_ORDER)),
            index,
        ),
    )
    return [snapshot.sections[index] for index in order if scores[index] > 0.0]


def fill_budget(
    ranked: list[SnapshotSection],
    budget_tokens: int,
    *,
    exact_count: Callable[[str], int] | None = None,
) -> tuple[list[SnapshotSection], int]:
    """Fill the per-turn token budget in rank order; count what does not fit (no merge).

    Returns the selected sections and the number of ranked candidates the budget dropped.
    A section is dropped whole, never truncated or merged with a neighbour (UNK-03).

    The stage decides on *exact_count* only. When it is absent there is no exact count to
    decide on, so the stage fills nothing and counts every ranked candidate as dropped: the
    caller records the fail-closed reason rather than a fill measured from an estimate.
    """
    if exact_count is None:
        return [], len(ranked)
    selected: list[SnapshotSection] = []
    used = 0
    dropped = 0
    for section in ranked:
        cost = exact_count(section.content)
        if used + cost > budget_tokens:
            dropped += 1
            continue
        used += cost
        selected.append(section)
    return selected, dropped


def select(
    snapshot: RepositoryContextSnapshot,
    query: str,
    budget_tokens: int,
    *,
    exact_count: Callable[[str], int] | None = None,
) -> SelectionResult:
    """Run the two stages and record the turn's counters on a copy of the snapshot.

    The held snapshot is never mutated (Decision D3); the copy carries `candidate_count`,
    `selected_count`, and `exclusion_reasons` for the diagnostics rows. Exclusion reasons
    are stage names with counts, so no content excerpt reaches a diagnostic path. Ranking is
    unaffected by the missing callback: only the fill stage fails closed, and it names itself
    `budget` when it dropped measured sections and `exact-count-unavailable` when it could
    not measure any.
    """
    ranked = rank_sections(snapshot, query)
    selected, dropped = fill_budget(ranked, budget_tokens, exact_count=exact_count)
    reasons: list[str] = []
    no_match = len(snapshot.sections) - len(ranked)
    if no_match:
        reasons.append(f"{_NO_MATCH}:{no_match}")
    if dropped:
        stage = _BUDGET if exact_count is not None else _EXACT_COUNT_UNAVAILABLE
        reasons.append(f"{stage}:{dropped}")
    updated = replace(
        snapshot,
        candidate_count=len(ranked),
        selected_count=len(selected),
        exclusion_reasons=tuple(reasons),
    )
    return SelectionResult(selected=tuple(selected), snapshot=updated)
