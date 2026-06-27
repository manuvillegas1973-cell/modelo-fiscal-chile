"""Operaciones de lectura/escritura sobre la base SQLite."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

from modelo.etl.schema import DB_PATH, conectar

# ---------------------------------------------------------------------------
# Escritura
# ---------------------------------------------------------------------------


def upsert_fuente(
    con: sqlite3.Connection,
    nombre: str,
    descripcion: str = "",
    url: str = "",
) -> int:
    """Inserta o actualiza una fuente y devuelve su id."""
    ahora = datetime.now().isoformat(timespec="seconds")
    cur = con.execute(
        "SELECT id FROM fuentes WHERE nombre = ?", (nombre,)
    )
    row = cur.fetchone()
    if row:
        con.execute(
            "UPDATE fuentes SET descargado_en=?, url=? WHERE id=?",
            (ahora, url, row["id"]),
        )
        return int(row["id"])
    cur = con.execute(
        "INSERT INTO fuentes(nombre, descripcion, url, descargado_en) VALUES(?,?,?,?)",
        (nombre, descripcion, url, ahora),
    )
    return cur.lastrowid or 0


def upsert_serie(
    con: sqlite3.Connection,
    codigo: str,
    nombre: str,
    unidad: str,
    frecuencia: str = "anual",
    fuente_id: int | None = None,
) -> int:
    """Inserta o devuelve el id de una serie."""
    cur = con.execute("SELECT id FROM series WHERE codigo = ?", (codigo,))
    row = cur.fetchone()
    if row:
        return int(row["id"])
    cur = con.execute(
        "INSERT INTO series(codigo, nombre, unidad, frecuencia, fuente_id) VALUES(?,?,?,?,?)",
        (codigo, nombre, unidad, frecuencia, fuente_id),
    )
    return cur.lastrowid or 0


def upsert_observacion(
    con: sqlite3.Connection,
    serie_id: int,
    anio: int,
    valor: float,
    trimestre: int | None = None,
    fuente_id: int | None = None,
) -> None:
    """Inserta o reemplaza una observación (upsert por serie+anio+trimestre).

    Usa INSERT OR REPLACE para compatibilidad con índices únicos parciales
    (partial indexes no admiten la cláusula ON CONFLICT(cols)).
    """
    # Buscar id existente para preservar cargado_en si se quiere, pero OR REPLACE
    # elimina+reinserta — suficiente para el caso de uso ETL.
    con.execute(
        """INSERT OR REPLACE INTO observaciones(serie_id, anio, trimestre, valor, fuente_id)
           VALUES(?,?,?,?,?)""",
        (serie_id, anio, trimestre, valor, fuente_id),
    )


def cargar_dataframe(
    df: pd.DataFrame,
    con: sqlite3.Connection,
    fuente_id: int,
    mapeo: dict[str, tuple[str, str, str]],
) -> int:
    """Carga un DataFrame en la BD.

    Args:
        df: DataFrame con índice = anio y columnas = variables.
        con: Conexión SQLite.
        fuente_id: ID de la fuente de datos.
        mapeo: {col_df: (codigo_serie, nombre_serie, unidad)}.

    Returns:
        Número de observaciones insertadas/actualizadas.
    """
    n = 0
    for col, (codigo, nombre, unidad) in mapeo.items():
        if col not in df.columns:
            continue
        sid = upsert_serie(con, codigo, nombre, unidad, fuente_id=fuente_id)
        for anio, valor in df[col].items():
            if pd.notna(valor):
                upsert_observacion(con, sid, int(anio), float(valor), fuente_id=fuente_id)
                n += 1
    return n


# ---------------------------------------------------------------------------
# Lectura
# ---------------------------------------------------------------------------


def leer_serie(
    codigo: str,
    anio_ini: int | None = None,
    anio_fin: int | None = None,
    db_path: Path = DB_PATH,
) -> pd.Series:
    """Lee una serie de la BD como pd.Series con índice anual."""
    con = conectar(db_path)
    query = """
        SELECT o.anio, o.valor
        FROM observaciones o
        JOIN series s ON s.id = o.serie_id
        WHERE s.codigo = ?
          AND o.trimestre IS NULL
    """
    params: list[object] = [codigo]
    if anio_ini:
        query += " AND o.anio >= ?"
        params.append(anio_ini)
    if anio_fin:
        query += " AND o.anio <= ?"
        params.append(anio_fin)
    query += " ORDER BY o.anio"
    rows = con.execute(query, params).fetchall()
    con.close()
    if not rows:
        return pd.Series(dtype=float, name=codigo)
    return pd.Series(
        {r["anio"]: r["valor"] for r in rows},
        name=codigo,
        dtype=float,
    )


def leer_historico(
    anio_ini: int = 2015,
    anio_fin: int = 2024,
    db_path: Path = DB_PATH,
) -> pd.DataFrame | None:
    """Lee todas las series anuales del período como DataFrame.

    Returns None si la BD no existe o está vacía.
    """
    if not db_path.exists():
        return None
    con = conectar(db_path)
    cur = con.execute("SELECT COUNT(*) AS n FROM observaciones")
    if cur.fetchone()["n"] == 0:
        con.close()
        return None
    query = """
        SELECT s.codigo, o.anio, o.valor
        FROM observaciones o
        JOIN series s ON s.id = o.serie_id
        WHERE o.trimestre IS NULL
          AND o.anio BETWEEN ? AND ?
        ORDER BY o.anio
    """
    rows = con.execute(query, (anio_ini, anio_fin)).fetchall()
    con.close()
    if not rows:
        return None
    data: dict[str, dict[int, float]] = {}
    for r in rows:
        data.setdefault(r["codigo"], {})[r["anio"]] = r["valor"]
    df = pd.DataFrame(data)
    df.index.name = "anio"
    return df.loc[anio_ini:anio_fin] if not df.empty else None


def estado_bd(db_path: Path = DB_PATH) -> dict[str, object]:
    """Devuelve un resumen del estado de la base de datos."""
    if not db_path.exists():
        return {"existe": False, "series": 0, "observaciones": 0, "fuentes": []}
    con = conectar(db_path)
    n_series = con.execute("SELECT COUNT(*) FROM series").fetchone()[0]
    n_obs = con.execute("SELECT COUNT(*) FROM observaciones").fetchone()[0]
    fuentes = [r["nombre"] for r in con.execute("SELECT nombre FROM fuentes").fetchall()]
    anio_min = con.execute("SELECT MIN(anio) FROM observaciones").fetchone()[0]
    anio_max = con.execute("SELECT MAX(anio) FROM observaciones").fetchone()[0]
    con.close()
    return {
        "existe": True,
        "series": n_series,
        "observaciones": n_obs,
        "fuentes": fuentes,
        "anio_min": anio_min,
        "anio_max": anio_max,
    }
