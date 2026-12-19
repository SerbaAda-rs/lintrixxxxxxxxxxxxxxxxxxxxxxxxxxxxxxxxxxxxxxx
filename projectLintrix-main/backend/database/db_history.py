import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = (Path("/tmp") / "lintrix_history.db") if os.environ.get("VERCEL") else (Path(__file__).resolve().parent / "history.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS riwayat_perhitungan (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                waktu TEXT NOT NULL,
                kategori TEXT NOT NULL,
                judul_soal TEXT NOT NULL,
                ringkasan_hasil TEXT NOT NULL,
                detail_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def simpan_riwayat(kategori, judul_soal, ringkasan_hasil, detail_dict):
    init_db()
    waktu_sekarang = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO riwayat_perhitungan (waktu, kategori, judul_soal, ringkasan_hasil, detail_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                waktu_sekarang,
                kategori,
                judul_soal,
                ringkasan_hasil,
                json.dumps(detail_dict, ensure_ascii=False),
            ),
        )
        conn.commit()
        return cursor.lastrowid


def _ubah_baris_ke_dict(rows):
    hasil = []
    for row in rows:
        hasil.append({
            "id": row["id"],
            "waktu": row["waktu"],
            "kategori": row["kategori"],
            "judul_soal": row["judul_soal"],
            "ringkasan_hasil": row["ringkasan_hasil"],
            "detail": json.loads(row["detail_json"]),
        })
    return hasil


def ambil_semua_riwayat(limit=30):
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, waktu, kategori, judul_soal, ringkasan_hasil, detail_json
            FROM riwayat_perhitungan
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return _ubah_baris_ke_dict(rows)


def ambil_riwayat_filter(daftar_kategori=None, limit=None):
    """
    Dipakai untuk export PDF.
    daftar_kategori : list nama kategori di database (None = semua kategori)
    limit           : batas jumlah data (None = tanpa batas)
    """
    init_db()
    sql = """
        SELECT id, waktu, kategori, judul_soal, ringkasan_hasil, detail_json
        FROM riwayat_perhitungan
    """
    params = []

    if daftar_kategori:
        tanda = ",".join("?" for _ in daftar_kategori)
        sql += f" WHERE kategori IN ({tanda})"
        params.extend(daftar_kategori)

    sql += " ORDER BY id DESC"

    if limit:
        sql += " LIMIT ?"
        params.append(limit)

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return _ubah_baris_ke_dict(rows)


def hapus_semua_riwayat():
    init_db()
    with get_connection() as conn:
        conn.execute("DELETE FROM riwayat_perhitungan")
        conn.commit()