from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

_TOKEN_RE = re.compile(r"[a-z0-9]+")

_PARAGRAPH_RE = re.compile(r"\n\s*\n")
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def chunk_text(text: str, max_tokens: int = 120) -> list[str]:
    if not text.strip():
        return []

    units: list[str] = []
    for paragraph in _PARAGRAPH_RE.split(text):
        if not paragraph.strip():
            continue
        for sentence in _SENTENCE_RE.split(paragraph):
            sentence = sentence.strip()
            if sentence:
                units.append(sentence)

    if not units:
        return [text.strip()]

    chunks: list[str] = []
    current: list[str] = []
    current_tokens = 0
    for unit in units:
        unit_tokens = len(tokenize(unit))
        if current and current_tokens + unit_tokens > max_tokens:
            chunks.append(" ".join(current))
            current = []
            current_tokens = 0
        current.append(unit)
        current_tokens += unit_tokens
    if current:
        chunks.append(" ".join(current))
    return chunks


@dataclass
class BM25:

    documents: list[str]
    k1: float = 1.5
    b: float = 0.75
    _doc_freqs: list[Counter[str]] = field(default_factory=list, init=False, repr=False)
    _doc_lengths: list[int] = field(default_factory=list, init=False, repr=False)
    _avgdl: float = field(default=0.0, init=False, repr=False)
    _df: Counter[str] = field(default_factory=Counter, init=False, repr=False)
    _n: int = field(default=0, init=False, repr=False)

    def __post_init__(self) -> None:
        for doc in self.documents:
            terms = tokenize(doc)
            freqs: Counter[str] = Counter(terms)
            self._doc_freqs.append(freqs)
            self._doc_lengths.append(len(terms))
            for term in freqs:
                self._df[term] += 1
        self._n = len(self.documents)
        total = sum(self._doc_lengths)
        self._avgdl = total / self._n if self._n else 0.0

    def _idf(self, term: str) -> float:
        df = self._df.get(term, 0)
        return math.log(1 + (self._n - df + 0.5) / (df + 0.5))

    def search(self, query: str, k: int = 5) -> list[tuple[int, float]]:
        query_terms = tokenize(query)
        if not query_terms or self._n == 0 or self._avgdl == 0.0:
            return []

        idfs = {term: self._idf(term) for term in set(query_terms)}
        scored: list[tuple[int, float]] = []
        for idx in range(self._n):
            freqs = self._doc_freqs[idx]
            dl = self._doc_lengths[idx]
            score = 0.0
            for term in query_terms:
                f = freqs.get(term, 0)
                if f == 0:
                    continue
                denom = f + self.k1 * (1 - self.b + self.b * dl / self._avgdl)
                score += idfs[term] * (f * (self.k1 + 1)) / denom
            if score > 0:
                scored.append((idx, score))

        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:k]


def search_pages(query: str, pages: list[dict[str, str]], k: int = 5) -> list[dict[str, Any]]:
    if not query.strip() or not pages:
        return []

    chunks: list[str] = []
    owners: list[str] = []
    for page in pages:
        name = page.get("name", "")
        for chunk in chunk_text(page.get("content", "")):
            chunks.append(chunk)
            owners.append(name)

    if not chunks:
        return []

    bm = BM25(chunks)
    return [
        {"name": owners[idx], "chunk": chunks[idx], "score": score}
        for idx, score in bm.search(query, k=k)
    ]
