# Evidencia de pruebas

Última ejecución: **30 nov 2026**. Todo en verde.

## 1. Tests unitarios (Python, `unittest`, solo stdlib)

```bash
python3 -m unittest discover -s tests -v
```

```
test_email_formato_ok (test_engine.TestActivation) ... ok
test_email_sin_emojis (test_engine.TestActivation) ... ok
test_inputs_limpios_sin_descartes (test_engine.TestFunnel) ... ok
test_totales_funnel (test_engine.TestFunnel) ... ok
test_bootstrap_ci_ordenado (test_engine.TestMeasure) ... ok
test_impacto_creciente (test_engine.TestMeasure) ... ok
test_mayor_lift_menos_muestra (test_engine.TestMeasure) ... ok
test_intervencion_completa (test_engine.TestPlan) ... ok
test_plan_ordenado_por_score (test_engine.TestPlan) ... ok
test_acepta_bueno (test_engine.TestVerifyOutput) ... ok
test_rechaza_emojis (test_engine.TestVerifyOutput) ... ok
test_rechaza_marca_ajena (test_engine.TestVerifyOutput) ... ok
test_rechaza_no_tuteo (test_engine.TestVerifyOutput) ... ok
test_rechaza_urgencia_falsa (test_engine.TestVerifyOutput) ... ok

Ran 14 tests in 0.181s — OK
```

Cubre: embudo, medición (bootstrap/impacto/muestra), correos, verificación de salida de la IA
(`verify_output`) y priorización.

## 2. Paridad Python ↔ JavaScript

El motor determinista se porta a `web/engine.js`. Verificado que ambos producen los **mismos
resultados** sobre el mismo dataset:

| Magnitud | Python (`run.py`/`server.py`) | JS (`web/engine.js`) | ¿Paridad? |
|---|---|---|---|
| Registrados / facturaron | 1.500 / 548 | 1.500 / 548 | ✅ |
| Conversión | 36,5% | 36,5% | ✅ |
| Gaps (registro / config / cliente) | 300 / 427 / 225 | 300 / 427 / 225 | ✅ |
| Impacto 10% (nuevos / conversión) | +66,5 / 41,0% | +66,5 / 41,0% | ✅ |
| Muestra +18% relativo | 866 por grupo | 866 por grupo | ✅ |
| Score de C00074 | 76,7 (configuro_empresa) | 76,7 (configuro_empresa) | ✅ |
| Bootstrap IC 95% | 34,2–39,0 | 34,1–38,9 | ⚠️ ±0,1 pp* |

\* *El IC bootstrap difiere ±0,1 pp por el PRNG (Mersenne Twister en Python vs. mulberry32 en JS).
Es ruido Monte Carlo del propio bootstrap (mismo estimador, misma semilla 42), no un error funcional.*

## 3. Pruebas end-to-end de la app (navegador real)

Ejecutadas sobre `http://localhost:8123` con la app estática (motor en el navegador):

| Caso | Resultado | Observación |
|---|---|---|
| Carga de `data/cuadra.json` | ✅ HTTP 200 (608 KB) | sin errores de consola |
| Funnel/NSM renderizados | ✅ | war room y flujo muestran 1.500 → 548 |
| Consulta por ID válido (`C00074`) | ✅ | Adrián · configuro_empresa · score 76,7 · diagnóstico + mensajes A/B |
| Consulta por ID que ya facturó (`C00123`) | ✅ | "ya emitió su primera factura: no requiere intervención" |
| Consulta por ID inválido (`NOEXISTE`) | ✅ | "No existe el contacto" (sin excepción) |
| Añadir contacto (nuevo registro) | ✅ | 1.500 → 1.501 registrados; conversión y atascados recalculados |
| What-if (slider 10% y 30%) | ✅ | +66,5 (→41,0%) y +199,6 (→49,8%) |
| Estados de carga/error | ✅ | overlay de carga y botón "Reintentar" (verificado en código + fetch falla controlado) |
| 0 errores de consola | ✅ | `console` level error vacío tras navegar todas las escenas |

## 4. Manejo de errores y casos límite

- **Datos incompletos en alta**: `addContact` valida `id_contacto` y `nombre`; devuelve error
  legible sin romper el flujo.
- **ID duplicado**: `addContact` rechaza si ya existe.
- **Contacto inexistente en `lookup`**: no lanza excepción (validación temprana en `intervention`).
- **Fetch de datos fallido**: overlay de error + botón reintentar (sin estado roto).
- **Inputs de `/api/demo`**: `server.py` valida la etapa y devuelve las válidas.

## 5. Reproducibilidad

```bash
git clone <repo>
cd reto-cuadra
python3 run.py                        # flujo completo (sin dependencias)
python3 -m unittest discover -s tests # 14 tests
python3 server.py                     # demo local en :8000
python3 build_static.py               # regenera web/data/cuadra.json
```

## 6. Limitaciones conocidas (no declaradas como probadas)

- **Envío real** de correos/in-app/gestor: no implementado (se genera y prioriza, no se despacha).
- **A/B e impacto**: simulados/hipótesis (los CSV no tienen envíos ni clics); etiquetados como tales.
- **LLM en la URL desplegada**: no corre (expondría la key); el LLM se demuestra en `run.py` local.
- **Auth/DB/predictivo**: propuesto como futuro, no construido.

Nada de esto se declara como "funcionando"; cada punto está explícitamente marcado como
implementado/medido vs. propuesto/estimado.
