// Membangun presentasi UAS (8 slide) -> 2313231016_SANGNGIN_ProjectUAS_NLP.pptx
// Jalankan dari reports/uas:  node build_ppt.js
const pptxgen = require("pptxgenjs");
const path = require("path");
const { applyTheme } = require("/mnt/skills/public/pptx/scripts/apply_theme.js");

const FIG = path.join(__dirname, "figures");
const OUT = path.join(__dirname, "2313231016_SANGNGIN_ProjectUAS_NLP.pptx");

const THEME = {
  name: "FAST Gold Navy",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1B1B", lt1: "FFFFFF", dk2: "16324F", lt2: "EEF2F6",
    accent1: "C9961A", accent2: "3B6EA5", accent3: "C0392B", accent4: "9AA5B1",
    accent5: "2E7D5B", accent6: "E1A33B", hlink: "3B6EA5", folHlink: "6D2E46",
  },
};
const HEX = THEME.colors;

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
  pres.author = "SANGNGIN (2313231016)";
  pres.title = "Chatbot Informasi FAST - Project UAS NLP";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  const footer = "SANGNGIN · 2313231016 · Project UAS NLP";
  pres.defineSlideMaster({
    title: "TITLE_DARK",
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.35, w: 8.8, h: 1.5,
          fontFace: THEME.headFontFace, fontSize: 36, bold: true, color: C.background1, valign: "bottom" },
          text: "Judul" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.0, w: 8.8, h: 1.6,
          fontFace: THEME.bodyFontFace, fontSize: 16, color: C.background2, valign: "top" }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: C.background1 },
    margin: [0.5, 0.5, 0.5, 0.5],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75,
          fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: C.text2, valign: "middle", margin: 0 },
          text: "Judul" } },
      { text: { text: footer, options: { x: 0.5, y: 5.22, w: 6, h: 0.28, fontSize: 9, color: C.accent4, margin: 0 } } },
    ],
    slideNumber: { x: 9.1, y: 5.22, w: 0.4, h: 0.28, fontSize: 9, color: C.accent4, align: "right" },
  });

  // ---------- helper ----------
  const bullets = (slide, items, opt, dark = false) => {
    const runs = [];
    items.forEach((t, i) => {
      runs.push({ text: t.head + " ", options: { bold: true, color: dark ? C.accent1 : C.text2 } });
      runs.push({ text: t.body, options: { breakLine: i < items.length - 1 } });
    });
    slide.addText(runs, { isTextBox: true, fontSize: 15, color: dark ? C.background1 : C.text1, valign: "top",
      margin: 0, paraSpaceAfter: 12, ...opt });
  };
  const stat = (slide, x, y, w, num, label, color, name, size = 34) => {
    slide.addShape(pres.ShapeType.roundRect, { x, y, w, h: 1.25, rectRadius: 0.12,
      fill: { color: C.background2 }, line: { type: "none" }, objectName: name + "-card" });
    slide.addText(num, { isTextBox: true, x: x + 0.15, y: y + 0.1, w: w - 0.3, h: 0.7, fontFace: THEME.headFontFace,
      fontSize: size, bold: true, color, margin: 0, objectName: name + "-num" });
    slide.addText(label, { isTextBox: true, x: x + 0.15, y: y + 0.78, w: w - 0.3, h: 0.4, fontSize: 12,
      color: C.text2, margin: 0, objectName: name + "-label" });
  };
  const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
    legendFontFace: "+mn-lt", titleFontFace: "+mn-lt" };

  // 1. Judul
  pres.addSection({ title: "Pembuka" });
  let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Pembuka" });
  s.addText("Chatbot Informasi Layanan FAST", { placeholder: "title" });
  s.addText([
    { text: "Pipeline klasifikasi intent offline dan online · kelanjutan Project UTS", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "SANGNGIN · 2313231016 · IF23B", options: { bold: true, color: C.accent1, breakLine: true } },
    { text: "Pemrosesan Bahasa Alami (MKP04) · Dosen: I Made Anom Mahartha Dinata, S.Kom., M.Kom." },
  ], { placeholder: "body" });
  s.addNotes("Perkenalan singkat. Topik tetap dari UTS: chatbot fakultas yang mengenali maksud pertanyaan mahasiswa. Di UAS pipeline-nya diselesaikan sampai aplikasi yang bisa dipakai, lengkap dengan log dan siklus perbaikan.");

  // 2. Masalah & kelanjutan UTS
  pres.addSection({ title: "Masalah" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Masalah" });
  s.addText("Masalah dan kelanjutan UTS", { placeholder: "title" });
  stat(s, 0.5, 1.15, 2.1, "10", "intent layanan akademik", C.accent2, "stat-intent");
  stat(s, 0.5, 2.45, 2.1, "370", "kalimat data UTS", C.accent2, "stat-data");
  stat(s, 0.5, 3.75, 2.1, "+40", "kalimat uji baru (UAS)", C.accent1, "stat-uji");
  bullets(s, [
    { head: "Masalah:", body: "pertanyaan rutin (KRS, UKT, surat) terus diulang ke admin; chatbot mengenali maksudnya dan memberi arahan jawaban." },
    { head: "Dilanjutkan dari UTS:", body: "data, preprocessing, group split, dan TF-IDF dipakai ulang tanpa mengubah split." },
    { head: "Diperbaiki:", body: "IndoBERT → TF-IDF karakter (data kecil, OOV 23%); validation tunggal → group 5-fold CV; data uji baru." },
  ], { x: 3.0, y: 1.45, w: 6.5, h: 3.6, fontSize: 17, paraSpaceAfter: 22 });
  s.addNotes("Sebutkan tiga perbaikan yang beralasan. IndoBERT tidak dipakai karena data hanya 370 kalimat dan ukuran model sekitar 500 MB. Validation UTS hanya 1 kelompok per intent sehingga skornya tidak stabil. Data uji baru diperlukan karena test UTS ikut dipakai saat analisis kesalahan.");

  // 3. Pipeline offline
  pres.addSection({ title: "Offline" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Offline" });
  s.addText("Pipeline offline: membangun model", { placeholder: "title" });
  s.addImage({ path: path.join(FIG, "diagram_offline.png"), x: 0.5, y: 1.15, w: 9.0, h: 2.97,
    altText: "Alur pipeline offline: data, preprocessing, group split, TF-IDF, pelatihan, pemilihan konfigurasi, evaluasi, simpan model", objectName: "diagram-offline" });
  bullets(s, [
    { head: "Adil:", body: "dua pendekatan memakai data, split, dan klasifier yang sama; test hanya dibuka sekali." },
    { head: "Disimpan:", body: "models/vX berisi model, tfidf, label_map, slang_dict, config (seed 42)." },
  ], { x: 0.5, y: 4.25, w: 9.0, h: 0.9, fontSize: 14 });
  s.addNotes("Jelaskan alur dari kiri atas sampai kanan bawah. Tekankan TF-IDF di-fit hanya di train, dan pemilihan konfigurasi memakai group cross-validation sehingga parafrase dari satu pertanyaan tidak bocor antar fold.");

  // 4. Hasil evaluasi
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Offline" });
  s.addText("Hasil evaluasi: baseline kata terpilih", { placeholder: "title" });
  s.addChart(pres.ChartType.bar, [
    { name: "A: TF-IDF kata + LogReg", labels: ["CV macro-F1", "Val UTS", "Test macro-F1"], values: [0.585, 0.511, 0.869] },
    { name: "B: TF-IDF karakter + LogReg", labels: ["CV macro-F1", "Val UTS", "Test macro-F1"], values: [0.564, 0.471, 0.817] },
  ], { x: 0.5, y: 1.15, w: 5.4, h: 3.9, barDir: "col", barGapWidthPct: 60,
    chartColors: [HEX.accent2, HEX.accent6], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000",
    dataLabelFontSize: 11, dataLabelColor: HEX.dk1, valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.0",
    valAxisLabelColor: HEX.accent4, catAxisLabelColor: HEX.dk2, catAxisLabelFontSize: 12, valAxisLabelFontSize: 10,
    valGridLine: { color: "E3E7EC", size: 0.75 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "b", legendFontSize: 11, legendColor: HEX.dk2,
    showTitle: true, title: "macro-F1 (10 kelas)", titleFontSize: 13, titleColor: HEX.dk2, ...chartText, objectName: "chart-eval" });
  bullets(s, [
    { head: "Terpilih A:", body: "CV 0,585 vs 0,564; test macro-F1 0,869 dengan 417 fitur (10× lebih kecil dari B)." },
    { head: "CV < test:", body: "tiap fold menahan sub-topik baru, jadi CV adalah perkiraan konservatif." },
    { head: "Fallback 0,60:", body: "ketujuh prediksi salah di test tertangkap dan dialihkan ke admin." },
  ], { x: 6.2, y: 1.3, w: 3.3, h: 3.7, fontSize: 14 });
  s.addNotes("Aturan pemilihan ditetapkan sebelum melihat test: CV tertinggi. Kelas terlemah surat_layanan_akademik karena kata 'legalisir' tidak pernah muncul di train. Ambang fallback dipilih dari prediksi out-of-fold, bukan dari test.");

  // 5. Pipeline online
  pres.addSection({ title: "Online" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Online" });
  s.addText("Pipeline online: melayani input baru", { placeholder: "title" });
  s.addImage({ path: path.join(FIG, "diagram_online.png"), x: 0.5, y: 1.1, w: 8.0, h: 2.88,
    altText: "Alur pipeline online: input, validasi, preprocess, TF-IDF dan LogReg, ambang confidence, tampilan hasil, log anonim, umpan balik", objectName: "diagram-online" });
  bullets(s, [
    { head: "Tanpa fit ulang:", body: "app memuat models/v2, preprocessing memakai kamus slang versi model." },
    { head: "Log anonim:", body: "hanya teks yang sudah dianonimkan, waktu respons, dan umpan balik 👍/👎." },
    { head: "Cepat:", body: "median 0,32 ms per prediksi; muat model ±0,7 detik sekali di awal." },
  ], { x: 0.5, y: 4.05, w: 9.0, h: 1.1, fontSize: 13, paraSpaceAfter: 2 });
  s.addNotes("Validasi menolak input kosong, hanya simbol atau emoji, dan input lebih dari 300 karakter sebelum sampai ke model. Teks asli pengguna tidak pernah disimpan di log.");

  // 6. Contoh keluaran
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Online" });
  s.addText("Contoh keluaran (demo)", { placeholder: "title" });
  s.addImage({ path: path.join(FIG, "app_demo_crop.png"), x: 0.5, y: 1.1, w: 3.6, h: 3.99,
    altText: "Tangkapan layar aplikasi Streamlit Chatbot Informasi FAST", objectName: "app-screenshot" });
  const hdr = { bold: true, color: C.background1, fill: { color: C.text2 }, fontSize: 12 };
  const cell = { fontSize: 12, color: C.text1 };
  s.addTable([
    [{ text: "Input baru", options: hdr }, { text: "Hasil v2", options: hdr }],
    [{ text: "kpn batas krs smt genap?", options: cell }, { text: "krs_registrasi · 0,99", options: cell }],
    [{ text: "tempat fotokopi dekat kampus dmn", options: cell }, { text: "lokasi_fasilitas · 0,99", options: cell }],
    [{ text: "Sulit: sy Komang NIM 2313231099 lupa pw siakad, gmn mau krs?", options: cell },
     { text: "<nama>, <nim> disamarkan; pw → password; krs_registrasi · 1,00", options: cell }],
    [{ text: "(kosong)", options: { ...cell, italic: true } }, { text: "Ditolak: \"Pertanyaan kosong\"", options: cell }],
    [{ text: "cukup sekian", options: cell }, { text: "Fallback 0,36 → hubungi admin", options: cell }],
  ], { x: 4.4, y: 1.15, w: 5.1, colW: [2.55, 2.55], border: { type: "solid", pt: 0.75, color: "C9D1DA" },
    fill: { color: C.background1 }, margin: 0.06, objectName: "tabel-demo" });
  s.addNotes("Saat demo jalankan: streamlit run app.py. Ketik tiga input baru di tabel, termasuk kasus sulit yang memuat nama, NIM, dan singkatan, lalu kirim input kosong. Tunjukkan tombol umpan balik dan baris barunya di logs/log_demo.csv.");

  // 7. Umpan balik & perbaikan
  pres.addSection({ title: "Perbaikan" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Perbaikan" });
  s.addText("Satu siklus umpan balik: v1 → v2", { placeholder: "title" });
  s.addChart(pres.ChartType.bar, [
    { name: "Dijawab benar", labels: ["v1", "v2"], values: [29, 31] },
    { name: "Fallback", labels: ["v1", "v2"], values: [9, 6] },
    { name: "Dijawab salah", labels: ["v1", "v2"], values: [2, 3] },
  ], { x: 0.5, y: 1.15, w: 5.4, h: 3.95, barDir: "bar", barGrouping: "stacked", barGapWidthPct: 45,
    chartColors: [HEX.accent2, HEX.accent4, HEX.accent3], showValue: true, dataLabelPosition: "ctr",
    dataLabelColor: HEX.lt1, dataLabelFontSize: 12, catAxisLabelColor: HEX.dk2, catAxisLabelFontSize: 13,
    valAxisLabelColor: HEX.accent4, valAxisLabelFontSize: 10, valAxisMaxVal: 40, catAxisOrientation: "maxMin",
    valGridLine: { color: "E3E7EC", size: 0.75 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "b", legendFontSize: 11, legendColor: HEX.dk2,
    showTitle: true, title: "Data uji baru (40 kalimat, independen)", titleFontSize: 13, titleColor: HEX.dk2, ...chartText,
    objectName: "chart-sebelum-sesudah" });
  stat(s, 6.2, 1.15, 3.3, "0,877 → 0,902", "macro-F1 pada data uji baru", C.accent5, "stat-f1", 26);
  bullets(s, [
    { head: "Log v1:", body: "5 kegagalan ditandai 👎 (parkiran, legalisir, pw siakad, fotokopi, parkir mobil)." },
    { head: "Perbaikan offline:", body: "+6 entri kamus slang, +15 kalimat masuk train; konfigurasi v1 dikunci." },
    { head: "Jujur:", body: "kesalahan yang yakin naik 2 → 3; test UTS 0,983 terlalu optimistis karena sub-topiknya ikut tercakup." },
  ], { x: 6.2, y: 2.6, w: 3.3, h: 2.5, fontSize: 12.5, paraSpaceAfter: 8 });
  s.addNotes("Alurnya: log, perbaikan offline, latih v2, muat di aplikasi, tag v2.0. Perbandingan utama memakai data uji baru karena test UTS sudah tidak sepenuhnya independen setelah analisis kesalahan.");

  // 8. Kesimpulan
  pres.addSection({ title: "Penutup" });
  s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Penutup" });
  s.addText("Kesimpulan", { placeholder: "title" });
  bullets(s, [
    { head: "Capaian:", body: "pipeline offline–online lengkap dan dapat diulang; v2 macro-F1 0,902 pada data uji baru." },
    { head: "Keterbatasan:", body: "data semi-sintetis, fallback 15%, kalimat dengan dua intent belum tertangani." },
    { head: "Berikutnya:", body: "pertanyaan asli lewat Google Form, dua kandidat jawaban, lalu uji IndoBERT." },
  ], { x: 0.6, y: 3.0, w: 8.8, h: 2.2, fontSize: 16, paraSpaceAfter: 12 }, true);
  s.addNotes("Tutup dengan tautan repositori (README berisi cara menjalankan dan tag v1.0 serta v2.0). Siap menjawab pertanyaan.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("OK", OUT);
})();
