#!/usr/bin/env python3
"""Genera el dataset estático para la app desplegable (web/data/cuadra.json).

Convierte los CSV de `datos/` a un JSON autocontenido que la app web carga en el
navegador y sobre el que computa el funnel, el plan, el impacto y la medición en
cliente (sin backend). También embebe el catálogo de correos, el A/B simulado y
los guardarraíles desde `engine/` para mantener una ÚNICA fuente de verdad.

Uso:
    python3 build_static.py

Salida:
    web/data/cuadra.json   (contactos + eventos + pagos + catálogo)

Solo stdlib. Se ejecuta desde la raíz del repo.
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from engine import activation  # noqa: E402
from engine.knowledge import KnowledgeBase  # noqa: E402

DATOS = os.path.join(ROOT, "datos")
OUT = os.path.join(ROOT, "web", "data", "cuadra.json")


def load(name):
    with open(os.path.join(DATOS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build():
    contacts = load("crm_contactos.csv")
    events = load("eventos_producto.csv")
    pagos = load("pagos.csv")

    kb = KnowledgeBase()
    ayudas = {s: [a.title for a in kb.article_for_stage(s)] for s in (
        "registro", "configuro_empresa", "creo_cliente", "emitio_primera_factura")}
    notas = {s: [n.title for n in kb.note_for_stage(s)] for s in (
        "registro", "configuro_empresa", "creo_cliente", "emitio_primera_factura", "emitio_5_facturas")}

    catalogo = {
        "emails": activation.catalog_for_frontend(),
        "ab": activation.ab_scoreboard(),
        "guardrailes": activation.GUARDRAILES,
        "guardrailes_metricas": activation.GUARDRAILES_METRICAS,
        "regla_timing": activation.REGLA_TIMING,
        "reglas_marca": activation.REGLAS_MARCA,
        "ayudas": ayudas,
        "notas": notas,
    }

    payload = {
        "meta": {
            "generado": "2026-10-31",
            "hoy": "2026-10-31",
            "nota": (
                "Datos SINTÉTICOS de demostración (ficticios). No son datos reales de ningún "
                "cliente. Se usan solo para ilustrar cómo funcionaría el flujo."
            ),
        },
        "contactos": contacts,
        "eventos": events,
        "pagos": pagos,
        "catalogo": catalogo,
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    kb_total = os.path.getsize(OUT) / 1024
    print(f"[ok] {OUT}")
    print(f"     contactos={len(contacts)}  eventos={len(events)}  pagos={len(pagos)}")
    print(f"     tamaño={kb_total:.0f} KB")
    return payload


if __name__ == "__main__":
    build()
