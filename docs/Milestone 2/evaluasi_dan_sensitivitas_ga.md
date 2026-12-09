# Evaluasi, Kelayakan, dan Analisis Sensitivitas Genetic Algorithm (Milestone 2)

Dokumen ini melengkapi laporan Milestone 2 dengan pembaruan matriks spasial 5 titik bahaya riil menuju 6 shelter resmi Banda Aceh, status kelayakan (*feasibility*) solver, serta analisis sensitivitas parameter *Genetic Algorithm* (GA).

## 1. Pembaruan Matriks Spasial OpenStreetMap (`data/distance_matrix.json`)

Lima titik bahaya pesisir Kota Banda Aceh dimuat lengkap selaras dengan Milestone 1 (`Ulee_Lheue`, `Lampulo`, `Peunayong`, `Cut_Mutia`, `Gampong_Pande`) menuju **6 shelter resmi Banda Aceh** (`Escape_Building_Lambung`, `Escape_Building_Alue_Deah`, `Escape_Building_Deah_Glumpang`, `TDMRC_Ulee_Lheue`, `Museum_Tsunami`, `Dataran_Tinggi_Mata_Ie` di Darul Imarah) berbasis jaringan jalan OpenStreetMap Banda Aceh:

- **Ulee Lheue (`demand = 450`):** Shelter terdekat `TDMRC_Ulee_Lheue` (`0.62` menit / `0.8` km), disusul `Escape_Building_Lambung` (`1.2` menit / `1.6` km).
- **Lampulo (`demand = 400`):** Shelter terdekat `Museum_Tsunami` (`3.8` menit / `4.0` km).
- **Peunayong (`demand = 500`):** Shelter terdekat `Museum_Tsunami` (`1.5` menit / `1.8` km).
- **Cut Mutia (`demand = 350`):** Shelter terdekat `Museum_Tsunami` (`1.6` menit / `1.7` km).
- **Gampong Pande (`demand = 300`):** Shelter terdekat `Escape_Building_Alue_Deah` (`2.7` menit / `3.0` km).

## 2. Kelayakan Default Solver & Hasil Benchmark

- **Perbaikan Kapasitas Default (`GASettings`):** `truck_capacity` default disesuaikan dari `100` menjadi `600` (melebihi demand maksimum titik bahaya sebesar `500`), sehingga eksekusi `uv run python -m src.ga_solver` menghasilkan solusi **100% feasible** (`total_penalty = 0.0`) dan `evolve()` / `summarize_plan()` melaporkan indikator `is_feasible` secara eksplisit.
- **Ringkasan Benchmark Skala Kecil vs Besar (`seed=42`, `pop=50`, `gen=50`, `truck_capacity=600`):**
  - **Kecil** (3 truk, 2 titik bahaya, 0 sintetis): rata-rata runtime `0.014866 s`, mean best fitness `0.12148453`, `feasibility_rate = 100%` (`penalty = 0.0`).
  - **Besar** (15 truk, 10 titik bahaya, 5 sintetis): rata-rata runtime `0.045373 s`, mean best fitness `0.03947955`, `feasibility_rate = 100%` (`penalty = 0.0`).

## 3. Analisis Sensitivitas Parameter & Batasan (`output/benchmark_sensitivity.png`)

Uji sensitivitas dijalankan dengan `run_sensitivity_analysis(...)` pada `src/benchmark.py` (`num_trucks=5`, `base_population_size=50`, `base_generations=50`, `base_truck_capacity=600`, `repeats=3`):

1. **Sensitivitas `truck_capacity` (300, 500, 600, 800):**
   - Pada `truck_capacity = 300`, solusi **0% feasible** (`mean_penalty = 50000.0`, `mean_best_fitness = 0.00001999`) karena seluruh 5 zona bahaya (`300–500` jiwa) atau beban gabungan tidak cukup ditampung secara layak.
   - Mulai `truck_capacity >= 500`, seluruh uji coba mencapai **100% feasible** (`mean_penalty = 0.0`, `mean_best_fitness = 0.0711143`).
2. **Sensitivitas `population_size` (20, 50, 100):**
   - Seluruh variasi `20` (`0.008194 s`), `50` (`0.021090 s`), dan `100` (`0.048119 s`) mencapai mean best fitness optimal yang stabil (`0.0711143`, `100% feasible`), dengan `pop=50` menjadi titik kompromi cepat di ~21 ms.
3. **Sensitivitas `mutation_rate` (0.05, 0.10, 0.20, 0.30):**
   - Seluruh rentang `0.05–0.30` mencapai fitness rata-rata identik (`0.0711143`, `100% feasible`) berkat perlindungan elitisme (`elitism_count=2`) dan tournament selection.

*(Visualisasi lengkap tersimpan di [benchmark_sensitivity.png](../../output/benchmark_sensitivity.png), peta rute di [peta_rute_riil.png](../../output/peta_rute_riil.png), dan rincian JSON di [benchmark_results.json](../../output/benchmark_results.json).)*
