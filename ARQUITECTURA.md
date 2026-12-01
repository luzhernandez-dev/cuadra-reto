# Arquitectura de la solución

## Resumen en una frase

Un **motor determinista** (Python, fuente de verdad reproducible) detecta, diagnostica,
prioriza e interviene sobre los usuarios atascados del funnel; una **app estática desplegada**
porta ese mismo motor a JavaScript para que el evaluador lo ejecute **en su navegador, en vivo,
sin backend y sin secretos**, y una **capa LLM opcional** redacta los mensajes en local.

## Diagrama

```mermaid
flowchart LR
    subgraph Datos["Fuente de datos (ficticios, etiquetados)"]
        CRM["datos/crm_contactos.csv<br/>1.500 contactos"]
        EV["datos/eventos_producto.csv<br/>4.284 eventos"]
        PG["datos/pagos.csv<br/>205 pagos"]
        KB["ayudas/ + notas/<br/>base de conocimiento"]
    end

    subgraph Motor["Motor determinista (fuente de verdad)"]
        O["engine/orchestrator.py<br/>detección · score · plan"]
        M["engine/measure.py<br/>bootstrap · impacto · muestra"]
        A["engine/activation.py<br/>correos A/B · guardarraíles"]
        L["engine/llm.py<br/>redacta (opcional) + fallback"]
    end

    CRM --> O
    EV --> O
    PG --> O
    KB --> O
    O --> M
    O --> A
    L --> A

    subgraph Consola["Reproducible en local"]
        RUN["run.py<br/>flujo end-to-end + reporte HTML"]
    end
    O --> RUN
    M --> RUN

    subgraph Web["App desplegable (Netlify, estática)"]
        B["build_static.py<br/>CSV → web/data/cuadra.json"]
        E["web/engine.js<br/>porta O+M al navegador"]
        UI["web/index.html + app.js<br/>demo interactiva + explorador"]
    end
    CRM --> B
    EV --> B
    PG --> B
    KB --> B
    B --> E
    E --> UI
```

### Mismo diagrama en texto (ASCII)

```
datos/*.csv + ayudas/ + notas/
        │
        ▼
 ┌───────────────────────────────┐        ┌──────────────────────────────┐
 │  Motor determinista (Python)   │        │  build_static.py             │
 │  orchestrator · measure ·      │───────▶│  CSV → web/data/cuadra.json  │
 │  activation · llm(opcional)    │        │  (dataset embebido, 608 KB)  │
 └───────────────┬───────────────┘        └───────────────┬──────────────┘
        │                                                │
        ▼                                                ▼
  run.py (consola + reporte)                 web/engine.js  (porta el motor)
  server.py (demo local)                     web/index.html + app.js
                                             ▲  Netlify (estático, sin backend)
                                             └─ computa EN EL NAVEGADOR
```

## Decisiones clave (y por qué)

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| **Portar el motor a JS** y desplegar estático | Subir `server.py` a Render/Railway | El tier gratis duerme y tarda ~50 s en despertar; el estático es instantáneo, gratis y sin secretos |
| **Embeber el dataset** (1.500 filas → 608 KB) en `cuadra.json` | Supabase / API con DB | 1.500 filas sintéticas no justifican una DB; el JSON es la fuente única y carga en <1 s |
| **LLM solo en local** (`run.py`) | LLM serverless en la URL | Correr el LLM en el navegador exige exponer la API key. En la URL se ve el motor determinista (comportamiento real sin key) + la narrativa del war room |
| **Catálogo/guardarraíles desde `cuadra.json`** | Portarlos a JS a mano | Una única fuente de verdad: `build_static.py` los extrae de `engine/`, no se duplican |

## Lo que corre en el navegador (determinista)

`web/engine.js` porta fielmente, sin depender del servidor:

- Reconstrucción del funnel y los gaps (1.500 → 548, atascados 300/427/225).
- Score de riesgo por contacto (canal + segmento + etapa + días de inactividad).
- Plan priorizado de intervención (top N por score).
- Escenarios de impacto (recuperar 10/20/30% de los atascados).
- Bootstrap del IC 95% (PRNG determinista, seed 42) y tamaño de muestra (fórmula z).
- Añadir un contacto en memoria y **recalcular todo al vuelo**.

> Paridad Python↔JS verificada (ver `PRUEBAS.md`). Única diferencia conocida: el IC
> bootstrap puede variar ±0,1 pp porque Python usa Mersenne Twister y JS mulberry32;
> ambos son aproximaciones Monte Carlo del mismo estimador, no un error.

## Dónde entra la IA (y dónde no)

| Es IA (LLM, opcional) | Es determinista (siempre corre) |
|---|---|
| Redactar mensaje y diagnóstico | Detectar etapa de atasco, reconstruir funnel/gaps |
| — | Score de priorización, plan, impacto, bootstrap, muestra |
| — | A/B y guardarraíles, regla de decisión, timing |
| — | `verify_output()`: validar la salida del LLM antes de usarla |

La IA **redacta y diagnostica; nunca decide** qué usuario avanza ni calcula la métrica.

## Escalabilidad (cómo pasaría esto a producción)

> El diseño completo (esquema SQL, auth Google, RLS y orden de migración) está en
> [`MIGRACION_SUPABASE.md`](MIGRACION_SUPABASE.md).

1. **DB**: `web/data/cuadra.json` → Postgres (Supabase) con un job que exporte el dataset;
   el motor JS se sustituye por el mismo motor Python servido por API.
2. **LLM en servidor**: función serverless (Vercel/Netlify Edge) que llame al LLM con la key
   en variable de entorno (nunca en el cliente).
3. **Modelo predictivo**: sustituir el score heurístico por un modelo de propensión a facturar
   entrenado con históricos (XGBoost), guardando el determinista como *fallback*.
4. **Envío real**: conectar el plan priorizado a un ESP/CRM con consentimiento (RGPD).
