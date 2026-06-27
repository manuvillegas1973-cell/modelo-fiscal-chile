"""Descargador y parseador del IFP (Informe de Finanzas Públicas) de DIPRES.

El IFP se publica 4 veces al año en dipres.gob.cl. Esta versión descarga el
Excel anual consolidado de ejecución presupuestaria y extrae las series clave.

Estrategia de descarga:
  1. Intenta URL directa conocida para el IFP más reciente.
  2. Si falla, usa los datos bundled del CSV histórico.
  3. Cachea el archivo en datos/cache/ para no re-descargar.
"""

from __future__ import annotations

import sqlite3
import warnings
from datetime import datetime
from pathlib import Path

import pandas as pd

from modelo.etl.db import cargar_dataframe, upsert_fuente

# ---------------------------------------------------------------------------
# Catálogo de URLs conocidas del IFP (Excel con datos anuales consolidados)
# DIPRES publica en formato: articles-NNNNNN.xlsx
# Los IDs se obtienen desde dipres.gob.cl/598/w3-article-NNNNNN.html
# ---------------------------------------------------------------------------
_URLS_IFP = [
    # IFP 4T 2024 (publicado feb 2025) — datos cierre 2024
    "https://www.dipres.gob.cl/598/articles-316785_doc_xls.xls",
    # IFP 4T 2023
    "https://www.dipres.gob.cl/598/articles-297618_doc_xls.xls",
    # IFP 4T 2022
    "https://www.dipres.gob.cl/598/articles-274382_doc_xls.xls",
    # IFP 4T 2021
    "https://www.dipres.gob.cl/598/articles-251699_doc_xls.xls",
    # IFP 4T 2020
    "https://www.dipres.gob.cl/598/articles-228163_doc_xls.xls",
]

_CACHE_DIR = Path(__file__).parent.parent.parent.parent / "datos" / "cache"

# Mapeo columnas CSV bundled → (codigo_serie, nombre_serie, unidad)
MAPEO_SERIES: dict[str, tuple[str, str, str]] = {
    "pib_real_var":          ("pib_real_var",         "PIB real variación anual",            "pct_anual"),
    "pib_nominal":           ("pib_nominal",           "PIB nominal",                         "billones_clp"),
    "recaudacion":           ("recaudacion",            "Recaudación tributaria total",        "billones_clp"),
    "gasto":                 ("gasto",                  "Gasto público total",                 "billones_clp"),
    "balance_efectivo_pib":  ("balance_efectivo_pib",  "Balance fiscal efectivo",             "pct_pib"),
    "deuda_pib":             ("deuda_pib",              "Deuda bruta gobierno central",        "pct_pib"),
    "inflacion":             ("inflacion",              "Inflación IPC anual",                 "pct_anual"),
    "tpm_cierre":            ("tpm_cierre",             "TPM cierre de año",                   "pct_anual"),
}


def _descargar_url(url: str, dest: Path, timeout: int = 20) -> bool:
    """Descarga url a dest. Devuelve True si tuvo éxito."""
    import urllib.request
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, dest)
        return dest.exists() and dest.stat().st_size > 1000
    except Exception:
        return False


def _parsear_ifp_excel(ruta: Path) -> pd.DataFrame | None:
    """Intenta parsear un Excel del IFP de DIPRES.

    El IFP tiene formato variable entre años. Buscamos filas con keywords
    de ingresos, gastos y deuda para extraer los valores.

    Returns DataFrame con índice=anio o None si no se puede parsear.
    """
    try:
        # Leer todas las hojas, buscar la de resumen
        xl = pd.ExcelFile(ruta, engine="xlrd" if ruta.suffix == ".xls" else "openpyxl")
        hoja_objetivo = None
        for nombre in xl.sheet_names:
            n = nombre.lower()
            if any(k in n for k in ["resumen", "cuadro", "consolidado", "ifp"]):
                hoja_objetivo = nombre
                break
        if hoja_objetivo is None and xl.sheet_names:
            hoja_objetivo = xl.sheet_names[0]

        df_raw = xl.parse(hoja_objetivo, header=None)

        # Buscar fila con años (buscar secuencia de enteros 20XX)
        anio_fila = None
        for i, row in df_raw.iterrows():
            candidatos = [int(v) for v in row if str(v).strip().isdigit()
                          and 2010 <= int(v) <= 2030]
            if len(candidatos) >= 3:
                anio_fila = i
                break

        if anio_fila is None:
            return None

        # TODO: parsear filas de ingresos, gastos y deuda por keywords
        # La estructura del IFP cambia entre versiones — requiere calibración manual
        # por cada release. Para v1 se usa el CSV bundled como fuente primaria.
        return None

    except Exception:
        return None


def _cargar_desde_csv_bundled(con: sqlite3.Connection, fuente_id: int) -> int:
    """Carga el CSV histórico bundled en la base de datos."""
    csv_path = Path(__file__).parent.parent.parent.parent / "datos" / "historico_chile_2015_2024.csv"
    df = pd.read_csv(csv_path, index_col="anio")
    return cargar_dataframe(df, con, fuente_id, MAPEO_SERIES)


def ejecutar(
    con: sqlite3.Connection,
    intentar_descarga: bool = True,
    verbose: bool = True,
) -> dict[str, object]:
    """Corre el ETL de DIPRES: descarga IFP (si es posible) y carga en SQLite.

    Args:
        con: Conexión SQLite ya inicializada.
        intentar_descarga: Si True, intenta descargar Excel del IFP antes de usar CSV.
        verbose: Imprime progreso en stdout.

    Returns:
        Dict con resultado: fuente usada, observaciones cargadas, errores.
    """
    resultado: dict[str, object] = {
        "fuente": "csv_bundled",
        "observaciones": 0,
        "errores": [],
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }

    ifp_descargado = False

    if intentar_descarga:
        if verbose:
            print("  [>] Intentando descarga IFP desde dipres.gob.cl...")
        for url in _URLS_IFP:
            nombre_archivo = url.split("/")[-1]
            dest = _CACHE_DIR / nombre_archivo
            if dest.exists() and dest.stat().st_size > 1000:
                if verbose:
                    print(f"  [cache] {nombre_archivo}")
                ifp_descargado = True
                break
            if verbose:
                print(f"  [>] {url}")
            if _descargar_url(url, dest):
                if verbose:
                    print(f"  [ok] Descargado: {nombre_archivo}")
                ifp_descargado = True
                break
            else:
                if verbose:
                    print(f"  [!] Fallo: {nombre_archivo}")

    if ifp_descargado:
        # Intentar parsear el Excel descargado
        archivos_cache = sorted(_CACHE_DIR.glob("*.xls*"))
        df_ifp = None
        for archivo in archivos_cache:
            df_ifp = _parsear_ifp_excel(archivo)
            if df_ifp is not None:
                break

        if df_ifp is not None:
            fuente_id = upsert_fuente(
                con, "dipres_ifp",
                "DIPRES — Informe de Finanzas Públicas",
                url=_URLS_IFP[0],
            )
            n = cargar_dataframe(df_ifp, con, fuente_id, MAPEO_SERIES)
            con.commit()
            resultado["fuente"] = "dipres_ifp_excel"
            resultado["observaciones"] = n
            if verbose:
                print(f"  [ok] {n} observaciones cargadas desde IFP Excel.")
            return resultado
        else:
            msg = ("IFP descargado pero no se pudo parsear automáticamente "
                   "(formato variable entre versiones). Usando CSV bundled.")
            warnings.warn(msg, stacklevel=2)
            resultado["errores"] = [msg]
            if verbose:
                print(f"  [!] {msg}")

    # Fallback: CSV bundled
    fuente_id = upsert_fuente(
        con, "csv_bundled",
        "CSV histórico bundled 2015-2024 (datos DIPRES/BCCh recopilados)",
    )
    n = _cargar_desde_csv_bundled(con, fuente_id)
    con.commit()
    resultado["observaciones"] = n
    if verbose:
        print(f"  [ok] {n} observaciones cargadas desde CSV bundled.")
    return resultado
