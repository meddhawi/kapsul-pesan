#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export DB_HOST=127.0.0.1 DB_PORT=3309 DB_USER=kapsul
export DB_PASSWORD=kapsul-test-demo DB_NAME=kapsul_pesan_test
# Gunakan data fiktif saat membuat kapsul melalui browser.
exec .venv/bin/python -m flask --app app run --host 127.0.0.1 --port 5056
