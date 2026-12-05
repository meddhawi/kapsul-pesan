# Kapsul Pesan

Kapsul Pesan adalah aplikasi untuk menyimpan pesan dan membukanya pada tanggal yang sudah ditentukan. Aplikasi ini dibuat untuk Tugas 1 Implementasi Kriptografi, dengan fitur menambah, membaca, mengubah, dan menghapus data (CRUD) menggunakan Flask dan MySQL.

Isi pesan dienkripsi sebelum disimpan ke MySQL. Enkripsi menggunakan Stream XOR dengan aliran kunci yang dibangkitkan dari HMAC-SHA256. Melalui aplikasi, pengguna bisa menulis pesan, melihat daftar kapsul, mengedit kapsul sebelum dibuka, dan membuka pesan saat tanggalnya tiba. Kapsul juga bisa dihapus jika sudah tidak diperlukan.

Tanggal pembukaan mengikuti waktu Asia/Jakarta (WIB). Aturan kapan pesan boleh dibuka diperiksa oleh aplikasi, sehingga pembatasan ini bukan penguncian waktu secara kriptografis.

## Menjalankan aplikasi yang sudah terpasang

Jika lingkungan proyek sudah disiapkan, masuk ke folder proyek lalu jalankan perintah berikut. Ganti lokasi pada baris pertama sesuai tempat proyek disimpan. Lokasi di bawah ini berasal dari komputer pengembangan sebelumnya.

```bash
cd /Users/medhawi/REPO_DEV/kapsul-pesan
source .venv/bin/activate
docker start kapsul-pesan-mysql
python -m flask --app app run --host 127.0.0.1 --port 5055
```

Setelah server berjalan, buka [Kapsul Pesan di browser](http://127.0.0.1:5055). Langkah ini mengasumsikan `.env` dan container database sudah tersedia. Jika baru pertama kali memasang aplikasi, ikuti bagian instalasi di bawah. Server ini digunakan untuk pengembangan lokal.

## Instalasi dari awal

Siapkan Python 3.11 atau yang lebih baru, serta Docker Compose atau MySQL 8.0. Dari folder proyek, buat lingkungan Python dan pasang dependensi:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Jalankan perintah terakhir dua kali untuk membuat dua nilai acak yang berbeda. Masukkan masing-masing nilai ke `APP_SECRET` dan `ENCRYPTION_KEY` di `.env`. Simpan berkas ini secara privat dan jangan unggah ke repositori. Pesan yang sudah tersimpan membutuhkan kunci enkripsi yang sama untuk dibaca kembali, jadi kunci tersebut tidak boleh diganti begitu saja.

Jika menggunakan Docker Compose, lanjutkan dengan menyiapkan database, mengisi data contoh, dan menjalankan aplikasi:

```bash
docker compose up -d --wait
python -m flask --app app init-db
python -m flask --app app seed-demo
python -m flask --app app run --host 127.0.0.1 --port 5055
```

Pada lingkungan pengembangan sebelumnya, database memakai container `kapsul-pesan-mysql` di port 3308. Jika memakai lingkungan tersebut, cukup jalankan `docker start kapsul-pesan-mysql`. Jangan menjalankan container lama dan Compose bersamaan pada port yang sama.

Jika menggunakan MySQL sendiri, buat database `kapsul_pesan` dengan set karakter `utf8mb4`, berikan hak akses kepada pengguna database aplikasi, lalu sesuaikan variabel `DB_*` di `.env`.

Perintah `init-db` menyiapkan tabel tanpa menghapus data yang sudah ada. Perintah `seed-demo` hanya berjalan jika tabel masih kosong. Data contohnya berupa tiga pesan fiktif yang bisa dibuka pada hari perintah dijalankan, 30 hari kemudian, dan 365 hari kemudian.

## Dump MySQL

Berkas `database/dump.sql` berisi struktur tabel MySQL tanpa data pesan. Data contoh dibuat melalui `seed-demo` agar pesan dienkripsi dengan kunci dari instalasi yang sedang digunakan. Ciphertext, yaitu pesan yang sudah dienkripsi, hanya bisa dibaca kembali dengan kunci yang sesuai.

Jika menggunakan Compose, struktur tabel juga bisa dibuat dengan mengimpor dump berikut sebagai pengganti `init-db`:

```bash
docker compose exec -T -e MYSQL_PWD=kapsul-local-demo db mysql -ukapsul kapsul_pesan < database/dump.sql
python -m flask --app app seed-demo
```

Dump ini ditujukan untuk database kosong. Cadangkan database lama sebelum impor. Untuk membuat cadangan data melalui container lokal yang sudah disiapkan:

```bash
docker exec -e MYSQL_PWD=kapsul-local-demo kapsul-pesan-mysql mysqldump -ukapsul --no-tablespaces --set-gtid-purged=OFF kapsul_pesan > backup-private.sql
```

Simpan cadangan data dan kunci di lokasi privat, bukan repositori tugas. Kredensial database dalam contoh ini hanya untuk lingkungan demo lokal.

## Pengujian

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests/test_crypto.py
```

Tes integrasi memeriksa alur aplikasi dengan MySQL dan hanya boleh dijalankan pada database `kapsul_pesan_test`. Database ini terpisah dari `kapsul_pesan` yang digunakan aplikasi. Siapkan database tes dan hak aksesnya melalui akun administrator MySQL. Jika memakai container lokal di atas, gunakan:

```bash
docker exec -e MYSQL_PWD=kapsul-local-root kapsul-pesan-mysql mysql -uroot -e "CREATE DATABASE IF NOT EXISTS kapsul_pesan_test; GRANT ALL ON kapsul_pesan_test.* TO 'kapsul'@'%';"
RUN_MYSQL_TESTS=1 python -m pytest -q
```

Setiap kasus tes integrasi mengosongkan tabel `capsules` dalam **database tes**. Karena itu, jangan menyimpan data yang masih diperlukan di sana. Penjelasan pengujian tersedia di [panduan aplikasi](docs/PANDUAN.md).

## Memahami kode

Penjelasan cara penggunaan dan enkripsi tersedia di [panduan aplikasi](docs/PANDUAN.md).

Untuk mengikuti alur aplikasi, mulai dari fungsi `create_app()` di `app.py`, lalu baca bagian yang menangani tambah, detail, buka, edit, dan hapus kapsul. Proses enkripsi dan dekripsi ada di `crypto.py`. Saat mengedit kapsul, isi pesan lama tidak ditampilkan di formulir. Jika kolom pesan pengganti dibiarkan kosong, aplikasi tetap menyimpan pesan lama.

- `app.py`: konfigurasi, koneksi MySQL, validasi, rute CRUD, pengaturan waktu, dan CLI.
- `crypto.py`: pembentukan aliran kunci, XOR, autentikasi, dan dekripsi.
- `templates/`: halaman koleksi, formulir, detail, konfirmasi hapus, dan error.
- `static/`: CSS responsif dan JavaScript pencegah submit ganda.
- `database/`: schema dan dump struktur.
- `tests/`: uji kriptografi dan CRUD dengan MySQL sungguhan.

## Batas penggunaan

Aplikasi ini dibuat untuk pembelajaran dan digunakan oleh satu pengguna lokal tanpa fitur login. Jalankan di localhost dan gunakan pesan fiktif untuk percobaan. Stream XOR berbasis HMAC-SHA256 di proyek ini bukan cipher produksi yang sudah diaudit dan bukan one-time pad.

Pembatasan tanggal merupakan aturan aplikasi. Pemilik kunci atau administrator masih dapat mengakses atau mengubah data di luar antarmuka aplikasi. Judul, kategori, dan jadwal juga tidak dienkripsi. Tag integritas, yang digunakan untuk mendeteksi perubahan data, hanya melindungi ciphertext dan nonce (nilai acak yang dibuat setiap kali pesan dienkripsi), bukan metadata tersebut.

## Pengumpulan

Berkas untuk pengumpulan mencakup kode aplikasi, `database/dump.sql`, README, dan panduan aplikasi. Berkas `.env`, folder `.venv`, cache, dan cadangan privat tidak ikut diunggah.

Repositori proyek tersedia di [Kapsul Pesan](https://github.com/meddhawi/kapsul-pesan). Akses dari akun dosen dan pengumpulan tautannya belum diverifikasi. Tenggat yang tercatat adalah 6 Desember 2026, sedangkan jamnya belum dikonfirmasi.

## Panduan lengkap

Lihat [Panduan Kapsul Pesan](docs/PANDUAN.md) untuk instalasi, langkah CRUD, ilustrasi alur, penjelasan XOR, dan pemecahan masalah. Panduan sudah dilengkapi 10 screenshot asli demonstrasi CRUD pada 5 Desember 2026.

## Lingkungan pengambilan screenshot

Skrip berikut disediakan untuk macOS/Linux. Pastikan `.venv` memakai Python 3.11+ dan OrbStack/Docker berjalan. Skrip setup memasang dependensi, membuat `.env` hanya jika belum ada, dan menyiapkan MySQL terpisah pada port 3309 dengan database `kapsul_pesan_test`.

```bash
bash scripts/setup-screenshot.sh
bash scripts/test-screenshot.sh
bash scripts/run-screenshot.sh
```

Jalankan ketiga skrip secara berurutan. Lanjutkan ke skrip berikutnya setelah langkah sebelumnya berhasil. Setelah server berjalan, buka [aplikasi untuk screenshot](http://127.0.0.1:5056) dan buat kapsul berisi pesan fiktif.

Skrip tes mengosongkan tabel pada database tes, jadi jalankan sebelum membuat data untuk screenshot. Jika perlu mengulang tes, hentikan server terlebih dahulu. Ketiga skrip ini tidak memakai database utama `kapsul_pesan`. Kredensial pada Compose khusus screenshot hanya digunakan untuk demo lokal.

Untuk menghentikan database screenshot tanpa menghapus volumenya:

```bash
docker compose -p kapsul-screenshot -f compose.screenshot.yaml stop
```
