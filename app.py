"""
Aplikasi demo (pipeline online): Chatbot Informasi Layanan FAST UHN I Gusti Bagus Sugriwa.

Jalankan:  streamlit run app.py
Memuat model dari models/<versi>/ (default: isi models/ACTIVE_VERSION). Tidak ada pelatihan.
"""
import sys
import uuid
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from online import IntentService, MODELS_DIR, active_version  # noqa: E402

st.set_page_config(page_title="Chatbot FAST", page_icon="💬", layout="centered")

versions = sorted(p.name for p in MODELS_DIR.iterdir() if (p / "model.joblib").exists())
with st.sidebar:
    st.header("Pengaturan")
    default = active_version()
    version = st.selectbox("Versi model", versions,
                           index=versions.index(default) if default in versions else 0)
    st.caption("Ganti versi untuk membandingkan v1 dan v2 setelah siklus perbaikan.")


@st.cache_resource
def load_service(v: str) -> IntentService:
    return IntentService(v)


svc = load_service(version)
if "session_id" not in st.session_state:
    st.session_state.session_id = uuid.uuid4().hex[:8]   # acak, bukan identitas pengguna
if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    cfg = svc.config
    st.markdown(f"**Model:** {cfg['chosen_label']}  \n"
                f"**Versi:** `{cfg['model_version']}` · dibuat {cfg['created_utc'][:10]}  \n"
                f"**Ambang fallback:** {svc.threshold:.2f}")
    st.caption(cfg.get("notes", ""))
    if svc.log_path.exists():
        log = pd.read_csv(svc.log_path)
        st.markdown(f"**Log:** {len(log)} permintaan · median respons "
                    f"{log['response_ms'].median():.1f} ms")

st.title("💬 Chatbot Informasi FAST")
st.caption("Tanyakan seputar jadwal akademik, KRS, UKT, beasiswa, skripsi, KKN/PKL, "
           "surat akademik, kontak prodi, atau lokasi fasilitas.")

with st.form("tanya", clear_on_submit=True):
    text = st.text_input("Pertanyaan", placeholder="mis. kpn batas krs smt ini?")
    sent = st.form_submit_button("Kirim")

if sent:
    r = svc.predict(text, session_id=st.session_state.session_id)
    st.session_state.history.insert(0, r)

labels = svc.labels()
for i, r in enumerate(st.session_state.history[:8]):
    with st.container(border=True):
        if r.status == "invalid":
            st.warning(f"⚠️ {r.message}")
            st.caption(f"{r.response_ms:.1f} ms · tidak diproses model")
            continue
        st.markdown(f"**Teks setelah preprocessing:** `{r.input_anon}`")
        if r.status == "fallback":
            st.info(r.answer)
            st.caption(f"Fallback: {r.message}")
        else:
            st.success(r.answer)
        cols = st.columns(3)
        cols[0].metric("Intent", r.intent.replace("_", " "))
        cols[1].metric("Confidence", f"{r.confidence:.2f}")
        cols[2].metric("Waktu respons", f"{r.response_ms:.1f} ms")
        st.caption("Kandidat: " + " · ".join(f"{k} ({p:.2f})" for k, p in r.top))

        fb_key = f"fb_{r.request_id}"
        if st.session_state.get(fb_key):
            st.caption(f"✅ Umpan balik tersimpan: {st.session_state[fb_key]}")
        else:
            c1, c2, c3 = st.columns([1, 2, 1])
            if c1.button("👍 Benar", key=f"ok_{r.request_id}"):
                svc.feedback(r.request_id, True)
                st.session_state[fb_key] = "benar"; st.rerun()
            corr = c2.selectbox("Seharusnya", labels, key=f"sel_{r.request_id}",
                                index=labels.index(r.intent), label_visibility="collapsed")
            if c3.button("👎 Salah", key=f"no_{r.request_id}"):
                svc.feedback(r.request_id, False, corr)
                st.session_state[fb_key] = f"salah → {corr}"; st.rerun()

st.divider()
st.caption("Log hanya menyimpan teks yang sudah dianonimkan (NIM, nomor HP, email, nama → placeholder), "
           "waktu respons, dan umpan balik. Teks asli tidak disimpan.")
