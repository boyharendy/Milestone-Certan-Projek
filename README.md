# Perancangan Sistem Rekomendasi Rute dan Basis Pengetahuan Kebencanaan Berbasis Agen Cerdas di BPBD Kota Banda Aceh

Repositori ini mengembangkan prototipe sistem pendukung keputusan mitigasi dan evakuasi tsunami untuk BPBD Kota Banda Aceh secara bertahap:
- **Milestone 1:** Memodelkan jaringan evakuasi sebagai graf dan membandingkan *Uniform Cost Search* (UCS) dengan *A\** Search.
- **Milestone 2:** Mengimplementasikan *Genetic Algorithm* (GA) untuk mengoptimasi alokasi titik bahaya kepada armada evakuasi dan shelter berdasarkan matriks waktu tempuh OSMnx.
- **Milestone 3:** Membangun memori semantik perusahaan (*Enterprise Knowledge Base*) menggunakan basis data vektor persisten **ChromaDB**, model **Sentence-Transformers** multilingual, dan **True Hybrid Search** (`Dense + BM25`) berbasis ambang batas untuk menolak kueri di luar domain (*out-of-domain*).
- **Milestone 4:** Mengorkestrasi agen otonom **ReAct (`Thought → Action → Observation`)** berbasis **Google GenAI SDK** yang terhubung ke server alat standar **FastMCP (*stdio*)**, basis data operasional **SQLite**, solver **A\*** & **GA**, memori **ChromaDB**, serta mekanisme **self-correction** dan **verifikasi sitasi anti-halusinasi**.
- **Milestone 5:** Mengemas seluruh subsistem (Milestone 1–4) ke dalam **Dashboard Web Interaktif Gradio (`app.py`, `src/ui/`)** bertema gelap **Pusdalops BPBD Banda Aceh** (bingkai gelap radius 34px, rel ikon 92px, beranda terpusat dengan orb, percakapan 2/3 + Inspektor AI 1/3, navigasi bawah di ponsel), lengkap dengan *streaming* respons bertahap, accordion `<details>` jejak penalaran ReAct, inspektor sitasi *grounding* interaktif, matriks status 9 alat MCP *real-time*, memori percakapan *multi-turn*, peta vektor SVG Banda Aceh, dan gerbang persetujuan operator (*Human-in-the-Loop*).

---

## Arsitektur Sistem Terpadu

```mermaid
flowchart TB
    User["Petugas Pusdalops PB BPBD"] --> WebUI["app.py · Dashboard Gradio (desain Pusdalops gelap)"]
    WebUI --> Bridge["src/ui/backend_bridge.py (ChatService + OpsService)"]
    Bridge --> ReAct["src/agent_core.py + react_loop.py (Gemini ReAct + Multi-Turn + HITL Gate)"]
    Bridge --> DirectTools["Tab Peta, Optimasi GA, Basis Pengetahuan & Telemetri"]
    ReAct <-->|"JSON-RPC stdio (Persisten)"| MCP["src/mcp_server.py · 9 Alat FastMCP + Pydantic"]
    MCP --> Grounding["src/grounding.py (Audit Sitasi & OOD Safe Refusal)"]
    MCP --> M1["M1: UCS & A* Search (graph_model.py, search.py)"]
    MCP --> M2["M2: GA Armada & Peta OSM (ga_solver.py, osm_router.py)"]
    MCP --> M3["M3: Hybrid RAG ChromaDB + BM25 (1.616 chunks)"]
    MCP --> DB["SQLite Operasional (6 Shelter, 8 Armada, Log) + BMKG TEWS"]
```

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
│   ├── Milestone 4/
│   │   ├── Grup18-Tugas04.docx / .pdf  # Laporan formal monokrom Milestone 4 (format Word kampus)
│   │   └── laporan_milestone_4.md      # Laporan teknis & transkrip ReAct + FastMCP Milestone 4
│   └── Milestone 5/
│       ├── Grup18-Tugas05.docx / .pdf  # Laporan resmi Milestone 5 (7 bab sesuai rubrik, 16 gambar)
│       ├── laporan_milestone_5.md      # Ringkasan teknis Dashboard Web Gradio Milestone 5
│       ├── naskah_video_demo.md        # Naskah video demo ≤ 3 menit (adegan, narasi, pemetaan rubrik)
│       ├── gambar/                     # Tangkapan layar aplikasi untuk laporan (g01–g17)
│       └── Desain-UI/                  # Referensi desain antarmuka Pusdalops
├── assets/
│   └── orb.png                         # Tekstur orb beranda (WebGL + cadangan CSS)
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
│   ├── agent_core.py                   # Pembungkus LLM Gemini ReAct & entrypoint CLI
│   ├── react_loop.py                   # Loop ReAct asinkron, event streaming, & gerbang HITL
│   ├── react_types.py                  # Dataclass trace ReAct, pembangun prompt, & riwayat multi-turn
│   ├── ui/                             # Komponen Antarmuka Web Gradio (Milestone 5)
│   │   ├── backend_bridge.py           # Fasade layanan terpadu Web UI
│   │   ├── chat_service.py             # Streaming ReAct, FastMCP stdio persisten, & HITL
│   │   ├── ops_service.py              # Layanan live SQLite, blokade jalan, lapangan, RAG, & BMKG
│   │   ├── route_ops.py                # Orkestrator rute UCS/A* OSM 25k simpul, geocoder, & koridor GA
│   │   ├── real_map.py                 # Peta interaktif Leaflet.js (Esri Dark Canvas, Street, OSM, & Satelit)
│   │   ├── spatial_map.py              # Fallback peta vektor SVG Banda Aceh tahan offline
│   │   ├── labels.py                   # Pemetaan label Bahasa Indonesia alami bebas garis bawah (`_`)
│   │   ├── cards.py                    # Header breadcrumb + penanda Mode simulasi, beranda (orb), pintasan, & daftar status 9 alat MCP
│   │   ├── components.py               # Kartu HTML aman XSS (<details>, sitasi, status kosong jujur, & ops)
│   │   ├── tabs.py                     # Pembangun ruang kerja navigasi nyata OSM & korpus Hybrid RAG
│   │   ├── ops_tab.py                  # Panel pemantauan blokade jalan, armada, lapangan, & log SQLite
│   │   ├── mcp_manager.py              # Manajer sesi FastMCP stdio persisten per event loop
│   │   ├── geolocation.py              # Pengambil lokasi GPS peramban untuk rute
│   │   ├── icons.py                    # Ikon garis SVG antarmuka
│   │   ├── theme.py                    # Tema Gradio 6, tipografi Plus Jakarta Sans, & perakitan lapisan CSS/JS
│   │   ├── chat_styles.py, motion.py, polish.py, glass.py  # Lapisan gaya percakapan, gerak, & kaca
│   │   └── liquid.py                   # Lapisan Liquid Glass: latar aurora, orb WebGL, kotak pesan, kapsul, transisi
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
│   ├── generate_milestone5_docx.py     # Generator laporan resmi Milestone 5 (Grup18-Tugas05.docx + PDF)
│   ├── capture_milestone5_screenshots.py # Pengambil tangkapan layar laporan dari aplikasi yang berjalan
│   ├── graph_model.py                  # Representasi graf evakuasi Banda Aceh
│   ├── grounding.py                    # Verifikator sitasi RAG & guardrail penolakan OOD
│   ├── heuristics.py                   # Heuristik Euclidean untuk A*
│   ├── mcp_client.py                   # Klien MCP stdio asinkron persisten
│   ├── mcp_schemas.py                  # Skema validasi Pydantic v2 untuk seluruh alat MCP
│   ├── mcp_server.py                   # Server alat FastMCP (9 alat operasional & geospasial)
│   ├── geocoding.py                    # Resolver alamat Banda Aceh (GPS, jalan lokal OSM, & Nominatim)
│   ├── osm_router.py                   # Router jalan raya OSM, matriks GA live, & koridor armada riil
│   ├── osm_search.py                   # UCS vs A* Haversine (heapq) pada graf 25.497 simpul Banda Aceh
│   ├── search.py                       # Algoritma pencarian UCS dan A*
│   ├── visualize.py                    # Visualisasi kinerja graf Milestone 1
│   ├── visualize_map.py                # Visualisasi rute evakuasi peta riil
│   └── visualize_milestone4.py         # Generator diagram, grafik KPI, & tangkapan terminal M4
├── tests/                              # Suite Pengujian Otomatis (173 Unit Tests)
│   ├── test_ui_labels_and_shell.py     # Pengujian label, token desain, beranda Liquid Glass, font, & reduced motion
│   ├── test_token_streaming_and_agency.py # Pengujian streaming token, tombol Hentikan, status agen, & sesi MCP
│   ├── test_geolocation_feature.py     # Pengujian lokasi GPS peramban untuk rute
│   ├── test_agent_core.py              # Pengujian ReAct loop, self-correction, & grounding verifier
│   ├── test_bpbd_db.py                 # Pengujian skema SQLite, seed 6 shelter, & transaksi atomik
│   ├── test_mcp_server.py              # Pengujian 9 handler FastMCP & roundtrip MCP stdio riil
│   ├── test_milestone4_docx.py         # Pengujian validasi format monokrom formal Grup18-Tugas04.docx
│   ├── test_milestone5_docx.py         # Pengujian format, bab rubrik, gambar, & daftar isi laporan Milestone 5
│   ├── test_real_world_upgrade.py      # Pengujian peta Leaflet nyata, UCS/A* OSM 25k, geocoder, & DB live
│   ├── test_ui_backend.py              # Pengujian streaming, HITL, komponen <details>/sitasi, & solver bridge
│   ├── test_app_gradio.py              # Pengujian Gradio 6 gr.Blocks, tema, & alur FastMCP stdio nyata
│   ├── test_real_map_and_bmkg.py       # Pengujian router OSM Banda Aceh & feed gempa BMKG live
│   ├── test_pdf_parser.py              # Pengujian parser teks, normalisasi, & pemindaian rekursif
│   ├── test_chunker.py                 # Pengujian recursive chunking & overlap
│   ├── test_vector_store.py            # Pengujian ChromaDB persisten & hybrid filter
│   ├── test_retrieval.py               # Pengujian True Hybrid Search, skor leksikal, & OOD thresholding
│   ├── test_benchmark_retrieval.py     # Pengujian struktur kueri bisnis, ground truth, & plot
│   ├── test_data_loader.py             # Pengujian matriks jarak dan peta
│   ├── test_search.py                  # Pengujian model graf dan optimalitas UCS/A*
│   └── test_solver.py                  # Pengujian operator dan penalti GA
├── pyproject.toml                      # Konfigurasi proyek dan dependensi uv (termasuk gradio)
├── app.py                              # Aplikasi Web Interaktif Gradio Milestone 5 (python app.py)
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

### 2. Agen ReAct, Self-Correction, & Grounding Verifier (`agent_core.py`, `grounding.py`)
- **Siklus Penalaran:** `Thought → Action → Action Input → Observation` otonom dengan loop breaker panggilan duplikat, batas iterasi (`max_steps=8`), dan fallback model otomatis (`gemini-3.5-flash-lite` sebagai default berlatensi rendah → `gemini-3.5-flash`).
- **Self-Correction Otonom:** Saat server MCP mengembalikan error terstruktur (`INVALID_NODE`, `INFEASIBLE_ALLOCATION`), agen membaca saran perbaikan dan mengoreksi argumen pada langkah berikutnya (termasuk inspeksi armada `READY` di SQLite).
- **Anti-Halusinasi:** `verify_grounding` mengaudit setiap `[Sumber: <file>, Hal. <n>]` terhadap observasi RAG dan menerapkan penolakan aman otomatis bila hasil RAG berstatus `rejected_out_of_domain`.
- **Antarmuka CLI & Rencana Lanjutan:** Milestone 4 difokuskan pada orkestrasi backend, server alat FastMCP, dan eksekusi CLI (`src/agent_core.py`); pembangunan antarmuka web interaktif akan dikerjakan pada **Milestone 5**.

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

## Milestone 5: Dashboard Web Interaktif Gradio & Sistem Operasional Nyata (`app.py`, `src/ui/`)

1. **Antarmuka Liquid Glass Pusdalops BPBD Banda Aceh:** Tema gelap dengan satu latar aurora animasi (navy `#070B16`, aksen `#15C8FF`/`#65E4FF`, cahaya biru `#12548B`, teal `#087D80`, ungu `#433B86`) dan huruf **Plus Jakarta Sans** (cadangan Segoe UI saat offline). Beranda hanya berisi orb WebGL yang bereaksi terhadap status agen, pertanyaan *"Apa yang bisa saya bantu?"*, kotak pesan kaca, dan tiga kapsul pintasan (*Kriteria TES*, *Rute terblokir*, *Tugaskan armada*) dengan tooltip. Setelah pesan pertama, orb berubah menjadi avatar asisten, kotak pesan pindah ke bawah, dan **Inspektor AI** (referensi dokumen, jejak ReAct, status 9 alat MCP) masuk dari kanan. Rel ikon dengan indikator aktif menjadi navigasi bawah di bawah `900px`; animasi hanya memakai `transform`/`opacity`, berhenti saat tab tersembunyi, dan menghormati `prefers-reduced-motion`. Data operasional tetap ditandai **Mode simulasi**, dan rute tidak pernah diklaim pasti aman.
2. **Transparansi Penuh & Streaming Token Nyata:** Mengalirkan progres langkah alat MCP secara real-time dan mengalirkan jawaban akhir token demi token langsung dari Gemini (`generate_content_stream` + dekoder JSON parsial), lengkap dengan *accordion* `<details>` jejak penalaran `Thought → Action → Observation`, panel **Inspeksi Kutipan Sumber Terhubung** interaktif, serta label status langsung 9 alat MCP (`Berjalan`, `Selesai · N ms`, `Koreksi`, `Menunggu Persetujuan`, `Ditolak Operator`).
3. **Sesi Multi-Turn, Human-in-the-Loop & Tombol Hentikan:** Menjaga konteks percakapan antargiliran (kutipan terverifikasi giliran sebelumnya ikut diverifikasi pada pertanyaan lanjutan), strip status agen `aria-live`, tombol **Hentikan** untuk membatalkan agen kapan saja, serta gerbang persetujuan operator sebelum eksekusi penulisan transaksi evakuasi ke basis data SQLite.
4. **Peta Interaktif Real-World & Sinkronisasi SQLite Penuh:** Menggunakan peta Leaflet interaktif multi-layer (*Esri Dark Canvas*, *Esri Peta Jalan Lengkap*, *OpenStreetMap*, *Citra Satelit*) dengan *fallback* offline otomatis, **UCS vs A\* Haversine (`heapq`) langsung pada jaringan jalan Banda Aceh riil (`25.497` simpul OSM)**, pencarian alamat/nama jalan lokal (`src/geocoding.py`), pengelolaan blokade jalan GPS (`blocked_zones`) & kondisi lapangan (`hazard_demands`, status shelter/armada) yang langsung menggerakkan router OSM, GA koridor armada, serta alat FastMCP.
5. **Berkas Laporan Resmi:** [docs/Milestone 5/Grup18-Tugas05.pdf](docs/Milestone%205/Grup18-Tugas05.pdf) dan [docs/Milestone 5/Grup18-Tugas05.docx](docs/Milestone%205/Grup18-Tugas05.docx) (7 bab sesuai rubrik, 17 tangkapan layar aplikasi di [docs/Milestone 5/gambar](docs/Milestone%205/gambar), panduan menjalankan, dan skenario video demo ≤ 3 menit), serta ringkasan [docs/Milestone 5/laporan_milestone_5.md](docs/Milestone%205/laporan_milestone_5.md).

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

### 2. Menjalankan Seluruh Pengujian Otomatis (173 Unit Tests)
```powershell
uv run pytest -v
```
*Hasil: 173 passed (mencakup seluruh modul fungsional Milestone 1–5, peta Leaflet nyata, UCS/A* OSM 25.497 simpul, geocoding jalan lokal, akordeon penalaran & sitasi interaktif, penerusan ambang OOD `τ`, pengaman input kosong/None, serta validasi PDF laporan resmi `Grup18-Tugas05.pdf`).*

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

### 7. Menjalankan Agen ReAct + FastMCP via CLI (Milestone 4)
- **Kueri Interaktif Agen ReAct (terhubung ke FastMCP `stdio`):**
  ```powershell
  uv run python -m src.agent_core --query "Cek status shelter terbuka dan rangkum SOP peran Pusdalops PB saat peringatan tsunami"
  ```
- **Menjalankan Suite Evaluasi 6 Skenario Live (`output/agent_transcripts.*`):**
  ```powershell
  uv run python -m src.benchmark_agent
  ```
- **Menjalankan Server FastMCP secara Standalone (`stdio`):**
  ```powershell
  uv run python -m src.mcp_server
  ```
- **Membuat Ulang Grafik KPI & Dokumen Laporan Resmi Word (`Grup18-Tugas04.docx`):**
  ```powershell
  uv run python -m src.visualize_milestone4
  uv run python -m src.generate_milestone4_docx
  ```

### 8. Meluncurkan Dashboard Web Interaktif Gradio (Milestone 5)

**a. Siapkan kunci API** (sekali saja). Salin `.env.example` menjadi `.env`, lalu isi `GEMINI_API_KEY` dari [Google AI Studio](https://aistudio.google.com/apikey):
```powershell
Copy-Item .env.example .env
```
```ini
GEMINI_API_KEY="kunci-anda"
GEMINI_MODEL="gemini-3.5-flash-lite"
```

**b. Jalankan dashboard:**
```powershell
uv run python app.py
```
atau, bila virtualenv sudah aktif (`.venv\Scripts\activate`):
```powershell
python app.py
```

**c. Buka** `http://127.0.0.1:7860` di peramban. Bila port 7860 sedang dipakai, aplikasi otomatis berpindah ke port kosong berikutnya dan mencetak alamatnya (mis. `http://127.0.0.1:7861`). Tunggu sampai header menampilkan **MCP terhubung**, lalu pilih pintasan atau ketik pertanyaan. Hentikan server dengan `Ctrl+C`.

- Tanpa `GEMINI_API_KEY`, percakapan agen menampilkan pesan yang jelas; peta, GA, basis pengetahuan, dan audit log tetap berjalan.
- Pemuatan pertama memanaskan server FastMCP, indeks ChromaDB, dan graf OSM di latar belakang, jadi kueri pertama bisa sedikit lebih lambat.
- Setelah memperbarui kode, muat ulang paksa peramban dengan `Ctrl+F5`.
- Font Plus Jakarta Sans dimuat dari Google Fonts; tanpa internet tampilan memakai Segoe UI.
- Bila basis data masih berisi blokade simulasi, optimasi armada menandai zona terisolasi *Perlu Tindakan Manual*. Hapus blokade atau gunakan **Reset data simulasi** di menu **Operasional & Log**.

Untuk membuat ulang dokumen laporan Word & PDF Milestone 5 (membutuhkan Microsoft Word untuk ekspor PDF; tutup dulu berkas .docx bila sedang dibuka):
```powershell
uv run python -m src.generate_milestone5_docx
```

Untuk mengambil ulang tangkapan layar laporan dari aplikasi yang sedang berjalan (membutuhkan Google Chrome/Edge dan `GEMINI_API_KEY`; langkah HITL menekan **Tolak** sehingga basis data tidak berubah):
```powershell
uv run python -m src.capture_milestone5_screenshots
```

---

## Lisensi

Proyek ini didistribusikan berdasarkan lisensi MIT. Lihat berkas [LICENSE](LICENSE) untuk informasi lebih lanjut.
