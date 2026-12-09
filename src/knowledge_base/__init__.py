"""Paket modul knowledge base dan vector semantic search (Milestone 3)."""

from src.knowledge_base.pdf_parser import (
    PDFParser,
    ParsedDocument,
    strip_running_headers_footers,
)
from src.knowledge_base.chunker import (
    TextChunker,
    ChunkingConfig,
    DocumentChunk,
    extract_section_heading,
)
from src.knowledge_base.embedding_service import (
    BaseEmbeddingService,
    SentenceTransformerEmbeddingService,
)
from src.knowledge_base.vector_store import VectorStore, SearchResultItem
from src.knowledge_base.bm25 import BM25Corpus, compute_lexical_score
from src.knowledge_base.evaluation import compute_ir_metrics
from src.knowledge_base.retriever import (
    SemanticRetriever,
    RetrievalResult,
    QueryStatus,
    SearchMode,
)

__all__ = [
    "PDFParser",
    "ParsedDocument",
    "strip_running_headers_footers",
    "TextChunker",
    "ChunkingConfig",
    "DocumentChunk",
    "extract_section_heading",
    "BaseEmbeddingService",
    "SentenceTransformerEmbeddingService",
    "VectorStore",
    "SearchResultItem",
    "BM25Corpus",
    "compute_ir_metrics",
    "SemanticRetriever",
    "RetrievalResult",
    "QueryStatus",
    "SearchMode",
    "compute_lexical_score",
]
