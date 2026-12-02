# Checklist de cumplimiento

## A. Requerimientos originales del reto (`ENUNCIADO.md`)

| # | Requerimiento | Estado | Evidencia |
|---|---|---|---|
| A1 | Flujo con IA de punta a punta | ✅ | `run.py` (consola) + demo web desplegable |
| A2 | Hacer que más personas lleguen a facturar | ✅ | Motor de activación por etapa + escenarios de impacto |
| A3 | Decir cómo sabría si funcionó | ✅ | A/B + métrica norte + bootstrap + tamaño de muestra + regla de decisión |
| A4 | Flujo funcionando (correrlo o verlo) | ✅ | `python3 run.py` reproducible + URL Netlify |
| A5 | Video ≤5 min (qué encontré, qué decidí, qué no cubre) | ⚠️ | guion listo; **grabar pendiente** |

## B. Los 10 entregables del brief

| # | Entregable | Estado | Evidencia |
|---|---|---|---|
| 1 | Repositorio organizado y funcional | ✅ | estructura limpia, 14 tests verdes |
| 2 | App desplegada y accesible por URL | ✅ | `https://calm-cheesecake-4291d3.netlify.app` (verificada: dashboard 200, escena IA, números corregidos) |
| 3 | Base de datos funcional | ✅ | `web/data/cuadra.json` (dataset embebido; DB externa declarada innecesaria) |
| 4 | Documentación técnica | ✅ | `README.md` + `ARQUITECTURA.md` |
| 5 | Documentación estratégica | ✅ | `ESTRATEGIA.md` |
| 6 | Diagrama de arquitectura | ✅ | `ARQUITECTURA.md` (Mermaid + ASCII) |
| 7 | Evidencia de pruebas | ✅ | `PRUEBAS.md` + 14 tests unittest |
| 8 | Guion de demo en vivo | ✅ | guion de grabación preparado |
| 9 | Presentación ejecutiva | ✅ | `ESTRATEGIA.md` §8 + `reporte_flujo.html` |
| 10 | Checklist de cumplimiento | ✅ | este documento |

## C. Rúbrica de calidad (cierre previo, commit `dc0a611`)

| Criterio | Estado | Dónde |
|---|---|---|
| Copy cálido (tono cercano, tuteo) | ✅ | `engine/activation.py` |
| Verificación de salida de la IA (`verify_output`) | ✅ | `engine/activation.py` + `tests` |
| Guardarraíles de métricas (rebotes, spam, opt-out, frecuencia, volumen, bloqueo) | ✅ | `engine/activation.py` |
| Regla de timing (cuándo intervenir) | ✅ | `engine/activation.py` + `measure.py` |
| Validación de inputs | ✅ | `engine/` + `server.py` (`/api/demo`) + `engine.js addContact` |
| README "dónde entra la IA" | ✅ | `README.md` §"Dónde entra la IA" |

## D. Criterios de experiencia interactiva (brief §3)

| Criterio | Estado | Dónde |
|---|---|---|
| Navegar por la app | ✅ | 2 vistas + recorrido guiado |
| Consultar por ID | ✅ | escena "explorar" (válido / inválido / ya facturó) |
| Introducir nuevos datos | ✅ | "Añadir contacto" recalculando al vuelo |
| Ejecutar los procesos del reto | ✅ | el motor corre en el navegador |
| Ver resultados dinámicamente | ✅ | funnel/NSM/conversión cambian al añadir |
| Comprender cómo analiza la IA | ✅ | "por qué este score" + diagnóstico + mensaje A/B |
| Ver qué cambia al modificar inputs | ✅ | slider what-if |
| Validar escenarios de negocio | ✅ | 10/20/30% de recuperación |

## E. Prioridades (P0/P1/P2) — estado final

- **P0 (indispensable):** ✅ app por URL (config lista, deploy pendiente) · ⚠️ video (guion listo, grabar).
- **P1 (alto impacto):** ✅ consulta por ID, alta + recompute, what-if, ver cómo analiza la IA,
  estados carga/error, banner sintéticos, diagrama, doc estratégica, checklist, pruebas.
- **P2 (futuro, documentado, no construido):** Supabase, LLM serverless en URL, auth Google,
  modelo predictivo, envío real.

## F. Sugerencias de la revisión — estado

| # | Sugerencia | Estado |
|---|---|---|
| 1 | Mostrar el efecto, no solo el problema (dashboard) | ✅ dashboard integrado (`dashboard.html`, 7 bloques, enlazado) |
| 2 | Autonomía por ciclos (qué hace solo vs. llama a persona) | ✅ tabla en `ESTRATEGIA.md` §3b |
| 3 | WhatsApp + más canales | ✅ WhatsApp en la cola de envíos (escena IA) + canal como dimensión |
| 4 | Más fuentes de datos | 📄 documentado P2 (`MIGRACION_SUPABASE.md`) |
| 5 | Cola de envío + contestar | ✅ escena "La IA en acción" |
| 6 | Ajustes al análisis (7 items) | ✅ los 7 incorporados a `ESTRATEGIA.md` |
| 7 | IA real y verla correr | ✅ redactar/contestar/clasificar (escena + Gemini); 📄 proponer enfoques/resumir P2 |

## Pendiente para entregar hoy

1. [x] **Desplegar en Netlify**: `https://calm-cheesecake-4291d3.netlify.app` (versión actual verificada).
2. [ ] **Grabar el video ≤5 min** (guion preparado).
3. [x] Reemplazar `TU_URL_DE_NETLIFY` en `README.md` por la URL real.
