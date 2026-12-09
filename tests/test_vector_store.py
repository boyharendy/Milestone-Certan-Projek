"""Unit test untuk penyimpanan vektor persisten ChromaDB (src/knowledge_base/vector_store.py).

Prinsip TDD (Test-Driven Development):
Memvalidasi inisialisasi persisten, indexing batch, query kesamaan kosinus,
filtering metadata, dan persistensi data antar-sesi.
"""

from pathlib import Path
import pytest
from src.knowledge_base.chunker import DocumentChunk
from src.knowledge_base.embedding_service import BaseEmbeddingService, DummyEmbeddingService
from src.knowledge_base.vector_store import VectorStore, SearchResultItem


@pytest.fixture
def dummy_embedding():
    """Embedding tiruan berdimensi 4 untuk pengujian unit yang cepat dan deterministik."""
    return DummyEmbeddingService(dimension=4)


@pytest.fixture
def sample_chunks():
    """Sampel DocumentChunk untuk pengujian indexing."""
    return [
        DocumentChunk(
            chunk_id="sop_tsunami_p1_c0",
            text="Prosedur operasional standar aktivasi sirine peringatan dini tsunami di pesisir Banda Aceh.",
            source_file="sop_tsunami.pdf",
            doc_title="SOP Kesiapsiagaan Tsunami",
            doc_type="SOP_Operasional",
            page_number=1,
            chunk_index=0,
            char_count=95,
            word_count=12,
        ),
        DocumentChunk(
            chunk_id="sop_tsunami_p2_c1",
            text="Pusdalops BPBD mengoordinasikan rute evakuasi warga menuju Tempat Evakuasi Sementara.",
            source_file="sop_tsunami.pdf",
            doc_title="SOP Kesiapsiagaan Tsunami",
            doc_type="SOP_Operasional",
            page_number=2,
            chunk_index=1,
            char_count=85,
            word_count=10,
        ),
        DocumentChunk(
            chunk_id="qanun_pb_p5_c2",
            text="Qanun Aceh menetapkan regulasi kelembagaan dan pendanaan darurat penanggulangan bencana.",
            source_file="qanun_pb.pdf",
            doc_title="Qanun Penanggulangan Bencana",
            doc_type="Regulasi_Hukum",
            page_number=5,
            chunk_index=2,
            char_count=87,
            word_count=10,
        ),
    ]


class TestVectorStore:
    """Pengujian fungsionalitas VectorStore ChromaDB persisten."""

    def test_init_and_count_empty(self, tmp_path, dummy_embedding):
        store = VectorStore(persist_dir=str(tmp_path), embedding_service=dummy_embedding)
        assert store.count() == 0

    def test_add_chunks_and_query(self, tmp_path, dummy_embedding, sample_chunks):
        store = VectorStore(persist_dir=str(tmp_path), embedding_service=dummy_embedding)
        inserted = store.add_chunks(sample_chunks)
        assert inserted == 3
        assert store.count() == 3

        # Uji query temu balik
        results = store.query(query_text="aktivasi sirine tsunami", n_results=2)
        assert len(results) == 2
        assert isinstance(results[0], SearchResultItem)
        assert results[0].chunk_id in [c.chunk_id for c in sample_chunks]
        assert results[0].doc_type in ["SOP_Operasional", "Regulasi_Hukum"]
        assert 0.0 <= results[0].similarity_score <= 1.0

    def test_metadata_filtering(self, tmp_path, dummy_embedding, sample_chunks):
        store = VectorStore(persist_dir=str(tmp_path), embedding_service=dummy_embedding)
        store.add_chunks(sample_chunks)

        # Query dengan filter hanya doc_type = Regulasi_Hukum
        results = store.query(
            query_text="bencana",
            n_results=5,
            where={"doc_type": "Regulasi_Hukum"},
        )
        assert len(results) == 1
        assert results[0].chunk_id == "qanun_pb_p5_c2"
        assert results[0].doc_type == "Regulasi_Hukum"

    def test_persistence_between_sessions(self, tmp_path, dummy_embedding, sample_chunks):
        persist_dir = str(tmp_path / "chroma_db_test")

        # Sesi 1: Tulis data ke disk
        store_session1 = VectorStore(persist_dir=persist_dir, embedding_service=dummy_embedding)
        store_session1.add_chunks(sample_chunks)
        assert store_session1.count() == 3
        del store_session1

        # Sesi 2: Buka kembali direktori yang sama
        store_session2 = VectorStore(persist_dir=persist_dir, embedding_service=dummy_embedding)
        assert store_session2.count() == 3

        results = store_session2.query("Pusdalops evakuasi", n_results=1)
        assert len(results) == 1
        assert results[0].chunk_id in [c.chunk_id for c in sample_chunks]

    def test_reset_store(self, tmp_path, dummy_embedding, sample_chunks):
        store = VectorStore(persist_dir=str(tmp_path), embedding_service=dummy_embedding)
        store.add_chunks(sample_chunks)
        assert store.count() == 3

        store.reset()
        assert store.count() == 0

    def test_collection_metadata_and_get_all_documents(self, tmp_path, dummy_embedding, sample_chunks):
        store = VectorStore(persist_dir=str(tmp_path), embedding_service=dummy_embedding)
        store.add_chunks(sample_chunks)

        meta = store.collection.metadata
        assert meta.get("hnsw:space") == "cosine"
        assert meta.get("embedding_dimension") == dummy_embedding.dimension
        assert "embedding_model" in meta

        all_docs = store.get_all_documents()
        assert len(all_docs) == len(sample_chunks)
        assert {d.chunk_id for d in all_docs} == {c.chunk_id for c in sample_chunks}

        filtered_docs = store.get_all_documents(where={"doc_type": "Regulasi_Hukum"})
        assert len(filtered_docs) == 1
        assert filtered_docs[0].chunk_id == "qanun_pb_p5_c2"


def test_sentence_transformer_service_offline_fallback(monkeypatch):
    import numpy as np
    from src.knowledge_base.embedding_service import SentenceTransformerEmbeddingService

    calls = []

    class FakeModel:
        def get_embedding_dimension(self):
            return 384

        def encode(self, texts, batch_size=64, show_progress_bar=False, normalize_embeddings=True):
            return np.ones((len(texts), 384), dtype=float)

    def fake_st(model_name, device=None, local_files_only=False):
        calls.append(local_files_only)
        if not local_files_only:
            raise OSError("Hub unreachable")
        return FakeModel()

    import sentence_transformers
    monkeypatch.setattr(sentence_transformers, "SentenceTransformer", fake_st)

    svc = SentenceTransformerEmbeddingService(model_name="paraphrase-multilingual-MiniLM-L12-v2")
    vecs = svc.embed_texts(["uji evakuasi tsunami"])
    assert calls == [False, True]
    assert len(vecs) == 1
    assert len(vecs[0]) == 384
    assert svc.dimension == 384


def test_indexer_build_knowledge_base_end_to_end(tmp_path):
    from pypdf import PdfWriter
    from src.knowledge_base.indexer import build_knowledge_base

    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    pdf_path = docs_dir / "sop_evakuasi_tsunami.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with open(pdf_path, "wb") as f:
        writer.write(f)

    # Inject a small fake parser output via monkeypatch? Better: test empty dir raises or pass pre-parsed text
    # Create valid minimal PDF with text stream using pypdf raw content or check reset behavior
    from src.knowledge_base.pdf_parser import PDFParser, ParsedDocument, DocumentMetadata, ExtractedPage

    class StubParser(PDFParser):
        def parse_directory(self, dir_path, recursive=False):
            text = (
                "Prosedur aktivasi sirine peringatan dini tsunami oleh Pusdalops PB BPBD Kota Banda Aceh "
                "dilaksanakan segera setelah peringatan resmi BMKG diterima oleh operator siaga."
            )
            return [
                ParsedDocument(
                    metadata=DocumentMetadata(
                        file_path=str(pdf_path),
                        file_name=pdf_path.name,
                        title="sop evakuasi tsunami",
                        doc_type="SOP_Operasional",
                        total_pages=1,
                        total_words=len(text.split()),
                    ),
                    pages=[ExtractedPage(1, text, text, len(text), len(text.split()))],
                    full_clean_text=text,
                )
            ]

    store = build_knowledge_base(
        docs_dir=str(docs_dir),
        persist_dir=str(tmp_path / "chroma"),
        reset=True,
        chunk_size=120,
        chunk_overlap=20,
        embedding_service=DummyEmbeddingService(dimension=8),
        parser=StubParser(),
    )
    assert store.count() >= 1
    hits = store.query("aktivasi sirine peringatan dini tsunami", n_results=1)
    assert len(hits) == 1
    assert hits[0].source_file == "sop_evakuasi_tsunami.pdf"

