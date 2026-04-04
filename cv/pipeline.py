import time
import logging
from cv.capture import KameraCapture
from cv.detector import DetektorPlat
from cv.ocr import baca_plat

logger = logging.getLogger(__name__)


class PipelineLPR:
    """Pipeline lengkap License Plate Recognition: kamera → deteksi → OCR.

    Menggabungkan KameraCapture, DetektorPlat, dan OCR menjadi satu alur.
    Metode utama: ambil_plat_stabil() menggunakan majority vote untuk akurasi.
    """

    def __init__(self, sumber_kamera=0):
        """Inisialisasi pipeline LPR.

        Parameter:
            sumber_kamera: Indeks kamera (int) atau URL RTSP (str).
        """
        self.kamera = KameraCapture(sumber_kamera)
        self.detektor = DetektorPlat()
        logger.info('Pipeline LPR siap: sumber_kamera=%s', sumber_kamera)

    def proses_frame_tunggal(self, frame):
        """Memproses satu frame: deteksi plat → OCR.

        Parameter:
            frame: Numpy array gambar dari kamera.

        Mengembalikan tuple (teks_plat, confidence) atau (None, 0) jika tidak ada.
        """
        potongan = self.detektor.deteksi(frame)
        if not potongan:
            return None, 0

        # Ambil plat dengan confidence tertinggi
        gambar_terbaik, conf_terbaik = max(potongan, key=lambda x: x[1])
        teks = baca_plat(gambar_terbaik)
        return teks, conf_terbaik

    def ambil_plat_stabil(self, durasi_detik=3, minimal_cocok=5):
        """Membaca plat selama beberapa detik dan memilih hasil majority vote.

        RF-CV-04: Membaca plat selama durasi tertentu, mengumpulkan semua hasil,
        memilih teks yang paling sering muncul. Minimum 5 karakter per plat.
        Mengembalikan None jika kemunculan kurang dari minimal_cocok.

        Parameter:
            durasi_detik: Lama pembacaan dalam detik (default 3).
            minimal_cocok: Jumlah minimum kemunculan plat yang sama (default 5).

        Mengembalikan tuple (teks_plat, frame_terakhir) atau (None, None).
        """
        kandidat = {}
        batas_waktu = time.time() + durasi_detik
        frame_terakhir = None

        while time.time() < batas_waktu:
            frame = self.kamera.ambil_frame()
            if frame is None:
                continue

            frame_terakhir = frame
            plat, conf = self.proses_frame_tunggal(frame)

            # Hanya terima plat dengan panjang minimal 5 karakter
            if plat and len(plat) >= 5:
                kandidat[plat] = kandidat.get(plat, 0) + 1

        if not kandidat:
            logger.warning('Tidak ada plat terbaca selama %d detik', durasi_detik)
            return None, None

        plat_terpilih = max(kandidat, key=kandidat.get)
        jumlah = kandidat[plat_terpilih]

        logger.info(
            'Kandidat plat: %s (muncul %d kali dari %d kandidat)',
            plat_terpilih, jumlah, len(kandidat)
        )

        if jumlah < minimal_cocok:
            logger.warning(
                'Plat %s muncul %d kali, kurang dari minimal %d',
                plat_terpilih, jumlah, minimal_cocok
            )
            return None, None

        return plat_terpilih, frame_terakhir

    def bebaskan(self):
        """Melepaskan resource kamera."""
        self.kamera.bebaskan()
        logger.info('Pipeline LPR dibebaskan')
