import serial
import serial.tools.list_ports
import time
import threading
import logging

logger = logging.getLogger(__name__)


def temukan_port_arduino():
    """Mendeteksi port Arduino secara otomatis.

    RF-IOT-04: Mencari port berdasarkan deskripsi yang mengandung
    'Arduino', 'ttyACM', atau 'CH340' (driver umum Arduino clone).

    Mengembalikan string nama port (misal 'COM3' atau '/dev/ttyACM0') atau None.
    """
    for port in serial.tools.list_ports.comports():
        if any(kata in port.description for kata in ('Arduino', 'CH340', 'FTDI')):
            logger.info('Arduino ditemukan di %s (%s)', port.device, port.description)
            return port.device
        if 'ttyACM' in port.device or 'ttyUSB' in port.device:
            logger.info('Arduino ditemukan di %s (%s)', port.device, port.description)
            return port.device

    logger.warning('Arduino tidak ditemukan. Periksa koneksi USB.')
    return None


class KomunikasiArduino:
    """Mengelola komunikasi serial Python <-> Arduino.

    RF-IOT-02: Baudrate 9600, thread daemon untuk pembacaan non-blocking.
    Python mengirim: BUKA, TOLAK.
    Arduino mengirim: SIAP, KARTU:<UID_HEX>, PORTAL_TUTUP.
    """

    def __init__(self, port, baudrate=9600, timeout=2):
        """Inisialisasi koneksi serial ke Arduino.

        Parameter:
            port: Nama port serial (misal 'COM3' atau '/dev/ttyACM0').
            baudrate: Kecepatan komunikasi (default 9600, jangan diubah tanpa update Arduino).
            timeout: Timeout baca dalam detik.
        """
        self.ser = serial.Serial(port, baudrate, timeout=timeout)
        time.sleep(2)  # Tunggu Arduino reset setelah koneksi serial dibuka

        self.callback_kartu = None
        self.callback_portal_tutup = None
        self._berjalan = True

        self._thread = threading.Thread(target=self._baca_loop, daemon=True)
        self._thread.start()

        logger.info('Koneksi serial dibuka: port=%s, baudrate=%d', port, baudrate)

    def _baca_loop(self):
        """Loop pembacaan data dari Arduino di thread terpisah (daemon)."""
        while self._berjalan:
            try:
                baris = self.ser.readline().decode('utf-8').strip()
                if not baris:
                    continue

                if baris == 'SIAP':
                    logger.info('Arduino siap')

                elif baris.startswith('KARTU:'):
                    uid = baris.split(':', 1)[1]
                    logger.info('Kartu terdeteksi: %s...', uid[:8])
                    if self.callback_kartu:
                        self.callback_kartu(uid)

                elif baris == 'PORTAL_TUTUP':
                    logger.info('Portal telah ditutup')
                    if self.callback_portal_tutup:
                        self.callback_portal_tutup()

                else:
                    logger.debug('Data serial tidak dikenal: %s', baris)

            except Exception as e:
                if self._berjalan:
                    logger.error('Error membaca serial: %s', e)

    def kirim_perintah(self, perintah):
        """Mengirim perintah ke Arduino.

        Parameter:
            perintah: String perintah ('BUKA' atau 'TOLAK').
        """
        self.ser.write((perintah + '\n').encode('utf-8'))
        logger.info('Perintah dikirim: %s', perintah)

    def buka_portal(self):
        """Mengirim perintah BUKA ke Arduino."""
        self.kirim_perintah('BUKA')

    def tolak_akses(self):
        """Mengirim perintah TOLAK ke Arduino."""
        self.kirim_perintah('TOLAK')

    def tutup(self):
        """Menutup koneksi serial dan menghentikan thread pembacaan."""
        self._berjalan = False
        if self.ser.is_open:
            self.ser.close()
            logger.info('Koneksi serial ditutup')
