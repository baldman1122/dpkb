#!/bin/bash
# ============================================
# DPKB - Backup Database Harian
# ============================================
# Menjalankan pg_dump untuk backup database PostgreSQL.
# Backup disimpan di folder /backup/ dengan format tanggal.
# File backup lebih dari 30 hari dihapus otomatis.
#
# Jadwalkan via cron (backup setiap hari pukul 02:00):
#   crontab -e
#   0 2 * * * /path/ke/dpkb/backup.sh
#
# Pastikan script ini memiliki izin eksekusi:
#   chmod +x backup.sh
# ============================================

# Direktori backup (ubah sesuai kebutuhan)
BACKUP_DIR="/backup"

# Buat direktori jika belum ada
mkdir -p "$BACKUP_DIR"

# Nama file dengan timestamp
TANGGAL=$(date +%Y%m%d_%H%M%S)
NAMA_FILE="dpkb_${TANGGAL}.sql"

# Jalankan pg_dump
pg_dump -U dpkb_user -d dpkb_db -h localhost > "${BACKUP_DIR}/${NAMA_FILE}"

# Cek apakah backup berhasil
if [ $? -eq 0 ]; then
    echo "[OK] Backup berhasil: ${BACKUP_DIR}/${NAMA_FILE}"
else
    echo "[GAGAL] Backup gagal. Periksa konfigurasi PostgreSQL."
    exit 1
fi

# Hapus backup yang lebih dari 30 hari
find "$BACKUP_DIR" -name 'dpkb_*.sql' -mtime +30 -delete
echo "[OK] Backup lama (>30 hari) dibersihkan."
