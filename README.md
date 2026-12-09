# Perancangan Sistem Rekomendasi Rute dan Basis Pengetahuan Kebencanaan Berbasis Agen Cerdas di BPBD Kota Banda Aceh

Repositori ini mengembangkan prototipe sistem pendukung keputusan mitigasi dan evakuasi tsunami untuk BPBD Kota Banda Aceh secara bertahap:
- **Milestone 1:** Memodelkan jaringan evakuasi sebagai graf dan membandingkan *Uniform Cost Search* (UCS) dengan *A\** Search.
- **Milestone 2:** Mengimplementasikan *Genetic Algorithm* (GA) untuk mengoptimasi alokasi titik bahaya kepada armada evakuasi dan shelter berdasarkan matriks waktu tempuh OSMnx.
- **Milestone 3:** Membangun memori semantik perusahaan (*Enterprise Knowledge Base*) menggunakan basis data vektor persisten **ChromaDB**, model **Sentence-Transformers** multilingual, dan **True Hybrid Search** (`Dense + BM25`) berbasis ambang batas untuk menolak kueri di luar domain (*out-of-domain*).

---

## Tim Pengembang (Kelompok 18)

| NIM | Nama | Peran & Tanggung Jawab Utama |
| --- | --- | --- |
| **12S24010** | **Artha Liebe Siregar** | **Data & Ingestion Engineer:** Kurasi korpus enterprise, ekstraksi teks PDF, pembersihan noise, dan implementasi *word-aware recursive chunking*. |
| **12S24016** | **Boy Harendy Simamora** | **Vector Store & ML Pipeline Engineer:** Pemodelan graf, algoritma GA, seleksi model Sentence-Transformers, arsitektur ChromaDB persisten, dan batch indexing. |
| **12S24044** | **Dianita Lorensia Br Ginting** | **Semantic Evaluation & QA Specialist:** Pengujian unit TDD, perancangan kueri bisnis, evaluasi ambang batas similarity OOD, benchmark temu balik, dan dokumentasi. |

---

## Latar Belakang (Background)

Kota Banda Aceh memiliki wilayah pesisir dengan risiko tinggi terhadap bencana gempabumi tektonik dan gelombang tsunami. Dalam situasi kedaruratan maupun fase mitigasi bencana:
1. **Navigasi Spasial:** Keputusan rute evakuasi harus mempertimbangkan jarak, risiko jalur, kemacetan, serta batas kapasitas shelter.
2. **Akses Regulasi Enterprise:** Dokumen SOP Pusdalops PB, qanun daerah, instruksi presiden, dan pedoman teknis tempat evakuasi tersebar dalam format PDF statis yang tebal dan rumit. Sistem pencarian berbasis teks konvensional (seperti regex atau BM25) gagal menangani kueri non-literal, parafrase bahasa awam, dan kueri luar domain.

Proyek ini dibangun sebagai prototipe terpadu agen cerdas kebencanaan yang menggabungkan kemampuan **optimasi rute graf** dan **temu balik memori semantik korpus (*semantic search knowledge base*)** menuju arsitektur *Retrieval-Augmented Generation* (RAG).

---

## Struktur Proyek

```text
Milestone/
├── docs/
│   ├── Milestone 1/
│   │   ├── peas_specification.md       # Matriks PEAS, sifat lingkungan, & batas prototipe M1
│   │   └── problem_framing.md          # Analisis masalah bisnis & ruang lingkup MVP M1
│   ├── Milestone 2/
│   │   ├── evaluasi_dan_sensitivitas_ga.md # Pembaruan matriks 5 lokasi & analisis sensitivitas GA
│   │   └── ...docx                     # Naskah laporan Milestone 2
│   ├── Milestone 3/
│   │   ├── laporan_milestone_3.md      # Laporan teknis, studi ablasi, & evaluasi IR Milestone 3
│   │   └── Dokumen/                    # 10 Dokumen PDF resmi korpus kebencanaan
├── data/
│   ├── distance_matrix.json            # Matriks waktu tempuh 5 titik bahaya ke 6 shelter riil (OSM)
│   ├── banda_aceh_drive.meta.json      # Metadata graf jalan Banda Aceh
│   └── chroma_db/                      # Basis data vektor persisten ChromaDB (1.616 chunks bersih)
├── output/
│   ├── benchmark_results.json          # Hasil benchmark & sensitivitas GA Milestone 2
│   ├── benchmark_runtime.png           # Grafik runtime GA
│   ├── benchmark_convergence.png       # Grafik konvergensi fitness GA
│   ├── benchmark_sensitivity.png       # Grafik sensitivitas parameter & kapasitas GA
│   ├── peta_jaringan_evakuasi.png      # Visualisasi graf evakuasi Milestone 1
│   ├── peta_rute_riil.png              # Plotting rute OpenStreetMap (5 titik bahaya x 6 shelter)
│   ├── retrieval_benchmark.json        # Hasil evaluasi 20 kueri IR & ablasi Milestone 3
│   ├── retrieval_similarity.png        # Grafik ambang batas similarity OOD (20 kueri)
│   └── retrieval_ablation.png          # Grafik perbandingan mode & kalibrasi threshold
├── src/
│   ├── knowledge_base/                 # Modul Utama Milestone 3
│   │   ├── __init__.py                 # Ekspor komponen basis pengetahuan
│   │   ├── pdf_parser.py               # Ekstraksi PDF, pembersihan chrome/noise, & metadata
│   │   ├── chunker.py                  # Word-aware recursive chunking + section_heading
│   │   ├── embedding_service.py        # Sentence-Transformers MiniLM (384-dim, fallback offline)
│   │   ├── vector_store.py             # ChromaDB PersistentClient & metadata model
│   │   ├── bm25.py                     # Indeks Okapi BM25 seluruh korpus
│   │   ├── evaluation.py               # 20 kueri uji, metrik IR (P@K, R@K, MRR, MAP), & ablasi chunking
│   │   ├── indexer.py                  # Batch indexing pipeline (1.616 chunks bersih)
│   │   └── retriever.py                # True Hybrid Search (Dense + BM25) & thresholding
│   ├── benchmark.py                    # Benchmark GA & analisis sensitivitas parameter
│   ├── benchmark_retrieval.py          # Benchmark IR 20 kueri, ablasi mode, & kalibrasi threshold
│   ├── data_loader.py                  # Data loader OSMnx & matriks jarak 5 bahaya x 6 shelter
│   ├── ga_solver.py                    # Solver Genetic Algorithm & indikator kelayakan
│   ├── graph_model.py                  # Representasi graf evakuasi Banda Aceh
│   ├── heuristics.py                   # Heuristik Euclidean untuk A*
│   ├── search.py                       # Algoritma pencarian UCS dan A*
│   ├── visualize.py                    # Visualisasi kinerja graf Milestone 1
│   └── visualize_map.py                # Visualisasi rute evakuasi peta riil
├── tests/                              # Suite Pengujian Otomatis (85 Unit Tests)
│   ├── test_pdf_parser.py              # Pengujian parser teks, normalisasi, & pemindaian rekursif
│   ├── test_chunker.py                 # Pengujian recursive chunking & overlap
│   ├── test_vector_store.py            # Pengujian ChromaDB persisten & hybrid filter
│   ├── test_retrieval.py               # Pengujian True Hybrid Search, skor leksikal, & OOD thresholding
│   ├── test_benchmark_retrieval.py     # Pengujian struktur kueri bisnis, ground truth, & plot
│   ├── test_data_loader.py             # Pengujian matriks jarak dan peta
│   ├── test_search.py                  # Pengujian model graf dan optimalitas UCS/A*
│   └── test_solver.py                  # Pengujian operator dan penalti GA
├── pyproject.toml                      # Konfigurasi proyek dan dependensi uv
├── uv.lock                             # Versi dependensi terkunci
└── README.md
```

---

## Milestone 3: Basis Pengetahuan Korpus & Vector Semantic Search

### 1. Kurasi Korpus Otoritatif (10 Dokumen Enterprise)
Korpus mencakup 10 dokumen otoritatif kebencanaan Aceh yang terbagi ke dalam empat kategori:
1. `In_Pres No.1 Tahun 2005.pdf` (*Regulasi Hukum* - Penanganan Darurat & Rekonstruksi Pasca Tsunami NAD)
2. `Pergub Provinsi Aceh Nomor 54 Tahun 2023.pdf` (*Regulasi Hukum* - Struktur Penyelenggaraan PB)
3. `Qanun_Aceh_Nomor_5_Tahun_2010_Tentang_Pe.pdf` (*Regulasi Hukum* - Pokok Penanggulangan Bencana)
4. `perka-15-tahun-2012 Pusdalops PB.pdf` (*Regulasi Hukum* - Pedoman Operasi Pusdalops)
5. `perka-2-tahun-2012 Pedoman Risiko Bencana.pdf` (*Regulasi Hukum* - Kajian Risiko Bencana)
6. `a02_buku_2_provinsi_aceh_sops1.pdf` (*SOP Operasional* - SOP Kesiapsiagaan Daerah)
7. `Pedoman_Sosialisasi_Penanggulangan_Bencana.pdf` (*Pedoman Teknis* - Prosedur Evakuasi Warga)
8. `Perencanaan Tempat Evakuasi Sementara Sunami.pdf` (*Pedoman Teknis* - Standar Bangunan TES)
9. `buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf` (*Kajian Akademik* - Evaluasi 15 Tahun Tsunami)
10. `meydinafa,+Journal+manager,+JP+V10+N1_37-48.pdf` (*Kajian Akademik* - Tata Ruang Wilayah Pesisir)

### 2. Prapemrosesan & Pembersihan Teks (`pdf_parser.py`, `indexer.py`)
- Ekstraksi teks per halaman menggunakan pustaka `pypdf`.
- **Pemindaian Direktori Rekursif:** `indexer.py` memanggil parser dengan `recursive=True` sehingga menjangkau seluruh hierarki folder dokumen tanpa ada berkas yang terlewat.
- **Normalisasi NFKC & Pembersihan Chrome:** Standarisasi karakter Unicode, penyambungan kata terpotong baris (*hyphenation repair*), pembersihan baris nomor halaman/simbol OCR, serta penghapusan *running header/footer* berulang lintas halaman (`strip_running_headers_footers`).

### 3. Word-Aware Recursive Chunking (`chunker.py`)
- **Algoritma:** Memprioritaskan batas alami pemisah paragraf (`\n\n`), baris baru (`\n`), tanda baca kalimat, dan spasi antar-kata tanpa memotong di tengah kata, dengan penjaga batas panjang ketat `<= chunk_size` dan filter minimum `min_chunk_chars = 50`.
- **Justifikasi Empiris Parameter (`run_chunking_ablation`):**
  - *Chunk Size = 700 karakter, Overlap = 120 karakter:* Unggul dibanding `400/80` (`P@3 = 0.9048`, `R@3 = 0.5893`) maupun `1000/180` (`P@3 = 0.8810`, `R@3 = 0.5476`) dengan **`P@3 = 0.9286`**, **`R@3 = 0.6071`**, dan **`MRR = 0.9643`**.
- **Hasil:** Menghasilkan **1.616 chunks** bersih (`51–700` karakter) terindeks lengkap dengan metadata `section_heading` (1.227 chunk) serta metadata model pada koleksi.

### 4. Pipeline Dense Embedding & ChromaDB (`embedding_service.py`, `vector_store.py`)
- **Embedding Model:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (output 384 dimensi, normalisasi L2, dilengkapi fallback cache offline `local_files_only=True`).
- **Persistent Storage:** `chromadb.PersistentClient` pada direktori `data/chroma_db/`, koleksi `disaster_knowledge_base`, metrik jarak `cosine` ($Distance = 1 - CosineSimilarity$), serta pencatatan `embedding_model` dan `embedding_dimension` di metadata koleksi.
- **Resolusi Jalur Absolut:** Menggunakan pendeteksi project root otomatis sehingga sistem berjalan konsisten dari direktori mana pun.

### 5. True Full-Corpus Hybrid Search & Confidence Thresholding (`bm25.py`, `retriever.py`)
Retriever menerapkan arsitektur **True Full-Corpus Hybrid Search** yang menggabungkan:
1. **Dense Semantic Search:** Pencarian kosinus vektor Sentence-Transformers di ChromaDB ($Score_{dense}$).
2. **Full-Corpus Okapi BM25 Lexical Search:** Indeks Okapi BM25 + penyaringan stopword atas seluruh 1.616 chunk di ChromaDB ($Score_{BM25}$), sehingga pencocokan kata kunci tidak pernah terpotong kandidat top-K dense awal.
3. **Hybrid Scoring Formula:**
   $$Score_{hybrid} = \alpha \cdot Score_{dense} + (1 - \alpha) \cdot Score_{BM25}, \qquad \alpha = 0.70$$
4. **Mode Pencarian & Thresholding ($\tau = 0.50$):** Mendukung `SearchMode.HYBRID` (default), `SearchMode.SEMANTIC`, dan `SearchMode.LEXICAL`, serta filter metadata (`doc_type` dan `source_file`). Kueri dengan skor puncak $< 0.50$ ditolak presisi (`REJECTED_OOD`).

### 6. Hasil Benchmark Temu Balik Semantik & Metrik IR (20 Kueri Bisnis)

Pengujian benchmark dieksekusi melalui skrip `src/benchmark_retrieval.py` pada 20 kueri (6 Spesifik, 5 Parafrase, 3 Ambigu, 6 Out-of-Domain) mencakup seluruh 10 dokumen korpus, lengkap dengan metrik Information Retrieval (**Precision@K**, **Recall@K**, **MRR**, **MAP**), perbandingan mode, dan kurva kalibrasi threshold:

| Mode Pencarian | Akurasi Status (In/OOD) | Precision@1 | Precision@3 | Recall@3 | MRR | MAP | Margin (In - OOD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `SEMANTIC` (Dense Only) | 100.00% | 1.0000 | 0.8571 | 0.5952 | 1.0000 | 0.8413 | 0.3871 |
| `LEXICAL` (BM25 Full Corpus) | 100.00% | 0.9286 | 0.8095 | 0.5655 | 0.9286 | 0.8095 | 0.3255 |
| **`HYBRID` (Dense + BM25)** | **100.00%** | **0.9286** | **0.8810** | **0.5952** | **0.9643** | **0.8611** | **0.3886** |

#### Ringkasan Metrik Kinerja Hybrid (`output/retrieval_benchmark.json`):
- **Akurasi Status (In/OOD):** **100.00% (20 / 20 kueri tepat)**
- **In-Domain Recall:** **100.00% (14 / 14 diterima)** | **OOD Rejection Precision:** **100.00% (6 / 6 ditolak)**
- **Hit Rate@3:** **100.00% (14 / 14 kueri in-domain menemukan dokumen target di Top-3)**
- **Precision@1 / Precision@3:** **0.9286 / 0.8810**
- **Recall@3 / MRR / MAP:** **0.5952 / 0.9643 / 0.8611**
- **Rata-rata Kemiripan In-Domain vs OOD:** **0.7213** vs **0.3327** (**Margin = 0.3886**)
- **Berkas Output:** [output/retrieval_benchmark.json](output/retrieval_benchmark.json), [output/retrieval_similarity.png](output/retrieval_similarity.png), [output/retrieval_ablation.png](output/retrieval_ablation.png), dan laporan lengkap [docs/Milestone 3/laporan_milestone_3.md](docs/Milestone%203/laporan_milestone_3.md).

---

## Prasyarat dan Cara Menjalankan

### Prasyarat Sistem
- Windows, Linux, atau macOS.
- Python 3.11 atau lebih baru.
- Astral `uv` sebagai manajer dependensi Python.

### 1. Instalasi Lingkungan
```powershell
git clone https://github.com/boyharendy/Milestone-Certan-Projek.git
cd Milestone-Certan-Projek
uv sync
```

### 2. Menjalankan Seluruh Pengujian Otomatis (85 Unit Tests)
```powershell
uv run pytest
```
*Hasil: 85 passed (100% Lulus mencakup Milestone 1, 2, dan 3).*

Untuk pengujian khusus modul Milestone 3:
```powershell
uv run pytest tests/test_pdf_parser.py tests/test_chunker.py tests/test_vector_store.py tests/test_retrieval.py tests/test_benchmark_retrieval.py
```

### 3. Menjalankan Benchmark Temu Balik Semantik (Milestone 3)
```powershell
uv run python -m src.benchmark_retrieval
```

### 4. Menguji Kueri Semantik Kustom (Python CLI)
```powershell
uv run python -c "from src.knowledge_base.retriever import SemanticRetriever; r = SemanticRetriever(); res = r.retrieve('bagaimana kriteria tempat evakuasi sementara tsunami?'); print('Status:', res.status.value); print('Skor:', res.top_score); print('Dokumen Sumber:', res.items[0].source_file); print('Cuplikan:\n', res.items[0].text[:180])"
```

### 5. Membangun Ulang Basis Data Vektor ChromaDB (Opsional)
```powershell
uv run python -m src.knowledge_base.indexer --reset
```

### 6. Menjalankan Modul Milestone 1 & 2 (Pencarian Rute & Peta)
- **Pencarian Rute Graf (UCS vs A\*):**
  ```powershell
  uv run python -m src.search
  ```
- **Benchmark Algoritma Genetika (GA Alokasi Armada):**
  ```powershell
  uv run python -m src.benchmark
  ```
- **Visualisasi Peta Riil Jalan Banda Aceh:**
  ```powershell
  uv run python -m src.visualize_map
  ```

---

## Lisensi

Proyek ini didistribusikan berdasarkan lisensi MIT. Lihat berkas [LICENSE](LICENSE) untuk informasi lebih lanjut.
