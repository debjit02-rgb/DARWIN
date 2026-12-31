#!/bin/sh
set -eu
if [ -n "${DATABASE_URL:-}" ] && [ -n "${DARWIN_ACCESS_KEY:-}" ]; then
  python3 manage.py migrate --noinput
  python3 manage.py worker &
fi
exec gunicorn hosted:app --bind "0.0.0.0:${PORT:-8000}" --workers 1 --threads 4 --timeout 60
