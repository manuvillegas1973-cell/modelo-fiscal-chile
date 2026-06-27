"""Orquestador multi-año: función principal `simular`."""

from __future__ import annotations

from modelo import ecuaciones as E
from modelo import parametros as P
from modelo.politicas import EscenarioPolitica
from modelo.resultados import ProyeccionAnual, ProyeccionMultianual

# Año inicial fijo
ANO_BASE = 2026


def simular(
    escenario: EscenarioPolitica,
    anios: int = 5,
) -> ProyeccionMultianual:
    """Simula el impacto de un EscenarioPolitica durante `anios` años desde 2026.

    Estrategia:
    - Construye la línea base (sin política) y superpone los shocks.
    - Cambios de tasa tributaria: efecto permanente desde t+1 (año siguiente al anuncio).
    - Multiplicadores de gasto: efecto pico en t=0, decaimiento lineal a 0 en ~3 años.
    - Efecto IDPC sobre PIB de largo plazo: distribuido linealmente a 10 años.

    Args:
        escenario: Conjunto de políticas a simular.
        anios: Número de años a proyectar (default 5).

    Returns:
        ProyeccionMultianual con un ProyeccionAnual por año.
    """
    pol = escenario

    # Deltas de tasa (en pp, no fracción) para efectos estáticos de recaudación
    delta_iva_pp = (pol.tributaria.tasa_iva - P.TASA_IVA) * 100
    delta_idpc_pp = (pol.tributaria.tasa_idpc - P.TASA_IDPC) * 100

    # Deltas de gasto (% PIB)
    dg_c = pol.gasto.delta_consumo_gob_pib
    dg_i = pol.gasto.delta_inversion_publica_pib
    dg_tr = pol.gasto.delta_transferencias_pib

    # TPM
    tpm = pol.monetaria.tpm

    # Reforms estructurales: adiciones al crecimiento tendencial
    extra_ptf = pol.estructural.delta_ptf
    extra_lab = pol.estructural.delta_participacion_laboral

    # --- Estado inicial 2026 (año base) ---
    pib_nom = P.PIB_NOMINAL_2026
    pib_real_idx = 100.0  # índice base = 100
    pib_tend_idx = 100.0
    deuda_nom = P.DEUDA_NOMINAL_2026
    recaudacion = P.INGRESOS_EFECTIVOS_2026
    inflacion_esperada = 0.03  # meta BCCh

    resultados: list[ProyeccionAnual] = []

    for t in range(anios):
        anio = ANO_BASE + t

        # 1. Crecimiento tendencial
        crec_tend = E.crec_pib_tendencial(
            delta_ptf=P.CREC_PTF_TENDENCIAL + extra_ptf,
            delta_participacion_laboral=extra_lab,
        )

        # 2. Shocks fiscales (el shock se aplica en t=0 del primer año)
        shock_fiscal = E.shock_multiplicador_fiscal(
            delta_consumo_gob_pib=dg_c,
            delta_inversion_publica_pib=dg_i,
            delta_transferencias_pib=dg_tr,
            anio_del_shock=ANO_BASE,
            anio_actual=anio,
        )

        # 3. Efecto IDPC de largo plazo sobre crecimiento
        efecto_idpc_lp = E.delta_pib_largo_plazo_idpc(
            tasa_idpc_actual=pol.tributaria.tasa_idpc,
            anios_transcurridos=t,
        )

        # 4. PIB efectivo
        crec_pib = E.crec_pib_efectivo(
            crec_tendencial=crec_tend,
            shock_fiscal_pp=shock_fiscal,
            shock_monetario_pp=0.0,  # TODO: implementar canal monetario completo
            shock_externo_pp=efecto_idpc_lp,
        )

        # 5. Actualizar índices de PIB
        pib_real_idx_nuevo = pib_real_idx * (1.0 + crec_pib)
        pib_tend_idx_nuevo = pib_tend_idx * (1.0 + crec_tend)

        # Deflactor: inflación base 3%
        deflactor = 1.03
        pib_nom_nuevo = pib_nom * (1.0 + crec_pib) * deflactor

        # 6. Brecha del producto
        gap = E.brecha_producto(pib_real_idx_nuevo, pib_tend_idx_nuevo)

        # 7. Inflación
        pi = E.inflacion(
            inflacion_esperada=inflacion_esperada,
            brecha_producto=gap,
        )

        # 8. Recaudación
        # 8a. Por ciclo económico (sobre PIB nominal)
        crec_pib_nom = crec_pib + 0.03  # real + inflación aprox.
        delta_ciclo = E.delta_recaudacion_ciclo(
            recaudacion_base=recaudacion,
            crec_pib=crec_pib_nom,
        )

        # 8b. Por cambio de tasa (efecto a partir del año 1, permanente)
        delta_tasa = 0.0
        if t >= 1:
            delta_tasa += E.delta_recaudacion_tasa_iva(delta_iva_pp)
            delta_tasa += E.delta_recaudacion_tasa_idpc_v2(delta_idpc_pp, pib_nom_nuevo)

        # 8c. Por cierre de brecha
        delta_brecha = E.delta_recaudacion_cierre_brecha(
            cierre_iva=pol.tributaria.cierre_brecha_iva,
            cierre_idpc=pol.tributaria.cierre_brecha_idpc,
            pib_nominal=pib_nom_nuevo,
        )

        recaudacion_nueva = recaudacion + delta_ciclo + delta_tasa + delta_brecha

        # 9. Gasto como ratio estable del PIB + delta permanente de política
        # Se ancla al ratio base cada año para evitar compounding del delta
        gasto_nuevo = (P.GASTO_PIB_2026 + dg_c + dg_i + dg_tr) * pib_nom_nuevo

        # 10. Intereses
        intereses = E.costo_intereses(
            deuda_anterior=deuda_nom,
            pib_anterior=pib_nom,
            tpm=tpm,
        )

        # 11. Nueva deuda
        deuda_nueva = E.nueva_deuda(
            deuda_anterior=deuda_nom,
            gasto=gasto_nuevo,
            recaudacion=recaudacion_nueva,
            intereses=intereses,
        )

        # 12. Balance
        balance_efec = (recaudacion_nueva - gasto_nuevo - intereses) / pib_nom_nuevo
        # Balance estructural: ajuste cíclico simple (quitar efecto de brecha sobre recaudación)
        balance_est = balance_efec - (
            recaudacion_nueva * (P.ELAS_IVA_PIB_DIPRES * P.PART_IVA_EN_RECAUDACION
                                  + P.ELAS_RENTA_PIB_DIPRES * P.PART_RENTA_EN_RECAUDACION)
            * gap / pib_nom_nuevo
        )

        # 13. Inversión privada (variación porcentual)
        inv_priv_var = E.delta_inversion_privada(
            tasa_idpc_actual=pol.tributaria.tasa_idpc,
        )

        proyeccion = ProyeccionAnual(
            anio=anio,
            pib_real_var=crec_pib * 100.0,
            pib_nominal=pib_nom_nuevo,
            recaudacion=recaudacion_nueva,
            gasto=gasto_nuevo + intereses,
            balance_efectivo_pib=balance_efec * 100.0,
            balance_estructural_pib=balance_est * 100.0,
            deuda_pib=(deuda_nueva / pib_nom_nuevo) * 100.0,
            inversion_privada_var=inv_priv_var * 100.0,
            inflacion=pi * 100.0,
            brecha_producto=gap * 100.0,
        )
        resultados.append(proyeccion)

        # Actualizar estado para el siguiente año
        pib_nom = pib_nom_nuevo
        pib_real_idx = pib_real_idx_nuevo
        pib_tend_idx = pib_tend_idx_nuevo
        deuda_nom = deuda_nueva
        recaudacion = recaudacion_nueva
        inflacion_esperada = pi  # expectativas adaptativas

    return ProyeccionMultianual(nombre_escenario=escenario.nombre, anios=resultados)


def linea_base(anios: int = 5) -> ProyeccionMultianual:
    """Proyección sin ningún cambio de política (escenario de referencia IFP 4T25)."""
    from modelo.politicas import (
        EscenarioPolitica,
        PoliticaGasto,
        PoliticaMonetaria,
        PoliticaTributaria,
        ReformaEstructural,
    )
    escenario = EscenarioPolitica(
        nombre="Línea base",
        descripcion="Sin cambios de política. Referencia: IFP 4T25, DIPRES.",
        tributaria=PoliticaTributaria(),
        gasto=PoliticaGasto(),
        monetaria=PoliticaMonetaria(),
        estructural=ReformaEstructural(),
    )
    return simular(escenario, anios=anios)
