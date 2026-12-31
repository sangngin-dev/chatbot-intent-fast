"""
Bukti evaluasi untuk laporan UAS:
  - perbandingan v1 vs v2 pada test UTS dan data uji baru (independen)
  - analisis kasus kesalahan (sebelum/sesudah perbaikan)
  - waktu respons (log + benchmark)
Output: reports/uas/*.csv dan reports/uas/figures/*.png

  python scripts/evaluate_versions.py
"""
import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from online import IntentService  # noqa: E402

OUT = ROOT / "reports" / "uas"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
BLUE, ORANGE, GREY = "#3b6ea5", "#e1a33b", "#9aa5b1"


def run_set(svc, texts):
    rs = [svc.predict(t, log=False) for t in texts]
    return pd.DataFrame({"pred": [r.intent for r in rs], "conf": [r.confidence for r in rs],
                         "status": [r.status for r in rs]})


def summarize(name, y, df):
    ok = df["pred"].to_numpy() == y.to_numpy()
    ans = df["status"].to_numpy() == "ok"
    return {"set": name, "n": len(y),
            "macro_f1": round(f1_score(y, df["pred"], average="macro"), 3),
            "accuracy": round(ok.mean(), 3),
            "dijawab_benar": int((ok & ans).sum()),
            "dijawab_salah": int((~ok & ans).sum()),
            "fallback": int((~ans).sum())}


def main():
    test = pd.read_csv(ROOT / "data/processed/test.csv")
    uji = pd.read_csv(ROOT / "data/uji_baru/uji_baru.csv")
    svcs = {v: IntentService(v) for v in ("v1", "v2")}

    rows, preds = [], {}
    for v, s in svcs.items():
        for name, d in (("test_uts", test), ("uji_baru", uji)):
            p = run_set(s, d["text"]); preds[(v, name)] = p
            rows.append({"versi": v, **summarize(name, d["intent"], p)})
        lg = pd.read_csv(ROOT / f"logs/log_demo_{v}.csv")
        valid = lg[lg.status != "invalid"]
        rows.append({"versi": v, "set": "sesi_demo_log", "n": len(valid), "macro_f1": None,
                     "accuracy": round((valid.feedback == "benar").mean(), 3),
                     "dijawab_benar": int((valid.feedback == "benar").sum()),
                     "dijawab_salah": int(((valid.feedback == "salah") & (valid.status == "ok")).sum()),
                     "fallback": int((valid.status == "fallback").sum())})
    comp = pd.DataFrame(rows)
    comp.to_csv(OUT / "perbandingan_v1_v2.csv", index=False)
    print(comp.to_string(index=False))

    # prediksi uji baru per versi
    ub = uji.copy()
    for v in svcs:
        ub[f"pred_{v}"] = preds[(v, "uji_baru")]["pred"]
        ub[f"conf_{v}"] = preds[(v, "uji_baru")]["conf"].round(3)
        ub[f"status_{v}"] = preds[(v, "uji_baru")]["status"]
    ub.to_csv(OUT / "prediksi_uji_baru_v1_v2.csv", index=False)

    # ---------- analisis kasus kesalahan ----------
    cases = [
        ("Apakah ada tempat parkir untuk mahasiswa?", "lokasi_fasilitas", "test UTS",
         "Sub-topik tidak ada di train: kata 'parkir' OOV, model menebak dari sisa kata umum."),
        ("biaya legalisir ijazah ada gak", "surat_layanan_akademik", "test UTS",
         "Bias kata kunci: 'biaya' kuat ke biaya_ukt; 'legalisir' OOV."),
        ("mau legalisir ijazah buat daftar kerja", "surat_layanan_akademik", "test UTS",
         "'legalisir' OOV; kata 'kerja' mendorong ke kkn_pkl (magang/kerja)."),
        ("cukup sekian", "sapaan_lainnya", "test UTS",
         "Kalimat penutup tanpa kata kunci domain; 2 kata saja, keduanya jarang di train."),
        ("tempat fotokopi dekat kampus", "lokasi_fasilitas", "log demo v1",
         "Salah dengan confidence 0,69 sehingga lolos fallback; fasilitas umum belum terwakili data."),
        ("sy Komang Ayu NIM 2313231099 lupa pw siakad", "krs_registrasi", "log demo v1",
         "Singkatan 'pw' belum ada di kamus; placeholder <nama>/<nim> condong ke surat_layanan_akademik."),
        ("dosen pa belum acc krs saya gmn", "krs_registrasi", "uji baru",
         "Dua intent dalam satu kalimat: 'dosen pa' (kontak) vs 'krs' (registrasi)."),
    ]
    ca = []
    for text, truth, src, why in cases:
        row = {"input": text, "label": truth, "sumber": src, "penyebab": why}
        for v, s in svcs.items():
            r = s.predict(text, log=False)
            row[f"{v}_pred"] = r.intent
            row[f"{v}_conf"] = r.confidence
            row[f"{v}_status"] = r.status
            row[f"{v}_hasil"] = ("benar" if (r.intent == truth and r.status == "ok")
                                 else "fallback" if r.status == "fallback" else "salah")
        ca.append(row)
    ca = pd.DataFrame(ca)
    ca.to_csv(OUT / "analisis_kesalahan.csv", index=False)
    print(ca[["input", "label", "v1_pred", "v1_conf", "v1_hasil", "v2_pred", "v2_conf", "v2_hasil"]].to_string())

    # ---------- waktu respons ----------
    s = svcs["v1"]
    import subprocess
    code = ("import time,sys; sys.path.insert(0,'src'); t=time.perf_counter();"
            "from online import IntentService; s=IntentService('v2'); t1=time.perf_counter();"
            "s.predict('kpn batas krs', log=False); t2=time.perf_counter();"
            "print((t1-t)*1000, (t2-t1)*1000)")
    cold = [list(map(float, subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True,
                                           text=True).stdout.split())) for _ in range(3)]
    load_ms = float(np.median([c[0] for c in cold])); first_ms = float(np.median([c[1] for c in cold]))
    bench = []
    texts = list(uji["text"]) * 5
    for t in texts:
        bench.append(s.predict(t, log=False).response_ms)
    logs = pd.concat([pd.read_csv(ROOT / f"logs/log_demo_{v}.csv") for v in svcs])
    lv = logs[logs.status != "invalid"]["response_ms"]
    rt = {"proses_baru_import_dan_muat_model_ms": round(load_ms, 0),
          "prediksi_pertama_ms": round(first_ms, 1),
          "benchmark_n": len(bench), "benchmark_median_ms": round(float(np.median(bench)), 2),
          "benchmark_p95_ms": round(float(np.percentile(bench, 95)), 2),
          "benchmark_max_ms": round(float(np.max(bench)), 2),
          "log_n": int(len(lv)), "log_median_ms": round(float(lv.median()), 2),
          "log_max_ms": round(float(lv.max()), 2)}
    (OUT / "waktu_respons.json").write_text(json.dumps(rt, indent=2))
    print(rt)

    # ---------- grafik ----------
    sel = pd.read_csv(ROOT / "models/v1/hasil_pemilihan_konfigurasi.csv")
    sel["nama"] = sel["analyzer"].str.replace("char_wb", "char") + " " + sel["ngram_range"] + " C=" + sel["C"].astype(str)
    sel = sel.sort_values("cv_macro_f1_mean")
    fig, ax = plt.subplots(figsize=(6.5, 4))
    col = [BLUE if a.startswith("A") else ORANGE for a in sel["approach"]]
    ax.barh(sel["nama"], sel["cv_macro_f1_mean"], xerr=sel["cv_macro_f1_std"], color=col,
            error_kw=dict(ecolor=GREY, lw=1))
    ax.set_xlim(0.4, 0.7); ax.set_xlabel("macro-F1 (5-fold group CV, train+val)")
    ax.set_title("Pemilihan konfigurasi v1  (biru = kata, oranye = karakter)", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(FIG / "pemilihan_konfigurasi.png", dpi=150); plt.close(fig)

    c = comp[comp.set == "uji_baru"].set_index("versi")
    fig, ax = plt.subplots(figsize=(6.2, 2.8))
    cats = ["dijawab_benar", "fallback", "dijawab_salah"]
    names = ["dijawab benar", "fallback", "dijawab salah"]
    colors = [BLUE, GREY, "#c0392b"]
    for i, v in enumerate(["v2", "v1"]):
        left = 0
        for k, n, cl in zip(cats, names, colors):
            ax.barh(v, c.loc[v, k], left=left, color=cl, label=n if i == 0 else None)
            if c.loc[v, k]:
                ax.text(left + c.loc[v, k] / 2, i, str(c.loc[v, k]), ha="center", va="center",
                        color="white", fontsize=9)
            left += c.loc[v, k]
    ax.set_xlabel("jumlah kalimat (data uji baru, n=40)")
    ax.set_title(f"Sebelum-sesudah perbaikan: macro-F1 {c.loc['v1','macro_f1']:.3f} → {c.loc['v2','macro_f1']:.3f}",
                 fontsize=10)
    ax.legend(ncol=3, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.35), frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(FIG / "sebelum_sesudah.png", dpi=150); plt.close(fig)


if __name__ == "__main__":
    main()
