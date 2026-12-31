<div class="cover">

<p class="c-top">PROJECT UAS INDIVIDU<br/>PEMROSESAN BAHASA ALAMI (MKP04)</p>

<h1 class="c-title">Chatbot Informasi Layanan FAST:<br/>Pipeline Klasifikasi Intent Offline dan Online</h1>

<p class="c-sub">Kelanjutan Project UTS: Klasifikasi Intent Pertanyaan Mahasiswa<br/>Fakultas Sains dan Teknologi UHN I Gusti Bagus Sugriwa Denpasar</p>

<table class="c-id">
<tr><td>Nama</td><td>SANGNGIN</td></tr>
<tr><td>NIM</td><td>2313231016</td></tr>
<tr><td>Kelas</td><td>IF23B</td></tr>
<tr><td>Dosen</td><td>I Made Anom Mahartha Dinata, S.Kom., M.Kom.</td></tr>
<tr><td>Repositori</td><td><a class="url" href="https://github.com/sangngin-dev/chatbot-intent-fast">github.com/sangngin-dev/chatbot-intent-fast</a></td></tr>
<tr><td>Versi demo</td><td>tag <code>v2.0</code> (model <code>models/v2</code>)</td></tr>
</table>

<p class="c-bot">PROGRAM STUDI INFORMATIKA<br/>FAKULTAS SAINS DAN TEKNOLOGI<br/>UNIVERSITAS HINDU NEGERI I GUSTI BAGUS SUGRIWA DENPASAR<br/>2026</p>

</div>

## 1. Masalah dan Kelanjutan UTS

**Pengguna dan tujuan (tetap dari UTS).** Mahasiswa FAST sering menanyakan hal rutin yang sama (KRS, UKT, surat, jadwal) ke admin dan grup angkatan. Sistem menerima satu pertanyaan bebas, termasuk yang memakai singkatan atau slang, lalu mengenali **1 dari 10 intent** dan menampilkan arahan jawaban. Jika model tidak yakin, sistem memberi jawaban *fallback* ("hubungi admin") agar tidak memberi informasi yang salah.

| Bagian UTS | Tindak lanjut di UAS | Alasan |
|-----------|------------|--------------------|
| Data, preprocessing, group split, TF-IDF | Dipakai ulang tanpa perubahan split | Menjaga test tetap tidak tersentuh |
| Rencana pembanding IndoBERT | **Diganti** TF-IDF karakter + LogReg | Data hanya 370 kalimat; model IndoBERT ±500 MB sulit diunggah dan dijalankan; OOV test UTS 23% lebih tepat ditangani n-gram karakter |
| Pemilihan konfigurasi dengan validation | **Diperbaiki**: group 5-fold CV pada train+val | Validation UTS hanya 1 kelompok per intent; skornya sekitar 0,47–0,51 padahal CV 0,56–0,59 (tidak stabil) |
| Vektor nol (semua kata OOV) | Ditangani sebagai fallback "tidak ada kata dikenali" | Temuan UTS ("sip bye", "dadah") |
| Aturan preprocessing | Kamus slang disimpan per versi model | Preprocessing online harus identik dengan offline |
| — (baru) | Data uji baru 40 kalimat | Test UTS ikut dipakai dalam analisis kesalahan, sehingga perbandingan v1–v2 butuh data independen |

## 2. Pipeline Offline

![Alur pipeline offline](figures/diagram_offline.png){width=100%}

**Data dan split.** Data berisi 370 kalimat bersih (10 intent, seimbang). Split UTS dipakai apa adanya: train 250, validation 60, test 60, dengan pengecekan kebocoran kelompok = 0. Preprocessing terdiri dari anonimisasi (NIM, HP, email, nama → placeholder), pembersihan, lowercase, tokenisasi, dan normalisasi slang (59 entri). Stopword removal dan stemming tetap tidak dipakai karena kata tanya dan negasi adalah penanda intent.

**Dua pendekatan.** Kedua pendekatan memakai data, split, dan klasifier yang sama. Logistic Regression dipilih karena memberi probabilitas yang dibutuhkan untuk fallback.

- **A (baseline):** TF-IDF kata, n-gram (1,1)/(1,2) × C ∈ {1, 10, 100}
- **B (pembanding):** TF-IDF karakter `char_wb`, n-gram (2,4)/(2,5)/(3,5) × C ∈ {1, 10, 100}

Konfigurasi dipilih dengan *StratifiedGroupKFold* 5-fold pada train+val. Satu kelompok parafrase tidak pernah terpecah antar fold. Aturan "CV tertinggi" ditetapkan sebelum test dibuka. Test hanya dijalankan sekali untuk konfigurasi terbaik tiap pendekatan.

| Pendekatan (terbaik) | CV macro-F1 | Val UTS | **Test macro-F1** | Akurasi test | Fitur | ms/teks |
|---|---|---|---|---|---|---|
| **A: kata (1,1), C=100** ✔ terpilih | **0,585** ± 0,056 | 0,511 | **0,869** | 0,883 | 417 | 0,02 |
| B: karakter (2,5), C=100 | 0,564 ± 0,055 | 0,471 | 0,817 | 0,833 | 4.333 | 0,05 |

<div class="two">

![Pemilihan konfigurasi (CV)](figures/pemilihan_konfigurasi.png){width=49%} ![Confusion matrix v1 pada test](figures/confusion_matrix_v1.png){width=44%}

</div>

**Hasil.** Baseline kata unggul di CV dan test, dan modelnya 10× lebih kecil. Skor CV (≈0,58) lebih rendah dari test (0,87) karena setiap fold menahan **sub-topik yang belum pernah dilihat**, sehingga CV adalah perkiraan yang lebih konservatif. Kelas terlemah adalah `surat_layanan_akademik` (recall 0,33) karena kelompok "legalisir" di test seluruhnya OOV.

**Ambang fallback** dipilih dari prediksi *out-of-fold* (bukan dari test) dengan memaksimalkan "jawaban benar − jawaban salah". Hasilnya **0,60** untuk v1 dan 0,57 untuk v2. Di test, **ketujuh prediksi salah v1 semuanya tertangkap fallback**, sedangkan 7 prediksi benar ikut masuk fallback.

**Berkas yang disimpan** (`models/v1/`, `models/v2/`, ±280 KB, diunggah biasa ke GitHub): `model.joblib` (pipeline TF-IDF + LogReg), `tfidf.joblib`, `label_map.json`, `slang_dict.csv`, `config.json` (seed 42, parameter, ambang, versi pustaka, catatan perubahan), `hasil_evaluasi.csv`, `classification_report_test.csv`, `confusion_matrix.png`, dan `kesalahan_test.csv`.

## 3. Pipeline Online

![Alur pipeline online](figures/diagram_online.png){width=92%}

<img class="float" src="figures/app_demo_crop.png" alt="Tampilan aplikasi"/>

- **Pemuatan:** `IntentService` memuat `models/<versi>/` (default dari `models/ACTIVE_VERSION`). Tidak ada `fit` pada input pengguna; vectorizer hanya `transform`.
- **Validasi:** input kosong atau spasi, input yang hanya berisi simbol/emoji/angka, dan input lebih dari 300 karakter ditolak dengan pesan yang jelas dan tidak diteruskan ke model.
- **Inferensi dan tampilan:** aplikasi Streamlit (`streamlit run app.py`) menampilkan teks setelah preprocessing, jawaban, intent, confidence, tiga kandidat teratas, dan waktu respons.
- **Log dan umpan balik:** setiap permintaan dicatat di `logs/*.csv` berisi teks yang **sudah dianonimkan** (teks asli tidak disimpan), ID sesi acak, versi model, status, confidence, dan waktu respons. Tombol 👍/👎 beserta pilihan "label seharusnya" menulis umpan balik ke baris log yang sama.
- **Contoh (gambar kanan):** input "sy Komang NIM 2313231099 lupa pw siakad, gmn mau krs?" dianonimkan dan dinormalisasi, lalu diprediksi `krs_registrasi` (1,00) dalam 1,1 ms. Input kosong langsung ditolak tanpa diproses model.

<div class="clear"></div>

## 4. Pengujian dan Perbaikan

**Waktu respons** (diukur dengan `time.perf_counter` di proses baru): import pustaka dan muat model butuh ±718 ms, sekali saat aplikasi mulai. Prediksi pertama (*warm-up*) ±7,9 ms. Setelah itu, 200 prediksi beruntun memiliki median 0,32 ms (p95 0,34 ms, maks 0,87 ms), dan 42 permintaan valid di log memiliki median 0,44 ms (maks 11,4 ms).

**Lima kasus kesalahan atau kekurangan (dan dua tambahan)**, beserta hasilnya setelah perbaikan v2:

| # | Input (sumber) → label benar | v1 | Penyebab | v2 |
|--|------------------------|-----------|-------------------------|---------|
| 1 | Apakah ada tempat parkir untuk mahasiswa? (test) → lokasi | beasiswa 0,26, fallback | Sub-topik "parkir" tidak ada di train (OOV) | ✔ 0,74 |
| 2 | biaya legalisir ijazah ada gak (test) → surat | biaya_ukt 0,35, fallback | Bias kata kunci "biaya" ke UKT; "legalisir" OOV | ✔ 0,82 |
| 3 | mau legalisir ijazah buat daftar kerja (test) → surat | kkn_pkl 0,32, fallback | "kerja" mendorong ke magang/PKL | ✔ 0,91 |
| 4 | cukup sekian (test) → sapaan | skripsi_ta 0,38, fallback | Kalimat penutup 2 kata tanpa kata kunci | fallback (belum teratasi) |
| 5 | tempat fotokopi dekat kampus (log v1) → lokasi | **sapaan 0,69, lolos fallback** | Fasilitas umum belum terwakili; kesalahan yang yakin | ✔ 0,98 |
| 6 | sy Komang Ayu NIM … lupa pw siakad (log v1) → krs | surat 0,36, fallback | "pw" belum di kamus; placeholder `<nama>`/`<nim>` condong ke surat | ✔ 0,95 |
| 7 | dosen pa belum acc krs saya gmn (uji baru) → krs | kontak 0,71, salah | Dua intent dalam satu kalimat ("dosen pa" dan "krs") | salah (belum teratasi) |

**Satu siklus umpan balik.**

1. Sesi uji online v1 dijalankan dengan 26 input: 21 valid dan 5 tidak valid (kosong, spasi, emoji, simbol, terlalu panjang), dan kelima input tidak valid tertolak dengan benar. Dari 21 input valid, 16 dijawab benar, 4 masuk fallback, dan 1 salah tetapi lolos fallback. Kelima kegagalan ditandai 👎 di `logs/log_demo_v1.csv`.
2. Perbaikan offline: **+6 entri kamus slang** (`parkiran`→`parkir`, `pw`/`pass`→`password`, `legalisasi`→`legalisir`, `fotocopy`/`fc`→`fotokopi`) dan **+15 kalimat** (5 kalimat log yang sudah dianonimkan dan dikoreksi labelnya, ditambah 2 variasi tulisan penulis per kasus), masing-masing dengan `group_id` baru dan hanya masuk train.
3. Model dilatih ulang menjadi **v2** dengan **konfigurasi v1 dikunci** (`--keep-config v1`), sehingga yang berubah hanya data dan kamus. Selisih CV antara kedua pendekatan di v2 hanya 0,001, jauh di bawah simpangannya (±0,1), jadi berganti pendekatan tidak beralasan. Aplikasi lalu memuat `models/v2` dan ditandai dengan tag `v2.0`.

![Sebelum dan sesudah perbaikan pada data uji baru](figures/sebelum_sesudah.png){width=58%}

| Data evaluasi | v1 | v2 | Catatan |
|----------|--------------|--------------|----------------|
| **Data uji baru (40, independen)** | macro-F1 **0,877**; dijawab benar 29, salah 2, fallback 9 | macro-F1 **0,902**; benar 31, salah 3, fallback 6 | Perbandingan utama yang adil |
| Sesi uji log (21 valid) | 16 benar | 21 benar | Kalimat gagal kini ada di train, jadi skor ini bukan bukti generalisasi |
| Test UTS (60) | 0,869 | 0,983* | *Terlalu optimistis: data umpan balik membahas sub-topik parkir/legalisir yang juga ada di test |

## 5. Kesimpulan dan Sumber

**Capaian.** Pipeline lengkap berjalan dan dapat dijalankan ulang (seed 42), dari data, preprocessing, group split, dua pendekatan, pemilihan dengan group CV, evaluasi, dan penyimpanan model, sampai aplikasi dengan validasi, inferensi kurang dari 1 ms, log anonim, umpan balik, dan satu siklus perbaikan v1 → v2 (macro-F1 data uji baru 0,877 → 0,902).

**Keterbatasan.**

- Data masih semi-sintetis, dan data uji baru juga ditulis penulis sehingga bisa bias terhadap gaya bahasa penulis.
- Fallback masih 15% di data uji baru.
- Kesalahan yang yakin naik dari 2 menjadi 3, dan kalimat dengan dua intent belum tertangani.
- Jawaban masih berupa templat arahan umum, belum berisi tanggal atau nominal resmi.
- Aplikasi dijalankan lokal.

**Rencana lanjutan.** Pertanyaan asli mahasiswa akan dikumpulkan lewat Google Form sebagai data uji independen. Kalimat dua intent bisa ditangani dengan menampilkan dua kandidat teratas. IndoBERT dapat diuji setelah data bertambah.

**Sumber.** Data disusun sendiri (acuan topik dari situs fakultas, tanpa data pribadi asli). Kode ditulis sendiri dengan scikit-learn (BSD-3), pandas, matplotlib, dan Streamlit; lisensi kode MIT. Model dilatih sendiri tanpa model pretrained. Repositori: <a class="url" href="https://github.com/sangngin-dev/chatbot-intent-fast">github.com/sangngin-dev/chatbot-intent-fast</a> (tag `v1.0` dan `v2.0`).

**Bantuan AI dan verifikasinya.** ChatGPT dipakai untuk diskusi judul dan rancangan data. Claude dipakai untuk perencanaan, draf kode, dan draf laporan. Keputusan metodologis ditentukan penulis, yaitu mengganti IndoBERT dengan TF-IDF karakter, memilih konfigurasi dengan group CV, mengunci konfigurasi saat siklus perbaikan, dan menyiapkan data uji baru. Verifikasi dilakukan dengan menjalankan ulang seluruh skrip dari folder baru, mencocokkan setiap angka laporan dengan `models/*/hasil_evaluasi.csv`, `reports/uas/perbandingan_v1_v2.csv`, dan `waktu_respons.json`, memeriksa log tidak memuat data pribadi, serta mencoba aplikasi secara langsung.

## Referensi

[1] F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," *JMLR*, vol. 12, pp. 2825–2830, 2011.

[2] C. D. Manning, P. Raghavan, dan H. Schütze, *Introduction to Information Retrieval*. Cambridge University Press, 2008.

[3] Streamlit, "Streamlit documentation," https://docs.streamlit.io (diakses Desember 2026).

[4] Fakultas Sains dan Teknologi UHN I Gusti Bagus Sugriwa Denpasar, http://www.fast.uhnsugriwa.ac.id (diakses Desember 2026).
