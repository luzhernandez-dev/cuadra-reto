# Cuadra · De registrarse a facturar

Reto de **Growth IA**. Un flujo con IA, **end-to-end en Python**, que hace que más
personas lleguen a emitir su primera factura en **Cuadra** (software de facturación ficticio),
y una forma de saber si funcionó.

El entregable es un **flujo ejecutable en consola** (`run.py`) que recorre el bucle completo:

```
detectar atasco → diagnosticar por qué → intervenir → simular impacto → medir (A/B + bootstrap)
```

Sin dependencias externas: solo **Python 3** (stdlib). La capa de IA es **agnóstica** (OpenAI o
Anthropic si hay API key; si no, reglas deterministas que ya funcionan).

---

## 🚀 Probar la app desplegada (URL)

> **URL de la demo:** `https://calm-cheesecake-4291d3.netlify.app`

La app desplegada es **100% estática y autocontenida**: el motor determinista corre **en tu
navegador** (`web/engine.js`) sobre el dataset embebido (`web/data/cuadra.json`). No hay backend,
no hay secretos, no hay cold start.

Dentro de la demo, pulsa **📈 Equipo Growth** y ve a la escena **Explorador interactivo** para:

- **🔎 Consultar por ID** (prueba `C00074`, `C00123` o uno inventado).
- **➕ Añadir un contacto** y ver cómo el funnel y la conversión se recalculan al instante.
- **🧪 Simular escenarios** (what-if) con el slider de recuperación.

### Cómo desplegar (te guío, requiere tu cuenta Netlify)

1. Entra en [app.netlify.com](https://app.netlify.com) y regístrate (Gmail sirve).
2. **Opción A (drag & drop, 30 s):** arrastra la carpeta `web/` entera a la zona de *"Drag and drop
   your site folder here"*. Listo, te da una URL.
3. **Opción B (Git):** "Add new site → Import from Git" → conecta tu repo de GitHub → en *Build
   command* deja vacío y en *Publish directory* escribe `web` (también está en `netlify.toml`).

No necesitas configurar ninguna variable de entorno ni clave.

---

## Cómo correrlo

**Requisitos:** solo **Python 3.6+** (probado en 3.9). No hay que instalar nada: usa solo la
stdlib de Python (ver `requirements.txt`). No necesita `pip install`, ni claves de API.

```bash
cd reto-cuadra             # la carpeta de este proyecto
python3 run.py             # flujo completo + genera reporte_flujo.html
```

Con eso ya está: imprime el reporte en la terminal **y** genera un **reporte HTML visual**
(`reporte_flujo.html`) con el funnel en barras, las intervenciones y la medición. Para abrirlo:

```bash
open reporte_flujo.html    # macOS: se abre en tu navegador por defecto
```

Opciones:

```bash
python3 run.py --top 8     # mostrar solo 8 intervenciones
python3 run.py --json      # además guarda reporte_flujo.json
```

> El script se puede correr desde cualquier carpeta (usa rutas relativas a su propia ubicación).
>
> Opcional (IA real): `export GEMINI_API_KEY=...` (recomendado, capa gratuita de Google AI Studio en
> https://aistudio.google.com/apikey) y el LLM **redactará, clasificará y contestará** de verdad —ver
> la sección `[6] LA IA CONTESTA Y CLASIFICA` de `run.py`—. También vale `OPENAI_API_KEY` o
> `ANTHROPIC_API_KEY`. Sin clave, usa plantillas deterministas (el flujo corre igual).
> Véase `.env.example` (nunca subas claves reales al repo).

### Tests

Hay una batería de tests (`unittest`, solo stdlib) que cubre el embudo, la medición, los
correos, la **verificación de salida de la IA** y la priorización:

```bash
python3 -m unittest discover -s tests -v
```

### Demo web (experiencia end-to-end)

Además del flujo de consola, hay una **demo web interactiva** que simula la experiencia real del
usuario y muestra el **motor de activación por etapa**:

```bash
python3 server.py           # arranca la demo en http://localhost:8000
```

Abre `http://localhost:8000` y recorre el recorrido guiado (botón **▶ Recorrido guiado**):

```
Google (buscar "software facturación autónomos")
  → landing de Cuadra (con asistente «Lucía» + Centro de Ayuda)
  → registro → app (checklist de 3 pasos)
  → bandeja: te llega el correo de activación (con artículo del Centro de Ayuda)
  → el CTA del correo te lleva justo al paso que falta (abre el formulario exacto)
  → war room en Google Chat: cómo el equipo detecta, produce y aprueba ese correo
  → panel de datos: funnel, A/B y el impacto de elegir A vs B (+181 avances ≈ +129 facturadores → 45,1%)
  → la IA en acción: se ve correr (detectar → redactar → revisar → enviar → contestar → clasificar)
   → explorador interactivo: consultar por ID, añadir datos, what-if
  → el flujo de IA + medición
```

La demo tiene **dos vistas** (interruptor de arriba):

- **👤 Usuario** — lo que ve la persona que se registra: `Google → landing → registro → app (checklist) → bandeja`.
  No ve datos internos (ni porcentajes de fuga, ni el "motor", ni el A/B). En la landing la recibe el
  **asistente Lucía** (chat con respuestas rápidas que la lleva a crear su cuenta) y un **Centro de
  Ayuda muy visible** (nav "Ayuda" + hero de búsqueda + categorías).
- **📈 Equipo Growth** — cómo lo trabaja el equipo: `war room en Google Chat → panel de datos → flujo`.
  El panel de datos incluye el gráfico **NSM mes a mes** (conversión registro → 1ª factura por mes),
  el **A/B continuo** (con asunto + botón + mini-funnel por variante) y la tarjeta
  **"Impacto de elegir A vs B"** (proyecta la ganadora a la cohorte atascada: +181 avances de etapa
  ≈ +129 facturadores, conversión 36,5% → 45,1%), además del bloque **"qué ajustar"**. Desde el war
  room hay un enlace al **dashboard del experimento** (`dashboard.html`): responde "¿funcionó?" con
  veredicto automático, IC 95%, evolución por semana y escenarios (funciona / sin efecto / empeora).
  Y la escena **"La IA en acción"** (`ia`) muestra el agente operando de punta a punta con una persona
  concreta: la **cola de envíos del día** (quién recibe, por qué y quién no), el **borrador redactado
  dentro de un enfoque** adaptado a su actividad, la **revisión automática** (verify_output), el envío y
  la **respuesta a una duda real, clasificada** («duda de IVA») que alimenta la matriz enfoque × segmento.

La interfaz usa una paleta de SaaS de facturación (teal `#30ABA9`, tinta `#0F172A`, eyebrow gris `#64748B`) con el nombre **Cuadra**.

La demo reutiliza **el mismo engine** (`engine/orchestrator.py`, `measure.py`, `activation.py`)
que `run.py`, así que los números del war room son los reales del funnel (1.500 → 548 facturan).

La demo **no es una presentación**: el flujo funciona. Registrarte te lleva a la app; el correo tiene
un CTA real que **te lleva al paso exacto que falta** (abre el formulario correspondiente, con la caja
del Centro de Ayuda del artículo que desbloquea ese paso), y Lucía responde y navega de verdad. Y los
resultados **no están predefinidos**: al añadir un contacto o mover el slider de recuperación, todo se
recalcula en tu navegador (motor portado a `web/engine.js`).

### Estructura

```
reto-cuadra/
├── run.py                  # punto de entrada: ejecuta el flujo completo e imprime el reporte
├── server.py               # demo web (http://localhost:8000) + API /api + /health
├── build_static.py         # CSV → web/data/cuadra.json (dataset embebido, fuente única)
├── netlify.toml            # despliegue estático (publish = "web")
├── requirements.txt        # sin dependencias (solo stdlib)
├── .env.example            # claves opcionales (solo run.py local; nunca en la URL)
├── ARQUITECTURA.md         # arquitectura + diagrama (Mermaid/ASCII) + decisiones
├── ESTRATEGIA.md           # narrativa de negocio: problema → solución → impacto → escala
├── CHECKLIST.md            # cumplimiento de requerimientos originales + rúbrica
├── PRUEBAS.md              # evidencia de pruebas (unitarias, e2e, paridad Python↔JS)
├── MIGRACION_SUPABASE.md   # diseño de paso a producción (Postgres/Supabase + auth + RLS)
├── web/                    # front estático desplegable (index + app + engine + data/)
│   ├── index.html
│   ├── style.css
│   ├── app.js              # escenas + explorador interactivo (consulta / alta / what-if)
│   ├── engine.js           # motor determinista porteado a JS (computa en el navegador)
│   └── data/cuadra.json    # dataset embebido (generado por build_static.py)
├── engine/
│   ├── knowledge.py        # carga ayudas/ y notas/ como base de conocimiento
│   ├── llm.py              # capa de LLM agnóstica (OpenAI/Anthropic/Gemini) + fallback de reglas
│   ├── orchestrator.py     # ingesta → detección → priorización → diagnóstico → intervención
│   ├── measure.py          # bootstrap del funnel + escenarios de impacto + tamaño de muestra
│   ├── activation.py       # motor de activación por etapa: correos, A/B y guardarraíles
│   └── report.py           # genera el reporte HTML autocontenido (reporte_flujo.html)
├── analysis/
│   └── funnel.py           # análisis exploratorio del funnel (referencia)
├── tests/
│   └── test_engine.py      # tests unittest (embudo, medición, correos, verificación de IA)
├── datos/                  # CSV de entrada (CRM, eventos, pagos) — ficticios
├── ayudas/  notas/         # base de conocimiento
└── ENUNCIADO.md
```

---

## Qué encontré (el diagnóstico)

**Funnel real (julio–octubre 2026, 1.500 registrados):**

| etapa | personas | conversión desde la anterior |
|---|---|---|
| registro | 1.500 | — |
| configuro_empresa | 1.200 | 80% (fuga 20%) |
| creo_cliente | 773 | **64% (fuga 35.6%)** 🔴 |
| emitio_primera_factura | 548 | **71% (fuga 29.1%)** 🔴 |
| emitio_5_facturas | 263 | 48% |

**Solo el 36.5% factura.** De los 952 que no facturan:

- **427 (44.9%)** atascados entre "configurar empresa" y "crear cliente" — la mayor fuga.
- **225 (23.6%)** entre "crear cliente" y "emitir".
- **300 (31.5%)** entre "registro" y "configurar empresa".

**La razón de fondo:** emitir en Cuadra exige **3 sub-pasos encadenados** —empresa (NIF +
dirección fiscal), cliente y productos/servicios con IVA— y el producto **no guía proactivamente**.
El artículo de ayuda 01 lo confirma: *"sin esos datos, Cuadra no te deja emitir"*.

**Dónde priorizar:**

- Canal **orgánico**: 824 registrados (55%) pero solo **22.8%** factura.
- Segmento **autónomo**: 864 registrados pero **25.9%** factura (pyme: 50.9%).
- Y cierra el círculo: el **96% de los que pagan facturaron** → facturar = pagar (MRR ≈ 3.930 €/mes).

---

## Qué hace el flujo (paso a paso)

1. **Ingesta** — `datos/crm_contactos.csv` + `datos/eventos_producto.csv` + `datos/pagos.csv`.
2. **Detección** — reconstruye la etapa máxima de cada usuario y detecta en qué paso se atascó.
3. **Diagnóstico causal** — *por qué* está atascado (LLM o reglas), por usuario.
4. **Priorización** — score por riesgo: canal/segmento de baja conversión + etapa + días atascado.
5. **Intervención** — mensaje A/B + artículo de ayuda + nota de cambios + canal de envío.
6. **Impacto** — escenarios de recuperación (10/20/30%) con la conversión resultante y MRR.
7. **Medición** — IC 95% por bootstrap del funnel + tamaño de muestra del A/B.

**Capa LLM agnóstica** (`engine/llm.py`): redacta, **clasifica la respuesta del usuario** y
**contesta** si hay clave (Gemini recomendado, capa gratuita); si no, cae a plantillas deterministas.
El flujo corre siempre.

### Dónde entra la IA (y dónde no)

Para que la decisión de negocio nunca dependa de un modelo:

| Es IA (LLM, opcional) | **No** es IA (determinista, siempre corre) |
|---|---|
| Redactar el **mensaje de activación** (con o sin clave) | Detectar en qué etapa se atascó cada usuario |
| Redactar el **diagnóstico causal** ("por qué") | Priorizar (score de riesgo por canal/segmento/etapa) |
| — | Reconstruir el funnel y los gaps (1.500 → 548) |
| — | Medir: bootstrap del IC 95%, tamaño de muestra, A/B, regla de decisión |
| — | Verificar la salida de la IA contra el guard de marca |

La IA solo **redacta y diagnostica**; **nunca decide** qué usuario avanza, ni calcula la métrica
norte, ni elige al ganador del A/B. Y su salida **se verifica antes de usarse**: `verify_output()`
(en `engine/activation.py`) descarta cualquier texto con emojis, urgencia falsa, multas, marcas
ajenas o sin tuteo, y el orquestador cae al fallback determinista si no pasa la revisión.

---

## Motor de activación por etapa (correos)

Inspirado en una metodología de **activación por etapas**: a cada usuario se le
escribe **según la etapa del embudo donde se atascó, no según los días** desde que se registró.

| etapa donde se atasca | correo | objetivo | usuarios |
|---|---|---|---|
| registro (no configuró empresa) | `entrar` 👋 | completar NIF + dirección fiscal | 300 |
| configuro_empresa (no creó cliente) | `primera` 🚀 | crear su primer cliente | **427** 🔴 |
| creo_cliente (no emitió) | `terminar` 🏁 | emitir su primera factura | 225 |
| facturó y se durmió | `volver` 🔁 | volver a facturar | — |

> **Nota (427 vs 15/día):** los 427 atascados en «crear cliente» son el *backlog histórico acumulado* (la mayoría lleva >30 días sin avanzar y ya es irrecuperable), no un lote de un solo día. El límite de **15 correos/día es un guardarraíl de seguridad**, no el techo de la campaña: cubre de sobra el flujo de **registros nuevos (~13/día, ~92/semana)**, que es donde actúa el calendario D+1/D+3/D+7. Por eso el impacto se calcula sobre cohortes nuevas en sus primeros 7 días.

Reglas del motor:

- Asunto y botón en **A/B** (3 variantes compiten). La ganadora se decide por la **métrica de
  negocio «avanzó de etapa»** (proxy rápido de la NSM); los **clics son solo leading indicator**,
  no el resultado.
- **Métrica norte = negocio**: conversión registro → primera factura (no clics ni aperturas).
- **Cuándo intervenir (timing)**: primer toque a las **24 h**, refuerzo a las **72 h**, último a los **7 días**
  (el 90% de los que facturan lo hace en ≤7 días; mediana 4). Pasados **14 días** sin avance se deja
  de enviar email y se pasa a in-app/gestor.
- **Guardarraíles**: máx 15 correos/día, no escribir en 5 días, rebote = bloqueado, auto-stop si rebotes >2%.
- **Métricas de protección** (se vigilan y tienen acción automática): rebotes >2%, quejas de spam >0,1%,
  bajas/opt-out, frecuencia ≤1/5 días, volumen ≤15/día, direcciones bloqueadas.
- **Tono de marca**: tuteo, cercano, sin jerga ERP, sin urgencia falsa, CTA del siguiente paso.

---

## Cómo sabría que funcionó (medición)

- **Métrica norte:** conversión registro → primera factura (14 días). Hoy **36.5%** (IC 95% bootstrap ≈ [34%, 39%]).
- **Diseño:** A/B por contacto (control sin intervención vs. flujo IA).
- **Regla de decisión (escrita de antemano):** descarto la intervención si el IC 95% de la
  diferencia (tratamiento vs control) **incluye 0** (no descarto el azar); la adopto si **excluye 0**
  y el lift **≥ +10% relativo** sobre el 36,5% actual.
- **Muestra:** +18% relativo (36.5% → 43.1%) → **≈866 por grupo**; +25% → ≈452 por grupo.
- **Leading indicators:** % que completa el paso desbloqueado en 48h y time-to-invoice.
- **Impacto (hipótesis, no dato medido):** recuperando solo el 10% de los 952 atascados → **+66 facturadores**
  (conversión 36.5% → 41.0%); el 20% → 45.4%.

### Qué es real y qué es simulado (transparencia)

Para no presentar cifras inventadas como reales, toda la demo distingue y **etiqueta** cada bloque:

| Tipo | Bloques |
|---|---|
| **REAL** (sale de `datos/*.csv`) | funnel (1.500 → 548), gaps (300/427/225), NSM mes a mes (39,5% → 33,8%), conversión 36,5% + IC bootstrap, tamaño de muestra (fórmula) |
| **SIMULADO / HIPÓTESIS** | A/B de clics y «avanzó de etapa» (los CSV no tienen envíos ni clics), escenarios de impacto (recuperar 10/20/30% es supuesto) |

En la web, cada tarjeta lleva la etiqueta `real` o `simulado / hipótesis`.

---

## Qué cubre y qué NO cubre

**Cubre:** diagnóstico del funnel, detección del atasco exacto, diagnóstico causal por usuario,
priorización, generación de intervención (con o sin LLM), **verificación de la salida de la IA**,
**validación de inputs**, **tests (unittest)**, guardarraíles + métricas de protección, regla de
timing (cuándo intervenir), simulación de impacto y plan de medición con tamaño de muestra y bootstrap.

**No cubre (lo diría en la entrevista):**

- **Envío real** de mensajes (email/in-app/gestor): se generan y priorizan, no se despachan.
- **Integración con CRM/ESP/producto real**: funciona sobre los CSV exportados.
- **Modelo predictivo entrenado** (propensión a facturar): el scoring es heurístico, no ML.
- **Medición en producción**: el A/B está diseñado y simulado, no ejecutado con tráfico vivo.
- **LLM en la app desplegada**: en la URL corre el motor determinista (mismo comportamiento sin
  clave) + la escena "La IA en acción" (redactar → revisar → contestar → clasificar, en narrativa);
  el LLM **real** se demuestra en `run.py` local con `GEMINI_API_KEY` (o OpenAI/Anthropic) y se puede
  llevar a la URL con una Netlify Function + la clave como variable de entorno (documentado en
  `MIGRACION_SUPABASE.md`). Correr el LLM en el navegador expondría la clave.
- **Privacidad y consentimiento**: el flujo no gestiona opt-in/opt-out ni bases legales de contacto
  (RGPD). Para clientes reales habría que integrar el consentimiento antes de escribir a nadie.
- La tasa de recuperación de los escenarios es una **hipótesis declarada**, no un dato medido.

---

## Documentación complementaria

- **`ARQUITECTURA.md`** — arquitectura, diagrama (Mermaid + ASCII), decisiones y escalabilidad.
- **`ESTRATEGIA.md`** — narrativa de negocio (problema → decisión → impacto → riesgos → escala).
- **`PRUEBAS.md`** — evidencia de pruebas (unitarias, end-to-end, paridad Python↔JS).
- **`CHECKLIST.md`** — cumplimiento de los requerimientos originales y del brief.
- **`MIGRACION_SUPABASE.md`** — diseño de paso a producción: esquema Postgres/Supabase (fiel a los CSVs), auth Google, RLS y orden de migración.

---

*Reto de vacante Growth IA. Datos ficticios (julio–octubre 2026).*
