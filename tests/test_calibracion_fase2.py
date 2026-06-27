"""Tests de la infraestructura de calibración (Fase 2)."""

from pathlib import Path

from modelo.calibracion.backtest import _mae, _r2, _rmse, correr_backtest
from modelo.calibracion.fuentes import cargar_historico
from modelo.calibracion.reporte import generar_reporte


def test_cargar_historico_csv() -> None:
    datos = cargar_historico(2015, 2024)
    assert datos.fuente in {"csv_bundled", "sqlite", "bcentral_api"}
    assert len(datos.df) == 10
    assert "pib_real_var" in datos.df.columns


def test_historico_rango_parcial() -> None:
    datos = cargar_historico(2018, 2021)
    assert list(datos.df.index) == [2018, 2019, 2020, 2021]


def test_backtest_produce_metricas() -> None:
    datos = cargar_historico(2015, 2024)
    resultado = correr_backtest(datos, 2015, 2024)
    assert len(resultado.metricas) > 0
    assert "pib_real_var" in resultado.metricas


def test_backtest_anios_correctos() -> None:
    datos = cargar_historico(2018, 2022)
    resultado = correr_backtest(datos, 2018, 2022)
    for m in resultado.metricas.values():
        assert m.anios == list(range(2018, 2023))


def test_rmse_perfecto() -> None:
    obs = [1.0, 2.0, 3.0]
    assert _rmse(obs, obs) == 0.0


def test_mae_perfecto() -> None:
    obs = [1.0, 2.0, 3.0]
    assert _mae(obs, obs) == 0.0


def test_r2_perfecto() -> None:
    obs = [1.0, 2.0, 3.0]
    assert abs(_r2(obs, obs) - 1.0) < 1e-10


def test_r2_constante_nan() -> None:
    import math
    obs = [2.0, 2.0, 2.0]
    assert math.isnan(_r2(obs, obs))


def test_tabla_resumen_tiene_columnas() -> None:
    datos = cargar_historico(2015, 2024)
    resultado = correr_backtest(datos, 2015, 2024)
    tabla = resultado.tabla_resumen()
    assert "RMSE" in tabla.columns
    assert "R²" in tabla.columns


def test_reporte_html_se_genera(tmp_path: Path) -> None:
    datos = cargar_historico(2015, 2024)
    resultado = correr_backtest(datos, 2015, 2024)
    ruta = tmp_path / "reporte_test.html"
    generar_reporte(resultado, ruta)
    assert ruta.exists()
    contenido = ruta.read_text(encoding="utf-8")
    assert "Reporte de Calibración" in contenido
    assert "Plotly" in contenido
    assert "pib_real_var" in contenido
