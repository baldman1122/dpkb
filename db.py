import sqlite3
import os
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Deteksi mode: PostgreSQL jika DB_HOST ada, SQLite jika tidak
_USE_POSTGRES = bool(os.getenv("DB_HOST"))

if _USE_POSTGRES:
    import psycopg2

SQLITE_PATH = os.getenv("SQLITE_PATH", "data/dpkb_demo.db")


def get_koneksi():
    """Membuat dan mengembalikan koneksi baru ke database.

    Otomatis memilih PostgreSQL (jika DB_HOST dikonfigurasi) atau SQLite (untuk demo).
    """
    if _USE_POSTGRES:
        return psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
        )
    else:
        os.makedirs(os.path.dirname(SQLITE_PATH) or ".", exist_ok=True)
        conn = sqlite3.connect(SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        return conn


def init_database():
    """Membuat tabel dan index jika belum ada.

    Dipanggil saat startup untuk memastikan skema database siap.
    Mendukung PostgreSQL dan SQLite.
    """
    conn = get_koneksi()
    cur = conn.cursor()

    if _USE_POSTGRES:
        id_type = "SERIAL PRIMARY KEY"
        ts_default = "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
        fk_ref = "INTEGER REFERENCES sesi_parkir(id)"
    else:
        id_type = "INTEGER PRIMARY KEY AUTOINCREMENT"
        ts_default = "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
        fk_ref = "INTEGER"

    cur.execute(
        f"""
        CREATE TABLE IF NOT EXISTS sesi_parkir (
            id {id_type},
            plat_nomor VARCHAR(20) NOT NULL,
            kode_parkir VARCHAR(64) NOT NULL UNIQUE,
            kode_kartu VARCHAR(128) NOT NULL,
            waktu_masuk {ts_default},
            waktu_keluar TIMESTAMP,
            status VARCHAR(10) DEFAULT 'aktif',
            gambar_masuk TEXT,
            gambar_keluar TEXT
        )
    """
    )
    cur.execute(
        f"""
        CREATE TABLE IF NOT EXISTS log_akses (
            id {id_type},
            sesi_id {fk_ref},
            jenis VARCHAR(10) NOT NULL,
            berhasil BOOLEAN NOT NULL,
            keterangan TEXT,
            waktu {ts_default},
            plat_terbaca VARCHAR(20),
            kode_kartu VARCHAR(128)
        )
    """
    )
    cur.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_plat ON sesi_parkir(plat_nomor)
    """
    )
    cur.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_kode ON sesi_parkir(kode_parkir)
    """
    )
    cur.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_status ON sesi_parkir(status)
    """
    )
    conn.commit()
    cur.close()
    conn.close()

    mode = "PostgreSQL" if _USE_POSTGRES else f"SQLite ({SQLITE_PATH})"
    logger.info("Inisialisasi database berhasil [%s]", mode)


# ============================================
# CRUD Sesi Parkir
# ============================================


def simpan_sesi_masuk(plat, kode_parkir, kode_kartu, gambar_path):
    """Menyimpan sesi parkir baru saat kendaraan masuk.

    Mengembalikan id sesi yang baru dibuat.
    """
    conn = get_koneksi()
    cur = conn.cursor()

    if _USE_POSTGRES:
        cur.execute(
            "INSERT INTO sesi_parkir (plat_nomor, kode_parkir, kode_kartu, gambar_masuk)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (plat, kode_parkir, kode_kartu, gambar_path),
        )
        sesi_id = cur.fetchone()[0]
    else:
        cur.execute(
            "INSERT INTO sesi_parkir (plat_nomor, kode_parkir, kode_kartu, gambar_masuk)"
            " VALUES (?, ?, ?, ?)",
            (plat, kode_parkir, kode_kartu, gambar_path),
        )
        sesi_id = cur.lastrowid

    conn.commit()
    cur.close()
    conn.close()
    logger.info("Sesi masuk disimpan: plat=%s, kode=%s", plat, kode_parkir[:8])
    return sesi_id


def cari_sesi_aktif(kode_parkir):
    """Mencari sesi parkir aktif berdasarkan kode parkir.

    Mengembalikan tuple (id, plat_nomor, kode_kartu) atau None.
    """
    conn = get_koneksi()
    cur = conn.cursor()
    ph = "%s" if _USE_POSTGRES else "?"
    cur.execute(
        f"SELECT id, plat_nomor, kode_kartu FROM sesi_parkir"
        f" WHERE kode_parkir = {ph} AND status = {ph}",
        (kode_parkir, "aktif"),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row and not _USE_POSTGRES:
        return (row[0], row[1], row[2])
    return row


def cari_sesi_aktif_by_kartu(kode_kartu):
    """Mencari sesi parkir aktif berdasarkan hash kode kartu.

    Digunakan saat proses keluar — pengemudi tap kartu, sistem cari sesi aktifnya.
    Mengembalikan tuple (id, plat_nomor, kode_kartu) atau None.
    """
    conn = get_koneksi()
    cur = conn.cursor()
    ph = "%s" if _USE_POSTGRES else "?"
    cur.execute(
        f"SELECT id, plat_nomor, kode_kartu FROM sesi_parkir"
        f" WHERE kode_kartu = {ph} AND status = {ph}",
        (kode_kartu, "aktif"),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row and not _USE_POSTGRES:
        return (row[0], row[1], row[2])
    return row


def tutup_sesi(sesi_id, gambar_path):
    """Menutup sesi parkir saat kendaraan keluar.

    Mengubah status menjadi 'selesai' dan mencatat waktu keluar.
    """
    conn = get_koneksi()
    cur = conn.cursor()
    ph = "%s" if _USE_POSTGRES else "?"
    now_func = "NOW()" if _USE_POSTGRES else "datetime('now','localtime')"
    cur.execute(
        f"UPDATE sesi_parkir SET status = {ph}, waktu_keluar = {now_func},"
        f" gambar_keluar = {ph} WHERE id = {ph}",
        ("selesai", gambar_path, sesi_id),
    )
    conn.commit()
    cur.close()
    conn.close()
    logger.info("Sesi %s ditutup", sesi_id)


# ============================================
# Log Akses (RF-DB-04)
# ============================================


def catat_log_akses(
    sesi_id, jenis, berhasil, keterangan, plat_terbaca=None, kode_kartu=None
):
    """Mencatat setiap percobaan akses ke tabel log_akses."""
    conn = get_koneksi()
    cur = conn.cursor()
    ph = "%s" if _USE_POSTGRES else "?"
    cur.execute(
        f"INSERT INTO log_akses (sesi_id, jenis, berhasil, keterangan, plat_terbaca, kode_kartu)"
        f" VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph})",
        (sesi_id, jenis, berhasil, keterangan, plat_terbaca, kode_kartu),
    )
    conn.commit()
    cur.close()
    conn.close()
    level = logging.INFO if berhasil else logging.WARNING
    logger.log(
        level,
        "Log akses: jenis=%s, berhasil=%s, keterangan=%s",
        jenis,
        berhasil,
        keterangan,
    )
