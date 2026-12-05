# Panduan Kapsul Pesan

Panduan instalasi, penggunaan, dan penjelasan implementasi untuk **Tugas Sesi 6: Implementasi Kriptografi**.

## 1. Tujuan aplikasi

Kapsul Pesan menyimpan catatan yang dapat dibuka mulai tanggal tertentu. Aplikasi menggunakan Python dan Flask untuk menangani formulir serta MySQL untuk menyimpan data. Isi pesan dienkripsi sebelum disimpan, lalu didekripsi ketika kapsul dibuka. Pengguna dapat menambah, membaca, mengubah, dan menghapus data; keempat operasi ini disebut CRUD.

Enkripsi menggunakan Stream XOR: setiap byte pesan dipadukan dengan byte aliran kunci melalui operasi XOR. HMAC-SHA256 membentuk aliran kunci tersebut. Tanggal pembukaan diperiksa oleh aplikasi, bukan oleh mekanisme penguncian waktu secara kriptografis.

Panduan ini disusun dari kode proyek dan dilengkapi screenshot asli pengujian browser pada 5 Desember 2026. Diagram menjelaskan kode; screenshot pada bagian 10 memperlihatkan demonstrasi CRUD menggunakan data fiktif.

## 2. Persiapan

Siapkan Git, Python 3.11 atau lebih baru, serta Docker dengan Docker Compose. MySQL 8.0 yang sudah terpasang juga dapat digunakan sebagai alternatif Docker. Pastikan layanan Docker berjalan sebelum menjalankan perintah Compose.

Unduh kode melalui terminal:

```bash
git clone https://github.com/meddhawi/kapsul-pesan.git
cd kapsul-pesan
```

Seluruh perintah berikut dijalankan dari direktori proyek. Jika kode sudah tersedia, cukup masuk ke direktori tersebut. Lokasinya tidak harus sama dengan komputer pembuat aplikasi.

### Lingkungan Python

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Pada Windows, gunakan `.\.venv\Scripts\python.exe` sebagai pengganti `python` dalam perintah selanjutnya. Jika `.env` sudah ada, pertahankan berkas tersebut; jangan menimpanya dengan template karena kunci lama diperlukan untuk membaca pesan lama.

### Konfigurasi aplikasi

Buka `.env` di editor lokal. Isi `APP_SECRET` dan `ENCRYPTION_KEY` menggunakan dua nilai acak yang berbeda. Jalankan perintah berikut dua kali, lalu salin masing-masing hasil ke variabel yang sesuai:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Hasilnya adalah 64 karakter heksadesimal yang mewakili 32 byte. Jangan menyertakan nilai tersebut dalam screenshot, laporan, atau repositori. `APP_SECRET` digunakan untuk sesi Flask, sedangkan `ENCRYPTION_KEY` digunakan untuk enkripsi pesan.

| Variabel | Penggunaan |
|---|---|
| `DB_HOST` | Alamat MySQL; instalasi Compose memakai `127.0.0.1` |
| `DB_PORT` | Port MySQL dari komputer; Compose memakai `3308` |
| `DB_USER` | Pengguna database; Compose memakai `kapsul` |
| `DB_PASSWORD` | Kata sandi pengguna database, sesuaikan dengan instalasi |
| `DB_NAME` | Database aplikasi, yaitu `kapsul_pesan` |
| `APP_SECRET` | Rahasia untuk sesi aplikasi |
| `ENCRYPTION_KEY` | Kunci untuk enkripsi dan dekripsi pesan |

Kredensial contoh Compose hanya ditujukan untuk lingkungan demo lokal. Nilai konfigurasi lokal tidak perlu dicetak saat memeriksa masalah koneksi.

## 3. Menyiapkan database dan menjalankan aplikasi

Untuk instalasi baru dengan Compose:

```bash
docker compose up -d --wait
python -m flask --app app init-db
python -m flask --app app seed-demo
python -m flask --app app run --host 127.0.0.1 --port 5055
```

Buka **http://127.0.0.1:5055**. Biarkan terminal server tetap berjalan. Untuk menghentikan server, tekan Ctrl+C. Untuk menjalankannya lagi, aktifkan lingkungan Python dan ulangi perintah `flask ... run`.

`init-db` membuat tabel jika belum ada dan mempertahankan data lama. `seed-demo` hanya dapat dijalankan pada tabel kosong. Perintah ini membuat tiga pesan fiktif: satu dapat dibuka hari ini, satu 30 hari lagi, dan satu 365 hari lagi. Tanggal mengikuti WIB pada saat perintah dijalankan.

Jika sudah memiliki container lama bernama `kapsul-pesan-mysql`, gunakan `docker start kapsul-pesan-mysql`. Jangan menjalankan container lama dan Compose bersamaan jika keduanya memakai port 3308.

Untuk MySQL yang dipasang sendiri, buat database `kapsul_pesan` dengan karakter `utf8mb4`, siapkan pengguna yang memiliki hak pada database tersebut, lalu sesuaikan `DB_*`. Setelah itu jalankan `init-db` dan perintah server seperti di atas.

### Mengimpor dump sebagai alternatif init-db

Berkas `database/dump.sql` berisi struktur tabel, tanpa isi pesan. Impor hanya ke database kosong. Untuk macOS/Linux dengan Compose:

```bash
docker compose exec -T -e MYSQL_PWD=kapsul-local-demo db mysql -ukapsul kapsul_pesan < database/dump.sql
python -m flask --app app seed-demo
```

Windows PowerShell dapat menggunakan:

```powershell
Get-Content -Raw database/dump.sql | docker compose exec -T -e MYSQL_PWD=kapsul-local-demo db mysql -ukapsul kapsul_pesan
.\.venv\Scripts\python.exe -m flask --app app seed-demo
```

Kata sandi pada contoh adalah kredensial demo publik di Compose. Untuk instalasi sendiri, gunakan kredensial instalasi tersebut. Pilih impor dump atau `init-db` untuk persiapan tabel; impor dump setelah tabel dibuat dapat menghasilkan kesalahan tabel sudah ada. Jangan menghapus database berisi data untuk mengatasi kesalahan tersebut.

## 4. Menggunakan aplikasi

### Menambah kapsul — Create

1. Pada halaman daftar, pilih **Tulis kapsul baru**.
2. Isi judul, pilih kategori Harapan, Prediksi, atau Pengingat.
3. Tentukan tanggal pembukaan. Pilih hari ini untuk demonstrasi membaca pesan tanpa menunggu.
4. Tulis pesan fiktif, misalnya “Semoga persiapan UAS berjalan lancar.”
5. Tekan **Simpan kapsul**. Aplikasi mengarahkan pengguna ke detail kapsul.

Judul harus berisi 1–120 karakter. Pesan wajib diisi dan dibatasi 4.000 karakter atau 16.000 byte UTF-8. Pesan yang hanya berisi spasi ditolak. Isi pesan dienkripsi sebelum perintah INSERT dikirim ke MySQL.

### Melihat dan membuka kapsul — Read

Halaman daftar menampilkan kapsul beserta statusnya. Pilih kapsul untuk melihat detail.

| Status | Kondisi dan tindakan |
|---|---|
| Tersegel | Tanggal pembukaan belum tiba; isi pesan belum ditampilkan |
| Siap dibuka | Tanggal sudah tiba, tetapi pengguna belum membuka kapsul |
| Sudah dibuka | Pengguna telah membuka kapsul; pesan dapat ditampilkan kembali |

Untuk kapsul siap dibuka, tekan **Buka kapsul**. Server memeriksa tanggal WIB dan integritas data, lalu melakukan dekripsi. Tanggal berlaku mulai pukul 00.00 WIB. Membuka halaman detail saja tidak otomatis membuka kapsul.

Panel **Lihat data terenkripsi** menampilkan ciphertext, nonce, dan tag integritas. Ketiganya bukan kunci rahasia. Bandingkan ciphertext dengan pesan yang ditulis untuk menjelaskan bahwa database tidak menyimpan isi pesan dalam bentuk aslinya.

### Mengubah kapsul — Update

1. Pilih kapsul yang belum pernah dibuka.
2. Tekan **Ubah kapsul**.
3. Ubah judul, kategori, atau tanggal sesuai kebutuhan.
4. Kosongkan pesan pengganti untuk mempertahankan pesan lama, atau isi pesan baru untuk menggantinya.
5. Tekan **Simpan perubahan**.

Pesan lama tidak ditampilkan pada formulir edit. Jika pesan diganti, aplikasi mengenkripsinya kembali dengan nonce baru. Jika pesan pengganti kosong, ciphertext lama dipertahankan. Kapsul yang sudah dibuka tidak dapat diedit. Untuk demonstrasi lengkap, lakukan edit sebelum membuka kapsul.

### Menghapus kapsul — Delete

1. Buka detail kapsul fiktif yang akan dihapus.
2. Pilih **Hapus kapsul**.
3. Periksa halaman konfirmasi, lalu lanjutkan penghapusan jika kapsul yang dipilih benar.
4. Pastikan kapsul tidak lagi muncul pada daftar.

Penghapusan menghapus baris dari database. Aplikasi tidak menyediakan tempat sampah atau fitur pemulihan. Gunakan data fiktif saat demonstrasi.

## 5. Hubungan CRUD dengan kode

| Operasi | Rute | Proses |
|---|---|---|
| Create | `/kapsul/baru` | Validasi, enkripsi, lalu INSERT |
| Read | `/` dan `/kapsul/<id>` | SELECT daftar/detail; pesan ditampilkan setelah dibuka |
| Buka | `/kapsul/<id>/buka` | Periksa tanggal dan tag, dekripsi, catat `opened_at` |
| Update | `/kapsul/<id>/edit` | Enkripsi pengganti jika ada, lalu UPDATE |
| Delete | `/kapsul/<id>/hapus` | Konfirmasi, lalu DELETE |

Rute perubahan data memakai POST dan token CSRF untuk memeriksa kesesuaian formulir dengan sesi. Kueri menggunakan parameter terpisah dari teks SQL. Template melakukan escaping agar isi pesan tidak langsung dianggap sebagai kode HTML.

```mermaid
flowchart TD
    A[Formulir kapsul] --> B{Input valid?}
    B -->|Tidak| C[Tampilkan kesalahan]
    B -->|Ya| D[Enkripsi isi pesan]
    D --> E[(MySQL)]
    E --> F{Tanggal terpenuhi?}
    F -->|Tidak| G[Tampilkan status tersegel]
    F -->|Ya, pengguna membuka| H[Periksa tag dan dekripsi]
    H --> I[Tampilkan pesan]
```

## 6. Penjelasan Stream XOR

Plaintext adalah pesan asli. Ciphertext adalah hasil enkripsi. Keystream merupakan aliran byte kunci dengan panjang yang sama seperti pesan. Untuk setiap byte, berlaku:

```text
ciphertext[i] = plaintext[i] XOR keystream[i]
plaintext[i]  = ciphertext[i] XOR keystream[i]
```

XOR dapat membalik hasilnya karena `(a XOR b) XOR b = a`. Contoh materi kuliah yang juga digunakan dalam tes:

| Posisi | Pesan | Byte pesan | Aliran | Byte aliran | Hasil XOR |
|---|---|---:|---|---:|---:|
| 1 | H | 72 | X | 88 | 16 |
| 2 | E | 69 | M | 77 | 8 |
| 3 | L | 76 | C | 67 | 15 |
| 4 | L | 76 | K | 75 | 7 |
| 5 | O | 79 | L | 76 | 3 |

Aplikasi tidak menggunakan teks `XMCKL` sebagai kunci tetap. `crypto.py` membentuk aliran melalui HMAC-SHA256 dari kunci 32 byte, nonce acak 16 byte, dan counter. Setiap blok berisi 32 byte; blok digabung lalu dipotong sesuai panjang pesan UTF-8.

```text
blok = HMAC-SHA256(kunci, "kapsul-stream-v1" || nonce || counter)
ciphertext = XOR(pesan_UTF8, aliran_kunci)
tag = HMAC-SHA256(kunci, "kapsul-tag-v1" || nonce || ciphertext)
```

Counter dikodekan sebagai bilangan 64-bit big-endian. Nonce adalah nilai acak baru pada setiap enkripsi agar pesan yang sama tidak selalu menghasilkan ciphertext yang sama. Saat dekripsi, nonce yang tersimpan memungkinkan pembentukan kembali aliran yang sama.

Ciphertext dikodekan ke Base64 untuk penyimpanan teks. **Base64 bukan proses enkripsi.** Tag HMAC diperiksa sebelum dekripsi; perubahan ciphertext/nonce/tag atau penggunaan kunci salah ditolak. Label yang berbeda memisahkan pembentukan aliran dan tag.

## 7. Data yang disimpan

| Kolom | Isi |
|---|---|
| `id` | Identitas kapsul |
| `title`, `category` | Judul dan kategori dalam teks biasa |
| `unlock_date` | Tanggal pembukaan |
| `ciphertext` | Pesan terenkripsi dalam Base64 |
| `nonce` | Nilai acak enkripsi dalam hex |
| `auth_tag` | Tag HMAC-SHA256 dalam hex |
| `opened_at` | Waktu pembukaan pertama, kosong sebelum dibuka |
| `created_at`, `updated_at` | Waktu pembuatan dan perubahan |

Kunci enkripsi disimpan pada konfigurasi lokal, bukan pada tabel kapsul. Dump ciphertext saja tidak cukup untuk memulihkan pesan tanpa kunci yang sesuai. Simpan cadangan data dan kunci secara privat jika ingin mempertahankan pesan.

## 8. Pengujian dan skenario demonstrasi

Pasang dependensi pengembangan pada lingkungan Python yang sama:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/test_crypto.py
```

Tes integrasi hanya boleh memakai `kapsul_pesan_test`, karena tabel pada database tes dikosongkan pada setiap kasus. Untuk Compose, siapkan database tes:

```bash
docker compose exec -e MYSQL_PWD=kapsul-local-root db mysql -uroot -e "CREATE DATABASE IF NOT EXISTS kapsul_pesan_test; GRANT ALL ON kapsul_pesan_test.* TO 'kapsul'@'%';"
RUN_MYSQL_TESTS=1 .venv/bin/python -m pytest -q
```

Windows PowerShell:

```powershell
$env:RUN_MYSQL_TESTS = "1"
.\.venv\Scripts\python.exe -m pytest -q
Remove-Item Env:RUN_MYSQL_TESTS
```

Berdasarkan pengujian yang tercatat pada 4 Desember 2026, 13 tes lulus. Tes meliputi vektor XOR, pemulihan pesan UTF-8, nonce baru, penolakan modifikasi/kunci salah, CRUD MySQL, batas tanggal, CSRF, validasi, dan edit tanpa pesan pengganti. Pada sesi pengambilan screenshot 5 Desember, sembilan tes unit berhasil dijalankan ulang; CRUD juga diperiksa melalui browser. Empat tes integrasi otomatis tidak dijalankan ulang agar data tes yang ada tetap dipertahankan.

Urutan demonstrasi yang disarankan:

1. Buat kapsul fiktif dengan tanggal besok dan tunjukkan status tersegel.
2. Buka panel data terenkripsi, jelaskan perbedaan ciphertext dan plaintext.
3. Edit pesan dan ubah tanggal menjadi hari ini; tunjukkan bahwa pesan lama tidak terisi di formulir.
4. Buka kapsul dan cocokkan hasilnya dengan pesan pengganti.
5. Hapus kapsul fiktif tersebut, lalu periksa daftar.

## 9. Mengatasi kendala

| Gejala | Pemeriksaan dan tindakan |
|---|---|
| Python pada `.venv` tidak ditemukan | Buat lingkungan virtual di komputer ini; jangan mengandalkan `.venv` dari komputer lain |
| Paket Flask tidak ditemukan | Pasang requirements melalui Python lingkungan virtual; periksa koneksi jika unduhan gagal |
| Docker tidak dapat terhubung | Jalankan aplikasi/layanan Docker, lalu ulangi perintah Compose |
| Port 3308 sudah dipakai | Periksa container lama; gunakan satu layanan atau sesuaikan port Compose dan `DB_PORT` |
| Database tidak dapat diakses | Cocokkan host, port, nama database, serta kredensial tanpa mencetak rahasia |
| Konfigurasi kunci tidak valid | Pastikan dua rahasia terisi; `ENCRYPTION_KEY` harus 64 karakter hex |
| Tabel sudah ada saat impor | Dump ditujukan untuk database kosong; jangan ulangi impor pada tabel yang sudah dibuat |
| Seed ditolak | Tabel sudah berisi data; tidak perlu menjalankan seed lagi |
| Pesan gagal diverifikasi | Periksa apakah kunci asli masih digunakan dan paket data tidak berubah |
| Formulir kedaluwarsa | Muat ulang halaman, lalu isi kembali formulir |
| Kapsul belum bisa dibuka | Periksa tanggal pembukaan berdasarkan WIB |
| Edit ditolak | Kapsul sudah dibuka dan memang tidak boleh diedit |

## 10. Screenshot pengujian aplikasi

Pengujian browser dilakukan pada server lokal port 5056 yang disiapkan untuk kapsul_pesan_test. Kapsul demo dibuat, diedit, dibuka, lalu dihapus. Kapsul yang sudah ada dipertahankan. Sembilan tes unit kriptografi lulus pada sesi ini; tes integrasi otomatis tidak dijalankan ulang.

### Daftar sebelum demonstrasi

Daftar awal berisi satu kapsul dari pengujian sebelumnya. Kapsul tersebut tidak diubah dalam demonstrasi ini.

![Daftar sebelum demonstrasi](images/01-daftar.jpg)

### Mengisi kapsul baru

Judul, kategori, tanggal 6 Desember 2026, dan pesan fiktif diisi melalui formulir. Screenshot menunjukkan kondisi sebelum tombol Simpan kapsul ditekan.

![Mengisi kapsul baru](images/02-tambah.jpg)

### Hasil penyimpanan dan status tersegel

Setelah disimpan, aplikasi menampilkan notifikasi berhasil. Tanggal pembukaan belum tiba sehingga tombol pembukaan tidak aktif dan isi pesan tidak ditampilkan.

![Hasil penyimpanan dan status tersegel](images/03-tersegel.jpg)

### Memeriksa data terenkripsi

Panel menampilkan ciphertext dalam Base64, nonce, dan tag integritas. Isi pesan asli tidak muncul pada halaman tersegel. Kunci rahasia tidak ditampilkan.

![Memeriksa data terenkripsi](images/04-ciphertext.jpg)

### Memeriksa formulir edit

Judul dan tanggal lama terisi, tetapi kolom pesan pengganti kosong. Kondisi ini menunjukkan bahwa isi pesan lama tidak ditampilkan kembali dalam formulir.

![Memeriksa formulir edit](images/05-edit-kosong.jpg)

### Mengganti pesan dan tanggal

Tanggal diubah menjadi 5 Desember 2026. Pesan pengganti berbunyi “Catatan diperbarui: pelajari kembali Stream XOR dan siapkan demonstrasi CRUD.” Screenshot diambil sebelum perubahan disimpan.

![Mengganti pesan dan tanggal](images/06-edit-terisi.jpg)

### Hasil perubahan kapsul

Notifikasi menyatakan kapsul berhasil diperbarui. Status menjadi Siap dibuka karena tanggal sudah terpenuhi; pesan belum langsung ditampilkan sebelum pengguna menekan Buka kapsul.

![Hasil perubahan kapsul](images/07-siap-dibuka.jpg)

### Membaca hasil dekripsi

Sesudah tombol Buka kapsul ditekan, teks yang ditampilkan sesuai dengan pesan pengganti. Status berubah menjadi Sudah dibuka dan tautan edit tidak lagi tersedia.

![Membaca hasil dekripsi](images/08-hasil-dekripsi.jpg)

### Konfirmasi penghapusan

Halaman konfirmasi menyebut judul kapsul yang akan dihapus. Pada tahap screenshot ini, kapsul belum dihapus. Penghapusan kemudian dilanjutkan hanya untuk kapsul demo yang baru dibuat.

![Konfirmasi penghapusan](images/09-konfirmasi-hapus.jpg)

### Daftar setelah penghapusan

Notifikasi Kapsul telah dihapus muncul. Daftar kembali berisi satu kapsul yang sudah ada sebelumnya; Catatan persiapan UAS tidak lagi muncul. Ini menjadi hasil akhir demonstrasi CRUD.

![Daftar setelah penghapusan](images/10-setelah-hapus.jpg)

## 11. Batasan dan berkas pengumpulan

Aplikasi ini merupakan tugas edukasi lokal untuk satu pengguna tanpa login. Konstruksi Stream XOR berbasis HMAC-SHA256 ini bukan cipher produksi yang telah diaudit. Judul, kategori, dan jadwal tidak dienkripsi. Tag melindungi nonce dan ciphertext, bukan metadata. Pemilik kunci dapat mendekripsi pesan di luar aplikasi; administrator juga dapat mengubah tanggal. Karena itu, fitur jadwal bukan time-lock kriptografi.

Sertakan kode, template, aset statis, requirements, `.env.example`, Compose, `database/dump.sql`, README, dan panduan ini pada repositori pengumpulan. Jangan sertakan `.env`, `.venv`, cache, atau cadangan privat. Pastikan dosen dapat mengakses tautan repositori. Publikasi dan pengumpulan tautan merupakan langkah terpisah; panduan ini tidak menyatakan bahwa tugas sudah dikumpulkan.
