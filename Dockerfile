# ── Imagen de producción: Dash (puerto 8050) + FastAPI (puerto 8000) ────────
# Base: Python 3.11 slim para minimizar tamaño
FROM python:3.11-slim

# Metadatos
LABEL maintainer="Modelo Macro-Fiscal Chile"
LABEL description="Panel de Simulación de Políticas Públicas — Chile"

# Variables de entorno de Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

# ── Dependencias del sistema ─────────────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# ── Dependencias Python ──────────────────────────────────────────────────────
# Copiamos solo requirements primero para aprovechar el cache de Docker
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── Código fuente ────────────────────────────────────────────────────────────
COPY src/          ./src/
COPY app.py        .
COPY servidor.py   .
COPY datos/        ./datos/

# ── Script de arranque ───────────────────────────────────────────────────────
COPY start.sh .
RUN chmod +x start.sh

# Exponer puertos internos
EXPOSE 8000 8050

CMD ["./start.sh"]
