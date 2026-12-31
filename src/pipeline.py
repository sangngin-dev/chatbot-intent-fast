"""
Pipeline UTS end-to-end:
  data mentah -> EDA -> pembersihan & dedup -> preprocessing -> group split
  -> TF-IDF (fit di train saja) -> simpan artefak.

Jalankan:  python src/pipeline.py
Hasil:
  data/interim/fast_intent_clean.csv
  data/processed/{train,val,test}.csv
  artifacts/split_indices.json, tfidf_vectorizer.joblib, label_encoder.joblib,
            X_{train,val,test}.npz, y_{train,val,test}.npy, vocabulary.csv,
            run_summary.json
  reports/figures/*.png
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.sparse as sp
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import LabelEncoder

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import (SEED, RAW_CSV, INTERIM_CSV, PROCESSED_DIR, ARTIFACT_DIR, FIG_DIR,
                    N_TEST_GROUPS_PER_INTENT, N_VAL_GROUPS_PER_INTENT, TFIDF_PARAMS)
from preprocess import preprocess


def set_seed(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)


# ---------------- EDA ----------------
def load_raw(path: Path = RAW_CSV) -> pd.DataFrame:
    return pd.read_csv(path, dtype={"text": "string"}, keep_default_na=True)


def eda_summary(df: pd.DataFrame) -> dict:
    text = df["text"].fillna("")
    is_empty = text.str.strip() == ""
    dup_exact = df.duplicated(subset=["text", "intent"], keep="first") & ~is_empty
    n_words = text.str.split().str.len()
    return {
        "n_rows": int(len(df)),
        "n_intent": int(df["intent"].nunique()),
        "n_groups": int(df["group_id"].nunique()),
        "n_missing_or_empty": int(is_empty.sum()),
        "n_exact_duplicates": int(dup_exact.sum()),
        "label_counts": df["intent"].value_counts().to_dict(),
        "source_counts": df["source"].value_counts().to_dict(),
        "words_mean": round(float(n_words[~is_empty].mean()), 2),
        "words_median": float(n_words[~is_empty].median()),
        "words_min": int(n_words[~is_empty].min()),
        "words_max": int(n_words[~is_empty].max()),
        "chars_mean": round(float(text[~is_empty].str.len().mean()), 2),
    }


def plot_label_distribution(df: pd.DataFrame, title: str, path: Path | None = None):
    counts = df["intent"].value_counts().sort_values()
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(counts.index, counts.values, color="#3b6ea5")
    for i, v in enumerate(counts.values):
        ax.text(v + 0.3, i, str(v), va="center", fontsize=8)
    ax.set_xlabel("Jumlah kalimat")
    ax.set_title(title)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


def plot_length_distribution(df: pd.DataFrame, path: Path | None = None):
    text = df["text"].fillna("")
    n_words = text[text.str.strip() != ""].str.split().str.len()
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.hist(n_words, bins=range(1, int(n_words.max()) + 2), color="#3b6ea5",
            edgecolor="white")
    ax.axvline(n_words.median(), color="#c0392b", ls="--",
               label=f"median = {n_words.median():.0f} kata")
    ax.set_xlabel("Panjang teks (jumlah kata)")
    ax.set_ylabel("Frekuensi")
    ax.set_title("Distribusi panjang pertanyaan (data mentah)")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


# ---------------- Pembersihan & preprocessing ----------------
def clean_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    log = {"awal": int(len(df))}
    df = df.copy()
    df["text"] = df["text"].fillna("")
    df = df[df["text"].str.strip() != ""]
    log["setelah_hapus_kosong"] = int(len(df))

    df = df.drop_duplicates(subset=["text", "intent"], keep="first")
    log["setelah_hapus_duplikat_persis"] = int(len(df))

    df["text_clean"] = df["text"].map(preprocess)
    # duplikat setelah normalisasi (mis. beda kapital/emoji saja)
    dup_norm = df.duplicated(subset=["text_clean", "intent"], keep="first")
    log["duplikat_setelah_normalisasi"] = int(dup_norm.sum())
    df = df[~dup_norm]
    # teks identik dengan label berbeda (konflik label) -> dicatat
    conflict = df.groupby("text_clean")["intent"].nunique()
    log["konflik_label"] = int((conflict > 1).sum())
    df = df[df["text_clean"].str.len() > 0]
    log["akhir"] = int(len(df))
    df["n_tokens"] = df["text_clean"].str.split().str.len()
    return df.reset_index(drop=True), log


# ---------------- Split berbasis kelompok ----------------
def group_split(df: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Stratified group split: per intent, kelompok diacak lalu
    1 kelompok -> test, 1 -> val, sisanya -> train.
    Kelompok simulasi_chat (1 kalimat) selalu ke train agar test berisi
    kelompok seed+parafrase yang lengkap dan sebanding antar intent."""
    rng = random.Random(seed)
    assign: dict[str, str] = {}
    for intent, sub in df.groupby("intent", sort=True):
        main = sorted(sub.loc[sub["source"] != "simulasi_chat", "group_id"].unique())
        extra = sorted(sub.loc[sub["source"] == "simulasi_chat", "group_id"].unique())
        rng.shuffle(main)
        nt, nv = N_TEST_GROUPS_PER_INTENT, N_VAL_GROUPS_PER_INTENT
        for g in main[:nt]:
            assign[g] = "test"
        for g in main[nt:nt + nv]:
            assign[g] = "val"
        for g in main[nt + nv:] + extra:
            assign[g] = "train"
    out = df.copy()
    out["split"] = out["group_id"].map(assign)
    # validasi: tidak ada group yang muncul di >1 split
    assert out.groupby("group_id")["split"].nunique().max() == 1
    return out


def check_leakage(df: pd.DataFrame) -> dict:
    s = {k: set(v) for k, v in df.groupby("split")["group_id"]}
    t = {k: set(v) for k, v in df.groupby("split")["text_clean"]}
    return {
        "group_overlap_train_val": len(s["train"] & s["val"]),
        "group_overlap_train_test": len(s["train"] & s["test"]),
        "group_overlap_val_test": len(s["val"] & s["test"]),
        "text_overlap_train_test": len(t["train"] & t["test"]),
        "text_overlap_train_val": len(t["train"] & t["val"]),
    }


# ---------------- Representasi ----------------
def build_tfidf(train_text: pd.Series) -> TfidfVectorizer:
    vec = TfidfVectorizer(**TFIDF_PARAMS)
    vec.fit(train_text)            # FIT HANYA DI TRAIN
    return vec


def run(save: bool = True, verbose: bool = True) -> dict:
    set_seed()
    for d in (INTERIM_CSV.parent, PROCESSED_DIR, ARTIFACT_DIR, FIG_DIR):
        d.mkdir(parents=True, exist_ok=True)

    raw = load_raw()
    eda = eda_summary(raw)
    plot_label_distribution(raw, "Distribusi intent (data mentah)",
                            FIG_DIR / "label_distribution_raw.png")
    plot_length_distribution(raw, FIG_DIR / "length_distribution_raw.png")
    plt.close("all")

    clean, clean_log = clean_dataset(raw)
    df = group_split(clean)
    leak = check_leakage(df)

    train, val, test = (df[df.split == s].reset_index(drop=True)
                        for s in ("train", "val", "test"))

    le = LabelEncoder().fit(df["intent"])
    vec = build_tfidf(train["text_clean"])
    X = {n: vec.transform(d["text_clean"]) for n, d in
         (("train", train), ("val", val), ("test", test))}
    y = {n: le.transform(d["intent"]) for n, d in
         (("train", train), ("val", val), ("test", test))}

    # OOV pada val/test: token yang tidak ada di kosakata train
    vocab_uni = {t for t in vec.vocabulary_ if " " not in t}
    def oov_rate(d):
        toks = [t for s in d["text_clean"] for t in s.split()]
        return round(sum(t not in vocab_uni for t in toks) / max(len(toks), 1), 4)

    split_counts = (df.groupby(["split", "intent"]).size()
                    .unstack(0).reindex(columns=["train", "val", "test"]).fillna(0)
                    .astype(int))

    summary = {
        "seed": SEED,
        "sklearn_version": sklearn.__version__,
        "pandas_version": pd.__version__,
        "eda_raw": eda,
        "cleaning": clean_log,
        "split_sizes": {k: int(len(v)) for k, v in
                        (("train", train), ("val", val), ("test", test))},
        "split_groups": {k: int(v["group_id"].nunique()) for k, v in
                         (("train", train), ("val", val), ("test", test))},
        "leakage_check": leak,
        "tfidf_params": {k: (list(v) if isinstance(v, tuple) else v)
                         for k, v in TFIDF_PARAMS.items()},
        "vocab_size": int(len(vec.vocabulary_)),
        "vocab_unigram": int(len(vocab_uni)),
        "matrix_shape": {k: list(v.shape) for k, v in X.items()},
        "matrix_density_train": round(X["train"].nnz /
                                      (X["train"].shape[0] * X["train"].shape[1]), 5),
        "oov_rate": {"val": oov_rate(val), "test": oov_rate(test)},
        "labels": list(le.classes_),
    }

    if save:
        clean.to_csv(INTERIM_CSV, index=False)
        cols = ["id", "text", "text_clean", "intent", "group_id", "source", "split"]
        for name, d in (("train", train), ("val", val), ("test", test)):
            d[cols].to_csv(PROCESSED_DIR / f"{name}.csv", index=False)
            sp.save_npz(ARTIFACT_DIR / f"X_{name}.npz", X[name])
            np.save(ARTIFACT_DIR / f"y_{name}.npy", y[name])
        split_split = {
            "seed": SEED,
            "method": "stratified group split per intent (1 grup test, 1 grup val)",
            "ids": {n: d["id"].tolist() for n, d in
                    (("train", train), ("val", val), ("test", test))},
            "groups": {n: sorted(d["group_id"].unique().tolist()) for n, d in
                       (("train", train), ("val", val), ("test", test))},
        }
        (ARTIFACT_DIR / "split_indices.json").write_text(
            json.dumps(split_split, indent=2, ensure_ascii=False))
        joblib.dump(vec, ARTIFACT_DIR / "tfidf_vectorizer.joblib")
        joblib.dump(le, ARTIFACT_DIR / "label_encoder.joblib")
        idf = pd.DataFrame({"term": vec.get_feature_names_out(), "idf": vec.idf_})
        idf.sort_values("idf").to_csv(ARTIFACT_DIR / "vocabulary.csv", index=False)
        split_counts.to_csv(ARTIFACT_DIR / "split_label_counts.csv")
        (ARTIFACT_DIR / "run_summary.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False))

        plot_split = split_counts.plot.barh(stacked=True, figsize=(7, 4.2),
                                            color=["#3b6ea5", "#e1a33b", "#c0392b"])
        plot_split.set_xlabel("Jumlah kalimat")
        plot_split.set_title("Distribusi intent per split (setelah pembersihan)")
        plot_split.spines[["top", "right"]].set_visible(False)
        plot_split.legend(title="split", loc="upper left", bbox_to_anchor=(1.01, 1),
                          frameon=False)
        plt.tight_layout()
        plt.savefig(FIG_DIR / "split_distribution.png", dpi=150)
        plt.close("all")

    if verbose:
        print(json.dumps({k: summary[k] for k in
                          ("cleaning", "split_sizes", "split_groups", "leakage_check",
                           "vocab_size", "matrix_shape", "oov_rate")}, indent=2))
    return {"summary": summary, "df": df, "train": train, "val": val, "test": test,
            "X": X, "y": y, "vectorizer": vec, "label_encoder": le,
            "split_counts": split_counts}


if __name__ == "__main__":
    run()
