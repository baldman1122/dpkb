# CLAUDE.md — Panduan untuk AI Assistant

> File ini berisi konteks dan instruksi bagi AI assistant (Claude atau yang setara) yang bekerja pada repositori proyek **DPKB (Deteksi Plat Kendaraan Bermotor)**.

---

## Gambaran Umum Proyek

DPKB adalah sistem manajemen parkir berbasis **Computer Vision** dan **IoT** yang membaca plat nomor kendaraan secara otomatis menggunakan kamera, lalu mencocokkannya dengan kartu identitas pengendara untuk membuka atau menutup portal parkir.

| Atribut | Detail |
|---------|--------|
| Bahasa utama | Python 3.10/3.11, C (Arduino) |
| Framework CV | Ultralytics YOLOv8, OpenCV, EasyOCR |
| Database | PostgreSQL (produksi), SQLite (pengembangan) |
| Mikrokontroler | Arduino Uno R3 / ESP8266 / ESP32 |
| Protokol IoT | Serial (USB), MQTT (nirkabel) |
| Platform target | Linux (utama), Windows, macOS, Arduino |

---

## Struktur Repositori

```
dpkb_project/
├── cv/
│   ├── models/          # File model YOLO (.pt)
│   ├── utils/           # Fungsi-fungsi pembantu
│   ├── capture.py       # Pengambilan frame dari kamera
│   ├── detector.py      # Deteksi plat dengan YOLO
│   ├── ocr.py           # Pembacaan teks plat (OCR)
│   └── pipeline.py      # Pipeline LPR lengkap
├── iot/
│   └── serial_comm.py   # Komunikasi serial dengan Arduino
├── utils/
│   └── kode_parkir.py   # Generator kode parkir & hash kartu
├── arduino/
│   ├── pintu_masuk.ino
│   └── pintu_keluar.ino
├── logs/                # File log harian (tidak di-commit)
├── data/
│   └── foto/            # Foto kendaraan (tidak di-commit)
├── db.py                # Modul koneksi dan query database
├── main_masuk.py        # Entry point pintu masuk
├── main_keluar.py       # Entry point pintu keluar
├── health_check.py      # Pemantauan kesehatan sistem
├── backup.sh            # Script backup database harian
├── requirements.txt
├── .env                 # Konfigurasi rahasia (TIDAK di-commit)
├── .env.example         # Template .env tanpa nilai sensitif
└── .gitignore
```

---

## Konvensi Kode

### Python

- Gunakan **snake_case** untuk nama variabel, fungsi, dan file.
- Seluruh pesan log, komentar, dan string UI ditulis dalam **Bahasa Indonesia**.
- Semua query database **wajib** menggunakan parameterized query (`%s`). Jangan pernah f-string atau `.format()` untuk query SQL.
- Variabel lingkungan dibaca melalui `python-dotenv` (`os.getenv`), tidak pernah di-hardcode.
- Setiap class yang mengelola resource (kamera, serial port) wajib menyediakan metode `bebaskan()` atau `tutup()`.

### Arduino (C)

- Konstanta pin didefinisikan dengan `#define` di bagian atas file.
- Komunikasi serial menggunakan baudrate **9600**.
- Arduino hanya mengenal dua perintah dari Python: `BUKA` dan `TOLAK`. Validasi ini wajib ada di `loop()`.
- Arduino mengirim event ke Python dalam format: `KARTU:<UID_HEX>` dan `PORTAL_TUTUP`.

---

## Aturan Keamanan (Wajib Dipatuhi)

1. **Tidak boleh ada password, secret key, atau credential di dalam kode sumber.** Semua disimpan di `.env`.
2. **Selalu gunakan parameterized query.** Tidak ada pengecualian.
3. **UID kartu fisik tidak boleh disimpan mentah di database.** Selalu di-hash dengan SHA-256 + SECRET_KEY sebelum disimpan.
4. **File `.env` tidak pernah di-commit ke Git.** Pastikan ada di `.gitignore`.
5. **Log tidak boleh mencantumkan UID kartu lengkap atau nomor plat secara berlebihan.** Tampilkan hanya 8 karakter pertama UID sebagai referensi.
6. **PostgreSQL dikonfigurasi hanya menerima koneksi dari localhost** (`127.0.0.1`). Tidak membuka port ke luar jaringan.

---

## Panduan untuk AI Assistant

### Saat Diminta Menulis Kode Baru

- Ikuti struktur folder yang sudah ada. Jangan membuat file di luar struktur tanpa alasan.
- Semua fungsi database baru ditaruh di `db.py`.
- Semua fungsi terkait kriptografi/token ditaruh di `utils/kode_parkir.py`.
- Kode yang berkaitan dengan kamera ditaruh di `cv/`.
- Kode yang berkaitan dengan Arduino/IoT ditaruh di `iot/`.

### Saat Diminta Memodifikasi Pipeline CV

- Jangan mengubah antarmuka publik `PipelineLPR.ambil_plat_stabil()` tanpa alasan kuat — fungsi ini dipanggil oleh `main_masuk.py` dan `main_keluar.py`.
- Konfidensitas minimum untuk OCR adalah `0.5` (EasyOCR) dan dapat dikonfigurasi via `.env` untuk YOLO (`CONFIDENCE_THRESHOLD`).
- Panjang minimum plat yang valid adalah **5 karakter** (sudah diimplementasikan di pipeline).

### Saat Diminta Memodifikasi Database

- Selalu tambahkan migrasi SQL yang backward-compatible jika memungkinkan.
- Jangan menghapus kolom yang sudah ada tanpa konfirmasi eksplisit dari pengguna.
- Index wajib ada untuk kolom `plat_nomor`, `kode_parkir`, dan `status` pada tabel `sesi_parkir`.

### Saat Debugging Masalah Umum

Rujuk ke tabel troubleshooting di `LPR_Guide.md` Bab 16. Masalah paling sering:

| Gejala | Periksa Pertama |
|--------|-----------------|
| Arduino tidak terdeteksi | Driver CH340/FTDI, izin `dialout` di Linux |
| Plat tidak terbaca | Pencahayaan, sudut kamera, threshold YOLO |
| Database connection error | Status service PostgreSQL, konfigurasi `.env` |
| Kode parkir tidak cocok | Fungsi `bersihkan_plat()` — pastikan format konsisten |

### Hal yang Tidak Boleh Dilakukan AI

- ❌ Menyarankan untuk menyimpan password langsung di kode sumber.
- ❌ Menggunakan string formatting (`f''` atau `.format()`) untuk query SQL.
- ❌ Mengubah baudrate serial tanpa mengubah di kode Arduino sekaligus.
- ❌ Menambahkan dependency baru tanpa memperbarui `requirements.txt`.
- ❌ Menggunakan `gpu=True` pada EasyOCR tanpa konfirmasi ketersediaan GPU.

---

## Environment Variables yang Dibutuhkan

Salin `.env.example` menjadi `.env` dan isi semua nilai berikut sebelum menjalankan sistem:

```ini
DB_HOST=localhost
DB_PORT=5432
DB_NAME=dpkb_db
DB_USER=dpkb_user
DB_PASSWORD=           # Isi dengan password yang kuat
SECRET_KEY=            # Isi dengan string acak 64 karakter
KODE_EXPIRE_MENIT=1440
CONFIDENCE_THRESHOLD=0.6
```

---

## Cara Menjalankan

```bash
# Aktifkan virtual environment
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Cek kesehatan sistem
python health_check.py

# Jalankan pintu masuk
python main_masuk.py

# Jalankan pintu keluar (terminal terpisah)
python main_keluar.py
```

---

## Referensi

- Panduan lengkap: `LPR_Guide.md`
- Spesifikasi teknis: `srs.md`
- Dokumen kebutuhan produk: `prd.md`
- Dokumentasi YOLOv8: https://docs.ultralytics.com
- Dokumentasi EasyOCR: https://github.com/JaidedAI/EasyOCR
- Dokumentasi psycopg2: https://www.psycopg.org/docs/
