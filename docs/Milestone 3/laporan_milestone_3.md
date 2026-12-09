# Laporan Teknis Milestone 3: Pembangunan Basis Pengetahuan Korpus & Vector Semantic Search

**Proyek:** Sistem Rekomendasi Rute dan Basis Pengetahuan Kebencanaan Berbasis Agen Cerdas di BPBD Kota Banda Aceh  
**Kelompok 18:** Artha Liebe Siregar (`12S24010`), Boy Harendy Simamora (`12S24016`), Dianita Lorensia Br Ginting (`12S24044`)

---

## 1. Kualitas Data Korpus & Prapemrosesan

### 1.1 Korpus Otoritatif (10 Dokumen PDF)
Korpus mencakup 10 dokumen regulasi, SOP operasional, pedoman teknis, dan kajian akademik kebencanaan Aceh di [Dokumen/](Dokumen/), dikategorikan otomatis ke dalam 4 `doc_type`:

| Kategori (`doc_type`) | Dokumen Sumber | Jumlah Chunk |
| :--- | :--- | :---: |
| **Kajian_Akademik** | `buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf`, `meydinafa,+Journal+manager,+JP+V10+N1_37-48.pdf` | 548 |
| **Pedoman_Teknis** | `Perencanaan Tempat Evakuasi Sementara Sunami.pdf`, `Pedoman_Sosialisasi_Penanggulangan_Bencana.pdf` | 558 |
| **Regulasi_Hukum** | `perka-2-tahun-2012...pdf`, `perka-15-tahun-2012...pdf`, `Qanun_Aceh_Nomor_5_Tahun_2010_Tentang_Pe.pdf`, `In_Pres No.1 Tahun 2005.pdf`, `Pergub Provinsi Aceh Nomor 54 Tahun 2023.pdf` | 439 |
| **SOP_Operasional** | `a02_buku_2_provinsi_aceh_sops1.pdf` | 71 |
| **Total** | **10 Dokumen PDF** | **1.616 chunks** |

### 1.2 Pipeline Ekstraksi, Pembersihan & Chunking (`pdf_parser.py`, `chunker.py`)
- **Pembersihan Teks & Chrome Halaman:** Normalisasi Unicode `NFKC`, perbaikan pemenggalan kata lintas baris (`hyphenation repair`), penghapusan baris noise nomor halaman berdiri sendiri (`1`, `- 2 -`, `IV-12`, `iii`, simbol OCR tunggal), serta penghapusan *running header/footer* berulang lintas halaman (`strip_running_headers_footers`).
- **Word-Aware Recursive Chunking Terkalibrasi:**
  - `chunk_size = 700` karakter, `chunk_overlap = 120` karakter, `min_chunk_chars = 50` karakter (menghilangkan fragmen sampah 1-kata/nomor halaman).
  - Penjaga batas panjang ketat menjamin **100% chunk $\le 700$ karakter** (`min=51`, `max=700`, `avg=537.9` karakter; `avg=73.0` kata; `0` duplikasi teks).
  - Ekstraksi metadata `section_heading` (`BAB ...`, `Pasal ...`, sub-bab bernomor) terisi pada **1.227 dari 1.616 chunk**.

### 1.3 Studi Ablasi Parameter Chunking (`run_chunking_ablation`)
Evaluasi komparatif menggunakan indeks BM25 terhadap 14 kueri in-domain pada korpus:

| Konfigurasi (`size / overlap`) | Total Chunks | Rata-rata Karakter | Max Karakter | Precision@1 | Precision@3 | Recall@3 | MRR |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `400 / 80` | 2.851 | 332.3 | 400 | 0.9286 | 0.9048 | 0.5893 | 0.9643 |
| **`700 / 120` (Terpilih)** | **1.672** *(re-chunk)* / **1.616** *(persisten)* | **576.5** / **537.9** | **700** | **0.9286** | **0.9286** | **0.6071** | **0.9643** |
| `1000 / 180` | 1.251 | 779.1 | 1000 | 0.9286 | 0.8810 | 0.5476 | 0.9286 |

Konfigurasi **`700 / 120`** terbukti menghasilkan `Precision@3` (`0.9286`) dan `Recall@3` (`0.6071`) tertinggi tanpa dilusi konteks seperti pada `1000 / 180` maupun fragmentasi berlebih seperti `400 / 80`.

---

## 2. Arsitektur Embedding & Vector Store ChromaDB

- **Model Embedding (`embedding_service.py`):** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 dimensi, L2-normalized, mendukung bahasa Indonesia regulasi & parafrase), dilengkapi fallback otomatis `local_files_only=True` saat offline.
- **Persistent Vector Store (`vector_store.py` & `indexer.py`):** `chromadb.PersistentClient` di `data/chroma_db/` dengan koleksi `disaster_knowledge_base`, metrik `hnsw:space = cosine`, serta penyimpanan metadata model (`embedding_model`, `embedding_dimension: 384`) pada level koleksi.
- **True Full-Corpus Hybrid Search (`bm25.py` & `retriever.py`):**
  - Mode `HYBRID` ($\alpha = 0.70$) menggabungkan kandidat Top-$N$ vektor dense ChromaDB dengan kandidat indeks **Okapi BM25 seluruh korpus** (beserta penyaringan stopword umum Bahasa Indonesia), lalu menghitung skor gabungan:
    $$Score_{hybrid} = 0.70 \cdot Score_{dense} + 0.30 \cdot Score_{BM25}$$
  - Kandidat BM25 yang berada di luar Top-$N$ dense awal tetap dievaluasi skor kosinus dense-nya menggunakan embedding tersimpan tanpa *re-embedding* kueri berulang.

---

## 3. Evaluasi Akurasi & Metrik Information Retrieval (20 Kueri Uji)

Evaluasi dilakukan dengan `uv run python -m src.benchmark_retrieval` (`top_k = 3`, `threshold = 0.50`) menggunakan **20 kueri bisnis** (6 Spesifik, 5 Parafrase, 3 Ambigu, 6 Out-of-Domain) yang mencakup seluruh 10 dokumen korpus.

### 3.1 Metrik Utama Hybrid Search (`output/retrieval_benchmark.json`)
- **Akurasi Klasifikasi Status (In-Domain vs OOD):** **100.00%** (20/20 tepat)
- **In-Domain Acceptance Recall:** **100.00%** (14/14 diterima)
- **OOD Rejection Precision:** **100.00%** (6/6 ditolak bersih tanpa halusinasi)
- **Precision@1 / Precision@3:** **0.9286** / **0.8810**
- **Recall@3 / HitRate@3:** **0.5952** / **1.0000**
- **MRR / MAP:** **0.9643** / **0.8611**
- **Rata-rata Kemiripan In-Domain vs OOD:** **0.7213** vs **0.3327** (**Margin Pemisahan = 0.3886**)
- **Latensi Rata-rata Steady-State:** **190.33 ms** (cold-start warm-up `0.77 s`)

### 3.2 Perbandingan Mode: Semantic vs Lexical vs Hybrid
| Mode Pencarian | Status Acc (%) | P@1 | P@3 | R@3 | MRR | MAP | Margin (In - OOD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `SEMANTIC` (Dense Only) | 100.00% | **1.0000** | 0.8571 | 0.5952 | **1.0000** | 0.8413 | 0.3871 |
| `LEXICAL` (BM25 Full Corpus) | 100.00% | 0.9286 | 0.8095 | 0.5655 | 0.9286 | 0.8095 | 0.3255 |
| **`HYBRID` (Dense + BM25)** | **100.00%** | 0.9286 | **0.8810** | **0.5952** | 0.9643 | **0.8611** | **0.3886** |

Mode **`HYBRID`** menghasilkan **Precision@3 tertinggi (`0.8810`)**, **MAP tertinggi (`0.8611`)**, serta **Margin Pemisahan In-Domain vs OOD tertinggi (`0.3886`)**.

### 3.3 Kalibrasi Ambang Batas Threshold ($\tau$)
| Threshold ($\tau$) | Overall Acc (%) | In-Domain Recall (%) | OOD Rejection Precision (%) | P@3 | R@3 | MRR |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0.35` | 85.00% | 100.00% | 50.00% | 0.8810 | 0.5952 | 0.9643 |
| `0.40` | 100.00% | 100.00% | 100.00% | 0.8810 | 0.5952 | 0.9643 |
| `0.45` | 100.00% | 100.00% | 100.00% | 0.8810 | 0.5952 | 0.9643 |
| **`0.50` (Terpilih)** | **100.00%** | **100.00%** | **100.00%** | **0.8810** | **0.5952** | **0.9643** |
| `0.55` | 95.00% | 92.86% | 100.00% | 0.7857 | 0.5714 | 0.8929 |
| `0.60` | 90.00% | 85.71% | 100.00% | 0.7143 | 0.5119 | 0.8214 |

Ambang batas $\tau = 0.50$ berada tepat pada zona optimal (`[0.40, 0.50]`) yang mempertahankan 100% recall kueri kebencanaan sekaligus 100% penolakan kueri luar domain.

*(Visualisasi lengkap tersedia di [retrieval_similarity.png](../../output/retrieval_similarity.png) dan [retrieval_ablation.png](../../output/retrieval_ablation.png).)*
