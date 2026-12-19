from datetime import datetime
from pathlib import Path
from flask import Flask, Response, request, jsonify, send_from_directory

from backend.database.db_history import (
    init_db,
    simpan_riwayat,
    ambil_semua_riwayat,
    ambil_riwayat_filter,
    hapus_semua_riwayat,
)
from backend.engine.pdf_riwayat import KATEGORI_GRUP, buat_pdf_riwayat
from backend.engine.obe_elemen import metode_obe, format_angka
from backend.engine.obe_persamaan import selesaikan_persamaan
from backend.engine.operasi_lanjutan import (
    hitung_operasi_matriks,
    hitung_transpose,
    hitung_determinan,
    hitung_invers,
    hitung_cramer,
    evaluasi_ekspresi_uas,
    format_pecahan,
)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
PUBLIC_DIR = BASE_DIR / "public"

app = Flask(__name__, static_folder=None)

# Pastikan tabel database SQLite otomatis dibuat saat aplikasi mulai
init_db()


@app.route("/static/<path:filename>")
def serve_static(filename):
    # Pengembangan lokal: file di folder frontend/ didahulukan, jadi hasil edit di
    # frontend/css, frontend/js, dan frontend/img langsung terbaca browser.
    # Jika tidak ada di frontend/, dipakai salinan di public/static.
    # Di Vercel, /public/** dilayani CDN (salin file frontend ke public/static sebelum deploy).
    if (FRONTEND_DIR / filename).is_file():
        return send_from_directory(FRONTEND_DIR, filename)
    return send_from_directory(PUBLIC_DIR / "static", filename)


@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "app": "Lintrix",
        "status": "Backend aktif & Database SQLite siap",
        "version": "1.2.0"
    })


@app.route("/api/riwayat", methods=["GET", "DELETE"])
def api_riwayat():
    if request.method == "DELETE":
        hapus_semua_riwayat()
        return jsonify({"status": "Semua riwayat berhasil dihapus."})
    return jsonify({"riwayat": ambil_semua_riwayat()})


@app.route("/api/riwayat/pdf")
def api_riwayat_pdf():
    """
    Download riwayat dalam bentuk PDF.
    Contoh: /api/riwayat/pdf?kategori=obe,cramer&langkah=1
      kategori : semua | operasi | invers | obe | cramer | determinan | transpose
                 (boleh lebih dari satu, pisahkan dengan koma)
      langkah  : 1 = sertakan langkah pengerjaan, 0 = hanya hasil akhir
    """
    mentah = request.args.get("kategori", "semua")
    kunci = [k.strip().lower() for k in mentah.split(",") if k.strip()]
    sertakan_langkah = request.args.get("langkah", "1") != "0"

    if not kunci or "semua" in kunci:
        daftar_db = None
        label_filter = "Semua Kategori"
    else:
        tidak_dikenal = [k for k in kunci if k not in KATEGORI_GRUP]
        if tidak_dikenal:
            return jsonify({"error": f"Kategori tidak dikenal: {', '.join(tidak_dikenal)}"}), 400
        daftar_db = []
        for k in kunci:
            daftar_db.extend(KATEGORI_GRUP[k]["db"])
        label_filter = ", ".join(KATEGORI_GRUP[k]["label"] for k in kunci)

    data = ambil_riwayat_filter(daftar_db)
    if not data:
        return jsonify({"error": "Belum ada riwayat pada kategori yang dipilih."}), 404

    try:
        isi_pdf = buat_pdf_riwayat(data, label_filter, sertakan_langkah)
    except Exception as error:  # noqa: BLE001
        return jsonify({"error": f"Gagal membuat PDF: {error}"}), 500

    nama_file = f"Lintrix_Riwayat_{datetime.now():%Y%m%d_%H%M}.pdf"
    return Response(
        isi_pdf,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nama_file}"'},
    )


@app.route("/api/obe", methods=["POST"])
def hitung_obe():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "matriks" not in data:
        return jsonify({"error": "Data matriks tidak valid"}), 400

    try:
        hasil = metode_obe(data["matriks"])
        r = len(data["matriks"])
        c = len(data["matriks"][0])
        simpan_riwayat(
            kategori="OBE Matriks",
            judul_soal=f"Eliminasi Gauss-Jordan ({r}×{c})",
            ringkasan_hasil=f"Bentuk RREF ({r}×{c})",
            detail_dict={**hasil, "input": {"Matriks A": data["matriks"]}},
        )
        return jsonify(hasil)
    except (ValueError, TypeError, KeyError) as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/persamaan", methods=["POST"])
def hitung_persamaan():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "persamaan" not in data:
        return jsonify({"error": "Data persamaan tidak valid"}), 400

    try:
        hasil = selesaikan_persamaan(data["persamaan"])
        simpan_riwayat(
            kategori="OBE Persamaan",
            judul_soal="; ".join(data["persamaan"]),
            ringkasan_hasil=hasil.get("status", "Selesai"),
            detail_dict=hasil,
        )
        return jsonify(hasil)
    except (ValueError, TypeError, KeyError) as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/operasi", methods=["POST"])
def api_operasi_matriks():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "matriks_a" not in data or "matriks_b" not in data:
        return jsonify({"error": "Data Matriks A dan Matriks B tidak valid."}), 400

    try:
        jenis = data.get("jenis", "tambah")
        hasil = hitung_operasi_matriks(data["matriks_a"], data["matriks_b"], jenis)
        label_map = {"tambah": "A + B", "kurang": "A - B", "kali": "A × B"}
        simpan_riwayat(
            kategori="Operasi Matriks",
            judul_soal=f"Operasi {label_map.get(jenis, jenis)}",
            ringkasan_hasil=f"Hasil ordo {len(hasil['hasil'])}×{len(hasil['hasil'][0])}",
            detail_dict={
                **hasil,
                "input": {"Matriks A": data["matriks_a"], "Matriks B": data["matriks_b"]},
            },
        )
        return jsonify(hasil)
    except (ValueError, TypeError, KeyError) as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/ekspresi", methods=["POST"])
def api_ekspresi():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "ekspresi" not in data or "matriks_dict" not in data:
        return jsonify({"error": "Data ekspresi atau matriks tidak lengkap."}), 400

    try:
        hasil = evaluasi_ekspresi_uas(data["ekspresi"], data["matriks_dict"])
        simpan_riwayat(
            kategori="Ekspresi Matriks",
            judul_soal=f"Rumus: {data['ekspresi'].strip()}",
            ringkasan_hasil=f"Hasil ordo {len(hasil['hasil'])}×{len(hasil['hasil'][0])}",
            detail_dict={
                **hasil,
                "input": {f"Matriks {k}": v for k, v in data["matriks_dict"].items()},
            },
        )
        return jsonify(hasil)
    except (ValueError, TypeError, KeyError) as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/transpose", methods=["POST"])
def api_transpose():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "matriks" not in data:
        return jsonify({"error": "Data matriks tidak valid."}), 400

    try:
        hasil = hitung_transpose(data["matriks"])
        r = len(data["matriks"])
        c = len(data["matriks"][0])
        simpan_riwayat(
            kategori="Transpose",
            judul_soal=f"Transpose Aᵀ ({r}×{c})",
            ringkasan_hasil=f"Ordo baru {c}×{r}",
            detail_dict={**hasil, "input": {"Matriks A": data["matriks"]}},
        )
        return jsonify(hasil)
    except (ValueError, TypeError, KeyError) as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/determinan", methods=["POST"])
def api_determinan():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "matriks" not in data:
        return jsonify({"error": "Data matriks tidak valid."}), 400

    try:
        metode = data.get("metode", "kofaktor")
        hasil = hitung_determinan(data["matriks"], metode)
        n = len(data["matriks"])
        det_str = format_pecahan(hasil["determinan"])
        simpan_riwayat(
            kategori="Determinan",
            judul_soal=f"Determinan {n}×{n} ({metode})",
            ringkasan_hasil=f"det(A) = {det_str}",
            detail_dict={**hasil, "input": {"Matriks A": data["matriks"]}},
        )
        return jsonify(hasil)
    except (ValueError, TypeError, KeyError) as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/invers", methods=["POST"])
def api_invers():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "matriks" not in data:
        return jsonify({"error": "Data matriks tidak valid."}), 400

    try:
        metode = data.get("metode", "obe")
        hasil = hitung_invers(data["matriks"], metode)
        n = len(data["matriks"])
        det_str = format_pecahan(hasil["determinan"])
        simpan_riwayat(
            kategori="Invers Matriks",
            judul_soal=f"Invers {n}×{n} (Metode {metode.upper()})",
            ringkasan_hasil=f"det(A) = {det_str} | A⁻¹ ditemukan",
            detail_dict={**hasil, "input": {"Matriks A": data["matriks"]}},
        )
        return jsonify(hasil)
    except (ValueError, TypeError, KeyError) as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/cramer", methods=["POST"])
def api_cramer():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or "matriks" not in data or "konstanta" not in data:
        return jsonify({"error": "Data matriks koefisien dan konstanta tidak valid."}), 400

    try:
        hasil = hitung_cramer(
            data["matriks"],
            data["konstanta"],
            data.get("variabel"),
        )
        sol_teks = ", ".join(
            f"{v} = {format_pecahan(hasil['solusi'][v])}" for v in hasil["variabel"]
        )
        simpan_riwayat(
            kategori="Metode Cramer",
            judul_soal=f"SPL Cramer {len(data['matriks'])} variabel",
            ringkasan_hasil=sol_teks,
            detail_dict={
                **hasil,
                "input": {
                    "Matriks Koefisien (A)": data["matriks"],
                    "Konstanta (b)": data["konstanta"],
                },
            },
        )
        return jsonify(hasil)
    except (ValueError, TypeError, KeyError) as error:
        return jsonify({"error": str(error)}), 400


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )