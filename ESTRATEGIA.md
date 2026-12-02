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
  (864 registros, 25,9% factura). Por separado convierten 22,8% y 25,9%; **juntos (orgánico ×
  autónomo) son 590 personas al 14,7%**, frente a 42–65% en el resto de combinaciones → segmento
  prioritario.
- **El tiempo importa:** el 90% de los que facturan lo hacen en **≤7 días** desde el registro.
  Intervenir tarde es casi no intervenir.
- **Señal a vigilar (login con Google):** la última semana muestra una caída en registro →
  configurar empresa (74% frente a ~80% habitual), la misma semana de la nota de cambios del login
  con Google. Puede ser ruido, pero es el tipo de señal que el agente debe detectar y reportar.

## 3. La decisión estratégica

**Intervenir según la etapa del embudo donde cada usuario se atascó, no según los días.** A cada
etapa le corresponde un correo específico (`entrar`, `primera`, `terminar`, `volver`), con asunto
y CTA en A/B, midiendo el éxito por la **métrica de negocio "avanzó de etapa"** (proxy de la NSM),
no por clics.

**Por qué IA, y por qué no más:** la IA redacta y diagnostica con contexto (nombre, segmento,
canal, etapa, artículo de ayuda); **las decisiones que afectan al negocio son deterministas**
(quién está atascado, a quién priorizar, qué métrica usar, quién gana el A/B). Así el flujo es
**auditable, reproducible y no depende de un modelo para decidir**.

## 3b. Autonomía del agente por ciclo (qué hace solo y cuándo llama a la persona)

| Ciclo | El agente hace solo | Llama a la persona cuando… |
|---|---|---|
| **Operación diaria** (detecta, redacta, revisa, envía) | Todo el ciclo, respetando el calendario (días 1/3/7, corte a los 14) y los límites (15/día, 1 cada 5 días) | Un texto no pasa la revisión de marca dos veces seguidas |
| **A/B por "avanzó de etapa"** | Lee los resultados, declara ganador **por segmento** cuando hay evidencia y lo aplica (dejando un 5–10% para explorar) | Quiere probar un enfoque nuevo |
| **Límites de protección** | Se detiene solo si se rompe un límite | Siempre: solo la persona reanuda |
| **Regla de decisión** | Calcula el resultado y emite el veredicto según la regla | Siempre: adoptar o apagar lo decide la persona |

Dos ideas que lo hacen funcionar:
- **Probar enfoques, no textos:** el agente redacta cada mensaje dentro de un enfoque asignado
  (beneficio, paso a paso, ayuda con IVA) y el A/B compara enfoques; se mantiene la plantilla
  genérica como referencia para saber si personalizar aporta.
- **El dashboard como fuente del agente:** cada ciclo lee su bloque (diario → atascados;
  aprendizaje → matriz enfoque × segmento; protección → límites; decisión → experimento).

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
- ⚠️ Ajuste: 715 de los 952 atascados llevan **más de 30 días** y nadie factura después
  del día 8, así que "recuperar un 10% de los 952" **sobrestima** el impacto. El impacto realista se
  calcula sobre las **cohortes nuevas (~375 al mes) en sus primeros 7 días**, que es donde actúa el
  calendario D+1/D+3/D+7.
- El límite de **15 envíos/día es un guardarraíl**, no una restricción de alcance: ~375 registros/mes ≈ **13/día**, que caben de sobra en 15/día. Los 427 atascados en «crear cliente» son backlog histórico, no un lote de un día.
- **20%** → 45,4% · **30%** → 49,8%.
- En ingresos: cada facturador es MRR; 66 facturadores extra ≈ +12% de la base facturadora (66 / 548).
- **Regla de decisión escrita de antemano:** descarto si el IC 95% de la diferencia incluye 0;
  adopto si excluye 0 y hay **≥ +10% relativo** de lift.
- **Duración del experimento:** con 15 envíos/día, llegar a la muestra (~866 por grupo) lleva
  ~19 semanas. Conviene decidir si se acepta, se amplía el volumen o se busca un efecto mayor.
- **Cohortes maduras:** la NSM de octubre incluye registros recientes que aún no tuvieron tiempo de
  facturar; comparar solo cohortes maduras para no sesgar el efecto.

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
