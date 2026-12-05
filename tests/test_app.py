"""Uji alur aplikasi dengan MySQL khusus tes, terpisah dari database demonstrasi."""
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import pymysql
import pytest
from app import create_app, ROOT


@pytest.fixture()
def setup():
    if os.getenv('RUN_MYSQL_TESTS') != '1':
        pytest.skip('Atur RUN_MYSQL_TESTS=1 dan siapkan database kapsul_pesan_test.')
    application = create_app({'TESTING': True, 'DB_NAME': 'kapsul_pesan_test'})
    cfg = application.config
    connection = pymysql.connect(host=cfg['DB_HOST'], port=cfg['DB_PORT'], user=cfg['DB_USER'],
                                 password=cfg['DB_PASSWORD'], database=cfg['DB_NAME'],
                                 autocommit=True, cursorclass=pymysql.cursors.DictCursor)
    with connection.cursor() as cur:
        cur.execute((ROOT / 'database/schema.sql').read_text())
        # Setiap kasus dimulai dari tabel kosong pada database tes saja.
        cur.execute('DELETE FROM capsules')
    client = application.test_client()
    client.get('/')
    with client.session_transaction() as session:
        token = session['csrf']
    yield client, token, connection
    connection.close()


def payload(token, days=1, message='Pesan rahasia 🌱'):
    return dict(csrf=token, title='Kapsul pengujian', category='Harapan', message=message,
                unlock_date=(datetime.now(ZoneInfo('Asia/Jakarta')).date() + timedelta(days=days)).isoformat())


def test_crud_and_time_gate(setup):
    client, token, conn = setup
    response = client.post('/kapsul/baru', data=payload(token))
    assert response.status_code == 302
    path = response.location
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM capsules')
        row = cur.fetchone()
    assert 'Pesan rahasia' not in row['ciphertext']
    assert 'Pesan rahasia' not in client.get(path).get_data(as_text=True)
    assert client.post(path + '/buka', data={'csrf': token}).status_code == 403
    assert 'Pesan rahasia' not in client.get(path + '/edit').get_data(as_text=True)
    updated = payload(token, days=0, message='Pesan baru <script>alert(1)</script> 🌱')
    assert client.post(path + '/edit', data=updated).status_code == 302
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM capsules')
        changed = cur.fetchone()
    assert changed['nonce'] != row['nonce'] and changed['ciphertext'] != row['ciphertext']
    assert client.post(path + '/buka', data={'csrf': token}).status_code == 302
    html = client.get(path).get_data(as_text=True)
    assert 'Pesan baru &lt;script&gt;' in html and '<script>alert(1)</script>' not in html
    assert client.post(path + '/edit', data=updated).status_code == 409
    assert client.post(path + '/hapus', data={'csrf': token}).status_code == 302
    assert client.get(path).status_code == 404
    with conn.cursor() as cur:
        cur.execute('SELECT COUNT(*) AS n FROM capsules')
        assert cur.fetchone()['n'] == 0


def test_validation_csrf_and_integrity(setup):
    client, token, conn = setup
    assert client.post('/kapsul/baru', data=payload('bad')).status_code == 400
    invalid = payload(token)
    invalid['unlock_date'] = 'not-a-date'
    assert client.post('/kapsul/baru', data=invalid).status_code == 422
    invalid = payload(token, message='   ')
    assert client.post('/kapsul/baru', data=invalid).status_code == 422
    path = client.post('/kapsul/baru', data=payload(token, days=0)).location
    with conn.cursor() as cur:
        cur.execute("UPDATE capsules SET auth_tag=%s", ('0' * 64,))
    assert client.post(path + '/buka', data={'csrf': token}).status_code == 409


def test_edit_without_message_keeps_ciphertext(setup):
    client, token, conn = setup
    path = client.post('/kapsul/baru', data=payload(token)).location
    with conn.cursor() as cur:
        cur.execute('SELECT ciphertext FROM capsules')
        before = cur.fetchone()['ciphertext']
    assert client.post(path + '/edit', data=payload(token, days=2, message='')).status_code == 302
    with conn.cursor() as cur:
        cur.execute('SELECT ciphertext FROM capsules')
        assert cur.fetchone()['ciphertext'] == before


def test_invalid_edit_renders_errors_and_preserves_links(setup):
    client, token, conn = setup
    path = client.post('/kapsul/baru', data=payload(token)).location
    invalid = payload(token)
    invalid['title'] = ''
    response = client.post(path + '/edit', data=invalid)
    assert response.status_code == 422
    html = response.get_data(as_text=True)
    assert 'Judul harus berisi' in html and f'href="{path}"' in html
