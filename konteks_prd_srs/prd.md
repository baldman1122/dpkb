# PRD — Product Requirements Document
## DPKB: Deteksi Plat Kendaraan Bermotor

| Atribut | Nilai |
|---------|-------|
| Versi Dokumen | 1.0 |
| Status | Draft |
| Tanggal | 2025 |
| Penulis | Tim Produk DPKB |

---

## 1. Ringkasan Eksekutif

### 1.1 Latar Belakang

Sistem parkir konvensional yang menggunakan tiket kertas atau kartu magnetik memiliki sejumlah masalah operasional: antrian panjang saat jam sibuk, risiko kehilangan atau pemalsuan tiket, kebutuhan staf banyak, dan tidak adanya rekam jejak digital yang andal.

**DPKB (Deteksi Plat Kendaraan Bermotor)** adalah solusi sistem manajemen parkir generasi baru yang menggabungkan Computer Vision dan IoT untuk mengotomatisasi seluruh proses parkir — dari deteksi kedatangan kendaraan hingga verifikasi saat keluar — tanpa intervensi staf.

### 1.2 Visi Produk

> Membangun sistem parkir yang cerdas, aman, dan tanpa hambatan, di mana kendaraan dapat masuk dan keluar hanya dengan kartu identitas yang sudah dimiliki pengendara, tanpa tiket kertas dan tanpa antrian.

### 1.3 Nilai Proposisi

| Untuk | Masalah yang Diselesaikan | Solusi DPKB |
|-------|--------------------------|-------------|
| Pengelola Parkir | Operasi manual, staf banyak, tiket mudah hilang/dipalsukan | Otomatisasi penuh, tidak ada tiket kertas, rekam jejak digital |
| Pengendara | Antrian panjang, ribet mengurus tiket | Masuk-keluar cepat hanya dengan kartu yang sudah dimiliki |
| Administrator IT | Sistem tidak terintegrasi, sulit diaudit | Database terpusat, log akses lengkap, mudah di-maintain |

---

## 2. Tujuan Produk

### 2.1 Tujuan Bisnis

1. **Efisiensi Operasional** — Mengurangi kebutuhan staf operasional di pos parkir sebesar minimal 50% dibandingkan sistem manual.
2. **Keandalan** — Mencapai uptime sistem ≥ 99% dengan kemampuan beroperasi tanpa internet.
3. **Keamanan** — Mencegah penipuan parkir (kendaraan masuk dengan plat yang tidak terdaftar, atau menggunakan kartu orang lain).
4. **Skalabilitas** — Arsitektur yang memungkinkan ekspansi ke multi-lokasi di masa depan.

### 2.2 Metrik Keberhasilan (Key Results)

| Metrik | Target Awal (3 bulan) | Target Jangka Panjang |
|--------|-----------------------|-----------------------|
| Akurasi pembacaan plat | ≥ 85% | ≥ 95% |
| Waktu proses masuk/keluar | < 10 detik | < 5 detik |
| False positive (portal terbuka salah) | 0% | 0% |
| False negative (portal tidak terbuka saat seharusnya) | < 5% | < 1% |
| Uptime sistem | ≥ 95% | ≥ 99% |
| Waktu pemulihan setelah kegagalan | < 5 menit | < 1 menit |

---

## 3. Pengguna dan Pemangku Kepentingan

### 3.1 Persona Pengguna

#### Persona 1: Budi — Pengendara Reguler
- **Profil:** Karyawan berusia 35 tahun yang parkir setiap hari kerja.
- **Kebutuhan:** Proses masuk-keluar yang cepat tanpa repot. Tidak ingin membawa tiket kertas tambahan.
- **Perilaku:** Menggunakan kartu ATM atau KTP elektronik yang sudah selalu dibawa.
- **Ekspektasi:** Portal terbuka dalam 5 detik setelah menempelkan kartu.

#### Persona 2: Sari — Operator Parkir
- **Profil:** Petugas parkir berusia 28 tahun yang bertugas memantau sistem.
- **Kebutuhan:** Tahu saat ada masalah, bisa menangani kegagalan sederhana tanpa memanggil teknisi.
- **Perilaku:** Memantau layar komputer, menangani kendaraan yang tidak bisa masuk/keluar.
- **Ekspektasi:** Pesan error yang jelas, prosedur override manual yang mudah.

#### Persona 3: Reza — Administrator IT
- **Profil:** Teknisi IT berusia 30 tahun yang mengelola infrastruktur sistem.
- **Kebutuhan:** Sistem yang mudah di-deploy, dikonfigurasi, dan di-maintain.
- **Perilaku:** Mengakses server melalui SSH, memantau log, melakukan update.
- **Ekspektasi:** Dokumentasi lengkap, konfigurasi berbasis file `.env`, log yang informatif.

### 3.2 Pemangku Kepentingan

| Pemangku Kepentingan | Kepentingan | Tingkat Pengaruh |
|---------------------|-------------|-----------------|
| Pengelola Fasilitas Parkir | ROI, pengurangan biaya operasional | Tinggi |
| Pengendara | Kemudahan dan kecepatan akses | Tinggi |
| Tim Pengembang | Feasibilitas teknis, jadwal | Tinggi |
| Tim Keamanan Gedung | Keamanan akses, rekam jejak | Sedang |

---

## 4. Fitur Produk

### 4.1 Fitur Inti (Must Have)

#### F-01: Deteksi Plat Otomatis
**Deskripsi:** Sistem membaca plat nomor kendaraan secara real-time menggunakan kamera dan AI.

**Kriteria Penerimaan:**
- Plat terbaca dalam waktu ≤ 5 detik sejak kendaraan berhenti di depan kamera.
- Akurasi pembacaan ≥ 85% dalam kondisi pencahayaan normal (siang hari).
- Sistem menggunakan majority vote dari beberapa frame untuk memastikan akurasi.
- Plat dengan panjang < 5 karakter ditolak sebagai invalid.

**Catatan:** Akurasi dapat meningkat signifikan dengan fine-tuning model menggunakan foto dari lokasi aktual.

---

#### F-02: Verifikasi Identitas via Kartu
**Deskripsi:** Pengendara menggunakan kartu yang sudah dimiliki (KTP, ATM, atau kartu parkir) sebagai identifikasi.

**Kriteria Penerimaan:**
- Sistem membaca kartu RFID (13.56 MHz) dan NFC (untuk KTP elektronik).
- Kartu terbaca dalam waktu ≤ 1 detik setelah disentuhkan ke reader.
- UID kartu di-hash sebelum disimpan — kartu asli tidak pernah tersimpan di database.

---

#### F-03: Manajemen Sesi Parkir
**Deskripsi:** Sistem mencatat waktu masuk, membuat kode parkir unik, dan menutup sesi saat kendaraan keluar.

**Kriteria Penerimaan:**
- Setiap sesi masuk menciptakan record unik di database dengan kode yang tidak dapat diprediksi.
- Sistem menyimpan foto kendaraan saat masuk dan keluar.
- Sesi hanya dapat ditutup jika kartu DAN plat nomor cocok dengan data saat masuk.

---

#### F-04: Kontrol Portal Otomatis
**Deskripsi:** Portal membuka saat verifikasi berhasil dan menutup otomatis setelah kendaraan melintas.

**Kriteria Penerimaan:**
- Portal membuka dalam waktu ≤ 1 detik setelah keputusan dibuat.
- Portal menutup otomatis setelah 5 detik.
- LED hijau menyala saat portal terbuka, LED merah menyala saat portal tertutup.
- Buzzer berbunyi 3× saat akses ditolak.
- Sistem menggunakan prinsip **fail-safe**: jika ada error, portal **tidak** terbuka.

---

#### F-05: Pencatatan Log Akses
**Deskripsi:** Semua percobaan akses (berhasil maupun gagal) dicatat untuk keperluan audit.

**Kriteria Penerimaan:**
- Setiap percobaan akses dicatat dengan timestamp, jenis (masuk/keluar), dan status (berhasil/gagal).
- Log tidak menyimpan UID kartu lengkap atau informasi sensitif yang tidak diperlukan.
- Log dirotasi harian dan tersimpan minimal 30 hari.

---

### 4.2 Fitur Penting (Should Have)

#### F-06: Health Check Sistem
**Deskripsi:** Script untuk memeriksa kesehatan semua komponen (database, kamera, Arduino).

**Kriteria Penerimaan:**
- Menampilkan status OK/GAGAL untuk setiap komponen.
- Dapat dijalankan kapan saja tanpa mengganggu sistem yang berjalan.

---

#### F-07: Auto-Restart sebagai Layanan
**Deskripsi:** Sistem berjalan otomatis saat server menyala dan restart otomatis jika crash.

**Kriteria Penerimaan:**
- Dikonfigurasi sebagai systemd service (Linux) atau Task Scheduler (Windows).
- Restart otomatis setelah ≤ 5 detik jika proses crash.
- Sistem berjalan tanpa perlu login manual ke server.

---

#### F-08: Backup Database Otomatis
**Deskripsi:** Database di-backup secara otomatis setiap hari.

**Kriteria Penerimaan:**
- Backup dijadwalkan pukul 02.00 setiap hari via cron.
- File backup lebih dari 30 hari dihapus otomatis.
- Backup dapat digunakan untuk pemulihan sistem.

---

#### F-09: Dukungan Kamera IP (RTSP)
**Deskripsi:** Sistem mendukung kamera IP industri melalui protokol RTSP untuk implementasi nyata.

**Kriteria Penerimaan:**
- URL RTSP dapat dikonfigurasi tanpa mengubah kode (cukup ubah parameter).
- Kualitas gambar dari kamera IP ≥ 1080p untuk pembacaan plat yang akurat.

---

### 4.3 Fitur Opsional (Nice to Have)

#### F-10: Dukungan Nirkabel (MQTT/WiFi)
**Deskripsi:** Mendukung perangkat IoT yang terhubung melalui WiFi menggunakan protokol MQTT, menggantikan komunikasi serial USB.

---

#### F-11: Fine-Tuning Model YOLO
**Deskripsi:** Kemampuan melatih ulang (fine-tune) model deteksi menggunakan foto dari lokasi parkir aktual untuk meningkatkan akurasi.

---

#### F-12: Antarmuka Web Monitoring
**Deskripsi:** Dashboard web sederhana untuk memantau aktivitas parkir secara real-time.
> *Fitur ini berada di luar ruang lingkup versi 1.0.*

---

## 5. Alur Pengguna (User Flows)

### 5.1 Alur Kendaraan Masuk

```
Pengendara tiba di pintu masuk
         │
         ▼
Tempelkan kartu ke reader
         │
         ▼
[Arduino] Baca UID kartu → kirim ke Python
         │
         ▼
[Python] Mulai baca plat dari kamera (4 detik)
         │
    ┌────┴────┐
    │         │
  Plat       Plat
terbaca    tidak terbaca
    │         │
    ▼         ▼
Buat kode  Kirim TOLAK
parkir     ke Arduino
    │         │
    ▼         ▼
Simpan    Buzzer 3×
sesi DB   berbunyi
    │
    ▼
Kirim BUKA ke Arduino
    │
    ▼
Portal terbuka 5 detik
    │
    ▼
Kendaraan masuk
```

### 5.2 Alur Kendaraan Keluar

```
Pengendara di pintu keluar
         │
         ▼
Tempelkan kartu ke reader
         │
         ▼
[Arduino] Baca UID kartu → kirim ke Python
         │
         ▼
[Python] Cari sesi aktif berdasarkan hash kartu
         │
    ┌────┴────┐
    │         │
  Sesi      Tidak ada
 ditemukan   sesi aktif
    │         │
    ▼         ▼
Baca plat  Kirim TOLAK
dari kamera
    │
    ▼
Bandingkan plat kamera vs database
         │
    ┌────┴────┐
    │         │
  Cocok    Tidak cocok
    │         │
    ▼         ▼
Tutup sesi  Kirim TOLAK
di database
    │
    ▼
Kirim BUKA ke Arduino
    │
    ▼
Portal terbuka
    │
    ▼
Kendaraan keluar
```

---

## 6. Persyaratan Non-Fungsional Produk

### 6.1 Kemudahan Penggunaan (Usability)

- Pengendara tidak memerlukan pelatihan khusus — cukup tempelkan kartu yang sudah dimiliki.
- Umpan balik visual (LED merah/hijau) dan audio (buzzer) harus dapat dilihat dan didengar dalam kondisi siang hari.
- Prosedur konfigurasi awal dapat dilakukan oleh administrator IT dengan pengalaman Python dasar, mengikuti panduan `LPR_Guide.md`.

### 6.2 Keandalan dan Ketahanan

- Sistem harus toleran terhadap pembacaan plat yang tidak sempurna — menggunakan majority vote, bukan satu frame tunggal.
- Sistem tidak boleh memblokir operasi lain saat menunggu pembacaan kartu (komunikasi serial menggunakan thread daemon).
- Kegagalan kamera tidak boleh menyebabkan sistem crash total — log error dan tolak akses secara aman.

### 6.3 Keamanan Produk

- Tidak ada mekanisme "bypass" manual yang dapat dieksploitasi tanpa akses fisik ke server.
- Seluruh jalur komunikasi antara Python dan Arduino menggunakan validasi perintah sederhana di sisi Arduino (hanya `BUKA` dan `TOLAK`).
- Data kendaraan disimpan minimal yang diperlukan: plat, waktu, dan foto (tanpa data pribadi pengendara selain hash kartu).

### 6.4 Skalabilitas

| Skenario | Kapasitas yang Didukung |
|----------|------------------------|
| Kendaraan per jam | 120 kendaraan/jam (1 portal) |
| Sesi parkir aktif bersamaan | Tidak terbatas (tergantung kapasitas server) |
| Riwayat sesi yang tersimpan | Tidak terbatas (tergantung kapasitas penyimpanan) |
| Jumlah portal | Skalabel dengan menambah unit Arduino dan proses Python |

---

## 7. Batasan dan Asumsi

### 7.1 Batasan Produk

1. **Tidak ada sistem pembayaran** — DPKB v1.0 hanya mengelola akses masuk/keluar, bukan tagihan atau pembayaran.
2. **Tidak ada antarmuka web** — Monitoring dilakukan melalui log file dan health check script.
3. **Satu lokasi per deployment** — Satu instalasi hanya mengelola satu area parkir.
4. **Plat Indonesia** — Sistem dioptimalkan untuk format plat nomor Indonesia. Plat internasional atau custom tidak dijamin terbaca.
5. **Tergantung pencahayaan** — Pembacaan plat di malam hari memerlukan lampu infrared tambahan.

### 7.2 Asumsi

1. Tersedia sumber daya listrik stabil (atau UPS sebagai cadangan).
2. Kamera terpasang pada ketinggian dan sudut yang sesuai (jarak 2–4 meter, sudut ≤ 30° dari bidang plat).
3. Pengendara bersedia menggunakan kartu identitas yang ada (KTP, ATM) — tidak ada kebutuhan kartu baru.
4. Server lokal tersedia untuk menjalankan Python dan PostgreSQL.

---

## 8. Roadmap Produk

### Fase 1 — Miniatur dan Validasi (Selesai)
- Pengembangan dan pengujian semua modul menggunakan perangkat miniatur (Arduino, webcam USB, servo).
- Validasi akurasi deteksi plat dan alur masuk/keluar.
- Dokumentasi lengkap dalam `LPR_Guide.md`.

### Fase 2 — Implementasi Produksi (Target: 3 bulan)
- Migrasi dari miniatur ke perangkat industri (kamera IP, ACR122U, motor portal).
- Pengujian 72 jam non-stop.
- Konfigurasi systemd dan backup otomatis.
- Pelatihan operator.

### Fase 3 — Optimasi (Target: 6 bulan)
- Fine-tuning model YOLO dengan foto dari lokasi aktual.
- Implementasi komunikasi nirkabel (MQTT) untuk fleksibilitas pemasangan.
- Peningkatan akurasi OCR untuk kondisi cahaya rendah.

### Fase 4 — Ekspansi (Target: 12 bulan)
- Dukungan multi-lokasi dengan database terpusat (VPS).
- Dashboard web monitoring sederhana.
- Integrasi sistem pembayaran (jika diperlukan).

---

## 9. Risiko dan Mitigasi

| Risiko | Probabilitas | Dampak | Mitigasi |
|--------|-------------|--------|----------|
| Akurasi OCR rendah karena kondisi lapangan | Sedang | Tinggi | Fine-tuning model, tambah lampu IR, sesuaikan sudut kamera |
| Kegagalan hardware Arduino | Rendah | Sedang | Stok unit cadangan, prosedur penggantian cepat |
| Database crash / data corruption | Rendah | Tinggi | Backup harian otomatis, UPS, PostgreSQL replication |
| Kartu pengendara tidak terbaca | Sedang | Sedang | Prosedur manual oleh operator, dukungan berbagai jenis kartu |
| Serangan fisik pada perangkat | Rendah | Tinggi | Casing tahan cuaca + keamanan fisik gedung |
| Pemalsuan kartu | Sangat Rendah | Tinggi | Hash UID + verifikasi ganda dengan plat nomor |

---

## 10. Kriteria Rilis

Sistem dianggap siap untuk operasi penuh jika memenuhi **semua** kriteria berikut:

- [ ] Akurasi pembacaan plat ≥ 85% dalam pengujian 100 kendaraan.
- [ ] 0 insiden false positive (portal terbuka saat plat/kartu tidak cocok).
- [ ] Waktu proses masuk/keluar rata-rata < 10 detik.
- [ ] Sistem berjalan 72 jam non-stop tanpa restart manual.
- [ ] Semua checklist di `LPR_Guide.md` Bab 15 terpenuhi.
- [ ] Operator telah menerima pelatihan penggunaan dan penanganan kesalahan umum.
- [ ] Backup otomatis berjalan dan diverifikasi dapat dipulihkan.

---

*— Akhir Dokumen PRD DPKB v1.0 —*
