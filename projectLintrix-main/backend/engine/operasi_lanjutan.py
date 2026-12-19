"""Mesin perhitungan matriks lanjutan untuk Lintrix.

Isi file ini:
- Operasi Matriks (penjumlahan, pengurangan, perkalian) + ekspresi bebas
- Invers Matriks (OBE Gauss-Jordan & Adjoin)
- Metode Cramer (SPL n x n)
- Determinan (Ekspansi Kofaktor & Sarrus 3x3)
- Transpose

Perubahan versi ini:
1. Semua hitungan memakai pecahan eksak (Fraction), tanpa desimal.
2. Setiap langkah ditulis rinci sampai substitusi angka per elemen,
   sehingga bisa dicocokkan dengan pengerjaan manual di kertas.
3. Setiap fitur diakhiri langkah VERIFIKASI (pembuktian hasil):
   - Penjumlahan/perkalian : pemeriksaan jumlah seluruh elemen
   - Transpose             : (Aᵀ)ᵀ = A
   - Determinan            : dihitung ulang dengan metode eliminasi baris
   - Invers                : A × A⁻¹ = I
   - Cramer                : substitusi solusi ke setiap persamaan
"""

import re
from fractions import Fraction

from backend.engine.obe_elemen import (
    EPSILON,
    format_angka,
    jalankan_obe,
    ke_float_matriks,
    ke_pecahan,
    salin_matriks,
    teks_baris,
    teks_kurung,
    teks_pecahan,
    validasi_matriks,
    validasi_matriks_pecahan,
)


# ==============================================================================
# FUNGSI BANTU UMUM
# ==============================================================================
def _cek_persegi(A, nama="Matriks"):
    baris = len(A)
    kolom = len(A[0])
    if baris != kolom:
        raise ValueError(f"{nama} harus berupa matriks persegi (baris = kolom), ukuran saat ini {baris}×{kolom}.")
    return baris


def _submatriks(M, hapus_baris, hapus_kolom):
    return [
        [M[i][j] for j in range(len(M)) if j != hapus_kolom]
        for i in range(len(M)) if i != hapus_baris
    ]


def _teks_matriks(nama, M):
    """Matriks -> teks beberapa baris, contoh:  A (2×2):  /  [ 1, 2 ]  /  [ 3, 4 ]"""
    judul = f"{nama} ({len(M)}×{len(M[0])}):"
    return judul + "\n" + "\n".join(teks_baris(baris) for baris in M)


def _det_eliminasi(M):
    """Determinan eksak lewat eliminasi baris (segitiga atas).

    Mengembalikan (det, diagonal, jumlah_tukar). diagonal = None bila singular.
    """
    A = [baris[:] for baris in M]
    n = len(A)
    tukar = 0
    diagonal = []
    det = Fraction(1)

    for c in range(n):
        p = next((r for r in range(c, n) if A[r][c] != 0), None)
        if p is None:
            return Fraction(0), None, tukar
        if p != c:
            A[c], A[p] = A[p], A[c]
            tukar += 1
            det = -det
        diagonal.append(A[c][c])
        det *= A[c][c]
        for r in range(c + 1, n):
            if A[r][c] != 0:
                f = A[r][c] / A[c][c]
                A[r] = [A[r][k] - f * A[c][k] for k in range(n)]
    return det, diagonal, tukar


def _det(M):
    return _det_eliminasi(M)[0]


def _teks_det(M):
    """Teks perhitungan determinan dengan substitusi angka. Mengembalikan (teks, nilai)."""
    n = len(M)
    det = _det(M)

    if n == 1:
        return f"det = {teks_pecahan(M[0][0])}", det

    if n == 2:
        a, b = M[0]
        c, d = M[1]
        ad, bc = a * d, b * c
        teks = (
            f"det = ({teks_kurung(a)} × {teks_kurung(d)}) - ({teks_kurung(b)} × {teks_kurung(c)}) "
            f"= {teks_kurung(ad)} - {teks_kurung(bc)} = {teks_pecahan(det)}"
        )
        return teks, det

    if n == 3:
        (a, b, c), (d, e, f), (g, h, i) = M
        d1, d2, d3 = a * e * i, b * f * g, c * d * h
        u1, u2, u3 = c * e * g, a * f * h, b * d * i
        utama, sekunder = d1 + d2 + d3, u1 + u2 + u3
        k = teks_kurung
        teks = (
            f"det = [({k(a)}×{k(e)}×{k(i)}) + ({k(b)}×{k(f)}×{k(g)}) + ({k(c)}×{k(d)}×{k(h)})]"
            f" - [({k(c)}×{k(e)}×{k(g)}) + ({k(a)}×{k(f)}×{k(h)}) + ({k(b)}×{k(d)}×{k(i)})]\n"
            f"    = [{k(d1)} + {k(d2)} + {k(d3)}] - [{k(u1)} + {k(u2)} + {k(u3)}]\n"
            f"    = {k(utama)} - {k(sekunder)} = {teks_pecahan(det)}"
        )
        return teks, det

    return f"det = {teks_pecahan(det)} (dihitung dengan ekspansi kofaktor)", det


def _teks_verifikasi_det(A, det):
    """Pembuktian: hitung ulang determinan dengan eliminasi baris, lalu bandingkan."""
    det_e, diagonal, tukar = _det_eliminasi(A)
    if diagonal is None:
        isi = "Eliminasi baris menemukan kolom tanpa pivot, sehingga det = 0."
    else:
        hasil_kali = " × ".join(teks_kurung(x) for x in diagonal)
        isi = (
            f"Metode pembanding (eliminasi baris menjadi segitiga atas):\n"
            f"Diagonal segitiga atas = {teks_baris(diagonal)}, jumlah pertukaran baris = {tukar}.\n"
            f"det = (-1)^{tukar} × {hasil_kali} = {teks_pecahan(det_e)}"
        )
    status = "SESUAI dengan hasil di atas." if det_e == det else "TIDAK SESUAI, periksa kembali."
    return f"{isi}\nPemeriksaan: {status}"


def _kali_dengan_teks(A, B, nama_a="A", nama_b="B", nama_hasil="C"):
    """Perkalian matriks eksak + teks per elemen. Mengembalikan (hasil, daftar_teks)."""
    rA, cA, cB = len(A), len(A[0]), len(B[0])
    hasil = [[Fraction(0)] * cB for _ in range(rA)]
    teks = []
    for i in range(rA):
        for j in range(cB):
            suku = [A[i][k] * B[k][j] for k in range(cA)]
            total = sum(suku, Fraction(0))
            hasil[i][j] = total
            ekspansi = " + ".join(
                f"({teks_kurung(A[i][k])} × {teks_kurung(B[k][j])})" for k in range(cA)
            )
            nilai_suku = " + ".join(teks_kurung(s) for s in suku)
            if cA == 1:
                teks.append(f"{nama_hasil}[{i + 1},{j + 1}] = {ekspansi} = {teks_pecahan(total)}")
            else:
                teks.append(
                    f"{nama_hasil}[{i + 1},{j + 1}] = {ekspansi} = {nilai_suku} = {teks_pecahan(total)}"
                )
    return hasil, teks


def _jumlah_semua(M):
    return sum((x for baris in M for x in baris), Fraction(0))


def _teks_cek_jumlah_kali(A, B, C):
    """Pembuktian perkalian: jumlah elemen C = Σk (jumlah kolom-k A) × (jumlah baris-k B)."""
    cA = len(A[0])
    jumlah_kolom_a = [sum((A[i][k] for i in range(len(A))), Fraction(0)) for k in range(cA)]
    jumlah_baris_b = [sum(B[k], Fraction(0)) for k in range(cA)]
    suku = [jumlah_kolom_a[k] * jumlah_baris_b[k] for k in range(cA)]
    total = sum(suku, Fraction(0))
    langsung = _jumlah_semua(C)
    ekspansi = " + ".join(
        f"({teks_kurung(jumlah_kolom_a[k])} × {teks_kurung(jumlah_baris_b[k])})" for k in range(cA)
    )
    status = "SESUAI" if total == langsung else "TIDAK SESUAI"
    return (
        "Pemeriksaan dengan sifat jumlah elemen:\n"
        "Jumlah semua elemen C = Σ (jumlah kolom ke-k pada A) × (jumlah baris ke-k pada B)\n"
        f"= {ekspansi} = {teks_pecahan(total)}\n"
        f"Jumlah semua elemen C hasil perhitungan = {teks_pecahan(langsung)}. Pemeriksaan: {status}."
    )


# ==============================================================================
# 1. OPERASI MATRIKS (PENJUMLAHAN, PENGURANGAN, PERKALIAN)
# ==============================================================================
def hitung_operasi_matriks(matriks_a, matriks_b, jenis):
    A = validasi_matriks_pecahan(matriks_a)
    B = validasi_matriks_pecahan(matriks_b)

    rA, cA = len(A), len(A[0])
    rB, cB = len(B), len(B[0])
    langkah = []

    if jenis in ("tambah", "kurang"):
        if rA != rB or cA != cB:
            raise ValueError(
                f"Ordo Matriks A ({rA}×{cA}) dan Matriks B ({rB}×{cB}) harus sama untuk operasi ini."
            )
        simbol = "+" if jenis == "tambah" else "-"
        nama_op = "Penjumlahan" if jenis == "tambah" else "Pengurangan"

        hasil = [[A[i][j] + B[i][j] if jenis == "tambah" else A[i][j] - B[i][j] for j in range(cA)] for i in range(rA)]

        langkah.append({
            "operasi": f"Matriks Masukan & Validasi Ordo ({rA}×{cA})",
            "keterangan": (
                f"{_teks_matriks('Matriks A', A)}\n{_teks_matriks('Matriks B', B)}\n\n"
                f"Kedua matriks berukuran sama ({rA}×{cA}), sehingga {nama_op.lower()} elemen seletak dapat dilakukan.\n"
                f"Rumus: C[i,j] = A[i,j] {simbol} B[i,j]"
            ),
        })

        baris_teks = []
        for i in range(rA):
            for j in range(cA):
                baris_teks.append(
                    f"C[{i + 1},{j + 1}] = {teks_pecahan(A[i][j])} {simbol} {teks_kurung(B[i][j])} = {teks_pecahan(hasil[i][j])}"
                )
        langkah.append({
            "operasi": f"Perhitungan Elemen C = A {simbol} B",
            "keterangan": "\n".join(baris_teks),
            "matriks": ke_float_matriks(hasil),
        })

        sa, sb, sc = _jumlah_semua(A), _jumlah_semua(B), _jumlah_semua(hasil)
        harapan = sa + sb if jenis == "tambah" else sa - sb
        status = "SESUAI" if harapan == sc else "TIDAK SESUAI"
        langkah.append({
            "operasi": "Verifikasi Hasil",
            "keterangan": (
                f"Jumlah semua elemen A = {teks_pecahan(sa)}, jumlah semua elemen B = {teks_pecahan(sb)}.\n"
                f"Seharusnya jumlah elemen C = {teks_pecahan(sa)} {simbol} {teks_kurung(sb)} = {teks_pecahan(harapan)}.\n"
                f"Jumlah semua elemen C hasil perhitungan = {teks_pecahan(sc)}. Pemeriksaan: {status}."
            ),
        })

        return {"hasil": ke_float_matriks(hasil), "langkah": langkah}

    elif jenis == "kali":
        if cA != rB:
            raise ValueError(
                f"Perkalian tidak dapat dilakukan: kolom Matriks A ({cA}) harus sama dengan baris Matriks B ({rB})."
            )

        hasil, baris_teks = _kali_dengan_teks(A, B)

        langkah.append({
            "operasi": f"Validasi Syarat Perkalian ({rA}×{cA}) · ({rB}×{cB})",
            "keterangan": (
                f"{_teks_matriks('Matriks A', A)}\n{_teks_matriks('Matriks B', B)}\n\n"
                f"Syarat: jumlah kolom A ({cA}) = jumlah baris B ({rB}), sehingga dapat dikalikan.\n"
                f"Matriks hasil C berukuran {rA}×{cB}.\n"
                f"Rumus: C[i,j] = A[i,1]·B[1,j] + A[i,2]·B[2,j] + ... (baris ke-i A dikali kolom ke-j B)"
            ),
        })
        langkah.append({
            "operasi": "Perkalian Baris A dengan Kolom B",
            "keterangan": "\n".join(baris_teks),
            "matriks": ke_float_matriks(hasil),
        })
        langkah.append({
            "operasi": "Verifikasi Hasil",
            "keterangan": _teks_cek_jumlah_kali(A, B, hasil),
        })

        return {"hasil": ke_float_matriks(hasil), "langkah": langkah}

    else:
        raise ValueError("Jenis operasi matriks tidak dikenali (pilih tambah, kurang, atau kali).")


# ==============================================================================
# 2. TRANSPOSE MATRIKS
# ==============================================================================
def hitung_transpose(matriks):
    A = validasi_matriks_pecahan(matriks)
    baris, kolom = len(A), len(A[0])

    hasil = [[A[i][j] for i in range(baris)] for j in range(kolom)]

    pemetaan = []
    for j in range(kolom):
        for i in range(baris):
            pemetaan.append(f"Aᵀ[{j + 1},{i + 1}] = A[{i + 1},{j + 1}] = {teks_pecahan(A[i][j])}")

    kembali = [[hasil[j][i] for j in range(kolom)] for i in range(baris)]
    status = "SESUAI" if kembali == A else "TIDAK SESUAI"

    langkah = [
        {
            "operasi": f"Matriks Awal A ({baris}×{kolom})",
            "keterangan": (
                "Setiap baris ke-i pada matriks A diubah menjadi kolom ke-i pada matriks Aᵀ.\n"
                "Rumus: Aᵀ[j,i] = A[i,j] (indeks baris dan kolom ditukar)."
            ),
            "matriks": ke_float_matriks(A),
        },
        {
            "operasi": "Pemetaan Setiap Elemen",
            "keterangan": "\n".join(pemetaan),
        },
        {
            "operasi": f"Hasil Transpose Aᵀ ({kolom}×{baris})",
            "keterangan": f"Ordo berubah dari {baris}×{kolom} menjadi {kolom}×{baris}.",
            "matriks": ke_float_matriks(hasil),
        },
        {
            "operasi": "Verifikasi Hasil",
            "keterangan": (
                f"Transpose dari Aᵀ dikembalikan lagi, yaitu (Aᵀ)ᵀ, harus sama dengan A semula.\n"
                "(Aᵀ)ᵀ =\n" + "\n".join(teks_baris(r) for r in kembali) + "\n"
                f"Pemeriksaan: {status}."
            ),
        },
    ]
    return {"hasil": ke_float_matriks(hasil), "langkah": langkah}


# ==============================================================================
# 3. DETERMINAN MATRIKS (KOFAKTOR & SARRUS)
# ==============================================================================
def hitung_determinan(matriks, metode="kofaktor"):
    A = validasi_matriks_pecahan(matriks)
    n = _cek_persegi(A)
    langkah = []

    # ---------------------------------------------------------------- SARRUS
    if metode == "sarrus":
        if n != 3:
            raise ValueError("Metode Sarrus hanya berlaku khusus untuk matriks persegi ordo 3×3.")

        (a, b, c), (d, e, f), (g, h, i) = A
        k = teks_kurung
        d1, d2, d3 = a * e * i, b * f * g, c * d * h
        u1, u2, u3 = c * e * g, a * f * h, b * d * i
        utama, sekunder = d1 + d2 + d3, u1 + u2 + u3
        det = utama - sekunder

        diperluas = [A[r][:] + [A[r][0], A[r][1]] for r in range(3)]
        langkah.append({
            "operasi": "Perluasan Matriks (Aturan Sarrus)",
            "keterangan": (
                "Tulis ulang kolom 1 dan kolom 2 di sebelah kanan matriks (kolom 4 dan 5 pada matriks di bawah).\n"
                "Jumlahkan hasil kali 3 diagonal turun (kiri-atas ke kanan-bawah), "
                "lalu kurangkan hasil kali 3 diagonal naik (kanan-atas ke kiri-bawah)."
            ),
            "matriks": ke_float_matriks(diperluas),
        })
        langkah.append({
            "operasi": "Diagonal Utama (Kiri Atas → Kanan Bawah)",
            "keterangan": (
                f"({k(a)}×{k(e)}×{k(i)}) + ({k(b)}×{k(f)}×{k(g)}) + ({k(c)}×{k(d)}×{k(h)})\n"
                f"= {k(d1)} + {k(d2)} + {k(d3)} = {teks_pecahan(utama)}"
            ),
        })
        langkah.append({
            "operasi": "Diagonal Sekunder (Kanan Atas → Kiri Bawah)",
            "keterangan": (
                f"({k(c)}×{k(e)}×{k(g)}) + ({k(a)}×{k(f)}×{k(h)}) + ({k(b)}×{k(d)}×{k(i)})\n"
                f"= {k(u1)} + {k(u2)} + {k(u3)} = {teks_pecahan(sekunder)}"
            ),
        })
        langkah.append({
            "operasi": "Hasil Akhir det(A)",
            "keterangan": f"det(A) = {teks_pecahan(utama)} - {k(sekunder)} = {teks_pecahan(det)}",
        })
        langkah.append({
            "operasi": "Verifikasi Hasil",
            "keterangan": _teks_verifikasi_det(A, det),
        })
        return {"determinan": float(det), "langkah": langkah}

    # ------------------------------------------------------------- KOFAKTOR
    if n == 1:
        det = A[0][0]
        langkah.append({
            "operasi": "Matriks Ordo 1×1",
            "keterangan": f"det(A) = a[1,1] = {teks_pecahan(det)}",
        })
        return {"determinan": float(det), "langkah": langkah}

    if n == 2:
        teks, det = _teks_det(A)
        langkah.append({
            "operasi": "Rumus Determinan 2×2: (a·d) - (b·c)",
            "keterangan": (
                f"{_teks_matriks('Matriks A', A)}\n\n"
                f"Untuk matriks [[a, b], [c, d]], det = (a × d) - (b × c)\n{teks}"
            ),
        })
        langkah.append({
            "operasi": "Verifikasi Hasil",
            "keterangan": _teks_verifikasi_det(A, det),
        })
        return {"determinan": float(det), "langkah": langkah}

    langkah.append({
        "operasi": f"Ekspansi Kofaktor Sepanjang Baris 1 (Ordo {n}×{n})",
        "keterangan": (
            "Rumus: det(A) = a[1,1]·C[1,1] + a[1,2]·C[1,2] + ... + a[1,n]·C[1,n]\n"
            "dengan kofaktor C[1,j] = (-1)^(1+j) × M[1,j], dan M[1,j] adalah determinan submatriks "
            "setelah baris 1 dan kolom j dihapus."
        ),
        "matriks": ke_float_matriks(A),
    })

    det = Fraction(0)
    daftar_kontribusi = []
    for j in range(n):
        sub = _submatriks(A, 0, j)
        teks_minor, minor = _teks_det(sub)
        tanda = -1 if j % 2 == 1 else 1
        tanda_str = "+" if tanda > 0 else "-"
        kofaktor = tanda * minor
        kontribusi = A[0][j] * kofaktor
        det += kontribusi
        daftar_kontribusi.append(kontribusi)

        langkah.append({
            "operasi": f"Kofaktor C[1,{j + 1}] (Elemen a[1,{j + 1}] = {teks_pecahan(A[0][j])})",
            "keterangan": (
                f"Hapus baris 1 dan kolom {j + 1}, diperoleh submatriks (matriks di bawah).\n"
                f"Minor M[1,{j + 1}]: {teks_minor}\n"
                f"Kofaktor C[1,{j + 1}] = ({tanda_str}1) × {teks_kurung(minor)} = {teks_pecahan(kofaktor)}\n"
                f"Kontribusi = a[1,{j + 1}] × C[1,{j + 1}] = {teks_kurung(A[0][j])} × {teks_kurung(kofaktor)} = {teks_pecahan(kontribusi)}"
            ),
            "matriks": ke_float_matriks(sub),
        })

    langkah.append({
        "operasi": "Penjumlahan Ekspansi Baris 1",
        "keterangan": (
            f"det(A) = {' + '.join(teks_kurung(x) for x in daftar_kontribusi)} = {teks_pecahan(det)}"
        ),
    })
    langkah.append({
        "operasi": "Verifikasi Hasil",
        "keterangan": _teks_verifikasi_det(A, det),
    })
    return {"determinan": float(det), "langkah": langkah}


# ==============================================================================
# 4. INVERS MATRIKS (METODE OBE GAUSS-JORDAN & METODE ADJOIN)
# ==============================================================================
def _langkah_verifikasi_invers(A, inv):
    n = len(A)
    hasil, baris_teks = _kali_dengan_teks(A, inv, "A", "A⁻¹", "(A·A⁻¹)")
    identitas = [[Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)]
    benar = hasil == identitas
    return {
        "operasi": "Verifikasi: A × A⁻¹ = I",
        "keterangan": (
            "Pembuktian: hasil kali matriks asli dengan inversnya harus menghasilkan matriks identitas I.\n"
            + "\n".join(baris_teks)
            + f"\nPemeriksaan: A × A⁻¹ = I → {'SESUAI' if benar else 'TIDAK SESUAI'}."
        ),
        "matriks": ke_float_matriks(hasil),
    }


def hitung_invers(matriks, metode="obe"):
    A = validasi_matriks_pecahan(matriks)
    n = _cek_persegi(A)

    det = _det(A)
    if det == 0:
        raise ValueError("Matriks bersifat singular (det(A) = 0), sehingga tidak memiliki invers (A⁻¹).")

    # ---------------------------------------------------------------- ADJOIN
    if metode == "adjoin":
        teks_d, _ = _teks_det(A)
        langkah = [{
            "operasi": "Hitung Determinan Matriks",
            "keterangan": (
                f"{_teks_matriks('Matriks A', A)}\n\n{teks_d}\n"
                f"det(A) = {teks_pecahan(det)} ≠ 0, sehingga matriks memiliki invers.\n"
                "Rumus: A⁻¹ = (1 / det(A)) × Adj(A), dengan Adj(A) = transpose dari matriks kofaktor."
            ),
        }]

        kofaktor_mat = [[Fraction(0)] * n for _ in range(n)]
        baris_kofaktor = []
        for i in range(n):
            for j in range(n):
                tanda = -1 if (i + j) % 2 == 1 else 1
                if n == 1:
                    minor = Fraction(1)
                    teks_minor = "M = 1 (matriks 1×1)"
                else:
                    sub = _submatriks(A, i, j)
                    teks_minor, minor = _teks_det(sub)
                    teks_minor = f"M[{i + 1},{j + 1}]: {teks_minor}"
                kof = tanda * minor
                kofaktor_mat[i][j] = kof
                tanda_str = "+" if tanda > 0 else "-"
                baris_kofaktor.append(
                    f"C[{i + 1},{j + 1}] = ({tanda_str}1) × M[{i + 1},{j + 1}]  →  {teks_minor}  →  C[{i + 1},{j + 1}] = {teks_pecahan(kof)}"
                )

        langkah.append({
            "operasi": "Matriks Kofaktor C",
            "keterangan": (
                "Kofaktor C[i,j] = (-1)^(i+j) × M[i,j], dengan M[i,j] determinan submatriks "
                "setelah baris i dan kolom j dihapus.\n" + "\n".join(baris_kofaktor)
            ),
            "matriks": ke_float_matriks(kofaktor_mat),
        })

        adjoin = [[kofaktor_mat[i][j] for i in range(n)] for j in range(n)]
        langkah.append({
            "operasi": "Matriks Adjoin Adj(A) = Cᵀ",
            "keterangan": "Mentranspose matriks kofaktor: Adj[i,j] = C[j,i].",
            "matriks": ke_float_matriks(adjoin),
        })

        invers = [[adjoin[i][j] / det for j in range(n)] for i in range(n)]
        baris_inv = [
            f"A⁻¹[{i + 1},{j + 1}] = (1/{teks_pecahan(det)}) × {teks_kurung(adjoin[i][j])} = {teks_pecahan(invers[i][j])}"
            for i in range(n) for j in range(n)
        ]
        langkah.append({
            "operasi": f"Invers A⁻¹ = (1 / {teks_pecahan(det)}) · Adj(A)",
            "keterangan": "Membagi setiap elemen matriks adjoin dengan det(A).\n" + "\n".join(baris_inv),
            "matriks": ke_float_matriks(invers),
        })
        langkah.append(_langkah_verifikasi_invers(A, invers))

        return {"hasil": ke_float_matriks(invers), "determinan": float(det), "langkah": langkah}

    # --------------------------------------------------- OBE GAUSS-JORDAN
    aug = [A[i][:] + [Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)]
    langkah = [{
        "operasi": "Bentuk Matriks Diperbesar [A | I]",
        "keterangan": (
            f"{_teks_matriks('Matriks A', A)}\n\n"
            f"det(A) = {teks_pecahan(det)} ≠ 0, sehingga matriks memiliki invers.\n"
            f"Gabungkan matriks A dengan matriks identitas I ({n}×{n}) di sebelah kanan.\n"
            "Tujuan: dengan Operasi Baris Elementer ubah sisi kiri menjadi I, maka sisi kanan menjadi A⁻¹."
        ),
        "matriks": ke_float_matriks(aug),
    }]

    _, langkah_obe = jalankan_obe(aug, jumlah_kolom_pivot=n)
    langkah.extend(langkah_obe)

    invers = [[aug[i][n + j] for j in range(n)] for i in range(n)]
    langkah.append({
        "operasi": "Hasil Akhir [I | A⁻¹]",
        "keterangan": (
            "Sisi kiri telah menjadi matriks identitas I; sisi kanan adalah matriks invers A⁻¹.\n"
            + _teks_matriks("A⁻¹", invers)
        ),
        "matriks": ke_float_matriks(invers),
    })
    langkah.append(_langkah_verifikasi_invers(A, invers))

    return {"hasil": ke_float_matriks(invers), "determinan": float(det), "langkah": langkah}


# ==============================================================================
# 5. METODE CRAMER (PENYELESAIAN SPL)
# ==============================================================================
def hitung_cramer(matriks_koef, vektor_konstanta, nama_variabel=None):
    A = validasi_matriks_pecahan(matriks_koef)
    n = _cek_persegi(A, "Matriks koefisien A")

    if not isinstance(vektor_konstanta, (list, tuple)) or len(vektor_konstanta) != n:
        raise ValueError(f"Jumlah konstanta ruas kanan (b) harus sebanyak {n} elemen.")

    try:
        b = [ke_pecahan(float(val)) for val in vektor_konstanta]
    except (TypeError, ValueError):
        raise ValueError("Semua konstanta ruas kanan (b) harus berupa angka.")

    default_vars = ["x", "y", "z", "w", "v"]
    if not nama_variabel or len(nama_variabel) != n:
        nama_variabel = default_vars[:n] if n <= 5 else [f"x{i + 1}" for i in range(n)]

    langkah = []

    # ---- Sistem persamaan dalam bentuk matriks
    persamaan_teks = []
    for i in range(n):
        suku = " + ".join(f"{teks_kurung(A[i][j])}{nama_variabel[j]}" for j in range(n))
        persamaan_teks.append(f"{suku} = {teks_pecahan(b[i])}")
    langkah.append({
        "operasi": "Sistem Persamaan Linear & Matriks Koefisien",
        "keterangan": (
            "Sistem persamaan yang diselesaikan:\n" + "\n".join(persamaan_teks) + "\n\n"
            f"{_teks_matriks('Matriks koefisien A', A)}\n"
            f"Vektor konstanta b = {teks_baris(b)}ᵀ\n"
            "Aturan Cramer: variabel ke-k = D_k / D, dengan D = det(A) dan D_k = det(A) "
            "setelah kolom ke-k diganti vektor b."
        ),
        "matriks": ke_float_matriks(A),
    })

    det_utama = _det(A)
    teks_d, _ = _teks_det(A)
    langkah.append({
        "operasi": "Hitung Determinan Utama (D)",
        "keterangan": (
            f"D = det(A)\n{teks_d.replace('det =', 'D =', 1)}\n\n"
            + _teks_verifikasi_det(A, det_utama)
        ),
        "matriks": ke_float_matriks(A),
    })

    if det_utama == 0:
        raise ValueError(
            "Determinan utama D = 0. Aturan Cramer tidak dapat menentukan solusi tunggal (SPL tidak punya solusi atau memiliki banyak solusi)."
        )

    solusi = {}
    solusi_pecahan = []
    det_variabel = {}

    for idx, var in enumerate(nama_variabel):
        Ai = [baris[:] for baris in A]
        for r in range(n):
            Ai[r][idx] = b[r]

        teks_di, det_i = _teks_det(Ai)
        nilai_var = det_i / det_utama

        solusi[var] = float(nilai_var)
        solusi_pecahan.append(nilai_var)
        det_variabel[f"D_{var}"] = float(det_i)

        langkah.append({
            "operasi": f"Matriks A_{var} & Determinan D_{var}",
            "keterangan": (
                f"Ganti kolom ke-{idx + 1} pada A dengan vektor konstanta b (matriks di bawah).\n"
                f"{teks_di.replace('det =', f'D_{var} =', 1)}\n"
                f"{var} = D_{var} / D = {teks_pecahan(det_i)} / {teks_kurung(det_utama)} = {teks_pecahan(nilai_var)}"
            ),
            "matriks": ke_float_matriks(Ai),
        })

    # ---- Verifikasi: substitusi balik
    baris_cek = []
    semua_benar = True
    for i in range(n):
        suku_teks = " + ".join(
            f"({teks_kurung(A[i][j])} × {teks_kurung(solusi_pecahan[j])})" for j in range(n)
        )
        nilai_suku = [A[i][j] * solusi_pecahan[j] for j in range(n)]
        total = sum(nilai_suku, Fraction(0))
        benar = total == b[i]
        semua_benar = semua_benar and benar
        nilai_teks = " + ".join(teks_kurung(v) for v in nilai_suku)
        baris_cek.append(
            f"Persamaan {i + 1}: {suku_teks} = {nilai_teks} = {teks_pecahan(total)}"
            f"  (ruas kanan = {teks_pecahan(b[i])}, {'sesuai' if benar else 'TIDAK sesuai'})"
        )
    ringkas = ",  ".join(f"{v} = {teks_pecahan(x)}" for v, x in zip(nama_variabel, solusi_pecahan))
    langkah.append({
        "operasi": "Verifikasi: Substitusi Solusi ke Setiap Persamaan",
        "keterangan": (
            f"Solusi: {ringkas}\n"
            "Pembuktian: solusi disubstitusikan kembali ke setiap persamaan semula.\n"
            + "\n".join(baris_cek)
            + f"\nPemeriksaan: {'semua persamaan terpenuhi.' if semua_benar else 'ada persamaan yang tidak terpenuhi.'}"
        ),
    })

    return {
        "determinan_utama": float(det_utama),
        "determinan_variabel": det_variabel,
        "variabel": nama_variabel,
        "solusi": solusi,
        "langkah": langkah,
    }


# ==============================================================================
# 6. KALKULATOR EKSPRESI MATRIKS BEBAS
# ==============================================================================
def format_pecahan(nilai):
    """Konversi angka float/Fraction menjadi pecahan eksak yang rapi (misal 41/73)."""
    if isinstance(nilai, Fraction):
        frac = nilai
    else:
        if abs(float(nilai)) < EPSILON:
            return "0"
        frac = Fraction(float(nilai)).limit_denominator(10000)
    if frac.denominator == 1:
        return str(frac.numerator)
    return f"{frac.numerator}/{frac.denominator}"


def _mat_tambah(A, B, kurang=False):
    if len(A) != len(B) or len(A[0]) != len(B[0]):
        raise ValueError(f"Ordo matriks ({len(A)}×{len(A[0])}) dan ({len(B)}×{len(B[0])}) harus sama.")
    return [
        [A[i][j] - B[i][j] if kurang else A[i][j] + B[i][j] for j in range(len(A[0]))]
        for i in range(len(A))
    ]


def _mat_transpose(A):
    return [[A[i][j] for i in range(len(A))] for j in range(len(A[0]))]


def evaluasi_ekspresi_uas(ekspresi, matriks_dict):
    """Evaluasi ekspresi matriks seperti: C * A, A^T * (A + B), (C * B)^T."""
    expr = ekspresi.strip()
    if not expr:
        raise ValueError("Ekspresi matriks tidak boleh kosong.")

    valid_mats = {}
    for nama, mat in matriks_dict.items():
        if mat:
            valid_mats[nama.upper()] = validasi_matriks_pecahan(mat)

    langkah = []
    # Tokenisasi sederhana: nama matriks (A/B/C/D), ^T, +, -, *, (, )
    tokens = re.findall(r"[A-Da-d]\^T|\)\^T|[A-Da-d]|\+|\-|\*|\(|\)", expr.replace(" ", ""))
    if "".join(tokens) != expr.replace(" ", ""):
        raise ValueError("Ekspresi mengandung karakter/operator yang tidak didukung. Gunakan A, B, C, +, -, *, ^T, dan tanda kurung.")

    # Ubah ke Reverse Polish Notation (Shunting-Yard) agar urutan kurung & perkalian akurat
    precedence = {"+": 1, "-": 1, "*": 2, "^T": 3}
    output_queue = []
    op_stack = []

    for tok in tokens:
        if re.fullmatch(r"[A-Da-d]\^T", tok):
            output_queue.append(tok[0].upper())
            output_queue.append("^T")
        elif tok == ")^T":
            while op_stack and op_stack[-1] != "(":
                output_queue.append(op_stack.pop())
            if not op_stack:
                raise ValueError("Tanda kurung tutup tidak memiliki pasangan kurung buka.")
            op_stack.pop()
            output_queue.append("^T")
        elif re.fullmatch(r"[A-Da-d]", tok):
            output_queue.append(tok.upper())
        elif tok == "(":
            op_stack.append(tok)
        elif tok == ")":
            while op_stack and op_stack[-1] != "(":
                output_queue.append(op_stack.pop())
            if not op_stack:
                raise ValueError("Tanda kurung tutup tidak memiliki pasangan kurung buka.")
            op_stack.pop()
        elif tok in precedence:
            while op_stack and op_stack[-1] != "(" and precedence.get(op_stack[-1], 0) >= precedence[tok]:
                output_queue.append(op_stack.pop())
            op_stack.append(tok)

    while op_stack:
        top = op_stack.pop()
        if top == "(":
            raise ValueError("Tanda kurung buka tidak ditutup.")
        output_queue.append(top)

    eval_stack = []
    matriks_dipakai = []   # nama matriks masukan yang benar-benar dipakai
    daftar_operasi = []    # urutan operasi untuk ringkasan di awal

    for tok in output_queue:
        if tok in valid_mats:
            eval_stack.append((tok, salin_matriks(valid_mats[tok])))
            if tok not in matriks_dipakai:
                matriks_dipakai.append(tok)
        elif tok in ("A", "B", "C", "D"):
            raise ValueError(f"Matriks {tok} dipakai di rumus tetapi belum didefinisikan.")
        elif tok == "^T":
            if not eval_stack:
                raise ValueError("Operator ^T membutuhkan matriks di depannya.")
            nama_m, mat_m = eval_stack.pop()
            res_t = _mat_transpose(mat_m)
            label_baru = f"({nama_m})ᵀ" if len(nama_m) > 1 else f"{nama_m}ᵀ"

            pemetaan = [
                f"[{label_baru}][{j + 1},{i + 1}] = {nama_m}[{i + 1},{j + 1}] = {teks_pecahan(mat_m[i][j])}"
                for j in range(len(mat_m[0])) for i in range(len(mat_m))
            ]
            judul = f"Hitung Transpose: {label_baru}"
            daftar_operasi.append(judul)
            langkah.append({
                "operasi": judul,
                "keterangan": (
                    f"{_teks_matriks(nama_m, mat_m)}\n\n"
                    f"Menukar baris menjadi kolom ({len(mat_m)}×{len(mat_m[0])} → {len(res_t)}×{len(res_t[0])}).\n"
                    "Rumus: Aᵀ[j,i] = A[i,j]\n" + "\n".join(pemetaan)
                ),
                "matriks": ke_float_matriks(res_t),
            })
            eval_stack.append((label_baru, res_t))
        elif tok in ("+", "-", "*"):
            if len(eval_stack) < 2:
                raise ValueError(f"Operator '{tok}' membutuhkan dua matriks.")
            nama_b, mat_b = eval_stack.pop()
            nama_a, mat_a = eval_stack.pop()

            teks_operand = f"{_teks_matriks(nama_a, mat_a)}\n{_teks_matriks(nama_b, mat_b)}\n\n"
            judul = f"Operasi {nama_a} {tok} {nama_b}"

            if tok in ("+", "-"):
                kurang = tok == "-"
                res = _mat_tambah(mat_a, mat_b, kurang=kurang)
                baris_teks = [
                    f"C[{i + 1},{j + 1}] = {teks_pecahan(mat_a[i][j])} {tok} {teks_kurung(mat_b[i][j])} = {teks_pecahan(res[i][j])}"
                    for i in range(len(res)) for j in range(len(res[0]))
                ]
                ket = (
                    teks_operand
                    + f"Ordo sama ({len(mat_a)}×{len(mat_a[0])}), sehingga {'dikurangkan' if kurang else 'dijumlahkan'} "
                    f"elemen seletak. Misal C = {nama_a} {tok} {nama_b}.\n"
                    f"Rumus: C[i,j] = {nama_a}[i,j] {tok} {nama_b}[i,j]\n" + "\n".join(baris_teks)
                )
            else:
                if len(mat_a[0]) != len(mat_b):
                    raise ValueError(
                        f"Kolom matriks kiri ({len(mat_a[0])}) harus sama dengan baris matriks kanan ({len(mat_b)})."
                    )
                res, baris_teks = _kali_dengan_teks(mat_a, mat_b)
                ket = (
                    teks_operand
                    + f"Syarat: kolom {nama_a} ({len(mat_a[0])}) = baris {nama_b} ({len(mat_b)}), sehingga dapat dikalikan. "
                    f"Hasil berukuran {len(mat_a)}×{len(mat_b[0])}. Misal C = {nama_a} * {nama_b}.\n"
                    f"Rumus: C[i,j] = Σ {nama_a}[i,k] · {nama_b}[k,j] (baris ke-i kiri dikali kolom ke-j kanan)\n"
                    + "\n".join(baris_teks)
                    + "\n\n" + _teks_cek_jumlah_kali(mat_a, mat_b, res)
                )

            daftar_operasi.append(judul)
            langkah.append({
                "operasi": judul,
                "keterangan": ket,
                "matriks": ke_float_matriks(res),
            })
            eval_stack.append((f"({nama_a} {tok} {nama_b})", res))

    if len(eval_stack) != 1:
        raise ValueError("Format ekspresi matriks tidak valid.")

    nama_akhir, hasil_akhir = eval_stack[0]

    # ---- Langkah pembuka: ekspresi, matriks masukan, urutan pengerjaan
    teks_masukan = "\n".join(_teks_matriks(f"Matriks {n}", valid_mats[n]) for n in matriks_dipakai)
    teks_urutan = "\n".join(f"{i + 1}. {nama}" for i, nama in enumerate(daftar_operasi)) or "(tidak ada operasi)"
    langkah.insert(0, {
        "operasi": f"Ekspresi & Urutan Pengerjaan: {expr}",
        "keterangan": (
            f"{teks_masukan}\n\n"
            "Urutan pengerjaan (tanda kurung dan transpose lebih dulu, lalu perkalian, lalu penjumlahan/pengurangan):\n"
            f"{teks_urutan}"
        ),
    })

    # ---- Langkah penutup
    langkah.append({
        "operasi": f"Hasil Akhir: {expr}",
        "keterangan": (
            f"Hasil akhir berukuran {len(hasil_akhir)}×{len(hasil_akhir[0])}.\n"
            + _teks_matriks("Hasil", hasil_akhir)
        ),
        "matriks": ke_float_matriks(hasil_akhir),
    })

    return {"hasil": ke_float_matriks(hasil_akhir), "langkah": langkah}