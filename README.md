# Panel de simulación de políticas públicas — Chile

Motor de simulación macro-fiscal semi-estructural calibrado sobre la línea base oficial DIPRES IFP 4T25. Proyecta a 5–10 años el impacto de cambios tributarios, de gasto, monetarios y reformas estructurales.

## Instalación

```bash
# Con uv (recomendado)
uv sync

# Con pip
pip install numpy pandas pydantic
pip install pytest mypy ruff  # herramientas de desarrollo
```

## Uso rápido

```python
from modelo.politicas import EscenarioPolitica, PoliticaTributaria, PoliticaGasto
from modelo.proyeccion import simular

escenario = EscenarioPolitica(
    nombre="Reforma neutra IVA-IDPC",
    tributaria=PoliticaTributaria(tasa_iva=0.20, tasa_idpc=0.23),
    gasto=PoliticaGasto(delta_inversion_publica_pib=0.01),
)
resultado = simular(escenario, anios=10)
for p in resultado.anios:
    print(f"{p.anio}: PIB {p.pib_real_var:+.2f}%, Deuda/PIB {p.deuda_pib:.1f}%")
```

## Estructura

```
src/modelo/
  parametros.py   — constantes base 2026 con fuentes bibliográficas
  politicas.py    — modelos pydantic de input
  ecuaciones.py   — funciones puras (ecuaciones 3.1–3.8 del spec)
  proyeccion.py   — orquestador multi-año
  resultados.py   — dataclasses de output
```

## Tests

```bash
PYTHONPATH=src python -m pytest tests/ -v
```

## Notebook

`notebooks/01-linea-base-y-escenarios.ipynb` contiene la línea base 2026–2031 y tres escenarios de política con gráficos comparativos.

## Referencias clave

- Fornero, Guerra-Salas y Pérez (2019) — Multiplicadores fiscales. BCCh.
- Rodríguez, Escobar y Jorratt (2009) — Elasticidades tributarias. DIPRES.
- Comisión Marfán (2023) — Reforma tributaria y crecimiento. Hacienda.
- Jorratt (2024) — Evasión tributaria IVA y Primera Categoría. SII.
- DIPRES, IFP 4T25 (febrero 2026) — Parámetros base.
