"""
DEMO MODE — Simulasi IoT tanpa Arduino fisik.

Modul ini menggantikan komunikasi serial Arduino dengan simulasi keyboard.
Semua API tetap sama sehingga main_masuk.py dan main_keluar.py tidak perlu diubah.
"""

import threading
import logging

logger = logging.getLogger(__name__)

DEMO_UID_DEFAULT = "DEMO0001ABCD1234"


def temukan_port_arduino():
    """DEMO MODE: Mengembalikan port dummy (tanpa Arduino fisik)."""
    logger.info("[DEMO] Mode tanpa Arduino — menggunakan simulasi keyboard")
    return "DEMO_MODE"


class KomunikasiArduino:
    """DEMO MODE: Simulasi komunikasi Arduino menggunakan input keyboard.

    Tekan Enter untuk simulasi tap kartu dengan UID default,
    atau ketik UID kustom lalu Enter.
    """

    def __init__(self, port, baudrate=9600, timeout=2):
        self.callback_kartu = None
        self.callback_portal_tutup = None
        self._berjalan = True

        logger.info("[DEMO] Simulasi Arduino aktif (port=%s)", port)
        print("\n[DEMO] Simulasi Arduino aktif — tanpa hardware.")
        print("[DEMO] Tekan Enter untuk simulasi tap kartu RFID.\n")

        self._thread = threading.Thread(target=self._simulasi_loop, daemon=True)
        self._thread.start()

    def _simulasi_loop(self):
        """Menunggu input keyboard sebagai simulasi tap kartu RFID."""
        while self._berjalan:
            try:
                uid = input("[DEMO] Tap kartu (Enter=default / ketik UID): ").strip()
                if not uid:
                    uid = DEMO_UID_DEFAULT
                logger.info("[DEMO] Kartu disimulasikan: %s", uid[:8])
                if self.callback_kartu:
                    self.callback_kartu(uid)
            except EOFError:
                break
            except Exception as e:
                if self._berjalan:
                    logger.error("[DEMO] Error simulasi: %s", e)

    def buka_portal(self):
        """DEMO: Simulasi portal dibuka."""
        logger.info("[DEMO] >>> PORTAL DIBUKA <<<")
        print("[DEMO] >>> PORTAL DIBUKA <<<")

    def tolak_akses(self):
        """DEMO: Simulasi akses ditolak."""
        logger.info("[DEMO] >>> AKSES DITOLAK <<<")
        print("[DEMO] >>> AKSES DITOLAK <<<")

    def tutup(self):
        """Menghentikan simulasi."""
        self._berjalan = False
        logger.info("[DEMO] Simulasi Arduino ditutup")
