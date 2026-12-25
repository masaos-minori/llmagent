"""scripts/rag/sudachi_tokenizer.py — Sudachi tokenizer shared by chunking and retrieval.
Index and query tokens come from one dictionary and split mode. sudachipy is imported
inside the functions only, so importing this module does not load it.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol, cast

from shared.runtime_paths import resolve_sudachi_dict_path


class _Token(Protocol):
    """A Sudachi morpheme: the two operations the RAG code uses.

    Captures them so no third-party Sudachi type leaks into the typed path
    (ragcrv006, REQ-006).
    """

    def part_of_speech(self) -> list[str]: ...
    def normalized_form(self) -> str: ...


class Tokenizer(Protocol):
    """Sudachi-compatible tokenizer adapter behind a local Protocol.

    ``mode`` is the ``SplitMode`` forwarded to ``tokenize``; the only permitted
    value is the one ``split_mode_c()`` returns (chunkrev011, REQ-003).
    """

    def tokenize(self, text: str, mode: object) -> Iterable[_Token]: ...


def split_mode_c() -> object:
    """Return SplitMode.C: longest compound unit, optimal for downstream NLP tasks."""
    from sudachipy import tokenizer as sudachi_tok

    return sudachi_tok.Tokenizer.SplitMode.C


def build_sudachi_tokenizer() -> Tokenizer:
    """Build the Sudachi tokenizer: resolve the dictionary path and create it.

    The single construction seam (chunkrev011, REQ-001). The resolver's value is
    forwarded verbatim, and a dictionary failure raises here.
    """
    from sudachipy import dictionary as sudachi_dict

    return cast(
        Tokenizer, sudachi_dict.Dictionary(dict=resolve_sudachi_dict_path()).create()
    )
