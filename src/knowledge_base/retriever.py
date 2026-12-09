"""Modul temu balik semantik dan pencarian hibrida (True Hybrid Search: Dense + BM25) dengan ambang batas."""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

from src.knowledge_base.bm25 import BM25Corpus, compute_lexical_score, tokenize
from src.knowledge_base.vector_store import SearchResultItem, VectorStore


class QueryStatus(str, Enum):
    """Status hasil evaluasi kueri semantik."""

    ACCEPTED = "accepted"
    REJECTED_OOD = "rejected_out_of_domain"
    EMPTY_QUERY = "empty_query"
    NO_RESULTS = "no_results"


class SearchMode(str, Enum):
    """Mode pencarian temu balik."""

    HYBRID = "hybrid"      # Dense semantic + BM25 lexical matching (Default)
    SEMANTIC = "semantic"  # 100% Dense vector similarity
    LEXICAL = "lexical"    # 100% BM25 full-corpus keyword matching


@dataclass(frozen=True)
class RetrievalResult:
    """Representasi hasil temu balik semantik/hibrida untuk sebuah kueri."""

    query: str
    status: QueryStatus
    items: List[SearchResultItem]
    top_score: float
    threshold: float
    mode: SearchMode = SearchMode.HYBRID
    rejection_reason: Optional[str] = None

    @property
    def is_accepted(self) -> bool:
        """Mengembalikan True jika kueri diterima dalam domain kebencanaan."""
        return self.status == QueryStatus.ACCEPTED


def _rescore_item(item: SearchResultItem, final_score: float) -> SearchResultItem:
    return SearchResultItem(
        chunk_id=item.chunk_id,
        text=item.text,
        source_file=item.source_file,
        doc_title=item.doc_title,
        doc_type=item.doc_type,
        page_number=item.page_number,
        chunk_index=item.chunk_index,
        similarity_score=final_score,
        distance=round(max(0.0, 1.0 - final_score), 4),
        section_heading=item.section_heading,
    )


class SemanticRetriever:
    """Mesin temu balik semantik dan hibrida (ChromaDB + BM25) dengan deteksi OOD."""

    DEFAULT_THRESHOLD = 0.50
    DEFAULT_ALPHA = 0.70

    def __init__(
        self,
        vector_store: Optional[VectorStore] = None,
        threshold: float = DEFAULT_THRESHOLD,
        default_alpha: float = DEFAULT_ALPHA,
    ):
        self.vector_store = vector_store or VectorStore()
        self.threshold = float(threshold)
        self.default_alpha = float(default_alpha)
        self._bm25_corpus: Optional[BM25Corpus] = None
        self._bm25_count: int = -1

    def _get_bm25_corpus(self) -> BM25Corpus:
        """Membangun atau menyegarkan indeks BM25 seluruh korpus saat jumlah chunk berubah."""
        current_count = self.vector_store.count()
        if self._bm25_corpus is None or self._bm25_count != current_count:
            self._bm25_corpus = BM25Corpus(self.vector_store.get_all_documents())
            self._bm25_count = current_count
        return self._bm25_corpus

    def _compute_missing_dense_scores(
        self, query_vec: List[float], missing_ids: List[str]
    ) -> Dict[str, float]:
        """Menghitung kemiripan kosinus dense untuk kandidat BM25 di luar top-K vektor awal."""
        if not missing_ids:
            return {}
        emb_map = self.vector_store.get_embeddings_by_ids(missing_ids)
        if not emb_map:
            return {}
        return {
            cid: round(max(0.0, min(1.0, sum(q * d for q, d in zip(query_vec, doc_vec)))), 4)
            for cid, doc_vec in emb_map.items()
        }

    @staticmethod
    def _build_where_filter(
        doc_type: Optional[str], source_file: Optional[str]
    ) -> Optional[Dict[str, Any]]:
        conditions: List[Dict[str, Any]] = []
        if doc_type:
            conditions.append({"doc_type": doc_type})
        if source_file:
            conditions.append({"source_file": source_file})
        if len(conditions) == 1:
            return conditions[0]
        if len(conditions) > 1:
            return {"$and": conditions}
        return None

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        doc_type: Optional[str] = None,
        source_file: Optional[str] = None,
        min_threshold: Optional[float] = None,
        mode: SearchMode = SearchMode.HYBRID,
        alpha: Optional[float] = None,
    ) -> RetrievalResult:
        """Melakukan temu balik hibrida / semantik / leksikal dengan ambang batas presisi."""
        effective_threshold = float(min_threshold if min_threshold is not None else self.threshold)
        effective_alpha = float(alpha if alpha is not None else self.default_alpha)
        cleaned_query = query.strip() if query else ""

        if not cleaned_query:
            return RetrievalResult(
                query=query,
                status=QueryStatus.EMPTY_QUERY,
                items=[],
                top_score=0.0,
                threshold=effective_threshold,
                mode=mode,
                rejection_reason="Kueri tidak boleh kosong atau hanya berupa spasi.",
            )

        total_docs = self.vector_store.count()
        if total_docs == 0:
            return RetrievalResult(
                query=query,
                status=QueryStatus.NO_RESULTS,
                items=[],
                top_score=0.0,
                threshold=effective_threshold,
                mode=mode,
                rejection_reason="Basis data vektor masih kosong.",
            )

        where_filter = self._build_where_filter(doc_type, source_file)
        candidate_limit = min(total_docs, max(top_k * 5, 25))

        if mode == SearchMode.SEMANTIC:
            scored_items = self.vector_store.query(
                query_text=cleaned_query, n_results=top_k, where=where_filter
            )
            if not scored_items:
                return RetrievalResult(
                    query=query,
                    status=QueryStatus.NO_RESULTS,
                    items=[],
                    top_score=0.0,
                    threshold=effective_threshold,
                    mode=mode,
                    rejection_reason="Tidak ditemukan dokumen yang cocok dengan kriteria filter.",
                )

        elif mode == SearchMode.LEXICAL:
            bm25 = self._get_bm25_corpus()
            has_docs, lex_hits = bm25.search(
                cleaned_query, limit=top_k, doc_type=doc_type, source_file=source_file
            )
            if not has_docs:
                return RetrievalResult(
                    query=query,
                    status=QueryStatus.NO_RESULTS,
                    items=[],
                    top_score=0.0,
                    threshold=effective_threshold,
                    mode=mode,
                    rejection_reason="Tidak ditemukan dokumen yang cocok dengan kriteria filter.",
                )
            scored_items = [_rescore_item(item, score) for item, score in lex_hits]

        else:
            bm25 = self._get_bm25_corpus()
            query_vec = self.vector_store.embedding_service.embed_query(cleaned_query)
            dense_hits = self.vector_store.query(
                query_text=cleaned_query,
                n_results=candidate_limit,
                where=where_filter,
                query_embedding=query_vec,
            )
            has_docs, lex_hits = bm25.search(
                cleaned_query, limit=candidate_limit, doc_type=doc_type, source_file=source_file
            )
            if not dense_hits and not has_docs:
                return RetrievalResult(
                    query=query,
                    status=QueryStatus.NO_RESULTS,
                    items=[],
                    top_score=0.0,
                    threshold=effective_threshold,
                    mode=mode,
                    rejection_reason="Tidak ditemukan dokumen yang cocok dengan kriteria filter.",
                )

            candidate_map: Dict[str, SearchResultItem] = {it.chunk_id: it for it in dense_hits}
            dense_scores: Dict[str, float] = {it.chunk_id: it.similarity_score for it in dense_hits}
            lex_scores: Dict[str, float] = {it.chunk_id: sc for it, sc in lex_hits}

            missing_ids = [it.chunk_id for it, _ in lex_hits if it.chunk_id not in candidate_map]
            for it, _ in lex_hits:
                candidate_map.setdefault(it.chunk_id, it)
            if missing_ids:
                dense_scores.update(self._compute_missing_dense_scores(query_vec, missing_ids))

            query_tokens = tokenize(cleaned_query, remove_stopwords=True)
            scored_items = []
            for cid, item in candidate_map.items():
                dense_sim = dense_scores.get(cid, 0.0)
                if cid in lex_scores:
                    lex_score = lex_scores[cid]
                else:
                    c_idx = bm25.id_to_idx.get(cid)
                    lex_score = (
                        bm25.score_index(cleaned_query, query_tokens, c_idx)
                        if c_idx is not None
                        else compute_lexical_score(cleaned_query, item.text)
                    )
                final_score = round(
                    (effective_alpha * dense_sim) + ((1.0 - effective_alpha) * lex_score), 4
                )
                scored_items.append(_rescore_item(item, final_score))

        scored_items.sort(key=lambda x: x.similarity_score, reverse=True)
        top_candidates = scored_items[:top_k]
        top_score = top_candidates[0].similarity_score if top_candidates else 0.0

        if top_score < effective_threshold:
            return RetrievalResult(
                query=query,
                status=QueryStatus.REJECTED_OOD,
                items=[],
                top_score=top_score,
                threshold=effective_threshold,
                mode=mode,
                rejection_reason=(
                    f"Kueri berada di luar domain kebencanaan (skor kemiripan tertinggi {top_score:.4f} "
                    f"berada di bawah ambang batas {effective_threshold:.4f})."
                ),
            )

        filtered_items = [it for it in top_candidates if it.similarity_score >= effective_threshold]
        return RetrievalResult(
            query=query,
            status=QueryStatus.ACCEPTED,
            items=filtered_items,
            top_score=top_score,
            threshold=effective_threshold,
            mode=mode,
            rejection_reason=None,
        )

    def batch_retrieve(
        self,
        queries: List[str],
        top_k: int = 5,
        min_threshold: Optional[float] = None,
        mode: SearchMode = SearchMode.HYBRID,
        alpha: Optional[float] = None,
    ) -> List[RetrievalResult]:
        """Melakukan temu balik untuk sekumpulan kueri secara berurutan."""
        return [
            self.retrieve(
                q, top_k=top_k, min_threshold=min_threshold, mode=mode, alpha=alpha
            )
            for q in queries
        ]
