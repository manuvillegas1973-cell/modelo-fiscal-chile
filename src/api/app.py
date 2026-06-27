"""Aplicación FastAPI — Modelo Macro-Fiscal Chile."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import router

app = FastAPI(
    title="API Modelo Macro-Fiscal Chile",
    description=(
        "Simulación de políticas públicas: tributaria, gasto, monetaria y reformas estructurales. "
        "Basado en Fornero et al. (2019), Rodriguez et al. (2009), Jorratt (2024), "
        "Comision Marfan (2023)."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS abierto para desarrollo — restringir en producción
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/v1")
