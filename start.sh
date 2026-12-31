#!/bin/sh
set -eu
if [ -n "${DATABASE_URL:-}" ] && [ -n "${DARWIN_ACCESS_KEY:-}" ]; then
  python3 manage.py migrate --noinput
  (
    while true; do
      python3 -u manage.py worker || echo "Worker stopped. Retrying in five seconds." >&2
      sleep 5
    done
  ) &
fi
exec gunicorn hosted:app --bind "0.0.0.0:${PORT:-8000}" --workers 1 --threads 4 --timeout 60
