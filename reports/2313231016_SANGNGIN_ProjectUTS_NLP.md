---
title: "Klasifikasi Intent Pertanyaan Mahasiswa untuk Chatbot Layanan Informasi Fakultas Sains dan Teknologi UHN I Gusti Bagus Sugriwa Denpasar"
subtitle: "Project UTS Individu — Persiapan Data dan Representasi Teks NLP"
---

| | |
|---|---|
| **Nama** | SANGNGIN |
| **NIM** | 2313231016 |
| **Kelas** | VII / IF23B |
| **Mata Kuliah** | Pemrosesan Bahasa Alami (MKP04) |
| **Dosen** | I Made Anom Mahartha Dinata, S.Kom., M.Kom. |
| **Tautan kode & data** | [tautan GitHub / Google Drive, akses baca] |

## 1. Masalah dan Pengguna

### 1.1 Latar belakang

Mahasiswa Fakultas Sains dan Teknologi (FAST) sering menanyakan hal yang sama berulang kali kepada admin prodi, tata usaha, atau di grup angkatan: kapan batas KRS, berapa UKT, bagaimana mengurus surat aktif kuliah, dan sebagainya. Informasi tersebut sebenarnya tersebar di situs fakultas, kalender akademik, dan pengumuman, tetapi sulit dicari. Pertanyaan juga sering datang di luar jam kerja. Sebuah chatbot layanan informasi dapat menjawab pertanyaan rutin ini secara otomatis, dan komponen pertamanya adalah **pemahaman maksud (intent) dari pertanyaan pengguna**.

### 1.2 Definisi tugas

| Aspek | Keterangan |
|---|---|
| Tugas NLP | Klasifikasi teks multikelas (*intent classification*), topik Chatbot Fakultas |
| Pengguna | Mahasiswa aktif FAST (utama), calon mahasiswa, dan staf administrasi yang terbantu karena beban pertanyaan rutin berkurang |
| Input | Satu kalimat pertanyaan berbahasa Indonesia, formal maupun informal (singkatan, slang, salah ketik), mis. "kpn batas krs smt ini?" |
| Output | Satu label dari 10 intent, mis. `krs_registrasi`. Pada UAS, label dipetakan ke jawaban yang sesuai |
| Manfaat | Layanan informasi 24 jam, jawaban konsisten, mengurangi pertanyaan berulang ke staf, dan menjadi dasar chatbot fakultas yang bisa dikembangkan |

## 2. Data

### 2.1 Sumber, izin, dan cara penyusunan

Tidak ditemukan dataset publik berlabel intent untuk layanan akademik FAST UHN Sugriwa. Literatur juga mencatat bahwa dataset intent chatbot berbahasa Indonesia masih jarang tersedia, sehingga penelitian chatbot kampus umumnya menyusun dataset sendiri, misalnya dari buku panduan mahasiswa [4] atau dari kumpulan pertanyaan FAQ [5]. Korpus pada proyek ini disusun sendiri dengan langkah berikut.

1. **Penentuan topik.** Sepuluh kategori layanan ditetapkan berdasarkan jenis informasi yang lazim diumumkan di situs fakultas (http://www.fast.uhnsugriwa.ac.id) dan pengalaman sebagai mahasiswa.
2. **Seed.** Untuk setiap intent ditulis 6 pertanyaan seed yang mewakili sub-topik berbeda. Contoh untuk `biaya_ukt`: besaran UKT, batas bayar, cara bayar, cicilan, penurunan golongan, dan keterlambatan.
3. **Parafrase.** Setiap seed dikembangkan menjadi 5 variasi: formal, santai, singkatan/slang, salah ketik, dan struktur kalimat berbeda. Seed dan parafrasenya diberi `group_id` yang sama.
4. **Simulasi pesan chat.** Sebanyak 10 pesan bergaya grup WhatsApp ditambahkan. Pesan ini memuat noise realistis (emoji, huruf kapital semua, URL, mention) dan **data pribadi fiktif** (nama, NIM, nomor HP, email) untuk menguji langkah anonimisasi. Ditambahkan juga 8 duplikat persis dan 3 baris kosong untuk menguji langkah pembersihan.

**Izin dan lisensi.** Seluruh kalimat ditulis sendiri (dengan bantuan AI, lihat Bagian 8). Tidak ada teks yang disalin dari sumber berhak cipta dan tidak ada data pribadi asli, sehingga tidak diperlukan izin pihak ketiga. Situs fakultas hanya dipakai sebagai acuan topik.

**Keterbatasan.** Data bersifat semi-sintetis, sehingga gaya bahasanya bisa berbeda dari pertanyaan mahasiswa sungguhan. Perbaikannya direncanakan pada UAS dengan menambah pertanyaan asli melalui Google Form (Bagian 6.5).

### 2.2 Ukuran, bahasa, dan struktur

- **Ukuran:** 381 baris mentah, 10 intent, 73 kelompok (62 kelompok seed+parafrase, 11 kelompok tunggal simulasi/kosong).
- **Bahasa:** Indonesia (formal dan informal), dengan sedikit istilah lokal Bali (*om swastiastu*, *suksma*) dan istilah kampus (KRS, UKT, SIAKAD, sempro).
- **Format:** CSV (`data/raw/fast_intent_raw.csv`) dengan kolom berikut.

| Kolom | Contoh | Keterangan |
|---|---|---|
| `id` | r0008 | Identitas baris |
| `text` | "kpn mulai kuliah smt ganjil" | Pertanyaan mentah |
| `intent` | `jadwal_akademik` | Label |
| `group_id` | g001 | Kelompok seed + parafrase (dasar group split) |
| `source` | seed / parafrase / simulasi_chat | Asal baris |

### 2.3 Label dan pedoman anotasi

Label diberikan per kalimat berdasarkan **kebutuhan informasi utama** penanya. Jika kalimat menyentuh dua topik, label mengikuti hal yang ingin diketahui. Contoh: "belum bayar UKT, bisa KRS?" diberi label `biaya_ukt` karena pertanyaannya tentang konsekuensi keterlambatan pembayaran.

| Intent | Definisi | Contoh |
|---|---|---|
| `jadwal_akademik` | Kalender akademik, awal kuliah, UTS/UAS, libur, jadwal kelas | "kapan jadwal UTS semester ini?" |
| `krs_registrasi` | Pengisian/perubahan KRS, batas SKS, kendala login saat KRS, registrasi ulang | "batas isi krs sampe kapan?" |
| `biaya_ukt` | Besaran, pembayaran, cicilan, keringanan, dan keterlambatan UKT | "ukt bisa dicicil gak" |
| `beasiswa` | Jenis, syarat, jadwal, berkas, dan pengumuman beasiswa | "syarat kip kuliah apa aja?" |
| `skripsi_ta` | Judul, dosen pembimbing, sempro, sidang, pedoman penulisan, plagiasi | "jadwal sempro bulan ini" |
| `kkn_pkl` | Pendaftaran/syarat KKN, tempat dan surat PKL/magang, laporan | "magang dihitung brp sks" |
| `surat_layanan_akademik` | Surat aktif kuliah, transkrip, cuti, legalisir, KTM, izin penelitian | "ktm hilang gimana?" |
| `kontak_prodi_dosen` | Kontak admin/prodi, kaprodi, dosen PA, jam layanan, email, media sosial | "kaprodi informatika siapa?" |
| `lokasi_fasilitas` | Lokasi kampus, lab, perpustakaan, wifi, ruang kelas, parkir | "lab komputer dimana?" |
| `sapaan_lainnya` | Salam, terima kasih, pertanyaan tentang bot, di luar topik, keluhan jawaban | "makasih ya" |

### 2.4 Pemeriksaan data (EDA)

| Pemeriksaan | Hasil |
|---|---|
| Baris kosong/NaN | 3 baris (2 NaN, 1 hanya spasi) |
| Duplikat persis (text + intent) | 8 baris |
| Konflik label (teks sama, label berbeda) | 0 |
| Distribusi label | Seimbang: 37–41 kalimat per intent |
| Panjang teks | Rata-rata 5,34 kata (median 5, min 1, maks 14); rata-rata 33,6 karakter |
| Baris dengan data pribadi/URL | 7 baris (semua `simulasi_chat`, fiktif) |

![Distribusi intent pada data mentah](figures/label_distribution_raw.png){width=78%}

![Distribusi panjang pertanyaan](figures/length_distribution_raw.png){width=78%}

Kalimat sangat pendek (median 5 kata) berarti setiap kata membawa banyak informasi. Kehilangan satu kata, misalnya kata tanya, bisa mengubah intent. Temuan ini menjadi dasar keputusan preprocessing di Bagian 3.

### 2.5 Privasi

Anonimisasi dijalankan sebagai langkah pertama preprocessing, sebelum data lain diproses. Email, URL, nomor HP, NIM (8–12 digit), mention, dan nama yang muncul tepat sebelum kata "NIM" diganti dengan placeholder `<email>`, `<url>`, `<phone>`, `<nim>`, `<mention>`, dan `<nama>`. Placeholder dipertahankan sebagai token agar model tetap tahu bahwa ada informasi identitas di kalimat tanpa melihat nilainya. Pendeteksian nama masih berbasis aturan sederhana, sehingga nama yang tidak diikuti "NIM" belum tersamarkan. Pada data asli di UAS, langkah ini akan ditambah pemeriksaan manual atau NER.

## 3. Preprocessing

### 3.1 Langkah yang dipakai

Fungsi `preprocess()` di `src/preprocess.py` menjalankan langkah berikut secara berurutan. Fungsi yang sama akan dipakai di UAS untuk training dan demo, sehingga input pengguna diproses persis seperti data latih.

1. **Pembersihan dataset.** Hapus baris kosong (381 → 378), lalu hapus duplikat persis (378 → 370). Setelah normalisasi tidak ditemukan duplikat tambahan maupun konflik label. Hasil akhir: **370 kalimat**.
2. **Anonimisasi** data pribadi menjadi placeholder (Bagian 2.5).
3. **Pembersihan teks.** Buang emoji dan simbol, rapikan tanda baca berulang ("???" → "?") dan spasi.
4. **Case folding** (lowercase), misalnya "WIFI KAMPUS GA KONEK" → "wifi kampus ga konek".
5. **Tokenisasi** dengan regex yang mempertahankan placeholder `<...>` sebagai satu token dan membuang tanda baca.
6. **Normalisasi slang/singkatan** dengan kamus 59 entri (`resources/slang_dict.csv`), mis. kpn→kapan, gmn→bagaimana, smt→semester, sempro→seminar proposal, gak/ga→tidak. Kamus juga memperbaiki salah ketik yang sering muncul (kapn, kulah, semster).

### 3.2 Langkah yang sengaja dihindari

- **Stopword removal.** Daftar stopword umum bahasa Indonesia memuat kata tanya (*kapan, berapa, dimana, siapa, bagaimana*) dan negasi (*tidak, belum*). Pada kalimat yang rata-rata hanya 5 kata, kata-kata ini justru pembeda intent. Contoh di notebook: "kapan batas akhir pengisian krs" menjadi "batas akhir pengisian krs", sedangkan "tidak bisa login siakad untuk krs" menjadi "login siakad krs". Makna kendala/negasi hilang.
- **Stemming.** Stemmer bahasa Indonesia memotong imbuhan sehingga istilah domain bisa tergabung atau terpotong salah (*perkuliahan, pembimbing, pengajuan*). Karena kalimatnya pendek dan bigram TF-IDF sudah menangkap frasa, stemming tidak dipakai di UTS. Dampaknya akan diuji sebagai variasi pada UAS dengan data validasi.
- **Normalisasi "min".** Kata "min" bisa berarti sapaan "admin" atau "minimal" ("ipk min buat beasiswa"). Karena ambigu, kata ini sengaja tidak dinormalisasi.

### 3.3 Contoh sebelum dan sesudah preprocessing

| Kasus | Sebelum | Sesudah |
|---|---|---|
| Singkatan | kpn mulai kuliah smt ganjil | kapan mulai kuliah semester ganjil |
| Negasi | gak bisa login siakad buat krs gimana ya | tidak bisa login siakad buat krs bagaimana ya |
| Negasi + lintas topik | belum bayar ukt bisa krs ga | belum bayar ukt bisa krs tidak |
| Entitas/PII | pak sy Made Wirawan NIM 2301020077 mau minta surat aktif kuliah | pak saya \<nama\> nim \<nim\> mau minta surat aktif kuliah |
| Nomor HP | kak sy udh transfer ukt tp blm masuk, bukti sy kirim ke 081234567890 ya | kak saya sudah transfer ukt tapi belum masuk bukti saya kirim ke \<phone\> ya |
| Emoji & tanda baca | !!! sempro bulan ini kapan ??? 🙏🙏 | seminar proposal bulan ini kapan |
| Salah ketik | kapn kulah semster ganjil di mulai | kapan kuliah semester ganjil di mulai |
| Ambigu "min" | ipk min buat beasiswa brp? | ipk min buat beasiswa berapa |
| Email | berkas beasiswa sy kirim ke email budi.santoso99@gmail.com blm dibalas | berkas beasiswa saya kirim ke email \<email\> belum dibalas |
| Kapital semua | WIFI KAMPUS GA KONEK DARI TADI | wifi kampus tidak konek dari tadi |

### 3.4 Risiko hilangnya informasi dan perbaikannya

| Risiko | Dampak | Perbaikan |
|---|---|---|
| Emoji dibuang | Nuansa emosi/keluhan hilang ("🙏" = memohon) | Belum penting untuk intent. Jika dibutuhkan, emoji dapat dipetakan ke token, mis. `<emoji_mohon>` |
| Tanda baca dibuang | Tanda tanya penanda pertanyaan hilang | Kata tanya tetap ada, dan bigram menangkap pola tanya |
| Kamus slang belum lengkap | Slang baru (mis. "nyicil", "konek") tidak dinormalisasi dan menjadi OOV | Kamus diperluas dari kesalahan model di UAS |
| Pemetaan "ga" → "tidak" di akhir kalimat | "bisa krs ga" adalah partikel tanya, bukan negasi murni | Tetap dipakai karena maknanya serupa ("bisa atau tidak"). Dicek di analisis kesalahan UAS |
| Anonimisasi nama berbasis aturan | Nama tanpa kata "NIM" lolos | Pemeriksaan manual dan NER pada data asli |
| "ta" → "tugas akhir", "tu" → "tata usaha" | Salah ubah jika kata itu bermakna lain | Kata ini jarang bermakna lain di domain kampus. Dipantau di UAS |

## 4. Pembagian Data dan Pencegahan Kebocoran

### 4.1 Metode

Karena satu seed punya 5 parafrase yang sangat mirip, split acak per kalimat akan menempatkan parafrase dari pertanyaan yang sama di train dan test sekaligus. Akibatnya skor test akan terlalu optimistis (*leakage*). Untuk mencegahnya digunakan **stratified group split**:

- Unit pembagian adalah `group_id` (seed + seluruh parafrasenya).
- Per intent, kelompok diacak dengan `SEED = 42`, lalu **1 kelompok → test, 1 kelompok → validation, sisanya → train**. Hasilnya, setiap split punya distribusi label yang sama.
- Kelompok tunggal `simulasi_chat` selalu masuk train agar val/test berisi kelompok lengkap yang sebanding antar intent.
- Duplikat dihapus **sebelum** split.
- Validation dipakai untuk memilih konfigurasi di UAS. Test hanya dipakai sekali untuk evaluasi akhir.

### 4.2 Hasil

| Split | Kalimat | Kelompok | Per intent |
|---|---|---|---|
| Train | 250 (67,6%) | 50 | 25 |
| Validation | 60 (16,2%) | 10 | 6 |
| Test | 60 (16,2%) | 10 | 6 |

![Distribusi intent per split](figures/split_distribution.png){width=78%}

**Cek kebocoran (otomatis di `check_leakage()`):** irisan `group_id` train–val, train–test, dan val–test = 0. Irisan teks hasil preprocessing train–test dan train–val juga = 0. Indeks split (id baris dan group_id) beserta seed disimpan di `artifacts/split_indices.json`.

Konsekuensi split ini: test menguji **sub-topik yang tidak pernah dilihat di train**. Contohnya, kelompok "parkir" pada `lokasi_fasilitas` seluruhnya ada di test. Skenario ini lebih sulit, tetapi lebih jujur untuk chatbot yang akan menerima pertanyaan baru.

## 5. Representasi Teks: TF-IDF

### 5.1 Konfigurasi

Representasi yang dipilih adalah **TF-IDF** (scikit-learn `TfidfVectorizer`) karena cocok untuk data kecil, cepat, mudah diinterpretasi, dan menjadi input baseline linear di UAS.

| Parameter | Nilai | Alasan |
|---|---|---|
| `ngram_range` | (1, 2) | Bigram menangkap frasa seperti "batas krs", "surat aktif", "dosen pembimbing" |
| `min_df` | 1 | Data kecil. `min_df=2` akan membuang banyak istilah khas sub-topik |
| `sublinear_tf` | True | Meredam kata yang berulang dalam satu kalimat |
| `lowercase` | False | Sudah dilakukan saat preprocessing |
| `token_pattern` | `<\w+>` atau kata | Placeholder `<nim>`, `<phone>`, dll. tetap menjadi token utuh |

Vectorizer **di-fit hanya pada train**, lalu `transform` dipakai untuk validation dan test.

### 5.2 Hasil representasi

- **Ukuran kosakata:** 1.183 fitur (unigram + bigram dari train).
- **Ukuran matriks:** X_train 250 × 1.183, X_val 60 × 1.183, X_test 60 × 1.183 (sparse, kepadatan 0,84%).
- **Fitur paling umum (IDF terendah):** bagaimana, apa, kapan, beasiswa, ukt, semester, bisa, berapa, kuliah, cara. Kata tanya termasuk fitur paling sering, yang mengonfirmasi keputusan tidak membuang stopword.
- **Placeholder dalam kosakata:** `<email>`, `<mention>`, `<nama>`, `<nim>`, `<phone>`, `<url>`.

Contoh vektor (bobot non-nol tertinggi):

| Kalimat (intent) | Fitur dan bobot |
|---|---|
| "dosen wali saya siapa ya" (`kontak_prodi_dosen`) | dosen wali 0,377; siapa ya 0,377; wali 0,377; wali saya 0,377; saya siapa 0,351; siapa 0,318; dosen 0,296 |
| "maksimal sks yang bisa diambil berapa" (`krs_registrasi`) | bisa diambil 0,363; diambil berapa 0,363; diambil 0,338; maksimal sks 0,338; sks yang 0,338; yang bisa 0,320 |

### 5.3 Pemeriksaan hasil representasi

- **OOV.** 29,2% token validation dan 23,1% token test tidak ada di kosakata train, misalnya *parkir, legalisir, ijazah, kaprodi, dicicil, transkrip*. Angka ini wajar karena group split menahan seluruh sub-topik di luar train.
- **Vektor nol.** 2 kalimat test ("sip bye", "dadah") seluruh tokennya OOV, sehingga vektornya nol dan tidak bisa dibedakan oleh model berbasis TF-IDF kata.
- **Implikasi untuk UAS.** Temuan ini menjadi alasan memilih pembanding yang tahan OOV, yaitu TF-IDF char n-gram dan IndoBERT yang memakai subword (Bagian 6), serta menambah variasi kosakata di data latih.

### 5.4 Artefak yang disimpan

`data/processed/{train,val,test}.csv`, `artifacts/tfidf_vectorizer.joblib`, `artifacts/label_encoder.joblib`, `artifacts/X_{train,val,test}.npz`, `artifacts/y_{train,val,test}.npy`, `artifacts/split_indices.json`, `artifacts/vocabulary.csv`, dan `artifacts/run_summary.json`. Notebook menguji pemuatan ulang artefak dan mentransformasi kalimat baru ("kpn batas krs ditutup min?") untuk memastikan artefak siap dipakai di UAS.

## 6. Rencana UAS

### 6.1 Baseline

**TF-IDF word (1,2)-gram + Logistic Regression** (dan Linear SVM sebagai variasi). Model ini memakai langsung artefak UTS (`X_train.npz`, `y_train.npy`). Hyperparameter `C` dipilih dengan data validation.

### 6.2 Pembanding

**Fine-tuning IndoBERT** (`indobenchmark/indobert-base-p1`, [1]) dengan tokenizer WordPiece, `max_length = 32` token (kalimat terpanjang 14 kata), dan input yang sama dari `text_clean`. Tokenizer subword dapat menangani kata OOV seperti "legalisir" dan "dicicil". Penelitian chatbot kampus berbahasa Indonesia melaporkan IndoBERT unggul dibanding model klasik pada data kecil [5][6]. Sebagai pembanding ringan tambahan, akan diuji juga TF-IDF char n-gram (2–5) + Logistic Regression.

### 6.3 Metrik dan prosedur evaluasi

- **Macro-F1** (metrik utama, karena setiap intent sama penting), precision/recall per kelas, dan confusion matrix.
- Semua model dilatih di train, dipilih dengan validation, lalu dievaluasi **sekali** pada test yang sama (`artifacts/split_indices.json`).
- Data dan split UTS tidak diubah. Jika data ditambah di UAS, data baru masuk dengan aturan group split yang sama dan perubahannya didokumentasikan.

### 6.4 Analisis kesalahan

Analisis meliputi pasangan intent yang tertukar (dugaan: `krs_registrasi` ↔ `biaya_ukt`, `surat_layanan_akademik` ↔ `skripsi_ta` pada "surat izin penelitian"), kalimat ber-OOV tinggi, kasus negasi, dan slang yang belum ada di kamus.

### 6.5 Demo solusi

Demo berupa **chatbot web sederhana (Gradio/Streamlit)** dengan alur: pengguna mengetik pertanyaan → `preprocess()` → model memprediksi intent dan confidence → jawaban diambil dari tabel `intent → jawaban` yang disusun dari informasi resmi fakultas. Jika confidence di bawah ambang (ditentukan di validation), bot memberi jawaban *fallback* ("Maaf, silakan hubungi admin prodi"). Data juga akan diperkuat dengan pertanyaan asli mahasiswa FAST melalui Google Form, setelah dianonimkan.

## 7. Reproduksibilitas

| Item | Keterangan |
|---|---|
| Kode | `src/build_dataset.py`, `src/config.py`, `src/preprocess.py`, `src/pipeline.py`, `notebooks/UTS_NLP_pipeline.ipynb` |
| Dependensi | `requirements.txt`: Python ≥ 3.10, pandas, numpy, scikit-learn, scipy, matplotlib, joblib (diuji dengan Python 3.13, pandas 3.0.5, scikit-learn 1.9.1) |
| Seed | `SEED = 42` di `src/config.py` |
| Cara menjalankan | `pip install -r requirements.txt` → `python src/build_dataset.py` → `python src/pipeline.py`, atau jalankan notebook dari atas |
| Data mentah | `data/raw/fast_intent_raw.csv` |
| Data olahan | `data/interim/fast_intent_clean.csv`, `data/processed/{train,val,test}.csv` |
| Split | `artifacts/split_indices.json` |
| Representasi | `artifacts/tfidf_vectorizer.joblib`, `artifacts/X_*.npz`, `artifacts/y_*.npy` |

## 8. Keaslian dan Penggunaan Bantuan AI

### 8.1 Sumber yang digunakan

- **Sumber data:** korpus disusun sendiri (Bagian 2.1). Situs fakultas dipakai sebagai acuan topik.
- **Kode:** ditulis untuk proyek ini dengan library open-source scikit-learn [2], pandas, dan matplotlib.
- **Tokenizer:** regex tokenizer buatan sendiri di UTS. IndoBERT tokenizer [1] direncanakan untuk UAS.

### 8.2 Kontribusi penulis

AI dipakai sebagai alat bantu, sedangkan arah dan keputusan proyek ditentukan oleh penulis:

- **Penentuan masalah dan topik.** Memilih topik Chatbot Fakultas berdasarkan kebutuhan yang dialami sendiri sebagai mahasiswa FAST, lalu merumuskan pengguna, input, output, dan manfaatnya.
- **Rancangan label.** Menetapkan 10 intent dan pedoman anotasi, termasuk aturan untuk kalimat lintas topik (Bagian 2.3).
- **Keputusan metodologis.** Menimbang dan memilih langkah preprocessing (tidak memakai stopword removal dan stemming, tidak menormalisasi kata "min"), metode group split untuk mencegah kebocoran, dan TF-IDF sebagai representasi UTS beserta alasannya.
- **Pemeriksaan hasil.** Menafsirkan temuan EDA, tingkat OOV, dan vektor nol, lalu menjadikannya dasar rencana UAS.
- **Penyusunan laporan.** Menyunting dan menyesuaikan isi laporan dengan ketentuan proyek dan rubrik.

### 8.3 Alat AI dan perannya

| Alat | Peran |
|---|---|
| ChatGPT (OpenAI) | Diskusi dan penilaian alternatif judul/topik, serta rancangan awal struktur dataset dan perkiraan ukuran data yang memadai untuk UTS |
| Claude (Anthropic) | Penyusunan rencana alur kerja proyek, draf kalimat seed/parafrase, kerangka kode pipeline, dan draf naskah laporan |

### 8.4 Verifikasi

Keluaran AI tidak dipakai apa adanya. Verifikasi yang dilakukan:

- Membaca ulang kalimat dataset dan memeriksa kesesuaian label dengan pedoman anotasi.
- Menjalankan ulang seluruh kode dan notebook, lalu mencocokkan angka di laporan dengan `artifacts/run_summary.json`.
- Memastikan tidak ada data pribadi asli di korpus (data pribadi pada baris simulasi bersifat fiktif).
- Memeriksa referensi yang dicantumkan dan memastikan setiap rujukan sesuai dengan klaim di laporan.

Seluruh isi laporan, kode, dan data tetap menjadi tanggung jawab penulis.

## Referensi

[1] B. Wilie et al., "IndoNLU: Benchmark and Resources for Evaluating Indonesian Natural Language Understanding," *Proc. AACL-IJCNLP*, 2020. arXiv:2011.00677.

[2] F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, 2011.

[3] C. D. Manning, P. Raghavan, dan H. Schütze, *Introduction to Information Retrieval*. Cambridge University Press, 2008 (Bab 6: pembobotan tf-idf).

[4] I. Ruben, "Implementasi Neural Network untuk Pembuatan Chatbot Menggunakan Dataset Pertanyaan Mahasiswa," *KALBISIANA: Jurnal Mahasiswa Institut Teknologi dan Bisnis Kalbis*, vol. 8, no. 1, 2022.

[5] "Comparative Analysis of SVM and IndoBERT for Intent Classification in Indonesian Overtime Chatbots," *Journal of System and Computer Engineering (JSCE)*, vol. 6, no. 3. doi:10.61628/jsce.v6i3.2058.

[6] N. R. P. Syallya, A. A. Pravitasari, A. Helen, dan N. G. A. P. M. Susila, "Utilizing IndoBERT for Efficient University Department Chatbot Development," *Proc. ICAS III*, Universitas Padjadjaran, 2023.

[7] S. Larson dan K. Leach, "A Survey of Intent Classification and Slot-Filling Datasets for Task-Oriented Dialog," arXiv:2207.13211, 2022.

[8] Fakultas Sains dan Teknologi UHN I Gusti Bagus Sugriwa Denpasar, situs resmi, http://www.fast.uhnsugriwa.ac.id (diakses November 2026).
