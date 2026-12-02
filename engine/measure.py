"""Medición del flujo: bootstrap del funnel, escenarios de impacto y tamaño de muestra.

Solo usa stdlib (random, statistics, math). Los escenarios de "recuperación" usan una
tasa explícita y declarada (porque el experimento aún no se ha ejecutado); eso es
exactamente lo que el A/B debe estimar en producción.
"""
import math
import random
import statistics
from collections import defaultdict

STAGES = ["registro", "configuro_empresa", "creo_cliente", "emitio_primera_factura", "emitio_5_facturas"]
IDX = {s: i for i, s in enumerate(STAGES)}
TARGET = IDX["emitio_primera_factura"]


def max_idx_from_events(events):
    """contacto -> índice de la etapa máxima alcanzada."""
    idx = defaultdict(int)
    for e in events:
        if e["evento"] in IDX:
            idx[e["id_contacto"]] = max(idx[e["id_contacto"]], IDX[e["evento"]])
    return idx


def bootstrap_conversion(max_idx, n=2000, seed=42):
    """Intervalo de confianza 95% (bootstrap) de la conversión registro->factura."""
    rng = random.Random(seed)
    ids = list(max_idx.keys())
    vals = [1 if max_idx[c] >= TARGET else 0 for c in ids]
    k = len(vals)
    means = []
    for _ in range(n):
        s = sum(rng.choice(vals) for _ in range(k))
        means.append(s / k)
    return {
        "media": round(statistics.mean(vals) * 100, 1),
        "ci_low": round(_percentile(means, 2.5) * 100, 1),
        "ci_high": round(_percentile(means, 97.5) * 100, 1),
        "n_boot": n,
    }


def _percentile(sorted_or_not, p):
    xs = sorted(sorted_or_not)
    i = (len(xs) - 1) * p / 100.0
    lo = int(i)
    hi = min(lo + 1, len(xs) - 1)
    frac = i - lo
    return xs[lo] * (1 - frac) + xs[hi] * frac


def impact_scenarios(max_idx, rates=(0.10, 0.20, 0.30)):
    """Cuántos facturadores nuevos se ganan si recuperamos una fracción de los atascados.

    Un usuario "recuperado" en el gap i completa el paso i->i+1 y luego sigue con las
    tasas de conversión reales del resto del funnel.
    """
    counts = {s: 0 for s in STAGES}
    for i in max_idx.values():
        for j in range(i + 1):
            counts[STAGES[j]] += 1

    p_next = {
        "configuro_empresa": counts["creo_cliente"] / counts["configuro_empresa"],   # -> creo_cliente
        "creo_cliente": counts["emitio_primera_factura"] / counts["creo_cliente"],    # -> emitir
    }
    # cuántos están atascados en cada gap (max stage == i, i < TARGET)
    stuck = {0: 0, 1: 0, 2: 0}
    for i in max_idx.values():
        if i < TARGET:
            stuck[i] += 1
    # probabilidad de llegar a facturar tras completar el siguiente paso
    down = {
        0: p_next["configuro_empresa"] * p_next["creo_cliente"],  # registro -> ... -> facturar
        1: p_next["creo_cliente"],                                # configuro -> creo -> facturar
        2: 1.0,                                                   # creo -> emitir (ya es facturar)
    }
    labels = {
        0: "registro → configuro_empresa",
        1: "configuro_empresa → creo_cliente",
        2: "creo_cliente → emitir 1ª factura",
    }
    fact_total = counts["emitio_primera_factura"]
    total = counts["registro"]

    out = {
        "tasas_transicion": {k: round(v * 100, 1) for k, v in p_next.items()},
        "atascados_por_gap": {labels[i]: stuck[i] for i in (0, 1, 2)},
        "escenarios": [],
    }
    for r in rates:
        nuevos = sum(stuck[i] * r * down[i] for i in (0, 1, 2))
        nueva_conv = (fact_total + nuevos) / total
        out["escenarios"].append({
            "tasa_recuperacion": r,
            "nuevos_facturadores": round(nuevos, 1),
            "conversion_final": round(nueva_conv * 100, 1),
            "delta_pp": round((nueva_conv - fact_total / total) * 100, 1),
            "delta_relativo": round((nuevos / fact_total) * 100, 1),
        })
    return out


def sample_size(p1, p2, alpha=0.05, power=0.8):
    """n por grupo para detectar p1 -> p2 (test z de dos proporciones, two-sided)."""
    za = 1.96 if alpha == 0.05 else -math.sqrt(2) * math.erf(2 * alpha - 1)
    zb = 0.8416 if power == 0.8 else math.sqrt(2) * math.erf(2 * power - 1)
    num = (za + zb) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2))
    den = (p2 - p1) ** 2
    return math.ceil(num / den)
