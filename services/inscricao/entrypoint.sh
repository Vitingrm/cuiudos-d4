#!/bin/sh
set -e

python manage.py migrate --noinput
if [ "${SEED_DADOS:-0}" = "1" ]; then
    python manage.py seed_eventos
fi

exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers "${GUNICORN_WORKERS:-2}" \
    --access-logfile -
