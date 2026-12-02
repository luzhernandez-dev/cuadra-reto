"""Tests del flujo de Cuadra (unittest, solo stdlib).

Se ejecutan desde la raíz del repo:

    python3 -m unittest discover -s tests -v

Cubren: embudo (totales), medición (bootstrap/muestra/impacto), correos por etapa,
verificación de salida de la IA (guard de marca), priorización y validación de inputs.
"""
import os
import sys
import unittest

# permite `import engine` al correr desde la raíz del repo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import activation, measure  # noqa: E402
from engine.orchestrator import Orchestrator  # noqa: E402


class TestFunnel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = Orchestrator()

    def test_totales_funnel(self):
        s = self.o.funnel_summary()
        self.assertEqual(s["total_registrados"], 1500)
        self.assertEqual(s["facturaron"], 548)
        self.assertEqual(s["no_facturaron"], 952)

    def test_inputs_limpios_sin_descartes(self):
        # los CSV de entrada están limpios: no debe descartarse ninguna fila
        self.assertEqual(self.o._skipped, {"crm": 0, "eventos": 0, "pagos": 0})


class TestMeasure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = Orchestrator()
        cls.max_idx = {cid: cls.o.max_stage(cid) for cid in cls.o.events}

    def test_bootstrap_ci_ordenado(self):
        b = measure.bootstrap_conversion(self.max_idx, n=200, seed=42)
        self.assertLess(b["ci_low"], b["media"])
        self.assertLess(b["media"], b["ci_high"])
        self.assertTrue(0 <= b["ci_low"] <= 100)

    def test_mayor_lift_menos_muestra(self):
        n1 = measure.sample_size(0.365, 0.365 * 1.10)
        n2 = measure.sample_size(0.365, 0.365 * 1.25)
        self.assertLess(n2, n1)

    def test_impacto_creciente(self):
        imp = measure.impact_scenarios(self.max_idx)
        convs = [e["conversion_final"] for e in imp["escenarios"]]
        self.assertEqual(convs, sorted(convs))


class TestActivation(unittest.TestCase):
    def test_email_formato_ok(self):
        for k in ["entrar", "primera", "terminar", "volver"]:
            e = activation.email_for_stage(k, nombre="María")
            self.assertIn("María", e["cuerpo"])
            self.assertNotIn("{", e["cuerpo"])
            self.assertLessEqual(len(e["asunto"]), 50)

    def test_email_sin_emojis(self):
        for k in ["entrar", "primera", "terminar", "volver"]:
            e = activation.email_for_stage(k, nombre="María")
            self.assertTrue(activation.verify_output(e["cuerpo"])[0], k)


class TestVerifyOutput(unittest.TestCase):
    def test_rechaza_emojis(self):
        ok, issues = activation.verify_output("Hola 🚀 te falta un paso")
        self.assertFalse(ok)
        self.assertTrue(any("emoji" in i for i in issues))

    def test_rechaza_urgencia_falsa(self):
        self.assertFalse(activation.verify_output("Esto es URGENTE, si no facturas hoy o nunca")[0])

    def test_rechaza_marca_ajena(self):
        self.assertFalse(activation.verify_output("Desde Facturify te avisamos")[0])

    def test_rechaza_no_tuteo(self):
        self.assertFalse(
            activation.verify_output("Le recordamos que usted debe completar sus datos para continuar")[0]
        )

    def test_acepta_bueno(self):
        ok, issues = activation.verify_output(
            "María, te falta un minuto para tu primera factura. Terminemos juntos."
        )
        self.assertTrue(ok, issues)


class TestPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = Orchestrator()

    def test_plan_ordenado_por_score(self):
        plan = self.o.plan()
        scores = [p["score"] for p in plan]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertGreater(len(plan), 0)

    def test_intervencion_completa(self):
        etapas_validas = {"configuro_empresa", "creo_cliente", "emitio_primera_factura"}
        for p in self.o.plan(limit=5):
            self.assertTrue(p["mensaje"])
            self.assertTrue(p["variante_b"])
            self.assertIn(p["etapa_atasco"], etapas_validas)


if __name__ == "__main__":
    unittest.main()
