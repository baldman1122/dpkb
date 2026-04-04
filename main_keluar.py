import sys
import os
import time
import logging
from datetime import datetime

from cv.pipeline import PipelineLPR
from iot.serial_comm import KomunikasiArduino, temukan_port_arduino
from utils.kode_parkir import buat_hash_kartu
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
logger = logging.getLogger('main_keluar')


def proses_keluar(uid_kartu):
    """Memproses kendaraan keluar saat kartu terdeteksi.

    RF-FLOW-02: Kartu tap -> hash kartu -> cari sesi aktif -> jika tidak ada: tolak
    -> baca plat 4 detik -> bandingkan plat -> jika cocok: tutup sesi, buka portal.
    """
    logger.info('Kartu keluar terdeteksi: %s...', uid_kartu[:8])

    try:
        hash_kartu = buat_hash_kartu(uid_kartu)

        # Cari sesi aktif berdasarkan hash kartu
        sesi = db.cari_sesi_aktif_by_kartu(hash_kartu)
        if not sesi:
            logger.warning('Tidak ada sesi aktif untuk kartu ini')
            arduino.tolak_akses()
            db.catat_log_akses(
                sesi_id=None,
                jenis='keluar',
                berhasil=False,
                keterangan='Tidak ada sesi aktif untuk kartu ini',
                kode_kartu=hash_kartu
            )
            return

        sesi_id, plat_db, _ = sesi

        # Baca plat dari kamera selama 4 detik
        plat_kamera, frame = pipeline.ambil_plat_stabil(durasi_detik=4)

        if not plat_kamera:
            logger.warning('Plat tidak terbaca saat keluar')
            arduino.tolak_akses()
            db.catat_log_akses(
                sesi_id=sesi_id,
                jenis='keluar',
                berhasil=False,
                keterangan='Plat tidak terbaca saat keluar',
                kode_kartu=hash_kartu
            )
            return

        # Bandingkan plat kamera dengan plat di database
        if plat_kamera != plat_db:
            logger.warning(
                'Plat tidak cocok: kamera=%s, database=%s',
                plat_kamera, plat_db
            )
            arduino.tolak_akses()
            db.catat_log_akses(
                sesi_id=sesi_id,
                jenis='keluar',
                berhasil=False,
                keterangan=f'Plat tidak cocok: kamera={plat_kamera}, db={plat_db}',
                plat_terbaca=plat_kamera,
                kode_kartu=hash_kartu
            )
            return

        # Plat cocok — simpan foto keluar dan tutup sesi
        gambar_path = ''
        if frame is not None:
            gambar_path = pipeline.kamera.simpan_gambar(frame)

        db.tutup_sesi(sesi_id, gambar_path)

        logger.info('Kendaraan keluar berhasil. Plat: %s', plat_db)
        arduino.buka_portal()

        db.catat_log_akses(
            sesi_id=sesi_id,
            jenis='keluar',
            berhasil=True,
            keterangan='Kendaraan keluar berhasil',
            plat_terbaca=plat_kamera,
            kode_kartu=hash_kartu
        )

    except Exception as e:
        logger.error('Error saat proses keluar: %s', e)
        arduino.tolak_akses()


def main():
    global pipeline, arduino

    logger.info('=' * 50)
    logger.info('Memulai sistem pintu keluar DPKB')
    logger.info('=' * 50)

    # Inisialisasi database
    db.init_database()

    # Deteksi port Arduino (atau DEMO_MODE jika tanpa hardware)
    port = temukan_port_arduino()
    if not port:
        logger.error('Arduino tidak ditemukan dan mode demo gagal.')
        sys.exit(1)

    # Inisialisasi komponen (kamera index 1 untuk pintu keluar)
    pipeline = PipelineLPR(sumber_kamera=1)
    arduino = KomunikasiArduino(port)
    arduino.callback_kartu = proses_keluar

    logger.info('Sistem pintu keluar siap. Tekan Ctrl+C untuk berhenti.')
    print('Sistem pintu keluar siap. Tekan Ctrl+C untuk berhenti.')

    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        logger.info('Sistem pintu keluar dihentikan oleh pengguna')
    finally:
        pipeline.bebaskan()
        arduino.tutup()
        logger.info('Resource dibebaskan. Sistem berhenti.')


if __name__ == '__main__':
    main()
