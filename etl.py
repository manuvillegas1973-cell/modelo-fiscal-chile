"""CLI del pipeline ETL: descarga y carga datos macro-fiscales en SQLite.

Uso:
    python etl.py                     # carga CSV bundled (sin red)
    python etl.py --sin-descarga      # fuerza CSV bundled aunque haya red
    python etl.py --estado            # muestra estado actual de la BD
    python etl.py --limpiar           # borra la BD y recarga desde cero
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from modelo.etl.db import estado_bd
from modelo.etl.dipres import ejecutar
from modelo.etl.schema import DB_PATH, inicializar


def cmd_estado() -> None:
    est = estado_bd()
    if not est["existe"]:
        print("Base de datos no existe todavia. Corre: python etl.py")
        return
    print(f"Base de datos: {DB_PATH}")
    print(f"  Series:        {est['series']}")
    print(f"  Observaciones: {est['observaciones']}")
    print(f"  Periodo:       {est.get('anio_min')}-{est.get('anio_max')}")
    print(f"  Fuentes:       {', '.join(est['fuentes'])}")  # type: ignore[arg-type]


def cmd_etl(intentar_descarga: bool = True) -> None:
    print(f"[*] Inicializando BD: {DB_PATH}")
    con = inicializar()

    print("[*] Fuente: DIPRES IFP")
    resultado = ejecutar(con, intentar_descarga=intentar_descarga)

    print("\n[=] Resultado ETL")
    print(f"  Fuente usada:          {resultado['fuente']}")
    print(f"  Observaciones cargadas: {resultado['observaciones']}")
    if resultado["errores"]:
        print(f"  Advertencias: {resultado['errores']}")
    print(f"  Timestamp: {resultado['timestamp']}")

    con.close()
    print("\n[ok] ETL completado.")
    cmd_estado()


def cmd_limpiar() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
        print(f"[ok] BD eliminada: {DB_PATH}")
    else:
        print("[!] BD no existe, nada que limpiar.")


def main() -> None:
    parser = argparse.ArgumentParser(description="ETL macro-fiscal Chile")
    parser.add_argument("--estado",       action="store_true", help="Muestra estado de la BD")
    parser.add_argument("--sin-descarga", action="store_true", help="No intenta descargar de DIPRES")
    parser.add_argument("--limpiar",      action="store_true", help="Elimina la BD y recarga")
    args = parser.parse_args()

    if args.estado:
        cmd_estado()
    elif args.limpiar:
        cmd_limpiar()
        cmd_etl(intentar_descarga=not args.sin_descarga)
    else:
        cmd_etl(intentar_descarga=not args.sin_descarga)


if __name__ == "__main__":
    main()
