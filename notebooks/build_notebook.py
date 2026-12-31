"""
Membuat dan MENJALANKAN notebooks/UTS_NLP_pipeline.ipynb tanpa dependensi jupyter
(sel dieksekusi berurutan, stdout & gambar disimpan sebagai output sel).
Notebook hasilnya tetap bisa dibuka/dijalankan ulang di Jupyter/Colab biasa.

Jalankan dari root repo:  python notebooks/build_notebook.py
"""
import base64
import contextlib
import io
import json
import os
import sys
import traceback
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks" / "UTS_NLP_pipeline.ipynb"

CELLS = []
def md(s): CELLS.append(("markdown", s.strip("\n")))
def code(s): CELLS.append(("code", s.strip("\n")))

md("""
# Project UTS NLP — Klasifikasi Intent Chatbot FAST UHN I Gusti Bagus Sugriwa

Tahap UTS: **masalah → data → preprocessing → split → representasi teks (TF-IDF)**.
Belum ada training/evaluasi model (itu tahap UAS).

Notebook ini memanggil fungsi di `src/` sehingga kode yang sama dipakai ulang di UAS.
Jalankan dari folder root repo atau folder `notebooks/`.
""")

code("""
import sys, json, random
from pathlib import Path
ROOT = Path.cwd() if (Path.cwd() / "src").exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT / "src"))

import numpy as np, pandas as pd, sklearn, matplotlib
import matplotlib.pyplot as plt
pd.set_option("display.width", 160); pd.set_option("display.max_colwidth", 80)

from config import SEED, RAW_CSV, TFIDF_PARAMS
from preprocess import anonymize, clean, tokenize, normalize, preprocess
import pipeline as P

P.set_seed(SEED)
print("Python", sys.version.split()[0], "| pandas", pd.__version__,
      "| scikit-learn", sklearn.__version__, "| SEED =", SEED)
""")

md("## 1. Data mentah dan pemeriksaan awal (EDA)")
code("""
raw = P.load_raw()
print(raw.shape)
print(raw.head(10).to_string())
""")
code("""
eda = P.eda_summary(raw)
print(json.dumps(eda, indent=2, ensure_ascii=False))
""")
code("""
P.plot_label_distribution(raw, "Distribusi intent (data mentah)")
plt.show()
""")
code("""
P.plot_length_distribution(raw)
plt.show()
""")
md("### Baris kosong, duplikat, dan baris yang memuat data pribadi")
code("""
txt = raw["text"].fillna("")
print("Baris kosong/NaN:")
print(raw[txt.str.strip() == ""].to_string(), "\\n")
print("Duplikat persis (text+intent):")
print(raw[raw.duplicated(subset=["text", "intent"], keep=False) & (txt.str.strip() != "")]
      .sort_values("text").to_string(), "\\n")
pii = txt.str.contains(r"@|\\d{8,}|08\\d|http", regex=True)
print("Baris berpotensi memuat data pribadi/URL (FIKTIF):")
print(raw[pii][["id", "text", "source"]].to_string())
""")

md("""
## 2. Preprocessing
Urutan: anonimisasi → pembersihan → lowercase → tokenisasi → normalisasi slang.
Stopword removal dan stemming **tidak dipakai** (lihat sel perbandingan di bawah).
""")
code("""
contoh = "pak sy Made Wirawan NIM 2301020077 mau minta srt aktif kuliah!!! 🙏"
s1 = anonymize(contoh); s2 = clean(s1); s3 = s2.lower(); s4 = tokenize(s3); s5 = normalize(s4)
for nama, val in [("asli", contoh), ("1 anonymize", s1), ("2 clean", s2),
                  ("3 lowercase", s3), ("4 tokenize", s4), ("5 normalize", s5)]:
    print(f"{nama:<12}: {val}")
""")
code("""
clean_df, clean_log = P.clean_dataset(raw)
print(json.dumps(clean_log, indent=2))
""")
md("### Minimal lima contoh sebelum/sesudah (termasuk kasus sulit)")
code("""
kasus = {
    "singkatan": "kpn mulai kuliah smt ganjil",
    "negasi": "gak bisa login siakad buat krs gimana ya",
    "negasi+lintas topik": "belum bayar ukt bisa krs ga",
    "entitas/PII": "pak sy Made Wirawan NIM 2301020077 mau minta surat aktif kuliah",
    "PII nomor HP": "kak sy udh transfer ukt tp blm masuk, bukti sy kirim ke 081234567890 ya",
    "emoji & tanda baca": "!!! sempro bulan ini kapan ??? 🙏🙏",
    "salah ketik": "kapn kulah semster ganjil di mulai",
    "ambigu 'min'": "ipk min buat beasiswa brp?",
    "email": "berkas beasiswa sy kirim ke email budi.santoso99@gmail.com blm dibalas",
    "kapital semua": "WIFI KAMPUS GA KONEK DARI TADI",
}
tabel = pd.DataFrame([{"kasus": k, "sebelum": v, "sesudah": preprocess(v)}
                      for k, v in kasus.items()])
print(tabel.to_string(index=False))
""")
md("### Mengapa stopword removal tidak dipakai")
code("""
# Contoh sebagian stopword umum bahasa Indonesia (daftar Tala / Sastrawi memuat kata-kata ini)
stop_umum = {"apa","kapan","dimana","berapa","bagaimana","siapa","tidak","belum","bisa",
             "yang","ya","di","ke","dan","ini","itu","saya","untuk","sudah","mau"}
for t in ["kapan batas akhir pengisian krs", "berapa ukt informatika",
          "tidak bisa login siakad untuk krs", "siapa ketua prodi informatika",
          "dimana perpustakaan kampus"]:
    after = " ".join(w for w in t.split() if w not in stop_umum)
    print(f"{t:<40} -> {after}")
print("\\nKata tanya & negasi hilang, padahal itu pembeda intent (jadwal vs biaya vs kontak).")
""")

md("""
## 3. Pembagian data (group split) dan pencegahan kebocoran
Setiap seed dan parafrasenya berbagi `group_id`. Per intent: 1 kelompok → test,
1 kelompok → validation, sisanya → train. Satu kelompok tidak pernah melintasi split.
""")
code("""
df = P.group_split(clean_df, seed=SEED)
counts = (df.groupby(["split", "intent"]).size().unstack(0)
            [["train", "val", "test"]])
print(counts.to_string()); print()
print("Total:", df["split"].value_counts().reindex(["train","val","test"]).to_dict())
print("Jumlah grup:", df.groupby("split")["group_id"].nunique().to_dict())
print("Cek kebocoran:", P.check_leakage(df))
""")
code("""
# Contoh: satu kelompok test beserta parafrasenya (tidak ada anggota di train/val)
g = df[df.split == "test"]["group_id"].iloc[0]
print(df[df.group_id == g][["text", "intent", "group_id", "split"]].to_string(index=False))
""")

md("""
## 4. Representasi teks: TF-IDF (fit hanya di train)
""")
code("""
train = df[df.split == "train"].reset_index(drop=True)
val   = df[df.split == "val"].reset_index(drop=True)
test  = df[df.split == "test"].reset_index(drop=True)

vec = P.build_tfidf(train["text_clean"])          # fit di train saja
X_train = vec.transform(train["text_clean"])
X_val   = vec.transform(val["text_clean"])        # transform saja
X_test  = vec.transform(test["text_clean"])       # transform saja
print("Parameter:", TFIDF_PARAMS)
print("Ukuran kosakata:", len(vec.vocabulary_))
print("X_train:", X_train.shape, "| X_val:", X_val.shape, "| X_test:", X_test.shape)
print("Kepadatan X_train: %.4f" % (X_train.nnz / np.prod(X_train.shape)))
""")
code("""
feat = vec.get_feature_names_out()
idf = pd.Series(vec.idf_, index=feat).sort_values()
print("Contoh fitur (urut abjad):", list(feat[:15]))
print("\\n10 fitur paling umum (IDF terendah):\\n", idf.head(10).round(3).to_string())
print("\\n10 contoh fitur paling khas (IDF tertinggi):\\n", idf.tail(10).round(3).to_string())
print("\\nPlaceholder anonimisasi dalam kosakata:", [f for f in feat if f.startswith("<")])
""")
code("""
# Contoh vektor TF-IDF dari 3 kalimat train (hanya bobot non-nol)
for i in [0, 1, 2]:
    row = X_train[i]
    pairs = sorted(zip(feat[row.indices], row.data), key=lambda x: -x[1])
    print(f"[{train.loc[i, 'intent']}] {train.loc[i, 'text_clean']!r}")
    print("   ", ", ".join(f"{t}={w:.3f}" for t, w in pairs[:8]), "\\n")
""")
code("""
# Token di val/test yang tidak ada di kosakata train (OOV) -> diabaikan oleh TF-IDF
vocab_uni = {t for t in vec.vocabulary_ if " " not in t}
for name, d in [("val", val), ("test", test)]:
    toks = [t for s in d["text_clean"] for t in s.split()]
    oov = [t for t in toks if t not in vocab_uni]
    print(f"{name}: OOV rate = {len(oov)/len(toks):.2%}; contoh OOV:",
          pd.Series(oov).value_counts().head(12).index.tolist())
empty_rows = (X_test.getnnz(axis=1) == 0).sum()
print("Baris test dengan vektor nol (semua token OOV):", empty_rows)
""")

md("## 5. Simpan artefak & uji muat ulang (untuk UAS)")
code("""
res = P.run(save=True, verbose=False)
assert res["X"]["train"].shape == X_train.shape
print("Artefak tersimpan di:", ROOT / "artifacts")
print(sorted(p.name for p in (ROOT / "artifacts").iterdir()))
""")
code("""
import joblib, scipy.sparse as sp
vec2 = joblib.load(ROOT / "artifacts" / "tfidf_vectorizer.joblib")
le2 = joblib.load(ROOT / "artifacts" / "label_encoder.joblib")
Xtr = sp.load_npz(ROOT / "artifacts" / "X_train.npz")
print("Label:", list(le2.classes_))
print("X_train dimuat ulang:", Xtr.shape)
q = "kpn batas krs ditutup min?"
v = vec2.transform([preprocess(q)])
print(f"Input demo {q!r} -> {preprocess(q)!r} -> vektor {v.shape}, nnz={v.nnz}")
""")

# ------------------------------------------------------------------ runner
def run_cells():
    os.chdir(ROOT)
    ns = {"__name__": "__main__"}
    plt.show = lambda *a, **k: None
    nb_cells, count = [], 0
    for kind, src in CELLS:
        if kind == "markdown":
            nb_cells.append({"cell_type": "markdown", "metadata": {},
                             "source": src.splitlines(keepends=True)})
            continue
        count += 1
        buf = io.StringIO()
        outputs = []
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(src, f"<cell {count}>", "exec"), ns)
        except Exception:
            print(buf.getvalue())
            traceback.print_exc()
            raise SystemExit(f"Gagal di sel {count}")
        if buf.getvalue():
            outputs.append({"output_type": "stream", "name": "stdout",
                            "text": buf.getvalue().splitlines(keepends=True)})
        for num in plt.get_fignums():
            fig = plt.figure(num)
            b = io.BytesIO(); fig.savefig(b, format="png", dpi=100, bbox_inches="tight")
            outputs.append({"output_type": "display_data", "metadata": {},
                            "data": {"image/png": base64.b64encode(b.getvalue()).decode(),
                                     "text/plain": ["<Figure>"]}})
        plt.close("all")
        nb_cells.append({"cell_type": "code", "execution_count": count, "metadata": {},
                         "outputs": outputs, "source": src.splitlines(keepends=True)})
    nb = {"cells": nb_cells, "metadata": {
              "kernelspec": {"display_name": "Python 3", "language": "python",
                             "name": "python3"},
              "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 5}
    OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False))
    print(f"Notebook dieksekusi ({count} sel kode) -> {OUT}")


if __name__ == "__main__":
    run_cells()
