#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Tes mengosongkan tabel capsules hanya di database khusus tes ini.
export DB_HOST=127.0.0.1 DB_PORT=3309 DB_USER=kapsul
export DB_PASSWORD=kapsul-test-demo DB_NAME=kapsul_pesan_test
RUN_MYSQL_TESTS=1 .venv/bin/python -m pytest -q
