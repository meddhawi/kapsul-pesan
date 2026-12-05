"""Enkripsi pesan dengan Stream XOR untuk tugas kuliah.

Keystream adalah aliran kunci yang dibentuk dengan HMAC-SHA256.
Ciphertext adalah hasil enkripsi pesan. Konstruksi ini untuk pembelajaran,
bukan cipher standar untuk penggunaan produksi.
"""
import base64
import hashlib
import hmac
import secrets


def xor_bytes(data: bytes, stream: bytes) -> bytes:
    """Terapkan XOR per byte; aliran yang sama juga dapat mengembalikan pesan asli."""
    if len(data) != len(stream):
        raise ValueError("Panjang pesan dan aliran kunci harus sama.")
    return bytes(a ^ b for a, b in zip(data, stream))


def keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    # Setiap blok HMAC-SHA256 berisi 32 byte. Jumlah blok dibulatkan ke atas
    # agar cukup untuk seluruh pesan, lalu kelebihan byte dipotong.
    # Label membedakan penggunaan kunci untuk aliran kunci dan tag integritas.
    blocks = [
        hmac.digest(
            key,
            b"kapsul-stream-v1" + nonce + i.to_bytes(8, "big"),
            hashlib.sha256,
        )
        for i in range((length + 31) // 32)
    ]
    return b"".join(blocks)[:length]


def encrypt(message: str, key: bytes) -> dict:
    """Enkripsi pesan dan siapkan ciphertext, nonce, serta tag untuk MySQL."""
    if len(key) != 32:
        raise ValueError("Kunci harus 32 byte.")
    # Nonce adalah nilai acak baru per enkripsi, agar pesan yang sama
    # tidak selalu memakai aliran kunci yang sama.
    nonce = secrets.token_bytes(16)
    raw = message.encode("utf-8")
    encrypted = xor_bytes(raw, keystream(key, nonce, len(raw)))
    tag = hmac.digest(key, b"kapsul-tag-v1" + nonce + encrypted, hashlib.sha256)
    # Base64 hanya mengubah byte hasil enkripsi menjadi teks untuk penyimpanan.
    return {
        "ciphertext": base64.b64encode(encrypted).decode("ascii"),
        "nonce": nonce.hex(),
        "auth_tag": tag.hex(),
    }


def decrypt(record: dict, key: bytes) -> str:
    """Periksa tag integritas sebelum mengembalikan pesan asli."""
    try:
        nonce = bytes.fromhex(record["nonce"])
        encrypted = base64.b64decode(record["ciphertext"], validate=True)
        supplied = bytes.fromhex(record["auth_tag"])
        expected = hmac.digest(key, b"kapsul-tag-v1" + nonce + encrypted, hashlib.sha256)
        # Tag memeriksa nonce dan ciphertext, bukan judul atau tanggal kapsul.
        if (
            len(key) != 32
            or len(nonce) != 16
            or not hmac.compare_digest(supplied, expected)
        ):
            raise ValueError("Integritas pesan atau kunci tidak sesuai.")
        return xor_bytes(encrypted, keystream(key, nonce, len(encrypted))).decode("utf-8")
    except (ValueError, UnicodeError, KeyError) as exc:
        raise ValueError("Pesan tidak dapat diverifikasi. Periksa kunci dan data kapsul.") from exc
