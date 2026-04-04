import psycopg2
import os
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


def get_koneksi():
    """Membuat dan mengembalikan koneksi baru ke database PostgreSQL."""
    return psycopg2.connect(
        host=os.getenv('DB_HOST'),
        port=os.getenv('DB_PORT'),
        dbname=os.getenv('DB_NAME'),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD')
    )


def init_database():
    """Membuat tabel dan index jika belum ada.

    Dipanggil saat startup untuk memastikan skema database siap.
    """
    with get_koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute('''
                CREATE TABLE IF NOT EXISTS sesi_parkir (
                    id SERIAL PRIMARY KEY,
                    plat_nomor VARCHAR(20) NOT NULL,
                    kode_parkir VARCHAR(64) NOT NULL UNIQUE,
                    kode_kartu VARCHAR(128) NOT NULL,
                    waktu_masuk TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    waktu_keluar TIMESTAMP,
                    status VARCHAR(10) DEFAULT 'aktif',
                    gambar_masuk TEXT,
                    gambar_keluar TEXT
                )
            ''')
            cur.execute('''
                CREATE TABLE IF NOT EXISTS log_akses (
                    id SERIAL PRIMARY KEY,
                    sesi_id INTEGER REFERENCES sesi_parkir(id),
                    jenis VARCHAR(10) NOT NULL,
                    berhasil BOOLEAN NOT NULL,
                    keterangan TEXT,
                    waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    plat_terbaca VARCHAR(20),
                    kode_kartu VARCHAR(128)
                )
            ''')
            # Index untuk mempercepat pencarian
            cur.execute('''
                CREATE INDEX IF NOT EXISTS idx_plat ON sesi_parkir(plat_nomor)
            ''')
            cur.execute('''
                CREATE INDEX IF NOT EXISTS idx_kode ON sesi_parkir(kode_parkir)
            ''')
            cur.execute('''
                CREATE INDEX IF NOT EXISTS idx_status ON sesi_parkir(status)
            ''')
            conn.commit()
    logger.info('Inisialisasi database berhasil')


# ============================================
# CRUD Sesi Parkir
# ============================================

def simpan_sesi_masuk(plat, kode_parkir, kode_kartu, gambar_path):
    """Menyimpan sesi parkir baru saat kendaraan masuk.

    Mengembalikan id sesi yang baru dibuat.
    """
    with get_koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO sesi_parkir (plat_nomor, kode_parkir, kode_kartu, gambar_masuk)'
                ' VALUES (%s, %s, %s, %s) RETURNING id',
                (plat, kode_parkir, kode_kartu, gambar_path)
            )
            sesi_id = cur.fetchone()[0]
            conn.commit()
    logger.info('Sesi masuk disimpan: plat=%s, kode=%s', plat, kode_parkir[:8])
    return sesi_id


def cari_sesi_aktif(kode_parkir):
    """Mencari sesi parkir aktif berdasarkan kode parkir.

    Mengembalikan tuple (id, plat_nomor, kode_kartu) atau None.
    """
    with get_koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                'SELECT id, plat_nomor, kode_kartu FROM sesi_parkir'
                ' WHERE kode_parkir = %s AND status = %s',
                (kode_parkir, 'aktif')
            )
            return cur.fetchone()


def cari_sesi_aktif_by_kartu(kode_kartu):
    """Mencari sesi parkir aktif berdasarkan hash kode kartu.

    Digunakan saat proses keluar — pengemudi tap kartu, sistem cari sesi aktifnya.
    Mengembalikan tuple (id, plat_nomor, kode_kartu) atau None.
    """
    with get_koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                'SELECT id, plat_nomor, kode_kartu FROM sesi_parkir'
                ' WHERE kode_kartu = %s AND status = %s',
                (kode_kartu, 'aktif')
            )
            return cur.fetchone()


def tutup_sesi(sesi_id, gambar_path):
    """Menutup sesi parkir saat kendaraan keluar.

    Mengubah status menjadi 'selesai' dan mencatat waktu keluar.
    """
    with get_koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                'UPDATE sesi_parkir SET status = %s, waktu_keluar = NOW(),'
                ' gambar_keluar = %s WHERE id = %s',
                ('selesai', gambar_path, sesi_id)
            )
            conn.commit()
    logger.info('Sesi %s ditutup', sesi_id)


# ============================================
# Log Akses (RF-DB-04)
# ============================================

def catat_log_akses(sesi_id, jenis, berhasil, keterangan, plat_terbaca=None, kode_kartu=None):
    """Mencatat setiap percobaan akses ke tabel log_akses.

    Parameter:
        sesi_id: ID sesi parkir terkait (bisa None jika belum ada sesi)
        jenis: 'masuk' atau 'keluar'
        berhasil: True jika akses diterima, False jika ditolak
        keterangan: Deskripsi singkat hasil akses
        plat_terbaca: Plat nomor yang terbaca kamera (opsional)
        kode_kartu: Hash kode kartu (opsional, hanya 8 karakter pertama untuk log)
    """
    with get_koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO log_akses (sesi_id, jenis, berhasil, keterangan, plat_terbaca, kode_kartu)'
                ' VALUES (%s, %s, %s, %s, %s, %s)',
                (sesi_id, jenis, berhasil, keterangan, plat_terbaca, kode_kartu)
            )
            conn.commit()
    level = logging.INFO if berhasil else logging.WARNING
    logger.log(level, 'Log akses: jenis=%s, berhasil=%s, keterangan=%s', jenis, berhasil, keterangan)
