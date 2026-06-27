"""Lanzador del servidor REST.

Uso:
    python servidor.py                # puerto 8000
    python servidor.py --puerto 8080
    python servidor.py --recarga      # hot-reload (desarrollo)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor REST Modelo Macro-Fiscal Chile")
    parser.add_argument("--puerto", type=int, default=8000, help="Puerto HTTP (default: 8000)")
    parser.add_argument("--host",   default="127.0.0.1",   help="Host (default: 127.0.0.1)")
    parser.add_argument("--recarga", action="store_true",  help="Hot-reload para desarrollo")
    args = parser.parse_args()

    print(f"[*] Servidor en http://{args.host}:{args.puerto}")
    print(f"[*] Documentacion: http://{args.host}:{args.puerto}/docs")

    uvicorn.run(
        "api.app:app",
        host=args.host,
        port=args.puerto,
        reload=args.recarga,
    )


if __name__ == "__main__":
    main()
