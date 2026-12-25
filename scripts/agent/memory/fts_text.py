#!/usr/bin/env python3
"""scripts/agent/memory/fts_text.py — Segment Japanese text for the memory full-text index.

The index and the query share one rule: each Japanese run is replaced by Sudachi
normalized forms (split mode C, plus the split mode A parts that differ), because the
FTS tokenizer reads an unsegmented Japanese run as a single term. All other text stays
unchanged. A segmentation failure falls back to the raw text.
"""

from __future__ import annotations

import logging
import re
import threading
from typing import Any

from shared.runtime_paths import resolve_sudachi_dict_path

logger = logging.getLogger(__name__)

# Hiragana, katakana (full and half width), CJK ideographs, iteration and closing marks.
_JAPANESE_RUN = re.compile("([぀-ヿ㐀-䶿一-鿿豈-﫿ｦ-ﾟ々〆〇]+)")

# Characters handed to the tokenizer at once; Sudachi refuses very long input.
_PIECE_CHARS = 4000

_CONTENT_POS = frozenset({"名詞", "動詞", "形容詞", "形状詞"})

# Normalized forms of words too light to search for: do, be, exist, become, good, thing.
_QUERY_STOP_FORMS = frozenset(
    {
        "為る",
        "する",
        "居る",
        "いる",
        "有る",
        "ある",
        "成る",
        "なる",
        "良い",
        "よい",
        "事",
        "こと",
        "出来る",
        "できる",
        "物",
        "もの",
        "為",
        "ため",
        "様",
        "よう",
    }
)

# English function words; technical terms are never listed here.
_ENGLISH_STOP_WORDS = frozenset(
    (
        "a an the is are was were be been being am do does did doing have has had of in on "
        "at to for from by with about as into and or but not no it its this that these "
        "those i you he she we they them my your our their me us what which who whom how "
        "why when where can could will would shall should may might must if then than so "
        "there here all any some"
    ).split()
)

_tokenizer: Any = None
_split_modes: tuple[Any, ...] = ()
_load_lock = threading.Lock()


def _morphemes(run: str) -> list[tuple[str, str]]:
    """Return (normalized form, part of speech) for a Japanese run.

    The mode C words come first, then the mode A parts that mode C does not yield.
    """
    global _tokenizer, _split_modes
    with _load_lock:
        if _tokenizer is None:
            from sudachipy import dictionary, tokenizer

            _split_modes = (
                tokenizer.Tokenizer.SplitMode.C,
                tokenizer.Tokenizer.SplitMode.A,
            )
            _tokenizer = dictionary.Dictionary(
                dict=resolve_sudachi_dict_path()
            ).create()
        words: list[tuple[str, str]] = []
        parts: list[tuple[str, str]] = []
        for start in range(0, len(run), _PIECE_CHARS):
            piece = run[start : start + _PIECE_CHARS]
            for target, mode in zip((words, parts), _split_modes, strict=True):
                target.extend(
                    (m.normalized_form(), m.part_of_speech()[0])
                    for m in _tokenizer.tokenize(piece, mode)
                )
    seen = {form for form, _ in words}
    return words + [(form, pos) for form, pos in parts if form not in seen]


def _segmented(run: str) -> list[tuple[str, str]] | None:
    try:
        return _morphemes(run)
    except Exception as exc:  # noqa: BLE001 — a tokenizer fault must not block a write or a search
        logger.warning("Japanese segmentation failed; using the raw text: %s", exc)
        return None


def index_text(text: str) -> str:
    """Return the form of *text* that is written to the full-text index."""
    pieces = _JAPANESE_RUN.split(text)
    # Odd positions are the captured Japanese runs.
    for i in range(1, len(pieces), 2):
        morphemes = _segmented(pieces[i])
        if morphemes is not None:
            pieces[i] = f" {' '.join(form for form, _ in morphemes)} "
    return "".join(pieces)


def query_terms(text: str) -> list[str]:
    """Return the search terms of *text*: content words only, without stop words."""
    terms: list[str] = []
    for i, piece in enumerate(_JAPANESE_RUN.split(text)):
        if i % 2 == 0:
            terms.extend(
                word
                for word in re.findall(r"\w+", piece)
                if word.lower() not in _ENGLISH_STOP_WORDS
            )
            continue
        morphemes = _segmented(piece)
        if morphemes is None:
            terms.append(piece)
            continue
        for form, pos in morphemes:
            if pos in _CONTENT_POS and form not in _QUERY_STOP_FORMS:
                terms.extend(re.findall(r"\w+", form))
    return list(dict.fromkeys(terms))
