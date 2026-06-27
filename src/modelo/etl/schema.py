"""Esquema SQLite y conexión a la base de datos."""

from __future__ import annotations

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent.parent / "datos" / "macrofiscal.db"

# DDL — tablas principales
_DDL = """
CREATE TABLE IF NOT EXISTS fuentes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre      TEXT NOT NULL,           -- "dipres_ifp", "bcentral", "sii", "csv_bundled"
    descripcion TEXT,
    url         TEXT,
    descargado_en TEXT                   -- ISO datetime
);

CREATE TABLE IF NOT EXISTS series (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo      TEXT NOT NULL UNIQUE,    -- ej. "pib_nominal", "gasto_total"
    nombre      TEXT NOT NULL,
    unidad      TEXT,                    -- "billones_clp", "pct_pib", "pct_anual"
    frecuencia  TEXT DEFAULT 'anual',    -- "anual" | "trimestral" | "mensual"
    fuente_id   INTEGER REFERENCES fuentes(id)
);

CREATE TABLE IF NOT EXISTS observaciones (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    serie_id    INTEGER NOT NULL REFERENCES series(id),
    anio        INTEGER NOT NULL,
    trimestre   INTEGER,                 -- NULL si es anual
    valor       REAL NOT NULL,
    fuente_id   INTEGER REFERENCES fuentes(id),
    cargado_en  TEXT DEFAULT (datetime('now'))
);

-- Partial unique indexes so NULL trimestre (anual) conflicts correctly
CREATE UNIQUE INDEX IF NOT EXISTS idx_obs_anual ON observaciones(serie_id, anio)
    WHERE trimestre IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS idx_obs_trimestral ON observaciones(serie_id, anio, trimestre)
    WHERE trimestre IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_obs_serie_anio ON observaciones(serie_id, anio);
"""


def conectar(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Abre (o crea) la base de datos y devuelve una conexión con row_factory."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    return con


def inicializar(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Crea el esquema si no existe. Devuelve la conexión."""
    con = conectar(db_path)
    con.executescript(_DDL)
    con.commit()
    return con
