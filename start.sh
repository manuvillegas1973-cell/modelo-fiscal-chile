#!/bin/bash
# Arranca FastAPI (uvicorn) y Dash (gunicorn) en paralelo dentro del contenedor.
# El proceso principal hace wait sobre ambos PID; si cualquiera cae, el contenedor termina.

set -euo pipefail

echo "[start] Iniciando FastAPI en :8000 ..."
uvicorn api.app:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 2 \
    --log-level warning \
    --no-access-log &
PID_API=$!

echo "[start] Iniciando Dash en :8050 ..."
gunicorn app:server \
    --bind 0.0.0.0:8050 \
    --workers 2 \
    --worker-class gevent \
    --timeout 120 \
    --log-level warning \
    --access-logfile - &
PID_DASH=$!

echo "[start] Ambos procesos en marcha (API PID=$PID_API, Dash PID=$PID_DASH)"

# Terminar ambos si cualquiera cae
trap "kill $PID_API $PID_DASH 2>/dev/null; exit 0" SIGTERM SIGINT

wait -n $PID_API $PID_DASH
EXIT_CODE=$?

echo "[start] Un proceso terminó (exit=$EXIT_CODE). Deteniendo el otro..."
kill $PID_API $PID_DASH 2>/dev/null || true
exit $EXIT_CODE
