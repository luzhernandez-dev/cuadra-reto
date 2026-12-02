#!/usr/bin/env python3
"""Demo web de Cuadra — servidor local (solo stdlib).

Sirve la demo interactiva (web/) y expone los datos reales del flujo por /api,
reutilizando el mismo engine que usa `run.py` (orchestrator + measure + activation).

Uso:
  python3 server.py            # arranca en http://localhost:8000
  python3 server.py --port 8123

Sin dependencias (Python 3.6+). Abre http://localhost:8000 en el navegador.
"""
import argparse
import json
import os
import sys
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, "web")
sys.path.insert(0, ROOT)

from engine.orchestrator import Orchestrator, STAGE_ORDER  # noqa: E402
from engine import measure  # noqa: E402
from engine import activation  # noqa: E402

# ---------- datos del flujo (se calculan una vez) ----------
_o = None
_FLOW = None


def _orchestrator():
    global _o
    if _o is None:
        _o = Orchestrator()
    return _o


def flow_data():
    """Datos completos del flujo (funnel, gaps, impacto, medición, top plan)."""
    global _FLOW
    if _FLOW is not None:
        return _FLOW
    o = _orchestrator()
    summary = o.funnel_summary()
    max_idx = {cid: o.max_stage(cid) for cid in o.events}
    boot = measure.bootstrap_conversion(max_idx)
    imp = measure.impact_scenarios(max_idx)
    plan = o.plan(limit=12)

    total = summary["total_registrados"]
    n_fact = summary["facturaron"]

    # funnel enriquecido
    funnel = []
    prev = None
    for node in summary["funnel"]:
        n = node["n"]
        item = {"etapa": node["etapa"], "n": n, "pct_total": round(n / total * 100, 1)}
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

    # gaps (key = etapa máxima alcanzada donde quedaron atascados)
    gaps = [
        {"etapa": "registro", "label": "registro → configuro_empresa",
         "atascados": summary["stuck"].get("registro", 0),
         "email": "entrar",
         "porque": "Se registró pero no completó NIF + dirección fiscal (requisito para emitir)."},
        {"etapa": "configuro_empresa", "label": "configuro_empresa → creo_cliente",
         "atascados": summary["stuck"].get("configuro_empresa", 0),
         "email": "primera",
         "porque": "Configuró su empresa pero no creó su primer cliente. Es la fuga mayor."},
        {"etapa": "creo_cliente", "label": "creo_cliente → emitir 1ª factura",
         "atascados": summary["stuck"].get("creo_cliente", 0),
         "email": "terminar",
         "porque": "Creó el cliente pero no emitió: falta productos/IVA o completar la emisión."},
    ]

    # NSM mes a mes: % de cada cohorte de registro que llegó a emitir su 1ª factura
    month_names = {"01": "ene", "02": "feb", "03": "mar", "04": "abr", "05": "may",
                   "06": "jun", "07": "jul", "08": "ago", "09": "sep", "10": "oct",
                   "11": "nov", "12": "dic"}
    by_month = defaultdict(lambda: [0, 0])  # ym -> [registrados, facturaron]
    for cid, c in o.contacts.items():
        if cid not in o.events or "registro" not in o.events[cid]:
            continue
        ym = (c.fecha_registro or "")[:7]
        if not ym:
            continue
        by_month[ym][0] += 1
        if o.max_stage(cid) >= STAGE_ORDER["emitio_primera_factura"]:
            by_month[ym][1] += 1

    mensual = []
    for ym in sorted(by_month):
        y, m = ym.split("-")
        tot_m, fact_m = by_month[ym]
        mensual.append({
            "mes": ym,
            "label": month_names.get(m, m) + " " + y[2:],
            "registrados": tot_m,
            "facturaron": fact_m,
            "pct": round(fact_m / tot_m * 100, 1) if tot_m else 0.0,
        })

    # qué ajustar (acciones a partir de la tendencia mensual + los gaps)
    ajustes = []
    if len(mensual) >= 2:
        peor = min(mensual, key=lambda x: x["pct"])
        mejor = max(mensual, key=lambda x: x["pct"])
        if peor["pct"] < mejor["pct"]:
            ajustes.append(
                peor["label"] + " fue el mes más flojo (" + str(peor["pct"]) +
                "% vs " + str(mejor["pct"]) + "% en " + mejor["label"] +
                "): reforzar la cohorte de ese mes con doble toque antes de que enfríe."
            )
    for g in sorted(gaps, key=lambda g: -g["atascados"])[:2]:
        if g["atascados"] > 0:
            ajustes.append(
                "Fuga «" + g["label"] + "» (" + str(g["atascados"]) +
                " usuarios): priorizar el correo «" + g["email"] +
                "» y probar un asunto de beneficio + CTA de 1 clic."
            )
    ajustes.append(
        "Si la conversión de un mes cae más de 3 puntos vs el anterior, activar doble toque "
        "(email + in-app) a las 48h del registro."
    )

    # tamaño de muestra
    p1 = n_fact / total
    muestras = []
    for lift in (0.10, 0.18, 0.25):
        p2 = p1 * (1 + lift)
        muestras.append({"lift_pct": int(lift * 100), "p1": round(p1 * 100, 1),
                         "p2": round(p2 * 100, 1), "n": measure.sample_size(p1, p2)})

    _FLOW = {
        "resumen": {
            "total_registrados": total,
            "facturaron": n_fact,
            "no_facturaron": summary["no_facturaron"],
            "conv_factura": round(n_fact / total * 100, 1),
        },
        "funnel": funnel,
        "gaps": gaps,
        "mensual": mensual,
        "ajustes": ajustes,
        "impacto": imp,
        "medicion": {
            "media": boot["media"],
            "ci_low": boot["ci_low"],
            "ci_high": boot["ci_high"],
            "muestras": muestras,
            "metrica_norte": "conversión registro → primera factura (14 días)",
            "diseno": "A/B por contacto: control sin intervención vs. flujo IA",
            "leading": "% que completa el paso desbloqueado en 48h y time-to-invoice",
            "regla_decision": (
                "Descarto la intervención si el IC 95% de la diferencia (tratamiento vs "
                "control) incluye 0. La adopto si excluye 0 y el lift ≥ +10% relativo "
                "sobre el 36,5% actual."
            ),
            "cuando_intervenir": (
                "Intervenir temprano: el 90% de los que facturan lo hacen en ≤7 días desde "
                "el registro (mediana 4). Toque en D+1, refuerzo en D+3, último en D+7. "
                "Pasado D+14 sin avance se deja de enviar email y se pasa a in-app/gestor."
            ),
        },
        "plan": plan,
        # Qué es real (viene de los CSV) y qué es simulado/hipótesis (marcado para no engañar)
        "nota_datos": {
            "real": [
                "funnel (1.500 → 548)",
                "gaps (300 / 427 / 225 atascados)",
                "NSM mes a mes (39,5% → 33,8%)",
                "conversión actual 36,5% + IC 95% bootstrap",
                "tamaño de muestra (fórmula)",
            ],
            "simulado": [
                "A/B por clics y 'avanzó de etapa' (no hay envíos ni clics en los CSV)",
                "escenarios de impacto (recuperar 10/20/30% es hipótesis, no dato medido)",
            ],
        },
    }
    return _FLOW


# ---------- API ----------
def api_response(path, query):
    if path == "/health":
        return {"status": "ok", "service": "cuadra-demo"}
    if path == "/api/flow":
        return flow_data()
    if path == "/api/activation":
        return {
            "emails": activation.catalog_for_frontend(),
            "ab": activation.ab_scoreboard(),
            "guardrailes": activation.GUARDRAILES,
            "guardrailes_metricas": activation.GUARDRAILES_METRICAS,
            "regla_timing": activation.REGLA_TIMING,
            "reglas_marca": activation.REGLAS_MARCA,
        }
    if path == "/api/demo":
        etapa = query.get("etapa", ["configuro_empresa"])[0]
        if etapa not in activation.EMAIL_CATALOG:  # input validation
            return {"error": "etapa no válida",
                    "validas": sorted(activation.EMAIL_CATALOG)}
        email = activation.email_for_stage(etapa, nombre="María")
        return {"etapa": etapa, "email": email}
    return None


class Handler(BaseHTTPRequestHandler):
    server_version = "CuadraDemo/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.address_string(), fmt % args))

    def _send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, rel_path):
        if rel_path in ("", "/"):
            rel_path = "index.html"
        name = rel_path.lstrip("/")
        if name in ("reporte_flujo.html", "reporte_flujo.json"):
            full = os.path.normpath(os.path.join(ROOT, name))
        else:
            full = os.path.normpath(os.path.join(WEB, name))
        if not (full.startswith(WEB) or full.startswith(ROOT)) or not os.path.isfile(full):
            self.send_error(404, "Not found")
            return
        ctype = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".json": "application/json; charset=utf-8",
            ".svg": "image/svg+xml",
            ".png": "image/png",
            ".ico": "image/x-icon",
        }.get(os.path.splitext(full)[1], "application/octet-stream")
        with open(full, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path.startswith("/api/") or path == "/health":
            data = api_response(path, query)
            if data is None:
                self._send_json({"error": "not found"}, 404)
            else:
                self._send_json(data)
            return
        self._send_file(path)


def main():
    ap = argparse.ArgumentParser(description="Demo web de Cuadra")
    ap.add_argument("--port", type=int, default=8000, help="puerto (default 8000)")
    args = ap.parse_args()

    # precarga los datos del flujo para que la primera petición sea instantánea
    flow_data()

    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://localhost:{args.port}"
    print("=" * 64, flush=True)
    print("  CUADRA · demo web del flujo de activación", flush=True)
    print("=" * 64, flush=True)
    print(f"  Abre en tu navegador:  {url}", flush=True)
    print(flush=True)
    print("  Escenas: Google → landing → registro → app →", flush=True)
    print("           bandeja (emails) → war room (Google Chat) →", flush=True)
    print("           panel de datos → flujo + medición", flush=True)
    print(flush=True)
    print("  Ctrl+C para detener.", flush=True)
    print("=" * 64, flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nDetenido.")


if __name__ == "__main__":
    main()
