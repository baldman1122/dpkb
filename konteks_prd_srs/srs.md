# SRS — Software Requirements Specification
## DPKB: Deteksi Plat Kendaraan Bermotor

| Atribut | Nilai |
|---------|-------|
| Versi Dokumen | 1.0 |
| Status | Draft |
| Tanggal | 2025 |
| Penulis | Tim Pengembang DPKB |

---

## 1. Pendahuluan

### 1.1 Tujuan Dokumen

Dokumen ini mendefinisikan persyaratan perangkat lunak untuk sistem **DPKB (Deteksi Plat Kendaraan Bermotor)** — sistem manajemen parkir yang menggabungkan Computer Vision dan IoT untuk mendeteksi plat nomor kendaraan secara otomatis dan mengontrol akses portal parkir.

### 1.2 Ruang Lingkup

Sistem DPKB mencakup:
- Modul Computer Vision untuk mendeteksi dan membaca plat nomor kendaraan secara real-time.
- Modul IoT untuk membaca kartu identitas (RFID/NFC) dan mengontrol portal parkir (servo/relay).
- Modul Database untuk menyimpan dan mengelola data sesi parkir.
- Modul Keamanan untuk memastikan integritas data dan keamanan sistem.
- Program utama untuk pintu masuk dan pintu keluar yang mengintegrasikan semua modul.

Sistem ini **tidak mencakup** antarmuka pengguna berbasis web atau mobile, sistem pembayaran, atau integrasi dengan sistem manajemen gedung pihak ketiga (dapat dikembangkan sebagai fitur lanjutan).

### 1.3 Definisi dan Akronim

| Istilah | Definisi |
|---------|----------|
| DPKB | Deteksi Plat Kendaraan Bermotor |
| LPR | License Plate Recognition |
| CV | Computer Vision |
| IoT | Internet of Things |
| YOLO | You Only Look Once — arsitektur model deteksi objek |
| OCR | Optical Character Recognition |
| RFID | Radio Frequency Identification |
| NFC | Near Field Communication |
| RTSP | Real Time Streaming Protocol |
| MQTT | Message Queuing Telemetry Transport |
| GPIO | General Purpose Input/Output |
| JWT | JSON Web Token |
| UID | Unique Identifier (identifikasi unik kartu RFID/NFC) |

---

## 2. Deskripsi Sistem

### 2.1 Perspektif Sistem

DPKB adalah sistem embedded yang berjalan secara mandiri di lokasi parkir. Sistem terdiri dari dua unit independen (pintu masuk dan pintu keluar) yang berbagi satu database terpusat. Tidak diperlukan koneksi internet untuk operasi normal.

```
[Kendaraan Datang]
      │
      ▼
[Kamera Masuk] → [Modul CV] → [Deteksi Plat]
                                     │
[Kartu RFID] → [Arduino Masuk] ──────┘
                                     │
                               [Cocokkan Data]
                                     │
                              [Database Lokal]
                                     │
                        ┌────────────┘
                        ▼
                  [Buka Portal]
                        │
                        ▼
              [Simpan Sesi Parkir]
```

### 2.2 Fungsi Utama Sistem

1. **Deteksi Plat Real-time** — Membaca plat nomor kendaraan dari frame video menggunakan YOLOv8 + OCR.
2. **Manajemen Sesi Parkir** — Membuat, menyimpan, dan menutup sesi parkir dengan kode unik.
3. **Verifikasi Ganda** — Memvalidasi kecocokan antara kartu identitas dan plat nomor kendaraan saat keluar.
4. **Kontrol Portal** — Mengirim perintah buka/tutup ke perangkat keras melalui komunikasi serial atau MQTT.
5. **Pencatatan Log** — Mencatat semua kejadian akses untuk audit dan debugging.

### 2.3 Karakteristik Pengguna

| Pengguna | Deskripsi | Interaksi dengan Sistem |
|----------|-----------|------------------------|
| Pengendara | Pengguna parkir | Menempelkan kartu, kendaraan terbaca otomatis |
| Operator Parkir | Petugas yang memantau sistem | Memantau log, menangani kegagalan manual |
| Administrator | Teknisi IT yang mengelola sistem | Konfigurasi, pemeliharaan, troubleshooting |

---

## 3. Persyaratan Fungsional

### 3.1 Modul Computer Vision (CV)

#### RF-CV-01: Pengambilan Frame dari Kamera
- Sistem **harus** dapat mengambil frame dari kamera USB (webcam) dengan indeks numerik.
- Sistem **harus** dapat mengambil frame dari kamera IP melalui URL RTSP.
- Resolusi minimum yang didukung: **720p (1280×720)**. Resolusi yang direkomendasikan: **1080p (1920×1080)**.
- Frame rate pengambilan: minimal **15 fps** agar pembacaan plat stabil.

#### RF-CV-02: Deteksi Plat dengan YOLO
- Sistem **harus** mendeteksi posisi plat nomor dalam frame menggunakan model YOLOv8.
- Sistem **harus** mendukung model pre-trained maupun model hasil fine-tuning.
- Threshold confidence deteksi dapat dikonfigurasi melalui environment variable `CONFIDENCE_THRESHOLD` (default: 0.6).
- Sistem **harus** mengekstrak area plat (crop) dari frame dan memberikan padding 5 piksel di setiap sisi.

#### RF-CV-03: Pembacaan Teks Plat (OCR)
- Sistem **harus** menggunakan EasyOCR sebagai engine OCR utama.
- Sistem **harus** melakukan pre-processing gambar sebelum OCR: konversi grayscale, resize ke tinggi 80px, binarisasi Otsu.
- Karakter yang diizinkan: huruf A–Z dan angka 0–9 (alfanumerik plat Indonesia).
- Sistem **harus** membuang semua karakter selain alfanumerik dari hasil OCR.
- Hanya hasil OCR dengan confidence ≥ 0.5 per token yang digunakan.

#### RF-CV-04: Stabilisasi Pembacaan Plat
- Sistem **harus** membaca plat selama durasi yang dapat dikonfigurasi (default: 3 detik) dan mengumpulkan semua hasil.
- Sistem **harus** memilih teks plat yang paling sering muncul sebagai hasil final (majority vote).
- Sistem **hanya** menerima plat dengan panjang minimum **5 karakter**.
- Sistem **harus** mengembalikan `None` jika jumlah kemunculan hasil terpilih kurang dari `minimal_cocok` (default: 5).

### 3.2 Modul IoT dan Komunikasi Serial

#### RF-IOT-01: Pembacaan Kartu RFID/NFC
- Sistem **harus** membaca UID kartu RFID melalui modul RC522 yang terhubung ke Arduino.
- Sistem **harus** mendukung kartu RFID (13.56 MHz) dan NFC (termasuk KTP elektronik Indonesia) melalui ACR122U pada implementasi nyata.
- Arduino **harus** mengirim event ke Python dalam format: `KARTU:<UID_HEX>` (huruf kapital, tanpa spasi).

#### RF-IOT-02: Komunikasi Serial Python ↔ Arduino
- Sistem **harus** berkomunikasi melalui port serial dengan baudrate 9600.
- Sistem **harus** membaca data dari Arduino menggunakan thread daemon terpisah (non-blocking).
- Python **harus** dapat mengirim perintah `BUKA` dan `TOLAK` ke Arduino.
- Sistem **harus** menyediakan callback yang dapat dikonfigurasi untuk event penerimaan kartu.

#### RF-IOT-03: Kontrol Portal
- Saat menerima perintah `BUKA`, Arduino **harus** menggerakkan servo ke 90° (buka), menyalakan LED Hijau, dan mematikan LED Merah.
- Portal **harus** menutup otomatis setelah **5 detik** (dapat dikonfigurasi di kode Arduino).
- Saat portal menutup, Arduino **harus** mengirim event `PORTAL_TUTUP` ke Python.
- Saat menerima perintah `TOLAK`, Arduino **harus** membunyikan buzzer 3× pendek.

#### RF-IOT-04: Deteksi Port Otomatis
- Sistem **harus** mencoba mendeteksi port Arduino secara otomatis berdasarkan deskripsi port yang mengandung kata `Arduino` atau `ttyACM`.
- Sistem **harus** keluar dengan pesan error yang informatif jika Arduino tidak ditemukan.

### 3.3 Modul Database

#### RF-DB-01: Penyimpanan Sesi Masuk
- Sistem **harus** menyimpan data berikut saat kendaraan masuk: nomor plat, kode parkir (hash unik), hash UID kartu, waktu masuk, dan path foto.
- Kode parkir **harus** unik (UNIQUE constraint di database).

#### RF-DB-02: Pencarian Sesi Aktif
- Sistem **harus** dapat mencari sesi parkir aktif berdasarkan kode parkir atau hash UID kartu.
- Hanya sesi dengan status `aktif` yang dikembalikan.

#### RF-DB-03: Penutupan Sesi Keluar
- Saat kendaraan keluar berhasil, sistem **harus** mengupdate: status menjadi `selesai`, waktu keluar, dan path foto keluar.

#### RF-DB-04: Pencatatan Log Akses
- Setiap percobaan akses (berhasil maupun gagal) **harus** dicatat ke tabel `log_akses` dengan: jenis akses (masuk/keluar), status berhasil/gagal, keterangan, waktu, plat yang terbaca, dan hash kartu.

### 3.4 Modul Keamanan

#### RF-SEC-01: Pengelolaan Kredensial
- Semua password, secret key, dan konfigurasi sensitif **harus** disimpan di file `.env`.
- Aplikasi **harus** memuat konfigurasi menggunakan `python-dotenv`.
- File `.env` **tidak boleh** di-commit ke repositori Git.

#### RF-SEC-02: Keamanan Database
- Semua query database **harus** menggunakan parameterized query (psycopg2 `%s`).
- Koneksi database **harus** menggunakan `sslmode='require'`.
- PostgreSQL **harus** dikonfigurasi hanya menerima koneksi dari `127.0.0.1`.

#### RF-SEC-03: Proteksi Data Kartu
- UID kartu fisik **tidak boleh** disimpan mentah di database.
- UID **harus** di-hash menggunakan SHA-256 dengan SECRET_KEY sebagai salt sebelum disimpan.

#### RF-SEC-04: Keamanan Kode Parkir
- Kode parkir **harus** dibangkitkan menggunakan `secrets.token_hex(16)` (generator kriptografis acak).
- Kode parkir tidak boleh dapat diprediksi atau di-enumerate.

### 3.5 Logika Alur Masuk dan Keluar

#### RF-FLOW-01: Alur Kendaraan Masuk
1. Event kartu terdeteksi dari Arduino.
2. Sistem memulai pembacaan plat selama 4 detik.
3. Jika plat tidak terbaca → kirim `TOLAK`, catat log, selesai.
4. Jika plat terbaca → bangkitkan kode parkir, buat hash kartu, simpan sesi, kirim `BUKA`.
5. Catat log keberhasilan.

#### RF-FLOW-02: Alur Kendaraan Keluar
1. Event kartu terdeteksi dari Arduino.
2. Sistem mencari sesi aktif berdasarkan hash kartu di database.
3. Jika tidak ada sesi aktif → kirim `TOLAK`, catat log, selesai.
4. Sistem memulai pembacaan plat selama 4 detik.
5. Sistem membandingkan plat dari kamera dengan plat di database.
6. Jika tidak cocok → kirim `TOLAK`, catat log, selesai.
7. Jika cocok → tutup sesi, simpan foto keluar, kirim `BUKA`.
8. Catat log keberhasilan.

---

## 4. Persyaratan Non-Fungsional

### 4.1 Performa

| Metrik | Target |
|--------|--------|
| Waktu deteksi plat per frame | < 200ms pada CPU |
| Waktu total proses masuk (kartu terdeteksi → portal buka) | < 10 detik |
| Waktu total proses keluar | < 10 detik |
| Akurasi pembacaan plat (kondisi normal) | ≥ 85% |
| Uptime sistem | ≥ 99% (≤ 87.6 jam downtime per tahun) |

### 4.2 Keandalan

- Sistem **harus** berjalan secara terus-menerus tanpa restart manual.
- Sistem **harus** dikonfigurasi sebagai layanan systemd (Linux) atau Task Scheduler (Windows) dengan opsi restart otomatis saat gagal.
- Sistem **harus** tetap berfungsi saat koneksi internet terputus.
- Saat terjadi kegagalan database, sistem **harus** mencatat error di log dan memberikan respons penolakan yang aman (fail-safe: tutup portal).

### 4.3 Keamanan

- Tidak ada data sensitif yang tersimpan dalam kode sumber atau repositori.
- Semua data kartu disimpan dalam bentuk hash yang tidak reversibel.
- Firewall aktif, hanya port SSH yang terbuka ke luar (untuk akses administrator).
- Log dirotasi harian dan tidak menyimpan data sensitif secara lengkap.

### 4.4 Portabilitas

- Sistem **harus** berjalan di Linux (Ubuntu 20.04+), Windows 10+, dan macOS 12+.
- Kode Python **harus** kompatibel dengan Python 3.10 dan 3.11.
- Kode Arduino **harus** berjalan di Arduino Uno R3, ESP8266, dan ESP32.
- Deteksi port serial **harus** otomatis dan tidak memerlukan konfigurasi manual.

### 4.5 Pemeliharaan

- Setiap modul harus memiliki tanggung jawab tunggal (single responsibility).
- Semua konfigurasi yang mungkin berubah harus dapat diubah melalui `.env` tanpa mengubah kode.
- Backup database dijadwalkan otomatis harian dan menyimpan riwayat 30 hari.
- Log sistem dirotasi harian dan hanya menyimpan data yang diperlukan untuk debugging.

---

## 5. Persyaratan Antarmuka

### 5.1 Antarmuka Perangkat Keras

| Antarmuka | Spesifikasi |
|-----------|-------------|
| Kamera (miniatur) | USB Video Class (UVC), OpenCV compatible, min. 720p |
| Kamera (produksi) | IP Camera dengan RTSP stream, min. 1080p, tahan cuaca IP66 |
| Komunikasi Arduino | USB Serial, baudrate 9600, 8N1 |
| Komunikasi nirkabel | MQTT over TCP port 1883 (local broker) |
| Modul RFID (miniatur) | SPI, pin 9/10/11/12/13 pada Arduino Uno |
| Modul NFC (produksi) | USB HID (ACR122U) atau GPIO |

### 5.2 Antarmuka Perangkat Lunak

| Komponen | Versi | Keterangan |
|----------|-------|-----------|
| Python | 3.10 / 3.11 | Bahasa utama backend |
| Ultralytics YOLOv8 | 8.2.0 | Deteksi objek |
| OpenCV | 4.9.0.80 | Pemrosesan gambar |
| EasyOCR | 1.7.1 | Pembacaan teks |
| psycopg2-binary | 2.9.9 | Koneksi PostgreSQL |
| PySerial | 3.5 | Komunikasi serial |
| python-dotenv | 1.0.1 | Manajemen .env |
| paho-mqtt | 1.6+ | Komunikasi MQTT (opsional) |
| PostgreSQL | 14+ | Database produksi |
| Arduino IDE | 2.x | Pengembangan firmware |

### 5.3 Antarmuka Komunikasi

#### Format Pesan Serial (Python → Arduino)
```
BUKA\n
TOLAK\n
```

#### Format Pesan Serial (Arduino → Python)
```
SIAP\n
KARTU:<UID_HEX_KAPITAL>\n
PORTAL_TUTUP\n
```

#### Format Topik MQTT (Opsional, Nirkabel)
```
portal/masuk/perintah    → BUKA / TOLAK
portal/keluar/perintah   → BUKA / TOLAK
portal/masuk/event       → KARTU:<UID>
portal/keluar/event      → KARTU:<UID>
```

---

## 6. Batasan Desain

1. Sistem tidak memiliki antarmuka grafis (GUI). Semua interaksi melalui terminal dan LED/buzzer fisik.
2. Satu instans sistem hanya mengelola satu lokasi parkir. Multi-lokasi memerlukan pengembangan lanjutan dengan database terpusat.
3. Model YOLO untuk deteksi plat Indonesia tidak tersedia secara resmi dari Ultralytics — diperlukan model komunitas atau fine-tuning.
4. EasyOCR tanpa GPU (CPU-only) memiliki latensi lebih tinggi (~500ms–1s per frame). Dapat diterima karena sistem mengambil rata-rata dari banyak frame.
5. Arduino Uno tidak mendukung komunikasi nirkabel secara native. Untuk WiFi, gunakan ESP8266/ESP32.

---

## 7. Atribut Kualitas

### 7.1 Ketersediaan (Availability)
Sistem harus tetap beroperasi meski tidak ada koneksi internet. Database lokal adalah satu-satunya dependency kritis.

### 7.2 Keamanan (Security)
Semua data yang disimpan mengikuti prinsip least privilege dan data minimization. UID kartu tidak dapat dikembalikan ke nilai aslinya dari hash yang tersimpan.

### 7.3 Kemampuan Pemulihan (Recoverability)
Sistem dapat dipulihkan dari backup database SQL. Seluruh konfigurasi tersimpan di `.env` yang dapat direplikasi. Foto kendaraan tersimpan di filesystem lokal.

### 7.4 Kemampuan Uji (Testability)
Setiap modul (CV, IoT, database) dapat diuji secara terpisah tanpa memerlukan semua komponen aktif. Lihat panduan pengujian di Bab 14 `LPR_Guide.md`.

---

## 8. Matriks Persyaratan

| ID | Deskripsi | Modul | Prioritas | Status |
|----|-----------|-------|-----------|--------|
| RF-CV-01 | Pengambilan frame USB/RTSP | cv/capture.py | Wajib | Selesai |
| RF-CV-02 | Deteksi plat dengan YOLO | cv/detector.py | Wajib | Selesai |
| RF-CV-03 | Pembacaan teks OCR | cv/ocr.py | Wajib | Selesai |
| RF-CV-04 | Stabilisasi pembacaan | cv/pipeline.py | Wajib | Selesai |
| RF-IOT-01 | Pembacaan kartu RFID/NFC | arduino/*.ino | Wajib | Selesai |
| RF-IOT-02 | Komunikasi serial Python↔Arduino | iot/serial_comm.py | Wajib | Selesai |
| RF-IOT-03 | Kontrol portal | arduino/*.ino | Wajib | Selesai |
| RF-IOT-04 | Deteksi port otomatis | main_*.py | Penting | Selesai |
| RF-DB-01 | Simpan sesi masuk | db.py | Wajib | Selesai |
| RF-DB-02 | Cari sesi aktif | db.py | Wajib | Selesai |
| RF-DB-03 | Tutup sesi keluar | db.py | Wajib | Selesai |
| RF-DB-04 | Log akses | db.py | Penting | Selesai |
| RF-SEC-01 | Manajemen kredensial .env | Semua | Wajib | Selesai |
| RF-SEC-02 | Parameterized query | db.py | Wajib | Selesai |
| RF-SEC-03 | Hash UID kartu | utils/kode_parkir.py | Wajib | Selesai |
| RF-SEC-04 | Kode parkir kriptografis | utils/kode_parkir.py | Wajib | Selesai |
| RF-FLOW-01 | Alur kendaraan masuk | main_masuk.py | Wajib | Selesai |
| RF-FLOW-02 | Alur kendaraan keluar | main_keluar.py | Wajib | Selesai |

---

*— Akhir Dokumen SRS DPKB v1.0 —*
