import base64
import pytest
from crypto import decrypt, encrypt, xor_bytes

KEY = bytes(range(32))


def test_lecture_vector():
    assert xor_bytes(b'HELLO', b'XMCKL') == bytes([16, 8, 15, 7, 3])


@pytest.mark.parametrize('message', ['', 'Halo, diriku! 🌱\nSemangat.', 'a' * 16000])
def test_roundtrip(message):
    assert decrypt(encrypt(message, KEY), KEY) == message


def test_unique_nonce_and_ciphertext():
    a, b = encrypt('pesan sama', KEY), encrypt('pesan sama', KEY)
    assert a['nonce'] != b['nonce'] and a['ciphertext'] != b['ciphertext']


@pytest.mark.parametrize('field', ['ciphertext', 'nonce', 'auth_tag'])
def test_tamper_rejected(field):
    record = encrypt('rahasia', KEY)
    record[field] = ('A' if record[field][0] != 'A' else 'B') + record[field][1:]
    with pytest.raises(ValueError):
        decrypt(record, KEY)


def test_wrong_key():
    with pytest.raises(ValueError):
        decrypt(encrypt('rahasia', KEY), bytes(reversed(KEY)))
