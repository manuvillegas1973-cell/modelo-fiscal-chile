"""Tests de la API REST (Fase 4) usando TestClient de FastAPI."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from api.app import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# /v1/salud
# ---------------------------------------------------------------------------


def test_salud() -> None:
    r = client.get("/v1/salud")
    assert r.status_code == 200
    assert r.json()["estado"] == "ok"


# ---------------------------------------------------------------------------
# /v1/linea-base
# ---------------------------------------------------------------------------


def test_linea_base_default() -> None:
    r = client.post("/v1/linea-base")
    assert r.status_code == 200
    data = r.json()
    assert "base" in data["nombre_escenario"].lower()
    assert len(data["anios"]) == 5


def test_linea_base_horizonte_custom() -> None:
    r = client.post("/v1/linea-base?horizonte=8")
    assert r.status_code == 200
    assert len(r.json()["anios"]) == 8


def test_linea_base_horizonte_invalido() -> None:
    r = client.post("/v1/linea-base?horizonte=25")
    assert r.status_code == 422


def test_linea_base_campos_presentes() -> None:
    r = client.post("/v1/linea-base")
    anio = r.json()["anios"][0]
    campos = {
        "anio", "pib_real_var", "pib_nominal", "recaudacion", "gasto",
        "balance_efectivo_pib", "balance_estructural_pib", "deuda_pib",
        "inversion_privada_var", "inflacion", "brecha_producto",
    }
    assert campos <= anio.keys()


# ---------------------------------------------------------------------------
# /v1/simular — línea base (sin cambios)
# ---------------------------------------------------------------------------


def test_simular_sin_cambios() -> None:
    body = {"escenario": {}, "horizonte": 5}
    r = client.post("/v1/simular", json=body)
    assert r.status_code == 200
    data = r.json()
    assert "escenario" in data
    assert "resumen" in data
    assert "linea_base" in data


def test_simular_linea_base_incluida_por_defecto() -> None:
    r = client.post("/v1/simular", json={})
    assert r.status_code == 200
    assert r.json()["linea_base"] is not None


def test_simular_sin_linea_base() -> None:
    body = {"incluir_linea_base": False}
    r = client.post("/v1/simular", json=body)
    assert r.status_code == 200
    assert r.json()["linea_base"] is None


def test_simular_delta_pib_cero_sin_politica() -> None:
    r = client.post("/v1/simular", json={})
    resumen = r.json()["resumen"]
    assert abs(resumen["delta_pib_acumulado_pp"]) < 1e-6


# ---------------------------------------------------------------------------
# /v1/simular — efectos esperados de políticas
# ---------------------------------------------------------------------------


def test_simular_iva_alto_aumenta_recaudacion() -> None:
    base = client.post("/v1/simular", json={}).json()
    alta = client.post("/v1/simular", json={
        "escenario": {"tributaria": {"tasa_iva": 0.21}},
    }).json()
    rec_base = sum(a["recaudacion"] for a in base["escenario"]["anios"])
    rec_alta = sum(a["recaudacion"] for a in alta["escenario"]["anios"])
    assert rec_alta > rec_base


def test_simular_inversion_publica_sube_pib() -> None:
    base = client.post("/v1/simular", json={}).json()
    shock = client.post("/v1/simular", json={
        "escenario": {"gasto": {"delta_inversion_publica_pib": 0.01}},
    }).json()
    pib_base = shock["escenario"]["anios"][0]["pib_real_var"]
    pib_linea = base["escenario"]["anios"][0]["pib_real_var"]
    assert pib_base > pib_linea


def test_simular_resumen_delta_rec_positivo_con_iva_alto() -> None:
    r = client.post("/v1/simular", json={
        "escenario": {"tributaria": {"tasa_iva": 0.21}},
    })
    assert r.json()["resumen"]["delta_recaudacion_acumulada"] > 0


def test_simular_horizonte_respetado() -> None:
    r = client.post("/v1/simular", json={"horizonte": 10})
    assert len(r.json()["escenario"]["anios"]) == 10


def test_simular_escenario_nombre() -> None:
    r = client.post("/v1/simular", json={
        "escenario": {"nombre": "Reforma tributaria 2027"},
    })
    assert r.json()["escenario"]["nombre_escenario"] == "Reforma tributaria 2027"


def test_simular_tasa_invalida_rechazada() -> None:
    r = client.post("/v1/simular", json={
        "escenario": {"tributaria": {"tasa_iva": 0.50}},  # fuera de rango
    })
    assert r.status_code == 422


# ---------------------------------------------------------------------------
# /v1/parametros
# ---------------------------------------------------------------------------


def test_parametros_contiene_claves() -> None:
    r = client.get("/v1/parametros")
    assert r.status_code == 200
    data = r.json()
    assert "pib_nominal_2026_bn_clp" in data
    assert "mult_inversion_publica" in data
    assert "fuentes" in data
