"""Rutas FastAPI del modelo macro-fiscal."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from modelo.proyeccion import linea_base as _linea_base
from modelo.proyeccion import simular as _simular
from modelo.resultados import ProyeccionAnual, ProyeccionMultianual

from .schemas import (
    ProyeccionAnualOut,
    ProyeccionMultianualOut,
    ResumenEscenarioOut,
    SimularRequest,
    SimularResponse,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# Helpers de conversión
# ---------------------------------------------------------------------------


def _anual_out(p: ProyeccionAnual) -> ProyeccionAnualOut:
    return ProyeccionAnualOut(
        anio=p.anio,
        pib_real_var=round(p.pib_real_var, 4),
        pib_nominal=round(p.pib_nominal, 3),
        recaudacion=round(p.recaudacion, 3),
        gasto=round(p.gasto, 3),
        balance_efectivo_pib=round(p.balance_efectivo_pib, 4),
        balance_estructural_pib=round(p.balance_estructural_pib, 4),
        deuda_pib=round(p.deuda_pib, 4),
        inversion_privada_var=round(p.inversion_privada_var, 4),
        inflacion=round(p.inflacion, 4),
        brecha_producto=round(p.brecha_producto, 4),
    )


def _multianual_out(pm: ProyeccionMultianual) -> ProyeccionMultianualOut:
    return ProyeccionMultianualOut(
        nombre_escenario=pm.nombre_escenario,
        anios=[_anual_out(a) for a in pm.anios],
    )


def _resumen_out(pm_esc: ProyeccionMultianual, pm_base: ProyeccionMultianual) -> ResumenEscenarioOut:
    """Calcula KPIs del escenario respecto a la línea base."""
    delta_pib = sum(
        e.pib_real_var - b.pib_real_var
        for e, b in zip(pm_esc.anios, pm_base.anios, strict=True)
    )
    delta_rec = sum(
        e.recaudacion - b.recaudacion
        for e, b in zip(pm_esc.anios, pm_base.anios, strict=True)
    )
    balance_prom = sum(a.balance_efectivo_pib for a in pm_esc.anios) / len(pm_esc.anios)
    deuda_terminal = pm_esc.anios[-1].deuda_pib
    meta_deuda = 0.45  # 45% PIB — meta prudente
    anio_supera: int | None = None
    for a in pm_esc.anios:
        if a.deuda_pib > meta_deuda:
            anio_supera = a.anio
            break
    return ResumenEscenarioOut(
        nombre_escenario=pm_esc.nombre_escenario,
        delta_pib_acumulado_pp=round(delta_pib, 4),
        deuda_terminal_pib=round(deuda_terminal, 4),
        delta_recaudacion_acumulada=round(delta_rec, 3),
        balance_promedio_pib=round(balance_prom, 4),
        anio_supera_meta_deuda=anio_supera,
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/salud", tags=["sistema"])
def salud() -> dict[str, str]:
    """Verifica que la API está activa."""
    return {"estado": "ok", "modelo": "macro-fiscal-chile-v1"}


@router.post("/simular", response_model=SimularResponse, tags=["simulacion"])
def simular(body: SimularRequest) -> SimularResponse:
    """Simula un escenario de política y devuelve la proyección multianual.

    Recibe un vector de políticas (tributaria, gasto, monetaria, estructural)
    y devuelve la proyección año a año más KPIs comparativos respecto a la
    línea base sin intervención.
    """
    try:
        pm_esc = _simular(body.escenario, anios=body.horizonte)
        pm_base = _linea_base(anios=body.horizonte)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return SimularResponse(
        escenario=_multianual_out(pm_esc),
        resumen=_resumen_out(pm_esc, pm_base),
        linea_base=_multianual_out(pm_base) if body.incluir_linea_base else None,
    )


@router.post("/linea-base", response_model=ProyeccionMultianualOut, tags=["simulacion"])
def linea_base_endpoint(horizonte: int = 5) -> ProyeccionMultianualOut:
    """Devuelve la proyección de línea base (sin intervención de política)."""
    if not 1 <= horizonte <= 20:
        raise HTTPException(status_code=422, detail="horizonte debe estar entre 1 y 20")
    pm = _linea_base(anios=horizonte)
    return _multianual_out(pm)


@router.get("/parametros", tags=["modelo"])
def parametros_modelo() -> dict[str, object]:
    """Devuelve los parámetros calibrados del modelo (para transparencia)."""
    import modelo.parametros as P

    return {
        "pib_nominal_2026_bn_clp": P.PIB_NOMINAL_2026,
        "gasto_pib_2026": P.GASTO_PIB_2026,
        "ingresos_pib_2026": P.INGRESOS_PIB_2026,
        "deuda_pib_2026": P.DEUDA_PIB_2026,
        "mult_inversion_publica": P.MULT_INVERSION_PUB,
        "mult_consumo_gobierno": P.MULT_CONSUMO_GOB,
        "mult_transferencias": P.MULT_TRANSFERENCIAS,
        "delta_t_iva_por_pp": P.DELTA_T_IVA_POR_PP,
        "brecha_total_pib": P.BRECHA_TOTAL_PIB,
        "elasticidad_inversion_idpc": P.ELAS_INV_IDPC,
        "phi_phillips": P.PHI_PHILLIPS,
        "fuentes": {
            "multiplicadores": "Fornero, Lozano & Matus (2019)",
            "elasticidades_tributarias": "Rodriguez, Tokman & Vega (2009)",
            "brecha_tributaria": "Jorratt (2024)",
            "idpc_inversion": "Comision Marfan (2023)",
        },
    }
