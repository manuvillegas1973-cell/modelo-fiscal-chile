"""Carga de datos históricos: BCCh SDMX API con fallback a CSV bundled.

Uso:
    from modelo.calibracion.fuentes import cargar_historico
    df = cargar_historico(2015, 2024)          # usa CSV bundled
    df = cargar_historico(2015, 2024,
                          bcentral_user="...",
                          bcentral_pass="...")  # intenta API primero
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Series SDMX del BCCh que consumimos
# ---------------------------------------------------------------------------
# Códigos obtenidos del catálogo si3.bcentral.cl
SERIES_BCENTRAL = {
    "pib_real_var":          "F032.PIB.FLU.R.CLP.EP09.Z.Z.0.T",   # PIB real, var. anual %
    "pib_nominal":           "F032.PIB.FLU.N.CLP.EP09.Z.Z.0.T",   # PIB nominal miles de millones
    "inflacion":             "F074.IPC.IPC1.IDX.M.EP09.Z.Z.0.M",  # IPC variación anual
    "tpm_cierre":            "F002.BCO.TAB.N.7.90.TIN.Z.Z.D",      # TPM cierre año
}

_CSV_BUNDLED = Path(__file__).parent.parent.parent.parent / "datos" / "historico_chile_2015_2024.csv"
_BCENTRAL_URL = "https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx"


@dataclass
class DatosHistoricos:
    fuente: str       # "bcentral_api" | "csv_bundled"
    df: pd.DataFrame  # columnas = variables, índice = anio (int)


def _desde_csv(anio_ini: int, anio_fin: int) -> DatosHistoricos:
    df = pd.read_csv(_CSV_BUNDLED, index_col="anio")
    df = df.loc[anio_ini:anio_fin]
    return DatosHistoricos(fuente="csv_bundled", df=df)


def _desde_api(
    anio_ini: int,
    anio_fin: int,
    user: str,
    password: str,
) -> DatosHistoricos:
    """Descarga series del BCCh vía REST/JSON y las normaliza a DataFrame anual."""
    import json
    import urllib.parse
    import urllib.request

    fecha_ini = f"{anio_ini}-01-01"
    fecha_fin = f"{anio_fin}-12-31"

    resultados: dict[str, dict[int, float]] = {}

    for nombre, serie_id in SERIES_BCENTRAL.items():
        params = urllib.parse.urlencode({
            "user": user,
            "pass": password,
            "firstdate": fecha_ini,
            "lastdate": fecha_fin,
            "timeseries": serie_id,
            "function": "GetSeries",
        })
        url = f"{_BCENTRAL_URL}?{params}"
        with urllib.request.urlopen(url, timeout=15) as resp:
            data = json.loads(resp.read())

        if data.get("Codigo", -1) != 0:
            raise RuntimeError(
                f"BCCh API error para '{nombre}': {data.get('Descripcion', 'desconocido')}"
            )

        obs = data["Series"]["Obs"]
        # Agregar a anual tomando el último dato del año (diciembre o Q4)
        serie_anual: dict[int, float] = {}
        for punto in obs:
            fecha_str: str = punto["indexDateString"]
            valor_str: str = punto["value"]
            try:
                anio = int(fecha_str[:4])
                valor = float(valor_str.replace(",", "."))
                serie_anual[anio] = valor  # sobrescribe con el más reciente del año
            except (ValueError, KeyError):
                continue
        resultados[nombre] = serie_anual

    # Construir DataFrame
    df = pd.DataFrame(resultados)
    df.index.name = "anio"
    df = df.loc[anio_ini:anio_fin]

    # Las columnas recaudacion, gasto, balance, deuda no están en la API configurada
    # — se completan desde el CSV bundled para esas variables fiscales
    df_csv = pd.read_csv(_CSV_BUNDLED, index_col="anio").loc[anio_ini:anio_fin]
    for col in ["recaudacion", "gasto", "balance_efectivo_pib", "deuda_pib"]:
        if col not in df.columns and col in df_csv.columns:
            df[col] = df_csv[col]

    return DatosHistoricos(fuente="bcentral_api", df=df)


def _desde_sqlite(anio_ini: int, anio_fin: int) -> DatosHistoricos | None:
    """Lee datos desde la BD SQLite si existe y tiene datos."""
    try:
        from modelo.etl.db import leer_historico
        df = leer_historico(anio_ini, anio_fin)
        if df is not None and not df.empty:
            return DatosHistoricos(fuente="sqlite", df=df)
    except Exception:
        pass
    return None


def cargar_historico(
    anio_ini: int = 2015,
    anio_fin: int = 2024,
    bcentral_user: str | None = None,
    bcentral_pass: str | None = None,
) -> DatosHistoricos:
    """Carga datos históricos. Prioridad: SQLite > API BCCh > CSV bundled.

    Credenciales BCCh via argumentos o env vars BCENTRAL_USER / BCENTRAL_PASS.

    Args:
        anio_ini: Primer año del período (inclusive).
        anio_fin: Último año del período (inclusive).
        bcentral_user: Usuario registrado en si3.bcentral.cl.
        bcentral_pass: Contraseña BCCh.

    Returns:
        DatosHistoricos con DataFrame y metadato de fuente.
    """
    # 1. SQLite local (poblado por el ETL)
    datos_sql = _desde_sqlite(anio_ini, anio_fin)
    if datos_sql is not None:
        return datos_sql

    # 2. API BCCh (requiere credenciales)
    user = bcentral_user or os.environ.get("BCENTRAL_USER")
    pwd = bcentral_pass or os.environ.get("BCENTRAL_PASS")
    if user and pwd:
        try:
            return _desde_api(anio_ini, anio_fin, user, pwd)
        except Exception as exc:
            import warnings
            warnings.warn(
                f"BCCh API falló ({exc}). Usando CSV bundled como fallback.",
                stacklevel=2,
            )

    # 3. CSV bundled
    return _desde_csv(anio_ini, anio_fin)
