# DPKB — Deteksi Plat Kendaraan Bermotor

Sistem manajemen parkir berbasis **Computer Vision** yang mendeteksi dan membaca plat nomor kendaraan secara otomatis menggunakan kamera + YOLOv8 + EasyOCR.

> **Branch ini: `MVP-Demo-NO-IOT-version`**
> Versi demo tanpa hardware Arduino. Semua IoT disimulasikan via keyboard. Database otomatis pakai SQLite (tidak perlu PostgreSQL).

---

## Stack

| Komponen | Library |
|---|---|
| Deteksi plat (YOLO) | `ultralytics` YOLOv8 |
| OCR | `easyocr` |
| Kamera | `opencv-python` |
| Database | SQLite (demo) / PostgreSQL (produksi) |
| IoT (simulasi) | Keyboard input (tanpa Arduino) |

---

## Struktur Direktori

```
dpkb/
├── cv/
│   ├── capture.py       # Buka kamera, ambil frame, simpan foto
│   ├── detector.py      # Deteksi plat dengan YOLOv8
│   ├── ocr.py           # Baca teks plat dengan EasyOCR
│   ├── pipeline.py      # Pipeline LPR end-to-end (capture → detect → OCR)
│   └── models/
│       └── best.pt      # Model YOLO terlatih
├── iot/
│   └── serial_comm.py   # DEMO MODE: simulasi Arduino via keyboard
├── utils/
│   └── kode_parkir.py   # Generate kode parkir & hash kartu RFID
├── db.py                # Koneksi & CRUD database (SQLite/PostgreSQL)
├── health_check.py      # Cek status semua komponen sistem
├── demo_lpr.py          # Script demo visual model (TIDAK perlu DB/IoT)
├── main_masuk.py        # Sistem pintu masuk
└── main_keluar.py       # Sistem pintu keluar
```

---

## Alur Sistem

```
Kamera → YOLOv8 (deteksi plat) → Crop plat → EasyOCR (baca teks)
       → Majority vote (4 detik) → Simpan ke DB → Buka/Tolak portal
```

**Simulasi IoT (demo mode):**
- `temukan_port_arduino()` → mengembalikan `'DEMO_MODE'` (tidak perlu hardware)
- Tap kartu RFID → tekan **Enter** di terminal
- Buka portal → print `[DEMO] >>> PORTAL DIBUKA <<<`

---

## Setup

### 1. Clone & aktifkan venv
```bash
git clone https://github.com/baldman1122/dpkb.git
cd dpkb
git checkout MVP-Demo-NO-IOT-version

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/macOS
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

> **Catatan GPU:** Jika GPU-mu NVIDIA dengan compute capability (CC) < 7.5 (contoh: MX350, GTX 9xx/10xx), PyTorch modern **tidak mendukung GPU tersebut**. Jalankan di CPU saja — sudah cukup untuk demo/testing.

### 3. Konfigurasi environment (opsional)
Buat file `.env` di root jika ingin override default:
```env
CONFIDENCE_THRESHOLD=0.6     # Threshold confidence YOLO (default: 0.6)
SECRET_KEY=ganti-ini-produksi  # Salt untuk hash kartu RFID
# DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD  ← isi untuk pakai PostgreSQL
# Jika DB_HOST tidak ada, otomatis pakai SQLite di data/dpkb_demo.db
```

### 4. Inisialisasi database
```bash
python -c "import db; db.init_database()"
```

### 5. Cek kesehatan sistem
```bash
python health_check.py
```
Output yang diharapkan (demo mode, 1 kamera):
```
  [OK] Database: OK [SQLite (data/dpkb_demo.db)]
  [OK] Tabel Database: OK (sesi_parkir, log_akses)
  [OK] Kamera Masuk (0): OK
  [OK] Arduino: OK [DEMO MODE — tanpa hardware]
```

---

## Penggunaan

### Demo model YOLO (tidak perlu DB / Arduino)

```bash
# Real-time webcam — tekan Q untuk keluar, S untuk screenshot
python demo_lpr.py

# Test dari satu gambar
python demo_lpr.py --gambar foto_plat.jpg

# Batch test seluruh gambar di folder (dapat ringkasan akurasi)
python demo_lpr.py --folder path/ke/folder/

# Ganti indeks kamera
python demo_lpr.py --kamera 1
```

Output batch test:
```
  [OK] plat1.jpg: B1234XY (confidence: 89%)
  [--] plat2.jpg: Deteksi OK, OCR gagal (72%)
  [--] plat3.jpg: Tidak ada plat terdeteksi

  RINGKASAN:
    Berhasil (deteksi+OCR) : 8
    Deteksi OK, OCR gagal  : 2
    Tidak ada deteksi      : 1
    Total gambar           : 11
```

---

### Simulasi sistem penuh (masuk & keluar)

Jalankan di **dua terminal terpisah**:

```bash
# Terminal 1 — Pintu masuk
python main_masuk.py

# Terminal 2 — Pintu keluar
python main_keluar.py
```

Saat sistem berjalan, tekan **Enter** di terminal untuk simulasi tap kartu RFID. Sistem kemudian akan membaca plat dari kamera selama 4 detik (majority vote) dan mencetak hasilnya.

---

## Catatan Penting

| Hal | Keterangan |
|---|---|
| GPU support | Hanya GPU CC ≥ 7.5 yang didukung PyTorch modern. Untuk CC < 7.5, gunakan CPU. |
| EasyOCR GPU | Set `gpu=False` di `cv/ocr.py` jika GPU tidak kompatibel. |
| Model | `cv/models/best.pt` — model YOLO fine-tuned untuk plat nomor Indonesia. |
| Database | SQLite otomatis dipakai jika `DB_HOST` tidak dikonfigurasi di `.env`. |
| Foto kendaraan | Disimpan otomatis ke `data/foto/` saat proses masuk/keluar berhasil. |
| Log | Tersimpan di `logs/dpkb_YYYYMMDD.log` (dibuat otomatis). |
