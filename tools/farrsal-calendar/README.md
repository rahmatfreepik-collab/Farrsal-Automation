# Farrsal Calendar dan Radar

Pembaruan server menggunakan Python 3.12 dan Node 22. Hanya workflow di .github/workflows dan folder tools/farrsal-calendar yang dibutuhkan. Tidak ada perintah deploy, unggahan web atau penggunaan Mac untuk operasi harian.

## Sebelum aktivasi

Gunakan repo terpisah tanpa koneksi deployment web, atau pastikan integrasi build semua branch sudah terputus. Untuk repo terpisah, nonaktifkan workflow kalender lama tepat sebelum beralih agar dua penulis tidak berebut tabel. Pertahankan tabel farrsal_calendar_v1 yang sudah terisi. Jangan salin isi repo web lama ke produksi.

1. Jalankan kedua workflow secara manual dengan dry_run aktif. Branch calendar/** juga menjalankan pemeriksaan tanpa akses ke secret. Periksa kedua log, 14 kategori mendatang, hasil rilis, tanggal observasi terakhir dan status sumber. Jika ada kegagalan, periksa sumber dahulu.
2. Uji penulisan di salinan database staging dengan struktur yang sama. Setel TURSO_DATABASE_URL dan TURSO_AUTH_TOKEN di Actions secrets. Token terbatas pada database yang diperlukan. Pastikan URL Turso untuk Radar berbentuk libsql://nama.turso.io tanpa path.
3. Variabel Actions FARRSAL_SYNC_ENABLED harus bernilai true untuk menulis. Jalankan masing-masing workflow manual dengan dry_run dimatikan di branch default. Setelah tes staging, matikan variabel sebelum mengganti target. Aktifkan penulisan produksi hanya sesudah memeriksa hasil uji dan memastikan tidak ada penulis lama. Periksa log readback dan tampilan publik.
4. Jadwal kalender 05.17 dan 17.17 WIB. Radar setiap jam pada menit 13 dan 43. GitHub dapat menjalankan jadwal terlambat. Periksa penggunaan dan aturan inaktivitas GitHub, terutama untuk repo publik. Jika jadwal lama masih diperlukan selama pengujian, uji di repo terpisah.

## Pemantauan dan pemulihan

Ringkasan Actions mencatat waktu sukses per sumber. Arsip Turso kalender memakai slot 1 aktif dan slot 2 cadangan. Data dengan hasil baru disimpan bersama data lama yang telah lolos verifikasi. Jendela pembacaan hasil mencakup 70 hari setelah batas arsip 22 Desember 2026. Peristiwa tanpa hasil terverifikasi ditandai dan dicoba lagi dalam jendela itu. Cek ulang bila sumber mengganti format, jadwal, atau merevisi data. Verifikasi historis dan validasi struktur akhir tetap dapat menghentikan impor kalender. Tanggal rilis BEA dan ritel yang sudah lewat perlu diperiksa terhadap hasil aslinya.

Radar menyimpan public dan private di tabel terpisah farrsal_market_v6. Pemeriksaan awal membutuhkan seluruh sumber. Setelah itu kegagalan sebagian sumber mempertahankan observasi sebelumnya dan menandai masalah. Tautan pernyataan FOMC hanya tampil setelah tanggal dan waktu penerbitan terverifikasi. Feed lain masuk antrean tinjauan. Tidak semua konferensi spontan memiliki feed. Jadwal rapat dapat berubah. Emas NBP tersedia dalam PLN per gram dan dikonversi dengan kurs referensi ECB pada tanggal sama. Data CPB bisa direvisi.

Untuk menghentikan penulisan, ubah FARRSAL_SYNC_ENABLED menjadi false dan cek proses yang sedang berjalan. Untuk menghentikan juga pemeriksaan, nonaktifkan kedua workflow. Jangan menimpa tabel bila validasi pembacaan gagal. Simpan cadangan sebelum pemulihan.
