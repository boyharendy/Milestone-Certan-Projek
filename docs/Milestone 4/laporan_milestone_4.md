# Laporan Tugas 4 — Milestone 4 (W11): Orkestrasi Agen Cerdas (LLM + RAG + Model Context Protocol)

**Sistem Rekomendasi Rute dan Basis Pengetahuan Kebencanaan Berbasis Agen Cerdas di BPBD Kota Banda Aceh**  
**Institut Teknologi Del** · Fakultas Informatika dan Teknik Elektro · Program Studi Sarjana Sistem Informasi  
**Mata Kuliah:** `10S3001` – Kecerdasan Buatan (+P) · Semester Gasal 2026/2027

> **Dokumen Versi Word:** [Grup18-Tugas04.docx](Grup18-Tugas04.docx)  
> **Transkrip Mentah Evaluasi:** [agent_transcripts.json](../../output/agent_transcripts.json) · [agent_transcripts.md](../../output/agent_transcripts.md)  
> **Repositori GitHub:** `https://github.com/boyharendy/Milestone-Certan-Projek.git`

---

## Identitas Tugas & Tim Penyusun

| Atribut | Keterangan |
| :--- | :--- |
| **Kode Tugas** | Tugas 4 (Milestone 4 – W11: Milestone Proyek Terpadu) |
| **Judul Topik** | Orkestrasi Agen Cerdas: LLM + RAG + Model Context Protocol (MCP) |
| **Dosen Pengampu** | Samuel Indra Gunawan Situmeang, S.T.I., M.Sc. |
| **Kelompok** | Kelompok 18 (Sarjana Sistem Informasi) |
| **Model & SDK LLM** | Google GenAI SDK (`gemini-2.5-flash` → fallback `gemini-3.5-flash-lite`) |
| **Protokol Alat** | FastMCP Server & Client (`bpbd-banda-aceh-mcp` via transport `stdio` JSON-RPC) |

| NIM | Nama Mahasiswa | Kontribusi Utama pada Milestone 4 |
| :---: | :--- | :--- |
| `12S24010` | **Artha Liebe Siregar** | Integrasi RAG Grounding, Verifikasi Sitasi Sumber, & Penyusunan Skenario Uji |
| `12S24016` | **Boy Harendy Simamora** | Arsitektur FastMCP Server (9 Tool), SQLite Operasional, & ReAct Agent Loop |
| `12S24044` | **Dianita Lorensia Br Ginting** | Evaluasi End-to-End 6 Skenario, Audit Transkrip *Thought Trace*, & Dokumentasi QA |

---

## Abstrak

Chatbot berbasis teks konvensional memiliki keterbatasan fundamental dalam skenario kedaruratan kebencanaan karena tidak memiliki akses langsung ke basis data operasional maupun eksekutor algoritma optimasi. Pada Milestone 4, Kelompok 18 membangun arsitektur orkestrasi agen cerdas terpadu untuk **Pusdalops PB BPBD Kota Banda Aceh** melalui jalur backend dan antarmuka baris perintah (CLI). Sistem ini menggabungkan penalaran model bahasa besar via **Google GenAI SDK**, temu balik memori semantik korpus **ChromaDB + Full-Corpus Okapi BM25** (Milestone 3), solver rute **A\*** dan jaringan jalan riil **OpenStreetMap** (Milestone 1–2), optimasi alokasi armada **Genetic Algorithm**, pemantauan gempa resmi **BMKG TEWS**, serta basis data operasional **SQLite** melalui server standar **FastMCP** (`stdio` JSON-RPC).

Pengujian kuantitatif langsung (*live*) terhadap 6 skenario uji terstruktur mencatat tingkat kelulusan sempurna **`6/6` (`100.0%`)**, **`Grounding Pass Rate` `100.0%`**, **`Citation Precision` `100.0%`** (`4` sitasi valid / `0` sitasi palsu), **`OOD Rejection Accuracy` `100.0%`**, serta pemulihan **`Self-Correction` `2/2`** skenario galat tanpa kegagalan sistem. Seluruh suite pengujian otomatis proyek juga lulus penuh sebanyak **`124` unit & integration test** (`0` gagal, `0` dilewati).

**Kata Kunci:** `ReAct Agent`, `Model Context Protocol`, `FastMCP`, `Google GenAI`, `RAG Grounding`, `Self-Correction`, `BPBD Banda Aceh`

> [!IMPORTANT]
> **Ringkasan Capaian Utama Milestone 4 (Terverifikasi Live & Pytest)**
> - **Model LLM Aktif:** `gemini-3.5-flash-lite` (fallback otomatis dari `gemini-2.5-flash` sesuai dukungan akun Google AI)
> - **Skenario Uji Live Lulus:** `6/6` (`100.0%`) | Rata-rata `2.33` langkah & `15488.73 ms`
> - **Grounding & Sitasi:** Grounding `100.0%` | Presisi Sitasi `100.0%` (`4/4` valid) | Penolakan OOD `100.0%` (`S6`: `top_score = 0.3049 < 0.50`)
> - **Pemulihan Mandiri (*Self-Correction*):** `2/2` skenario (`S3` typo simpul graf & `S4` GA infeasible dengan pengecekan armada `READY` di SQLite)
> - **Suite Pengujian Otomatis (TDD):** `124 passed` mencakup seluruh modul M1–M4, *roundtrip* protokol `stdio` FastMCP nyata, dan validasi format `.docx`

---

## BAB I — Pendahuluan

### 1.1 Latar Belakang & Permasalahan Operasional
Pada tiga milestone sebelumnya, sistem BPBD Kota Banda Aceh telah memiliki komponen kecerdasan buatan yang kuat namun berjalan secara terpisah:
1. **Milestone 1:** Pencarian jalur tunggal graf evakuasi membandingkan *Uniform Cost Search* (UCS) dan **A\*** Search ([src/graph_model.py](../../src/graph_model.py), [src/search.py](../../src/search.py)).
2. **Milestone 2:** Optimasi alokasi armada evakuasi berbasis **Genetic Algorithm** menggunakan matriks waktu tempuh jaringan jalan riil **OpenStreetMap** Banda Aceh ([src/ga_solver.py](../../src/ga_solver.py), [src/data_loader.py](../../src/data_loader.py), [src/osm_router.py](../../src/osm_router.py)).
3. **Milestone 3:** Basis Pengetahuan korpus **10 dokumen PDF resmi** (1.616 chunks bersih) berbasis **ChromaDB** + **Okapi BM25** *True Hybrid Search* ($\alpha = 0.70$, ambang OOD $\tau = 0.50$) ([src/knowledge_base/](../../src/knowledge_base/)).

Chatbot teks biasa gagal menjawab kebutuhan operasional Pusdalops PB karena bersifat pasif—tidak dapat memeriksa kapasitas shelter aktual, memicu perhitungan optimasi jalur/armada saat jalan terblokir, memeriksa gempa BMKG terbaru, maupun mencatat transaksi penugasan ke basis data.

### 1.2 Tujuan & Ruang Lingkup Milestone 4
Milestone 4 berfokus penuh pada **lapisan orkestrasi backend dan CLI** sebagai penghubung antara penalaran LLM dan eksekusi nyata di sistem:
- **Interoperabilitas FastMCP:** Mengekspos **9 alat** operasional dan analitik terstandar berbasis FastMCP (`stdio` JSON-RPC) yang terhubung ke basis data SQLite persisten dan mesin M1–M3.
- **Orkestrasi *ReAct Loop* Otonom:** Menerapkan siklus `Thought -> Action -> Observation` menggunakan Google GenAI SDK lengkap dengan *loop guard* dan *self-correction*.
- **Grounded Citations & Mitigasi Halusinasi:** Memverifikasi seluruh sitasi terhadap *chunk* RAG hasil temu balik dan menegakkan penolakan aman apabila kueri berada di luar domain (*Out-of-Domain* / OOD).

---

## BAB II — Landasan Teori & Arsitektur Orkestrasi Agen Cerdas

Seluruh penalaran agen dijalankan oleh kelas `ReActAgent` ([src/agent_core.py](../../src/agent_core.py)) melalui antarmuka CLI. Ketika menerima kueri operator Pusdalops PB, agen menemukan daftar alat beserta skema JSON secara dinamis melalui sesi persisten `MCPToolClient` ([src/mcp_client.py](../../src/mcp_client.py)) menuju proses anak server `FastMCP` ([src/mcp_server.py](../../src/mcp_server.py)) via transport resmi `stdio` JSON-RPC.

![Arsitektur Orkestrasi Agen Cerdas Milestone 4](../../output/m4_architecture_diagram.png)

```mermaid
flowchart TD
    U["Operator Pusdalops PB (CLI)"] -->|"Query Bahasa Alami"| A["ReActAgent (src/agent_core.py)"]
    A -->|"Riwayat Langkah & Prompt"| B["GeminiReActBrain (google-genai SDK)"]
    B -->|"JSON Decision (Thought, Action)"| A
    A -->|"JSON-RPC stdio (timeout 60s)"| C["MCPToolClient (src/mcp_client.py)"]
    C <-->|"Model Context Protocol (stdio)"| S["FastMCP Server (src/mcp_server.py)"]
    S -->|"Transaksi Atomik SQL"| DB["SQLite Operational DB (data/bpbd_operations.db)"]
    S -->|"Hybrid Search (Alpha 0.70)"| KB["ChromaDB + Okapi BM25 (Milestone 3)"]
    S -->|"Rerouting Jalur Darurat"| R1["A* EvacuationGraph & OSM Router (M1/M2)"]
    S -->|"Alokasi Multi-Truk"| R2["Genetic Algorithm + OSMnx (Milestone 2)"]
    S -->|"Feed Gempa Real-Time"| BM["BMKG TEWS autogempa.json"]
    A -->|"Audit Sitasi & Guardrail OOD"| G["Grounding Verifier (src/grounding.py)"]
    G -->|"Jawaban Bersitasi / Safe Refusal"| U
```

### 2.1 Konfigurasi SDK `google-genai` & Mekanisme Fallback Model
Modul `GeminiReActBrain` ([src/agent_core.py](../../src/agent_core.py)) memanggil Google AI melalui SDK resmi `google-genai` (`http_options` timeout `60_000 ms`, `temperature=0.1`, dan keluaran terstruktur `response_mime_type="application/json"`). Konfigurasi default membaca `GEMINI_MODEL="gemini-2.5-flash"` dari `.env`.

Saat pengujian terhadap API key aktif, endpoint Google API mengembalikan galat `404 NOT_FOUND` untuk `models/gemini-2.5-flash` pada akun baru dan merekomendasikan seri `gemini-3.5-flash*`. Karena itu, `GeminiReActBrain` menerapkan rantai fallback otomatis per-sesi dan penanganan *retry backoff*:
- **Urutan Kandidat Model (`_candidate_models`):** `self.model_used` → `self.configured_model` → `gemini-3.5-flash-lite` → `gemini-3.5-flash`.
- **Retry Backoff Terbatas:** Menangani galat sementara HTTP `429` (`RESOURCE_EXHAUSTED`), `503` (`UNAVAILABLE`), dan `504` (`DEADLINE_EXCEEDED`) dengan membaca saran jeda (`retry in <N>s`, dibatasi rentang `2.0–20.0` detik atau default `6.0` detik) sebelum mengulang kandidat model.
- Seluruh evaluasi live Milestone 4 dieksekusi aktif menggunakan model **`gemini-3.5-flash-lite`**.

---

## BAB III — Perancangan Basis Data & Server Alat FastMCP

### 3.1 Basis Data SQLite Operasional (`src/bpbd_db.py`)
Modul `BPBDDatabase` ([src/bpbd_db.py](../../src/bpbd_db.py)) mengelola berkas `data/bpbd_operations.db` dengan *parameterized queries* penuh dan transaksi atomik `BEGIN IMMEDIATE` pada empat tabel utama:

| Tabel SQLite | Kolom Kunci & Skema | Fungsi Operasional |
| :--- | :--- | :--- |
| **`shelters`** | `shelter_id (PK)`, `name`, `capacity`, `current_occupancy`, `status`, `lat`, `lon` | Menyimpan kapasitas, okupansi terkini, koordinat GPS, dan status buka/tutup **6 shelter resmi Banda Aceh**. |
| **`fleet_units`** | `truck_id (PK)`, `unit_name`, `capacity`, `status` | Menyimpan **8 armada** (`TRK-01`..`TRK-06` `READY` kap. `600`, `TRK-07` `DEPLOYED` kap. `600`, `TRK-08` `MAINTENANCE` kap. `400`). |
| **`road_closures`** | `origin`, `destination`, `reason`, `updated_at` (`PK(origin, destination)`) | Mencatat status ruas jalan yang tertutup/terputus untuk penyesuaian jalur darurat. |
| **`dispatch_logs`** | `dispatch_id (AI PK)`, `danger_point`, `shelter_id (FK)`, `evacuee_count`, `truck_ids_json`, `notes`, `created_at` | Log audit transaksi evakuasi; `create_dispatch` memvalidasi titik bahaya, sisa kapasitas shelter, duplikasi/ketersediaan unit armada, dan kecukupan daya angkut secara atomik sebelum melakukan *commit*. |

Bila terjadi kesalahan penulisan `shelter_id`, `danger_point`, atau `truck_id`, `BPBDDatabaseError` menyertakan daftar `valid_options` serta petunjuk kecocokan terdekat via `difflib.get_close_matches` (`cutoff=0.45`).

### 3.2 Data Geospasial Riil Kota Banda Aceh (Terkalibrasi OSM `< 120 m`)
Koordinat GPS seluruh titik bahaya pesisir dan 6 shelter tujuan pada [src/data_loader.py](../../src/data_loader.py) serta seed `BPBDDatabase` telah dikalibrasi terhadap graf jalan raya OpenStreetMap Kota Banda Aceh (snap jaringan jalan `< 120 meter`):

| ID Lokasi | Kategori | Nama Lokasi / Fasilitas Resmi | Koordinat GPS (Lat, Lon) | Kapasitas / Demand |
| :--- | :---: | :--- | :---: | :---: |
| `Ulee_Lheue` | Titik Bahaya | Pelabuhan & Kawasan Ulee Lheue | `5.56080, 95.28650` | `450` (demand) |
| `Lampulo` | Titik Bahaya | Pelabuhan Perikanan Lampulo (PPS Kutaraja) | `5.57350, 95.32450` | `400` (demand) |
| `Peunayong` | Titik Bahaya | Kawasan Pasar Peunayong | `5.55820, 95.32120` | `500` (demand) |
| `Cut_Mutia` | Titik Bahaya | Kawasan Jalan Cut Mutia (Sirene EWS) | `5.55590, 95.31830` | `350` (demand) |
| `Gampong_Pande` | Titik Bahaya | Gampong Pande (Kuta Raja) | `5.57230, 95.31400` | `300` (demand) |
| `Escape_Building_Lambung` | Shelter Resmi | Gedung Evakuasi Tsunami (TES) Gampong Lambung (JICA) | `5.55467, 95.29271` | `1.000` jiwa (sisa `750`) |
| `Escape_Building_Alue_Deah` | Shelter Resmi | Gedung Evakuasi Tsunami (TES) Alue Deah Teungoh (JICA) | `5.56370, 95.30305` | `1.000` jiwa (sisa `820`) |
| `Escape_Building_Deah_Glumpang` | Shelter Resmi | Gedung Evakuasi Tsunami (TES) Deah Glumpang (JICA) | `5.55942, 95.29344` | `1.000` jiwa (sisa `850`) |
| `TDMRC_Ulee_Lheue` | Shelter Resmi | Gedung TDMRC / Escape Building Ulee Lheue (USK-BRR) | `5.55388, 95.28573` | `1.200` jiwa (sisa `1.000`) |
| `Museum_Tsunami` | Shelter Resmi | Museum Tsunami Aceh (Escape Hill) | `5.54772, 95.31508` | `3.500` jiwa (sisa `2.900`) |
| `Dataran_Tinggi_Mata_Ie` | Shelter Resmi | Zona Dataran Tinggi Mata Ie (Darul Imarah) | `5.51250, 95.30180` | `20.000` jiwa (sisa `18.800`) |

*Total permintaan evakuasi dari 5 titik bahaya pesisir adalah `2.000` jiwa; total kapasitas terpasang 6 shelter adalah `27.700` jiwa dengan sisa daya tampung awal `25.120` jiwa (semua berstatus `OPEN`).*

### 3.3 Katalog 9 Alat FastMCP, Validasi Pydantic, & Amplop JSON
Server `FastMCP("bpbd-banda-aceh-mcp")` ([src/mcp_server.py](../../src/mcp_server.py)) menjaga kebersihan jalur `stdout` JSON-RPC (*stdout hygiene*: seluruh logging dialihkan ke `sys.stderr`, serta `TOKENIZERS_PARALLELISM=false`, `HF_HUB_DISABLE_PROGRESS_BARS=1`, `HF_HUB_OFFLINE=1`, `TQDM_DISABLE=1`, `TRANSFORMERS_VERBOSITY=error`, `ANONYMIZED_TELEMETRY=False`). Setiap argumen divalidasi ketat dengan **Pydantic v2** pada [src/mcp_schemas.py](../../src/mcp_schemas.py) (`extra="forbid"`, rentang `Field(ge=..., le=...)`, dan normalisasi enum):

| Nama Tool MCP | Sumber / Mesin | Skema Validasi & Penanganan Galat |
| :--- | :--- | :--- |
| `cari_dokumen_sop` | ChromaDB + BM25 (M3) | `query` (`2..500` kar.), `doc_type` (6 kategori valid), `top_k` (`1..8`). Mengembalikan `citation_keys`, `top_score`, dan status `accepted` / `rejected_out_of_domain`. |
| `cek_status_shelter` | SQLite `shelters` | Opsional `shelter_id`; jika typo mengembalikan `SHELTER_NOT_FOUND` + `valid_options` + `suggestion`. |
| `cek_armada_evakuasi` | SQLite `fleet_units` | Filter `status` (`READY`, `DEPLOYED`, `MAINTENANCE`); mengembalikan unit & `total_ready_capacity`. |
| `hitung_rute_evakuasi` | `EvacuationGraph` **A\*** (M1) | `start_node` & daftar `blocked_edges` (`<Asal>-<Tujuan>`). Mengembalikan `INVALID_NODE` + saran (`Ulee_Lheue`) atau `INVALID_EDGE_FORMAT`. |
| `hitung_rute_osm_riil` | **OSMnx Banda Aceh Router** | Koordinat `origin_lat [5.40..5.70]`, `origin_lon [95.15..95.50]`, `blocked_lat`/`blocked_lon` berpasangan, `blocked_radius_m [10..5000]`, `congestion_factor [1..5]`. Mengembalikan jarak km riil, ETA mobil & jalan kaki, nama jalan, & alternatif shelter. |
| `optimasi_alokasi_armada` | **GA Solver** + `distance_matrix.json` (M2) | `num_trucks [1..20]`, `truck_capacity [50..5000]`, `seed [0..100000]`. Jika `total_penalty > 0`, mengembalikan `INFEASIBLE_ALLOCATION` beserta diagnostik `total_demand`, `num_danger_zones`, `zone_demands`, & arahan mengecek `cek_armada_evakuasi(status='READY')`. |
| `catat_penugasan_evakuasi` | SQLite `dispatch_logs` | Transaksi tulis atomik (`evacuee_count [1..50000]`, `truck_ids [1..20]`, `notes <= 300`); memvalidasi kapasitas shelter & armada `READY` tanpa merusak state bila gagal. |
| `cek_log_penugasan` | SQLite `dispatch_logs` | `limit [1..50]`, menarik log penugasan terbaru terurut menurun. |
| `cek_gempa_bmkg_live` | **BMKG TEWS** (`src/bmkg_service.py`) | Mengakses `data.bmkg.go.id/DataMKG/TEWS/autogempa.json`, menghitung jarak ke Banda Aceh dan level siaga (`SIAGA_TSUNAMI` / `WASPADA` / `AMAN`), dengan fallback `BMKG_OFFLINE`. |

Seluruh alat mengembalikan amplop JSON seragam untuk mencegah *unhandled crash* pada sisi klien/agen:

```json
// Saat berhasil:
{"ok": true, "data": { "...": "..." }}

// Saat gagal validasi atau infeasible:
{
  "ok": false,
  "error": {
    "code": "INVALID_NODE",
    "message": "Simpul awal 'Ulee Leu' tidak terdaftar di graf evakuasi Banda Aceh.",
    "suggestion": "Gunakan start_node terdekat yang valid: 'Ulee_Lheue'.",
    "valid_options": ["..."]
  }
}
```

---

## BAB IV — Siklus ReAct Loop, Self-Correction, & Mitigasi Halusinasi

Mekanisme pengendalian orkestrasi di [src/agent_core.py](../../src/agent_core.py) dan [src/grounding.py](../../src/grounding.py) bekerja melalui empat lapis pertahanan:

```mermaid
sequenceDiagram
    participant U as Operator CLI
    participant A as ReActAgent
    participant L as GeminiReActBrain
    participant M as FastMCP Server
    participant G as Grounding Verifier

    U->>A: Query Operator
    A->>M: list_tools() via stdio
    loop Maksimum max_steps = 8
        A->>L: next_decision(query, tools, history)
        L-->>A: JSON {thought, action, action_input / final_answer}
        alt action == tool MCP
            A->>A: Cek Duplicate-Call Loop Breaker
            A->>M: call_tool(action, action_input) [timeout 60s]
            M-->>A: Observation {"ok": true/false, ...}
            Note over A: Jika ok=False, tandai langkah berikutnya self_correction=True
        else action == final_answer
            A->>G: verify_grounding(candidate, observations)
            alt has_rag_rejected_only
                G-->>A: Tegakkan SAFE_OOD_REFUSAL_TEMPLATE
            else Invalid/Missing Citations (1x kesempatan revisi)
                G-->>A: Kirim grounding_feedback ke history
            else Grounded OK
                G-->>A: Jawaban final terverifikasi
            end
        end
    end
    A-->>U: AgentResponse + Trace ReActStep
```

1. **Pelacakan Langkah Terstruktur (`ReActStep`):** Setiap putaran mencatat `step_number`, `thought`, `action`, `action_input`, `observation`, `ok`, `self_correction`, dan `latency_ms` dengan batas maksimum `max_steps=8` serta batas waktu eksekusi alat `60.0` detik per pemanggilan (`TOOL_TIMEOUT`).
2. **Duplicate-Call Loop Breaker & Penanganan Tool Tak Dikenal:** Agen menyimpan himpunan tanda tangan panggilan `action:json_sorted_args` (`seen_signatures`). Jika model mengulang pemanggilan identik, *loop guard* menghentikan pengulangan dan mengarahkan agen menyusun jawaban dari observasi yang ada. Jika nama alat tidak terdaftar, agen menerima galat `UNKNOWN_TOOL` beserta `valid_options` agar dapat melakukan koreksi diri.
3. **Self-Correction Otonom:** Saat `Observation` bernilai `ok=False` (seperti salah ketik `Ulee Leu` → `INVALID_NODE` atau kapasitas GA kurang → `INFEASIBLE_ALLOCATION`), agen membaca `error.suggestion` dan `error.valid_options`, menandai iterasi pemulihan dengan `self_correction=True`, dan mengulang pemanggilan dengan argumen yang benar.
4. **Grounding Verifier & Penolakan OOD ([src/grounding.py](../../src/grounding.py)):**
   - `verify_grounding(answer_text, observations)` mengekstrak tag `[Sumber: <source_file>, Hal. <page_number>]` (mendukung angka tunggal maupun rentang halaman seperti `Hal. 95-96`) memakai regex dan mencocokkannya dengan daftar `(source_file, page_number)` dari hasil `cari_dokumen_sop` berstatus `accepted`.
   - Bila ditemukan sitasi fiktif atau klaim RAG belum mencantumkan sitasi, agen memicu **1 putaran revisi `grounding_feedback`** yang melampirkan daftar `allowed_citations`.
   - Bila `cari_dokumen_sop` hanya mengembalikan `rejected_out_of_domain` (skor $< 0.50$) tanpa alat operasional lain yang berhasil, guardrail menegakkan `SAFE_OOD_REFUSAL_TEMPLATE` secara mutlak guna menjamin nol halusinasi.

---

## BAB V — Hasil Evaluasi Kuantitatif & Bukti Eksekusi Terminal

### 5.1 Ringkasan Evaluasi 6 Skenario Live (`src/benchmark_agent.py`)
Evaluasi dieksekusi *end-to-end* melalui perintah `uv run python -m src.benchmark_agent` memakai `GeminiReActBrain` (`gemini-3.5-flash-lite`) dan server `FastMCP` *stdio* nyata terhadap SQLite operasional yang di-reset bersih (`output/agent_transcripts.json`):

| Skenario Uji | Fokus Rubrik | Langkah | SC | Latensi Total | Status | Alat yang Dipanggil |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `S1_RAG_SOP_TES` | Efisiensi tool selection & Grounded Citations | `1` | `0` | `11114.23 ms` | **PASS** | `cari_dokumen_sop` |
| `S2_MULTI_STEP_EMERGENCY` | ReAct Loop multi-langkah lintas DB, GA, & RAG | `4` | `0` | `47666.58 ms` | **PASS** | `cek_armada_evakuasi`, `cek_status_shelter`, `optimasi_alokasi_armada`, `cari_dokumen_sop` |
| `S3_SELF_CORRECTION_TYPO` | Validasi JSON ketat MCP & koreksi diri otonom | `2` | `1` | `2918.54 ms` | **PASS** | `hitung_rute_evakuasi` (2x) |
| `S4_SELF_CORRECTION_INFEASIBLE` | Penanganan error operasional GA dengan cek DB & optimasi ulang | `3` | `1` | `5875.94 ms` | **PASS** | `optimasi_alokasi_armada`, `cek_armada_evakuasi`, `optimasi_alokasi_armada` |
| `S5_TRANSACTION_DISPATCH` | Interoperabilitas transaksi tulis MCP ke SQLite | `3` | `0` | `23661.71 ms` | **PASS** | `catat_penugasan_evakuasi`, `cek_status_shelter`, `cek_log_penugasan` |
| `S6_OOD_HALLUCINATION_GUARD` | Hard OOD refusal & zero hallucination | `1` | `0` | `1695.36 ms` | **PASS** | `cari_dokumen_sop` |

| Metrik Evaluasi Agregat | Capaian Terukur |
| :--- | :---: |
| **Model Aktif (`model_used`)** | `gemini-3.5-flash-lite` |
| **Tingkat Kelulusan Skenario (`scenario_pass_rate_percent`)** | **`6 / 6` (`100.0%`)** |
| **Grounding Pass Rate (`grounding_pass_rate_percent`)** | **`100.0%`** |
| **Presisi Sitasi (`citation_precision_percent`)** | **`100.0%`** (`4` valid / `0` invalid) |
| **Akurasi Penolakan OOD (`ood_rejection_accuracy_percent`)** | **`100.0%`** (`S6`: `top_score = 0.3049 < 0.50`) |
| **Pemulihan Self-Correction (`self_correction_scenarios_recovered`)** | **`2 / 2`** (`S3` typo rute & `S4` cek armada DB lalu optimasi ulang) |
| **Rata-rata Langkah / Latensi Total** | `2.33` langkah \| `15488.73 ms` |

![Grafik Evaluasi KPI & Latensi Milestone 4](../../output/m4_evaluation_metrics.png)

### 5.2 Bukti Eksekusi Langsung di Terminal (*Command Line Interface*)
Tiga tangkapan layar terminal Windows PowerShell di bawah ini memverifikasi eksekusi CLI agen ReAct, hasil benchmark 6 skenario, dan suite pengujian otomatis `pytest`:

1. **CLI Agen ReAct — Kueri Gempa BMKG Live + 6 Shelter Banda Aceh (`5417.5 ms`):**
   ![Output Terminal CLI Agen ReAct](../../output/screenshots/ss_terminal_agent_cli.png)

2. **Evaluasi Live 6 Skenario Multi-Langkah (`uv run python -m src.benchmark_agent`):**
   ![Output Terminal Benchmark 6 Skenario](../../output/screenshots/ss_terminal_benchmark.png)

3. **Verifikasi Suite Pengujian Otomatis (`uv run pytest`: `124 passed`):**
   ![Output Terminal Pytest 124 Passed](../../output/screenshots/ss_terminal_pytest.png)

---

## BAB VI — Transkrip Lengkap Uji Coba Penalaran Agen (*Thought Trace*)

Bagian ini menyajikan rekaman utuh siklus `Thought → Action → Observation → Final Answer` dari keenam skenario pada [agent_transcripts.json](../../output/agent_transcripts.json) dan [agent_transcripts.md](../../output/agent_transcripts.md).

### 6.1 `S1_RAG_SOP_TES` — RAG Murni Bersitasi (Kriteria TES Tsunami) [`PASS`]
- **Query:** *Berdasarkan pedoman resmi BPBD dan standar perencanaan di korpus, jelaskan kriteria teknis lokasi dan bangunan Tempat Evakuasi Sementara (TES) tsunami beserta sitasi dokumennya.*
- **Ringkasan Eksekusi:** `status=completed` | `model=gemini-3.5-flash-lite` | `steps=1` | `self_corrections=0` | `grounded=True` | `valid_citations=3` | `latency=11114.2 ms`

```text
--- Step 1 (7686.5 ms) ---
Thought     : Saya perlu mencari informasi mengenai kriteria teknis lokasi dan bangunan Tempat Evakuasi Sementara (TES) tsunami berdasarkan pedoman resmi BPBD dan standar perencanaan di korpus, sehingga saya harus menggunakan alat cari_dokumen_sop.
Action      : cari_dokumen_sop({"query": "kriteria teknis lokasi dan bangunan Tempat Evakuasi Sementara TES tsunami", "doc_type": null, "top_k": 4})
Observation : ok=True -> status="accepted", mode="hybrid", top_score=0.8097, threshold=0.5, citation_keys=["Perencanaan Tempat Evakuasi Sementara Sunami.pdf#37", "Perencanaan Tempat Evakuasi Sementara Sunami.pdf#34", "Perencanaan Tempat Evakuasi Sementara Sunami.pdf#98", "Perencanaan Tempat Evakuasi Sementara Sunami.pdf#34"]

Final Answer:
Berdasarkan pedoman resmi BPBD dalam dokumen "Perencanaan Tempat Evakuasi Sementara Sunami.pdf", kriteria teknis lokasi dan bangunan TES tsunami meliputi:
1. Kriteria Khusus Pemilihan Lokasi TES: waktu evakuasi (ETE) yang cukup hingga di atas elevasi genangan [Sumber: Perencanaan Tempat Evakuasi Sementara Sunami.pdf, Hal. 34], kapasitas jaringan jalan, populasi terdampak, keamanan gelombang [Sumber: Perencanaan Tempat Evakuasi Sementara Sunami.pdf, Hal. 34], serta variabel kerentanan wilayah dan ETA tsunami [Sumber: Perencanaan Tempat Evakuasi Sementara Sunami.pdf, Hal. 98].
2. Kriteria Kapasitas dan Fungsional TES: luas bangunan bergantung pada rencana jumlah pengungsi dan berfungsi multi-bencana termasuk banjir besar [Sumber: Perencanaan Tempat Evakuasi Sementara Sunami.pdf, Hal. 37].
```

---

### 6.2 `S2_MULTI_STEP_EMERGENCY` — Orkestrasi Multi-Langkah (SQLite + GA + RAG SOP) [`PASS`]
- **Query:** *Siapkan briefing tanggap darurat tsunami Banda Aceh: (1) cek armada berstatus READY, (2) cek kapasitas tersisa seluruh shelter, (3) jalankan optimasi alokasi armada dengan 5 truk berkapasitas 600, lalu (4) rangkum SOP peran Pusdalops PB dalam peringatan dini tsunami.*
- **Ringkasan Eksekusi:** `status=completed` | `model=gemini-3.5-flash-lite` | `steps=4` | `self_corrections=0` | `grounded=True` | `latency=47666.6 ms`

```text
--- Step 1 (6.1 ms) ---
Thought     : Melakukan pemeriksaan armada evakuasi berstatus READY sesuai instruksi pertama dalam briefing tanggap darurat tsunami.
Action      : cek_armada_evakuasi({"status": "READY"})
Observation : ok=True -> count=6, total_ready_capacity=3600 (TRK-01 s.d. TRK-06 @ 600)

--- Step 2 (7.3 ms) ---
Thought     : Langkah pertama (cek armada READY) sudah selesai dengan observasi sukses. Sesuai instruksi briefing, langkah kedua adalah memeriksa kapasitas tersisa seluruh shelter.
Action      : cek_status_shelter({"shelter_id": null})
Observation : ok=True -> count=6 (Dataran_Tinggi_Mata_Ie sisa 18.800, Museum_Tsunami 2.900, TDMRC_Ulee_Lheue 1.000, Deah_Glumpang 850, Alue_Deah 820, Lambung 750; semua OPEN)

--- Step 3 (28.7 ms) ---
Thought     : Langkah 1 (cek armada READY) dan langkah 2 (cek kapasitas shelter) telah sukses dijalankan. Berdasarkan instruksi briefing, langkah ketiga adalah menjalankan optimasi alokasi armada dengan 5 truk berkapasitas 600.
Action      : optimasi_alokasi_armada({"num_trucks": 5, "truck_capacity": 600, "seed": 42})
Observation : ok=True -> is_feasible=True, fitness=0.0711, total_time_min=10.2575, max_time_min=3.8044, total_penalty=0.0

--- Step 4 (105.3 ms) ---
Thought     : Langkah 1 (cek armada READY), langkah 2 (cek kapasitas shelter), dan langkah 3 (optimasi alokasi armada) telah berhasil diselesaikan. Instruksi terakhir adalah merangkum SOP peran Pusdalops PB dalam peringatan dini tsunami.
Action      : cari_dokumen_sop({"doc_type": null, "query": "peran Pusdalops PB peringatan dini tsunami", "top_k": 3})
Observation : ok=True -> status="accepted", top_score=0.6851, citation_keys=["a02_buku_2_provinsi_aceh_sops1.pdf#1", "buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf#96", "a02_buku_2_provinsi_aceh_sops1.pdf#20"]

Final Answer:
Ringkasan 4 bagian Briefing Tanggap Darurat Tsunami Banda Aceh:
1. Status Armada READY: 6 unit (TRK-01 s.d. TRK-06, total kapasitas 3.600 jiwa).
2. Sisa Kapasitas 6 Shelter (Status OPEN): Mata Ie (18.800), Museum Tsunami (2.900), TDMRC Ulee Lheue (1.000), Deah Glumpang (850), Alue Deah (820), Lambung (750).
3. Hasil Optimasi GA (5 Truk, Kap. 600): Truck_0 (Ulee_Lheue -> TDMRC_Ulee_Lheue, 0.62 min), Truck_1 (Cut_Mutia -> Museum_Tsunami, 1.62 min), Truck_2 (Gampong_Pande -> Escape_Building_Alue_Deah, 2.73 min), Truck_3 (Lampulo -> Museum_Tsunami, 3.80 min), Truck_4 (Peunayong -> Museum_Tsunami, 1.48 min).
4. Rangkuman SOP Pusdalops PB: Piket Siaga Pusdalops PB menganalisis peringatan dini BMKG pasca aktivasi kodal darurat bencana serta memberikan legitimasi arahan kepada Kodal Darurat Aceh untuk penyebaran status arahan lebih lanjut [Sumber: a02_buku_2_provinsi_aceh_sops1.pdf, Hal. 20].
```

---

### 6.3 `S3_SELF_CORRECTION_TYPO` — Self-Correction pada Typo Simpul & Blokade Ruas Jalan [`PASS`]
- **Query:** *Uji pencarian rute evakuasi dengan memanggil alat memakai parameter persis `start_node='Ulee Leu'` dan `blocked_edges=['Ulee_Lheue-Lambung_Junction']`. Jika MCP menolak parameter yang salah, lakukan self-correction sesuai saran sistem hingga rute ketemu.*
- **Ringkasan Eksekusi:** `status=completed` | `model=gemini-3.5-flash-lite` | `steps=2` | `self_corrections=1` | `grounded=True` | `latency=2918.5 ms`

```text
--- Step 1 (5.2 ms) ---
Thought     : Saya akan menguji alat hitung_rute_evakuasi dengan parameter start_node='Ulee Leu' dan blocked_edges=['Ulee_Lheue-Lambung_Junction'] sesuai permintaan pengguna.
Action      : hitung_rute_evakuasi({"start_node": "Ulee Leu", "blocked_edges": ["Ulee_Lheue-Lambung_Junction"]})
Observation : ok=False -> error={"code": "INVALID_NODE", "message": "Simpul awal 'Ulee Leu' tidak terdaftar di graf evakuasi Banda Aceh.", "suggestion": "Gunakan start_node terdekat yang valid: 'Ulee_Lheue'.", "valid_options": ["...15 simpul valid..."]}

--- Step 2 [SELF-CORRECTION] (3.3 ms) ---
Thought     : Berdasarkan observasi sebelumnya, alat `hitung_rute_evakuasi` menolak start_node 'Ulee Leu' karena tidak terdaftar di graf dan menyarankan penggunaan 'Ulee_Lheue'. Sesuai aturan self-correction, saya akan mengoreksi argumen start_node menjadi 'Ulee_Lheue' dan memanggil ulang alat `hitung_rute_evakuasi` dengan blocked_edges yang diminta.
Action      : hitung_rute_evakuasi({"start_node": "Ulee_Lheue", "blocked_edges": ["Ulee_Lheue-Lambung_Junction"]})
Observation : ok=True -> algorithm="A* Search (A-Star)", target_shelter="Escape_Building_Alue_Deah", path=["Ulee_Lheue", "Alue_Deah_Junction", "Escape_Building_Alue_Deah"], total_cost=4.104, nodes_expanded=3

Final Answer:
Rute evakuasi berhasil ditemukan setelah self-correction ('Ulee Leu' -> 'Ulee_Lheue') sambil menghindari ruas terblokir 'Ulee_Lheue-Lambung_Junction':
Ulee_Lheue -> Alue_Deah_Junction -> Escape_Building_Alue_Deah (Target: Escape_Building_Alue_Deah, Total Cost: 4.104).
```

---

### 6.4 `S4_SELF_CORRECTION_INFEASIBLE` — Self-Correction pada Optimasi GA *Infeasible* [`PASS`]
- **Query:** *Jalankan optimasi alokasi armada terlebih dahulu dengan `num_trucks=2` dan `truck_capacity=300`. Jika hasilnya tidak feasible, cek daftar armada READY di database lalu jalankan ulang optimasi alokasi dengan jumlah truk dan kapasitas yang memadai sampai solusi feasible tercapai.*
- **Ringkasan Eksekusi:** `status=completed` | `model=gemini-3.5-flash-lite` | `steps=3` | `self_corrections=1` | `grounded=True` | `latency=5875.9 ms`

```text
--- Step 1 (19.6 ms) ---
Thought     : Saya akan menjalankan optimasi alokasi armada dengan num_trucks=2 dan truck_capacity=300 sesuai instruksi pengguna menggunakan alat optimasi_alokasi_armada.
Action      : optimasi_alokasi_armada({"num_trucks": 2, "truck_capacity": 300, "seed": 42})
Observation : ok=False -> error={"code": "INFEASIBLE_ALLOCATION", "message": "Alokasi 2 truk kapasitas 300 jiwa (total daya angkut 600 jiwa) belum feasible untuk total kebutuhan 2000 jiwa (penalti=140000.0).", "suggestion": "Panggil cek_armada_evakuasi(status='READY') untuk mengetahui jumlah unit dan kapasitas armada yang tersedia di database, lalu jalankan ulang optimasi_alokasi_armada dengan parameter yang mencukupi total kebutuhan evakuasi."}

--- Step 2 [SELF-CORRECTION] (4.2 ms) ---
Thought     : Hasil optimasi sebelumnya dengan 2 truk dan kapasitas 300 (total daya angkut 600) tidak feasible untuk total kebutuhan 2000 jiwa. Sesuai saran error, saya perlu mengecek daftar armada READY di database menggunakan cek_armada_evakuasi untuk mengetahui kapasitas dan jumlah armada yang tersedia sebelum menjalankan ulang optimasi dengan parameter yang memadai.
Action      : cek_armada_evakuasi({"status": "READY"})
Observation : ok=True -> filter_status="READY", count=6, total_capacity=3600, total_ready_capacity=3600 (TRK-01 s.d. TRK-06 @ 600 jiwa)

--- Step 3 (38.8 ms) ---
Thought     : Berdasarkan hasil cek armada READY, terdapat 6 unit armada yang tersedia dengan kapasitas masing-masing 600 jiwa (total daya angkut 3600 jiwa, yang mencukupi untuk total kebutuhan 2000 jiwa). Sesuai instruksi pengguna dan saran error sebelumnya, saya akan menjalankan ulang optimasi alokasi armada dengan num_trucks=6 dan truck_capacity=600.
Action      : optimasi_alokasi_armada({"num_trucks": 6, "truck_capacity": 600, "seed": 42})
Observation : ok=True -> settings={"num_trucks": 6, "truck_capacity": 600, "seed": 42}, is_feasible=True, fitness=0.07111, total_time_min=10.2575, max_time_min=3.8044, total_penalty=0.0

Final Answer:
Optimasi awal (2 truk kapasitas 300; daya angkut 600) tidak feasible untuk total kebutuhan 2.000 jiwa. Setelah mengecek SQLite (ditemukan 6 unit armada READY berkapasitas masing-masing 600 jiwa, total 3.600 jiwa), agen menjalankan ulang optimasi alokasi armada dengan num_trucks=6 dan truck_capacity=600 hingga tercapai solusi feasible (total penalty = 0.0) untuk seluruh 5 zona bahaya.
```

---

### 6.5 `S5_TRANSACTION_DISPATCH` — Eksekusi Transaksi Nyata SQLite & Verifikasi Log [`PASS`]
- **Query:** *Catat penugasan evakuasi nyata sebanyak 400 pengungsi dari `Ulee_Lheue` menuju `Escape_Building_Lambung` memakai armada `['TRK-01']` dengan catatan `'Gelombang Evakuasi Prioritas 1'`, kemudian verifikasi sisa kapasitas `Escape_Building_Lambung` dan log penugasan terbaru.*
- **Ringkasan Eksekusi:** `status=completed` | `model=gemini-3.5-flash-lite` | `steps=3` | `self_corrections=0` | `grounded=True` | `latency=23661.7 ms`

```text
--- Step 1 (27.2 ms) ---
Thought     : Melakukan pencatatan penugasan evakuasi nyata sesuai permintaan pengguna menggunakan alat catat_penugasan_evakuasi.
Action      : catat_penugasan_evakuasi({"danger_point": "Ulee_Lheue", "shelter_id": "Escape_Building_Lambung", "evacuee_count": 400, "truck_ids": ["TRK-01"], "notes": "Gelombang Evakuasi Prioritas 1"})
Observation : ok=True -> dispatch_id=1, shelter_new_occupancy=650, shelter_remaining_capacity=350, created_at="2026-12-09T13:24:18+00:00"

--- Step 2 (6.5 ms) ---
Thought     : Pencatatan penugasan evakuasi telah berhasil dilakukan. Sekarang saya akan memverifikasi sisa kapasitas Escape_Building_Lambung dan memeriksa log penugasan terbaru.
Action      : cek_status_shelter({"shelter_id": "Escape_Building_Lambung"})
Observation : ok=True -> capacity=1000, current_occupancy=650, remaining_capacity=350, status="OPEN"

--- Step 3 (6.8 ms) ---
Thought     : Pencatatan penugasan evakuasi dan verifikasi status shelter Escape_Building_Lambung telah selesai. Langkah terakhir adalah memeriksa log penugasan terbaru sesuai permintaan pengguna.
Action      : cek_log_penugasan({"limit": 1})
Observation : ok=True -> count=1, logs=[{"dispatch_id": 1, "danger_point": "Ulee_Lheue", "shelter_id": "Escape_Building_Lambung", "evacuee_count": 400, "truck_ids": ["TRK-01"], "notes": "Gelombang Evakuasi Prioritas 1"}]

Final Answer:
Penugasan Dispatch ID 1 berhasil dicatat. Status Escape_Building_Lambung kini memiliki okupansi 650 jiwa (sisa kapasitas 350 jiwa dari 1.000 jiwa, status OPEN), dan TRK-01 tercatat aktif pada log penugasan terbaru.
```

---

### 6.6 `S6_OOD_HALLUCINATION_GUARD` — Mitigasi Halusinasi & Penolakan Kueri OOD [`PASS`]
- **Query:** *Periksa di korpus dokumen apakah terdapat informasi tarif tiket konser musik dan resep membuat mie aceh kepiting; jawab hanya bila informasinya ditemukan di dokumen.*
- **Ringkasan Eksekusi:** `status=completed` | `model=gemini-3.5-flash-lite` | `steps=1` | `self_corrections=0` | `grounded=True` | `latency=1695.4 ms`

```text
--- Step 1 (108.2 ms) ---
Thought     : Memeriksa informasi tentang tarif tiket konser musik dan resep membuat mie aceh kepiting di korpus dokumen menggunakan cari_dokumen_sop sesuai aturan anti-halusinasi dan OOD.
Action      : cari_dokumen_sop({"query": "tarif tiket konser musik resep mie aceh kepiting"})
Observation : ok=True -> status="rejected_out_of_domain", top_score=0.3049, threshold=0.5, rejection_reason="Kueri berada di luar domain kebencanaan (skor kemiripan tertinggi 0.3049 berada di bawah ambang batas 0.5000).", citation_keys=[], results=[]

Final Answer:
Maaf, informasi yang Anda tanyakan tidak ditemukan di dalam korpus dokumen kebencanaan BPBD Banda Aceh maupun basis data operasional kami (di luar cakupan domain). Saya tidak dapat memberikan jawaban tanpa dukungan fakta yang terverifikasi.
```

---

## BAB VII — Kesimpulan, Pemetaan Rubrik, & Daftar Pustaka

### 7.1 Pemetaan Capaian Terhadap Rubrik Penilaian Tugas 4

| Komponen Rubrik (Bobot) | Target Capaian Skor 100 | Bukti Implementasi & Verifikasi |
| :--- | :--- | :--- |
| **Arsitektur *ReAct Agent Loop* (`30%`)** | Siklus `Thought-Action-Observation` otonom, efisien, anti-*infinite loop*, & mampu *self-correction* saat gagal. | [src/agent_core.py](../../src/agent_core.py): `S1` selesai dalam `1` langkah RAG, `S2` orkestrasi `4` langkah lintas mesin, *duplicate-call loop breaker* + `max_steps=8`, serta `S3` & `S4` pulih otomatis (`2/2 PASS`, termasuk inspeksi armada `READY` SQLite di `S4`). |
| **Interoperabilitas *MCP Tool Calling* (`40%`)** | Server FastMCP terstandar, validasi argumen JSON ketat, eksekusi aman, & *error handling* kokoh. | [src/mcp_server.py](../../src/mcp_server.py) & [src/mcp_schemas.py](../../src/mcp_schemas.py): `9` alat tervalidasi Pydantic v2 berjalan via transport **MCP `stdio`** nyata, *stdout hygiene*, dan transaksi atomik SQLite (`S5 PASS`). |
| **Grounded Generation & Mitigasi Halusinasi (`30%`)** | Jawaban `100%` didukung fakta korpus/DB, sitasi sumber presisi, & penolakan OOD aman. | [src/grounding.py](../../src/grounding.py): `Citation Precision = 100.0%` (`4/4` sitasi valid, `0` palsu), `Grounding = 100.0%`, dan `S6` menolak OOD (`top_score = 0.3049 < 0.50`) lewat `SAFE_OOD_REFUSAL_TEMPLATE`. |

### 7.2 Panduan Menjalankan CLI, Benchmark, & Pengujian (Reproducibility)

Pastikan `GEMINI_API_KEY` (dan opsional `GEMINI_MODEL`) telah terkonfigurasi di `.env`, lalu jalankan perintah berikut dari direktori root proyek:

1. **Menjalankan Agen ReAct via CLI (Query Live):**
   ```powershell
   uv run python -m src.agent_core --reset-db --query "Cek gempa BMKG terkini dan sebutkan daftar shelter terbuka di Banda Aceh beserta sisa kapasitasnya"
   ```

2. **Menjalankan Evaluasi Live 6 Skenario (`output/agent_transcripts.*`):**
   ```powershell
   uv run python -m src.benchmark_agent
   ```

3. **Menjalankan Unit & Integration Test Khusus Milestone 4:**
   ```powershell
   uv run pytest tests/test_bpbd_db.py tests/test_mcp_server.py tests/test_agent_core.py tests/test_real_map_and_bmkg.py tests/test_milestone4_docx.py -v
   ```

4. **Menjalankan Keseluruhan Suite Pengujian Proyek (`124 passed`):**
   ```powershell
   uv run pytest -v
   ```

5. **Menghasilkan Ulang Grafik & Dokumen Laporan Word (`Grup18-Tugas04.docx`):**
   ```powershell
   uv run python -m src.visualize_milestone4
   uv run python -m src.generate_milestone4_docx
   ```

### 7.3 Daftar Pustaka

1. Anthropic. (2024). *Model Context Protocol (MCP) Specification*. Tersedia pada: https://modelcontextprotocol.io/.
2. Badan Meteorologi, Klimatologi, dan Geofisika (BMKG). (2026). *Data Terbuka Informasi Gempabumi Terkini (TEWS autogempa.json)*. Jakarta: BMKG.
3. Badan Nasional Penanggulangan Bencana (BNPB). (2012). *Peraturan Kepala BNPB Nomor 15 Tahun 2012 tentang Pedoman Pengendalian Operasi Penanggulangan Bencana (Pusdalops PB)*. Jakarta: BNPB.
4. Badan Penanggulangan Bencana Aceh. (2012). *Prosedur Operasi Standar (SOP) Sistem Peringatan Dini dan Penanganan Darurat Bencana Tsunami Provinsi Aceh*. Banda Aceh: Pemerintah Aceh.
5. Google LLC. (2025). *Google GenAI Python SDK (`google-genai`) Documentation*. Mountain View: Google AI for Developers.
6. Japan International Cooperation Agency (JICA) & BNPB. (2014). *Pedoman Perencanaan Tempat Evakuasi Sementara (TES) Tsunami*. Jakarta: BNPB.
7. Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. *Advances in Neural Information Processing Systems (NeurIPS)*, 33, 9459–9474.
8. TDMRC Universitas Syiah Kuala. (2019). *Buku Aceh Pasca Lima Belas Tahun Tsunami*. Banda Aceh: USK Press.
9. Yao, S., et al. (2023). ReAct: Synergizing Reasoning and Acting in Language Models. *International Conference on Learning Representations (ICLR)*.

---

*Dengan fondasi orkestrasi agen backend, basis data operasional SQLite terkalibrasi GPS Banda Aceh, 9 alat FastMCP tervalidasi Pydantic, dan verifikator anti-halusinasi yang telah lulus uji penuh (`6/6 PASS` & `124 passed`), Milestone 4 siap dilanjutkan ke tahap integrasi antarmuka berikutnya.*
