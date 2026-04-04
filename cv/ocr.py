import cv2
import easyocr
import re
import logging

logger = logging.getLogger(__name__)

# Inisialisasi EasyOCR sekali saat modul dimuat (hemat memori)
# gpu=False untuk kompatibilitas universal; ubah ke True jika ada NVIDIA CUDA
reader = easyocr.Reader(['id', 'en'], gpu=True)


def pra_proses_gambar(gambar):
    """Pre-processing gambar plat sebelum OCR.

    RF-CV-03: Konversi grayscale, resize ke tinggi 80px, binarisasi Otsu.

    Parameter:
        gambar: Numpy array gambar plat (BGR).

    Mengembalikan gambar biner siap OCR.
    """
    abu = cv2.cvtColor(gambar, cv2.COLOR_BGR2GRAY)

    # Resize ke tinggi 80px, lebar proporsional
    tinggi = 80
    skala = tinggi / abu.shape[0]
    lebar = int(abu.shape[1] * skala)
    diubah = cv2.resize(abu, (lebar, tinggi), interpolation=cv2.INTER_CUBIC)

    # Binarisasi Otsu untuk memisahkan teks dari latar
    _, biner = cv2.threshold(diubah, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    return biner


def bersihkan_plat(teks):
    """Membersihkan teks hasil OCR — hanya menyisakan A-Z dan 0-9.

    Parameter:
        teks: String mentah dari OCR.

    Mengembalikan string bersih huruf kapital dan angka saja.
    """
    return re.sub(r'[^A-Z0-9]', '', teks.upper())


def baca_plat(gambar_plat):
    """Membaca teks plat nomor dari gambar plat yang sudah di-crop.

    RF-CV-03: Menggunakan EasyOCR dengan allowlist alfanumerik.
    Hanya token dengan confidence >= 0.5 yang digunakan.

    Parameter:
        gambar_plat: Numpy array gambar plat (BGR).

    Mengembalikan string plat yang sudah dibersihkan, atau string kosong.
    """
    diproses = pra_proses_gambar(gambar_plat)
    hasil = reader.readtext(
        diproses,
        allowlist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
    )

    # Gabungkan hanya token dengan confidence >= 0.5
    teks_gabung = ' '.join([h[1] for h in hasil if h[2] >= 0.5]) #type: ignore
    plat_bersih = bersihkan_plat(teks_gabung)

    if plat_bersih:
        logger.debug('OCR terbaca: %s', plat_bersih)

    return plat_bersih
