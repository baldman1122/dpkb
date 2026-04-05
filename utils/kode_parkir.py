import secrets
import hashlib
import os
from dotenv import load_dotenv

load_dotenv()
SECRET = os.getenv("SECRET_KEY", "demo-secret-key-not-for-production")


def buat_kode_parkir():
    """Menghasilkan kode parkir unik 32 karakter hex secara kriptografis aman."""
    return secrets.token_hex(16)


def buat_hash_kartu(uid_kartu):
    """Menghasilkan hash SHA-256 dari UID kartu dengan SECRET_KEY sebagai salt.

    UID kartu mentah tidak pernah disimpan di database — hanya hash-nya.
    """
    return hashlib.sha256((SECRET + uid_kartu).encode()).hexdigest()
