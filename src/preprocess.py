"""
Preprocessing teks pertanyaan mahasiswa untuk klasifikasi intent.

Urutan langkah (fungsi `preprocess`):
 1. anonymize      : email, URL, nomor HP, NIM, mention, nama sebelum "NIM" -> placeholder
 2. clean          : buang emoji/simbol, rapikan tanda baca berulang & spasi
 3. lowercase      : case folding (placeholder ikut menjadi <nim>, <phone>, ...)
 4. tokenize       : regex tokenizer yang mempertahankan placeholder
 5. normalize      : kamus slang/singkatan -> kata baku (resources/slang_dict.csv)

Langkah yang SENGAJA TIDAK dipakai (alasan ada di laporan):
 - stopword removal : membuang kata tanya ("kapan", "dimana", "berapa") dan negasi
                      ("tidak", "belum") yang justru penanda intent.
 - stemming         : kalimat pendek; stemmer bahasa Indonesia bisa salah potong
                      istilah domain (mis. "perkuliahan", "pembimbing") dan menyamakan
                      kata yang maknanya beda. Dipertimbangkan ulang di UAS.

Fungsi yang sama dipakai di UAS (training & demo chatbot) agar input pengguna
diproses identik dengan data latih.
"""
from __future__ import annotations

import csv
import re
from functools import lru_cache
from pathlib import Path

try:
    from .config import SLANG_CSV
except ImportError:  # dijalankan sebagai skrip / dari notebook dengan sys.path
    from config import SLANG_CSV

# ---------- 1. Anonimisasi ----------
RE_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
RE_URL = re.compile(r"https?://\S+|www\.\S+")
RE_PHONE = re.compile(r"(?:\+62|62|0)8[\d\-\s]{7,14}\d")
RE_NIM = re.compile(r"\b\d{8,12}\b")
RE_MENTION = re.compile(r"@\w+")
# Heuristik nama: 1-3 kata berhuruf kapital tepat sebelum kata "NIM"
RE_NAME_BEFORE_NIM = re.compile(r"\b(?:[A-Z][a-z]+\s){1,3}(?=(?:NIM|nim)\b)")


def anonymize(text: str) -> str:
    text = RE_EMAIL.sub(" <EMAIL> ", text)
    text = RE_URL.sub(" <URL> ", text)
    text = RE_PHONE.sub(" <PHONE> ", text)
    text = RE_NAME_BEFORE_NIM.sub(" <NAMA> ", text)
    text = RE_NIM.sub(" <NIM> ", text)
    text = RE_MENTION.sub(" <MENTION> ", text)
    return text


# ---------- 2. Pembersihan ----------
RE_NON_TEXT = re.compile(r"[^0-9A-Za-z<>\s,.?!'-]")   # emoji & simbol lain
RE_REPEAT_PUNCT = re.compile(r"([?!.,])\1+")
RE_SPACES = re.compile(r"\s+")


def clean(text: str) -> str:
    text = RE_NON_TEXT.sub(" ", text)
    text = RE_REPEAT_PUNCT.sub(r"\1", text)
    return RE_SPACES.sub(" ", text).strip()


# ---------- 4. Tokenisasi ----------
RE_TOKEN = re.compile(r"<[a-z]+>|[a-z0-9]+(?:-[a-z0-9]+)*")


def tokenize(text: str) -> list[str]:
    return RE_TOKEN.findall(text)


# ---------- 5. Normalisasi slang ----------
@lru_cache(maxsize=8)
def load_slang(path: str | Path = SLANG_CSV) -> dict[str, str]:
    """Muat kamus slang. Setiap versi model menyimpan salinan kamusnya sendiri
    (models/vX/slang_dict.csv) agar preprocessing online identik dengan offline."""
    with open(path, encoding="utf-8") as f:
        return {r["slang"].strip(): r["baku"].strip() for r in csv.DictReader(f)}


def normalize(tokens: list[str], slang: dict[str, str] | None = None) -> list[str]:
    slang = slang if slang is not None else load_slang()
    out: list[str] = []
    for tok in tokens:
        out.extend(slang.get(tok, tok).split())
    return out


# ---------- Pipeline ----------
def preprocess_tokens(text, slang_path: str | Path | None = None) -> list[str]:
    if text is None or (isinstance(text, float)) or not str(text).strip():
        return []
    text = anonymize(str(text))
    text = clean(text)
    text = text.lower()
    slang = load_slang(str(slang_path)) if slang_path else load_slang()
    return normalize(tokenize(text), slang)


def preprocess(text, slang_path: str | Path | None = None) -> str:
    """Kembalikan string token yang dipisah spasi (input untuk TF-IDF).
    slang_path: kamus slang milik versi model tertentu; default resources/slang_dict.csv."""
    return " ".join(preprocess_tokens(text, slang_path))


if __name__ == "__main__":
    demo = [
        "kpn mulai kuliah smt ganjil",
        "pak sy Made Wirawan NIM 2301020077 mau minta surat aktif kuliah",
        "kak sy udh transfer ukt tp blm masuk, bukti sy kirim ke 081234567890 ya",
        "!!! sempro bulan ini kapan ??? 🙏🙏",
        "belum bayar ukt bisa krs ga",
    ]
    for d in demo:
        print(f"{d!r}\n -> {preprocess(d)!r}\n")
