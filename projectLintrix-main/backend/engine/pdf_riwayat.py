"""
Lintrix - Pembuat PDF Riwayat Perhitungan
Memakai library reportlab (pip install reportlab).
"""

import io
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

# ------------------------------------------------------------
# KATEGORI UNTUK FILTER PDF
# key  -> dipakai oleh tombol/pilihan di website
# db   -> nilai kolom "kategori" di tabel riwayat_perhitungan
# ------------------------------------------------------------
KATEGORI_GRUP = {
    "operasi": {"label": "Operasi Matriks", "db": ["Operasi Matriks", "Ekspresi Matriks"]},
    "invers": {"label": "Invers Matriks", "db": ["Invers Matriks"]},
    "obe": {"label": "Operasi Baris Elementer (OBE)", "db": ["OBE Matriks", "OBE Persamaan"]},
    "cramer": {"label": "Metode Cramer", "db": ["Metode Cramer"]},
    "determinan": {"label": "Determinan", "db": ["Determinan"]},
    "transpose": {"label": "Transpose", "db": ["Transpose"]},
}

LOGO_PATH = Path(__file__).resolve().parents[2] / "frontend" / "img" / "logo.png"

# ------------------------------------------------------------
# WARNA
# ------------------------------------------------------------
PRIMARY = colors.HexColor("#2878d8")
DARK = colors.HexColor("#17243a")
MUTED = colors.HexColor("#64748b")
SUCCESS = colors.HexColor("#15966c")
SOFT = colors.HexColor("#eef4fc")
BORDER = colors.HexColor("#dce5f0")

BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]

# ------------------------------------------------------------
# PEMBERSIH TEKS (font bawaan PDF tidak punya simbol seperti ᵀ, ⁻¹)
# ------------------------------------------------------------
GANTI_SIMBOL = {
    "⁻¹": "^-1",
    "⁻": "^-",
    "ᵀ": "^T",
    "≠": "!=",
    "≈": "~",
    "→": "->",
    "←": "<-",
    "−": "-",
    "≤": "<=",
    "≥": ">=",
    "√": "akar",
    "∑": "Sigma",
    "ⁿ": "^n",
    "⁰": "^0",
    "¹": "^1",
    "₁": "1",
    "₂": "2",
    "₃": "3",
    "↔": "<->",
    "Σ": "Sigma",
    "∈": "in",
    "✓": "(sesuai)",
    "✗": "(tidak sesuai)",
    "\u00a0": " ",
}


def _bersih(teks):
    teks = str(teks)
    for lama, baru in GANTI_SIMBOL.items():
        teks = teks.replace(lama, baru)
    return teks.encode("cp1252", "replace").decode("cp1252")


def _p(teks):
    """Teks aman untuk Paragraph reportlab."""
    return escape(_bersih(teks))


def _fmt(nilai):
    """Angka -> pecahan eksak bila memungkinkan."""
    if isinstance(nilai, bool):
        return str(nilai)
    if isinstance(nilai, (int, float)):
        if nilai != nilai or nilai in (float("inf"), float("-inf")):
            return str(nilai)
        pecahan = Fraction(nilai).limit_denominator(10000)
        if abs(float(pecahan) - nilai) < 1e-9:
            if pecahan.denominator == 1:
                return str(pecahan.numerator)
            return f"{pecahan.numerator}/{pecahan.denominator}"
        return f"{nilai:.6g}"
    return _bersih(nilai)


def _p_baris(teks):
    """Seperti _p, tetapi baris baru dan spasi di awal baris dipertahankan di PDF."""
    hasil = []
    for baris in _bersih(teks).split("\n"):
        isi = baris.lstrip(" ")
        indent = len(baris) - len(isi)
        hasil.append("&nbsp;" * indent + escape(isi))
    return "<br/>".join(hasil)


def _ke_matriks(nilai):
    """Ubah data masukan menjadi matriks. Vektor (daftar angka) dijadikan kolom."""
    if _adalah_matriks(nilai):
        return nilai
    if isinstance(nilai, list) and nilai and all(isinstance(x, (int, float, str)) for x in nilai):
        return [[x] for x in nilai]
    return None


def _adalah_matriks(m):
    return (
        isinstance(m, list)
        and len(m) > 0
        and all(isinstance(baris, list) for baris in m)
        and any(len(baris) > 0 for baris in m)
    )


# ------------------------------------------------------------
# STYLE TEKS
# ------------------------------------------------------------
S_JUDUL = ParagraphStyle("judul", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=DARK)
S_SUB = ParagraphStyle("sub", fontName="Helvetica", fontSize=9, leading=13, textColor=MUTED)
S_INFO = ParagraphStyle("info", fontName="Helvetica", fontSize=9, leading=14, textColor=DARK)
S_ENTRI = ParagraphStyle("entri", fontName="Helvetica-Bold", fontSize=11, leading=15, textColor=DARK)
S_HASIL = ParagraphStyle("hasil", fontName="Helvetica-Bold", fontSize=10, leading=14, textColor=SUCCESS)
S_LABEL = ParagraphStyle("label", fontName="Helvetica-Bold", fontSize=8, leading=11, textColor=MUTED)
S_LANGKAH = ParagraphStyle("langkah", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=PRIMARY)
S_KET = ParagraphStyle("ket", fontName="Helvetica", fontSize=8.5, leading=12, textColor=MUTED)
S_KECIL = ParagraphStyle("kecil", fontName="Helvetica", fontSize=9, leading=13, textColor=DARK)
S_TERIMA_KASIH = ParagraphStyle("terimakasih", fontName="Helvetica-Bold", fontSize=34, leading=40,
                                textColor=PRIMARY, alignment=1)
S_PENUTUP = ParagraphStyle("penutup", fontName="Helvetica", fontSize=10, leading=15,
                           textColor=MUTED, alignment=1)


# ------------------------------------------------------------
# TABEL MATRIKS
# ------------------------------------------------------------
def _tabel_matriks(matriks, lebar_maks, bertanda=True):
    baris = [[_fmt(v) for v in r] for r in matriks]
    jumlah_kolom = max(len(r) for r in baris)
    baris = [r + [""] * (jumlah_kolom - len(r)) for r in baris]

    if jumlah_kolom <= 6:
        ukuran = 9.5
    elif jumlah_kolom <= 9:
        ukuran = 8
    else:
        ukuran = 6.5

    lebar_kolom = min(14 * mm, lebar_maks / jumlah_kolom)
    tabel = Table(baris, colWidths=[lebar_kolom] * jumlah_kolom, hAlign="LEFT")
    gaya = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), ukuran),
        ("TEXTCOLOR", (0, 0), (-1, -1), DARK),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ]
    if bertanda:
        gaya += [
            ("LINEBEFORE", (0, 0), (0, -1), 1.2, SUCCESS),
            ("LINEAFTER", (-1, 0), (-1, -1), 1.2, SUCCESS),
        ]
    tabel.setStyle(TableStyle(gaya))
    return tabel


def _bungkus_indent(flowable, kiri=6):
    pembungkus = Table([[flowable]], hAlign="LEFT")
    pembungkus.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), kiri),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return pembungkus


# ------------------------------------------------------------
# CANVAS: NOMOR HALAMAN "X dari Y"
# ------------------------------------------------------------
class _CanvasBernomor(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._halaman_tersimpan = []

    def showPage(self):
        self._halaman_tersimpan.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._halaman_tersimpan)
        for state in self._halaman_tersimpan:
            self.__dict__.update(state)
            self._gambar_footer(total)
            super().showPage()
        super().save()

    def _gambar_footer(self, total):
        lebar, _ = A4
        self.setStrokeColor(BORDER)
        self.setLineWidth(0.6)
        self.line(18 * mm, 14 * mm, lebar - 18 * mm, 14 * mm)
        self.setFont("Helvetica", 8)
        self.setFillColor(MUTED)
        self.drawString(18 * mm, 9.5 * mm, "Lintrix  |  Laporan Riwayat Perhitungan")
        self.drawRightString(lebar - 18 * mm, 9.5 * mm, f"Halaman {self._pageNumber} dari {total}")


# ------------------------------------------------------------
# BAGIAN-BAGIAN LAPORAN
# ------------------------------------------------------------
def _tanggal_indonesia(waktu):
    return f"{waktu.day} {BULAN[waktu.month - 1]} {waktu.year}, {waktu:%H:%M}"


def _bagian_kepala(daftar, label_filter, lebar):
    elemen = []

    judul = [
        Paragraph("Laporan Riwayat Perhitungan", S_JUDUL),
        Paragraph("Lintrix  |  Matrix Learning Workspace  |  STT Pratama Adi", S_SUB),
    ]
    if LOGO_PATH.exists():
        logo = Image(str(LOGO_PATH), width=15 * mm, height=15 * mm)
        kepala = Table([[logo, judul]], colWidths=[20 * mm, lebar - 20 * mm], hAlign="LEFT")
    else:
        kepala = Table([[judul]], colWidths=[lebar], hAlign="LEFT")
    kepala.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    elemen += [kepala, Spacer(1, 6), HRFlowable(width="100%", thickness=1.6, color=PRIMARY), Spacer(1, 10)]

    info = [
        [Paragraph("Dicetak pada", S_LABEL), Paragraph(_p(_tanggal_indonesia(datetime.now())), S_INFO)],
        [Paragraph("Kategori", S_LABEL), Paragraph(_p(label_filter), S_INFO)],
        [Paragraph("Jumlah perhitungan", S_LABEL), Paragraph(f"{len(daftar)} data", S_INFO)],
    ]
    tabel_info = Table(info, colWidths=[38 * mm, lebar - 38 * mm], hAlign="LEFT")
    tabel_info.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SOFT),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elemen += [tabel_info, Spacer(1, 12)]

    # Ringkasan jumlah per kategori
    hitung = {}
    for item in daftar:
        hitung[item["kategori"]] = hitung.get(item["kategori"], 0) + 1
    if len(hitung) > 1:
        baris = [[Paragraph("Kategori", S_LABEL), Paragraph("Jumlah", S_LABEL)]]
        for nama, jml in sorted(hitung.items()):
            baris.append([Paragraph(_p(nama), S_KECIL), Paragraph(str(jml), S_KECIL)])
        ringkas = Table(baris, colWidths=[lebar - 30 * mm, 30 * mm], hAlign="LEFT")
        ringkas.setStyle(TableStyle([
            ("LINEBELOW", (0, 0), (-1, 0), 0.8, PRIMARY),
            ("LINEBELOW", (0, 1), (-1, -1), 0.3, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ]))
        elemen += [Paragraph("Ringkasan per Kategori", S_ENTRI), Spacer(1, 4), ringkas, Spacer(1, 14)]

    return elemen


def _teks_solusi(detail):
    solusi = detail.get("solusi")
    if isinstance(solusi, dict) and solusi:
        return ",  ".join(f"{k} = {_fmt(v)}" for k, v in solusi.items())
    if isinstance(solusi, list) and solusi:
        return ",  ".join(_fmt(v) for v in solusi)
    return ""


def _bagian_soal(detail, lebar):
    """Menampilkan matriks masukan (soal) berdampingan, otomatis turun baris bila penuh."""
    masukan = detail.get("input")
    if not isinstance(masukan, dict) or not masukan:
        return []

    sel_sel = []
    for nama, nilai in masukan.items():
        matriks = _ke_matriks(nilai)
        if matriks is None:
            continue
        tabel = _tabel_matriks(matriks, lebar - 12 * mm)
        lebar_sel = sum(tabel._colWidths) + 10 * mm
        sel_sel.append(([Paragraph(_p(nama), S_LABEL), tabel], lebar_sel))

    if not sel_sel:
        return []

    # susun ke dalam baris-baris sesuai lebar halaman
    barisan, saat_ini, lebar_saat_ini = [], [], 0
    for sel, lebar_sel in sel_sel:
        if saat_ini and lebar_saat_ini + lebar_sel > lebar - 6 * mm:
            barisan.append(saat_ini)
            saat_ini, lebar_saat_ini = [], 0
        saat_ini.append((sel, lebar_sel))
        lebar_saat_ini += lebar_sel
    if saat_ini:
        barisan.append(saat_ini)

    hasil = [Spacer(1, 3), Paragraph("SOAL (DATA MASUKAN)", S_LABEL)]
    for baris in barisan:
        tabel_baris = Table(
            [[sel for sel, _ in baris]],
            colWidths=[lebar_sel for _, lebar_sel in baris],
            hAlign="LEFT",
        )
        tabel_baris.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        hasil.append(tabel_baris)
    return hasil


def _bagian_entri(item, sertakan_langkah, lebar):
    detail = item.get("detail") if isinstance(item.get("detail"), dict) else {}

    # --- Kepala entri: nomor, kategori, waktu ---
    kepala = Table(
        [[
            Paragraph(f"<b>#{item['id']}</b>  |  {_p(item['kategori'])}",
                      ParagraphStyle("k", parent=S_KECIL, textColor=PRIMARY)),
            Paragraph(_p(item["waktu"]),
                      ParagraphStyle("w", parent=S_KECIL, textColor=MUTED, alignment=2)),
        ]],
        colWidths=[lebar * 0.65, lebar * 0.35],
    )
    kepala.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SOFT),
        ("LINEBEFORE", (0, 0), (0, -1), 3, PRIMARY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))

    bagian_atas = [
        kepala,
        Spacer(1, 5),
        Paragraph(_p(item["judul_soal"]), S_ENTRI),
        Paragraph(f"Hasil: {_p(item['ringkasan_hasil'])}", S_HASIL),
    ]

    teks_solusi = _teks_solusi(detail)
    if teks_solusi:
        bagian_atas.append(Paragraph(f"Solusi: {_p(teks_solusi)}", S_KECIL))

    # OBE Persamaan menyimpan matriks_awal & hasil_rref (bukan input & hasil)
    if "input" not in detail and _adalah_matriks(detail.get("matriks_awal")):
        detail = dict(detail, input={"Matriks Augmented": detail["matriks_awal"]})
    if "hasil" not in detail and _adalah_matriks(detail.get("hasil_rref")):
        detail = dict(detail, hasil=detail["hasil_rref"])

    bagian_atas += _bagian_soal(detail, lebar)

    hasil = detail.get("hasil")
    if _adalah_matriks(hasil):
        bagian_atas += [
            Spacer(1, 3),
            Paragraph("MATRIKS HASIL", S_LABEL),
            _bungkus_indent(_tabel_matriks(hasil, lebar - 12 * mm)),
        ]

    elemen = [KeepTogether(bagian_atas)]

    # --- Langkah pengerjaan ---
    langkah = detail.get("langkah")
    if sertakan_langkah and isinstance(langkah, list) and langkah:
        elemen += [Spacer(1, 3), Paragraph("LANGKAH PENGERJAAN", S_LABEL)]
        for no, step in enumerate(langkah, start=1):
            if not isinstance(step, dict):
                elemen.append(Paragraph(f"{no}. {_p(step)}", S_KET))
                continue

            blok = []
            judul_langkah = step.get("operasi") or step.get("judul") or f"Langkah {no}"
            blok.append(Paragraph(f"{no}. {_p(judul_langkah)}", S_LANGKAH))

            keterangan = step.get("keterangan") or step.get("deskripsi")
            if keterangan:
                blok.append(Paragraph(_p_baris(keterangan), S_KET))

            # nilai tunggal tambahan (misal determinan pada Cramer)
            for kunci, nilai in step.items():
                if kunci in ("operasi", "judul", "keterangan", "deskripsi", "matriks"):
                    continue
                if isinstance(nilai, (int, float, str)) and not isinstance(nilai, bool):
                    blok.append(Paragraph(f"{_p(kunci)}: {_p(_fmt(nilai))}", S_KET))

            if _adalah_matriks(step.get("matriks")):
                blok.append(_bungkus_indent(
                    _tabel_matriks(step["matriks"], lebar - 12 * mm, bertanda=False)
                ))
            elemen.append(KeepTogether(blok))

    elemen += [
        Spacer(1, 8),
        HRFlowable(width="100%", thickness=0.4, color=BORDER),
        Spacer(1, 10),
    ]
    return elemen


def _halaman_penutup(lebar, tinggi_tersedia):
    """Halaman terakhir: ucapan Terima Kasih tepat di tengah halaman."""
    isi = []
    if LOGO_PATH.exists():
        logo = Image(str(LOGO_PATH), width=24 * mm, height=24 * mm)
        logo.hAlign = "CENTER"
        isi += [logo, Spacer(1, 16)]
    isi += [
        Paragraph("Terima Kasih", S_TERIMA_KASIH),
        Spacer(1, 10),
        HRFlowable(width=45 * mm, thickness=1.6, color=PRIMARY, hAlign="CENTER"),
        Spacer(1, 10),
        Paragraph("Lintrix  |  Learn - Calculate - Understand", S_PENUTUP),
        Paragraph("Matrix Learning Workspace  |  STT Pratama Adi", S_PENUTUP),
    ]
    tengah = Table([[isi]], colWidths=[lebar], rowHeights=[tinggi_tersedia])
    tengah.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    return [PageBreak(), tengah]


# ------------------------------------------------------------
# FUNGSI UTAMA
# ------------------------------------------------------------
def buat_pdf_riwayat(daftar_riwayat, label_filter="Semua Kategori", sertakan_langkah=True):
    """Mengembalikan isi PDF (bytes)."""
    buffer = io.BytesIO()
    lebar_halaman, tinggi_halaman = A4
    margin = 18 * mm
    lebar = lebar_halaman - 2 * margin

    dokumen = BaseDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=16 * mm,
        bottomMargin=20 * mm,
        title="Laporan Riwayat Perhitungan - Lintrix",
        author="Lintrix",
    )
    frame = Frame(margin, 20 * mm, lebar, tinggi_halaman - 36 * mm, id="utama",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    dokumen.addPageTemplates([PageTemplate(id="halaman", frames=[frame])])

    isi = _bagian_kepala(daftar_riwayat, label_filter, lebar)
    for item in daftar_riwayat:
        isi += _bagian_entri(item, sertakan_langkah, lebar)

    isi += _halaman_penutup(lebar, tinggi_halaman - 40 * mm)

    dokumen.build(isi, canvasmaker=_CanvasBernomor)
    return buffer.getvalue()