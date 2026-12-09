"""Unit test untuk modul benchmark temu balik semantik (src/benchmark_retrieval.py)."""

from pathlib import Path
import pytest
from src.benchmark_retrieval import TEST_QUERY_SUITE, _generate_similarity_plot


def test_test_query_suite_structure():
    """Memverifikasi bahwa matriks kueri uji bisnis terstruktur lengkap dan valid."""
    assert len(TEST_QUERY_SUITE) >= 20
    
    categories = {q["category"] for q in TEST_QUERY_SUITE}
    assert "Spesifik" in categories
    assert "Parafrase" in categories
    assert "Ambigu" in categories
    assert "Out-of-Domain" in categories

    for q in TEST_QUERY_SUITE:
        assert "id" in q
        assert "category" in q
        assert "query" in q and len(q["query"].strip()) > 0
        assert q["expected_status"] in ("accepted", "rejected_out_of_domain")
        assert "expected_target_docs" in q
        assert isinstance(q["expected_target_docs"], list)
        assert "description" in q
        if q["category"] == "Out-of-Domain":
            assert len(q["expected_target_docs"]) == 0
        else:
            assert len(q["expected_target_docs"]) > 0


def test_compute_ir_metrics_precision_recall_mrr_map():
    """Memverifikasi perhitungan metrik IR: Precision@K, Recall@K, MRR, dan MAP."""
    from src.benchmark_retrieval import compute_ir_metrics

    query_records = [
        {
            "category": "Spesifik",
            "expected_target_docs": ["docA.pdf", "docB.pdf"],
            "retrieved_files": ["docC.pdf", "docA.pdf", "docB.pdf"],
        },
        {
            "category": "Parafrase",
            "expected_target_docs": ["docX.pdf"],
            "retrieved_files": ["docX.pdf", "docY.pdf", "docZ.pdf"],
        },
        {
            "category": "Ambigu",
            "expected_target_docs": ["docM.pdf"],
            "retrieved_files": ["docM.pdf", "docM.pdf", "docM.pdf"],
        },
        {
            "category": "Out-of-Domain",
            "expected_target_docs": [],
            "retrieved_files": [],
        },
    ]

    metrics = compute_ir_metrics(query_records, top_k=3)
    # Query 1: P@1=0, P@3=2/3, R@3=1.0, RR=0.5, AP=(1/2 + 2/3)/2 = 7/12
    # Query 2: P@1=1, P@3=1/3, R@3=1.0, RR=1.0, AP=1.0
    # Query 3: P@1=1, P@3=1.0, R@3=1.0, RR=1.0, AP=1.0 (multiple chunks from 1 expected doc)
    assert metrics["precision_at_1"] == pytest.approx(2 / 3, rel=1e-4)
    assert metrics["precision_at_k"] == pytest.approx((2 / 3 + 1 / 3 + 1.0) / 3, rel=1e-4)
    assert metrics["recall_at_k"] == pytest.approx(1.0, rel=1e-4)
    assert metrics["mrr"] == pytest.approx((0.5 + 1.0 + 1.0) / 3, rel=1e-4)
    assert 0.0 <= metrics["map_score"] <= 1.0
    assert metrics["hit_rate_at_k"] == pytest.approx(1.0, rel=1e-4)


def test_generate_similarity_plot(tmp_path):
    """Memverifikasi pembuatan plot diagram batang evaluasi similarity."""
    dummy_results = [
        {"id": "Q1", "category": "Spesifik", "top_similarity_score": 0.82},
        {"id": "Q2", "category": "Parafrase", "top_similarity_score": 0.71},
        {"id": "Q3", "category": "Ambigu", "top_similarity_score": 0.65},
        {"id": "Q4", "category": "Out-of-Domain", "top_similarity_score": 0.32},
    ]
    output_png = tmp_path / "test_similarity.png"
    
    _generate_similarity_plot(dummy_results, threshold=0.50, output_image_path=output_png)
    
    assert output_png.exists()
    assert output_png.stat().st_size > 1000


def test_generate_ablation_plot(tmp_path):
    """Memverifikasi pembuatan grafik perbandingan mode dan kalibrasi threshold."""
    from src.benchmark_retrieval import _generate_ablation_plot

    mode_comparison = [
        {"mode": "semantic", "precision_at_k": 0.65, "recall_at_k": 0.70, "mrr": 0.85, "ood_rejection_precision_percent": 100.0},
        {"mode": "lexical", "precision_at_k": 0.60, "recall_at_k": 0.68, "mrr": 0.80, "ood_rejection_precision_percent": 100.0},
        {"mode": "hybrid", "precision_at_k": 0.75, "recall_at_k": 0.78, "mrr": 0.92, "ood_rejection_precision_percent": 100.0},
    ]
    threshold_sweep = [
        {"threshold": 0.40, "in_domain_recall_percent": 100.0, "ood_rejection_precision_percent": 75.0},
        {"threshold": 0.50, "in_domain_recall_percent": 100.0, "ood_rejection_precision_percent": 100.0},
        {"threshold": 0.60, "in_domain_recall_percent": 75.0, "ood_rejection_precision_percent": 100.0},
    ]
    out_png = tmp_path / "test_ablation.png"
    _generate_ablation_plot(mode_comparison, threshold_sweep, out_png)
    assert out_png.exists()
    assert out_png.stat().st_size > 1000


def test_run_chunking_ablation_evaluates_multiple_configs():
    from src.knowledge_base.evaluation import run_chunking_ablation
    from src.knowledge_base.pdf_parser import DocumentMetadata, ExtractedPage, ParsedDocument

    sample_text = (
        "Prosedur aktivasi sirine peringatan dini tsunami oleh Pusdalops PB BPBD Kota Banda Aceh. "
        "Kriteria struktur dan kapasitas Tempat Evakuasi Sementara TES tsunami harus tahan gempa. "
        "Tugas dan wewenang BPBA dalam penyelenggaraan penanggulangan bencana diatur Qanun Aceh."
    )
    doc = ParsedDocument(
        metadata=DocumentMetadata(
            file_path="docs/a02_buku_2_provinsi_aceh_sops1.pdf",
            file_name="a02_buku_2_provinsi_aceh_sops1.pdf",
            title="SOP Aceh",
            doc_type="SOP_Operasional",
            total_pages=1,
            total_words=len(sample_text.split()),
        ),
        pages=[ExtractedPage(1, sample_text, sample_text, len(sample_text), len(sample_text.split()))],
        full_clean_text=sample_text,
    )

    rows = run_chunking_ablation([doc], configs=((120, 20), (240, 40)), min_chunk_chars=30)
    assert len(rows) == 2
    assert rows[0]["chunk_size"] == 120
    assert rows[1]["chunk_size"] == 240
    assert rows[0]["total_chunks"] >= rows[1]["total_chunks"]
    assert all(r["max_chars"] <= r["chunk_size"] for r in rows)
    assert all("mrr" in r and "recall_at_k" in r for r in rows)

