# Perancangan Sistem Rekomendasi Rute dan Basis Pengetahuan Kebencanaan Berbasis Agen Cerdas di BPBD Kota Banda Aceh

Repositori ini mengembangkan prototipe sistem pendukung keputusan mitigasi dan evakuasi tsunami untuk BPBD Kota Banda Aceh secara bertahap:
- **Milestone 1:** Memodelkan jaringan evakuasi sebagai graf dan membandingkan *Uniform Cost Search* (UCS) dengan *A\** Search.
- **Milestone 2:** Mengimplementasikan *Genetic Algorithm* (GA) untuk mengoptimasi alokasi titik bahaya kepada armada evakuasi dan shelter berdasarkan matriks waktu tempuh OSMnx.
- **Milestone 3:** Membangun memori semantik perusahaan (*Enterprise Knowledge Base*) menggunakan basis data vektor persisten **ChromaDB**, model **Sentence-Transformers** multilingual, dan **True Hybrid Search** (`Dense + BM25`) berbasis ambang batas untuk menolak kueri di luar domain (*out-of-domain*).
- **Milestone 4:** Mengorkestrasi agen otonom **ReAct (`Thought → Action → Observation`)** berbasis **Google GenAI SDK** yang terhubung ke server alat standar **FastMCP (*stdio*)**, basis data operasional **SQLite**, solver **A\*** & **GA**, memori **ChromaDB**, serta mekanisme **self-correction** dan **verifikasi sitasi anti-halusinasi**.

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
│   └── Milestone 4/
│       ├── Grup18-Tugas04.docx         # Laporan formal monokrom Milestone 4 (format Word kampus)
│       └── laporan_milestone_4.md      # Laporan teknis & transkrip ReAct + FastMCP Milestone 4
├── data/
│   ├── bpbd_operations.db              # SQLite operasional BPBD (6 shelter, 8 armada, road_closures, logs)
│   ├── distance_matrix.json            # Matriks waktu tempuh 5 titik bahaya ke 6 shelter riil (OSM)
│   ├── banda_aceh_drive.meta.json      # Metadata graf jalan Banda Aceh
│   └── chroma_db/                      # Basis data vektor persisten ChromaDB (1.616 chunks bersih)
├── output/
│   ├── agent_transcripts.json          # Hasil evaluasi & thought trace 6 skenario Milestone 4
│   ├── agent_transcripts.md            # Transkrip percakapan lengkap Milestone 4
│   ├── m4_architecture_diagram.png     # Diagram arsitektur ReAct + FastMCP Milestone 4
│   ├── m4_evaluation_metrics.png       # Grafik KPI & latensi 6 skenario Milestone 4
│   ├── screenshots/                    # Tangkapan layar CLI, benchmark, dan pytest Milestone 4
│   ├── benchmark_results.json          # Hasil benchmark & sensitivitas GA Milestone 2
│   ├── benchmark_runtime.png           # Grafik runtime GA
│   ├── benchmark_convergence.png       # Grafik konvergensi fitness GA
│   ├── benchmark_sensitivity.png       # Grafik sensitivitas parameter & kapasitas GA
│   ├── peta_jaringan_evakuasi.png      # Visualisasi graf evakuasi Milestone 1
│   ├── peta_rute_riil.png              # Plotting rute OpenStreetMap (5 titik bahaya)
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
│   ├── agent_core.py                   # Modul agen ReAct, loop guard, self-correction, & CLI
│   ├── assets/logo_itdel.png           # Logo resmi Institut Teknologi Del untuk sampul laporan
│   ├── benchmark_agent.py              # Evaluator live 6 skenario end-to-end Milestone 4
│   ├── benchmark.py                    # Benchmark GA & analisis sensitivitas parameter
│   ├── benchmark_retrieval.py          # Benchmark IR 20 kueri, ablasi mode, & kalibrasi threshold
│   ├── bmkg_service.py                 # Feed gempa live resmi BMKG TEWS (autogempa.json)
│   ├── bpbd_db.py                      # Database operasional SQLite (6 shelter GPS, armada, log)
│   ├── data_loader.py                  # Data loader OSMnx & matriks jarak 5 bahaya x 6 shelter
│   ├── docx_helpers.py                 # Helper XML python-docx untuk laporan akademik monokrom
│   ├── ga_solver.py                    # Solver Genetic Algorithm & indikator kelayakan
│   ├── generate_milestone4_docx.py     # Generator laporan resmi Milestone 4 (Grup18-Tugas04.docx)
│   ├── graph_model.py                  # Representasi graf evakuasi Banda Aceh
│   ├── grounding.py                    # Verifikator sitasi RAG & guardrail penolakan OOD
│   ├── heuristics.py                   # Heuristik Euclidean untuk A*
│   ├── map_builder.py                  # Pembuat peta interaktif Folium/OpenStreetMap Banda Aceh
│   ├── mcp_client.py                   # Klien MCP stdio asinkron persisten
│   ├── mcp_schemas.py                  # Skema validasi Pydantic v2 untuk seluruh alat MCP
│   ├── mcp_server.py                   # Server alat FastMCP (9 alat operasional & geospasial)
│   ├── osm_router.py                   # Router jalan raya asli OSM dari koordinat GPS sembarang
│   ├── search.py                       # Algoritma pencarian UCS dan A*
│   ├── visualize.py                    # Visualisasi kinerja graf Milestone 1
│   ├── visualize_map.py                # Visualisasi rute evakuasi peta riil
│   └── visualize_milestone4.py         # Generator diagram, grafik KPI, & tangkapan terminal M4
├── tests/                              # Suite Pengujian Otomatis (124 Unit Tests)
│   ├── test_agent_core.py              # Pengujian ReAct loop, self-correction, & grounding verifier
│   ├── test_bpbd_db.py                 # Pengujian skema SQLite, seed 6 shelter, & transaksi atomik
│   ├── test_mcp_server.py              # Pengujian 9 handler FastMCP & roundtrip MCP stdio riil
│   ├── test_milestone4_docx.py         # Pengujian validasi format monokrom formal Grup18-Tugas04.docx
│   ├── test_real_map_and_bmkg.py       # Pengujian router OSM Banda Aceh, feed BMKG, & peta Folium
│   ├── test_pdf_parser.py              # Pengujian parser teks, normalisasi, & pemindaian rekursif
│   ├── test_chunker.py                 # Pengujian recursive chunking & overlap
│   ├── test_vector_store.py            # Pengujian ChromaDB persisten & hybrid filter
│   ├── test_retrieval.py               # Pengujian True Hybrid Search, skor leksikal, & OOD thresholding
│   ├── test_benchmark_retrieval.py     # Pengujian struktur kueri bisnis, ground truth, & plot
│   ├── test_data_loader.py             # Pengujian matriks jarak dan peta
│   ├── test_search.py                  # Pengujian model graf dan optimalitas UCS/A*
│   └── test_solver.py                  # Pengujian operator dan penalti GA
├── app.py                              # Dashboard web interaktif Banda Aceh (Streamlit + Folium)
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

## Milestone 4: Orkestrasi Agen Cerdas (LLM + RAG + FastMCP + ReAct)

### 1. Server FastMCP & Basis Data Operasional (`bpbd_db.py`, `mcp_server.py`, `mcp_client.py`)
- **Basis Data SQLite Operasional:** `data/bpbd_operations.db` mengelola **6 shelter resmi Banda Aceh** terkalibrasi GPS jaringan jalan OSM (`Escape_Building_Lambung`, `Escape_Building_Alue_Deah`, `Escape_Building_Deah_Glumpang`, `TDMRC_Ulee_Lheue`, `Museum_Tsunami`, `Dataran_Tinggi_Mata_Ie`), 8 unit armada (`READY`/`DEPLOYED`/`MAINTENANCE`), penutupan jalan, dan log transaksi penugasan evakuasi (`dispatch_logs`).
- **9 Alat MCP Tervalidasi Pydantic (`src/mcp_server.py` & `src/mcp_schemas.py`):**
  1. `cari_dokumen_sop`: RAG Hybrid Search (ChromaDB + BM25) dengan tag sitasi terverifikasi & deteksi OOD.
  2. `cek_status_shelter`: Cek okupansi, koordinat GPS, & sisa daya tampung shelter.
  3. `cek_armada_evakuasi`: Cek armada tersedia & kapasitas total berdasarkan status.
  4. `hitung_rute_evakuasi`: Rute **A\*** dinamis (Milestone 1) dengan simulasi ruas jalan diblokir.
  5. `hitung_rute_osm_riil`: Rute jalan raya asli OpenStreetMap Banda Aceh dari koordinat GPS sembarang (`src/osm_router.py`).
  6. `optimasi_alokasi_armada`: Optimasi **Genetic Algorithm** (Milestone 2) berbasis matriks jalan OSMnx 5x6.
  7. `catat_penugasan_evakuasi`: Transaksi tulis atomik ke SQLite dengan validasi kapasitas & armada.
  8. `cek_log_penugasan`: Audit log transaksi penugasan terbaru.
  9. `cek_gempa_bmkg_live`: Feed gempa terkini resmi BMKG TEWS (`data.bmkg.go.id`) + status Aceh (`src/bmkg_service.py`).
- **Protokol Nyata:** `MCPToolClient` terhubung ke `src.mcp_server` lewat transport resmi **MCP `stdio`** JSON-RPC.

### 2. Agen ReAct, Self-Correction, Grounding Verifier, & Aplikasi Peta (`agent_core.py`, `grounding.py`, `app.py`)
- **Siklus Penalaran:** `Thought → Action → Action Input → Observation` otonom dengan loop breaker panggilan duplikat, batas iterasi (`max_steps=8`), dan fallback model otomatis (`gemini-2.5-flash` → `gemini-3.5-flash-lite` → `gemini-3.5-flash`).
- **Self-Correction Otonom:** Saat server MCP mengembalikan error terstruktur (`INVALID_NODE`, `INFEASIBLE_ALLOCATION`), agen membaca saran perbaikan dan mengoreksi argumen pada langkah berikutnya.
- **Anti-Halusinasi:** `verify_grounding` mengaudit setiap `[Sumber: <file>, Hal. <n>]` terhadap observasi RAG dan menerapkan penolakan aman otomatis bila hasil RAG berstatus `rejected_out_of_domain`.
- **Dashboard Peta Interaktif (`app.py`):** Aplikasi web **Streamlit + Folium** yang menyatukan peta jalan raya Banda Aceh klik-untuk-rute, simulasi blokade jalan, optimasi GA & form dispatch SQLite, monitor gempa BMKG live, dan antarmuka chat Agen ReAct.

### 3. Hasil Evaluasi Live 6 Skenario (`benchmark_agent.py`)
| Skenario Uji | Fokus Rubrik | Langkah | Self-Correction | Status |
| :--- | :--- | :---: | :---: | :---: |
| `S1_RAG_SOP_TES` | Efisiensi RAG & sitasi presisi (`Hal. 34, 37, 98`) | 1 | 0 | **PASS** |
| `S2_MULTI_STEP_EMERGENCY` | Orkestrasi lintas DB 6-shelter + GA + RAG SOP | 4 | 0 | **PASS** |
| `S3_SELF_CORRECTION_TYPO` | Pemulihan typo simpul (`Ulee Leu` → `Ulee_Lheue`) + blokade jalan | 2 | 1 | **PASS** |
| `S4_SELF_CORRECTION_INFEASIBLE` | Pemulihan alokasi GA infeasible → cek SQLite armada `READY` → optimasi ulang (`6x600`) | 3 | 1 | **PASS** |
| `S5_TRANSACTION_DISPATCH` | Transaksi tulis atomik SQLite & verifikasi log | 3 | 0 | **PASS** |
| `S6_OOD_HALLUCINATION_GUARD` | Penolakan kueri OOD (`score=0.3049 < 0.50`) | 1 | 0 | **PASS** |

- **Ringkasan Metrik:** Skenario Lulus **6/6 (100.0%)**, Grounding **100.0%**, Citation Precision **100.0% (4/4 valid)**, OOD Rejection **100.0%**, Self-Correction Recovered **2/2**, rata-rata `2.33` langkah & latensi `15488.73 ms`.
- **Berkas Output, Visual, & Laporan Resmi:** [output/agent_transcripts.json](output/agent_transcripts.json), [output/agent_transcripts.md](output/agent_transcripts.md), [output/m4_architecture_diagram.png](output/m4_architecture_diagram.png), [output/m4_evaluation_metrics.png](output/m4_evaluation_metrics.png), [docs/Milestone 4/laporan_milestone_4.md](docs/Milestone%204/laporan_milestone_4.md), dan [docs/Milestone 4/Grup18-Tugas04.docx](docs/Milestone%204/Grup18-Tugas04.docx).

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

### 2. Menjalankan Seluruh Pengujian Otomatis (124 Unit Tests)
```powershell
uv run pytest -v
```
*Hasil: 124 passed (mencakup seluruh modul fungsional Milestone 1–4 serta validasi sitasi rentang & format laporan formal).*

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

### 7. Menjalankan Agen ReAct + FastMCP + Aplikasi Peta Interaktif Banda Aceh
- **Menjalankan Dashboard Web Peta Interaktif Banda Aceh (`app.py`):**
  ```powershell
  uv run streamlit run app.py
  ```
- **Kueri Interaktif Agen ReAct (terhubung ke FastMCP `stdio`):**
  ```powershell
  uv run python -m src.agent_core --query "Cek status shelter terbuka dan rangkum SOP peran Pusdalops PB saat peringatan tsunami"
  ```
- **Menjalankan Suite Evaluasi 6 Skenario Live (`output/agent_transcripts.*`):**
  ```powershell
  uv run python -m src.benchmark_agent
  ```
- **Membuat Ulang Grafik KPI & Dokumen Laporan Resmi Word (`Grup18-Tugas04.docx`):**
  ```powershell
  uv run python -m src.visualize_milestone4
  uv run python -m src.generate_milestone4_docx
  ```

---

## Lisensi

Proyek ini didistribusikan berdasarkan lisensi MIT. Lihat berkas [LICENSE](LICENSE) untuk informasi lebih lanjut.
