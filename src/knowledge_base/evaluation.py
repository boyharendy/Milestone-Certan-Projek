"""Suite kueri uji bisnis dan fungsi perhitungan metrik Information Retrieval (IR)."""

from typing import Any, Dict, Iterable, List, Tuple

from src.knowledge_base.bm25 import BM25Corpus
from src.knowledge_base.chunker import ChunkingConfig, TextChunker
from src.knowledge_base.pdf_parser import ParsedDocument
from src.knowledge_base.vector_store import SearchResultItem


# Matriks 20 kueri uji bisnis kebencanaan mencakup 10 dokumen korpus dan 4 kategori
TEST_QUERY_SUITE: List[Dict[str, Any]] = [
    # 1. Kueri Spesifik / Regulasi & Teknis (6 kueri)
    {
        "id": "Q1",
        "category": "Spesifik",
        "query": "prosedur aktivasi sirine peringatan dini tsunami",
        "expected_status": "accepted",
        "expected_target_docs": [
            "a02_buku_2_provinsi_aceh_sops1.pdf",
            "Perencanaan Tempat Evakuasi Sementara Sunami.pdf",
            "perka-15-tahun-2012-tentang-pedoman-pengendalian-operasi-penanggulangan-bencana-pusdalops-pb.pdf",
        ],
        "description": "Istilah teknis SOP Pusdalops PB / Sistem peringatan dini",
    },
    {
        "id": "Q2",
        "category": "Spesifik",
        "query": "kriteria struktur dan kapasitas Tempat Evakuasi Sementara TES tsunami",
        "expected_status": "accepted",
        "expected_target_docs": [
            "Perencanaan Tempat Evakuasi Sementara Sunami.pdf",
        ],
        "description": "Standar teknis bangunan vertikal TES",
    },
    {
        "id": "Q3",
        "category": "Spesifik",
        "query": "tugas dan wewenang BPBA dalam penyelenggaraan penanggulangan bencana",
        "expected_status": "accepted",
        "expected_target_docs": [
            "Qanun_Aceh_Nomor_5_Tahun_2010_Tentang_Pe.pdf",
            "Pergub Provinsi Aceh Nomor 54 Tahun 2023.pdf",
            "perka-15-tahun-2012-tentang-pedoman-pengendalian-operasi-penanggulangan-bencana-pusdalops-pb.pdf",
        ],
        "description": "Pasal regulasi Qanun / Pergub Aceh",
    },
    {
        "id": "Q4",
        "category": "Spesifik",
        "query": "instruksi presiden penanganan darurat dan rekonstruksi pasca tsunami NAD",
        "expected_status": "accepted",
        "expected_target_docs": [
            "In_Pres No.1 Tahun 2005.pdf",
            "buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf",
            "meydinafa,+Journal+manager,+JP+V10+N1_37-48.pdf",
        ],
        "description": "Inpres No. 1 Tahun 2005 tentang rehab-rekon pasca tsunami",
    },
    {
        "id": "Q5",
        "category": "Spesifik",
        "query": "pedoman umum pengkajian risiko bencana indeks ancaman kerentanan kapasitas",
        "expected_status": "accepted",
        "expected_target_docs": [
            "perka-2-tahun-2012-tentang-pedoman-umum-pengkajian-resiko-bencana.pdf",
        ],
        "description": "Perka BNPB No. 2 Tahun 2012 tentang pengkajian risiko bencana",
    },
    {
        "id": "Q6",
        "category": "Spesifik",
        "query": "peraturan gubernur aceh rencana penanggulangan bencana tahun 2023 2028",
        "expected_status": "accepted",
        "expected_target_docs": [
            "Pergub Provinsi Aceh Nomor 54 Tahun 2023.pdf",
            "Qanun_Aceh_Nomor_5_Tahun_2010_Tentang_Pe.pdf",
        ],
        "description": "Pergub Aceh No. 54 Tahun 2023 tentang RPB Aceh",
    },
    # 2. Kueri Parafrase / Bahasa Alami (5 kueri)
    {
        "id": "Q7",
        "category": "Parafrase",
        "query": "tempat aman berlindung saat ombak laut pasang besar di Banda Aceh",
        "expected_status": "accepted",
        "expected_target_docs": [
            "Perencanaan Tempat Evakuasi Sementara Sunami.pdf",
            "meydinafa,+Journal+manager,+JP+V10+N1_37-48.pdf",
            "buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf",
        ],
        "description": "Bahasa awam tanpa kata eksplisit 'tsunami'",
    },
    {
        "id": "Q8",
        "category": "Parafrase",
        "query": "apa yang harus dilakukan warga pesisir saat merasakan gempa bumi kuat",
        "expected_status": "accepted",
        "expected_target_docs": [
            "a02_buku_2_provinsi_aceh_sops1.pdf",
            "Pedoman_Sosialisasi_Penanggulangan_Bencana.pdf",
            "buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf",
            "Perencanaan Tempat Evakuasi Sementara Sunami.pdf",
        ],
        "description": "Prosedur evakuasi mandiri berbasis skenario masyarakat",
    },
    {
        "id": "Q9",
        "category": "Parafrase",
        "query": "cara sosialisasi dan edukasi kesiapsiagaan bencana untuk masyarakat",
        "expected_status": "accepted",
        "expected_target_docs": [
            "Pedoman_Sosialisasi_Penanggulangan_Bencana.pdf",
            "buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf",
        ],
        "description": "Sosialisasi dan pelatihan kebencanaan masyarakat",
    },
    {
        "id": "Q10",
        "category": "Parafrase",
        "query": "penataan ruang wilayah pesisir terhadap bahaya gelombang tsunami",
        "expected_status": "accepted",
        "expected_target_docs": [
            "meydinafa,+Journal+manager,+JP+V10+N1_37-48.pdf",
            "Perencanaan Tempat Evakuasi Sementara Sunami.pdf",
            "Qanun_Aceh_Nomor_5_Tahun_2010_Tentang_Pe.pdf",
        ],
        "description": "Kajian tata ruang pesisir dan mitigasi struktural",
    },
    {
        "id": "Q11",
        "category": "Parafrase",
        "query": "peran pusat pengendalian operasi harian saat status siaga darurat",
        "expected_status": "accepted",
        "expected_target_docs": [
            "perka-15-tahun-2012-tentang-pedoman-pengendalian-operasi-penanggulangan-bencana-pusdalops-pb.pdf",
            "a02_buku_2_provinsi_aceh_sops1.pdf",
        ],
        "description": "Fungsi koordinasi Pusdalops PB saat darurat",
    },
    # 3. Kueri Ambigu / Singkat (3 kueri)
    {
        "id": "Q12",
        "category": "Ambigu",
        "query": "kapasitas evakuasi tsunami",
        "expected_status": "accepted",
        "expected_target_docs": [
            "Perencanaan Tempat Evakuasi Sementara Sunami.pdf",
            "meydinafa,+Journal+manager,+JP+V10+N1_37-48.pdf",
        ],
        "description": "Kueri singkat multi-interpretasi",
    },
    {
        "id": "Q13",
        "category": "Ambigu",
        "query": "jalur logistik darurat",
        "expected_status": "accepted",
        "expected_target_docs": [
            "perka-15-tahun-2012-tentang-pedoman-pengendalian-operasi-penanggulangan-bencana-pusdalops-pb.pdf",
            "a02_buku_2_provinsi_aceh_sops1.pdf",
            "buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf",
        ],
        "description": "Manajemen pendistribusian logistik darurat",
    },
    {
        "id": "Q14",
        "category": "Ambigu",
        "query": "peta risiko kerentanan wilayah",
        "expected_status": "accepted",
        "expected_target_docs": [
            "perka-2-tahun-2012-tentang-pedoman-umum-pengkajian-resiko-bencana.pdf",
            "meydinafa,+Journal+manager,+JP+V10+N1_37-48.pdf",
            "buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf",
        ],
        "description": "Kueri ringkas tentang pemetaan kerentanan",
    },
    # 4. Kueri Out-of-Domain / Distractor (6 kueri)
    {
        "id": "Q15",
        "category": "Out-of-Domain",
        "query": "resep membuat mie aceh tradisional bumbu rempah kepiting",
        "expected_status": "rejected_out_of_domain",
        "expected_target_docs": [],
        "description": "Topik kuliner di luar domain kebencanaan",
    },
    {
        "id": "Q16",
        "category": "Out-of-Domain",
        "query": "harga tiket bioskop Hermes Palace XXI Banda Aceh",
        "expected_status": "rejected_out_of_domain",
        "expected_target_docs": [],
        "description": "Topik hiburan komersial non-kebencanaan",
    },
    {
        "id": "Q17",
        "category": "Out-of-Domain",
        "query": "cara memperbaiki laptop windows mengalami blue screen of death",
        "expected_status": "rejected_out_of_domain",
        "expected_target_docs": [],
        "description": "Topik perangkat keras / IT umum",
    },
    {
        "id": "Q18",
        "category": "Out-of-Domain",
        "query": "analisis pergerakan saham perbankan di bursa efek indonesia",
        "expected_status": "rejected_out_of_domain",
        "expected_target_docs": [],
        "description": "Topik finansial dan pasar modal",
    },
    {
        "id": "Q19",
        "category": "Out-of-Domain",
        "query": "jadwal pertandingan liga champions eropa dan klasemen sepak bola",
        "expected_status": "rejected_out_of_domain",
        "expected_target_docs": [],
        "description": "Topik olahraga non-kebencanaan",
    },
    {
        "id": "Q20",
        "category": "Out-of-Domain",
        "query": "spesifikasi kamera smartphone flagship terbaru dan kapasitas baterai",
        "expected_status": "rejected_out_of_domain",
        "expected_target_docs": [],
        "description": "Topik teknologi konsumen / gadget non-kebencanaan",
    },
]


def compute_ir_metrics(query_records: List[Dict[str, Any]], top_k: int = 3) -> Dict[str, float]:
    """Menghitung metrik IR standar (Precision@1, Precision@K, Recall@K, MRR, MAP, HitRate@K)
    khusus pada kueri In-Domain yang memiliki target dokumen relevan.
    """
    in_domain = [
        r for r in query_records
        if r.get("category") != "Out-of-Domain" and r.get("expected_target_docs")
    ]
    if not in_domain:
        return {
            "in_domain_queries_evaluated": 0,
            "precision_at_1": 0.0,
            "precision_at_k": 0.0,
            "recall_at_k": 0.0,
            "mrr": 0.0,
            "map_score": 0.0,
            "hit_rate_at_k": 0.0,
        }

    p1_scores: List[float] = []
    pk_scores: List[float] = []
    rk_scores: List[float] = []
    rr_scores: List[float] = []
    ap_scores: List[float] = []
    hits_k: List[float] = []

    k_denom = max(1, top_k)
    for rec in in_domain:
        expected = [doc.lower() for doc in rec["expected_target_docs"]]
        retrieved = list(rec.get("retrieved_files", []))[:k_denom]

        def _is_relevant(file_name: str) -> bool:
            low = file_name.lower()
            return any(exp in low for exp in expected)

        rel_flags = [1 if _is_relevant(rf) else 0 for rf in retrieved]
        p1_scores.append(1.0 if (rel_flags and rel_flags[0] == 1) else 0.0)
        pk_scores.append(sum(rel_flags) / k_denom)

        matched_expected = sum(
            1 for exp in expected if any(exp in rf.lower() for rf in retrieved)
        )
        rk_scores.append(matched_expected / len(expected))
        hits_k.append(1.0 if any(rel_flags) else 0.0)

        first_rel = next((idx for idx, flag in enumerate(rel_flags) if flag == 1), None)
        rr_scores.append(1.0 / (first_rel + 1) if first_rel is not None else 0.0)

        running_rel = 0
        precisions_at_rel: List[float] = []
        for idx, flag in enumerate(rel_flags):
            if flag == 1:
                running_rel += 1
                precisions_at_rel.append(running_rel / (idx + 1))
        ap_denom = max(sum(rel_flags), min(len(expected), k_denom))
        ap_scores.append(sum(precisions_at_rel) / ap_denom if (ap_denom > 0 and precisions_at_rel) else 0.0)

    n = len(in_domain)
    return {
        "in_domain_queries_evaluated": n,
        "precision_at_1": round(sum(p1_scores) / n, 4),
        "precision_at_k": round(sum(pk_scores) / n, 4),
        "recall_at_k": round(sum(rk_scores) / n, 4),
        "mrr": round(sum(rr_scores) / n, 4),
        "map_score": round(sum(ap_scores) / n, 4),
        "hit_rate_at_k": round(sum(hits_k) / n, 4),
    }


def run_chunking_ablation(
    parsed_docs: List[ParsedDocument],
    *,
    configs: Iterable[Tuple[int, int]] = ((400, 80), (700, 120), (1000, 180)),
    min_chunk_chars: int = 50,
    top_k: int = 3,
) -> List[Dict[str, Any]]:
    """Membandingkan beberapa konfigurasi (chunk_size, chunk_overlap) menggunakan evaluasi BM25 IR."""
    ablation_rows: List[Dict[str, Any]] = []
    in_domain_queries = [q for q in TEST_QUERY_SUITE if q["category"] != "Out-of-Domain"]

    for size, overlap in configs:
        chunker = TextChunker(
            ChunkingConfig(
                chunk_size=size,
                chunk_overlap=overlap,
                min_chunk_chars=min_chunk_chars,
            )
        )
        chunks = chunker.chunk_documents(parsed_docs)
        items = [
            SearchResultItem(
                chunk_id=c.chunk_id,
                text=c.text,
                source_file=c.source_file,
                doc_title=c.doc_title,
                doc_type=c.doc_type,
                page_number=c.page_number,
                chunk_index=c.chunk_index,
                similarity_score=0.0,
                distance=1.0,
                section_heading=c.section_heading,
            )
            for c in chunks
        ]
        bm25 = BM25Corpus(items)

        records: List[Dict[str, Any]] = []
        for q in in_domain_queries:
            _, hits = bm25.search(q["query"], limit=top_k)
            records.append(
                {
                    "category": q["category"],
                    "expected_target_docs": q["expected_target_docs"],
                    "retrieved_files": [hit.source_file for hit, _ in hits],
                }
            )

        ir = compute_ir_metrics(records, top_k=top_k)
        char_lens = [c.char_count for c in chunks]
        ablation_rows.append(
            {
                "chunk_size": size,
                "chunk_overlap": overlap,
                "total_chunks": len(chunks),
                "avg_chars": round(sum(char_lens) / len(char_lens), 1) if char_lens else 0.0,
                "max_chars": max(char_lens) if char_lens else 0,
                "precision_at_1": ir["precision_at_1"],
                "precision_at_k": ir["precision_at_k"],
                "recall_at_k": ir["recall_at_k"],
                "mrr": ir["mrr"],
            }
        )

    return ablation_rows
