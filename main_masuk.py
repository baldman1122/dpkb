import sys
import os
import time
import logging
from datetime import datetime

from cv.pipeline import PipelineLPR
from iot.serial_comm import KomunikasiArduino, temukan_port_arduino
from utils.kode_parkir import buat_kode_parkir, buat_hash_kartu
import db

# ============================================
# Konfigurasi Logging (log harian)
# ============================================
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(
            f'logs/dpkb_{datetime.now().strftime("%Y%m%d")}.log',
            encoding='utf-8'
        ),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('main_masuk')


def proses_masuk(uid_kartu):
    """Memproses kendaraan masuk saat kartu terdeteksi.

    RF-FLOW-01: Kartu tap -> baca plat 4 detik -> jika tidak terbaca: tolak + log
    -> jika terbaca: generate kode, hash kartu, simpan sesi, buka portal + log.
    """
    logger.info('Kartu terdeteksi: %s...', uid_kartu[:8])

    try:
        # Baca plat selama 4 detik dengan majority vote
        plat, frame = pipeline.ambil_plat_stabil(durasi_detik=4)

        if not plat:
            logger.warning('Plat tidak terbaca, akses ditolak')
            arduino.tolak_akses()
            db.catat_log_akses(
                sesi_id=None,
                jenis='masuk',
                berhasil=False,
                keterangan='Plat tidak terbaca',
                kode_kartu=buat_hash_kartu(uid_kartu)
            )
            return

        # Generate kode parkir dan hash kartu
        kode = buat_kode_parkir()
        hash_kartu = buat_hash_kartu(uid_kartu)

        # Simpan foto kendaraan
        gambar_path = ''
        if frame is not None:
            gambar_path = pipeline.kamera.simpan_gambar(frame)

        # Simpan sesi ke database
        sesi_id = db.simpan_sesi_masuk(plat, kode, hash_kartu, gambar_path)

        logger.info('Kendaraan masuk berhasil. Plat: %s, Kode: %s...', plat, kode[:8])
        arduino.buka_portal()

        # Catat log akses berhasil
        db.catat_log_akses(
            sesi_id=sesi_id,
            jenis='masuk',
            berhasil=True,
            keterangan='Kendaraan masuk berhasil',
            plat_terbaca=plat,
            kode_kartu=hash_kartu
        )

    except Exception as e:
        logger.error('Error saat proses masuk: %s', e)
        arduino.tolak_akses()


def main():
    global pipeline, arduino

    logger.info('=' * 50)
    logger.info('Memulai sistem pintu masuk DPKB')
    logger.info('=' * 50)

    # Inisialisasi database
    db.init_database()

    # Deteksi port Arduino (atau DEMO_MODE jika tanpa hardware)
    port = temukan_port_arduino()
    if not port:
        logger.error('Arduino tidak ditemukan dan mode demo gagal.')
        sys.exit(1)

    # Inisialisasi komponen
    pipeline = PipelineLPR(sumber_kamera=0)
    arduino = KomunikasiArduino(port)
    arduino.callback_kartu = proses_masuk

    logger.info('Sistem pintu masuk siap. Tekan Ctrl+C untuk berhenti.')
    print('Sistem pintu masuk siap. Tekan Ctrl+C untuk berhenti.')

    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        logger.info('Sistem pintu masuk dihentikan oleh pengguna')
    finally:
        pipeline.bebaskan()
        arduino.tutup()
        logger.info('Resource dibebaskan. Sistem berhenti.')


if __name__ == '__main__':
    main()
