"""Motor de activación por etapa de Cuadra.

Replica el principio del "Motor de activación por etapa": a cada usuario se le
escribe según la ETAPA del embudo donde está atascado (no según los días desde
que se registró), con un correo de intención clara, A/B de asunto y botón, y
guardarraíles de envío.

Solo stdlib.
"""
import re

# Etapas del embudo de Cuadra (eventos_producto.csv)
STAGES = ["registro", "configuro_empresa", "creo_cliente", "emitio_primera_factura", "emitio_5_facturas"]

# Mapa: etapa máxima alcanzada -> etapa que falta -> correo de intención
# (los 4 correos del motor de Cuadra: entrar, primera, terminar y volver)
EMAIL_CATALOG = {
    "entrar": {
        "nombre": "entrar",
        "emoji": "👋",
        "para": "Solo creó la cuenta (no completó su empresa)",
        "etapa_max": "registro",
        "siguiente_paso": "configuro_empresa",
        "objetivo": "completar los datos de tu empresa (NIF + dirección fiscal)",
        "destino": 1,
        "ayuda": {
            "titulo": "Configurar tu empresa",
            "tip": "Entra en Configuración > Empresa y rellena NIF/CIF, razón social y dirección fiscal. Sin NIF y dirección no se activa la emisión.",
        },
        "asuntos": [
            "Te falta un minuto para tu primera factura",
            "Tu cuenta de Cuadra sigue lista para ti",
            "Tu primera factura te toma un minuto",
        ],
        "botones": [
            "Completar mis datos",
            "Terminar mi cuenta",
            "Empezar a facturar",
        ],
        "cuerpo": (
            "Hola {nombre},\n\n"
            "Creaste tu cuenta de Cuadra y ya casi estás facturando. Solo te falta un paso para dejar "
            "tu empresa lista: completar tu NIF y tu dirección fiscal.\n\n"
            "Te toma menos de un minuto y lo haces una sola vez. Sin estos datos no podemos emitir "
            "facturas a tu nombre.\n\n"
            "Cuando esté, te llevamos a tu primera factura en 3 pasos."
        ),
    },
    "primera": {
        "nombre": "primera",
        "emoji": "🚀",
        "para": "Empresa a medias (no creó su primer cliente)",
        "etapa_max": "configuro_empresa",
        "siguiente_paso": "creo_cliente",
        "objetivo": "crear tu primer cliente y facturar en 3 clics",
        "destino": 2,
        "ayuda": {
            "titulo": "Crear tu primera factura",
            "tip": "En Ventas > Facturas pulsa Nueva factura. Si el cliente no existe, pulsa Crear cliente y completa sus datos fiscales.",
        },
        "asuntos": [
            "Tu primera factura, en 3 pasos",
            "Tu cliente puede recibir tu factura hoy",
            "Tu primera factura está más cerca de lo que crees",
        ],
        "botones": [
            "Crear mi primer cliente",
            "Hacer mi primera factura",
            "Ver los 3 pasos",
        ],
        "cuerpo": (
            "Hola {nombre},\n\n"
            "Ya diste el paso más difícil: tu empresa está lista. Ahora viene lo mejor, tu primera "
            "factura.\n\n"
            "El primer paso es crear tu cliente con su nombre y su NIF. Después eliges el producto o "
            "servicio, su precio y el IVA, y Cuadra calcula el total solo.\n\n"
            "En menos de 3 minutos la tienes emitida y tu cliente la recibe al momento."
        ),
    },
    "terminar": {
        "nombre": "terminar",
        "emoji": "🏁",
        "para": "Cliente creado, factura a medias (no emitió)",
        "etapa_max": "creo_cliente",
        "siguiente_paso": "emitio_primera_factura",
        "objetivo": "emitir tu primera factura",
        "destino": 3,
        "ayuda": {
            "titulo": "Configurar el IVA de tus productos",
            "tip": "Cada producto lleva su propio IVA (Inventario > Productos y servicios). Al facturar, el impuesto se calcula solo.",
        },
        "asuntos": [
            "Te faltó un paso para emitir tu factura",
            "Tu factura quedó a medio camino",
            "Terminemos juntos tu primera factura",
        ],
        "botones": [
            "Terminar mi factura",
            "Emitir mi factura",
            "Continuar donde lo dejé",
        ],
        "cuerpo": (
            "Hola {nombre},\n\n"
            "Vimos que dejaste tu factura a medio camino. No pasa nada, pasa todo el tiempo.\n\n"
            "Te falta un solo paso: elegir el producto o servicio, su precio y el IVA, y pulsar "
            "Guardar y emitir.\n\n"
            "Cuadra asigna el número y el vencimiento solos. Tu cliente la recibe al momento."
        ),
    },
    "volver": {
        "nombre": "volver",
        "emoji": "🔁",
        "para": "Facturó y lleva tiempo sin hacerlo",
        "etapa_max": "emitio_primera_factura",
        "siguiente_paso": "emitio_5_facturas",
        "objetivo": "volver a facturar",
        "destino": "nueva",
        "ayuda": {
            "titulo": "Enviar una factura por correo",
            "tip": "Puedes enviar cualquier factura emitida por correo: ábrela y pulsa Más acciones > Enviar por correo.",
        },
        "asuntos": [
            "Tu próxima factura, en un minuto",
            "Tus clientes siguen guardados en Cuadra",
            "Vuelve a facturar con Cuadra",
        ],
        "botones": [
            "Nueva factura",
            "Facturar de nuevo",
            "Ver mis clientes",
        ],
        "cuerpo": (
            "Hola {nombre},\n\n"
            "Hace tiempo que no facturas y queríamos recordarte que todo sigue en su sitio: tus "
            "clientes, tus productos y tu IVA.\n\n"
            "Emitir tu próxima factura te toma un minuto y tu cliente la recibe al momento por correo."
        ),
    },
}


def email_for_stage(stage_key, variant_subject=0, variant_button=0, nombre="María"):
    """Devuelve el correo completo (asunto + cuerpo + botón) para una etapa."""
    e = EMAIL_CATALOG[stage_key]
    return {
        "nombre": e["nombre"],
        "emoji": e["emoji"],
        "para": e["para"],
        "siguiente_paso": e["siguiente_paso"],
        "objetivo": e["objetivo"],
        "asunto": e["asuntos"][variant_subject % 3],
        "cuerpo": e["cuerpo"].format(nombre=nombre),
        "boton": e["botones"][variant_button % 3],
    }


def catalog_for_frontend():
    """Catálogo completo (con variantes) para el frontend."""
    return {
        k: {
            "nombre": v["nombre"],
            "emoji": v["emoji"],
            "para": v["para"],
            "objetivo": v["objetivo"],
            "destino": v["destino"],
            "ayuda": v["ayuda"],
            "siguiente_paso": v["siguiente_paso"],
            "asuntos": v["asuntos"],
            "botones": v["botones"],
            "cuerpo": v["cuerpo"],
        }
        for k, v in EMAIL_CATALOG.items()
    }


# ---------- A/B continuo (SIMULADO, determinista — solo para la demo) ----------
# La ganadora se decide por la MÉTRICA DE NEGOCIO "avanzó de etapa" (proxy rápido de la
# NSM: emitir la 1ª factura). Los clics/aperturas son solo leading indicators, nunca el
# resultado. Los números de esta función son simulados (no vienen de los CSV de datos).
def ab_scoreboard(seed=42):
    """Marcador A/B por correo — SIMULADO de forma determinista para ilustrar la demo.

    No confundir con datos reales: los CSV solo tienen registro/eventos/pagos, no envíos
    ni clics. Aquí se genera una tabla de ejemplo para mostrar el mecanismo de decisión.
    """
    import random
    rng = random.Random(seed)
    board = {}
    for key in EMAIL_CATALOG:
        variantes = []
        # la variante "ganadora" se fija de forma determinista (distinta por correo)
        ganadora_idx = rng.randint(0, 2)
        for i in range(3):
            # cohorte simulada (un tercio del gap, p. ej. ~100 por variante)
            enviados = rng.randint(60, 120)
            # clics: entre 18% y 42% de los enviados
            clics = int(enviados * rng.uniform(0.18, 0.42))
            # "avanzó de etapa" es un subconjunto de los clics (no puedes avanzar sin clic);
            # la variante ganadora tiene una tasa de avance claramente superior
            av_rate = rng.uniform(0.25, 0.55) + (0.20 if i == ganadora_idx else 0.0)
            avanzo = int(clics * av_rate)
            variantes.append({
                "variante": chr(65 + i),  # A, B, C
                "enviados": enviados,
                "clics": clics,
                "avanzo_etapa": avanzo,
                "ctr": round(clics / enviados * 100, 1),
            })
        # ganadora actual = la de mejor tasa de "avanzó de etapa" (métrica de negocio)
        variantes.sort(key=lambda v: (-v["avanzo_etapa"] / max(v["enviados"], 1)))
        board[key] = {
            "variantes": variantes,
            "ganadora": variantes[0]["variante"],
            "decidido_por": "avanzó de etapa (métrica de negocio; clics = leading indicator)",
            "metrica_fondo": "avanzó de etapa",
            "simulado": True,
        }
    return board


# ---------- Guardarraíles ----------
GUARDRAILES = [
    "Máx 15 correos al día (lote diario a las 12:50).",
    "No escribir a quien recibió otro correo en los últimos 5 días.",
    "Rebote → la dirección queda bloqueada para siempre.",
    "Si rebotes > 2% o hay queja de spam, el motor se detiene solo y avisa.",
    "Cuentas internas/de prueba, correos desechables y dominios sin buzón quedan fuera.",
    "La métrica de fondo es 'avanzó de etapa', no aperturas.",
]

# ---------- Métricas de guardarraíl (protección) ----------
# Lo que el equipo vigila para proteger a los usuarios y la reputación de envío.
# Cada métrica tiene umbral + acción automática. Es la "protección" del motor.
GUARDRAILES_METRICAS = [
    {"metrica": "Tasa de rebotes", "umbral": "> 2%", "accion": "auto-stop del motor + aviso al equipo"},
    {"metrica": "Quejas de spam", "umbral": "> 0,1%", "accion": "auto-stop + revisión manual del copy"},
    {"metrica": "Bajas / opt-out", "umbral": "cualquier baja", "accion": "suprimir de inmediato, no recontactar"},
    {"metrica": "Frecuencia por usuario", "umbral": "máx 1 correo cada 5 días", "accion": "supresión temporal (no tocar)"},
    {"metrica": "Volumen diario", "umbral": "máx 15 correos/día", "accion": "encolar y diferir al día siguiente"},
    {"metrica": "Direcciones bloqueadas", "umbral": "rebote o queja previa", "accion": "bloqueo permanente"},
]

# ---------- Regla de cuándo intervenir (timing) ----------
# El dato clave del funnel: el 90% de los que facturan lo hacen en ≤7 días desde el
# registro (mediana 4). Intervenir tarde = usuario ya frío. Por eso el toque es temprano.
REGLA_TIMING = [
    {"momento": "D+1 (24 h)", "toque": "1er correo", "motivo": "aún hay impulso tras el registro"},
    {"momento": "D+3 (72 h)", "toque": "2º correo + in-app", "motivo": "reforzar al que no avanzó el paso"},
    {"momento": "D+7", "toque": "último correo", "motivo": "p90 de emisión real; última ventana útil"},
    {"momento": "D+14 sin avance", "toque": "parar email", "motivo": "no quemar la dirección: pasa a in-app/gestor"},
    {"motivo": "nunca antes de 5 días desde el último envío (supresión)"},
]

REGLAS_MARCA = [
    "Tuteo, tono cercano y práctico.",
    "Sin lenguaje ERP ni tecnicismos.",
    "Sin urgencia falsa ni multas.",
    "Siempre un CTA concreto del siguiente paso.",
]


# ---------- Verificación de la salida de la IA (guard de marca) ----------
# Antes de usar un texto generado por el LLM, se comprueba contra las reglas de marca.
# Si falla, el orquestador descarta la salida y usa la plantilla determinista (fallback).
_EMOJI = re.compile(
    r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2190-\u21FF\u2B00-\u2BFF\u2700-\u27BF\uFE0F\u2E80-\u2EFF]"
)
_PALABRAS_URGENCIA = ("urgente", "último aviso", "multa", "sanción", "penaliz", "bloqueado ya", "hoy o nunca")
_MARCAS_AJENAS = ("facturify", "invoicea")  # marcas ajenas (ficticias): el guard rechaza menciones a otros productos


def verify_output(text, subject_max=50):
    """Verifica un texto generado por IA contra el guard de marca de Cuadra.

    Devuelve (ok, issues). `ok` es False si el texto incumple alguna regla.
    Se usa para descartar salidas del LLM que rompan el tono o la marca.
    """
    issues = []
    if not text or not str(text).strip():
        return (False, ["vacío"])
    t = str(text)
    if _EMOJI.search(t):
        issues.append("contiene emojis")
    tl = t.lower()
    for w in _PALABRAS_URGENCIA:
        if w in tl:
            issues.append("urgencia falsa/multa: " + w)
    for w in _MARCAS_AJENAS:
        if w in tl:
            issues.append("marca ajena: " + w)
    if re.search(r"\busted\b|\bustedes\b", t, re.IGNORECASE):
        issues.append("no usa tuteo")
    if len(t.strip()) < 10:
        issues.append("demasiado corto")
    if len(t) > 600:
        issues.append("demasiado largo")
    return (len(issues) == 0, issues)


if __name__ == "__main__":
    import json
    print(json.dumps({
        "emails": catalog_for_frontend(),
        "ab": ab_scoreboard(),
        "guardrailes": GUARDRAILES,
        "reglas_marca": REGLAS_MARCA,
    }, ensure_ascii=False, indent=2))
