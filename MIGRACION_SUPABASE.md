# Migración a Supabase (diseño, no implementado)

> **Estado:** propuesta de diseño — **P2 / futuro**. No toca la demo actual, que sigue siendo estática,
> autocontenida y sin backend. Este documento aclara *cómo* pasaría el flujo a producción, con el modelo
> de datos real del proyecto, para que quede claro que Supabase está contemplado y razonado.

## Por qué no ahora (y por qué es correcto)

- **1.500 contactos sintéticos** no justifican una base de datos: el dataset embebido (`web/data/cuadra.json`,
  608 KB) es la fuente única y carga en <1 s.
- La demo es **estática, sin backend, sin secretos y gratis**. Supabase exige credenciales (URL + service
  role); habría que exponerlas o montar una API intermedia.
- El reto evalúa el **bucle growth** (detectar → intervenir → medir → conectar con la NSM), no la
  infraestructura. Una DB no suma a ese criterio.

## Cuándo sí

Cuando haya **datos reales**, **envíos reales**, **auth de Google** y un **modelo predictivo**. Ese es el
salto a producción (hoy declarado fuera de alcance). El orden de migración está al final.

## Modelo de datos (SQL Postgres / Supabase)

El esquema refleja fielmente los CSVs de `datos/` (valores reales verificados).

```sql
-- Dominios (valores reales de los CSVs)
create type canal      as enum ('organico', 'referido', 'contador', 'pago');
create type segmento   as enum ('autonomo', 'pyme');
create type etapa_crm  as enum ('registrado', 'PQL', 'cliente');
create type etapa_prod as enum (
  'registro', 'configuro_empresa', 'creo_cliente',
  'emitio_primera_factura', 'emitio_5_facturas'
);
create type plan       as enum ('Basico', 'Pro');

-- 1) Contactos (antes crm_contactos.csv)
create table contactos (
  id_contacto    text primary key,                 -- 'C00001'
  nombre         text not null,
  email          text not null unique,
  fecha_registro date not null,
  canal          canal      not null,
  segmento       segmento   not null,
  actividad      text,
  etapa_crm      etapa_crm  not null default 'registrado',
  -- auth de Google (Supabase Auth) liga al usuario real
  auth_uid       uuid references auth.users (id) on delete set null
);

-- 2) Eventos de producto (antes eventos_producto.csv)
create table eventos_producto (
  id_contacto text       references contactos (id_contacto) on delete cascade,
  evento      etapa_prod not null,
  fecha       date       not null,
  primary key (id_contacto, evento)
);

-- 3) Pagos (antes pagos.csv)
create table pagos (
  id_contacto    text           references contactos (id_contacto) on delete cascade,
  fecha_pago     date           not null,
  plan           plan           not null,
  importe_eur_mes numeric(10,2) not null,
  primary key (id_contacto, fecha_pago)
);
```

### Tablas de producción (lo que hoy es simulado)

```sql
-- 4) Intervenciones: el plan priorizado, listo para enviar (hoy el plan solo se imprime)
create table intervenciones (
  id           uuid primary key default gen_random_uuid(),
  id_contacto  text        references contactos (id_contacto) on delete cascade,
  etapa_atasco etapa_prod  not null,
  score        numeric(5,2) not null,               -- 0..100 (heurístico hoy)
  diagnostico  text,
  mensaje      text        not null,
  variante     text        not null,                -- 'A' | 'B' | 'C' (A/B)
  canal_envio  text        not null,                -- email | in-app | gestor/contador
  estado       text        not null default 'pendiente',  -- pendiente|enviado|rebotado|bloqueado
  creada_en    timestamptz not null default now()
);

-- 5) Envíos: para el A/B REAL (hoy los clics y 'avanzó de etapa' son simulados)
create table envios (
  id           uuid primary key default gen_random_uuid(),
  intervencion uuid references intervenciones (id) on delete cascade,
  variante     text not null,
  enviado_en   timestamptz,
  abierto_en   timestamptz,
  clic_en      timestamptz,
  avanzo_etapa boolean not null default false
);
```

Con `envios` se calcula la misma métrica que usa el motor hoy —**tasa de avance = avanzaron ÷ enviados**—
pero con datos medidos en vez de simulados. La tarjeta "Impacto de elegir A vs B" pasaría de *proyección*
a *resultado*.

## Cómo se conecta con el motor actual (misma interfaz, otro origen)

Hoy `build_static.py` lee los CSVs y genera `web/data/cuadra.json`. La migración **no reescribe el
motor**: se sustituye el origen de datos por una consulta/Edge Function que sirve el mismo JSON:

```
CSV (datos/)  ──build_static.py──▶  web/data/cuadra.json        (demo actual)
Supabase      ──Edge Function──▶  mismo JSON / motor Python     (producción)
```

El motor determinista (`engine/` en Python, `web/engine.js` en el navegador) consume la misma salida,
así que el cálculo del funnel, los gaps, el score y el impacto **no cambia**. Cambia de dónde salen los
datos y de dónde se mide el resultado (tabla `envios` real).

## Auth de Google

El login con Google del enunciado se hace real con **Supabase Auth** (proveedor Google). El campo
`contactos.auth_uid` liga cada contacto a su usuario autenticado, sin gestionar contraseñas propias.

## Privacidad (Row Level Security)

```sql
-- El usuario final solo ve su propia fila
create policy "ver lo suyo" on contactos
  for select using (auth_uid = auth.uid());

-- El equipo growth ve todo (rol de Postgres 'growth'); el usuario final, nada
create policy "growth lee todo" on contactos
  for select to growth using (true);
```

Mismo patrón para `eventos_producto`, `pagos`, `intervenciones` y `envios` (solo equipo `growth`).
Antes de escribir a clientes reales sigue faltando **consentimiento (RGPD)**, declarado como pendiente.

## Orden de migración (cuando toque)

1. Crear tablas + importar los CSVs (`contactos`, `eventos_producto`, `pagos`).
2. Sustituir el JSON embebido por una consulta/Edge Function (misma interfaz, cero cambios en el motor).
3. Supabase Auth (Google) + RLS.
4. Enviar intervenciones reales desde un ESP/CRM con consentimiento (RGPD), midiendo en `envios`.
5. Modelo predictivo de propensión a facturar (p. ej. XGBoost) sustituyendo el `score` heurístico,
   con el determinista como *fallback*.

## LLM en producción (Netlify Function + Gemini, clave en variable de entorno)

La demo desplegada es estática, así que la clave del modelo **no debe ir en el navegador**. Para que la
IA redacte/conteste/clasifique **de verdad en la URL** (no solo en `run.py` local), el patrón es el mismo
que el de datos: una función serverless que guarda la clave y expone una API mínima.

```
navegador ──POST /api/ai──▶ Netlify Function ──▶ Gemini API (clave en NETLIFY env)
                (JSON)          (netlify/functions/ai.mjs)
```

- La función recibe `{ tarea, entrada }` (`redactar` | `contestar` | `clasificar`), llama a Gemini con
  `process.env.GEMINI_API_KEY` y devuelve el texto.
- El frontend ya tiene el **fallback determinista** (la escena "La IA en acción" funciona sin clave);
  si la función no responde (sin clave o sin desplegar), se usa el texto de reglas y nada se rompe.
- La clave se guarda como variable de entorno en Netlify (Site settings → Environment variables), nunca
  en el repo ni en `netlify.toml`.

```js
// netlify/functions/ai.mjs  (esquema)
export default async (req) => {
  const { tarea, entrada } = JSON.parse(req.body);
  const key = process.env.GEMINI_API_KEY;          // nunca en el código
  const r = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent`,
    { method: "POST", headers: { "x-goog-api-key": key, "Content-Type": "application/json" },
      body: JSON.stringify({ contents: [{ parts: [{ text: entrada }] }] }) }
  );
  const data = await r.json();
  return { statusCode: 200, body: data.candidates[0].content.parts[0].text };
};
```

> Estado: **propuesto (P2)**. La capa de LLM agnóstica (`engine/llm.py`) ya soporta Gemini y el
> fallback de reglas; falta solo desplegar la función y poner la clave. El mismo contrato (tarea +
> entrada → texto) es el que usa el motor Python, así que es intercambiable.

## Más fuentes de datos y tareas de la IA (propuesto, P2)

### Fuentes de datos adicionales (sugerencia de revisión)

Hoy el agente usa CRM + eventos + pagos, así que sabe **en qué paso** se atascó cada persona pero no
**por qué**. Para personalizar (no solo por segmento) y avisar a producto, se sumarán:

| Fuente | Qué le dice al agente | Ejemplo de uso |
|---|---|---|
| **Respuestas del usuario** (correo/WhatsApp) | La duda concreta, en palabras de la persona | «Me lié con el IVA» → enfoque Ayuda IVA *(ya implementado en la escena IA)* |
| **Búsquedas en el Centro de Ayuda** | Qué intentó resolver solo | Buscó «recargo de equivalencia» → mensaje sobre eso |
| **Comportamiento dentro del producto** | Dónde abandonó exactamente | Abrió el formulario de cliente y salió en el campo NIF |
| **Tickets de soporte** | Bloqueos recurrentes | Muchos tickets sobre un campo → avisar a producto |
| **Notas de cambios** | Qué cambió y cuándo | Login con Google → vigilar «configurar empresa» esa semana |

### Tareas de la IA pendientes de llevar a la demo

La capa LLM ya hace **redactar**, **contestar** y **clasificar** (ver `engine/llm.py` y la escena
"La IA en acción"). Quedan dos tareas de la sugerencia de revisión, propuestas (P2):

- **Proponer enfoques nuevos:** mirar qué ganó en cada segmento y qué dudas aparecen, y proponer el
  siguiente enfoque a probar.
- **Resumir para la persona:** resumen semanal en lenguaje claro (qué hizo, qué aprendió, qué
  propone y qué necesita aprobación).

**La regla que se mantiene** (ya reflejada en `ESTRATEGIA.md`): la IA redacta, contesta, clasifica
y propone; **las reglas y la persona deciden** a quién escribir, los límites y el veredicto.
