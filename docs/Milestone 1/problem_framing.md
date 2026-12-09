# Problem Framing
### *Sistem Rekomendasi Rute Evakuasi Tsunami Berbasis Agen Pencarian Cerdas: Studi Kasus Kota Banda Aceh*


## 1. Profil Domain Bisnis

BPBD Kota Banda Aceh merupakan instansi pemerintah daerah yang bertanggung jawab atas mitigasi dan penanggulangan bencana di wilayah pesisir Kota Banda Aceh. Kota ini memiliki risiko tinggi terhadap gempa dan tsunami, mengingat sejarah bencana tsunami tahun 2004 yang menimbulkan kerugian besar bagi masyarakat dan infrastruktur. Dalam upaya mitigasi, BPBD mengoperasikan sistem peringatan dini berbasis sirene yang tersebar di beberapa titik strategis kota, seperti kawasan Jalan Cut Mutia, Taman Putroe Phang, Kantor Camat Baiturrahman, Indrapuri, Keutapang, dan Kilometer Nol. Selain itu, instansi ini juga menyediakan peta jalur evakuasi tsunami yang dikelompokkan berdasarkan sektor wilayah kota, mulai dari Sektor A hingga E. Meskipun sistem tersebut telah tersedia, pendekatan yang digunakan masih bersifat statis dan belum sepenuhnya mampu memberikan rekomendasi rute yang adaptif terhadap kondisi real-time saat bencana terjadi.

## 2. Alur Proses Saat Ini (As-Is)

1.	Sensor gempa dari BMKG atau lembaga terkait mendeteksi potensi tsunami, lalu BPBD Kota Banda Aceh menerima peringatan dini.
2.	Petugas BPBD mengaktifkan sirene peringatan dini di titik-titik strategis di kota.
3.	Warga merujuk pada peta evakuasi statis per sektor untuk menentukan arah evakuasi menuju shelter atau dataran tinggi terdekat.
4.	Peta evakuasi yang digunakan masih bersifat statis dan seragam untuk semua kondisi, sehingga belum dapat menyesuaikan rekomendasi rute secara real-time berdasarkan kondisi yang berubah, seperti jalur yang rusak, kepadatan massa, atau hambatan lalu lintas.
5.	Petugas lapangan harus berkoordinasi secara manual saat muncul kendala di lapangan, seperti kemacetan atau jalur yang terputus. Kegiatan simulasi dan uji sirene rutin dilakukan secara berkala, tetapi bersifat latihan dan belum menjadi sistem rekomendasi rute adaptif yang berjalan secara real-time.


## 3. Pain Points

1.	Rute evakuasi bersifat statis dan tidak responsif terhadap kondisi real-time: peta jalur evakuasi per sektor hanya memberikan panduan umum, sehingga tidak dapat menyesuaikan rekomendasi saat situasi berubah.
2.	Belum ada personalisasi rute berdasarkan lokasi titik bahaya: warga dalam satu sektor dapat memiliki kebutuhan rute yang berbeda tergantung kondisi di lapangan, namun peta yang digunakan sama untuk semua.
3.	Potensi penumpukan massa pada jalur yang populer: banyak warga cenderung memilih jalur yang sama, sehingga terjadi bottleneck dan memperlambat proses evakuasi.
4.	Risiko jalur yang berubah tidak terdeteksi secara otomatis: jalur yang rusak akibat gempa, longsor, atau kerusakan infrastruktur tidak selalu ter-update dalam peta, sehingga dapat mengarahkan warga ke jalur yang berbahaya.
5.	Ketergantungan pada keputusan manual: proses pengambilan keputusan dan koordinasi masih dilakukan secara manual, padahal waktu evakuasi tsunami sangat terbatas dan memerlukan respon yang cepat.


## 4. Justifikasi AI (Search-based Agent)

Proses evakuasi yang saat ini masih bergantung pada sirene dan peta kertas statis tidak mampu mengevaluasi secara cepat dan konsisten kombinasi tiga parameter kritis pada setiap segmen jalan—jarak fisik ($d$), tingkat risiko tsunami/kerusakan ($r$), dan kepadatan lalu lintas ($c$)—ketika harus memilih shelter tujuan terbaik. Oleh karena itu, diperlukan sebuah **agen pencari berbasis graf (*search-based agent*)** yang memodelkan jaringan evakuasi Kota Banda Aceh sebagai graf berbobot formal 5-tupel $(X, A, T, G, C)$ dengan fungsi biaya transisi:

$$C(u, v) = d_{uv} \cdot (1 + r_{uv}) \cdot (1 + c_{uv})$$

Dengan membandingkan **Uniform Cost Search (UCS)** sebagai *baseline* penjamin optimalitas dan **A\* Search** berbantuan heuristik jarak garis lurus Euclidean $h(n)$ ke shelter terdekat, sistem dapat menemukan rute evakuasi berbiaya minimum secara deterministik sekaligus memangkas ruang pencarian (*nodes expanded*).

## 5. Ruang Lingkup & Target Solusi Konkret (MVP Milestone 1)

Agar solusi mengerucut dan selaras dengan prototipe yang dibangun pada Milestone 1, ruang lingkup sistem didefinisikan secara spesifik sebagai berikut:

### 5.1 Pengguna Utama & Konteks Penggunaan
- **Pengguna Target:** Petugas **Pusdalops PB BPBD Kota Banda Aceh** untuk kebutuhan simulasi perencanaan jalur evakuasi, evaluasi kerawanan koridor jalan, dan penentuan rekomendasi rute menuju shelter pada fase kesiapsiagaan maupun tanggap darurat awal.

### 5.2 Spesifikasi Input–Proses–Output Prototipe
- **Input:**
  1. Model graf jalan evakuasi Kota Banda Aceh berisi **15 simpul** (4 titik bahaya pesisir: `Ulee_Lheue`, `Lampulo`, `Peunayong`, `Cut_Mutia`; 7 persimpangan/penghubung; dan 4 *designated shelter*: `Escape_Building_Lambung`, `Escape_Building_Alue_Deah`, `Museum_Tsunami`, `Dataran_Tinggi_Mata_Ie`) beserta **20 ruas jalan dua arah (40 transisi terarah)** yang memuat atribut `distance_km`, `risk_factor`, `congestion_factor`, dan status `is_passable`.
  2. ID simpul asal bahaya yang dievaluasi.
- **Proses:**
  1. Memvalidasi sifat *admissible* dan *consistent* fungsi heuristik Euclidean $h(n) \le h^*(n)$ pada seluruh simpul graf.
  2. Menjalankan algoritma **UCS** dan **A\* Search** berbasis antrean prioritas (`heapq`) pada graf berbobot.
- **Output:**
  1. Rute terurut dari titik bahaya menuju shelter aman dengan total biaya operasional minimum $C^*$.
  2. Rincian jarak fisik, biaya tiap segmen, jumlah simpul diekspansi, dan persentase penghematan pencarian A\* terhadap UCS, serta visualisasi peta jaringan dan perbandingan kinerja (`output/*.png`).

### 5.3 Metrik Keberhasilan (KPI) Milestone 1
1. **Optimalitas 100%:** Total biaya jalur $C^*$ hasil A\* Search sama persis dengan UCS pada seluruh skenario titik bahaya.
2. **Validitas Heuristik 100%:** Seluruh 15 simpul memenuhi $h(n) \le h^*(n)$ (*admissible*) dan $h(u) \le C(u,v) + h(v)$ (*consistent*).
3. **Efisiensi Pencarian:** Jumlah simpul yang diekspansi A\* lebih kecil atau sama dengan UCS ($\text{exp}_{A^*} \le \text{exp}_{UCS}$), dengan penghematan terukur pada skenario dengan jalur bercabang (`Peunayong`, `Cut_Mutia`).

### 5.4 Batasan Ruang Lingkup (Scope Boundaries)
- **Lingkup Milestone 1:** Fokus murni pada pencarian jalur tunggal optimal di atas model graf *snapshot* deterministik.
- **Di luar Lingkup Milestone 1 (ditangani bertahap):** Belum terhubung ke feed sensor IoT/BMKG *live*, GPS pengguna individual, ataupun optimasi alokasi kapasitas armada/pengungsi multi-truk (yang dikembangkan pada **Milestone 2** menggunakan OSMnx & *Genetic Algorithm*) serta temu balik SOP kebencanaan berbasis RAG (pada **Milestone 3**).