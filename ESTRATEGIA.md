# Documento estratégico · De registrarse a facturar

> Narrativa para la posición de **AI Strategist**: problema → decisión → solución → impacto → escala.

---

## 1. El problema de negocio

**Cuadra** es un SaaS de facturación para autónomos y pymes. Cada mes entran ~1.500 registros,
pero **solo el 36,5% emite su primera factura**. Y el dato que lo convierte en problema de ingresos:
**el 96% de los que pagan facturaron antes**. Quien no factura, no paga → facturar es el embudo
hacia el ingreso recurrente (MRR ≈ 3.930 €/mes en los datos actuales).

No es un problema de *adquisición*: es un problema de **activación** (time-to-value) y de
**retención temprana**.

## 2. El diagnóstico (qué encontré)

- **La fuga está entre pasos, no en el registro.** De 1.500 registrados, 1.200 configuran empresa,
  773 crean cliente y 548 facturan. La mayor fuga: **427 personas (44,9%)** entre "configurar
  empresa" y "crear cliente".
- **Causa raíz:** emitir exige 3 sub-pasos encadenados (empresa → cliente → producto/IVA) y el
  producto **no guía proactivamente**. El Centro de Ayuda lo confirma: sin esos datos, "no te deja emitir".
- **Dónde duele más:** canal orgánico (55% de registros, solo 22,8% factura) y segmento autónomo
  (864 registros, 25,9% factura).
- **El tiempo importa:** el 90% de los que facturan lo hacen en **≤7 días** desde el registro.
  Intervenir tarde es casi no intervenir.

## 3. La decisión estratégica

**Intervenir según la etapa del embudo donde cada usuario se atascó, no según los días.** A cada
etapa le corresponde un correo específico (`entrar`, `primera`, `terminar`, `volver`), con asunto
y CTA en A/B, midiendo el éxito por la **métrica de negocio "avanzó de etapa"** (proxy de la NSM),
no por clics.

**Por qué IA, y por qué no más:** la IA redacta y diagnostica con contexto (nombre, segmento,
canal, etapa, artículo de ayuda); **las decisiones que afectan al negocio son deterministas**
(quién está atascado, a quién priorizar, qué métrica usar, quién gana el A/B). Así el flujo es
**auditable, reproducible y no depende de un modelo para decidir**.

## 4. Traducción a requerimientos técnicos

| Necesidad de negocio | Requerimiento técnico |
|---|---|
| Saber quién está atascado y dónde | Reconstruir etapa máxima por usuario desde eventos |
| Intervenir con el mensaje correcto | Catálogo de correos por etapa + reglas de guardarraíles |
| No molestar de más | Timing D+1 / D+3 / D+7, stop a los 14 días, ≤15/día, rebote=bloqueado |
| Saber si funciona | A/B control vs. tratamiento, métrica norte, tamaño de muestra, IC bootstrap |
| Confiar en la IA | `verify_output()` + fallback determinista si no pasa la revisión |

## 5. Impacto esperado (hipótesis declarada, no dato medido)

- Recuperar el **10%** de los 952 atascados → **+66 facturadores**, conversión 36,5% → **41,0%**.
- **20%** → 45,4% · **30%** → 49,8%.
- En ingresos: cada facturador es MRR; 66 facturadores extra ≈ +12% de la base facturadora (66 / 548).
- **Regla de decisión escrita de antemano:** descarto si el IC 95% de la diferencia incluye 0;
  adopto si excluye 0 y hay **≥ +10% relativo** de lift.

## 6. Riesgos y costos

| Riesgo | Mitigación |
|---|---|
| Molestar a los usuarios (spam) | Guardarraíles de volumen/frecuencia + auto-stop |
| Fiarse de un modelo | La decisión es determinista; la IA solo redacta y se verifica |
| Métrica vanidosa (clics) | Métrica norte = facturación, no clics |
| Datos ficticios confundidos con reales | Todo etiquetado `real` / `simulado`; banner en la UI |
| Costo de infraestructura | Estático en Netlify = 0 €; LLM solo en local |
| Privacidad (RGPD) | Declarado como pendiente antes de escribir a clientes reales |

## 7. Escalabilidad

1. **Datos**: JSON embebido → Postgres (Supabase) + job de exportación.
2. **IA en servidor**: función serverless con key en variable de entorno (nunca en cliente).
3. **Modelo**: score heurístico → modelo de propensión a facturar (con el determinista como fallback).
4. **Ejecución**: plan priorizado → ESP/CRM real con consentimiento.
5. **Horizontal**: el mismo motor por etapa se replica a otros flujos (recurrencia, churn, upsell).

## 8. Cómo lo defiendo en 30 segundos

> "El negocio pierde ingresos donde no se ve: entre el registro y la primera factura. Identifiqué
> que la mayor fuga es una fricción de producto no guiada, y construí un flujo que la ataca en el
> punto exacto con el mensaje correcto. La IA redacta y personaliza; las decisiones son reglas
> auditables. Y está medido: sé exactamente qué experimento correr y con qué tamaño de muestra
> para decidir si funciona."

---

### Qué es implementado vs. propuesto · medido vs. estimado

- **Implementado hoy:** motor determinista (Python + JS), demo web desplegable, explorador
  interactivo (consulta por ID, alta, what-if), A/B simulado, guardarraíles, medición, tests.
- **Propuesto (futuro):** envío real, integración CRM/ESP, modelo predictivo entrenado,
  LLM serverless en la URL, DB en la nube, autenticación.
- **Medido (de los CSV):** funnel, gaps, NSM mes a mes, conversión 36,5% + IC bootstrap.
- **Estimado (hipótesis):** escenarios de impacto (recuperar 10/20/30%) y A/B por clics.
