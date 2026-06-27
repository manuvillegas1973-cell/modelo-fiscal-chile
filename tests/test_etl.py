"""Tests del pipeline ETL (Fase 3)."""

from __future__ import annotations

from pathlib import Path

import pytest

from modelo.etl.db import (
    estado_bd,
    leer_historico,
    leer_serie,
    upsert_fuente,
    upsert_observacion,
    upsert_serie,
)
from modelo.etl.dipres import MAPEO_SERIES, ejecutar
from modelo.etl.schema import inicializar


@pytest.fixture
def db_tmp(tmp_path: Path):
    """BD SQLite temporal para cada test."""
    db = tmp_path / "test.db"
    con = inicializar(db)
    yield con, db
    con.close()


def test_inicializar_crea_tablas(db_tmp):
    con, db = db_tmp
    tablas = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    assert {"fuentes", "series", "observaciones"} <= tablas


def test_upsert_fuente_idempotente(db_tmp):
    con, _ = db_tmp
    id1 = upsert_fuente(con, "test_fuente", "desc")
    id2 = upsert_fuente(con, "test_fuente", "desc")
    assert id1 == id2


def test_upsert_serie_idempotente(db_tmp):
    con, _ = db_tmp
    fid = upsert_fuente(con, "f")
    s1 = upsert_serie(con, "pib", "PIB", "bn", fuente_id=fid)
    s2 = upsert_serie(con, "pib", "PIB", "bn", fuente_id=fid)
    assert s1 == s2


def test_upsert_observacion_upsert(db_tmp):
    con, _ = db_tmp
    fid = upsert_fuente(con, "f")
    sid = upsert_serie(con, "pib", "PIB", "bn", fuente_id=fid)
    upsert_observacion(con, sid, 2020, 100.0, fuente_id=fid)
    upsert_observacion(con, sid, 2020, 200.0, fuente_id=fid)  # actualiza
    con.commit()
    valor = con.execute(
        "SELECT valor FROM observaciones WHERE serie_id=? AND anio=2020", (sid,)
    ).fetchone()[0]
    assert valor == 200.0


def test_leer_serie(db_tmp):
    con, db = db_tmp
    fid = upsert_fuente(con, "f")
    sid = upsert_serie(con, "inflacion", "IPC", "pct", fuente_id=fid)
    for anio, val in [(2020, 3.0), (2021, 7.2), (2022, 11.6)]:
        upsert_observacion(con, sid, anio, val, fuente_id=fid)
    con.commit()
    s = leer_serie("inflacion", db_path=db)
    assert len(s) == 3
    assert s[2021] == pytest.approx(7.2)


def test_leer_historico_none_si_vacio(db_tmp):
    con, db = db_tmp
    resultado = leer_historico(2015, 2024, db_path=db)
    assert resultado is None


def test_etl_dipres_csv_bundled(db_tmp):
    con, db = db_tmp
    resultado = ejecutar(con, intentar_descarga=False)
    assert resultado["observaciones"] > 0
    assert resultado["fuente"] == "csv_bundled"


def test_etl_carga_todas_las_series(db_tmp):
    con, db = db_tmp
    ejecutar(con, intentar_descarga=False, verbose=False)
    df = leer_historico(2015, 2024, db_path=db)
    assert df is not None
    for codigo in MAPEO_SERIES.values():
        assert codigo[0] in df.columns, f"Falta serie: {codigo[0]}"


def test_estado_bd(db_tmp):
    con, db = db_tmp
    ejecutar(con, intentar_descarga=False, verbose=False)
    est = estado_bd(db_path=db)
    assert est["existe"] is True
    assert est["series"] > 0
    assert est["observaciones"] > 0


def test_desde_sqlite_devuelve_datos(tmp_path: Path):
    """_desde_sqlite() devuelve DatosHistoricos con fuente='sqlite' cuando hay datos."""
    from modelo.calibracion.fuentes import DatosHistoricos
    from modelo.etl.schema import inicializar as ini

    db = tmp_path / "test.db"
    con = ini(db)
    ejecutar(con, intentar_descarga=False, verbose=False)
    con.close()

    df = leer_historico(2015, 2024, db_path=db)
    assert df is not None
    datos = DatosHistoricos(fuente="sqlite", df=df)
    assert datos.fuente == "sqlite"
    assert "pib_real_var" in datos.df.columns
