"""Parser persamaan linear dan konversi ke matriks augmented.

Mendukung:
- 2x + 3y = 19
- -x + 2.5y = 7
- 2*x + 3*y = 19
- 2 buku - 3 pensil = 5
- buku + pensil + penghapus = 14
- 2buku + 3pensil = 20
- 2x + y = x + 5

Tidak mendukung persamaan nonlinier:
- x^2 + y = 10
- x*y + z = 5
"""

import math
import re
from fractions import Fraction

from .obe_elemen import (
    EPSILON,
    jalankan_obe,
    ke_float_matriks,
    ke_pecahan,
    teks_baris,
    teks_kurung,
    teks_pecahan,
)


# Format angka desimal dan nama variabel.
POLA_ANGKA = r"(?:\d+(?:\.\d*)?|\.\d+)"
POLA_VARIABEL = r"[a-zA-Z_][a-zA-Z0-9_]*"

POLA_SUKU_VARIABEL = re.compile(
    rf"(?:(?P<koefisien>{POLA_ANGKA})\*?)?"
    rf"(?P<variabel>{POLA_VARIABEL})\Z"
)

POLA_KONSTANTA = re.compile(
    rf"{POLA_ANGKA}\Z"
)


def parse_ekspresi(teks):
    """Mengubah ekspresi linear menjadi koefisien dan konstanta."""

    if not isinstance(teks, str):
        raise ValueError("Ekspresi harus berupa teks.")

    # Hilangkan spasi agar format '2 buku' dan '2buku'
    # dapat diproses dengan cara yang sama.
    teks = re.sub(r"\s+", "", teks)

    if not teks:
        raise ValueError("Ekspresi tidak boleh kosong.")

    hasil = {}
    konstanta = 0.0

    posisi = 0
    jumlah_suku = 0

    while posisi < len(teks):

        # Membaca tanda positif atau negatif.
        tanda = 1

        if teks[posisi] in "+-":

            tanda = -1 if teks[posisi] == "-" else 1
            posisi += 1

        elif jumlah_suku > 0:

            raise ValueError(
                "Operator '+' atau '-' diperlukan sebelum bagian: "
                f"{teks[posisi:]}"
            )

        # Mengambil satu suku sampai operator berikutnya.
        awal = posisi

        while (
            posisi < len(teks)
            and teks[posisi] not in "+-"
        ):
            posisi += 1

        suku = teks[awal:posisi]

        if not suku:
            raise ValueError(
                "Ditemukan suku kosong atau operator yang tidak berurutan."
            )

        # Pangkat tidak termasuk persamaan linear.
        if "^" in suku:

            raise ValueError(
                f"Suku '{suku}' mengandung pangkat. "
                "Persamaan nonlinier tidak dapat diselesaikan dengan OBE."
            )

        # Tanda kurung belum didukung.
        if "(" in suku or ")" in suku:

            raise ValueError(
                "Tanda kurung belum didukung oleh parser OBE linear."
            )

        # Memeriksa suku yang mengandung variabel.
        cocok_variabel = POLA_SUKU_VARIABEL.fullmatch(suku)

        if cocok_variabel:

            koefisien_teks = cocok_variabel.group("koefisien")
            variabel = cocok_variabel.group("variabel")

            koefisien = (
                float(koefisien_teks)
                if koefisien_teks
                else 1.0
            )

            nilai = tanda * koefisien

            if not math.isfinite(nilai):

                raise ValueError(
                    "Koefisien harus berupa angka yang terbatas."
                )

            hasil[variabel] = (
                hasil.get(variabel, 0.0) + nilai
            )

            if not math.isfinite(hasil[variabel]):

                raise ValueError(
                    "Nilai koefisien terlalu besar."
                )

        # Memeriksa konstanta.
        elif POLA_KONSTANTA.fullmatch(suku):

            nilai = tanda * float(suku)

            if not math.isfinite(nilai):

                raise ValueError(
                    "Konstanta harus berupa angka yang terbatas."
                )

            konstanta += nilai

            if not math.isfinite(konstanta):

                raise ValueError(
                    "Nilai konstanta terlalu besar."
                )

        else:

            # Mendeteksi perkalian antarvariabel.
            if re.search(
                rf"{POLA_VARIABEL}\*{POLA_VARIABEL}",
                suku
            ):

                raise ValueError(
                    f"Suku '{suku}' mengandung perkalian antarvariabel. "
                    "Persamaan nonlinier tidak dapat diselesaikan dengan OBE."
                )

            raise ValueError(
                f"Format suku '{suku}' tidak valid. "
                "Contoh format yang benar: "
                "2x, 2*x, 2 buku, atau buku."
            )

        jumlah_suku += 1

    return hasil, konstanta


def buat_matriks_dari_persamaan(
    daftar_persamaan,
    jumlah_variabel=None
):
    """Mengubah daftar persamaan menjadi matriks augmented."""

    if (
        not isinstance(daftar_persamaan, (list, tuple))
        or not daftar_persamaan
    ):

        raise ValueError(
            "Masukkan minimal satu persamaan."
        )

    persamaan_terurai = []

    # Menggunakan list agar urutan variabel mengikuti
    # kemunculan pertama dalam input pengguna.
    semua_variabel = []

    for nomor, teks in enumerate(
        daftar_persamaan,
        start=1
    ):

        if not isinstance(teks, str):

            raise ValueError(
                f"Persamaan {nomor} harus berupa teks."
            )

        if teks.count("=") != 1:

            raise ValueError(
                f"Persamaan {nomor} harus memiliki tepat satu tanda '='."
            )

        kiri_teks, kanan_teks = teks.split("=")

        if not kiri_teks.strip() or not kanan_teks.strip():

            raise ValueError(
                f"Persamaan {nomor} memiliki ruas yang kosong."
            )

        kiri = parse_ekspresi(kiri_teks)
        kanan = parse_ekspresi(kanan_teks)

        # Mengumpulkan variabel dari kedua ruas.
        for variabel in list(kiri[0]) + list(kanan[0]):

            if variabel not in semua_variabel:
                semua_variabel.append(variabel)

        persamaan_terurai.append((kiri, kanan))

    variabel = semua_variabel

    if not variabel:

        raise ValueError(
            "Tidak ditemukan variabel dalam persamaan."
        )

    if jumlah_variabel is not None:

        if (
            not isinstance(jumlah_variabel, int)
            or isinstance(jumlah_variabel, bool)
            or jumlah_variabel < 1
        ):

            raise ValueError(
                "Jumlah variabel harus berupa bilangan bulat positif."
            )

        if len(variabel) != jumlah_variabel:

            raise ValueError(
                f"Jumlah variabel terdeteksi {len(variabel)}, "
                f"bukan {jumlah_variabel}."
            )

    matriks = []

    for kiri, kanan in persamaan_terurai:

        koef_kiri, konst_kiri = kiri
        koef_kanan, konst_kanan = kanan

        # Memindahkan seluruh variabel ke ruas kiri.
        baris = [
            koef_kiri.get(v, 0.0) - koef_kanan.get(v, 0.0)
            for v in variabel
        ]

        # Memindahkan konstanta ke ruas kanan.
        baris.append(
            konst_kanan - konst_kiri
        )

        if not all(
            math.isfinite(nilai)
            for nilai in baris
        ):

            raise ValueError(
                "Hasil konversi persamaan menghasilkan angka tidak valid."
            )

        matriks.append(baris)

    return matriks, variabel


def _teks_persamaan_baku(baris, variabel):
    """Satu baris matriks augmented -> teks persamaan, misal: 2x + (-3)y = 5."""
    suku = " + ".join(f"{teks_kurung(baris[j])}{variabel[j]}" for j in range(len(variabel)))
    return f"{suku} = {teks_pecahan(baris[-1])}"


def _teks_parametrik(A, pivot_kolom, variabel, variabel_bebas_idx):
    """Bentuk solusi umum untuk sistem dengan banyak solusi."""
    baris_teks = []
    for row_index, col in enumerate(pivot_kolom):
        konstanta = A[row_index][-1]
        teks = f"{variabel[col]} = {teks_pecahan(konstanta)}"
        for f in variabel_bebas_idx:
            koef = A[row_index][f]
            if koef == 0:
                continue
            tanda = "-" if koef > 0 else "+"
            teks += f" {tanda} {teks_kurung(abs(koef))}·{variabel[f]}"
        baris_teks.append(teks)
    for f in variabel_bebas_idx:
        baris_teks.append(f"{variabel[f]} = bebas (boleh bernilai bilangan real apa saja)")
    return baris_teks


def _teks_substitusi(M, variabel, nilai):
    """Substitusi nilai variabel ke setiap persamaan baku. Mengembalikan (daftar_teks, semua_benar)."""
    n_var = len(variabel)
    hasil = []
    semua_benar = True
    for i, baris in enumerate(M):
        suku = " + ".join(f"({teks_kurung(baris[j])} × {teks_kurung(nilai[j])})" for j in range(n_var))
        nilai_suku = [baris[j] * nilai[j] for j in range(n_var)]
        total = sum(nilai_suku, Fraction(0))
        benar = total == baris[-1]
        semua_benar = semua_benar and benar
        rincian = " + ".join(teks_kurung(v) for v in nilai_suku)
        hasil.append(
            f"Persamaan {i + 1}: {suku} = {rincian} = {teks_pecahan(total)}"
            f"  (ruas kanan = {teks_pecahan(baris[-1])}, {'sesuai' if benar else 'TIDAK sesuai'})"
        )
    return hasil, semua_benar


def selesaikan_persamaan(daftar_persamaan):
    """Menyelesaikan sistem persamaan linear dengan OBE (pecahan eksak + langkah rinci)."""

    matriks_float, variabel = buat_matriks_dari_persamaan(daftar_persamaan)

    # Pembulatan 9 desimal membuang noise float (misal 0.3 - 0.1) sebelum dijadikan pecahan eksak.
    M = [[ke_pecahan(round(x, 9)) for x in baris] for baris in matriks_float]
    A = [baris[:] for baris in M]

    jumlah_variabel = len(variabel)
    jumlah_persamaan = len(M)

    # ---------------------------------------------------------------- LANGKAH 1
    teks_awal = [f"Persamaan {i + 1}: {teks.strip()}" for i, teks in enumerate(daftar_persamaan)]
    teks_baku = [f"Persamaan {i + 1}: {_teks_persamaan_baku(baris, variabel)}" for i, baris in enumerate(M)]
    langkah = [{
        "operasi": "Susun Persamaan Menjadi Matriks Augmented",
        "keterangan": (
            "Persamaan yang diberikan:\n" + "\n".join(teks_awal) + "\n\n"
            f"Variabel: {', '.join(variabel)}.\n"
            "Semua suku variabel dipindah ke ruas kiri dan konstanta ke ruas kanan, sehingga bentuk bakunya:\n"
            + "\n".join(teks_baku) + "\n\n"
            f"Setiap baris matriks adalah satu persamaan; {jumlah_variabel} kolom pertama adalah koefisien "
            f"({', '.join(variabel)}) dan kolom terakhir adalah konstanta ruas kanan."
        ),
        "matriks": ke_float_matriks(M),
    }]

    # ---------------------------------------------------------------- LANGKAH OBE
    pivot_kolom_semua, langkah_obe = jalankan_obe(A)
    langkah.extend(langkah_obe)

    langkah.append({
        "operasi": "Hasil Akhir RREF",
        "keterangan": (
            "Seluruh kolom sudah diproses; matriks augmented berada dalam bentuk RREF.\n"
            f"Kolom pivot: {', '.join(str(c + 1) for c in pivot_kolom_semua) or '-'}."
        ),
        "matriks": ke_float_matriks(A),
    })

    # ---------------------------------------------------------------- ANALISIS
    kontradiksi_baris = None
    for nomor, baris in enumerate(A, start=1):
        if all(x == 0 for x in baris[:jumlah_variabel]) and baris[-1] != 0:
            kontradiksi_baris = (nomor, baris[-1])
            break

    if kontradiksi_baris is not None:
        status = "tidak_ada_solusi"
        solusi = {}
        variabel_bebas = []
        nomor, nilai = kontradiksi_baris
        langkah.append({
            "operasi": "Kesimpulan: Tidak Ada Solusi",
            "keterangan": (
                f"Baris {nomor} pada RREF berbentuk [ 0, 0, ..., 0 | {teks_pecahan(nilai)} ], artinya:\n"
                f"0 = {teks_pecahan(nilai)}, padahal {teks_pecahan(nilai)} ≠ 0.\n"
                "Terjadi kontradiksi, sehingga sistem persamaan tidak memiliki solusi."
            ),
        })
    else:
        pivot_kolom = [c for c in pivot_kolom_semua if c < jumlah_variabel]

        if len(pivot_kolom) == jumlah_variabel:
            status = "solusi_tunggal"
            nilai_pecahan = [Fraction(0)] * jumlah_variabel
            for row_index, col in enumerate(pivot_kolom):
                nilai_pecahan[col] = A[row_index][-1]
            solusi = {variabel[c]: float(nilai_pecahan[c]) for c in range(jumlah_variabel)}
            variabel_bebas = []

            baca = "\n".join(f"{variabel[c]} = {teks_pecahan(nilai_pecahan[c])}" for c in range(jumlah_variabel))
            langkah.append({
                "operasi": "Kesimpulan: Solusi Tunggal",
                "keterangan": (
                    f"Setiap variabel memiliki pivot ({jumlah_variabel} pivot untuk {jumlah_variabel} variabel), "
                    "sehingga nilai variabel dapat dibaca langsung dari kolom terakhir RREF:\n" + baca
                ),
            })

            baris_cek, benar = _teks_substitusi(M, variabel, nilai_pecahan)
            langkah.append({
                "operasi": "Verifikasi: Substitusi Solusi ke Setiap Persamaan",
                "keterangan": (
                    "Pembuktian: solusi disubstitusikan kembali ke setiap persamaan.\n"
                    + "\n".join(baris_cek)
                    + f"\nPemeriksaan: {'semua persamaan terpenuhi.' if benar else 'ada persamaan yang tidak terpenuhi.'}"
                ),
            })
        else:
            status = "banyak_solusi"
            solusi = {}
            bebas_idx = [c for c in range(jumlah_variabel) if c not in pivot_kolom]
            variabel_bebas = [variabel[c] for c in bebas_idx]

            parametrik = _teks_parametrik(A, pivot_kolom, variabel, bebas_idx)
            langkah.append({
                "operasi": "Kesimpulan: Banyak Solusi",
                "keterangan": (
                    f"Jumlah pivot ({len(pivot_kolom)}) lebih sedikit daripada jumlah variabel ({jumlah_variabel}), "
                    "sehingga ada variabel bebas dan solusinya tak hingga banyak.\n"
                    f"Variabel bebas: {', '.join(variabel_bebas)}.\n"
                    "Solusi umum:\n" + "\n".join(parametrik)
                ),
            })

            # Pembuktian: semua variabel bebas diberi nilai 1, lalu dicek ke persamaan semula
            nilai_contoh = [Fraction(0)] * jumlah_variabel
            for c in bebas_idx:
                nilai_contoh[c] = Fraction(1)
            for row_index, col in enumerate(pivot_kolom):
                nilai_contoh[col] = A[row_index][-1] - sum(
                    (A[row_index][f] * nilai_contoh[f] for f in bebas_idx), Fraction(0)
                )
            baris_cek, benar = _teks_substitusi(M, variabel, nilai_contoh)
            daftar_nilai = ", ".join(f"{variabel[c]} = {teks_pecahan(nilai_contoh[c])}" for c in range(jumlah_variabel))
            langkah.append({
                "operasi": "Verifikasi: Contoh Solusi (Variabel Bebas = 1)",
                "keterangan": (
                    f"Contoh solusi: {daftar_nilai}\n"
                    "Pembuktian: contoh ini disubstitusikan ke setiap persamaan.\n"
                    + "\n".join(baris_cek)
                    + f"\nPemeriksaan: {'semua persamaan terpenuhi.' if benar else 'ada persamaan yang tidak terpenuhi.'}"
                ),
            })

    return {
        "variabel": variabel,
        "matriks_awal": ke_float_matriks(M),
        "hasil_rref": ke_float_matriks(A),
        "status": status,
        "solusi": solusi,
        "variabel_bebas": variabel_bebas,
        "langkah": langkah,
    }