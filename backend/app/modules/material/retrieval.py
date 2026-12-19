"""Simple retrieval over course materials: split the text into chunks and rank them with BM25.

No vector database is used. Chunks keep the page or slide location taken from the markers
that the extractor wrote into `raw_text`.
"""
import math
import re
from collections import Counter
from dataclasses import dataclass

from app.modules.material.extractor import MARKER_PATTERN
from app.modules.material.repository import MaterialRepository

_WORD = re.compile(r"\w+", re.UNICODE)

_STOPWORDS = frozenset(
    """a an and are as at be but by for from has have how i if in into is it its of on or that the their
    them then there these they this to was we were what when where which who why will with you your do does
    did can could should would about not no yes so than too very also ise ve veya bir bu şu o da de ile için
    mi mı mu mü ne nasıl neden hangi kadar gibi çok daha en""".split()
)


def tokenize(text: str) -> list[str]:
    return [t for t in _WORD.findall(text.casefold()) if len(t) > 1 and t not in _STOPWORDS]


@dataclass(frozen=True)
class Chunk:
    material_id: int
    material_title: str
    location: str | None  # e.g. "slide 6" or "page 4"
    text: str


@dataclass(frozen=True)
class ScoredChunk:
    chunk: Chunk
    score: float


def split_into_chunks(material_id: int, title: str, raw_text: str, max_chars: int = 1200) -> list[Chunk]:
    chunks: list[Chunk] = []
    # re.split with two capture groups returns [text, kind, number, text, kind, number, ...]
    parts = MARKER_PATTERN.split(raw_text)
    segments: list[tuple[str | None, str]] = [(None, parts[0])]
    for i in range(1, len(parts), 3):
        segments.append((f"{parts[i]} {parts[i + 1]}", parts[i + 2]))
    for location, segment in segments:
        buffer = ""
        for paragraph in re.split(r"\n\s*\n|\n", segment):
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            while len(paragraph) > max_chars:  # a very long line is cut into pieces
                if buffer:
                    chunks.append(Chunk(material_id, title, location, buffer))
                    buffer = ""
                chunks.append(Chunk(material_id, title, location, paragraph[:max_chars]))
                paragraph = paragraph[max_chars:]
            if buffer and len(buffer) + len(paragraph) + 1 > max_chars:
                chunks.append(Chunk(material_id, title, location, buffer))
                buffer = ""
            buffer = f"{buffer}\n{paragraph}" if buffer else paragraph
        if buffer:
            chunks.append(Chunk(material_id, title, location, buffer))
    return chunks


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self._term_freqs = [Counter(tokenize(c.text)) for c in chunks]
        self._lengths = [sum(tf.values()) for tf in self._term_freqs]
        self._avg_length = (sum(self._lengths) / len(chunks)) if chunks else 0.0
        document_freq: Counter[str] = Counter()
        for tf in self._term_freqs:
            document_freq.update(tf.keys())
        total = len(chunks)
        self._idf = {
            term: math.log(1 + (total - df + 0.5) / (df + 0.5)) for term, df in document_freq.items()
        }

    def search(self, query: str, top_k: int = 5) -> list[ScoredChunk]:
        terms = set(tokenize(query))
        scored: list[ScoredChunk] = []
        for index, tf in enumerate(self._term_freqs):
            score = 0.0
            norm = 1 - self.b + self.b * (self._lengths[index] / self._avg_length if self._avg_length else 0)
            for term in terms:
                freq = tf.get(term)
                if freq:
                    score += self._idf[term] * (freq * (self.k1 + 1)) / (freq + self.k1 * norm)
            if score > 0:
                scored.append(ScoredChunk(self.chunks[index], score))
        scored.sort(key=lambda s: s.score, reverse=True)
        return scored[:top_k]


class RetrievalService:
    def __init__(self, materials: MaterialRepository) -> None:
        self.materials = materials

    def build_index(self, course_id: int) -> BM25Index:
        chunks: list[Chunk] = []
        for material in self.materials.list_by_course(course_id):
            chunks.extend(split_into_chunks(material.id, material.title, material.raw_text))
        return BM25Index(chunks)

    def search(self, course_id: int, query: str, top_k: int = 5) -> list[ScoredChunk]:
        return self.build_index(course_id).search(query, top_k)
