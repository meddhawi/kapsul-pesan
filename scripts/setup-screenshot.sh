#!/usr/bin/env bash
# Siapkan lingkungan lokal untuk pengujian dan pengambilan screenshot.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -x .venv/bin/python ]]; then
  echo 'Buat .venv dengan Python 3.11 atau lebih baru terlebih dahulu.'
  exit 1
fi
.venv/bin/python -c 'import sys; assert sys.version_info >= (3, 11), "Gunakan Python 3.11 atau lebih baru."'
# Jangan menimpa konfigurasi atau kunci milik instalasi yang sudah ada.
.venv/bin/python - <<'PY'
from pathlib import Path
import os
import secrets
path = Path('.env')
if not path.exists():
    text = Path('.env.example').read_text()
    text = text.replace('replace-with-random-secret', secrets.token_hex(32))
    text = text.replace('replace-with-64-hex-characters', secrets.token_hex(32))
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as output:
        output.write(text)
    print('Konfigurasi lokal dibuat; nilai rahasia tidak ditampilkan.')
else:
    print('Konfigurasi lokal dipertahankan.')
PY
.venv/bin/python -m pip install -r requirements-dev.txt
if ! docker info >/dev/null 2>&1; then
  echo 'Docker belum dapat diakses. Jalankan OrbStack, lalu ulangi skrip ini di terminal lokal.'
  exit 1
fi
docker compose -p kapsul-screenshot -f compose.screenshot.yaml up -d --wait
# Variabel proses ini mengalahkan konfigurasi DB di .env, hanya untuk tes.
export DB_HOST=127.0.0.1 DB_PORT=3309 DB_USER=kapsul
export DB_PASSWORD=kapsul-test-demo DB_NAME=kapsul_pesan_test
.venv/bin/python -m flask --app app init-db
printf '\nLingkungan siap. Jalankan tes dengan:\n  bash scripts/test-screenshot.sh\n'
printf 'Setelah tes, jalankan server dengan:\n  bash scripts/run-screenshot.sh\n'
