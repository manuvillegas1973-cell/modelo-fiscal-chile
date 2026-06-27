#!/bin/bash
# Script de despliegue para el Panel Macro-Fiscal Chile.
# Uso:
#   ./deploy.sh up       — construye imagen y levanta los contenedores
#   ./deploy.sh down     — detiene y elimina los contenedores
#   ./deploy.sh restart  — reinicia la aplicación
#   ./deploy.sh logs     — muestra logs en tiempo real
#   ./deploy.sh status   — estado de los contenedores

set -euo pipefail

COMPOSE="docker compose"
PROJECT="macrofiscal"

case "${1:-help}" in

  up)
    echo "[deploy] Construyendo imagen..."
    $COMPOSE build --no-cache
    echo "[deploy] Levantando servicios..."
    $COMPOSE up -d
    echo ""
    echo "Dashboard:  http://localhost"
    echo "API REST:   http://localhost/v1/salud"
    echo "Swagger UI: http://localhost/docs"
    ;;

  down)
    echo "[deploy] Deteniendo servicios..."
    $COMPOSE down
    ;;

  restart)
    $COMPOSE restart app
    ;;

  logs)
    $COMPOSE logs -f --tail=100
    ;;

  status)
    $COMPOSE ps
    ;;

  help|*)
    echo "Uso: $0 {up|down|restart|logs|status}"
    exit 1
    ;;
esac
