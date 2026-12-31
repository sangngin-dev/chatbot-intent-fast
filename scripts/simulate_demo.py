"""
Sesi uji coba pipeline online (dijalankan penulis sebagai pengguna uji).
Setiap input dikirim ke IntentService seperti dari aplikasi, dicatat di log, lalu
diberi umpan balik (benar/salah + label seharusnya) seperti tombol di app.py.

  python scripts/simulate_demo.py --version v1 --log logs/log_demo_v1.csv
  python scripts/simulate_demo.py --version v2 --log logs/log_demo_v2.csv

Data pribadi pada input di bawah FIKTIF (untuk menguji anonimisasi log).
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from online import IntentService  # noqa: E402

# (teks yang diketik pengguna uji, intent yang benar menurut pengguna; None = input tidak valid)
SESSION = [
    ("kpn batas krs smt genap?", "krs_registrasi"),
    ("ukt bisa dicicil 3x gak min", "biaya_ukt"),
    ("", None),
    ("    ", None),
    ("🙏🙏🙏", None),
    ("??!!", None),
    ("parkiran motor mahasiswa sebelah mana", "lokasi_fasilitas"),
    ("mau legalisir ijazah brp lama jadinya", "surat_layanan_akademik"),
    ("sy Komang Ayu NIM 2313231099 lupa pw siakad", "krs_registrasi"),
    ("nomor admin prodi 081299887766 ga aktif ya?", "kontak_prodi_dosen"),
    ("wifi kampus ga konek konek", "lokasi_fasilitas"),
    ("jadwal sidang ta bulan depan", "skripsi_ta"),
    ("beasiswa kip kuliah utk angkatan 23 masih buka?", "beasiswa"),
    ("magang msib bisa konversi sks?", "kkn_pkl"),
    ("surat aktif kuliah buat bpjs", "surat_layanan_akademik"),
    ("om swastiastu", "sapaan_lainnya"),
    ("libur nyepi kuliah libur brp hari", "jadwal_akademik"),
    ("tempat fotokopi dekat kampus", "lokasi_fasilitas"),
    ("legalisasi transkrip bisa online?", "surat_layanan_akademik"),
    ("parkir mobil dosen dimana", "lokasi_fasilitas"),
    ("telat byr ukt kena denda?", "biaya_ukt"),
    ("dospem sy susah dihubungi gmn", "kontak_prodi_dosen"),
    ("pengumuman kkn kpn keluar", "kkn_pkl"),
    ("makasih infonya bot", "sapaan_lainnya"),
    ("cetak ulang ktm yg hilang", "surat_layanan_akademik"),
    ("x" * 320, None),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v1")
    ap.add_argument("--log", default=None)
    a = ap.parse_args()
    log = ROOT / (a.log or f"logs/log_demo_{a.version}.csv")
    if log.exists():
        log.unlink()
    svc = IntentService(a.version, log_path=log)
    n_ok = n_wrong = 0
    for i, (text, truth) in enumerate(SESSION):
        r = svc.predict(text, session_id=f"uji-{a.version}")
        if r.status == "invalid":
            print(f"{i:02d} INVALID   {r.message[:55]}")
            continue
        correct = (r.intent == truth) and r.status == "ok"
        # umpan balik: fallback dianggap "salah" jika pengguna tidak mendapat jawaban yang dicari
        svc.feedback(r.request_id, correct, "" if correct else truth)
        n_ok += correct; n_wrong += not correct
        flag = "OK " if correct else "ERR"
        print(f"{i:02d} {flag} {r.status:<8} pred={r.intent:<23} conf={r.confidence:.2f} "
              f"benar={truth:<23} | {r.input_anon}")
    print(f"\nBenar {n_ok}, salah/fallback {n_wrong} -> log: {log.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
