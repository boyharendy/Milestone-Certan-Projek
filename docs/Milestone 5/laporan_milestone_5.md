# Laporan Teknis Milestone 5: Purwarupa Antarmuka Web Interaktif Berbasis Gradio & Integrasi Sistem

**Proyek:** Sistem Rekomendasi Rute dan Basis Pengetahuan Kebencanaan Berbasis Agen Cerdas di BPBD Kota Banda Aceh  
**Kelompok 18:** Artha Liebe Siregar (`12S24010`), Boy Harendy Simamora (`12S24016`), Dianita Lorensia Br Ginting (`12S24044`)

---

## 1. Ringkasan Eksekutif

Milestone 5 mengemas seluruh subsistem cerdas yang telah dikembangkan sebelumnya (pemodelan rute graf UCS & A\*, optimasi alokasi armada *Genetic Algorithm* + rute jalan raya OpenStreetMap, memori semantik ChromaDB + Okapi BM25 *True Hybrid Search*, serta orkestrasi agen ReAct berbasis `google-genai` dan server FastMCP `stdio`) ke dalam satu purwarupa aplikasi web interaktif berbasis **Gradio (`gr.Blocks`, `gr.Chatbot`)** pada berkas [app.py](../../app.py).

Antarmuka memakai tema gelap **Liquid Glass**: satu latar aurora animasi untuk seluruh halaman, huruf Plus Jakarta Sans, dan beranda yang hanya berisi orb WebGL, pertanyaan *"Apa yang bisa saya bantu?"*, kotak pesan kaca, serta tiga kapsul pintasan bertooltip. Setelah pesan pertama, orb menjadi avatar asisten, kotak pesan pindah ke bawah, dan **Inspektor AI** (referensi dokumen, jejak ReAct, status 9 alat MCP) masuk dari kanan; kutipan `[n]` pada jawaban membuka panel sumber yang tepat. Laporan lengkap beserta tangkapan layar ada di [Grup18-Tugas05.pdf](Grup18-Tugas05.pdf).

| Beranda | Jawaban dengan sitasi | Persetujuan operator (HITL) |
| :---: | :---: | :---: |
| ![Beranda](gambar/g01-beranda.jpg) | ![Sitasi](gambar/g05-jawaban-sitasi.jpg) | ![HITL](gambar/g08-hitl.jpg) |

---

## 2. Arsitektur Integrasi & Fitur Utama (`app.py`, `src/ui/`)

| Modul | Peran Teknis |
| :--- | :--- |
| [app.py](../../app.py) | Pintu masuk utama aplikasi (`python app.py` / `uv run python app.py`), merakit `gr.Blocks`, tab utama Asisten Cerdas, serta panel kontrol *Human-in-the-Loop*. |
| [src/ui/tabs.py](../../src/ui/tabs.py) & [src/ui/ops_tab.py](../../src/ui/ops_tab.py) | Pembangun ruang kerja *Navigasi Peta & Optimasi Armada*, *Basis Pengetahuan Kebencanaan*, dan *Pemantauan Operasional & Audit Log*. |
| [src/ui/chat_service.py](../../src/ui/chat_service.py) | Pengelola koneksi persisten FastMCP `stdio` (`PersistentMCPManager`), pengaliran progres langkah & token **streaming**, serta alur persetujuan operator (*HITL*). |
| [src/ui/ops_service.py](../../src/ui/ops_service.py) | Fasade terpadu untuk simulasi rute A\*/UCS, OpenStreetMap Banda Aceh, optimasi GA, pencarian korpus hybrid RAG, feed gempa BMKG TEWS, dan SQLite. |
| [src/ui/real_map.py](../../src/ui/real_map.py) | Peta interaktif **Leaflet.js** (*Esri Dark Canvas*, *Esri Street*, *OpenStreetMap*, *Citra Satelit*) terisolasi aman via `iframe srcdoc` dengan *popup* GPS, kapasitas shelter, dan blokade aktif. |
| [src/ui/route_ops.py](../../src/ui/route_ops.py) | Layanan rute nyata UCS vs A\* Haversine di graf OSM 25.497 simpul ([src/osm_search.py](../../src/osm_search.py)), *geocoding* alamat lokal ([src/geocoding.py](../../src/geocoding.py)), serta optimasi koridor armada GA tersinkron ke SQLite. |
| [src/ui/spatial_map.py](../../src/ui/spatial_map.py) | Pembuat peta vektor SVG cadangan tahan mode offline penuh. |
| [src/ui/labels.py](../../src/ui/labels.py) | Pemetaan label Bahasa Indonesia alami terpusat untuk 9 alat MCP, 6 shelter, titik bahaya, status operasional, dan judul resmi dokumen tanpa garis bawah (`_`). |
| [src/ui/cards.py](../../src/ui/cards.py) | Header breadcrumb dengan status MCP dan penanda *Mode simulasi*, salam beranda dengan orb, teks pintasan, serta daftar status 9 alat MCP. |
| [src/ui/components.py](../../src/ui/components.py) | Komponen HTML terproteksi sanitasi (`html.escape`) untuk status idle jujur, kartu `<details>` jejak penalaran, pratinjau sitasi, dan kartu operasional. |
| [src/ui/theme.py](../../src/ui/theme.py) | Tema Gradio 6 desain Pusdalops (bg `#0B0C12`, panel `#111822`, aksen `#58D9FF`), tipografi Segoe UI Variable, rel ikon `92px`/navigasi bawah, dialog dengan fokus keyboard & Esc, serta kontras yang sama di mode terang/gelap peramban. |
| [src/react_loop.py](../../src/react_loop.py) & [src/react_types.py](../../src/react_types.py) | Ekstensi inti agen ReAct untuk memori percakapan *multi-turn*, pencatatan event `on_event`, serta gerbang jeda `awaiting_confirmation`. |

---

## 3. Transparansi Penalaran & Prinsip Human-in-the-Loop

1. **Streaming Langsung & Jejak Penalaran (`gr.Accordion` + `<details>`):**  
   Saat operator mengirim pertanyaan, setiap langkah `Thought → Action → Observation` dialirkan secara asinkron ke antarmuka. Setiap langkah ditampilkan dalam komponen `gr.Chatbot` (`metadata` berstatus *pending/done*) sekaligus di dalam `gr.Accordion` berbentuk kartu `<details>` lengkap dengan parameter JSON masukan, ringkasan observasi, latensi per langkah (`ms`), dan penanda *Self-Correction*.
2. **Streaming Token Nyata dari LLM:**  
   Jawaban akhir dialirkan token demi token langsung dari Gemini (`generate_content_stream`). Dekoder JSON parsial `extract_streaming_final_answer` ([src/react_types.py](../../src/react_types.py)) mengambil isi `final_answer` selagi model masih menulis, sehingga teks muncul bertahap dengan kursor `▌` lalu dikunci begitu verifikasi grounding selesai. Bila stream terputus, agen otomatis beralih ke panggilan biasa.
3. **Strip Status Agen & Tombol Hentikan (Human Agency):**  
   Strip status (`aria-live`) di atas kotak masukan menampilkan fase agen: menyiapkan, memanggil alat, mengalirkan token, **Selesai · Terverifikasi**, atau **Selesai · Perlu tinjauan operator**. Selama agen bekerja kotak masukan dikunci dan tombol **Hentikan** muncul; menekannya membatalkan tugas agen seketika (`cancels=`), menutup jejak penalaran dengan label *dihentikan operator*, lalu mengembalikan kendali kepada operator.
4. **Indikator Status 9 Alat FastMCP Secara Real-Time:**  
   Panel status memantau koneksi `FastMCP stdio` persisten dan menampilkan label status terbaca untuk setiap alat (`Siaga`, `Berjalan`, `Selesai · 753 ms`, `Koreksi`, `Menunggu Persetujuan`, `Ditolak Operator`) beserta baris aktivitas *"Sedang memanggil: …"*.
5. **Panel Kutipan Grounding Interaktif (`Verified Sources`):**  
   Setiap jawaban berbasis dokumen diaudit oleh [src/grounding.py](../../src/grounding.py). Operator dapat memilih kutipan terverifikasi melalui menu *Inspeksi Kutipan Sumber Terhubung* untuk membaca langsung teks *chunk*, tipe dokumen, sub-bab, halaman, serta skor kemiripannya; sedangkan kueri di luar domain langsung memunculkan penanda penolakan aman OOD.
6. **Manajemen Sesi Multi-Turn yang Tetap Ter-grounding:**  
   Riwayat dialog disaring bersih menjadi konteks teks percakapan (`conversation_history`) tanpa mengikutkan kartu metadata, sehingga pertanyaan lanjutan (*"Tugaskan armada ke shelter tersebut"*) dipahami utuh. Kutipan terverifikasi dari giliran sebelumnya dibawa sebagai observasi `sumber_terverifikasi_sebelumnya`, sehingga permintaan seperti *"Ringkas jawaban tadi menjadi 2 poin"* tetap diverifikasi terhadap teks dokumen asli (panel sitasi menampilkan *Terverifikasi dari Giliran Sebelumnya*). Kutipan halaman rekaan tetap ditolak dan kueri luar domain tetap ditolak aman.
7. **Human-in-the-Loop (Human Agency):**  
   Operator memegang kendali penuh melalui sakelar **Minta Persetujuan Operator sebelum Mencatat Penugasan DB**. Ketika agen mengusulkan pemanggilan `catat_penugasan_evakuasi`, siklus ReAct berhenti sejenak pada status `awaiting_confirmation`, menampilkan ringkasan transaksi yang diusulkan, dan hanya menulis ke SQLite apabila operator menekan tombol *Setujui & Eksekusi ke Basis Data*.

---

## 4. Stabilitas Integrasi Ujung-ke-Ujung & Uji Coba

- **Eliminasi Cold-Start Subprocess:** `PersistentMCPManager` mempertahankan satu proses anak `src.mcp_server` per *asyncio event loop* dengan penguncian (`asyncio.Lock`) dan pemulihan otomatis apabila koneksi terputus.
- **Pemuatan Awal Non-Pemblokir:** Halaman awal dimuat cepat dari status lokal SQLite/ChromaDB lalu menyinkronkan feed BMKG TEWS dan pemanasan FastMCP secara asinkron melalui event `demo.load`.
- **Pemuatan Indeks Sekali Saja:** `SemanticRetriever` dan graf OSM dimuat dengan penguncian *thread* (*double-checked lock*), sehingga pemanasan latar dan kueri pertama tidak memuat indeks dua kali (pencarian SOP pertama turun dari ±20 detik menjadi ±4 detik).
- **Model Bawaan Cepat:** `GEMINI_MODEL` bawaan kini `gemini-3.5-flash-lite` (±3 detik per keputusan); respons JSON rusak dari model (`MALFORMED_RESPONSE`) dicoba ulang otomatis.
- **Ketahanan Skenario Lapangan:** Zona yang terisolasi blokade (mis. jembatan putus di Ulee Lheue) dipisahkan dari optimasi GA dan ditandai *Perlu Tindakan Manual*; bila batas langkah tercapai agen diminta menyusun jawaban dari observasi yang ada; bila LLM gagal setelah alat berjalan, hasil alat tetap disajikan.
- **Siklus Hidup Sesi MCP:** Sesi FastMCP dibuka dan ditutup oleh satu *task* pemilik sehingga reset atau penghentian tidak memicu galat *cancel scope* anyio.
- **Penanganan Galat Aman (*Error Boundaries*):** Ketiadaan `GEMINI_API_KEY`, habis kuota API (HTTP `429`/`503`), kueri kosong, ataupun gangguan jaringan BMKG ditangani dengan pesan operasional informatif Bahasa Indonesia tanpa *crash* maupun *unhandled exception*; fitur pemetaan rute, optimasi GA, pencarian dokumen, dan pemantauan operasional tetap berfungsi lokal penuh.

---

## 5. Petunjuk Peluncuran Lokal

1. Pastikan lingkungan proyek sudah sinkron:
   ```powershell
   uv sync
   ```
2. Pastikan berkas `.env` berisi `GEMINI_API_KEY` yang valid bila ingin menjalankan penalaran LLM langsung (opsional untuk panel peta, GA, basis pengetahuan, dan audit log).
3. Jalankan dashboard web Gradio secara lokal:
   ```powershell
   python app.py
   ```
   atau menggunakan `uv`:
   ```powershell
   uv run python app.py
   ```
4. Buka peramban web dan akses alamat **`http://127.0.0.1:7860`** (bila port terpakai, aplikasi mencetak alamat pengganti seperti `http://127.0.0.1:7861`). Tunggu header menampilkan **MCP terhubung**.
5. Jalankan pengujian otomatis penuh:
   ```powershell
   uv run pytest -v
   ```

---

## 6. Panduan Skenario Demo Video (Maks. 3 Menit)

1. **00:00–00:35 · Pusat Komando & Sitasi RAG Grounded:** Pilih prompt cepat **`Kriteria TES`** lalu **`Kirim`**. Tunjukkan strip status berganti fase, token jawaban mengalir langsung dari LLM, **Inspektor AI** menampilkan akordeon **Jejak ReAct (`<details>`)**, label status **9 Alat MCP** (`Berjalan` → `Selesai · N ms`), dan panel **Referensi dokumen** (klik `[n]`) untuk membuka potongan teks dokumen asli + halaman.
2. **00:35–01:15 · Multi-Turn, Human-in-the-Loop & Hentikan:** Kirim *"Ringkas jawaban tadi menjadi 2 poin saja dan sebutkan halaman sumbernya."* (tetap **Selesai · Terverifikasi**). Lalu pilih **`Tugaskan armada`**, tunjukkan panel **Persetujuan operator**, dan klik **`Setujui penugasan`** (atau **`Tolak`**). Tutup dengan mengirim kueri panjang lalu menekan **`Hentikan`** untuk menunjukkan operator bisa menghentikan agen kapan saja.
3. **01:15–02:05 · Peta Nyata OSM 25.497 Simpul & Penolakan Luar Domain:** Buka menu **`Peta & Rute`** untuk menghitung perbandingan rute UCS vs A* di jaringan jalan Banda Aceh, serta klik **`Uji Luar Domain`** di **`Basis Pengetahuan`** guna memperlihatkan guardrail penolakan aman di bawah ambang `τ`.
4. **02:05–02:50 · Manajemen Blokade & Stabilitas:** Buka menu **`Operasional & Log`**, tambahkan simulasi blokade jalan lalu tunjukkan sinkronisasi ke peta serta *Audit Log* transaksi.

---

## 7. Berkas Luaran Resmi

- Laporan PDF Resmi: [Grup18-Tugas05.pdf](Grup18-Tugas05.pdf)
- Dokumen Sumber Word: [Grup18-Tugas05.docx](Grup18-Tugas05.docx)
