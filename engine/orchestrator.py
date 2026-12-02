"""Orquestador del flujo de IA: de registrarse a facturar.

Pipeline end-to-end (determinista + capa LLM opcional):
  1. Ingesta  -> CRM + eventos + pagos
  2. Detección -> en qué etapa se queda cada usuario (el "camino dañado")
  3. Priorización -> score por riesgo (canal/segmento de baja conversión + días atascado)
  4. Generación -> intervención personalizada (mensaje + artículo + nota + canal)
  5. Salida -> plan accionable (lista priorizada), listo para medir con un A/B

Solo usa stdlib. La "IA" es la capa `llm` (agnóstica); sin clave, usa reglas.
"""
import csv
import os
from collections import defaultdict
from datetime import date

from .knowledge import KnowledgeBase
from . import llm
from . import activation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "datos")

TODAY = date(2026, 10, 31)  # el enunciado fija "hoy"

STAGES = ["registro", "configuro_empresa", "creo_cliente", "emitio_primera_factura", "emitio_5_facturas"]
STAGE_ORDER = {s: i for i, s in enumerate(STAGES)}
# Etapa que hay que "desbloquear" cuando el usuario está atascado en la anterior
NEXT_STAGE = {
    "registro": "configuro_empresa",
    "configuro_empresa": "creo_cliente",
    "creo_cliente": "emitio_primera_factura",
    "emitio_primera_factura": "emitio_5_facturas",
}

# Tasas de conversión registro->factura por atributo (precalculadas en análisis).
# Se usan como "señal de riesgo": a menor conversión, mayor prioridad.
CANAL_RISK = {"organico": 0.228, "referido": 0.463, "contador": 0.514, "pago": 0.643}
SEGMENTO_RISK = {"autonomo": 0.259, "pyme": 0.509}


def _d(s):
    y, m, dd = s.split("-")
    return date(int(y), int(m), int(dd))


def _valid_fecha(s):
    """Valida formato YYYY-MM-DD (input validation)."""
    try:
        if not s:
            return False
        _d(s)
        return True
    except (ValueError, AttributeError):
        return False


class Contact:
    def __init__(self, row):
        self.id = row["id_contacto"]
        self.nombre = row["nombre"]
        self.email = row["email"]
        self.fecha_registro = row["fecha_registro"]
        self.canal = row["canal"]
        self.segmento = row["segmento"]
        self.actividad = row["actividad"]
        self.etapa_crm = row["etapa_crm"]

    @classmethod
    def valid(cls, row):
        """Valida una fila del CRM antes de usarla (input validation)."""
        return all(row.get(k) for k in ("id_contacto", "nombre", "email", "fecha_registro"))


class Orchestrator:
    def __init__(self):
        self.kb = KnowledgeBase()
        self.contacts = {}
        self.events = defaultdict(set)       # id -> set(eventos)
        self.event_dates = defaultdict(dict)  # id -> {evento: fecha}
        self.pagos = set()
        self._skipped = {"crm": 0, "eventos": 0, "pagos": 0}
        self._load()

    def _load(self):
        with open(os.path.join(DATA, "crm_contactos.csv"), newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if not Contact.valid(row):
                    self._skipped["crm"] += 1
                    continue
                if not _valid_fecha(row["fecha_registro"]):
                    self._skipped["crm"] += 1
                    continue
                self.contacts[row["id_contacto"]] = Contact(row)
        with open(os.path.join(DATA, "eventos_producto.csv"), newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cid = row.get("id_contacto", "")
                evento = row.get("evento", "")
                fecha = row.get("fecha", "")
                if not cid or not evento or not _valid_fecha(fecha):
                    self._skipped["eventos"] += 1
                    continue
                self.events[cid].add(evento)
                self.event_dates[cid][evento] = fecha
        with open(os.path.join(DATA, "pagos.csv"), newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cid = row.get("id_contacto", "")
                if not cid:
                    self._skipped["pagos"] += 1
                    continue
                self.pagos.add(cid)

    # ---------- 1. Ingesta / 2. Detección ----------
    def max_stage(self, cid):
        evs = self.events.get(cid, set())
        idxs = [STAGE_ORDER[e] for e in evs if e in STAGE_ORDER]
        return max(idxs) if idxs else 0

    def stuck_stage(self, cid):
        """Etapa que falta desbloquear (None si ya facturó)."""
        idx = self.max_stage(cid)
        if idx >= STAGE_ORDER["emitio_primera_factura"]:
            return None
        return NEXT_STAGE[STAGES[idx]]

    def days_since_registro(self, cid):
        fr = self.event_dates[cid].get("registro")
        if not fr:
            c = self.contacts.get(cid)
            fr = c.fecha_registro if c else None
        if not fr:
            return None
        return (TODAY - _d(fr)).days

    def stuck_users(self):
        """Usuarios que aún no facturan, con su etapa de atasco."""
        out = []
        for cid in self.events:
            stage = self.stuck_stage(cid)
            if stage is not None and cid in self.contacts:
                out.append(cid)
        return out

    # ---------- 3. Priorización ----------
    def score(self, cid):
        c = self.contacts[cid]
        stage = self.stuck_stage(cid)
        days = self.days_since_registro(cid) or 0

        # riesgo por atributo (inverso de conversión)
        canal_conv = CANAL_RISK.get(c.canal, 0.3)
        seg_conv = SEGMENTO_RISK.get(c.segmento, 0.3)
        attr_risk = ((1 - canal_conv) + (1 - seg_conv)) / 2  # 0..1

        # peso por etapa (creo_cliente es el atasco más valioso de desbloquear)
        stage_weight = {
            "creo_cliente": 1.0,
            "configuro_empresa": 0.9,
            "emitio_primera_factura": 0.8,
            "registro": 0.7,
        }.get(stage, 0.5)

        # urgencia por inactividad: 7 días es el p90 para facturar
        inactivity = min(days / 7.0, 2.0)  # 0..2

        score = round(100 * (0.55 * attr_risk + 0.30 * stage_weight + 0.15 * (inactivity / 2.0)), 1)
        return score

    # ---------- 4. Generación de intervención ----------
    def intervention(self, cid):
        """Devuelve el dict de intervención para un usuario atascado."""
        c = self.contacts[cid]
        stage = self.stuck_stage(cid)
        days = self.days_since_registro(cid)
        if stage is None:
            return None

        articles = self.kb.article_for_stage(stage)
        notes = self.kb.note_for_stage(stage)

        # Mensaje determinista (fallback) personalizado
        fallback = self._fallback_message(c, stage, days)
        system = (
            "Eres el asistente de activación de Cuadra, un software de facturación para "
            "autónomos y pymes de España. Escribes mensajes cortos y cálidos (máx 60 palabras, "
            "español de España, tuteo) que ayudan al usuario a dar el siguiente paso concreto. "
            "Habla del hito (su primera factura), no del dinero ni de funciones. Sin emojis, sin "
            "urgencia falsa, sin planes ni marcas ajenas. No inventes funciones que no existen."
        )
        user = (
            f"Usuario: {c.nombre} (segmento {c.segmento}, actividad {c.actividad}), "
            f"llegó por canal {c.canal}, lleva {days if days is not None else '?'} días registrado "
            f"y está atascado en el paso '{stage}'. "
            f"Artículo de ayuda relevante: {articles[0].title if articles else '—'}. "
            "Redacta un mensaje breve que le ayude a desbloquear ese paso."
        )
        mensaje = llm.generate(system, user, fallback, verify=activation.verify_output)

        return {
            "id_contacto": cid,
            "nombre": c.nombre,
            "email": c.email,
            "canal": c.canal,
            "segmento": c.segmento,
            "actividad": c.actividad,
            "dias_registrado": days,
            "etapa_atasco": stage,
            "score": self.score(cid),
            "diagnostico": self.diagnose(cid),
            "mensaje": mensaje,
            "variante_b": self._message_variant_b(c, stage),
            "articulo": articles[0].title if articles else None,
            "articulo_archivo": articles[0].filename if articles else None,
            "nota": notes[0].title if notes else None,
            "canal_envio": self._channel(c),
        }

    def _channel(self, c):
        """Elige el canal de envío según el canal de adquisición."""
        if c.canal == "organico":
            return "in-app + email"
        if c.canal == "pago":
            return "email (onboarding)"
        if c.canal == "contador":
            return "gestor/contador"
        return "email"

    def _fallback_message(self, c, stage, days):
        nombre = c.nombre
        if stage == "configuro_empresa":
            return (
                f"{nombre}, te falta un minuto para tu primera factura. Solo necesitas tu NIF y tu "
                "dirección fiscal y Cuadra queda listo. Es una vez y para siempre. Te lo dejamos "
                "en 3 pasos."
            )
        if stage == "creo_cliente":
            return (
                f"{nombre}, ya diste el paso más difícil: tu empresa está lista. Ahora falta lo "
                "mejor: tu primera factura. Son 3 pasos y te acompañamos en cada uno. Empecemos "
                "por el primero: tu primer cliente."
            )
        if stage == "emitio_primera_factura":
            return (
                f"{nombre}, vimos que dejaste tu factura a medio camino. No pasa nada, pasa todo "
                "el tiempo. Te faltó un solo paso: añadir el servicio y darle a emitir. "
                "Terminémosla juntos y tu cliente la recibe al momento."
            )
        return (
            f"{nombre}, te damos la bienvenida a Cuadra. Tu primera factura te toma un minuto: "
            "solo necesitas completar tus datos y listo. Te acompañamos en cada paso."
        )

    def _message_variant_b(self, c, stage):
        """Variante B del mensaje (tono beneficio), para A/B."""
        nombre = c.nombre
        if stage == "configuro_empresa":
            return (
                f"{nombre}, tu cuenta de Cuadra sigue lista para ti. Solo falta tu NIF y tu "
                "dirección fiscal para tu primera factura. Tómate un minuto y lo dejamos listo."
            )
        if stage == "creo_cliente":
            return (
                f"{nombre}, tu cliente puede recibir tu factura hoy. Ya tienes tu empresa lista; "
                "solo falta crear tu primer cliente y emitir. Te acompañamos en los 3 pasos."
            )
        if stage == "emitio_primera_factura":
            return (
                f"{nombre}, terminemos juntos tu primera factura. La dejaste a medias y te falta un "
                "solo paso. Vuelve y en un minuto tu cliente la recibe."
            )
        return (
            f"{nombre}, tu primera factura te toma un minuto. Completa tus datos y Cuadra se "
            "encarga del resto."
        )

    # ---------- diagnóstico causal (por qué está atascado) ----------
    def diagnose(self, cid):
        """Hipótesis de causa raíz del atasco (LLM si hay clave, si no reglas)."""
        c = self.contacts[cid]
        stage = self.stuck_stage(cid)
        days = self.days_since_registro(cid)
        if stage is None:
            return "Ya factura; no requiere diagnóstico."
        fallback = self._fallback_diagnosis(c, stage, days)
        system = (
            "Eres un analista de activación de un SaaS de facturación. En 1-2 frases, en español "
            "de España, explica POR QUÉ este usuario está atascado en un paso concreto, usando su "
            "etapa, segmento, actividad, canal y días desde el registro. Sé específico y accionable. "
            "No inventes funciones."
        )
        user = (
            f"Usuario {c.nombre}: segmento {c.segmento}, actividad {c.actividad}, canal {c.canal}, "
            f"{days if days is not None else '?'} días desde el registro, atascado en '{stage}'."
        )
        return llm.generate(system, user, fallback)

    def _fallback_diagnosis(self, c, stage, days):
        base = f"{c.nombre} ({c.segmento}, {c.actividad}, llegó por {c.canal}, {days if days is not None else '?'} días)."
        if stage == "configuro_empresa":
            return (
                base + " Se registró pero no completó NIF y dirección fiscal, requisito para emitir. "
                "Fricción de setup inicial: el login con Google bajó la entrada pero no garantiza "
                "el alta de datos fiscales."
            )
        if stage == "creo_cliente":
            return (
                base + " Configuró su empresa pero no creó su primer cliente. El producto no le guía "
                "al siguiente paso, y sin cliente no puede facturar. Es la fuga más grande del funnel."
            )
        if stage == "emitio_primera_factura":
            return (
                base + " Creó el cliente pero no emitió: le falta dar de alta productos/servicios con "
                "IVA o completar la emisión. Posible duda con el IVA o con el flujo Guardar y emitir."
            )
        return base + " No ha avanzado tras el registro; necesita el empujón inicial para configurar su empresa."

    # ---------- 4b. La IA contesta y clasifica (trabajo real, no plantilla) ----------
    # Si el usuario responde al mensaje, la IA (1) clasifica la duda —el "por qué"
    # del atasco— y (2) contesta con el artículo del Centro de Ayuda y el enlace al
    # paso exacto. Sin clave, ambos usan un fallback determinista (reglas).

    _REPLY_LABELS = ("duda de IVA", "no encuentra el paso", "no le interesa", "otra duda")

    def classify_reply(self, cid, reply_text):
        """Etiqueta la respuesta del usuario en un 'por qué' (duda de IVA, etc.)."""
        c = self.contacts[cid]
        stage = self.stuck_stage(cid)
        fallback = self._fallback_classify(reply_text)
        system = (
            "Eres el clasificador de un software de facturación español (Cuadra). Lee la "
            "respuesta de un usuario y etiquétala con UNA de estas etiquetas, exactamente: "
            "'duda de IVA', 'no encuentra el paso', 'no le interesa', 'otra duda'. "
            "Responde solo con la etiqueta, sin más texto."
        )
        user = (
            f"Usuario ({c.segmento}, actividad {c.actividad}, atascado en '{stage}') respondió: "
            f'"{reply_text}"'
        )
        label = llm.generate(system, user, fallback).strip()
        # normalizar a una etiqueta conocida
        for known in self._REPLY_LABELS:
            if known.lower() in label.lower():
                return known
        return fallback

    def _fallback_classify(self, reply_text):
        t = (reply_text or "").lower()
        if "iva" in t or "impuesto" in t or "21" in t or "10" in t:
            return "duda de IVA"
        if "no me interesa" in t or "basta" in t or "dejar de" in t or "no quiero" in t:
            return "no le interesa"
        if "no encuentro" in t or "dónde" in t or "no veo" in t or "cómo" in t:
            return "no encuentra el paso"
        return "otra duda"

    def answer_reply(self, cid, reply_text):
        """Contesta la respuesta del usuario con la ayuda correcta + el enlace al paso."""
        c = self.contacts[cid]
        stage = self.stuck_stage(cid)
        articles = self.kb.article_for_stage(stage)
        fallback = self._fallback_answer(c, stage, articles)
        system = (
            "Eres el asistente de Cuadra. Responde la duda del usuario en 1-2 frases, en "
            "español de España, con tuteo y tono cercano. Nombra el artículo del Centro de "
            "Ayuda que resuelve su duda y dile que le dejas el enlace al paso exacto. Sin "
            "emojis, sin urgencia falsa, sin inventar funciones."
        )
        user = (
            f'Usuario {c.nombre} (actividad {c.actividad}) preguntó: "{reply_text}". '
            f"Artículo de ayuda relevante: {articles[0].title if articles else '—'}."
        )
        return llm.generate(system, user, fallback)

    def _fallback_answer(self, c, stage, articles):
        nombre = c.nombre
        art = articles[0].title if articles else "el paso que te falta"
        if stage == "configuro_empresa":
            return (
                f"{nombre}, para emitir necesitas tu NIF y tu dirección fiscal. Te lo explico "
                f"en «{art}» y te dejo el enlace directo para completarlo ahora mismo."
            )
        if stage == "creo_cliente":
            return (
                f"{nombre}, sí: al crear el cliente solo necesitas su nombre y su NIF; el IVA lo "
                f"eliges al añadir el servicio y Cuadra calcula el total. Aquí te lo explico → "
                f"«{art}». Te dejo el enlace para crear tu cliente y continuar."
            )
        if stage == "emitio_primera_factura":
            return (
                f"{nombre}, te faltó un solo paso: añadir el servicio, su precio y el IVA, y pulsar "
                f"Guardar y emitir. Lo tienes en «{art}». Te dejo el enlace para terminarla."
            )
        return (
            f"{nombre}, te ayudo con eso en un momento. Aquí tienes «{art}» y el enlace al paso "
            "exacto para continuar."
        )

    # ---------- 5. Salida: plan priorizado ----------
    def plan(self, limit=None):
        users = self.stuck_users()
        interventions = [self.intervention(cid) for cid in users]
        interventions = [i for i in interventions if i]
        interventions.sort(key=lambda i: (-i["score"], i["id_contacto"]))
        if limit:
            interventions = interventions[:limit]
        return interventions

    # ---------- resumen para el frontend ----------
    def funnel_summary(self):
        counts = defaultdict(int)
        for cid in self.events:
            idx = self.max_stage(cid)
            for i in range(idx + 1):
                counts[STAGES[i]] += 1
        total = len([c for c in self.contacts if "registro" in self.events[c]])

        stuck = defaultdict(int)
        for cid in self.stuck_users():
            stuck[self.stuck_stage(cid)] += 1

        return {
            "total_registrados": total,
            "funnel": [{"etapa": s, "n": counts[s]} for s in STAGES],
            "stuck": {s: stuck.get(NEXT_STAGE.get(s, ""), 0) for s in STAGES[:-1]},
            "facturaron": counts["emitio_primera_factura"],
            "no_facturaron": total - counts["emitio_primera_factura"],
        }


def build_plan():
    """Punto de entrada por CLI: imprime el plan y lo guarda en JSON."""
    o = Orchestrator()
    plan = o.plan(limit=30)
    print(f"Usuarios atascados (no facturan): {len(o.stuck_users())}")
    print(f"Top {len(plan)} intervenciones priorizadas:\n")
    for p in plan:
        print(f"[{p['score']:5.1f}] {p['id_contacto']} {p['nombre']:10s} "
              f"atascado en {p['etapa_atasco']:22s} días={p['dias_registrado']:3d} "
              f"canal={p['canal']:9s} seg={p['segmento']:9s} -> {p['canal_envio']}")
        print(f"        mensaje: {p['mensaje']}")
    return plan


if __name__ == "__main__":
    build_plan()
