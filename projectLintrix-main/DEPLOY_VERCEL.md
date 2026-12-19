# Deploy Lintrix ke Vercel

## Struktur dan perubahan

- `app.py` di root adalah entry point Flask yang dikenali Vercel.
- `public/static/` berisi salinan CSS, JavaScript, dan gambar untuk CDN Vercel.
- `frontend/index.html` tetap menjadi HTML utama.
- `backend/` dan modul perhitungan dipertahankan.
- `requirements.txt` memasang Flask dan ReportLab (dipakai untuk ekspor PDF).

## Deploy

1. Ekstrak ZIP ini.
2. Upload seluruh ISI folder ke root repository GitHub (jangan upload folder pembungkus).
3. Commit dan push ke branch yang terhubung dengan Vercel.
4. Di Vercel, Root Directory `./`, Framework Preset `Other` atau deteksi otomatis.
5. Kosongkan Build Command dan Output Directory; gunakan Install Command default.
6. Redeploy.

Flask di Vercel dikenali melalui `app.py` root. Aset statis disajikan dari `public/`.

## Tes setelah deploy

- `/` : halaman Lintrix
- `/static/css/style.css` : CSS (harus tampil sebagai teks CSS)
- `/static/js/app.js` : JavaScript (harus tampil sebagai teks JS)
- `/api/health` : status backend JSON
- Coba satu operasi matriks, lalu ekspor PDF.

## Catatan database

Pada Vercel, SQLite diarahkan ke `/tmp` agar endpoint tidak gagal karena filesystem aplikasi tidak dapat dipakai sebagai penyimpanan tulis permanen. `/tmp` bersifat sementara dan tidak dijamin bertahan antar-instance/deployment. Riwayat permanen memerlukan database eksternal (misalnya PostgreSQL/Supabase). Database lokal saat dijalankan di komputer tetap menggunakan `backend/database/history.db`.
