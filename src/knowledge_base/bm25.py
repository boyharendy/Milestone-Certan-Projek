"""Indeks BM25 ringan di memori untuk pencarian leksikal seluruh korpus."""

from collections import Counter
import math
import re
from typing import Dict, List, Optional, Tuple

from src.knowledge_base.vector_store import SearchResultItem


_BM25_STOPWORDS = frozenset({
    "di", "ke", "dari", "dan", "atau", "yang", "untuk", "pada", "dalam",
    "dengan", "ini", "itu", "adalah", "akan", "saat", "oleh", "sebagai",
    "bagi", "apa", "cara", "agar", "serta", "juga", "dapat", "harus",
})


def tokenize(text: str, *, remove_stopwords: bool = False) -> List[str]:
    """Menokenisasi teks menjadi kata lowercase dengan panjang minimal 2 karakter."""
    if not text:
        return []
    tokens = [t for t in re.findall(r"\b\w+\b", text.lower()) if len(t) >= 2]
    if remove_stopwords:
        filtered = [t for t in tokens if t not in _BM25_STOPWORDS]
        return filtered or tokens
    return tokens


def compute_lexical_score(query: str, document_text: str) -> float:
    """Menghitung skor kecocokan leksikal berbasis token overlap dan term frequency."""
    query_tokens = tokenize(query)
    doc_tokens = tokenize(document_text)
    if not query_tokens or not doc_tokens:
        return 0.0

    doc_counter = Counter(doc_tokens)
    total_doc_tokens = len(doc_tokens)

    unique_query_tokens = set(query_tokens)
    matched_tokens = sum(1 for t in unique_query_tokens if t in doc_counter)
    overlap_ratio = matched_tokens / len(unique_query_tokens)

    tf_sum = sum(doc_counter[t] for t in unique_query_tokens if t in doc_counter)
    tf_normalized = tf_sum / (total_doc_tokens ** 0.5)

    raw_score = (0.70 * overlap_ratio) + (0.30 * min(1.0, tf_normalized / 2.0))
    return round(max(0.0, min(1.0, raw_score)), 4)


class BM25Corpus:
    """Indeks Okapi BM25 di memori untuk pencarian leksikal seluruh korpus ChromaDB."""

    def __init__(self, items: List[SearchResultItem], k1: float = 1.5, b: float = 0.75):
        self.items = items
        self.k1 = k1
        self.b = b
        self.doc_tfs: List[Counter[str]] = []
        self.doc_lens: List[int] = []
        self.id_to_idx: Dict[str, int] = {}
        df: Counter[str] = Counter()

        for idx, item in enumerate(items):
            tokens = tokenize(item.text, remove_stopwords=True)
            tf = Counter(tokens)
            self.doc_tfs.append(tf)
            self.doc_lens.append(len(tokens))
            self.id_to_idx[item.chunk_id] = idx
            for term in tf.keys():
                df[term] += 1

        n_docs = len(items)
        self.avgdl = (sum(self.doc_lens) / n_docs) if n_docs > 0 else 1.0
        self.idf: Dict[str, float] = {
            term: math.log(1.0 + ((n_docs - freq + 0.5) / (freq + 0.5)))
            for term, freq in df.items()
        }

    def score_index(self, query: str, query_tokens: List[str], idx: int) -> float:
        """Menghitung skor leksikal terkalibrasi (Okapi BM25 jenuh + overlap) pada dokumen ke-idx."""
        tf = self.doc_tfs[idx]
        dl = self.doc_lens[idx]
        unique_terms = set(query_tokens)
        if dl == 0 or not unique_terms:
            return 0.0

        bm25_raw = 0.0
        for term in unique_terms:
            freq = tf.get(term, 0)
            if freq == 0:
                continue
            idf = self.idf.get(term, 0.0)
            denom = freq + self.k1 * (1.0 - self.b + self.b * (dl / (self.avgdl or 1.0)))
            bm25_raw += idf * ((freq * (self.k1 + 1.0)) / denom)

        # Faktor saturasi berskala jumlah term unik kueri agar kueri pendek & panjang seimbang
        k_sat = 1.5 * len(unique_terms)
        bm25_sat = bm25_raw / (bm25_raw + k_sat) if bm25_raw > 0 else 0.0
        filtered_query = " ".join(query_tokens)
        lex_overlap = compute_lexical_score(filtered_query, self.items[idx].text)
        return round(max(0.0, min(1.0, (0.55 * bm25_sat) + (0.45 * lex_overlap))), 4)

    def search(
        self,
        query: str,
        limit: int,
        doc_type: Optional[str] = None,
        source_file: Optional[str] = None,
    ) -> Tuple[bool, List[Tuple[SearchResultItem, float]]]:
        """Menjalankan pencarian BM25 pada seluruh dokumen yang cocok dengan filter metadata."""
        query_tokens = tokenize(query, remove_stopwords=True)
        has_matching_docs = False
        scored: List[Tuple[SearchResultItem, float]] = []

        for idx, item in enumerate(self.items):
            if doc_type and item.doc_type != doc_type:
                continue
            if source_file and item.source_file != source_file:
                continue
            has_matching_docs = True
            score = self.score_index(query, query_tokens, idx)
            if score > 0.0:
                scored.append((item, score))

        scored.sort(key=lambda pair: pair[1], reverse=True)
        return has_matching_docs, scored[:limit]
