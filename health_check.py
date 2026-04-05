import sys

import cv2

import db
from iot.serial_comm import temukan_port_arduino


def cek_database():
    """Memeriksa koneksi ke database (PostgreSQL atau SQLite)."""
    try:
        conn = db.get_koneksi()
        conn.close()
        mode = "PostgreSQL" if db._USE_POSTGRES else f"SQLite ({db.SQLITE_PATH})"
        return f"OK [{mode}]"
    except Exception as e:
        return f"GAGAL: {e}"


def cek_kamera(indeks=0):
    """Memeriksa apakah kamera bisa dibuka."""
    try:
        cap = cv2.VideoCapture(indeks)
        if cap.isOpened():
            cap.release()
            return "OK"
        return "GAGAL: kamera tidak bisa dibuka"
    except Exception as e:
        return f"GAGAL: {e}"


def cek_arduino():
    """Memeriksa apakah Arduino terdeteksi di port serial."""
    port = temukan_port_arduino()
    if port == "DEMO_MODE":
        return "OK [DEMO MODE — tanpa hardware]"
    if port:
        return f"OK ({port})"
    return "GAGAL: Arduino tidak ditemukan"


def cek_tabel_database():
    """Memeriksa apakah tabel yang diperlukan sudah ada."""
    try:
        conn = db.get_koneksi()
        cur = conn.cursor()

        if db._USE_POSTGRES:
            cur.execute(
                "SELECT table_name FROM information_schema.tables"
                " WHERE table_schema = 'public' AND table_name IN (%s, %s)",
                ("sesi_parkir", "log_akses"),
            )
            tabel = [row[0] for row in cur.fetchall()]
        else:
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
                " AND name IN ('sesi_parkir', 'log_akses')"
            )
            tabel = [row[0] for row in cur.fetchall()]

        cur.close()
        conn.close()

        if "sesi_parkir" in tabel and "log_akses" in tabel:
            return "OK (sesi_parkir, log_akses)"
        hilang = []
        if "sesi_parkir" not in tabel:
            hilang.append("sesi_parkir")
        if "log_akses" not in tabel:
            hilang.append("log_akses")
        return f'GAGAL: tabel tidak ditemukan: {", ".join(hilang)}'
    except Exception as e:
        return f"GAGAL: {e}"


def cek_sistem():
    """Menjalankan semua pemeriksaan kesehatan sistem (F-06).

    Mengembalikan True jika semua komponen OK, False jika ada yang gagal.
    """
    komponen = {
        "Database": cek_database(),
        "Tabel Database": cek_tabel_database(),
        "Kamera Masuk (0)": cek_kamera(0),
        "Kamera Keluar (1)": cek_kamera(1),
        "Arduino": cek_arduino(),
    }

    print("=" * 50)
    print("  DPKB - Pemeriksaan Kesehatan Sistem")
    print("=" * 50)

    semua_ok = True
    for nama, status in komponen.items():
        ikon = "[OK]" if status.startswith("OK") else "[GAGAL]"
        if not status.startswith("OK"):
            semua_ok = False
        print(f"  {ikon} {nama}: {status}")

    print("=" * 50)
    if semua_ok:
        print("  Semua komponen berjalan normal.")
    else:
        print("  Ada komponen yang bermasalah. Periksa keterangan di atas.")
    print("=" * 50)

    return semua_ok


if __name__ == "__main__":
    ok = cek_sistem()
    sys.exit(0 if ok else 1)
