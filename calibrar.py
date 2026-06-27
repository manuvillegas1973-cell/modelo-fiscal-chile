"""Script CLI: corre el back-testing y genera el reporte HTML.

Uso:
    python calibrar.py
    python calibrar.py --anio-ini 2018 --anio-fin 2024
    BCENTRAL_USER=mi@email BCENTRAL_PASS=mi_clave python calibrar.py
"""

from __future__ import annotations

import argparse
import os
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from modelo.calibracion.backtest import correr_backtest
from modelo.calibracion.fuentes import cargar_historico
from modelo.calibracion.reporte import generar_reporte


def main() -> None:
    parser = argparse.ArgumentParser(description="Back-testing modelo macro-fiscal Chile")
    parser.add_argument("--anio-ini", type=int, default=2015)
    parser.add_argument("--anio-fin", type=int, default=2024)
    parser.add_argument("--bcentral-user", type=str, default=None)
    parser.add_argument("--bcentral-pass", type=str, default=None)
    parser.add_argument("--sin-abrir", action="store_true", help="No abrir el reporte en el navegador")
    args = parser.parse_args()

    user = args.bcentral_user or os.environ.get("BCENTRAL_USER")
    pwd = args.bcentral_pass or os.environ.get("BCENTRAL_PASS")

    print(f"[>] Cargando datos históricos {args.anio_ini}–{args.anio_fin}...")
    datos = cargar_historico(args.anio_ini, args.anio_fin, user, pwd)
    print(f"   Fuente: {datos.fuente}")

    print("[*]  Corriendo back-test...")
    resultado = correr_backtest(datos, args.anio_ini, args.anio_fin)

    print("\n[=] Resumen de métricas:")
    print(resultado.tabla_resumen().to_string())

    print("\n[+] Generando reporte HTML...")
    ruta = generar_reporte(resultado)
    print(f"   Guardado en: {ruta}")

    if not args.sin_abrir:
        webbrowser.open(ruta.as_uri())
        print("   Abriendo en el navegador...")


if __name__ == "__main__":
    main()
