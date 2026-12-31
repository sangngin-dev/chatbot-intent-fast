"""
PIPELINE ONLINE (UAS): memuat model hasil offline dan melayani input baru.

  input -> validasi -> preprocess (kamus slang versi model) -> TF-IDF.transform
        -> LogReg.predict_proba -> intent + confidence -> jawaban / fallback
        -> log anonim (waktu respons) -> umpan balik pengguna

Tidak ada fit ulang di sini: vectorizer dan model hanya dimuat dari models/<versi>/.
Dipakai oleh app.py (Streamlit) dan scripts/simulate_demo.py.

Contoh CLI:
  python src/online.py "kpn batas krs smt ini?"
  python src/online.py --version v2 "parkiran motor dimana"
"""
from __future__ import annotations

import csv
import json
import sys
import time
import uuid
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from pathlib import Path

import joblib

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import ROOT
from preprocess import preprocess

MODELS_DIR = ROOT / "models"
ANSWERS = ROOT / "resources" / "jawaban_intent.json"
LOG_DIR = ROOT / "logs"
LOG_FIELDS = ["request_id", "timestamp_utc", "session_id", "model_version", "status",
              "input_anon", "n_chars", "pred_intent", "confidence", "top2_intent",
              "top2_confidence", "fallback", "response_ms", "feedback", "corrected_intent"]
MAX_CHARS = 300
MIN_TOKENS = 1


def active_version() -> str:
    f = MODELS_DIR / "ACTIVE_VERSION"
    return f.read_text().strip() if f.exists() else "v1"


@dataclass
class Result:
    request_id: str
    status: str                 # ok | fallback | invalid
    message: str
    input_anon: str = ""
    intent: str | None = None
    confidence: float | None = None
    top: list = field(default_factory=list)
    answer: str = ""
    response_ms: float = 0.0
    model_version: str = ""


class IntentService:
    def __init__(self, version: str | None = None, log_path: Path | None = None):
        self.version = version or active_version()
        d = MODELS_DIR / self.version
        if not (d / "model.joblib").exists():
            raise FileNotFoundError(f"Model {d/'model.joblib'} tidak ditemukan. "
                                    "Jalankan `python src/train.py --version v1` atau unduh "
                                    "folder models/ dari repositori.")
        self.model = joblib.load(d / "model.joblib")          # TF-IDF + LogReg (sudah fit)
        self.config = json.loads((d / "config.json").read_text())
        self.label_map = json.loads((d / "label_map.json").read_text())
        self.slang_path = d / "slang_dict.csv"
        self.threshold = float(self.config["fallback_threshold"])
        self.answers = json.loads(ANSWERS.read_text())
        self.vocab = self.model.named_steps["tfidf"].vocabulary_
        self.log_path = log_path or (LOG_DIR / "log_demo.csv")

    # ---------- validasi ----------
    def validate(self, text) -> tuple[bool, str, str]:
        if text is None or not str(text).strip():
            return False, "Pertanyaan kosong. Silakan ketik pertanyaan Anda.", ""
        text = str(text)
        if len(text) > MAX_CHARS:
            return False, f"Pertanyaan terlalu panjang (>{MAX_CHARS} karakter). Ringkas pertanyaan Anda.", ""
        clean = preprocess(text, self.slang_path)
        if len(clean.split()) < MIN_TOKENS or not any(c.isalpha() for c in clean.replace("<", "").replace(">", "")):
            return False, "Pertanyaan tidak berisi kata yang bisa dibaca (hanya simbol/angka/emoji).", clean
        return True, "", clean

    # ---------- inferensi ----------
    def predict(self, text, session_id: str = "-", log: bool = True) -> Result:
        t0 = time.perf_counter()
        rid = uuid.uuid4().hex[:10]
        ok, msg, clean = self.validate(text)
        if not ok:
            res = Result(rid, "invalid", msg, input_anon=clean, model_version=self.version)
        else:
            X = self.model.named_steps["tfidf"].transform([clean])   # transform saja
            proba = self.model.named_steps["clf"].predict_proba(X)[0]
            classes = self.model.named_steps["clf"].classes_
            order = proba.argsort()[::-1]
            top = [(classes[i], round(float(proba[i]), 3)) for i in order[:3]]
            intent, conf = top[0]
            if X.nnz == 0:
                status, msg = "fallback", "Tidak ada kata yang dikenali model."
            elif conf < self.threshold:
                status, msg = "fallback", f"Confidence {conf:.2f} di bawah ambang {self.threshold:.2f}."
            else:
                status, msg = "ok", ""
            answer = self.answers["_fallback"] if status == "fallback" else self.answers[intent]
            res = Result(rid, status, msg, input_anon=clean, intent=intent, confidence=conf,
                         top=top, answer=answer, model_version=self.version)
        res.response_ms = round((time.perf_counter() - t0) * 1000, 2)
        if log:
            self._log(res, session_id, n_chars=len(str(text or "")))
        return res

    # ---------- log anonim & umpan balik ----------
    def _log(self, r: Result, session_id: str, n_chars: int):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        new = not self.log_path.exists()
        with open(self.log_path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
            if new:
                w.writeheader()
            w.writerow({
                "request_id": r.request_id,
                "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "session_id": session_id, "model_version": r.model_version,
                "status": r.status,
                "input_anon": r.input_anon,      # sudah dianonimkan; teks asli TIDAK disimpan
                "n_chars": n_chars,
                "pred_intent": r.intent or "", "confidence": r.confidence if r.confidence is not None else "",
                "top2_intent": r.top[1][0] if len(r.top) > 1 else "",
                "top2_confidence": r.top[1][1] if len(r.top) > 1 else "",
                "fallback": r.status == "fallback", "response_ms": r.response_ms,
                "feedback": "", "corrected_intent": ""})

    def feedback(self, request_id: str, correct: bool, corrected_intent: str = ""):
        """Tulis umpan balik ke baris log dengan request_id yang sama."""
        with open(self.log_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            if row["request_id"] == request_id:
                row["feedback"] = "benar" if correct else "salah"
                row["corrected_intent"] = "" if correct else corrected_intent
        with open(self.log_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
            w.writeheader(); w.writerows(rows)

    def labels(self) -> list[str]:
        return [self.label_map[k] for k in sorted(self.label_map, key=int)]


if __name__ == "__main__":
    args = sys.argv[1:]
    ver = None
    if args[:1] == ["--version"]:
        ver, args = args[1], args[2:]
    svc = IntentService(ver)
    for t in args or ["kpn batas krs smt ini?", "", "🙏🙏🙏", "ukt bisa dicicil gak"]:
        r = svc.predict(t, session_id="cli", log=False)
        print(json.dumps({k: v for k, v in asdict(r).items() if k != "answer"},
                         ensure_ascii=False))
        print("  jawaban:", r.answer[:90], "...\n")
