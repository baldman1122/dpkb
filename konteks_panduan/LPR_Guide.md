# DPKB — Deteksi Plat Kendaraan Bermotor
**Panduan Pengembangan Lengkap**

Sistem Manajemen Parkir Berbasis Computer Vision dan IoT

| Teknologi | Python (YOLO + OpenCV + OCR) · C (Arduino) |
|-----------|---------------------------------------------|
| Platform  | Linux · Windows · macOS · Arduino           |
| Versi     | 1.0                                         |

---

## Daftar Isi

1. [Pendahuluan](#bab-1-pendahuluan)
2. [Daftar Perangkat yang Dibutuhkan](#bab-2-daftar-perangkat-yang-dibutuhkan)
3. [Persiapan Lingkungan Pengembangan](#bab-3-persiapan-lingkungan-pengembangan)
4. [Rekomendasi dan Setup Database](#bab-4-rekomendasi-dan-setup-database)
5. [Pengembangan Computer Vision](#bab-5-pengembangan-computer-vision)
6. [Pengembangan IoT dengan Arduino](#bab-6-pengembangan-iot-dengan-arduino)
7. [Logika Sistem Utama](#bab-7-logika-sistem-utama)
8. [Keamanan Sistem](#bab-8-keamanan-sistem)
9. [Fine-Tuning Model YOLO](#bab-9-fine-tuning-model-yolo-jika-diperlukan)
10. [Kompatibilitas Multi-Platform](#bab-10-kompatibilitas-multi-platform)
11. [Migrasi dari Miniatur ke Perangkat Nyata](#bab-11-migrasi-dari-miniatur-ke-perangkat-nyata)
12. [Panduan Pemasangan Arduino secara Detail](#bab-12-panduan-pemasangan-arduino-secara-detail)
13. [Dukungan Perangkat Nirkabel](#bab-13-dukungan-perangkat-nirkabel)
14. [Pengujian dan Pemantauan Sistem](#bab-14-pengujian-dan-pemantauan-sistem)
15. [Checklist Sebelum Operasi Penuh](#bab-15-checklist-sebelum-operasi-penuh)
16. [Troubleshooting Masalah Umum](#bab-16-troubleshooting-masalah-umum)

---

## Bab 1: Pendahuluan

### 1.1 Gambaran Umum Proyek

Panduan ini menjelaskan cara membangun sistem DPKB (Deteksi Plat Kendaraan Bermotor) secara lengkap, mulai dari pemasangan alat, penulisan kode, hingga implementasi nyata di lapangan. Sistem ini dirancang untuk tingkat industri — handal, aman, dan mampu berjalan terus-menerus tanpa gangguan.

Sistem DPKB menggabungkan dua bidang teknologi utama:

- **Computer Vision** — kemampuan komputer untuk melihat dan memahami gambar, dalam hal ini membaca plat nomor kendaraan secara otomatis menggunakan kamera.
- **IoT (Internet of Things)** — perangkat keras yang saling terhubung dan berkomunikasi satu sama lain: portal, sensor kartu, dan mikrokontroler.

### 1.2 Alur Kerja Sistem

1. Kendaraan datang ke pintu masuk. Kamera menangkap gambar plat nomor secara real-time. Sistem membaca tulisan pada plat dan menyimpannya sementara di database.
2. Sistem menerbitkan kode parkir unik yang dikaitkan dengan nomor plat. Kode dikirim ke kartu milik pengendara melalui pencetak atau sistem NFC/RFID.
3. Saat keluar, pengendara menempelkan kartu (KTP, ATM, atau kartu parkir) ke pemindai di pintu keluar.
4. Secara bersamaan, kamera di pintu keluar memindai plat kendaraan.
5. Sistem membandingkan kode dari kartu dengan plat yang terbaca. Jika cocok dengan data saat masuk → portal terbuka. Jika tidak cocok → portal tetap tertutup dan peringatan dikirim ke operator.

### 1.3 Penjelasan Istilah Teknis

| Istilah | Penjelasan |
|---------|-----------|
| YOLO (You Only Look Once) | Model AI untuk mendeteksi objek dalam gambar secara cepat dan akurat. Digunakan untuk menemukan posisi plat nomor dalam frame kamera. |
| OpenCV | Pustaka Python untuk memproses gambar dan video. |
| OCR (Optical Character Recognition) | Teknologi untuk mengubah gambar tulisan menjadi teks. |
| Tesseract OCR | Program OCR open source dari Google. Mendukung format plat nomor Indonesia. |
| EasyOCR | Pustaka Python alternatif untuk OCR, lebih mudah dipasang dari Tesseract. |
| Arduino Uno | Papan mikrokontroler yang diprogram menggunakan bahasa C. |
| Mikrokontroler | Komputer kecil tertanam dalam chip, dirancang untuk mengendalikan perangkat keras. |
| RFID | Teknologi identifikasi tanpa sentuhan menggunakan gelombang radio. |
| NFC | Versi RFID jarak sangat dekat (~4 cm). Digunakan KTP elektronik Indonesia. |
| GPIO | Pin pada Arduino/Raspberry Pi yang bisa diatur sebagai masukan atau keluaran. |
| Serial Communication | Cara Arduino berkomunikasi dengan komputer melalui kabel USB. |
| API | Antarmuka yang memungkinkan dua program berkomunikasi satu sama lain. |
| Hash / Hashing | Proses mengubah data menjadi kode unik dengan panjang tetap. |
| Token JWT | Kode keamanan yang dikirim bersama setiap permintaan ke server. |
| SSL/TLS | Protokol keamanan yang mengenkripsi data saat dikirim melalui jaringan. |
| Frame | Satu gambar tunggal dari video. |
| Bounding Box | Kotak persegi yang menandai posisi objek yang terdeteksi dalam gambar. |
| Confidence Score | Nilai kepercayaan model AI (0–1). |
| Dataset | Kumpulan data (gambar dan label) untuk melatih model AI. |
| Pre-trained Model | Model AI yang sudah dilatih dengan dataset besar, siap digunakan langsung. |
| PostgreSQL | Sistem manajemen database relasional open source untuk tingkat industri. |
| SQLite | Database ringan dalam satu file, cocok untuk pengembangan/mockup. |
| Environment Variable | Variabel konfigurasi yang disimpan di sistem operasi, bukan di dalam kode. |

---

## Bab 2: Daftar Perangkat yang Dibutuhkan

### 2.1 Perangkat untuk Fase Miniatur / Mockup (Arduino)

| No | Komponen | Jumlah | Keterangan |
|----|----------|--------|-----------|
| 1 | Arduino Uno R3 | 2 unit | Satu untuk pintu masuk, satu untuk pintu keluar. |
| 2 | Kabel USB Type-B | 2 unit | Untuk menghubungkan Arduino ke komputer. |
| 3 | Modul RFID RC522 | 2 unit | Membaca kartu RFID (ATM, kartu parkir). |
| 4 | Kartu RFID kosong | 5–10 kartu | Kartu ujicoba, bisa diprogram ulang berkali-kali. |
| 5 | Servo Motor SG90/MG996R | 2 unit | Meniru gerakan buka/tutup portal. |
| 6 | LED Merah | 2 unit | Indikator portal tertutup / akses ditolak. |
| 7 | LED Hijau | 2 unit | Indikator portal terbuka / akses diterima. |
| 8 | Buzzer aktif 5V | 2 unit | Bunyi peringatan saat akses ditolak. |
| 9 | Resistor 220 Ohm | 10 buah | Membatasi arus ke LED. |
| 10 | Breadboard | 2 buah | Papan percobaan tanpa solder. |
| 11 | Kabel jumper | 1 set (40 kabel) | Menghubungkan komponen di breadboard. |
| 12 | Webcam USB (min. 720p) | 2 unit | Kamera untuk pengujian computer vision. |
| 13 | Laptop atau PC | 1 unit | Minimal RAM 4 GB, disarankan 8 GB. |
| 14 | Power bank / adaptor 5V | 2 unit | Daya untuk Arduino secara mandiri. |

### 2.2 Perangkat untuk Implementasi Nyata (Industri)

| No | Komponen | Jumlah | Keterangan |
|----|----------|--------|-----------|
| 1 | Komputer mini / server (Raspberry Pi 4 / PC industri) | 1–2 unit | RAM 4 GB atau 8 GB sangat disarankan. |
| 2 | Kamera IP / CCTV min. 1080p | 2 unit | Tahan cuaca IP66 atau lebih. |
| 3 | Lensa varifocal 2.8–12 mm | 2 unit | Fokus bisa disesuaikan dari jarak berbeda. |
| 4 | Modul NFC/RFID industri (MFRC522 / ACR122U) | 2 unit | ACR122U mendukung NFC untuk KTP elektronik. |
| 5 | Modul relay 5V 2-channel | 2 unit | Menghubungkan sinyal komputer ke motor portal. |
| 6 | Motor portal / boom gate actuator | 2 unit | Menggerakkan palang portal secara fisik. |
| 7 | UPS | 1 unit | Sumber daya cadangan saat listrik padam. |
| 8 | Switch jaringan | 1 unit | Menghubungkan semua perangkat dalam satu LAN. |
| 9 | Lampu infrared tambahan | 2 unit | Pembacaan plat di malam hari. |
| 10 | Casing tahan cuaca | 2 unit | Melindungi perangkat dari hujan, debu, dan panas. |
| 11 | Kabel CAT6 | sesuai kebutuhan | Koneksi kamera IP dan jaringan antar perangkat. |

---

## Bab 3: Persiapan Lingkungan Pengembangan

### 3.1 Instalasi Python

Gunakan Python versi **3.10 atau 3.11** untuk kompatibilitas terbaik.

#### 3.1.1 Windows
1. Unduh dari https://www.python.org/downloads/
2. Centang **Add Python to PATH** sebelum klik Install Now.
3. Verifikasi:
```
python --version
```

#### 3.1.2 Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv -y
python3 --version
```

#### 3.1.3 macOS
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install python@3.11
```

### 3.2 Membuat Virtual Environment

```bash
mkdir dpkb
cd dpkb
```

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

> **Catatan:** Setelah diaktifkan, terminal menampilkan `(venv)` di awal baris. Selalu aktifkan virtual environment setiap kali memulai sesi pengembangan.

### 3.3 Instalasi Pustaka Python

Buat file `requirements.txt`:

```
ultralytics==8.2.0
opencv-python==4.9.0.80
easyocr==1.7.1
pytesseract==0.3.10
Pillow==10.3.0
pyserial==3.5
psycopg2-binary==2.9.9
python-dotenv==1.0.1
cryptography==42.0.5
PyJWT==2.8.0
requests==2.31.0
numpy==1.26.4
```

Instal sekaligus:
```bash
pip install -r requirements.txt
```

### 3.4 Instalasi Tesseract OCR

#### Windows
1. Unduh dari https://github.com/UB-Mannheim/tesseract/wiki
2. Catat lokasi instalasi (`C:\Program Files\Tesseract-OCR`).
3. Tambahkan path ke System Environment Variables.

#### Linux
```bash
sudo apt install tesseract-ocr tesseract-ocr-ind -y
```

#### macOS
```bash
brew install tesseract tesseract-lang
```

### 3.5 Instalasi Arduino IDE

1. Unduh dari https://www.arduino.cc/en/software
2. Instal dan buka Arduino IDE.
3. Sambungkan Arduino Uno ke komputer via USB.
4. **Tools > Board > Arduino AVR Boards > Arduino Uno**
5. **Tools > Port** — pilih port yang muncul (`COM3` di Windows, `/dev/ttyACM0` di Linux).

**Instal pustaka tambahan** via **Tools > Manage Libraries**:
- `MFRC522` by GithubCommunity
- `Servo` by Michael Margolis

---

## Bab 4: Rekomendasi dan Setup Database

### 4.1 Database Lokal vs Cloud

| Aspek | Database Lokal (Self-hosted) | Database Cloud |
|-------|------------------------------|----------------|
| Ketersediaan | Tetap berjalan meski internet mati | Bergantung pada koneksi internet |
| Kecepatan | Sangat cepat | Lebih lambat, tergantung bandwidth |
| Keamanan data | Data tidak pernah meninggalkan lokasi | Data ada di server pihak ketiga |
| Biaya bulanan | Tidak ada biaya berulang | Ada biaya bulanan |
| Pemeliharaan | Perlu admin untuk backup dan update | Dikelola penyedia cloud |
| Skalabilitas | Terbatas pada kapasitas server | Bisa diperluas dengan mudah |
| Cocok untuk | Sistem parkir dalam satu lokasi | Jaringan parkir banyak lokasi |

**Rekomendasi:** Gunakan PostgreSQL yang dihosting di server lokal. Untuk banyak lokasi, pertimbangkan VPS (Virtual Private Server), bukan layanan cloud publik.

### 4.2 Instalasi PostgreSQL

**Linux:**
```bash
sudo apt install postgresql postgresql-contrib -y
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

**Windows:** Unduh dari https://www.postgresql.org/download/windows/

**macOS:**
```bash
brew install postgresql@16
brew services start postgresql@16
```

### 4.3 Membuat Database dan Struktur Tabel

```bash
sudo -u postgres psql
```

```sql
CREATE USER dpkb_user WITH PASSWORD 'GantiPasswordIniDenganYangKuat';
CREATE DATABASE dpkb_db OWNER dpkb_user;
GRANT ALL PRIVILEGES ON DATABASE dpkb_db TO dpkb_user;
\q
```

```bash
psql -U dpkb_user -d dpkb_db -h localhost
```

```sql
CREATE TABLE sesi_parkir (
    id SERIAL PRIMARY KEY,
    plat_nomor VARCHAR(20) NOT NULL,
    kode_parkir VARCHAR(64) NOT NULL UNIQUE,
    kode_kartu VARCHAR(128) NOT NULL,
    waktu_masuk TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    waktu_keluar TIMESTAMP,
    status VARCHAR(10) DEFAULT 'aktif',
    gambar_masuk TEXT,
    gambar_keluar TEXT
);

CREATE TABLE log_akses (
    id SERIAL PRIMARY KEY,
    sesi_id INTEGER REFERENCES sesi_parkir(id),
    jenis VARCHAR(10) NOT NULL,
    berhasil BOOLEAN NOT NULL,
    keterangan TEXT,
    waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    plat_terbaca VARCHAR(20),
    kode_kartu VARCHAR(128)
);

CREATE INDEX idx_plat ON sesi_parkir(plat_nomor);
CREATE INDEX idx_kode ON sesi_parkir(kode_parkir);
CREATE INDEX idx_status ON sesi_parkir(status);
```

> **Catatan keamanan:** Simpan password database dalam file `.env` yang tidak pernah diunggah ke repositori kode. Tambahkan `.env` ke `.gitignore`.

### 4.4 File Konfigurasi Keamanan (.env)

```ini
DB_HOST=localhost
DB_PORT=5432
DB_NAME=dpkb_db
DB_USER=dpkb_user
DB_PASSWORD=GantiPasswordIniDenganYangKuat
SECRET_KEY=GantiDenganKunciRahasiaAcak64Karakter
KODE_EXPIRE_MENIT=1440
CONFIDENCE_THRESHOLD=0.6
```

File `.gitignore`:
```
.env
venv/
__pycache__/
*.pyc
*.log
```

### 4.5 Modul Koneksi Database (db.py)

```python
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def get_koneksi():
    return psycopg2.connect(
        host=os.getenv('DB_HOST'),
        port=os.getenv('DB_PORT'),
        dbname=os.getenv('DB_NAME'),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD'),
        sslmode='require'
    )

def simpan_sesi_masuk(plat, kode_parkir, kode_kartu, gambar_path):
    with get_koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO sesi_parkir (plat_nomor, kode_parkir, kode_kartu, gambar_masuk)'
                ' VALUES (%s, %s, %s, %s)',
                (plat, kode_parkir, kode_kartu, gambar_path)
            )
            conn.commit()

def cari_sesi_aktif(kode_parkir):
    with get_koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                'SELECT id, plat_nomor, kode_kartu FROM sesi_parkir'
                ' WHERE kode_parkir = %s AND status = %s',
                (kode_parkir, 'aktif')
            )
            return cur.fetchone()

def tutup_sesi(sesi_id, gambar_path):
    with get_koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                'UPDATE sesi_parkir SET status = %s, waktu_keluar = NOW(),'
                ' gambar_keluar = %s WHERE id = %s',
                ('selesai', gambar_path, sesi_id)
            )
            conn.commit()
```

> **Catatan keamanan:** Selalu gunakan parameterized query (`%s` dengan nilai terpisah). Jangan pernah menggabungkan variabel langsung ke dalam string SQL — ini mencegah SQL Injection.

---

## Bab 5: Pengembangan Computer Vision

### 5.1 Apakah Perlu Training Dataset Sendiri?

**Tidak perlu training sendiri jika:**
- Kamera terpasang dengan pencahayaan baik dan sudut konsisten.
- Plat nomor dalam kondisi bersih dan standar Indonesia.
- Model pre-trained YOLO yang sudah dilatih dengan dataset plat Indonesia tersedia.

**Perlu training sendiri jika:**
- Kamera menghadap kondisi khusus (sudut ekstrem, pantulan sinar, jarak jauh).
- Plat sering kotor, tidak standar, atau sebagian tertutup.
- Akurasi deteksi di bawah 80% setelah pengujian nyata.

**Rekomendasi:** Mulai dengan model pre-trained YOLOv8 dan uji di kondisi nyata. Fine-tuning hanya jika akurasi tidak memuaskan (200–500 foto sudah cukup).

### 5.2 Struktur Folder

```
dpkb/
│   ├── cv/
│   │   ├── models/         # File model YOLO
│   │   ├── utils/          # Fungsi-fungsi pembantu
│   │   ├── capture.py
│   │   ├── detector.py
│   │   ├── ocr.py
│   │   └── pipeline.py
│   └── iot/
│       └── serial_comm.py
├── db.py
├── main.py
├── .env
└── requirements.txt
```

### 5.3 Mendapatkan Model YOLO

```python
from ultralytics import YOLO
model = YOLO('yolov8n.pt')  # unduh otomatis
```

Varian model: `yolov8n.pt` (nano/cepat) · `yolov8s.pt` (small) · `yolov8m.pt` (medium)

Untuk plat nomor Indonesia, cari model komunitas di Roboflow atau GitHub: `license plate detection yolov8 indonesia`.

### 5.4 cv/capture.py

```python
import cv2
import os
from datetime import datetime

class KameraCapture:
    def __init__(self, sumber=0, lebar=1280, tinggi=720):
        self.cap = cv2.VideoCapture(sumber)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, lebar)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, tinggi)
        if not self.cap.isOpened():
            raise RuntimeError('Kamera tidak bisa dibuka')

    def ambil_frame(self):
        ret, frame = self.cap.read()
        return frame if ret else None

    def simpan_gambar(self, frame, folder='data/foto'):
        os.makedirs(folder, exist_ok=True)
        nama = datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.jpg'
        path = os.path.join(folder, nama)
        cv2.imwrite(path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
        return path

    def bebaskan(self):
        self.cap.release()
```

### 5.5 cv/detector.py

```python
import cv2
from ultralytics import YOLO

class DetektorPlat:
    def __init__(self, model_path='cv/models/best.pt', threshold=0.6):
        self.model = YOLO(model_path)
        self.threshold = threshold

    def deteksi(self, frame):
        hasil = self.model(frame, conf=self.threshold, verbose=False)
        potongan = []
        for r in hasil:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                x1 = max(0, x1 - 5)
                y1 = max(0, y1 - 5)
                x2 = min(frame.shape[1], x2 + 5)
                y2 = min(frame.shape[0], y2 + 5)
                potongan.append((frame[y1:y2, x1:x2], float(box.conf[0])))
        return potongan
```

### 5.6 cv/ocr.py

```python
import cv2
import easyocr
import re

reader = easyocr.Reader(['id', 'en'], gpu=False)

def pra_proses_gambar(gambar):
    abu = cv2.cvtColor(gambar, cv2.COLOR_BGR2GRAY)
    tinggi = 80
    skala = tinggi / abu.shape[0]
    lebar = int(abu.shape[1] * skala)
    diubah = cv2.resize(abu, (lebar, tinggi), interpolation=cv2.INTER_CUBIC)
    _, biner = cv2.threshold(diubah, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return biner

def bersihkan_plat(teks):
    return re.sub(r'[^A-Z0-9]', '', teks.upper())

def baca_plat(gambar_plat):
    diproses = pra_proses_gambar(gambar_plat)
    hasil = reader.readtext(diproses, allowlist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
    teks_gabung = ' '.join([h[1] for h in hasil if h[2] > 0.5])
    return bersihkan_plat(teks_gabung)
```

> **Catatan:** `gpu=False` agar kompatibel di semua perangkat. Ubah ke `gpu=True` jika tersedia GPU NVIDIA dengan CUDA.

### 5.7 cv/pipeline.py

```python
import time
from cv.capture import KameraCapture
from cv.detector import DetektorPlat
from cv.ocr import baca_plat

class PipelineLPR:
    def __init__(self, sumber_kamera=0):
        self.kamera = KameraCapture(sumber_kamera)
        self.detektor = DetektorPlat()

    def proses_frame_tunggal(self, frame):
        potongan = self.detektor.deteksi(frame)
        if not potongan:
            return None, 0
        gambar_terbaik, conf_terbaik = max(potongan, key=lambda x: x[1])
        return baca_plat(gambar_terbaik), conf_terbaik

    def ambil_plat_stabil(self, durasi_detik=3, minimal_cocok=5):
        kandidat = {}
        batas_waktu = time.time() + durasi_detik
        while time.time() < batas_waktu:
            frame = self.kamera.ambil_frame()
            if frame is None:
                continue
            plat, conf = self.proses_frame_tunggal(frame)
            if plat and len(plat) >= 5:
                kandidat[plat] = kandidat.get(plat, 0) + 1
        if not kandidat:
            return None, None
        plat_terpilih = max(kandidat, key=kandidat.get)
        if kandidat[plat_terpilih] < minimal_cocok:
            return None, None
        return plat_terpilih, self.kamera.ambil_frame()

    def bebaskan(self):
        self.kamera.bebaskan()
```

> **Konsep `ambil_plat_stabil`:** Sistem membaca plat selama beberapa detik dan mengumpulkan semua hasil. Teks yang paling sering muncul dianggap paling benar — mengurangi kesalahan akibat getaran kamera atau frame buram.

---

## Bab 6: Pengembangan IoT dengan Arduino

### 6.1 Rangkaian Arduino — Pintu Masuk

| Komponen | Pin Komponen | Pin Arduino | Keterangan |
|----------|-------------|-------------|------------|
| RFID RC522 | SDA (SS) | Pin 10 | Chip Select |
| RFID RC522 | SCK | Pin 13 | Clock SPI |
| RFID RC522 | MOSI | Pin 11 | Data keluar |
| RFID RC522 | MISO | Pin 12 | Data masuk |
| RFID RC522 | RST | Pin 9 | Reset |
| RFID RC522 | 3.3V | 3.3V Arduino | Daya |
| RFID RC522 | GND | GND Arduino | Ground |
| Servo Motor | Signal (oranye) | Pin 6 | Kontrol posisi |
| Servo Motor | VCC (merah) | 5V Arduino | Daya |
| Servo Motor | GND (coklat/hitam) | GND Arduino | Ground |
| LED Hijau | Anoda (+) | Pin 4 (via 220 Ω) | Sinyal buka |
| LED Merah | Anoda (+) | Pin 3 (via 220 Ω) | Sinyal tutup |
| Buzzer | Pin + | Pin 7 | Bunyi peringatan |
| LED & Buzzer | Katoda (-) / GND | GND Arduino | Ground bersama |

> ⚠️ **Penting:** Modul RFID RC522 bekerja pada **3.3V**, bukan 5V. Pin SPI (10, 11, 12, 13) adalah pin khusus Arduino Uno dan tidak bisa diganti sembarangan.

### 6.2 Kode Arduino — pintu_masuk.ino

```cpp
#include <SPI.h>
#include <MFRC522.h>
#include <Servo.h>

#define SS_PIN 10
#define RST_PIN 9
#define LED_HIJAU 4
#define LED_MERAH 3
#define BUZZER 7
#define SERVO_PIN 6

MFRC522 rfid(SS_PIN, RST_PIN);
Servo portal;

void setup() {
    Serial.begin(9600);
    SPI.begin();
    rfid.PCD_Init();
    portal.attach(SERVO_PIN);
    portal.write(0);
    pinMode(LED_HIJAU, OUTPUT);
    pinMode(LED_MERAH, OUTPUT);
    pinMode(BUZZER, OUTPUT);
    digitalWrite(LED_MERAH, HIGH);
    Serial.println("SIAP");
}

void bukaPortal() {
    digitalWrite(LED_HIJAU, HIGH);
    digitalWrite(LED_MERAH, LOW);
    portal.write(90);
    delay(5000);
    portal.write(0);
    digitalWrite(LED_HIJAU, LOW);
    digitalWrite(LED_MERAH, HIGH);
    Serial.println("PORTAL_TUTUP");
}

void tolakAkses() {
    for (int i = 0; i < 3; i++) {
        digitalWrite(BUZZER, HIGH);
        delay(200);
        digitalWrite(BUZZER, LOW);
        delay(200);
    }
}

void loop() {
    if (rfid.PICC_IsNewCardPresent() && rfid.PICC_ReadCardSerial()) {
        String uid = '';
        for (byte i = 0; i < rfid.uid.size; i++) {
            if (rfid.uid.uidByte[i] < 0x10) uid += '0';
            uid += String(rfid.uid.uidByte[i], HEX);
        }
        uid.toUpperCase();
        Serial.println("KARTU:" + uid);
        rfid.PICC_HaltA();
        rfid.PCD_StopCrypto1();
    }
    if (Serial.available()) {
        String perintah = Serial.readStringUntil('\n');
        perintah.trim();
        if (perintah == "BUKA") bukaPortal();
        else if (perintah == "TOLAK") tolakAkses();
    }
}
```

### 6.3 Kode Arduino — Pintu Keluar

Unit pintu keluar menggunakan kode yang sama dengan `pintu_masuk.ino`. Perbedaan logika dikelola sepenuhnya di sisi Python.

### 6.4 iot/serial_comm.py

```python
import serial
import time
import threading

class KomunikasiArduino:
    def __init__(self, port, baudrate=9600, timeout=2):
        self.ser = serial.Serial(port, baudrate, timeout=timeout)
        time.sleep(2)
        self.callback_kartu = None
        self._thread = threading.Thread(target=self._baca_loop, daemon=True)
        self._thread.start()

    def _baca_loop(self):
        while True:
            try:
                baris = self.ser.readline().decode('utf-8').strip()
                if baris.startswith('KARTU:') and self.callback_kartu:
                    self.callback_kartu(baris.split(':', 1)[1])
            except Exception:
                pass

    def kirim_perintah(self, perintah):
        self.ser.write((perintah + '\n').encode('utf-8'))

    def buka_portal(self):
        self.kirim_perintah('BUKA')

    def tolak_akses(self):
        self.kirim_perintah('TOLAK')

    def tutup(self):
        self.ser.close()
```

---

## Bab 7: Logika Sistem Utama

### 7.1 utils/kode_parkir.py

```python
import secrets
import hashlib
import os
from dotenv import load_dotenv

load_dotenv()
SECRET = os.getenv('SECRET_KEY')

def buat_kode_parkir():
    return secrets.token_hex(16)

def buat_hash_kartu(uid_kartu):
    return hashlib.sha256((SECRET + uid_kartu).encode()).hexdigest()
```

### 7.2 main_masuk.py

```python
import sys
import time
from cv.pipeline import PipelineLPR
from iot.serial_comm import KomunikasiArduino
from utils.kode_parkir import buat_kode_parkir, buat_hash_kartu
import db

PORT_ARDUINO = '/dev/ttyACM0'  # Linux: /dev/ttyACM0, Windows: COM3

def proses_masuk(uid_kartu):
    print(f'Kartu terdeteksi: {uid_kartu}')
    plat, frame = pipeline.ambil_plat_stabil(durasi_detik=4)
    if not plat:
        print('Plat tidak terbaca, akses ditolak')
        arduino.tolak_akses()
        return
    kode = buat_kode_parkir()
    hash_kartu = buat_hash_kartu(uid_kartu)
    gambar_path = pipeline.kamera.simpan_gambar(frame) if frame is not None else ''
    db.simpan_sesi_masuk(plat, kode, hash_kartu, gambar_path)
    print(f'Plat: {plat} | Kode: {kode}')
    arduino.buka_portal()

pipeline = PipelineLPR(sumber_kamera=0)
arduino = KomunikasiArduino(PORT_ARDUINO)
arduino.callback_kartu = proses_masuk

print('Sistem pintu masuk siap. Tekan Ctrl+C untuk berhenti.')
try:
    while True:
        time.sleep(0.1)
except KeyboardInterrupt:
    pipeline.bebaskan()
    arduino.tutup()
```

### 7.3 main_keluar.py

```python
import time
from cv.pipeline import PipelineLPR
from iot.serial_comm import KomunikasiArduino
from utils.kode_parkir import buat_hash_kartu
import db

PORT_ARDUINO = '/dev/ttyACM1'

def proses_keluar(uid_kartu):
    print(f'Kartu keluar terdeteksi: {uid_kartu}')
    hash_kartu = buat_hash_kartu(uid_kartu)
    plat_kamera, frame = pipeline.ambil_plat_stabil(durasi_detik=4)
    sesi = db.cari_sesi_aktif_by_kartu(hash_kartu)
    if not sesi:
        print('Tidak ada sesi aktif untuk kartu ini')
        arduino.tolak_akses()
        return
    sesi_id, plat_db, _ = sesi
    if not plat_kamera or plat_kamera != plat_db:
        print(f'Plat tidak cocok: kamera={plat_kamera}, database={plat_db}')
        arduino.tolak_akses()
        return
    gambar_path = pipeline.kamera.simpan_gambar(frame) if frame is not None else ''
    db.tutup_sesi(sesi_id, gambar_path)
    arduino.buka_portal()
    print(f'Keluar berhasil: plat {plat_db}')

pipeline = PipelineLPR(sumber_kamera=1)
arduino = KomunikasiArduino(PORT_ARDUINO)
arduino.callback_kartu = proses_keluar

print('Sistem pintu keluar siap. Tekan Ctrl+C untuk berhenti.')
try:
    while True:
        time.sleep(0.1)
except KeyboardInterrupt:
    pipeline.bebaskan()
    arduino.tutup()
```

---

## Bab 8: Keamanan Sistem

### 8.1 Daftar Praktik Keamanan Wajib

| Area | Ancaman | Solusi |
|------|---------|--------|
| Kode dan Password | Password bocor dari kode | Simpan di `.env`, tidak pernah di dalam kode |
| Database | SQL Injection | Selalu gunakan parameterized query (`%s`) |
| UID Kartu | Data kartu bocor dari database | Simpan hash SHA-256, bukan UID asli |
| Kode Parkir | Kode bisa ditebak | Gunakan `secrets.token_hex()` |
| Komunikasi Serial | Perintah disuntikkan | Validasi di Arduino, hanya terima `BUKA` dan `TOLAK` |
| Akses Database | Akses tidak sah dari luar | PostgreSQL hanya terima koneksi dari localhost |
| File Foto | Foto diakses pihak lain | Simpan di folder dengan izin terbatas |
| Log Sistem | Log membocorkan info | Jangan log UID kartu mentah atau plat berlebihan |
| Jaringan | Perangkat diakses dari luar | Gunakan firewall, blokir port yang tidak diperlukan |
| Update Software | Celah di pustaka lama | Update berkala: `pip install -r requirements.txt --upgrade` |

### 8.2 Konfigurasi Firewall Linux

```bash
sudo apt install ufw -y
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw enable
sudo ufw status
```

### 8.3 Konfigurasi PostgreSQL untuk Keamanan Lokal

```bash
sudo nano /etc/postgresql/16/main/pg_hba.conf
```

Pastikan hanya baris ini yang ada:
```
local   all   all             peer
host    all   all  127.0.0.1/32  md5
```

---

## Bab 9: Fine-Tuning Model YOLO (Jika Diperlukan)

### 9.1 Kapan Melakukan Fine-Tuning?

Lakukan hanya jika setelah pengujian nyata 1–2 minggu, akurasi deteksi plat masih **di bawah 85%**.

### 9.2 Pengumpulan Data

1. Kumpulkan minimal **200 foto** kendaraan dari kamera di lokasi nyata (variasikan kondisi cahaya).
2. Buat akun di [roboflow.com](https://roboflow.com), buat proyek **Object Detection**.
3. Upload gambar dan annotate area plat nomor menggunakan bounding box.
4. Export dataset dalam format **YOLO v8**.

### 9.3 Menjalankan Fine-Tuning

```python
from ultralytics import YOLO

model = YOLO('yolov8n.pt')
model.train(
    data='path/ke/dataset/data.yaml',
    epochs=50,
    imgsz=640,
    batch=8,
    name='dpkb_plat',
    patience=10
)
```

Setelah selesai, salin `runs/detect/dpkb_plat/weights/best.pt` ke `cv/models/` dan perbarui konfigurasi di `DetektorPlat`.

---

## Bab 10: Kompatibilitas Multi-Platform

### 10.1 Deteksi Port Serial Otomatis

```python
import sys
import serial.tools.list_ports

def temukan_port_arduino():
    for port in serial.tools.list_ports.comports():
        if 'Arduino' in port.description or 'ttyACM' in port.device:
            return port.device
    return None

PORT = temukan_port_arduino()
if not PORT:
    print('Arduino tidak ditemukan. Periksa koneksi USB.')
    sys.exit(1)
```

### 10.2 Perbedaan Konfigurasi per OS

| Aspek | Windows | Linux | macOS |
|-------|---------|-------|-------|
| Port Arduino | COM3, COM4, dst | /dev/ttyACM0, /dev/ttyACM1 | /dev/cu.usbmodem* |
| Perintah Python | `python` | `python3` | `python3` |
| Lokasi Tesseract | `C:\Program Files\Tesseract-OCR\tesseract.exe` | `/usr/bin/tesseract` | `/opt/homebrew/bin/tesseract` |
| Pemisah path | Backslash (`\`) | Forward slash (`/`) | Forward slash (`/`) |
| Service/Daemon | Windows Service | systemd | launchd plist |
| Izin port serial | Biasanya otomatis | `sudo usermod -aG dialout $USER` | Biasanya otomatis |

**Izin port serial di Linux** (jalankan sekali, lalu restart):
```bash
sudo usermod -aG dialout $USER
```

---

## Bab 11: Migrasi dari Miniatur ke Perangkat Nyata

### 11.1 Tahapan Migrasi

1. **Tahap 1 — Uji kamera nyata.** Ganti webcam USB dengan kamera IP/CCTV. Uji dalam kondisi siang dan malam. Sesuaikan posisi dan sudut.
2. **Tahap 2 — Uji pembaca kartu nyata.** Ganti RC522 dengan ACR122U. Uji dengan KTP elektronik, kartu ATM, dan kartu khusus.
3. **Tahap 3 — Uji motor portal nyata.** Hubungkan relay ke komputer dan ke motor portal. Uji buka-tutup dari Python.
4. **Tahap 4 — Integrasi penuh.** Jalankan sistem lengkap selama minimal **3 hari tanpa henti** sebelum operasi penuh.
5. **Tahap 5 — Operasi terpantau.** Operasikan dengan pengawasan operator selama **2 minggu pertama**. Catat dan perbaiki setiap kegagalan.

### 11.2 Perbedaan Kode Miniatur vs Nyata

| Komponen | Miniatur | Nyata | Perubahan Kode |
|----------|----------|-------|----------------|
| Kamera | Webcam USB (index 0, 1) | Kamera IP (RTSP URL) | Ubah `sumber_kamera` dari angka ke URL RTSP |
| Pembaca Kartu | RFID RC522 via Serial | USB reader atau GPIO | Ubah ke pustaka sesuai (nfcpy, usb) |
| Kontrol Portal | Servo via Arduino Serial | Relay via GPIO atau Arduino | Ganti `Serial.write` dengan `GPIO.output` atau pertahankan Serial |
| Database | SQLite lokal | PostgreSQL server | Hanya ubah konfigurasi `.env` |
| Komputer Utama | Laptop | Raspberry Pi 4 / PC industri | Tidak ada perubahan kode |

### 11.3 Menggunakan Kamera IP (RTSP)

```python
# Sebelumnya (webcam USB):
# self.cap = cv2.VideoCapture(0)

# Setelah migrasi ke kamera IP:
URL_RTSP = 'rtsp://admin:password@192.168.1.100:554/stream1'
self.cap = cv2.VideoCapture(URL_RTSP)
```

### 11.4 Menjalankan Sistem sebagai Layanan Otomatis

#### Linux (systemd)

Buat `/etc/systemd/system/dpkb-masuk.service`:

```ini
[Unit]
Description=DPKB Pintu Masuk
After=network.target postgresql.service

[Service]
User=dpkb
WorkingDirectory=/home/dpkb/dpkb
ExecStart=/home/dpkb/dpkb/venv/bin/python main_masuk.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable dpkb-masuk
sudo systemctl start dpkb-masuk
sudo systemctl status dpkb-masuk
```

#### Windows (Task Scheduler)

1. Buka Task Scheduler dari menu Start.
2. Klik **Create Task**, beri nama `DPKB Masuk`, pilih **Run whether user is logged on or not**.
3. Tab **Triggers** → New → **At startup**.
4. Tab **Actions** → New → **Start a program** → path ke `python.exe` di dalam folder `venv`.
5. Tab **Settings** → centang **Restart task if it fails** setiap 1 menit.

---

## Bab 12: Panduan Pemasangan Arduino secara Detail

### 12.1 Urutan Pemasangan Komponen

1. Letakkan Arduino Uno di area kerja yang bersih dan tidak konduktif.
2. Pasang breadboard di sebelah Arduino.
3. Hubungkan kabel daya: Arduino 5V ke rel positif (+), Arduino GND ke rel negatif (-).
4. Pasang resistor 220 Ω pada breadboard di jalur kaki panjang LED.
5. Pasang **LED Hijau**: kaki panjang → resistor 220 Ω → pin 4. Kaki pendek → rel negatif.
6. Pasang **LED Merah**: kaki panjang → resistor 220 Ω → pin 3. Kaki pendek → rel negatif.
7. Pasang **Buzzer**: pin + → pin 7, pin - → rel negatif.
8. Hubungkan **Servo**: oranye (signal) → pin 6, merah → rel positif, coklat/hitam → rel negatif.
9. Pasang modul **RFID RC522** sesuai tabel di Bab 6.1 (perhatikan 3.3V, bukan 5V).
10. Periksa ulang semua koneksi.
11. Hubungkan Arduino ke komputer via USB.
12. Buka Arduino IDE, pilih board dan port, lalu upload kode.

### 12.2 Pemeriksaan Visual Sebelum Upload

- [ ] LED tidak ada yang terbalik (kaki pendek ke ground).
- [ ] Modul RFID terhubung ke 3.3V bukan 5V.
- [ ] Semua kabel jumper menancap kuat.
- [ ] Tidak ada kabel yang menyentuh komponen logam lain secara tidak sengaja.

### 12.3 Menguji dengan Serial Monitor

1. Buka Serial Monitor (ikon kaca pembesar di pojok kanan atas).
2. Atur baudrate ke **9600**.
3. Jika berjalan dengan benar → muncul teks `SIAP`.
4. Tempelkan kartu RFID → muncul `KARTU:` diikuti UID.
5. Ketik `BUKA` → Servo bergerak dan LED hijau menyala.
6. Ketik `TOLAK` → Buzzer berbunyi tiga kali.

---

## Bab 13: Dukungan Perangkat Nirkabel

### 13.1 Instalasi Broker MQTT

**Linux:**
```bash
sudo apt install mosquitto mosquitto-clients -y
sudo systemctl enable mosquitto
sudo systemctl start mosquitto
```

**Windows:** Unduh dari https://mosquitto.org/download/

### 13.2 Komunikasi Python via MQTT (ESP8266/ESP32)

```bash
pip install paho-mqtt
```

```python
import paho.mqtt.client as mqtt

def kirim_perintah_nirkabel(topik, pesan):
    client = mqtt.Client()
    client.connect('localhost', 1883, 60)
    client.publish(topik, pesan)
    client.disconnect()

kirim_perintah_nirkabel('portal/masuk/perintah', 'BUKA')
```

> Untuk implementasi nirkabel, ganti Arduino Uno dengan **ESP8266 atau ESP32** yang memiliki WiFi bawaan.

---

## Bab 14: Pengujian dan Pemantauan Sistem

### 14.1 Pengujian Komponen per Komponen

| Komponen | Cara Menguji | Hasil yang Diharapkan |
|----------|-------------|----------------------|
| Kamera + Deteksi YOLO | Jalankan `cv/pipeline.py` dengan kendaraan di depan kamera | Plat terbaca minimal 80% percobaan |
| OCR saja | Berikan gambar plat ke fungsi `baca_plat()` | Teks plat terbaca dengan benar |
| Arduino + RFID | Gunakan Serial Monitor, tempelkan berbagai kartu | UID kartu muncul di Serial Monitor |
| Arduino + Servo | Kirim perintah `BUKA` dari Serial Monitor | Servo bergerak 90° lalu kembali |
| Python + Serial | Jalankan `iot/serial_comm.py`, tempelkan kartu | UID muncul di terminal Python |
| Database | Jalankan `db.py` dengan data percobaan | Data tersimpan dan dapat dibaca kembali |
| Sistem Lengkap | Simulasi kendaraan masuk dan keluar | Portal membuka hanya saat plat dan kartu cocok |

### 14.2 Pencatatan Log

```python
import logging
from datetime import datetime

logging.basicConfig(
    filename=f'logs/dpkb_{datetime.now().strftime("%Y%m%d")}.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logging.info(f'Kendaraan masuk berhasil. Plat: {plat}')
logging.warning(f'Plat tidak terbaca. UID kartu: {uid[:8]}...')
logging.error(f'Koneksi database gagal: {str(e)}')
```

> **Keamanan:** Jangan log UID kartu lengkap atau plat secara berlebihan. Tampilkan hanya 8 karakter pertama UID sebagai referensi debugging.

### 14.3 Pemantauan Kesehatan Sistem

```python
def cek_sistem():
    status = {}
    try:
        from db import get_koneksi
        get_koneksi()
        status['database'] = 'OK'
    except Exception as e:
        status['database'] = f'GAGAL: {e}'

    try:
        import cv2
        cap = cv2.VideoCapture(0)
        status['kamera'] = 'OK' if cap.isOpened() else 'GAGAL: tidak terbuka'
        cap.release()
    except Exception as e:
        status['kamera'] = f'GAGAL: {e}'

    for k, v in status.items():
        print(f'{k}: {v}')

cek_sistem()
```

---

## Bab 15: Checklist Sebelum Operasi Penuh

### 15.1 Checklist Pengembangan

- [ ] Virtual environment dibuat dan semua pustaka terinstal dari `requirements.txt`
- [ ] File `.env` dibuat dengan semua variabel yang diperlukan
- [ ] File `.gitignore` dibuat dan `.env` ada di dalamnya
- [ ] PostgreSQL terinstal, database dan tabel dibuat
- [ ] Arduino IDE terinstal dan pustaka MFRC522 serta Servo sudah ada
- [ ] Kode Arduino berhasil diupload dan diuji via Serial Monitor
- [ ] Kamera terdeteksi dan gambar terbaca oleh OpenCV
- [ ] Deteksi plat berjalan dengan akurasi di atas 80%
- [ ] Komunikasi Python ke Arduino berjalan dua arah

### 15.2 Checklist Keamanan

- [ ] Password database tidak ada di dalam kode, hanya di `.env`
- [ ] Semua query database menggunakan parameterized query
- [ ] UID kartu disimpan sebagai hash, bukan nilai asli
- [ ] Firewall aktif dan hanya port yang diperlukan terbuka
- [ ] Konfigurasi PostgreSQL hanya menerima koneksi lokal
- [ ] Log tidak mencantumkan data sensitif secara lengkap

### 15.3 Checklist Sebelum Go-Live

- [ ] Semua komponen nyata terpasang dan diuji
- [ ] Sistem berjalan selama 72 jam tanpa henti dalam kondisi uji
- [ ] UPS terpasang dan diuji saat simulasi mati listrik
- [ ] Prosedur backup database dijadwalkan secara otomatis
- [ ] Operator diberi pelatihan penggunaan dan penanganan kesalahan umum
- [ ] Nomor darurat teknisi terpasang di panel kontrol

### 15.4 Prosedur Backup Database

**backup.sh:**
```bash
#!/bin/bash
TANGGAL=$(date +%Y%m%d_%H%M%S)
pg_dump -U dpkb_user -d dpkb_db > /backup/dpkb_$TANGGAL.sql
find /backup -name '*.sql' -mtime +30 -delete
```

Jadwalkan dengan cron (Linux) — backup setiap hari pukul 02.00, hapus file lebih dari 30 hari:
```bash
crontab -e
# Tambahkan:
0 2 * * * /home/dpkb/backup.sh
```

---

## Bab 16: Troubleshooting Masalah Umum

| Masalah | Kemungkinan Penyebab | Solusi |
|---------|---------------------|--------|
| Plat tidak terbaca | Cahaya kurang atau berlebih | Tambahkan lampu IR atau atur eksposur kamera |
| Plat tidak terbaca | Sudut kamera tidak tepat | Atur kamera menghadap plat dari jarak 2–4 m, sudut ≤ 30° |
| OCR salah baca huruf | Gambar kurang tajam | Tingkatkan resolusi kamera atau sesuaikan fokus lensa |
| Arduino tidak terdeteksi | Driver belum terinstal (Windows) | Instal driver CH340 atau FTDI dari situs resmi Arduino |
| Port serial tidak bisa dibuka (Linux) | Izin pengguna kurang | `sudo usermod -aG dialout $USER` lalu restart |
| Servo tidak bergerak | Daya kurang | Hubungkan servo ke sumber daya 5V eksternal, bukan dari Arduino |
| RFID tidak membaca kartu | Jarak terlalu jauh | Dekatkan kartu hingga menempel pada modul |
| Koneksi database gagal | Service PostgreSQL tidak berjalan | `sudo systemctl start postgresql` |
| Kode parkir tidak cocok | Bug logika perbandingan plat | Periksa fungsi `bersihkan_plat` agar format konsisten saat masuk dan keluar |

---

*— Akhir Panduan DPKB —*

> Panduan ini bersifat teknis dan ditujukan untuk pengembang sistem DPKB.
