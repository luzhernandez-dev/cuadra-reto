#!/usr/bin/env python3
"""Análisis del funnel de Cuadra: de registrarse a facturar.

Solo usa stdlib (csv, collections, json) para no depender de nada.
"""
import csv
import json
from collections import Counter, defaultdict

DATA = "datos"

# Orden del funnel dentro del producto
STAGES = ["registro", "configuro_empresa", "creo_cliente", "emitio_primera_factura", "emitio_5_facturas"]
STAGE_ORDER = {s: i for i, s in enumerate(STAGES)}


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    crm = load(f"{DATA}/crm_contactos.csv")
    eventos = load(f"{DATA}/eventos_producto.csv")
    pagos = load(f"{DATA}/pagos.csv")

    # --- mapear contacto -> max stage alcanzado y fechas ---
    reached = defaultdict(set)
    first_event = {}   # contacto -> fecha del primer evento (registro)
    dates = defaultdict(dict)  # contacto -> {evento: fecha}
    for e in eventos:
        cid, ev, fecha = e["id_contacto"], e["evento"], e["fecha"]
        reached[cid].add(ev)
        dates[cid][ev] = fecha
        if ev == "registro":
            first_event[cid] = fecha

    # max stage index por contacto
    max_idx = {}
    for cid, evs in reached.items():
        idx = max(STAGE_ORDER[e] for e in evs if e in STAGE_ORDER)
        max_idx[cid] = idx

    # contacto -> atributos CRM
    attrs = {r["id_contacto"]: r for r in crm}

    # --- Funnel global ---
    print("=" * 70)
    print("FUNNEL GLOBAL (nº contactos que alcanzaron cada etapa)")
    print("=" * 70)
    total = len(first_event)
    counts = [0] * len(STAGES)
    for cid, idx in max_idx.items():
        for i in range(idx + 1):
            counts[i] += 1
    prev = None
    for i, s in enumerate(STAGES):
        c = counts[i]
        rate = (c / total * 100) if total else 0
        step = ""
        if prev:
            step = f"  -> conv desde etapa anterior: {c/prev*100:.1f}%  |  fugas: {prev-c} ({100-c/prev*100:.1f}%)"
        print(f"{s:26s} {c:5d}  ({rate:5.1f}% del total){step}")
        prev = c

    # --- Dónde están los que NO facturaron (el camino roto) ---
    print("\n" + "=" * 70)
    print("DÓNDE SE QUEDAN LOS QUE AÚN NO FACTURAN (emitio_primera_factura)")
    print("=" * 70)
    facturo = set(cid for cid, evs in reached.items() if "emitio_primera_factura" in evs)
    no_facturo = set(first_event) - facturo
    print(f"Total registrados: {total}")
    print(f"Emitieron 1ª factura: {len(facturo)} ({len(facturo)/total*100:.1f}%)")
    print(f"NO facturaron: {len(no_facturo)} ({len(no_facturo)/total*100:.1f}%)")
    print("\nDesglose de los que NO facturaron, por etapa máxima alcanzada:")
    for i, s in enumerate(STAGES[:-1]):
        n = sum(1 for cid in no_facturo if max_idx.get(cid, 0) == i)
        print(f"  atascados en {s:26s}: {n:5d}  ({n/len(no_facturo)*100:5.1f}% de los no-facturados)")

    # --- Razones: correlación con canal, segmento, actividad ---
    print("\n" + "=" * 70)
    print("CONVERSIÓN registro->factura POR CANAL DE ADQUISICIÓN")
    print("=" * 70)
    by_canal = defaultdict(lambda: [0, 0])
    for cid in first_event:
        canal = attrs.get(cid, {}).get("canal", "?")
        by_canal[canal][0] += 1
        if cid in facturo:
            by_canal[canal][1] += 1
    for canal, (n, f) in sorted(by_canal.items(), key=lambda kv: -kv[1][1]/kv[1][0]):
        print(f"  {canal:12s} registrados={n:4d}  facturaron={f:4d}  conv={f/n*100:5.1f}%")

    print("\nCONVERSIÓN registro->factura POR SEGMENTO")
    by_seg = defaultdict(lambda: [0, 0])
    for cid in first_event:
        seg = attrs.get(cid, {}).get("segmento", "?")
        by_seg[seg][0] += 1
        if cid in facturo:
            by_seg[seg][1] += 1
    for seg, (n, f) in sorted(by_seg.items(), key=lambda kv: -kv[1][1]/kv[1][0]):
        print(f"  {seg:12s} registrados={n:4d}  facturaron={f:4d}  conv={f/n*100:5.1f}%")

    print("\nCONVERSIÓN registro->factura POR ACTIVIDAD (top 12 por volumen)")
    by_act = defaultdict(lambda: [0, 0])
    for cid in first_event:
        act = attrs.get(cid, {}).get("actividad", "?")
        by_act[act][0] += 1
        if cid in facturo:
            by_act[act][1] += 1
    for act, (n, f) in sorted(by_act.items(), key=lambda kv: -kv[1][0])[:12]:
        print(f"  {act:22s} registrados={n:4d}  facturaron={f:4d}  conv={f/n*100:5.1f}%")

    # --- Time to first invoice / time-to-drop ---
    print("\n" + "=" * 70)
    print("TIEMPO (días) desde registro hasta 1ª factura")
    print("=" * 70)
    from datetime import date
    def d(s):
        y, m, dd = s.split("-")
        return date(int(y), int(m), int(dd))
    deltas = []
    for cid in facturo:
        if cid in first_event and "emitio_primera_factura" in dates[cid]:
            deltas.append((d(dates[cid]["emitio_primera_factura"]) - d(first_event[cid])).days)
    if deltas:
        deltas.sort()
        import statistics
        print(f"  mediana: {statistics.median(deltas):.0f} días | media: {statistics.mean(deltas):.1f} | p90: {deltas[int(len(deltas)*0.9)]} días")

    # --- Pagos: cuánto ingresa y correlación con facturar ---
    print("\n" + "=" * 70)
    print("PAGOS")
    print("=" * 70)
    pagos_ids = {p["id_contacto"] for p in pagos}
    mrr = sum(int(p["importe_eur_mes"]) for p in pagos)
    print(f"  pagadores únicos: {len(pagos_ids)}")
    print(f"  MRR total (último pago): {mrr} €/mes")
    # de los pagadores, cuántos facturaron
    pag_fact = sum(1 for cid in pagos_ids if cid in facturo)
    print(f"  pagadores que facturaron: {pag_fact}/{len(pagos_ids)} ({pag_fact/len(pagos_ids)*100:.1f}%)")
    # de los que facturaron, cuántos pagan
    fact_pag = sum(1 for cid in facturo if cid in pagos_ids)
    print(f"  facturadores que pagan: {fact_pag}/{len(facturo)} ({fact_pag/len(facturo)*100:.1f}%)")
    print(f"  NO-facturadores que pagan: {len(pagos_ids - facturo)} personas")

    # guardar resumen json para el demo web
    summary = {
        "total_registrados": total,
        "facturaron": len(facturo),
        "no_facturaron": len(no_facturo),
        "funnel_counts": dict(zip(STAGES, counts)),
        "stuck": {s: sum(1 for cid in no_facturo if max_idx.get(cid, 0) == i) for i, s in enumerate(STAGES[:-1])},
        "canal": {k: {"registrados": v[0], "facturaron": v[1]} for k, v in by_canal.items()},
        "segmento": {k: {"registrados": v[0], "facturaron": v[1]} for k, v in by_seg.items()},
        "mrr_total": mrr,
        "pagadores": len(pagos_ids),
    }
    import os
    os.makedirs("analysis", exist_ok=True)
    with open("analysis/summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print("\n[ok] resumen guardado en analysis/summary.json")


if __name__ == "__main__":
    main()
