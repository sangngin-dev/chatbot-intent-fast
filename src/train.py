"""
PIPELINE OFFLINE (UAS): pelatihan, pemilihan konfigurasi, evaluasi, penyimpanan model.

Dua pendekatan dibandingkan secara adil (data, split, preprocessing, dan klasifier sama):
  A. Baseline  : TF-IDF kata (word n-gram)      + Logistic Regression
  B. Pembanding: TF-IDF karakter (char_wb n-gram) + Logistic Regression
     -> dipilih karena UTS menemukan OOV test 23% dan banyak salah ketik/slang;
        n-gram karakter bisa mencocokkan potongan kata ("parkir" ~ "parkiran").

Logistic Regression dipakai di kedua pendekatan karena menghasilkan probabilitas
(dibutuhkan untuk confidence dan fallback di aplikasi online).

Pemilihan konfigurasi:
  - Validation UTS hanya 1 kelompok/intent (60 kalimat) -> skornya tidak stabil.
  - Karena itu konfigurasi dipilih dengan StratifiedGroupKFold (5 fold) pada
    train+val (= data pengembangan). Satu kelompok parafrase tidak pernah
    terpecah antar fold. Skor validation UTS tetap dilaporkan sebagai pembanding.
  - Test UTS TIDAK dipakai untuk memilih apa pun; hanya dipakai sekali di akhir.

Jalankan:
  python src/train.py --version v1
  python src/train.py --version v2 --slang resources/slang_dict_v2.csv \
         --extra data/feedback/feedback_additions.csv --notes "..."
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score)
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import SEED, ROOT, PROCESSED_DIR, SLANG_CSV
from preprocess import preprocess

MODELS_DIR = ROOT / "models"
TOKEN_PATTERN = r"(?u)<\w+>|\b\w+\b"

APPROACHES = {
    "A_word_tfidf_lr": {
        "label": "Baseline: TF-IDF kata + LogReg",
        "vectorizer": [dict(analyzer="word", ngram_range=ng, sublinear_tf=True,
                            lowercase=False, token_pattern=TOKEN_PATTERN)
                       for ng in [(1, 1), (1, 2)]],
    },
    "B_char_tfidf_lr": {
        "label": "Pembanding: TF-IDF karakter + LogReg",
        "vectorizer": [dict(analyzer="char_wb", ngram_range=ng, sublinear_tf=True,
                            lowercase=False)
                       for ng in [(2, 4), (2, 5), (3, 5)]],
    },
}
C_GRID = [1, 10, 100]


def make_pipe(vec_params: dict, C: float) -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(**vec_params)),
        ("clf", LogisticRegression(C=C, max_iter=5000, random_state=SEED)),
    ])


def load_splits(slang_path: Path, extra: Path | None):
    """Muat split UTS, lalu hitung ulang text_clean dengan kamus slang versi ini."""
    d = {s: pd.read_csv(PROCESSED_DIR / f"{s}.csv") for s in ("train", "val", "test")}
    if extra is not None:
        add = pd.read_csv(extra)
        add["split"] = "train"
        # data umpan balik masuk TRAIN saja; group_id baru -> tidak menyentuh test
        assert not set(add["group_id"]) & set(d["test"]["group_id"])
        d["train"] = pd.concat([d["train"], add], ignore_index=True)
    for s in d:
        d[s]["text_clean"] = d[s]["text"].map(lambda t: preprocess(t, slang_path))
    return d["train"], d["val"], d["test"]


def choose_threshold(dev: pd.DataFrame, params: dict, C: float, cv) -> dict:
    """Ambang confidence untuk fallback, dipilih dari prediksi out-of-fold (bukan test).
    Kriteria: maksimalkan (benar diterima - salah diterima)."""
    proba = cross_val_predict(make_pipe(params, C), dev["text_clean"], dev["intent"],
                              groups=dev["group_id"], cv=cv, method="predict_proba")
    classes = np.array(sorted(dev["intent"].unique()))
    pred = classes[proba.argmax(1)]
    conf = proba.max(1)
    ok = pred == dev["intent"].to_numpy()
    best = None
    for t in np.round(np.arange(0.05, 0.96, 0.01), 2):
        acc = conf >= t
        score = int((ok & acc).sum() - (~ok & acc).sum())
        if best is None or score > best["score"]:
            best = {"threshold": float(t), "score": score,
                    "coverage": round(float(acc.mean()), 3),
                    "acc_accepted": round(float(ok[acc].mean()), 3) if acc.any() else 0.0}
    return best


def plot_cm(y_true, y_pred, labels, title, path):
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    ax.imshow(cm, cmap="Blues")
    short = [l.replace("_", "\n", 1) for l in labels]
    ax.set_xticks(range(len(labels)), short, rotation=90, fontsize=7)
    ax.set_yticks(range(len(labels)), short, fontsize=7)
    for i in range(len(labels)):
        for j in range(len(labels)):
            if cm[i, j]:
                ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=8,
                        color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xlabel("Prediksi"); ax.set_ylabel("Label sebenarnya"); ax.set_title(title, fontsize=10)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v1")
    ap.add_argument("--slang", default=str(SLANG_CSV))
    ap.add_argument("--extra", default=None, help="CSV data tambahan dari umpan balik")
    ap.add_argument("--notes", default="Model awal UAS dari data UTS.")
    ap.add_argument("--keep-config", default=None,
                    help="Versi model yang konfigurasinya dipertahankan (siklus perbaikan data)")
    args = ap.parse_args()

    slang_path = Path(args.slang).resolve()
    extra = Path(args.extra).resolve() if args.extra else None
    out = MODELS_DIR / args.version
    out.mkdir(parents=True, exist_ok=True)

    train, val, test = load_splits(slang_path, extra)
    dev = pd.concat([train, val], ignore_index=True)
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    folds = list(cv.split(dev["text_clean"], dev["intent"], dev["group_id"]))
    for tr_i, va_i in folds:   # cek kebocoran antar fold
        assert not set(dev.group_id.iloc[tr_i]) & set(dev.group_id.iloc[va_i])

    # ---------- 1. Pemilihan konfigurasi (CV pada data pengembangan) ----------
    rows = []
    for appr, spec in APPROACHES.items():
        for vp in spec["vectorizer"]:
            for C in C_GRID:
                cv_scores = []
                for tr_i, va_i in folds:
                    p = make_pipe(vp, C).fit(dev["text_clean"].iloc[tr_i], dev["intent"].iloc[tr_i])
                    cv_scores.append(f1_score(dev["intent"].iloc[va_i],
                                              p.predict(dev["text_clean"].iloc[va_i]),
                                              average="macro"))
                p = make_pipe(vp, C).fit(train["text_clean"], train["intent"])
                val_f1 = f1_score(val["intent"], p.predict(val["text_clean"]), average="macro")
                rows.append({"approach": appr, "analyzer": vp["analyzer"],
                             "ngram_range": str(vp["ngram_range"]), "C": C,
                             "cv_macro_f1_mean": round(float(np.mean(cv_scores)), 4),
                             "cv_macro_f1_std": round(float(np.std(cv_scores)), 4),
                             "val_uts_macro_f1": round(float(val_f1), 4),
                             "_vp": vp})
    res = pd.DataFrame(rows)
    res.drop(columns="_vp").sort_values(["approach", "cv_macro_f1_mean"],
                                        ascending=[True, False]).to_csv(
        out / "hasil_pemilihan_konfigurasi.csv", index=False)

    best = res.loc[res.groupby("approach")["cv_macro_f1_mean"].idxmax()].set_index("approach")

    # ---------- 2. Evaluasi akhir di test (sekali, untuk kedua pendekatan terbaik) ----------
    labels = sorted(dev["intent"].unique())
    eval_rows, fitted = [], {}
    for appr, r in best.iterrows():
        p = make_pipe(r["_vp"], r["C"]).fit(dev["text_clean"], dev["intent"])
        t0 = time.perf_counter(); pred = p.predict(test["text_clean"])
        ms = (time.perf_counter() - t0) * 1000 / len(test)
        fitted[appr] = (p, pred)
        eval_rows.append({"approach": appr, "label": APPROACHES[appr]["label"],
                          "config": f"{r['analyzer']} {r['ngram_range']}, C={r['C']}",
                          "cv_macro_f1": r["cv_macro_f1_mean"],
                          "cv_std": r["cv_macro_f1_std"],
                          "val_uts_macro_f1": r["val_uts_macro_f1"],
                          "test_macro_f1": round(f1_score(test["intent"], pred, average="macro"), 4),
                          "test_accuracy": round(accuracy_score(test["intent"], pred), 4),
                          "n_features": len(p.named_steps["tfidf"].vocabulary_),
                          "infer_ms_per_text": round(ms, 3)})
        plot_cm(test["intent"], pred, labels,
                f"{APPROACHES[appr]['label']} ({args.version}) - test",
                out / f"confusion_matrix_{appr}.png")
    ev = pd.DataFrame(eval_rows)
    ev.to_csv(out / "hasil_evaluasi.csv", index=False)

    # model terpilih = CV tertinggi (aturan ditetapkan sebelum melihat test)
    chosen = best["cv_macro_f1_mean"].idxmax()
    r = best.loc[chosen]
    model, pred = fitted[chosen]
    if args.keep_config:
        # siklus perbaikan: hanya data/kamus yang berubah, konfigurasi model dikunci
        old = json.loads((MODELS_DIR / args.keep_config / "config.json").read_text())
        chosen = old["chosen_approach"]
        vp = {k: (tuple(v) if isinstance(v, list) else v)
              for k, v in old["vectorizer_params"].items()}
        C = old["classifier"]["C"]
        r = pd.Series({"_vp": vp, "C": C})
        model = make_pipe(vp, C).fit(dev["text_clean"], dev["intent"])
        pred = model.predict(test["text_clean"])
        print(f"[keep-config] konfigurasi dikunci dari {args.keep_config}: {chosen} {vp['ngram_range']} C={C}")
    thr = choose_threshold(dev, r["_vp"], r["C"], cv)

    proba = model.predict_proba(test["text_clean"])
    pred_df = test[["id", "text", "text_clean", "intent", "group_id"]].copy()
    pred_df["pred"] = pred
    pred_df["confidence"] = proba.max(1).round(3)
    pred_df["benar"] = pred_df["pred"] == pred_df["intent"]
    pred_df["fallback"] = pred_df["confidence"] < thr["threshold"]
    pred_df.to_csv(out / "prediksi_test.csv", index=False)
    pred_df[~pred_df["benar"]].to_csv(out / "kesalahan_test.csv", index=False)
    rep = classification_report(test["intent"], pred, labels=labels, output_dict=True,
                                zero_division=0)
    pd.DataFrame(rep).T.round(3).to_csv(out / "classification_report_test.csv")
    shutil.copy(out / f"confusion_matrix_{chosen}.png", out / "confusion_matrix.png")

    # ---------- 3. Simpan artefak untuk tahap online ----------
    joblib.dump(model, out / "model.joblib")                 # pipeline TF-IDF + LogReg
    joblib.dump(model.named_steps["tfidf"], out / "tfidf.joblib")
    shutil.copy(slang_path, out / "slang_dict.csv")          # aturan preprocessing versi ini
    classes = list(model.named_steps["clf"].classes_)
    (out / "label_map.json").write_text(json.dumps(
        {str(i): c for i, c in enumerate(classes)}, indent=2, ensure_ascii=False))
    cfg = {
        "model_version": args.version,
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "notes": args.notes,
        "seed": SEED,
        "task": "klasifikasi intent pertanyaan mahasiswa FAST (10 kelas)",
        "chosen_approach": chosen,
        "chosen_label": APPROACHES[chosen]["label"],
        "vectorizer_params": {k: (list(v) if isinstance(v, tuple) else v)
                              for k, v in r["_vp"].items()},
        "classifier": {"type": "LogisticRegression", "C": float(r["C"]), "max_iter": 5000},
        "selection": ("StratifiedGroupKFold 5-fold pada train+val; metrik macro-F1"
                      + (f"; konfigurasi dikunci dari {args.keep_config}" if args.keep_config else "")),
        "fallback_threshold": thr["threshold"],
        "fallback_threshold_detail": thr,
        "preprocessing": {"function": "src/preprocess.py::preprocess",
                          "steps": ["anonymize", "clean", "lowercase", "tokenize",
                                    "normalize_slang"],
                          "slang_dict": "slang_dict.csv",
                          "slang_dict_sha256_16": sha256(out / "slang_dict.csv"),
                          "slang_entries": int(len(pd.read_csv(out / "slang_dict.csv")))},
        "data": {"train_rows": int(len(train)), "val_rows": int(len(val)),
                 "test_rows": int(len(test)), "final_fit_rows": int(len(dev)),
                 "extra_data": str(extra.relative_to(ROOT)) if extra else None},
        "test_macro_f1": round(float(f1_score(test["intent"], pred, average="macro")), 4),
        "versions": {"python": sys.version.split()[0], "scikit-learn": sklearn.__version__,
                     "pandas": pd.__version__, "numpy": np.__version__},
    }
    (out / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False))

    print(ev.to_string(index=False))
    print(f"\nTerpilih: {chosen} | ambang fallback={thr['threshold']} | "
          f"salah di test: {(~pred_df['benar']).sum()}/{len(pred_df)}")
    print(f"Artefak -> {out}")


if __name__ == "__main__":
    main()
