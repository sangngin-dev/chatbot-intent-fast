# Chatbot Informasi FAST — Klasifikasi Intent (Project UAS NLP)

Pipeline NLP offline dan online untuk mengenali maksud (intent) pertanyaan mahasiswa
Fakultas Sains dan Teknologi UHN I Gusti Bagus Sugriwa Denpasar, lalu menampilkan
jawaban yang sesuai. Kelanjutan Project UTS (data, preprocessing, split, TF-IDF).

**Penulis:** SANGNGIN (2313231016) · Pemrosesan Bahasa Alami (MKP04) · IF23B  
**Repositori:** https://github.com/sangngin-dev/chatbot-intent-fast

| | |
|---|---|
| Tugas | Klasifikasi teks 10 intent (jadwal, KRS, UKT, beasiswa, skripsi, KKN/PKL, surat, kontak, lokasi, sapaan) |
| Model aktif | `models/v2`: TF-IDF kata (unigram) + Logistic Regression, C=100 |
| Versi demo | tag git `v2.0` (model v2); model awal di tag `v1.0` |
| Hasil v1 → v2 (data uji baru, n=40) | macro-F1 0,877 → 0,902 |

## 1. Pemasangan

```bash
git clone https://github.com/sangngin-dev/chatbot-intent-fast.git chatbot-intent-fast
cd chatbot-intent-fast
python -m venv .venv
.venv\Scripts\activate            # Windows   (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Model terlatih sudah ada di folder `models/` (sekitar 300 KB per versi, diunggah sebagai
berkas biasa, tanpa Git LFS). Tidak perlu melatih ulang untuk menjalankan aplikasi.

## 2. Menjalankan aplikasi (pipeline online)

```bash
streamlit run app.py
```

Buka http://localhost:8501. Versi model bisa dipilih di sidebar (v1 atau v2).

Tanpa antarmuka web, satu prediksi bisa diuji dari terminal:

```bash
python src/online.py "kpn batas krs smt ini?"
```

### Contoh input dan output (model v2)

| Input | Teks setelah preprocessing | Output |
|---|---|---|
| `kpn batas krs smt genap?` | `kapan batas krs semester genap` | `krs_registrasi` (0,99), jawaban KRS |
| `sy Komang NIM 2313231099 lupa pw siakad, gmn mau krs?` | `saya <nama> nim <nim> lupa password siakad bagaimana mau krs` | `krs_registrasi` (1,00) |
| `tempat fotokopi dekat kampus dmn` | `tempat fotokopi dekat kampus dimana` | `lokasi_fasilitas` (0,99) |
| `cukup sekian` | `cukup sekian` | fallback (confidence 0,36 < 0,57): "Maaf, saya belum yakin…" |
| *(kosong)* | – | Peringatan "Pertanyaan kosong", tidak diproses model |

## 3. Pipeline offline (membangun ulang model)

```bash
python src/build_dataset.py      # korpus mentah UTS -> data/raw/
python src/pipeline.py           # EDA, preprocessing, group split, TF-IDF (UTS)
python src/train.py --version v1 # pelatihan + pemilihan konfigurasi + evaluasi + simpan
python scripts/simulate_demo.py --version v1   # sesi uji online -> logs/log_demo_v1.csv
# siklus perbaikan dari umpan balik log:
python src/train.py --version v2 --slang resources/slang_dict_v2.csv \
       --extra data/feedback/feedback_additions.csv --keep-config v1 \
       --notes "Siklus umpan balik 1"
python scripts/simulate_demo.py --version v2
python scripts/evaluate_versions.py   # bukti evaluasi -> reports/uas/
python scripts/draw_diagrams.py       # diagram laporan
```

Seed tetap `42` (`src/config.py`), sehingga menjalankan ulang menghasilkan model dan angka yang sama.

## 4. Fungsi tiap berkas

| Berkas / folder | Fungsi |
|---|---|
| `app.py` | Aplikasi Streamlit: input, validasi, prediksi, jawaban, log, tombol umpan balik |
| `src/online.py` | Inti pipeline online (`IntentService`): muat model, validasi, inferensi, log, umpan balik |
| `src/train.py` | Inti pipeline offline: pelatihan dua pendekatan, group 5-fold CV, evaluasi test, simpan artefak |
| `src/preprocess.py` | Aturan preprocessing (anonimisasi, pembersihan, tokenisasi, normalisasi slang); dipakai offline dan online |
| `src/pipeline.py`, `src/build_dataset.py`, `src/config.py` | Pipeline data UTS dan konfigurasi (seed, path) |
| `models/v1/`, `models/v2/` | **Model terlatih** dan komponennya (lihat tabel di bawah) |
| `models/ACTIVE_VERSION` | Versi yang dimuat aplikasi secara default (`v2`) |
| `data/raw`, `data/interim`, `data/processed` | Korpus UTS: mentah, bersih, dan split train/val/test |
| `data/uji_baru/uji_baru.csv` | 40 pertanyaan baru, tidak dipakai melatih atau memperbaiki model; untuk membandingkan v1 dan v2 secara adil |
| `data/feedback/feedback_additions.csv` | 15 kalimat dari 5 kegagalan log v1 (data tambahan v2) |
| `resources/slang_dict.csv`, `resources/slang_dict_v2.csv` | Kamus slang v1 dan v2 (+6 entri) |
| `resources/jawaban_intent.json` | Templat jawaban per intent dan pesan fallback |
| `logs/log_demo_v1.csv`, `logs/log_demo_v2.csv` | Log anonim sesi uji (teks dianonimkan, waktu respons, umpan balik) |
| `logs/log_demo.csv` | Log dari aplikasi yang dijalankan langsung |
| `scripts/` | Sesi uji online, evaluasi v1 vs v2, gambar diagram |
| `reports/uas/` | Bukti evaluasi (CSV, grafik) dan laporan UAS |
| `reports/*.md/pdf`, `notebooks/` | Laporan dan notebook UTS |

### Isi `models/vX/`

| Berkas | Isi |
|---|---|
| `model.joblib` | Pipeline scikit-learn terlatih (TF-IDF + Logistic Regression) |
| `tfidf.joblib` | Vectorizer yang sudah di-fit (salinan terpisah) |
| `label_map.json` | Indeks keluaran model → nama intent |
| `slang_dict.csv` | Kamus slang yang dipakai saat model dilatih (dimuat ulang saat online) |
| `config.json` | Versi, seed, parameter, ambang fallback, versi pustaka, catatan perubahan |
| `hasil_evaluasi.csv` | Skor kedua pendekatan (CV, validation, test) |
| `hasil_pemilihan_konfigurasi.csv` | Seluruh kombinasi konfigurasi yang diuji |
| `classification_report_test.csv`, `confusion_matrix*.png` | Metrik per kelas dan confusion matrix test |
| `prediksi_test.csv`, `kesalahan_test.csv` | Prediksi dan kesalahan pada test |

## 5. Versi model

| Tag | Model | Perubahan |
|---|---|---|
| `v1.0` | `models/v1` | Model awal dari data UTS; konfigurasi dipilih dengan group 5-fold CV |
| `v2.0` | `models/v2` | Siklus umpan balik 1: +6 entri kamus slang (`parkiran`, `pw`, `legalisasi`, …), +15 kalimat dari 5 kegagalan log v1; konfigurasi v1 dipertahankan |

Membuat tag:

```bash
git tag -a v1.0 -m "Model v1"
git tag -a v2.0 -m "Model v2: siklus umpan balik 1"
git push origin --tags
```

## 6. Uji dari folder baru

```bash
git clone https://github.com/sangngin-dev/chatbot-intent-fast.git uji && cd uji
pip install -r requirements.txt
python src/online.py "ukt bisa dicicil gak"   # memuat models/v2, tanpa pelatihan
```

Jika muncul peringatan versi scikit-learn yang berbeda, pasang versi di `requirements.txt`,
atau bangun ulang model dengan `python src/train.py --version v1` (hasilnya identik karena seed tetap).

## 7. Sumber, lisensi, dan privasi

- **Data:** disusun sendiri (seed + parafrase) dengan acuan topik dari situs fakultas
  (http://www.fast.uhnsugriwa.ac.id). Tidak ada data pribadi asli; nama, NIM, nomor HP, dan email
  pada baris simulasi bersifat fiktif.
- **Model:** dilatih sendiri dengan scikit-learn (BSD-3). Tidak memakai model pretrained.
- **Kode:** lisensi MIT (`LICENSE`).
- **Log:** hanya menyimpan teks yang sudah dianonimkan, jadi teks asli pengguna tidak disimpan.
  ID sesi acak dan tidak terkait identitas.
- **Jawaban:** `resources/jawaban_intent.json` berisi templat arahan umum tanpa tanggal atau
  nominal. Isi detailnya wajib disalin dari informasi resmi fakultas sebelum dipakai mahasiswa.
- **Bantuan AI:** ChatGPT (diskusi judul dan rancangan data) dan Claude (perencanaan, draf kode,
  draf laporan). Semua hasil diverifikasi penulis dengan menjalankan ulang kode dan mencocokkan angka.
