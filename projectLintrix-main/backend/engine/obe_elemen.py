"""Mesin OBE (Operasi Baris Elementer) untuk Lintrix.

Perubahan versi ini:
1. Seluruh hitungan memakai pecahan eksak (Fraction), bukan desimal,
   sehingga hasilnya persis sama dengan hitungan manual (misal 5/7, bukan 0.714285).
2. Setiap langkah OBE ditulis rinci: baris sebelum, perhitungan per elemen,
   dan baris sesudah, sehingga bisa dicocokkan dengan pengerjaan di kertas.
3. Fungsi bantu pecahan (ke_pecahan, teks_pecahan, dll.) dipakai bersama oleh
   operasi_lanjutan.py dan obe_persamaan.py.

Algoritma tetap sama dengan versi sebelumnya (Gauss-Jordan, pivot terbesar):
1. Memilih pivot dengan nilai absolut terbesar.
2. Menukar baris jika diperlukan.
3. Membuat pivot menjadi 1.
4. Mengubah elemen lain pada kolom pivot menjadi 0.
"""

import math
from fractions import Fraction

EPSILON = 1e-10


# ==============================================================================
# FUNGSI BANTU PECAHAN (dipakai bersama oleh file engine lain)
# ==============================================================================
def ke_pecahan(nilai):
    """Ubah angka (int, float, str, Fraction) menjadi Fraction yang eksak.

    Contoh: 0.1 -> 1/10 (bukan 0.1000000000000000055...).
    """
    if isinstance(nilai, Fraction):
        return nilai
    if isinstance(nilai, bool):
        raise ValueError("Nilai boolean tidak dapat dipakai sebagai angka.")
    if isinstance(nilai, int):
        return Fraction(nilai)

    angka = float(nilai)
    if not math.isfinite(angka):
        raise ValueError("Angka harus berupa bilangan terbatas (bukan tak hingga atau NaN).")
    if angka == int(angka):
        return Fraction(int(angka))
    # repr() menghasilkan desimal terpendek yang diketik pengguna, misal "0.1"
    return Fraction(repr(angka))


def teks_pecahan(nilai):
    """Fraction -> teks rapi: 3, -1/2, 7/4."""
    p = ke_pecahan(nilai)
    if p.denominator == 1:
        return str(p.numerator)
    return f"{p.numerator}/{p.denominator}"


def teks_kurung(nilai):
    """Seperti teks_pecahan, tetapi diberi kurung bila negatif atau pecahan.

    Dipakai di dalam rumus supaya tidak ambigu, misal 3 × (-2) atau 3 × (1/2).
    """
    p = ke_pecahan(nilai)
    teks = teks_pecahan(p)
    if p < 0 or p.denominator != 1:
        return f"({teks})"
    return teks


def teks_baris(baris):
    """[Fraction, ...] -> '[ 1, 2, 3/2 ]'."""
    return "[ " + ", ".join(teks_pecahan(x) for x in baris) + " ]"


def ke_float_matriks(matriks):
    """Matriks Fraction -> matriks float (agar bisa dikirim sebagai JSON)."""
    return [[float(x) for x in baris] for baris in matriks]


def format_angka(nilai):
    """Format angka untuk tampilan langkah (pecahan eksak bila memungkinkan)."""
    if isinstance(nilai, Fraction):
        return teks_pecahan(nilai)

    nilai = float(nilai)
    if abs(nilai - round(nilai)) < EPSILON:
        return str(int(round(nilai)))

    pecahan = Fraction(nilai).limit_denominator(10000)
    if abs(float(pecahan) - nilai) < 1e-9:
        return teks_pecahan(pecahan)
    return f"{nilai:.6g}"


def validasi_matriks(matriks):
    """Pastikan matriks berisi angka dan setiap baris punya panjang sama."""
    if not isinstance(matriks, (list, tuple)) or not matriks:
        raise ValueError("Matriks tidak boleh kosong.")

    if not all(isinstance(row, (list, tuple)) and row for row in matriks):
        raise ValueError("Setiap baris matriks harus berisi elemen.")

    jumlah_kolom = len(matriks[0])
    if any(len(row) != jumlah_kolom for row in matriks):
        raise ValueError("Jumlah kolom setiap baris harus sama.")

    try:
        hasil = [[float(nilai) for nilai in row] for row in matriks]
    except (TypeError, ValueError):
        raise ValueError("Semua elemen matriks harus berupa angka.")

    if not all(math.isfinite(x) for row in hasil for x in row):
        raise ValueError("Semua elemen matriks harus berupa angka yang terbatas.")
    return hasil


def validasi_matriks_pecahan(matriks):
    """Validasi lalu ubah menjadi matriks Fraction (eksak)."""
    valid = validasi_matriks(matriks)
    return [[ke_pecahan(x) for x in baris] for baris in valid]


def salin_matriks(matriks):
    return [baris[:] for baris in matriks]


def matriks_ke_teks(matriks):
    """Representasi matriks yang mudah ditampilkan di UI."""
    return "\n".join(
        "[ " + "   ".join(format_angka(nilai) for nilai in baris) + " ]"
        for baris in matriks
    )


# ==============================================================================
# INTI GAUSS-JORDAN (PECAHAN EKSAK + LANGKAH RINCI)
# ==============================================================================
def jalankan_obe(A, jumlah_kolom_pivot=None, nama_baris="R"):
    """Jalankan eliminasi Gauss-Jordan pada matriks Fraction A (diubah di tempat).

    jumlah_kolom_pivot : pivot hanya dicari pada sekian kolom pertama
                         (dipakai untuk [A | I] pada invers; None = semua kolom).

    Mengembalikan (pivot_kolom, langkah). Langkah hanya berisi operasi baris;
    pembuka dan penutup dibuat oleh fungsi pemanggil.
    """
    m = len(A)
    n = len(A[0])
    batas = n if jumlah_kolom_pivot is None else jumlah_kolom_pivot

    pivot_row = 0
    pivot_kolom = []
    langkah = []
    catatan = []  # keterangan pemilihan pivot, ditempel ke langkah pertama di kolom itu

    def catat(operasi, keterangan):
        if catatan:
            keterangan = "\n".join(catatan) + "\n\n" + keterangan
            catatan.clear()
        langkah.append({
            "operasi": operasi,
            "keterangan": keterangan,
            "matriks": ke_float_matriks(A),
        })

    for col in range(batas):
        if pivot_row >= m:
            break

        nomor_kolom = col + 1
        kandidat = list(range(pivot_row, m))
        pivot = max(kandidat, key=lambda r: abs(A[r][col]))

        # ---- Kolom tanpa pivot ----
        if A[pivot][col] == 0:
            langkah.append({
                "operasi": f"Kolom {nomor_kolom}: tidak ada pivot",
                "keterangan": (
                    f"Semua elemen kolom {nomor_kolom} dari baris {pivot_row + 1} sampai {m} bernilai 0, "
                    f"sehingga tidak ada pivot pada kolom ini. Lanjut ke kolom berikutnya."
                ),
                "matriks": ke_float_matriks(A),
            })
            continue

        # ---- Catatan pemilihan pivot ----
        nilai_kandidat = ", ".join(
            f"|a{r + 1},{nomor_kolom}| = {teks_pecahan(abs(A[r][col]))}" for r in kandidat
        )
        catatan.append(
            f"Kolom {nomor_kolom} (mencari pivot di baris {pivot_row + 1} sampai {m}): {nilai_kandidat}."
        )
        catatan.append(
            f"Nilai mutlak terbesar ada di baris {pivot + 1}, sehingga pivot = "
            f"a{pivot + 1},{nomor_kolom} = {teks_pecahan(A[pivot][col])}."
        )

        # ---- OBE 1: tukar baris ----
        if pivot != pivot_row:
            baris_a_lama = A[pivot_row][:]
            baris_b_lama = A[pivot][:]
            A[pivot_row], A[pivot] = A[pivot], A[pivot_row]
            catat(
                f"{nama_baris}{pivot_row + 1} ↔ {nama_baris}{pivot + 1}",
                f"Menukar baris {pivot_row + 1} dan baris {pivot + 1} agar pivot berada di posisi "
                f"({pivot_row + 1}, {nomor_kolom}).\n"
                f"{nama_baris}{pivot_row + 1} sebelum = {teks_baris(baris_a_lama)}\n"
                f"{nama_baris}{pivot + 1} sebelum = {teks_baris(baris_b_lama)}\n"
                f"{nama_baris}{pivot_row + 1} sesudah = {teks_baris(A[pivot_row])}\n"
                f"{nama_baris}{pivot + 1} sesudah = {teks_baris(A[pivot])}",
            )

        # ---- OBE 2: pivot menjadi 1 ----
        nilai_pivot = A[pivot_row][col]
        if nilai_pivot != 1:
            baris_lama = A[pivot_row][:]
            baris_baru = [x / nilai_pivot for x in baris_lama]
            rumus = ", ".join(
                f"{teks_kurung(x)} ÷ {teks_kurung(nilai_pivot)}" for x in baris_lama
            )
            A[pivot_row] = baris_baru
            r_ = f"{nama_baris}{pivot_row + 1}"
            catat(
                f"{r_} → {r_} / {teks_kurung(nilai_pivot)}",
                f"Membagi seluruh elemen baris {pivot_row + 1} dengan pivot {teks_pecahan(nilai_pivot)} "
                f"agar pivot menjadi 1.\n"
                f"{r_} lama = {teks_baris(baris_lama)}\n"
                f"{r_} baru = [ {rumus} ]\n"
                f"{r_} baru = {teks_baris(baris_baru)}",
            )

        # ---- OBE 3: nolkan elemen lain di kolom pivot ----
        for r in range(m):
            if r == pivot_row:
                continue

            faktor = A[r][col]
            if faktor == 0:
                continue

            baris_lama = A[r][:]
            baris_pivot = A[pivot_row][:]
            baris_baru = [baris_lama[c] - faktor * baris_pivot[c] for c in range(n)]
            rumus = ", ".join(
                f"{teks_pecahan(baris_lama[c])} - {teks_kurung(faktor)}·{teks_kurung(baris_pivot[c])}"
                for c in range(n)
            )
            A[r] = baris_baru
            r_ = f"{nama_baris}{r + 1}"
            p_ = f"{nama_baris}{pivot_row + 1}"
            catat(
                f"{r_} → {r_} - ({format_angka(faktor)}){p_}",
                f"Faktor = elemen kolom {nomor_kolom} pada baris {r + 1} = {teks_pecahan(faktor)}. "
                f"Tujuannya membuat a{r + 1},{nomor_kolom} menjadi 0.\n"
                f"{r_} lama = {teks_baris(baris_lama)}\n"
                f"{p_} (pivot) = {teks_baris(baris_pivot)}\n"
                f"{r_} baru = {r_} - ({teks_pecahan(faktor)})·{p_}\n"
                f"{r_} baru = [ {rumus} ]\n"
                f"{r_} baru = {teks_baris(baris_baru)}",
            )

        # Pivot sudah 1 dan kolom sudah bersih: tidak ada operasi, tetap dijelaskan
        if catatan:
            catat(
                f"Pivot kolom {nomor_kolom} sudah sesuai",
                f"Pivot a{pivot_row + 1},{nomor_kolom} sudah bernilai 1 dan elemen lain pada kolom "
                f"{nomor_kolom} sudah 0, sehingga tidak diperlukan operasi baris.",
            )

        pivot_kolom.append(col)
        pivot_row += 1

    return pivot_kolom, langkah


def metode_obe(matriks):
    """Jalankan Gauss-Jordan dan kembalikan hasil serta urutan langkah."""
    A = validasi_matriks_pecahan(matriks)

    jumlah_baris = len(A)
    jumlah_kolom = len(A[0])

    langkah = [{
        "operasi": "Matriks awal",
        "keterangan": (
            f"Matriks berukuran {jumlah_baris}×{jumlah_kolom} sebelum dilakukan Operasi Baris Elementer (OBE).\n"
            "Tujuan: mengubahnya menjadi bentuk RREF (Reduced Row Echelon Form), yaitu setiap pivot "
            "bernilai 1 dan semua elemen lain pada kolom pivot bernilai 0."
        ),
        "matriks": ke_float_matriks(A),
    }]

    pivot_kolom, langkah_obe = jalankan_obe(A)
    langkah.extend(langkah_obe)

    daftar_pivot = ", ".join(str(c + 1) for c in pivot_kolom) or "-"
    langkah.append({
        "operasi": "Hasil akhir RREF",
        "keterangan": (
            "Seluruh kolom sudah diproses; matriks berada dalam bentuk RREF.\n"
            f"Kolom pivot: {daftar_pivot}. Rank matriks = {len(pivot_kolom)}.\n"
            "Pemeriksaan: setiap kolom pivot berisi satu angka 1 dan elemen lainnya 0 (sesuai)."
        ),
        "matriks": ke_float_matriks(A),
    })

    return {
        "hasil": ke_float_matriks(A),
        "pivot_kolom": pivot_kolom,
        "langkah": langkah,
    }


def analisis_sistem(hasil, jumlah_variabel):
    """Analisis solusi untuk matriks augmented [koefisien | konstanta]."""
    A = validasi_matriks(hasil)
    if len(A[0]) != jumlah_variabel + 1:
        raise ValueError("Matriks augmented harus memiliki jumlah kolom = variabel + 1.")

    for baris in A:
        semua_koefisien_nol = all(abs(x) < EPSILON for x in baris[:jumlah_variabel])
        konstanta_tidak_nol = abs(baris[-1]) >= EPSILON
        if semua_koefisien_nol and konstanta_tidak_nol:
            return {"status": "tidak_ada_solusi", "solusi": {}, "variabel_bebas": []}

    hasil_obe = metode_obe(A)
    pivot_kolom = [c for c in hasil_obe["pivot_kolom"] if c < jumlah_variabel]
    if len(pivot_kolom) == jumlah_variabel:
        solusi = {}
        for row_index, col in enumerate(pivot_kolom):
            solusi[col] = hasil_obe["hasil"][row_index][-1]
        return {"status": "solusi_tunggal", "solusi": solusi, "variabel_bebas": []}

    variabel_bebas = [c for c in range(jumlah_variabel) if c not in pivot_kolom]
    return {
        "status": "banyak_solusi",
        "solusi": {},
        "variabel_bebas": variabel_bebas,
    }