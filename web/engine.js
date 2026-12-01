/* Cuadra · motor determinista en cliente (espejo de engine/ de Python).
 *
 * Porta la lógica determinista del orquestador + medición para que la app
 * desplegada compute el funnel, el plan, el impacto y la medición EN EL
 * NAVEGADOR, sin backend. Así los resultados no están predefinidos: al
 * introducir un dato nuevo (o modificar uno) todo se recalcula al vuelo.
 *
 * El catálogo de correos, el A/B simulado y los guardarraíles NO se portan:
 * vienen de web/data/cuadra.json (generado por build_static.py desde engine/),
 * para mantener una única fuente de verdad.
 */
(function (global) {
  "use strict";

  var STAGES = ["registro", "configuro_empresa", "creo_cliente", "emitio_primera_factura", "emitio_5_facturas"];
  var ORDER = {};
  STAGES.forEach(function (s, i) { ORDER[s] = i; });
  var NEXT = {
    registro: "configuro_empresa",
    configuro_empresa: "creo_cliente",
    creo_cliente: "emitio_primera_factura",
    emitio_primera_factura: "emitio_5_facturas"
  };
  var CANAL_RISK = { organico: 0.228, referido: 0.463, contador: 0.514, pago: 0.643 };
  var SEGMENTO_RISK = { autonomo: 0.259, pyme: 0.509 };
  var HOY = "2026-10-31";
  var MONTH_ES = { "01": "ene", "02": "feb", "03": "mar", "04": "abr", "05": "may", "06": "jun", "07": "jul", "08": "ago", "09": "sep", "10": "oct", "11": "nov", "12": "dic" };

  // ---------- utilidades ----------
  function toUtc(s) { var p = s.split("-"); return Date.UTC(+p[0], +p[1] - 1, +p[2]); }
  function daysBetween(a, b) { return Math.round((toUtc(b) - toUtc(a)) / 86400000); }
  function r1(x) { return Math.round(x * 10) / 10; }
  function r2(x) { return Math.round(x * 100) / 100; }

  // PRNG determinista (mulberry32) para el bootstrap
  function mulberry32(seed) {
    var a = seed >>> 0;
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function percentile(sorted, p) {
    var i = (sorted.length - 1) * p / 100;
    var lo = Math.floor(i), hi = Math.min(lo + 1, sorted.length - 1);
    var frac = i - lo;
    return sorted[lo] * (1 - frac) + sorted[hi] * frac;
  }
  // erf (A&S 7.1.26) para sample_size con alpha/power no estándar
  function erf(x) {
    var sign = x >= 0 ? 1 : -1; x = Math.abs(x);
    var t = 1 / (1 + 0.3275911 * x);
    var y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
    return sign * y;
  }
  function zFromAlpha(alpha) { return alpha === 0.05 ? 1.96 : -Math.sqrt(2) * erf(2 * alpha - 1); }
  function zFromPower(power) { return power === 0.8 ? 0.8416 : Math.sqrt(2) * erf(2 * power - 1); }

  // ---------- mensajes deterministas (espejo de orchestrator.py) ----------
  function fallbackMessage(c, stage) {
    var n = c.nombre;
    if (stage === "configuro_empresa") {
      return n + ", te falta un minuto para tu primera factura. Solo necesitas tu NIF y tu dirección fiscal y Cuadra queda listo. Es una vez y para siempre. Te lo dejamos en 3 pasos.";
    }
    if (stage === "creo_cliente") {
      return n + ", ya diste el paso más difícil: tu empresa está lista. Ahora falta lo mejor: tu primera factura. Son 3 pasos y te acompañamos en cada uno. Empecemos por el primero: tu primer cliente.";
    }
    if (stage === "emitio_primera_factura") {
      return n + ", vimos que dejaste tu factura a medio camino. No pasa nada, pasa todo el tiempo. Te faltó un solo paso: añadir el servicio y darle a emitir. Terminémosla juntos y tu cliente la recibe al momento.";
    }
    return n + ", te damos la bienvenida a Cuadra. Tu primera factura te toma un minuto: solo necesitas completar tus datos y listo. Te acompañamos en cada paso.";
  }

  function variantB(c, stage) {
    var n = c.nombre;
    if (stage === "configuro_empresa") {
      return n + ", tu cuenta de Cuadra sigue lista para ti. Solo falta tu NIF y tu dirección fiscal para tu primera factura. Tómate un minuto y lo dejamos listo.";
    }
    if (stage === "creo_cliente") {
      return n + ", tu cliente puede recibir tu factura hoy. Ya tienes tu empresa lista; solo falta crear tu primer cliente y emitir. Te acompañamos en los 3 pasos.";
    }
    if (stage === "emitio_primera_factura") {
      return n + ", terminemos juntos tu primera factura. La dejaste a medias y te falta un solo paso. Vuelve y en un minuto tu cliente la recibe.";
    }
    return n + ", tu primera factura te toma un minuto. Completa tus datos y Cuadra se encarga del resto.";
  }

  function fallbackDiagnosis(c, stage, days) {
    var base = c.nombre + " (" + c.segmento + ", " + c.actividad + ", llegó por " + c.canal + ", " + (days == null ? "?" : days) + " días).";
    if (stage === "configuro_empresa") {
      return base + " Se registró pero no completó NIF y dirección fiscal, requisito para emitir. Fricción de setup inicial: el login con Google bajó la entrada pero no garantiza el alta de datos fiscales.";
    }
    if (stage === "creo_cliente") {
      return base + " Configuró su empresa pero no creó su primer cliente. El producto no le guía al siguiente paso, y sin cliente no puede facturar. Es la fuga más grande del funnel.";
    }
    if (stage === "emitio_primera_factura") {
      return base + " Creó el cliente pero no emitió: le falta dar de alta productos/servicios con IVA o completar la emisión. Posible duda con el IVA o con el flujo Guardar y emitir.";
    }
    return base + " No ha avanzado tras el registro; necesita el empujón inicial para configurar su empresa.";
  }

  function channelFor(c) {
    if (c.canal === "organico") return "in-app + email";
    if (c.canal === "pago") return "email (onboarding)";
    if (c.canal === "contador") return "gestor/contador";
    return "email";
  }

  // ---------- fábrica del motor ----------
  function build(dataset) {
    var contacts = {};   // id -> contacto
    var events = {};     // id -> Set(evento)
    var eventDates = {}; // id -> {evento: fecha}
    var pagos = {};      // id -> true
    var ids = [];        // ids con eventos

    (dataset.contactos || []).forEach(function (c) { contacts[c.id_contacto] = c; });
    (dataset.eventos || []).forEach(function (e) {
      if (!events[e.id_contacto]) { events[e.id_contacto] = new Set(); eventDates[e.id_contacto] = {}; ids.push(e.id_contacto); }
      events[e.id_contacto].add(e.evento);
      eventDates[e.id_contacto][e.evento] = e.fecha;
    });
    (dataset.pagos || []).forEach(function (p) { pagos[p.id_contacto] = true; });
    var catalogo = dataset.catalogo || {};

    function maxStage(cid) {
      var evs = events[cid];
      if (!evs) return 0;
      var idx = 0;
      evs.forEach(function (e) { if (ORDER[e] != null && ORDER[e] > idx) idx = ORDER[e]; });
      return idx;
    }
    function stuckStage(cid) {
      var idx = maxStage(cid);
      if (idx >= ORDER.emitio_primera_factura) return null;
      return NEXT[STAGES[idx]];
    }
    function daysSince(cid) {
      var fr = (eventDates[cid] && eventDates[cid].registro) || (contacts[cid] && contacts[cid].fecha_registro);
      if (!fr) return null;
      return daysBetween(fr, HOY);
    }
    function score(cid) {
      var c = contacts[cid];
      var stage = stuckStage(cid);
      var days = daysSince(cid) || 0;
      var canalConv = CANAL_RISK[c.canal] != null ? CANAL_RISK[c.canal] : 0.3;
      var segConv = SEGMENTO_RISK[c.segmento] != null ? SEGMENTO_RISK[c.segmento] : 0.3;
      var attrRisk = ((1 - canalConv) + (1 - segConv)) / 2;
      var stageWeight = { creo_cliente: 1.0, configuro_empresa: 0.9, emitio_primera_factura: 0.8, registro: 0.7 }[stage];
      if (stageWeight == null) stageWeight = 0.5;
      var inactivity = Math.min(days / 7.0, 2.0);
      var sc = r1(100 * (0.55 * attrRisk + 0.30 * stageWeight + 0.15 * (inactivity / 2.0)));
      return { valor: sc, canal: c.canal, canalConv: canalConv, segmento: c.segmento, segConv: segConv, etapa: stage, stageWeight: stageWeight, dias: days, attrRisk: r2(attrRisk) };
    }
    function intervention(cid) {
      var c = contacts[cid];
      if (!c) return null;
      var stage = stuckStage(cid);
      if (!stage) return null;
      var days = daysSince(cid);
      var s = score(cid);
      var ayudas = (catalogo.ayudas || {})[stage] || [];
      var notas = (catalogo.notas || {})[stage] || [];
      return {
        id_contacto: cid,
        nombre: c.nombre,
        email: c.email,
        canal: c.canal,
        segmento: c.segmento,
        actividad: c.actividad,
        dias_registrado: days,
        etapa_atasco: stage,
        score: s.valor,
        score_detalle: s,
        diagnostico: fallbackDiagnosis(c, stage, days),
        mensaje: fallbackMessage(c, stage),
        variante_b: variantB(c, stage),
        articulo: ayudas[0] || null,
        nota: notas[0] || null,
        canal_envio: channelFor(c),
      };
    }
    function stuckUsers() {
      var out = [];
      ids.forEach(function (cid) { if (stuckStage(cid)) out.push(cid); });
      return out;
    }
    function plan(limit) {
      var all = stuckUsers().map(intervention).filter(Boolean);
      all.sort(function (a, b) { return b.score - a.score || (a.id_contacto < b.id_contacto ? -1 : 1); });
      return limit ? all.slice(0, limit) : all;
    }
    function funnelSummary() {
      var counts = {}; STAGES.forEach(function (s) { counts[s] = 0; });
      var stuckByUnlock = {};
      ids.forEach(function (cid) {
        var idx = maxStage(cid);
        for (var i = 0; i <= idx; i++) counts[STAGES[i]]++;
        var su = stuckStage(cid);
        if (su) stuckByUnlock[su] = (stuckByUnlock[su] || 0) + 1;
      });
      var total = 0;
      Object.keys(contacts).forEach(function (cid) { if (events[cid] && events[cid].has("registro")) total++; });
      var stuck = {};
      STAGES.slice(0, -1).forEach(function (s) { stuck[s] = stuckByUnlock[NEXT[s]] || 0; });
      return {
        total_registrados: total,
        funnel: STAGES.map(function (s) { return { etapa: s, n: counts[s] }; }),
        stuck: stuck,
        facturaron: counts.emitio_primera_factura,
        no_facturaron: total - counts.emitio_primera_factura,
      };
    }

    // medición: bootstrap + impacto + muestra (espejo de measure.py)
    function bootstrapConversion(n, seed) {
      n = n || 2000; seed = seed || 42;
      var vals = ids.map(function (cid) { return maxStage(cid) >= ORDER.emitio_primera_factura ? 1 : 0; });
      var k = vals.length;
      var rng = mulberry32(seed);
      var means = [];
      for (var b = 0; b < n; b++) {
        var s = 0;
        for (var j = 0; j < k; j++) s += vals[Math.floor(rng() * k)];
        means.push(s / k);
      }
      means.sort(function (a, b) { return a - b; });
      var media = vals.reduce(function (a, b) { return a + b; }, 0) / k;
      return {
        media: r1(media * 100),
        ci_low: r1(percentile(means, 2.5) * 100),
        ci_high: r1(percentile(means, 97.5) * 100),
        n_boot: n,
      };
    }
    function impactScenarios(rates) {
      rates = rates || [0.10, 0.20, 0.30];
      var counts = {}; STAGES.forEach(function (s) { counts[s] = 0; });
      ids.forEach(function (cid) {
        var idx = maxStage(cid);
        for (var i = 0; i <= idx; i++) counts[STAGES[i]]++;
      });
      var pNext = {
        configuro_empresa: counts.creo_cliente / counts.configuro_empresa,
        creo_cliente: counts.emitio_primera_factura / counts.creo_cliente,
      };
      var stuck = { 0: 0, 1: 0, 2: 0 };
      ids.forEach(function (cid) {
        var idx = maxStage(cid);
        if (idx < ORDER.emitio_primera_factura) stuck[idx]++;
      });
      var down = {
        0: pNext.configuro_empresa * pNext.creo_cliente,
        1: pNext.creo_cliente,
        2: 1.0,
      };
      var factTotal = counts.emitio_primera_factura;
      var total = counts.registro;
      return rates.map(function (rr) {
        var nuevos = stuck[0] * rr * down[0] + stuck[1] * rr * down[1] + stuck[2] * rr * down[2];
        var nuevaConv = (factTotal + nuevos) / total;
        return {
          tasa_recuperacion: rr,
          nuevos_facturadores: r1(nuevos),
          conversion_final: r1(nuevaConv * 100),
          delta_pp: r1((nuevaConv - factTotal / total) * 100),
          delta_relativo: r1((nuevos / factTotal) * 100),
        };
      });
    }
    function sampleSize(p1, p2, alpha, power) {
      alpha = alpha || 0.05; power = power || 0.8;
      var za = zFromAlpha(alpha), zb = zFromPower(power);
      var num = Math.pow(za + zb, 2) * (p1 * (1 - p1) + p2 * (1 - p2));
      var den = Math.pow(p2 - p1, 2);
      return Math.ceil(num / den);
    }

    // mensual (NSM por cohorte de registro)
    function mensual() {
      var byMonth = {};
      Object.keys(contacts).forEach(function (cid) {
        if (!events[cid] || !events[cid].has("registro")) return;
        var ym = (contacts[cid].fecha_registro || "").slice(0, 7);
        if (!ym) return;
        if (!byMonth[ym]) byMonth[ym] = [0, 0];
        byMonth[ym][0]++;
        if (maxStage(cid) >= ORDER.emitio_primera_factura) byMonth[ym][1]++;
      });
      return Object.keys(byMonth).sort().map(function (ym) {
        var y = ym.slice(0, 4), m = ym.slice(5, 7);
        return {
          mes: ym,
          label: (MONTH_ES[m] || m) + " " + y.slice(2),
          registrados: byMonth[ym][0],
          facturaron: byMonth[ym][1],
          pct: byMonth[ym][0] ? r1(byMonth[ym][1] / byMonth[ym][0] * 100) : 0.0,
        };
      });
    }

    // compute() espejo de server.py flow_data()
    function compute() {
      var summary = funnelSummary();
      var total = summary.total_registrados;
      var nFact = summary.facturaron;
      var boot = bootstrapConversion(2000, 42);
      var imp = impactScenarios([0.10, 0.20, 0.30]);
      var planTop = plan(12);

      var funnel = [];
      var prev = null;
      summary.funnel.forEach(function (node) {
        var item = { etapa: node.etapa, n: node.n, pct_total: r1(node.n / total * 100) };
        if (prev != null) {
          item.conv = r1(node.n / prev * 100);
          item.fuga = prev - node.n;
          item.fuga_pct = r1((prev - node.n) / prev * 100);
        } else {
          item.conv = null; item.fuga = 0; item.fuga_pct = 0;
        }
        funnel.push(item);
        prev = node.n;
      });

      var gaps = [
        { etapa: "registro", label: "registro → configuro_empresa", atascados: summary.stuck.registro, email: "entrar", porque: "Se registró pero no completó NIF + dirección fiscal (requisito para emitir)." },
        { etapa: "configuro_empresa", label: "configuro_empresa → creo_cliente", atascados: summary.stuck.configuro_empresa, email: "primera", porque: "Configuró su empresa pero no creó su primer cliente. Es la fuga mayor." },
        { etapa: "creo_cliente", label: "creo_cliente → emitir 1ª factura", atascados: summary.stuck.creo_cliente, email: "terminar", porque: "Creó el cliente pero no emitió: falta productos/IVA o completar la emisión." },
      ];

      var mensualData = mensual();
      var ajustes = [];
      if (mensualData.length >= 2) {
        var peor = mensualData.reduce(function (a, b) { return b.pct < a.pct ? b : a; });
        var mejor = mensualData.reduce(function (a, b) { return b.pct > a.pct ? b : a; });
        if (peor.pct < mejor.pct) {
          ajustes.push(peor.label + " fue el mes más flojo (" + peor.pct + "% vs " + mejor.pct + "% en " + mejor.label + "): reforzar la cohorte de ese mes con doble toque antes de que enfríe.");
        }
      }
      gaps.slice().sort(function (a, b) { return b.atascados - a.atascados; }).slice(0, 2).forEach(function (g) {
        if (g.atascados > 0) {
          ajustes.push("Fuga «" + g.label + "» (" + g.atascados + " usuarios): priorizar el correo «" + g.email + "» y probar un asunto de beneficio + CTA de 1 clic.");
        }
      });
      ajustes.push("Si la conversión de un mes cae más de 3 puntos vs el anterior, activar doble toque (email + in-app) a las 48h del registro.");

      var p1 = nFact / total;
      var muestras = [0.10, 0.18, 0.25].map(function (lift) {
        var p2 = p1 * (1 + lift);
        return { lift_pct: Math.round(lift * 100), p1: r1(p1 * 100), p2: r1(p2 * 100), n: sampleSize(p1, p2) };
      });

      return {
        resumen: {
          total_registrados: total,
          facturaron: nFact,
          no_facturaron: summary.no_facturaron,
          conv_factura: r1(nFact / total * 100),
        },
        funnel: funnel,
        gaps: gaps,
        mensual: mensualData,
        ajustes: ajustes,
        impacto: { escenarios: imp },
        medicion: {
          media: boot.media,
          ci_low: boot.ci_low,
          ci_high: boot.ci_high,
          muestras: muestras,
          metrica_norte: "conversión registro → primera factura (14 días)",
          diseno: "A/B por contacto: control sin intervención vs. flujo IA",
          leading: "% que completa el paso desbloqueado en 48h y time-to-invoice",
          regla_decision: "Descarto la intervención si el IC 95% de la diferencia (tratamiento vs control) incluye 0. La adopto si excluye 0 y el lift ≥ +10% relativo sobre el 36,5% actual.",
          cuando_intervenir: "Intervenir temprano: el 90% de los que facturan lo hacen en ≤7 días desde el registro (mediana 4). Toque en D+1, refuerzo en D+3, último en D+7. Pasado D+14 sin avance se deja de enviar email y se pasa a in-app/gestor.",
        },
        plan: planTop,
        nota_datos: {
          real: ["funnel (1.500 → 548)", "gaps (300 / 427 / 225 atascados)", "NSM mes a mes", "conversión actual + IC 95% bootstrap", "tamaño de muestra (fórmula)"],
          simulado: ["A/B por clics y 'avanzó de etapa' (no hay envíos ni clics en los CSV)", "escenarios de impacto (recuperar 10/20/30% es hipótesis, no dato medido)"],
        },
      };
    }

    // API pública del motor
    return {
      compute: compute,
      lookup: intervention,
      plan: plan,
      score: score,
      maxStage: maxStage,
      stuckStage: stuckStage,
      daysSince: daysSince,
      impactScenario: function (rate) { return impactScenarios([rate])[0]; },
      bootstrap: bootstrapConversion,
      sampleSize: sampleSize,
      addContact: function (row) {
        // valida y añade un contacto (+ sus eventos) al dataset en memoria y recalcula
        if (!row || !row.id_contacto || !row.nombre) return { error: "Faltan datos: id_contacto y nombre son obligatorios." };
        if (contacts[row.id_contacto]) return { error: "Ya existe un contacto con ese ID." };
        contacts[row.id_contacto] = {
          id_contacto: row.id_contacto, nombre: row.nombre, email: row.email || (row.id_contacto + "@correo.example"),
          fecha_registro: row.fecha_registro || HOY, canal: row.canal || "organico",
          segmento: row.segmento || "autonomo", actividad: row.actividad || "—", etapa_crm: row.etapa_crm || "PQL",
        };
        // evento mínimo: registro
        if (!events[row.id_contacto]) { events[row.id_contacto] = new Set(); eventDates[row.id_contacto] = {}; ids.push(row.id_contacto); }
        events[row.id_contacto].add("registro");
        eventDates[row.id_contacto].registro = row.fecha_registro || HOY;
        (row.etapas || []).forEach(function (ev) {
          if (ORDER[ev] != null) {
            events[row.id_contacto].add(ev);
            eventDates[row.id_contacto][ev] = row.fecha_registro || HOY;
          }
        });
        return { ok: true, id: row.id_contacto };
      },
      contactsCount: function () { return Object.keys(contacts).length; },
    };
  }

  global.Cuadra = { build: build, STAGES: STAGES };
})(window);
