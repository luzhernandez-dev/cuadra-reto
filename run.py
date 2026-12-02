#!/usr/bin/env python3
"""Flujo de IA de Cuadra, end-to-end, ejecutable en consola.

Uso:
  python3 run.py               # corre el flujo completo y genera reporte_flujo.html
  python3 run.py --top 8       # muestra solo las 8 primeras intervenciones
  python3 run.py --json        # además guarda el reporte en reporte_flujo.json

Sin dependencias externas (solo Python 3, stdlib).
Opcional: define OPENAI_API_KEY, ANTHROPIC_API_KEY o GEMINI_API_KEY para que el
LLM redacte, clasifique y conteste de verdad (si no, usa reglas deterministas).
Recomendado para la demo: GEMINI_API_KEY (capa gratuita de Google AI Studio,
https://aistudio.google.com/apikey).
"""
import argparse
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from engine.orchestrator import Orchestrator  # noqa: E402
from engine import measure  # noqa: E402
from engine import report  # noqa: E402

LINE = "─" * 78


def main():
    ap = argparse.ArgumentParser(description="Flujo de IA Cuadra: de registrarse a facturar")
    ap.add_argument("--top", type=int, default=8, help="nº de intervenciones a mostrar")
    ap.add_argument("--json", action="store_true", help="guardar reporte en reporte_flujo.json")
    args = ap.parse_args()

    o = Orchestrator()
    plan = o.plan(limit=None)  # todas, priorizadas

    # ---- 1. Funnel ----
    print(LINE)
    print("CUADRA · FLUJO DE IA · de registrarse a facturar")
    print(LINE)

    summary = o.funnel_summary()
    print("\n[1] FUNNEL (julio–octubre 2026)")
    prev = None
    for node in summary["funnel"]:
        s = node["etapa"]
        n = node["n"]
        line = f"    {s:26s} {n:5d}"
        if prev is not None:
            conv = n / prev * 100
            line += f"   conv {conv:4.1f}%  (fuga {prev - n} · {(prev - n) / prev * 100:4.1f}%)"
        print(line)
        prev = n

    print(f"\n    → Llegan a facturar: {summary['facturaron']} de {summary['total_registrados']} "
          f"({summary['facturaron'] / summary['total_registrados'] * 100:.1f}%)")
    print(f"      Quedan atascados sin facturar: {summary['no_facturaron']}")

    # ---- 2. Diagnóstico del camino dañado ----
    print("\n" + LINE)
    print("[2] EL CAMINO DAÑADO · dónde y por qué se pierden")
    print(LINE)
    gaps = [
        ("registro → configuro_empresa", "registro",
         "Se registró pero no completó NIF + dirección fiscal (requisito para emitir). Fricción de setup inicial."),
        ("configuro_empresa → creo_cliente", "configuro_empresa",
         "Configuró su empresa pero no creó su primer cliente. Falta guía del siguiente paso; es la fuga mayor."),
        ("creo_cliente → emitir 1ª factura", "creo_cliente",
         "Creó el cliente pero no emitió: falta dar de alta productos/IVA o completar la emisión."),
    ]
    for label, key, reason in gaps:
        n = summary["stuck"].get(key, 0)
        if n:
            print(f"\n  • {label:32s}: {n:4d} atascados")
            print(f"      por qué → {reason}")

    # ---- 3. Plan priorizado con diagnóstico causal ----
    print("\n" + LINE)
    print(f"[3] INTERVENCIONES PRIORIZADAS (top {args.top} de {len(plan)})")
    print(LINE)
    for p in plan[: args.top]:
        print(f"\n  {p['score']:5.1f}  {p['nombre']:10s} · {p['segmento']} · {p['actividad']} · {p['canal']}")
        print(f"      atasco: {p['etapa_atasco']} ({p['dias_registrado']} días) → enviar por {p['canal_envio']}")
        print(f"      diagnóstico: {p['diagnostico']}")
        print(f"      mensaje A:  {p['mensaje']}")
        print(f"      mensaje B:  {p['variante_b']}")
        print(f"      ayuda: {p['articulo']}  |  nota: {p['nota'] or '—'}")

    # ---- 4. Impacto (escenarios) ----
    print("\n" + LINE)
    print("[4] IMPACTO ESPERADO · ¿cuántos facturadores más?")
    print(LINE)
    max_idx = {cid: o.max_stage(cid) for cid in o.events}
    imp = measure.impact_scenarios(max_idx)
    print("\n  Tasas de transición observadas:", ", ".join(f"{k} {v}%" for k, v in imp["tasas_transicion"].items()))
    print("  Atascados por gap:", ", ".join(f"{k} ({v})" for k, v in imp["atascados_por_gap"].items()))
    print()
    for sc in imp["escenarios"]:
        r = int(sc["tasa_recuperacion"] * 100)
        print(f"  Recuperando {r:2d}% de atascados → +{sc['nuevos_facturadores']:5.1f} facturadores "
              f"→ conversión {sc['conversion_final']:5.1f}%  (+{sc['delta_pp']:.1f}pp, +{sc['delta_relativo']:.0f}% relativo)")
    mrr_por_facturador = 3930 / 205  # €/mes por pagador (blended)
    paga = 197 / 548  # % de facturadores que pagan (observado)
    sc0 = imp["escenarios"][0]
    print(f"\n  (con tasa de pago observada {paga*100:.0f}% y plan medio {mrr_por_facturador:.2f}€/mes, "
          f"el escenario conservador suma ≈ {sc0['nuevos_facturadores'] * paga * mrr_por_facturador:,.0f}€/mes de MRR)")

    # ---- 5. Medición ejecutada ----
    print("\n" + LINE)
    print("[5] MEDICIÓN · cómo sabríamos que funcionó")
    print(LINE)
    boot = measure.bootstrap_conversion(max_idx)
    print(f"\n  Conversión actual registro→factura: {boot['media']:.1f}%  "
          f"(IC 95% bootstrap: [{boot['ci_low']:.1f}%, {boot['ci_high']:.1f}%])")
    p1 = summary["facturaron"] / summary["total_registrados"]
    for lift in (0.10, 0.18, 0.25):
        p2 = p1 * (1 + lift)
        n = measure.sample_size(p1, p2)
        print(f"  Detectar +{int(lift*100):2d}% relativo ({p1*100:.1f}% → {p2*100:.1f}%): "
              f"{n} por grupo ({n*2} en total)")
    print("\n  Métrica norte: conversión registro → primera factura (14 días).")
    print("  Diseño: A/B por contacto (control sin intervención vs. flujo IA).")
    print("  Leading indicators: % que completa el paso en 48h y time-to-invoice.")

    # ---- 6. La IA contesta y clasifica (caso punta a punta) ----
    print("\n" + LINE)
    print("[6] LA IA CONTESTA Y CLASIFICA (caso punta a punta)")
    print(LINE)
    top_user = plan[0] if plan else None
    if top_user:
        cid = top_user["id_contacto"]
        reply = "¿Tengo que ponerle IVA a mis clientes? No sé qué tipo me toca."
        print(f'\n  Usuario: {top_user["nombre"]} ({top_user["segmento"]}, {top_user["actividad"]}) '
              f'atascado en "{top_user["etapa_atasco"]}"')
        print(f'  Respuesta del usuario: "{reply}"')
        print(f"  La IA clasifica → {o.classify_reply(cid, reply)!r}")
        print(f"  La IA contesta  → {o.answer_reply(cid, reply)}")
        print("\n  (Si defines GEMINI_API_KEY, esta parte la genera el modelo; si no, usa reglas.)")

    print("\n" + LINE)
    print("Fin del flujo. Los datos de entrada están en datos/, la base de conocimiento en ayudas/ y notas/.")
    print(LINE)

    # ---- Reporte consolidado (HTML siempre + JSON opcional) ----
    with open(os.path.join(ROOT, "datos", "pagos.csv"), newline="", encoding="utf-8") as f:
        pagos = list(csv.DictReader(f))
    mrr = sum(int(p["importe_eur_mes"]) for p in pagos)
    pagadores = {p["id_contacto"] for p in pagos}
    facturado_idx = measure.IDX["emitio_primera_factura"]
    facturaron_ids = {cid for cid in o.events if o.max_stage(cid) >= facturado_idx}
    n_fact = summary["facturaron"]
    pag_que_facturo = sum(1 for cid in pagadores if cid in facturaron_ids)
    fact_que_paga = sum(1 for cid in facturaron_ids if cid in pagadores)

    # funnel enriquecido para el HTML
    funnel = []
    prev = None
    for node in summary["funnel"]:
        n = node["n"]
        item = {"etapa": node["etapa"], "n": n,
                "pct_total": round(n / summary["total_registrados"] * 100, 1)}
        if prev is not None:
            item["conv"] = round(n / prev * 100, 1)
            item["fuga"] = prev - n
            item["fuga_pct"] = round((prev - n) / prev * 100, 1)
        else:
            item["conv"] = None
            item["fuga"] = 0
            item["fuga_pct"] = 0
        funnel.append(item)
        prev = n

    gaps_data = [{"label": label, "atascados": summary["stuck"].get(key, 0), "porque": reason}
                 for label, key, reason in gaps]

    p1 = n_fact / summary["total_registrados"]
    muestras = []
    for lift in (0.10, 0.18, 0.25):
        p2 = p1 * (1 + lift)
        n = measure.sample_size(p1, p2)
        muestras.append({"lift_pct": int(lift * 100), "p1": round(p1 * 100, 1),
                         "p2": round(p2 * 100, 1), "n": n})

    report_data = {
        "resumen": {
            "total_registrados": summary["total_registrados"],
            "facturaron": n_fact,
            "no_facturaron": summary["no_facturaron"],
            "conv_factura": round(n_fact / summary["total_registrados"] * 100, 1),
            "mrr": mrr,
            "pagadores": len(pagadores),
            "pagadores_que_facturaron_pct": round(pag_que_facturo / len(pagadores) * 100, 1) if pagadores else 0,
            "facturadores_que_pagan_pct": round(fact_que_paga / n_fact * 100, 1) if n_fact else 0,
        },
        "funnel": funnel,
        "gaps": gaps_data,
        "intervenciones": plan[: args.top],
        "impacto": imp,
        "medicion": {
            "media": boot["media"],
            "ci_low": boot["ci_low"],
            "ci_high": boot["ci_high"],
            "muestras": muestras,
            "metrica_norte": "conversión registro → primera factura (14 días)",
            "diseno": "A/B por contacto: control sin intervención vs. flujo IA",
            "leading": "% que completa el paso desbloqueado en 48h y time-to-invoice",
        },
    }

    html_path = os.path.join(ROOT, "reporte_flujo.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(report.render(report_data))
    print(f"\n[ok] reporte HTML guardado en reporte_flujo.html")

    if args.json:
        with open(os.path.join(ROOT, "reporte_flujo.json"), "w", encoding="utf-8") as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
        print("[ok] reporte JSON guardado en reporte_flujo.json")


if __name__ == "__main__":
    main()
