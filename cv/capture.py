import cv2
import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class KameraCapture:
    """Mengelola pengambilan frame dari kamera USB atau IP (RTSP).

    RF-CV-01: Mendukung webcam (indeks numerik) dan kamera IP (URL RTSP).
    Resolusi minimum 720p, direkomendasikan 1080p.
    """

    def __init__(self, sumber=0, lebar=1280, tinggi=720):
        """Inisialisasi kamera.

        Parameter:
            sumber: Indeks kamera (int) untuk USB, atau URL RTSP (str) untuk kamera IP.
            lebar: Lebar resolusi (default 1280).
            tinggi: Tinggi resolusi (default 720).
        """
        self.sumber = sumber
        self.cap = cv2.VideoCapture(sumber)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, lebar)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, tinggi)

        if not self.cap.isOpened():
            raise RuntimeError(f'Kamera tidak bisa dibuka: {sumber}')

        lebar_aktual = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        tinggi_aktual = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        logger.info(
            'Kamera dibuka: sumber=%s, resolusi=%dx%d',
            sumber, lebar_aktual, tinggi_aktual
        )

    def ambil_frame(self):
        """Mengambil satu frame dari kamera.

        Mengembalikan numpy array (frame) atau None jika gagal.
        """
        ret, frame = self.cap.read()
        if not ret:
            logger.warning('Gagal mengambil frame dari kamera')
            return None
        return frame

    def simpan_gambar(self, frame, folder='data/foto'):
        """Menyimpan frame sebagai file JPEG.

        Parameter:
            frame: Numpy array gambar dari kamera.
            folder: Direktori penyimpanan (dibuat otomatis jika belum ada).

        Mengembalikan path file yang disimpan.
        """
        os.makedirs(folder, exist_ok=True)
        nama = datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.jpg'
        path = os.path.join(folder, nama)
        cv2.imwrite(path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
        logger.info('Gambar disimpan: %s', path)
        return path

    def bebaskan(self):
        """Melepaskan resource kamera."""
        if self.cap.isOpened():
            self.cap.release()
            logger.info('Kamera dibebaskan: sumber=%s', self.sumber)
