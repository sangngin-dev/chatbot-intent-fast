"""Gambar diagram alur pipeline offline & online (reports/uas/figures/diagram_*.png)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

FIG = Path(__file__).resolve().parents[1] / "reports" / "uas" / "figures"
BLUE, ORANGE, GREY, RED, GREEN = "#dce8f5", "#fbe9c9", "#eceff1", "#f6d5d1", "#d9efdf"
EDGE = "#3b5a7a"


def box(ax, x, y, w, h, title, body="", fc=BLUE):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=EDGE, lw=1.2))
    ax.text(x, y + (0.13 if body else 0), title, ha="center", va="center", fontsize=9.5, weight="bold")
    if body:
        ax.text(x, y - 0.17, body, ha="center", va="center", fontsize=7.8, linespacing=1.25)


def arrow(ax, x1, y1, x2, y2, label="", dashed=False, color=EDGE):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.3,
                                linestyle="--" if dashed else "-", shrinkA=0, shrinkB=0))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.1, label, ha="center", fontsize=7.5, color="#333",
                bbox=dict(fc="white", ec="none", pad=0.5))


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    return fig, ax


def offline():
    fig, ax = canvas(10, 3.3)
    W, H = 2.0, 0.95
    xs = [1.25, 3.75, 6.25, 8.75]
    top = [("1. Data", "370 kalimat · 10 intent\n+ 15 kalimat umpan balik (v2)"),
           ("2. Preprocessing", "anonimisasi · bersihkan\nlowercase · kamus slang"),
           ("3. Group split", "train 250 · val 60 · test 60\nkelompok tidak melintas"),
           ("4. TF-IDF", "fit di train saja\nkata (A) / karakter (B)")]
    bot = [("8. Simpan models/vX", "model · tfidf · label_map\nconfig · slang_dict", GREEN),
           ("7. Evaluasi", "test UTS + uji baru (40)\nmacro-F1 · confusion matrix", BLUE),
           ("6. Pilih konfigurasi", "group 5-fold CV\npada train+val", BLUE),
           ("5. Pelatihan", "A: kata + LogReg\nB: karakter + LogReg", ORANGE)]
    for x, (t, b) in zip(xs, top):
        box(ax, x, 2.5, W, H, t, b)
    for i in range(3):
        arrow(ax, xs[i] + W / 2, 2.5, xs[i + 1] - W / 2, 2.5)
    for x, (t, b, c) in zip(xs, bot):
        box(ax, x, 0.8, W, H, t, b, c)
    arrow(ax, xs[3], 2.5 - H / 2, xs[3], 0.8 + H / 2)
    for i in (3, 2, 1):
        arrow(ax, xs[i] - W / 2, 0.8, xs[i - 1] + W / 2, 0.8)
    fig.tight_layout(pad=0.2); fig.savefig(FIG / "diagram_offline.png", dpi=200); plt.close(fig)


def online():
    fig, ax = canvas(10, 3.6)
    W, H = 1.75, 0.85
    y1, y0 = 2.75, 0.8
    box(ax, 1.05, y1, W, H, "Input pengguna", "teks pertanyaan")
    box(ax, 3.3, y1, W, H, "Validasi", "kosong / simbol\n/ >300 karakter", GREY)
    box(ax, 5.55, y1, W, H, "preprocess()", "kamus slang\nversi model")
    box(ax, 7.8, y1, W, H, "TF-IDF + LogReg", "transform (tanpa fit)\npredict_proba")
    box(ax, 3.3, 1.7, W * 0.9, 0.55, "Pesan peringatan", fc=RED)
    arrow(ax, 1.05 + W / 2, y1, 3.3 - W / 2, y1)
    arrow(ax, 3.3 + W / 2, y1, 5.55 - W / 2, y1, "valid")
    arrow(ax, 5.55 + W / 2, y1, 7.8 - W / 2, y1)
    arrow(ax, 3.3, y1 - H / 2, 3.3, 1.7 + 0.28, "tidak valid")
    box(ax, 8.95, y0, W * 0.95, H, "Confidence ≥ ambang?", "ya → jawaban intent\ntidak → fallback", ORANGE)
    arrow(ax, 7.8 + 0.5, y1 - H / 2, 8.95, y0 + H / 2)
    box(ax, 6.55, y0, W, H, "Tampilkan hasil", "jawaban · intent\nconfidence · ms", GREEN)
    box(ax, 4.2, y0, W, H, "Log anonim", "logs/log_demo.csv\nwaktu respons")
    box(ax, 1.75, y0, W * 1.1, H, "Umpan balik", "benar / salah\n+ label seharusnya", GREY)
    arrow(ax, 8.95 - W * 0.95 / 2, y0, 6.55 + W / 2, y0)
    arrow(ax, 6.55 - W / 2, y0, 4.2 + W / 2, y0)
    arrow(ax, 4.2 - W / 2, y0, 1.75 + W * 0.55, y0)
    box(ax, 1.05, 1.78, 1.7, 0.62, "Siklus perbaikan", "offline: latih v2\n→ models/v2 dimuat app", RED)
    arrow(ax, 1.6, y0 + H / 2, 1.3, 1.78 - 0.31, dashed=True, color="#c0392b")
    fig.tight_layout(pad=0.2); fig.savefig(FIG / "diagram_online.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    offline(); online()
