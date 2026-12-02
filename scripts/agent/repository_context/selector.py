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
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import replace

from shared.token_estimation import RATIO_TEXT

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

# Tie-break order on equal scores only (Decision D4). The approved authority set itself
# is defined once by the validator that enforces it (row 2); this map orders the tie, it
# does not redefine membership, and the package must not import the services layer
# (Decision D1), so the order lives here.
_TIE_ORDER = {"canonical": 0, "observed": 1}


def _tokenize(text: str) -> list[str]:
    """Return the ranking terms for one section: casefolded whitespace terms."""
    return text.casefold().split()


def _token_count(text: str) -> int:
    """Estimate tokens with the ratio convention /context reports through (RATIO_TEXT)."""
    return int(len(text) / RATIO_TEXT)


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
    ranked: list[SnapshotSection], budget_tokens: int
) -> tuple[list[SnapshotSection], int]:
    """Fill the per-turn token budget in rank order; count what does not fit (no merge).

    Returns the selected sections and the number of ranked candidates the budget dropped.
    A section is dropped whole, never truncated or merged with a neighbour (UNK-03).
    """
    selected: list[SnapshotSection] = []
    used = 0
    dropped = 0
    for section in ranked:
        cost = _token_count(section.content)
        if used + cost > budget_tokens:
            dropped += 1
            continue
        used += cost
        selected.append(section)
    return selected, dropped


def select(
    snapshot: RepositoryContextSnapshot, query: str, budget_tokens: int
) -> SelectionResult:
    """Run the two stages and record the turn's counters on a copy of the snapshot.

    The held snapshot is never mutated (Decision D3); the copy carries `candidate_count`,
    `selected_count`, and `exclusion_reasons` for the diagnostics rows. Exclusion reasons
    are stage names with counts, so no content excerpt reaches a diagnostic path.
    """
    ranked = rank_sections(snapshot, query)
    selected, budget_dropped = fill_budget(ranked, budget_tokens)
    reasons: list[str] = []
    no_match = len(snapshot.sections) - len(ranked)
    if no_match:
        reasons.append(f"{_NO_MATCH}:{no_match}")
    if budget_dropped:
        reasons.append(f"{_BUDGET}:{budget_dropped}")
    updated = replace(
        snapshot,
        candidate_count=len(ranked),
        selected_count=len(selected),
        exclusion_reasons=tuple(reasons),
    )
    return SelectionResult(selected=tuple(selected), snapshot=updated)
