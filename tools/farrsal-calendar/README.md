# Farrsal Calendar dan Radar

Pembaruan server menggunakan Python 3.12 dan Node 22. Hanya workflow di .github/workflows dan folder tools/farrsal-calendar yang dibutuhkan. Tidak ada perintah deploy, unggahan web atau penggunaan Mac untuk operasi harian.

## Operasi

Kalender berjalan pukul 05.17 dan 17.17 WIB. GitHub dapat menunda jadwal. Gunakan FARRSAL_CALENDAR_ENABLED=false untuk menjeda jadwal dan penulisan kalender. Uji manual dengan dry_run aktif terlebih dahulu. Hanya jadwal dan eksekusi manual tanpa dry_run pada branch utama yang dapat menulis. Gunakan TURSO_DATABASE_URL dan TURSO_AUTH_TOKEN khusus database savofinance-raw. Hindari dua workflow menulis kalender yang sama. Radar berjalan pada menit 13 dan 43 setiap jam. Gunakan FARRSAL_RADAR_ENABLED=false untuk menjeda jadwal dan penulisan Radar.

## Pemantauan dan pemulihan

Ringkasan Actions mencatat waktu sukses per sumber. Arsip Turso kalender memakai slot 1 aktif dan slot 2 cadangan. Data dengan hasil baru disimpan bersama data lama yang telah lolos verifikasi. Jendela pembacaan hasil mencakup 70 hari setelah batas arsip 22 Desember 2026. Peristiwa tanpa hasil terverifikasi ditandai dan dicoba lagi dalam jendela itu. Cek ulang bila sumber mengganti format, jadwal, atau merevisi data. Verifikasi historis dan validasi struktur akhir tetap dapat menghentikan impor kalender. Tanggal rilis BEA dan ritel yang sudah lewat perlu diperiksa terhadap hasil aslinya.

Radar menyimpan public dan private di tabel terpisah farrsal_market_v6. Pemeriksaan awal membutuhkan seluruh sumber. Setelah itu kegagalan sebagian sumber mempertahankan observasi sebelumnya dan menandai masalah. Tautan pernyataan FOMC hanya tampil setelah tanggal dan waktu penerbitan terverifikasi. Feed lain masuk antrean tinjauan. Tidak semua konferensi spontan memiliki feed. Jadwal rapat dapat berubah. Emas NBP tersedia dalam PLN per gram dan dikonversi dengan kurs referensi ECB pada tanggal sama. Data CPB bisa direvisi.

Untuk menghentikan penulisan Radar, ubah FARRSAL_RADAR_ENABLED menjadi false dan cek proses yang sedang berjalan. Untuk menghentikan juga pemeriksaan, nonaktifkan kedua workflow. Jangan menimpa tabel bila validasi pembacaan gagal. Simpan cadangan sebelum pemulihan.
