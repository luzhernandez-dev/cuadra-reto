/* Cuadra · demo de activación — lógica de escenas + recorrido guiado */
(function () {
  "use strict";

  var USER_SCENES = ["google", "landing", "registro", "app", "inbox"];
  var GROWTH_SCENES = ["chat", "warroom", "ia", "explorar", "flujo"];
  var ALL_SCENES = USER_SCENES.concat(GROWTH_SCENES);
  var EMAIL_FOR_STAGE = { registro: "entrar", configuro_empresa: "primera", creo_cliente: "terminar", emitio_primera_factura: "volver" };
  var SUB_DEFAULT = {
    1: "NIF + dirección fiscal (obligatorio para emitir)",
    2: "Nombre y datos fiscales de tu cliente",
    3: "Producto + IVA → Guardar y emitir",
  };

  var state = {
    current: "google",
    view: "user",      // "user" (quien se registra) | "growth" (el equipo)
    userName: "María",
    userEmail: "maria@tallerluces.es",
    stuckStage: "configuro_empresa", // se queda atascado en crear cliente
    step: 0,
    data: null,       // /api/activation
    flow: null,       // /api/flow
    tour: null,
    currentStep: 0,   // paso cuyo formulario está abierto
    empresa: {},
    cliente: {},
    factura: {},
  };

  // ---------- util ----------
  function $(id) { return document.getElementById(id); }
  function esc(s) { var d = document.createElement("div"); d.textContent = s == null ? "" : String(s); return d.innerHTML; }
  function show(id, on) { $(id).classList.toggle("hidden", !on); }

  // ---------- navegación (dos vistas: usuario | equipo Growth) ----------
  function scenes() { return state.view === "growth" ? GROWTH_SCENES : USER_SCENES; }

  function go(id) {
    if (ALL_SCENES.indexOf(id) < 0) return;
    state.current = id;
    if (scenes().indexOf(id) < 0) {
      // la escena no pertenece a esta vista: cambia automáticamente a la correcta
      state.view = GROWTH_SCENES.indexOf(id) >= 0 ? "growth" : "user";
      renderViewSwitch();
    }
    ALL_SCENES.forEach(function (s) {
      show("scene-" + s, s === id);
    });
    renderDots();
    renderLucia();
    window.scrollTo(0, 0);
  }

  function setView(view) {
    state.view = view === "growth" ? "growth" : "user";
    renderViewSwitch();
    go(scenes()[0]);
  }

  function home() { go(scenes()[0]); }

  function renderViewSwitch() {
    var u = $("viewUserBtn"), g = $("viewGrowthBtn");
    if (u) u.classList.toggle("active", state.view === "user");
    if (g) g.classList.toggle("active", state.view === "growth");
  }

  function renderDots() {
    var list = scenes();
    var idx = list.indexOf(state.current);
    var html = "";
    list.forEach(function (s, i) {
      var cls = i === idx ? "dot on" : (i < idx ? "dot done" : "dot");
      html += '<span class="' + cls + '" onclick="App.go(\'' + s + '\')"></span>';
    });
    $("dots").innerHTML = html;
  }

  // ---------- escenas interactivas ----------
  function googleSearch() {
    show("google-home", false);
    show("google-results", true);
  }

  function signup() {
    state.userName = $("regNombre").value.trim() || "María";
    state.userEmail = $("regEmail").value.trim() || "maria@tallerluces.es";
    $("appUserName").textContent = state.userName.split(" ")[0];
    $("appHelloName").textContent = state.userName.split(" ")[0];
    $("mailAccount").textContent = state.userEmail;
    // reinicia pasos
    state.step = 0;
    state.stuckStage = "registro"; // acaba de registrarse (aún no configuró su empresa)
    state.empresa = {}; state.cliente = {}; state.factura = {};
    [1, 2, 3].forEach(function (n) {
      $("step" + n).classList.remove("done");
      $("cl" + n).textContent = n;
      $("cl" + n + "btn").textContent = "Hacer ahora";
      var sub = $("cl-sub-" + n);
      if (sub) sub.textContent = SUB_DEFAULT[n];
    });
    show("stuckBanner", false);
    show("successBanner", false);
    show("mailConfirm", false);
    $("mailCta").style.display = "";
    show("mailDetail", false);
    show("mailThread", true);
    $("mailThread").classList.add("unread");
    renderClTitle();
    renderInboxEmail();
    go("app");
  }

  function renderClTitle() {
    var remaining = 0;
    [1, 2, 3].forEach(function (n) {
      if (!$("step" + n).classList.contains("done")) remaining++;
    });
    var el = $("clTitle");
    if (!el) return;
    if (remaining === 0) {
      el.innerHTML = "<b>¡Listo!</b> Ya has emitido tu primera factura 🎉";
    } else {
      el.innerHTML = "Te quedan <b>" + remaining + (remaining === 1 ? " paso" : " pasos") + "</b> para tu primera factura";
    }
  }

  function completeStep(n) {
    var el = $("step" + n);
    if (el.classList.contains("done")) return;
    el.classList.add("done");
    $("cl" + n).textContent = "✓";
    $("cl" + n + "btn").textContent = "Hecho";
    state.step = Math.max(state.step, n);

    // Si completó la empresa (paso 1) y NO ha creado cliente -> se atasca
    if (n === 1) {
      state.stuckStage = "configuro_empresa";
      show("successBanner", false);
      setTimeout(function () { show("stuckBanner", true); }, 700);
    } else if (n === 2) {
      state.stuckStage = "creo_cliente";
      $("step3").classList.remove("done");
      $("cl3").textContent = "3";
      $("cl3btn").textContent = "Hacer ahora";
      show("successBanner", false);
      show("stuckBanner", true);
    } else if (n === 3) {
      state.stuckStage = "emitio_primera_factura";
      show("stuckBanner", false);
      show("successBanner", true);
    }
    renderClTitle();
    renderInboxEmail();
  }

  // ---------- formulario realista de cada paso ----------
  var STEP_TITLE = {
    1: "Configura tu empresa",
    2: "Crea tu primer cliente",
    3: "Emite tu primera factura",
  };
  var STEP_HINT = {
    1: "En Configuración > Empresa. Sin NIF y dirección fiscal no puedes emitir.",
    2: "Datos fiscales de tu cliente: los necesitas para que la factura sea válida.",
    3: "Elige el producto o servicio, su precio y el IVA. La numeración y el vencimiento los asigna Cuadra.",
  };

  function openStep(n) {
    var el = $("step" + n);
    if (!el || el.classList.contains("done")) return;
    openStepForm(n);
  }

  function openStepForm(n) {
    state.currentStep = n;
    renderStepForm(n);
    show("sfErr", false);
    show("stepForm", true);
    show("stuckBanner", false);
    show("successBanner", false);
  }

  function closeStep() { show("stepForm", false); }

  function parsePrice(v) {
    var s = String(v).trim();
    if (!s) return null;
    if (s.indexOf(",") >= 0) s = s.replace(/\./g, "").replace(",", ".");
    var n = parseFloat(s);
    return isNaN(n) ? null : n;
  }

  function updateTotal() {
    var p = parsePrice($("sfPrecio").value);
    var iva = parseInt($("sfIva").value, 10) || 0;
    if (p == null) { $("sfTotal").textContent = "—"; return; }
    $("sfTotal").textContent = (p * (1 + iva / 100)).toFixed(2).replace(".", ",") + " €";
  }

  function renderStepForm(n) {
    $("sfTitle").textContent = STEP_TITLE[n];
    $("sfHint").textContent = STEP_HINT[n];
    var t = "";
    if (n === 1) {
      t =
        '<div class="sf-grid">' +
          '<div><label>Tipo de persona</label>' +
            '<select id="sfTipo"><option value="autonomo">Autónomo</option><option value="empresa">Empresa</option></select></div>' +
          '<div><label>NIF / CIF *</label><input id="sfNif" value="12345678Z" /></div>' +
        '</div>' +
        '<label>Razón social / Nombre *</label><input id="sfNombre" value="María Fernández López" />' +
        '<label>Dirección fiscal *</label><input id="sfDir" value="C/ Mayor 12" />' +
        '<div class="sf-grid">' +
          '<div><label>Ciudad *</label><input id="sfCiudad" value="Sevilla" /></div>' +
          '<div><label>C.P. *</label><input id="sfCp" value="41001" /></div>' +
        '</div>';
    } else if (n === 2) {
      t =
        '<label>Nombre / Razón social *</label><input id="sfClienteNombre" value="Restaurante El Fogón S.L." />' +
        '<div class="sf-grid">' +
          '<div><label>NIF / CIF *</label><input id="sfClienteNif" value="B12345678" /></div>' +
          '<div><label>Email *</label><input id="sfClienteEmail" value="pagos@elfogon.es" /></div>' +
        '</div>' +
        '<label>Teléfono (opcional)</label><input id="sfClienteTel" value="954 000 000" />';
    } else {
      var cli = state.cliente.nombre
        ? (state.cliente.nombre + " (" + state.cliente.nif + ")")
        : "Restaurante El Fogón S.L. (B12345678)";
      t =
        '<label>Cliente</label><div class="sf-static" id="sfCliente">' + esc(cli) + '</div>' +
        '<div class="sf-grid">' +
          '<div><label>Producto / Servicio *</label><input id="sfProducto" value="Instalación de iluminación" /></div>' +
          '<div><label>Precio (€) *</label><input id="sfPrecio" value="250,00" inputmode="decimal" oninput="App.updateTotal()" /></div>' +
        '</div>' +
        '<div class="sf-grid">' +
          '<div><label>IVA</label>' +
            '<select id="sfIva" onchange="App.updateTotal()">' +
              '<option value="21">IVA general 21%</option>' +
              '<option value="10">IVA reducido 10%</option>' +
              '<option value="4">IVA superreducido 4%</option>' +
              '<option value="0">Exento</option>' +
            '</select></div>' +
          '<div><label>Total</label><div class="sf-static" id="sfTotal">302,50 €</div></div>' +
        '</div>' +
        '<div class="sf-note">Cuadra asigna el número de factura y la fecha de vencimiento (+30 días) automáticamente.</div>';
    }
    $("sfBody").innerHTML = t;
  }

  function validateStep(n) {
    function val(id, label) {
      var el = $(id);
      return (el && el.value.trim()) ? null : "Falta: " + label + ".";
    }
    if (n === 1) {
      return val("sfNif", "NIF/CIF") || val("sfNombre", "nombre") || val("sfDir", "dirección fiscal") || val("sfCiudad", "ciudad") || val("sfCp", "C.P.");
    }
    if (n === 2) {
      return val("sfClienteNombre", "nombre del cliente") || val("sfClienteNif", "NIF del cliente") || val("sfClienteEmail", "email del cliente");
    }
    var err = val("sfProducto", "producto/servicio");
    if (err) return err;
    if (parsePrice($("sfPrecio").value) == null) return "El precio debe ser un número (p. ej. 250,00).";
    return null;
  }

  function saveStep() {
    var n = state.currentStep;
    var err = validateStep(n);
    if (err) { show("sfErr", true); $("sfErr").textContent = err; return; }

    if (n === 1) {
      state.empresa = {
        tipo: $("sfTipo").value, nif: $("sfNif").value.trim(), nombre: $("sfNombre").value.trim(),
        dir: $("sfDir").value.trim(), ciudad: $("sfCiudad").value.trim(), cp: $("sfCp").value.trim(),
      };
      $("cl-sub-1").textContent = "NIF " + state.empresa.nif + " · " + state.empresa.dir + ", " + state.empresa.ciudad;
    } else if (n === 2) {
      state.cliente = {
        nombre: $("sfClienteNombre").value.trim(), nif: $("sfClienteNif").value.trim(),
        email: $("sfClienteEmail").value.trim(), tel: $("sfClienteTel").value.trim(),
      };
      $("cl-sub-2").textContent = state.cliente.nombre + " · NIF " + state.cliente.nif;
    } else {
      var precio = parsePrice($("sfPrecio").value);
      var iva = parseInt($("sfIva").value, 10) || 0;
      state.factura = { producto: $("sfProducto").value.trim(), precio: precio, iva: iva, total: precio * (1 + iva / 100) };
      $("cl-sub-3").textContent = state.factura.producto + " · " + precio.toFixed(2).replace(".", ",") + " € + IVA " + iva + "%";
    }

    closeStep();
    completeStep(n);
  }

  function finishFromEmail() {
    // El CTA del correo funciona de verdad: completa crear cliente + emitir factura
    var nombre = state.userName.split(" ")[0];
    if (!state.cliente.nombre) state.cliente = { nombre: "Restaurante El Fogón S.L.", nif: "B12345678", email: "pagos@elfogon.es", tel: "" };
    if (!state.factura.producto) state.factura = { producto: "Instalación de iluminación", precio: 250, iva: 21, total: 302.50 };
    [2, 3].forEach(function (n) {
      var el = $("step" + n);
      if (!el.classList.contains("done")) {
        el.classList.add("done");
        $("cl" + n).textContent = "✓";
        $("cl" + n + "btn").textContent = "Hecho";
      }
    });
    $("cl-sub-2").textContent = state.cliente.nombre + " · NIF " + state.cliente.nif;
    $("cl-sub-3").textContent = state.factura.producto + " · 250,00 € + IVA 21%";
    state.step = 3;
    state.stuckStage = "emitio_primera_factura";
    show("stuckBanner", false);
    show("successBanner", true);
    renderClTitle();

    // en la bandeja: marca leído y muestra la confirmación
    $("mailThread").classList.remove("unread");
    $("mailCta").style.display = "none";
    var body = $("mailDetailBody");
    body.innerHTML = "✅ <b>¡Listo, " + esc(nombre) + "!</b> Has creado tu cliente y emitido tu primera factura en un clic. Ya estás facturando con Cuadra.";
    show("mailConfirm", true);
  }

  function openEmail() {
    show("mailThread", false);
    show("mailDetail", true);
  }

  function ctaFromEmail() {
    // El CTA lleva al usuario justo al paso que le falta (no completa nada solo).
    var key = EMAIL_FOR_STAGE[state.stuckStage] || "primera";
    var e = state.data ? state.data.emails[key] : null;
    var destino = e ? e.destino : 1;
    $("mailThread").classList.remove("unread");
    go("app");
    if (destino === "nueva") {
      openStepForm(3);
      $("sfTitle").textContent = "Nueva factura";
    } else if (destino === 1 || destino === 2 || destino === 3) {
      openStep(destino);
    }
  }

  // ---------- render de datos ----------
  function loadData() {
    show("loadState", true);
    show("loadError", false);
    fetch("data/cuadra.json")
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (json) {
        state.dataset = json;
        state.data = json.catalogo;
        state.engine = Cuadra.build(json);
        state.flow = state.engine.compute();
        show("loadState", false);
        renderInboxEmail();
        renderChat();
        renderWarRoom();
        renderFlujo();
        renderMensual();
        renderExplorer();
        renderIA();
      })
      .catch(function (err) {
        show("loadState", false);
        show("loadError", true);
        $("loadErrorMsg").textContent = "No se pudieron cargar los datos: " + err.message;
      });
  }

  function retryLoad() { loadData(); }

  function renderInboxEmail() {
    if (!state.data) return;
    var key = EMAIL_FOR_STAGE[state.stuckStage] || "primera";
    var e = state.data.emails[key];
    if (!e) return;
    var nombre = state.userName.split(" ")[0];
    var subject = (e.asuntos[0] || "").replace("{nombre}", nombre);
    var body = (e.cuerpo || "").replace(/\{nombre\}/g, nombre);
    var cta = e.botones[0];

    $("mailSubject").textContent = subject;
    $("mailDetailSubject").textContent = subject;

    // cuerpo: párrafos + caja del Centro de Ayuda (artículo que desbloquea el paso)
    var paras = body.split(/\n\n+/).map(function (p) {
      return "<p>" + esc(p).replace(/\n/g, "<br>") + "</p>";
    }).join("");
    var help = "";
    if (e.ayuda && e.ayuda.titulo) {
      help = '<div class="mail-help">' +
        '<span class="mail-help-ico">📚</span>' +
        '<div><b>Del Centro de Ayuda · ' + esc(e.ayuda.titulo) + '</b>' +
        '<span>' + esc(e.ayuda.tip) + '</span></div>' +
        '</div>';
    }
    $("mailDetailBody").innerHTML = paras + help;
    $("mailCta").textContent = cta + " →";
  }

  // ---------- war room en Google Chat (cómo trabaja el equipo) ----------
  function renderChat() {
    if (!state.data || !state.flow) return;
    var gaps = state.flow.gaps.slice().sort(function (a, b) { return b.atascados - a.atascados; });
    var top = gaps[0], second = gaps[1], third = gaps[2];
    var email = state.data.emails[top.email];
    var ab = state.data.ab[top.email];
    var winner = ab.ganadora;
    var winnerV = null, loserV = null;
    ab.variantes.forEach(function (v) {
      if (v.variante === winner) winnerV = v;
      else if (!loserV) loserV = v;
    });
    var nombre = state.userName.split(" ")[0];

    var msgs = [
      { type: "bot", author: "Cuadra IA", time: "9:02", html:
        "⚠️ <b>Detección.</b> Hay <b>" + top.atascados + " usuarios</b> atascados en <b>" + esc(top.label) + "</b> (la fuga mayor). " +
        "Otras: " + second.atascados + " en " + esc(second.label) + " y " + third.atascados + " en " + esc(third.label) + ". " +
        "Ejemplo: " + nombre + " (" + esc(state.userEmail) + ") configuró su empresa pero no creó su cliente." },
      { type: "bot", author: "Cuadra IA", time: "9:03", html:
        "✍️ <b>Producción.</b> Redacté el correo <b>«" + esc(email.nombre) + "»</b> —objetivo: " + esc(email.objetivo) + "— con 3 variantes de asunto + botón y el CTA apuntando al paso exacto. Enlazo el artículo del Centro de Ayuda <b>«" + (email.ayuda ? esc(email.ayuda.titulo) : "") + "»</b>. Recomiendo la <b>variante " + winner + "</b>." },
      { type: "bot", author: "Cuadra IA", time: "9:03", html:
        "🔎 <b>Revisión automática.</b> Pasa reglas de marca (tuteo, tono cercano, sin urgencia falsa, CTA concreto) y guardarraíles: máx 15/día, supresión 5 días, bounces bloqueados." },
      { type: "human", author: "Laura Gómez", time: "9:06", html:
        "✅ <b>Apruebo la variante " + winner + ".</b> El asunto habla del beneficio, no del paso. Lánzalo a la cohorte de hoy a las 12:50 y que Datos me pase el A/B por «avanzó de etapa» en 24 h." },
      { type: "system", html:
        "🚀 Plataforma · envío programado para <b>" + top.atascados + " destinatarios</b> (lote 12:50) · 0 rebotes previos en la cohorte" },
      { type: "system", html:
        "📊 Datos (24 h · simulado) · <b>ganadora " + winner + "</b> por «avanzó de etapa» (" + winnerV.avanzo_etapa + " vs " + loserV.avanzo_etapa + ") · CTR " + winnerV.ctr + "% vs " + loserV.ctr + "% (solo leading)" },
    ];

    var html = '<div class="chat-day">Hoy · 31 oct 2026</div>';
    msgs.forEach(function (m) {
      if (m.type === "system") {
        html += '<div class="chat-system">' + m.html + "</div>";
        return;
      }
      var avatar, style, tag;
      if (m.type === "bot") {
        avatar = "🤖"; style = "background:#e6f7f0;"; tag = '<span class="cmsg-tag">Bot</span>';
      } else {
        avatar = "L"; style = "background:#1976d2;color:#fff;font-weight:800;"; tag = '<span class="cmsg-tag">Growth Leader</span>';
      }
      html += '<div class="cmsg">' +
        '<div class="cmsg-avatar" style="' + style + '">' + avatar + "</div>" +
        '<div class="cmsg-body">' +
          '<div class="cmsg-head"><b>' + m.author + "</b>" + tag + '<span class="cmsg-time">' + m.time + "</span></div>" +
          '<div class="cmsg-text">' + m.html + "</div>" +
        "</div></div>";
    });
    $("chatThread").innerHTML = html;
  }

  function renderWarRoom() {
    if (!state.data || !state.flow) return;

    // funnel
    var colors = ["#34d399", "#fbbf24", "#818cf8", "#60a5fa", "#a78bfa"];
    var maxN = Math.max.apply(null, state.flow.funnel.map(function (f) { return f.n; }));
    var fhtml = "";
    state.flow.funnel.forEach(function (f, i) {
      var pct = f.n / maxN * 100;
      var fuga = f.fuga > 0 ? '<span class="fb-fuga">−' + f.fuga + ' (' + f.fuga_pct + '%)</span>' : "";
      fhtml += '<div class="fb-row"><div class="fb-label">' + esc(f.etapa) + '</div>' +
        '<div class="fb-wrap"><div class="fb-bar" style="width:' + pct.toFixed(1) + '%;background:' + colors[i] + '">' + f.n + '</div></div>' +
        '<div class="fb-num">' + f.pct_total + '%' + fuga + '</div></div>';
    });
    $("warFunnel").innerHTML = fhtml;

    // 4 correos por etapa
    var order = ["entrar", "primera", "terminar", "volver"];
    var countByEmail = {};
    state.flow.gaps.forEach(function (g) { countByEmail[g.email] = g.atascados; });
    var ehtml = "";
    order.forEach(function (k) {
      var e = state.data.emails[k];
      var c = countByEmail[k];
      var countHtml = c != null ? '<span class="we-count' + (c >= 400 ? ' big' : '') + '">' + c + ' atascados</span>'
                                : '<span class="we-count">—</span>';
      ehtml += '<div class="we-row"><span class="we-emoji">' + e.emoji + '</span>' +
        '<div class="we-info"><b>' + esc(e.nombre) + ' · ' + esc(e.para) + '</b>' +
        '<span>objetivo: ' + esc(e.objetivo) + '</span></div>' + countHtml + '</div>';
    });
    $("warEmails").innerHTML = ehtml;

    // A/B: contenido de cada variante + su resultado + ganadora
    var ab = state.data.ab;
    var ahtml = "";
    var firstName = state.userName.split(" ")[0];
    order.forEach(function (k) {
      var b = ab[k];
      if (!b) return;
      var e = state.data.emails[k];
      var vhtml = "";
      b.variantes.forEach(function (v) {
        var idx = v.variante.charCodeAt(0) - 65; // A->0, B->1, C->2
        var asunto = (e.asuntos[idx] || "").replace("{nombre}", firstName);
        var boton = e.botones[idx] || "";
        var win = v.variante === b.ganadora;
        var clics = v.clics || 0;
        var noAbrieron = Math.max(v.enviados - clics, 0);
        var abrieronNoAvanzo = Math.max(clics - v.avanzo_etapa, 0);
        var noAvanzo = noAbrieron + abrieronNoAvanzo;
        var avRate = (v.avanzo_etapa / Math.max(v.enviados, 1) * 100).toFixed(1);
        var pAdv = (v.avanzo_etapa / Math.max(v.enviados, 1) * 100).toFixed(1);
        var pClick = (abrieronNoAvanzo / Math.max(v.enviados, 1) * 100).toFixed(1);
        var pNone = (noAbrieron / Math.max(v.enviados, 1) * 100).toFixed(1);
        vhtml += '<div class="ab-v' + (win ? ' win' : '') + '">' +
          '<div class="ab-vhead"><b>' + v.variante + '</b>' +
          (win ? '<span class="ab-win-tag">gana</span>' : '') + '</div>' +
          '<div class="ab-subject">' + esc(asunto) + '</div>' +
          '<div class="ab-cta">Botón: «' + esc(boton) + '»</div>' +
          '<div class="ab-funnel" title="' + v.avanzo_etapa + ' avanzaron · ' + abrieronNoAvanzo + ' abrieron sin avanzar · ' + noAbrieron + ' no abrieron">' +
            '<div class="ab-fseg ab-f-adv" style="width:' + pAdv + '%"></div>' +
            '<div class="ab-fseg ab-f-click" style="width:' + pClick + '%"></div>' +
            '<div class="ab-fseg ab-f-none" style="width:' + pNone + '%"></div>' +
          '</div>' +
          '<div class="ab-metrics">' +
            '<span>' + v.enviados + ' enviados</span>' +
            '<span>' + clics + ' abrieron (' + v.ctr + '% CTR)</span>' +
            '<b>' + v.avanzo_etapa + ' avanzaron (' + avRate + '%)</b>' +
            '<span class="ab-none">' + noAvanzo + ' no avanzaron</span>' +
          '</div>' +
          '</div>';
      });
      ahtml += '<div class="ab-block winner"><div class="ab-head"><b>' + e.emoji + ' ' + esc(k) + '</b>' +
        '<span class="ab-win">gana ' + b.ganadora + '</span></div><div class="ab-variants">' + vhtml + '</div></div>';
    });
    ahtml += '<div class="ab-legend"><span><i class="ab-dot ab-dot-adv"></i>Avanzaron</span>' +
      '<span><i class="ab-dot ab-dot-click"></i>Abrieron sin avanzar</span>' +
      '<span><i class="ab-dot ab-dot-none"></i>No abrieron</span></div>' +
      '<div class="fi-row" style="margin-top:4px;color:var(--muted)">Gana la de mayor <b>tasa de avance</b> (avanzaron ÷ envíos), no la que más clics tiene. Números simulados: los CSV no tienen envíos ni clics.</div>';
    $("warAB").innerHTML = ahtml;

    // impacto de elegir la ganadora vs la perdedora, proyectado a la cohorte atascada
    if ($("warABImpact")) {
      var resumen = state.flow.resumen;
      var gapsByEmail = {};
      state.flow.gaps.forEach(function (g) { gapsByEmail[g.email] = g; });
      // probabilidad de llegar a facturar desde la etapa siguiente (igual que impact_scenarios)
      var fn = {};
      state.flow.funnel.forEach(function (x) { fn[x.etapa] = x.n; });
      var factTotal = resumen.facturaron;
      function downFactor(etapa) {
        if (etapa === "registro") return factTotal / Math.max(fn.configuro_empresa, 1);   // 548/1200
        if (etapa === "configuro_empresa") return factTotal / Math.max(fn.creo_cliente, 1); // 548/773
        return 1.0;                                                                        // creo_cliente → emitir ya es facturar
      }
      var advWin = 0, advLose = 0, factWin = 0, factLose = 0, irows = "";
      order.forEach(function (k) {
        var b = ab[k]; if (!b) return;
        var g = gapsByEmail[k]; if (!g || g.atascados <= 0) return;
        var em = state.data.emails[k];
        var win = b.variantes[0];
        var lose = b.variantes[b.variantes.length - 1];
        var wRate = win.avanzo_etapa / Math.max(win.enviados, 1);
        var lRate = lose.avanzo_etapa / Math.max(lose.enviados, 1);
        var down = downFactor(g.etapa);
        var wAdv = g.atascados * wRate;   // avances de etapa (lo que mide el A/B)
        var lAdv = g.atascados * lRate;
        var wFact = wAdv * down;          // estimación de facturadores (conversión descendente)
        var lFact = lAdv * down;
        advWin += wAdv; advLose += lAdv; factWin += wFact; factLose += lFact;
        irows += '<div class="abimp-row">' +
          '<span class="abimp-email">' + em.emoji + ' ' + esc(k) + ' · ' + g.atascados + ' atascados</span>' +
          '<span class="abimp-cmp"><b class="abimp-w">gana ' + win.variante + ' → +' + Math.round(wAdv) + ' avances ≈ ' + Math.round(wFact) + ' facturan</b>' +
          '<span class="abimp-vs">vs</span>' +
          '<span class="abimp-l">perdedora ' + lose.variante + ' → +' + Math.round(lAdv) + ' ≈ ' + Math.round(lFact) + '</span>' +
          '<span class="abimp-d">Δ +' + Math.round(wAdv - lAdv) + ' avances</span></span>' +
          '</div>';
      });
      var base = resumen.conv_factura;
      var convWin = (factTotal + factWin) / resumen.total_registrados * 100;
      var convLose = (factTotal + factLose) / resumen.total_registrados * 100;
      var maxConv = Math.max(convWin, convLose, base);
      function convBar(label, val, cls, note) {
        var w = Math.max(3, val / maxConv * 100);
        return '<div class="abimp-bar-row"><span class="abimp-bar-label">' + label + '</span>' +
          '<div class="abimp-track"><div class="abimp-bar ' + cls + '" style="width:' + w.toFixed(1) + '%"></div></div>' +
          '<span class="abimp-bar-val">' + val.toFixed(1) + '%' + (note ? ' <span class="abimp-note">' + note + '</span>' : '') + '</span></div>';
      }
      $("warABImpact").innerHTML =
        '<div class="abimp-summary">' +
          '<div>Elegir la <b>ganadora</b> → <b>+' + Math.round(advWin) + ' avances de etapa ≈ +' + Math.round(factWin) + ' facturadores</b> · conversión ' + base.toFixed(1) + '% → <b>' + convWin.toFixed(1) + '%</b></div>' +
          '<div>Elegir la <b>perdedora</b> → +' + Math.round(advLose) + ' avances ≈ +' + Math.round(factLose) + ' facturadores · ' + convLose.toFixed(1) + '%</div>' +
          '<div class="abimp-delta">Diferencia de elegir bien: <b>+' + Math.round(factWin - factLose) + ' facturadores</b></div>' +
        '</div>' +
        '<div class="abimp-bars">' +
          convBar('Hoy', base, 'abimp-b-base') +
          convBar('Con perdedora', convLose, 'abimp-b-lose') +
          convBar('Con ganadora', convWin, 'abimp-b-win', '← NSM') +
        '</div>' +
        '<div class="abimp-rows">' + irows + '</div>' +
        '<div class="fi-row" style="margin-top:8px;color:var(--muted)">El A/B mide <b>avances de etapa</b>, no facturas: para estimar facturadores se aplica la probabilidad de llegar a facturar desde cada etapa (548/1200 · 548/773 · 1,0), igual que <code>impact_scenarios</code>. Simulado: los CSV no tienen envíos ni clics.</div>';
    }

    // guardarraíles
    var ghtml = "";
    state.data.guardrailes.forEach(function (g) { ghtml += "<li>" + esc(g) + "</li>"; });
    $("warGuards").innerHTML = ghtml;

    // métricas de protección (guardrail)
    var ghtml2 = "";
    (state.data.guardrailes_metricas || []).forEach(function (g) {
      ghtml2 += "<li><b>" + esc(g.metrica) + "</b> · umbral <b>" + esc(g.umbral) + "</b> → " + esc(g.accion) + "</li>";
    });
    $("warGuardMetricas").innerHTML = ghtml2;
  }

  function renderFlujo() {
    if (!state.flow) return;
    var m = state.flow.medicion;
    $("flowMetric").innerHTML = m.media.toFixed(1) + '%<small>IC 95% bootstrap: [' + m.ci_low.toFixed(1) + '%, ' + m.ci_high.toFixed(1) + '%]</small>';
    $("flowDecision").innerHTML = '<b>Regla de decisión (escrita antes de mirar resultados).</b> ' + esc(m.regla_decision);

    var ihtml = "";
    state.flow.impacto.escenarios.forEach(function (s) {
      ihtml += '<div class="fi-row">Recuperando <b>' + Math.round(s.tasa_recuperacion * 100) + '%</b> de atascados → ' +
        '<b>+' + s.nuevos_facturadores + '</b> facturadores → <b>' + s.conversion_final + '%</b></div>';
    });
    ihtml += '<div class="fi-row" style="margin-top:6px;color:var(--muted)">Hipótesis de recuperación (10/20/30%), no un dato medido.</div>';
    $("flowImpact").innerHTML = ihtml;

    var shtml = "";
    m.muestras.forEach(function (s) {
      shtml += '<div class="fs-row">Detectar <b>+' + s.lift_pct + '%</b> relativo → <b>' + s.n + '</b> por grupo</div>';
    });
    $("flowSample").innerHTML = shtml;

    // cuándo intervenir (timing)
    if ($("flowTiming")) {
      $("flowTiming").innerHTML = esc(m.cuando_intervenir || "");
    }
  }

  function renderMensual() {
    if (!state.flow || !state.flow.mensual) return;
    var m = state.flow.mensual;
    var nsm = state.flow.resumen.conv_factura;
    var maxPct = Math.max.apply(null, m.map(function (x) { return x.pct; }).concat([nsm + 4]));
    var html = "";
    m.forEach(function (mo) {
      var h = Math.max(4, (mo.pct / maxPct * 100)).toFixed(1);
      var nsmH = (nsm / maxPct * 100).toFixed(1);
      var above = mo.pct >= nsm;
      html += '<div class="mensual-col">' +
        '<div class="mensual-val' + (above ? ' good' : '') + '">' + mo.pct + '%</div>' +
        '<div class="mensual-track">' +
          '<div class="mensual-nsm" style="bottom:' + nsmH + '%"></div>' +
          '<div class="mensual-bar" style="height:' + h + '%"></div>' +
        '</div>' +
        '<div class="mensual-label">' + esc(mo.label) + '</div>' +
        '<div class="mensual-sub">' + mo.facturaron + ' de ' + mo.registrados + '</div>' +
      '</div>';
    });
    $("warMensual").innerHTML = html;
    $("warMensualLegend").innerHTML =
      'Barra teal = % que emitió su 1ª factura ese mes · línea punteada = NSM media (' + nsm + '%)';

    var ahtml = "";
    (state.flow.ajustes || []).forEach(function (a) { ahtml += "<li>" + esc(a) + "</li>"; });
    $("warAjustes").innerHTML = ahtml;
  }

  // ---------- explorador interactivo (consulta / añade / simula) ----------
  function renderExplorer() {
    if (!$("exploreMetrics")) return;
    renderExploreMetrics();
    whatIf();
    $("lookupResult").innerHTML = "";
    $("addResult").innerHTML = "";
  }

  function renderExploreMetrics() {
    var r = state.flow.resumen;
    $("exploreMetrics").innerHTML =
      '<div class="em-row"><span>Registrados</span><b>' + r.total_registrados + '</b></div>' +
      '<div class="em-row"><span>Facturaron (1ª factura)</span><b>' + r.facturaron + '</b></div>' +
      '<div class="em-row"><span>Conversión</span><b>' + r.conv_factura + '%</b></div>' +
      '<div class="em-row"><span>Atascados</span><b>' + r.no_facturaron + '</b></div>';
  }

  function lookup() {
    if (!state.engine) return;
    var box = $("lookupResult");
    var id = $("lookupId").value.trim().toUpperCase();
    if (!id) { box.innerHTML = '<div class="lr-err">Escribe un ID (p. ej. C00074).</div>'; return; }
    var p = state.engine.lookup(id);
    if (!p) {
      // puede ser que exista pero ya facturó, o que no exista
      var maxStage = state.engine.maxStage(id);
      var contactExists = (maxStage >= 0) && (state.dataset.contactos || []).some(function (c) { return c.id_contacto === id; });
      if (contactExists && maxStage >= 3) {
        box.innerHTML = '<div class="lr-ok">✅ <b>' + esc(id) + '</b> ya emitió su primera factura: no requiere intervención.</div>';
      } else if (contactExists) {
        box.innerHTML = '<div class="lr-ok">ℹ️ <b>' + esc(id) + '</b> existe pero está en etapa sin plan asignado.</div>';
      } else {
        box.innerHTML = '<div class="lr-err">No existe el contacto <b>' + esc(id) + '</b>. Prueba con C00074, C00123 o C00350.</div>';
      }
      return;
    }
    var s = p.score_detalle;
    var html = '<div class="lr-card">' +
      '<div class="lr-head"><b>' + esc(p.nombre) + '</b> <span class="tag tag-sim">' + esc(p.id_contacto) + '</span></div>' +
      '<div class="lr-row"><span>Atasco</span><b>' + esc(p.etapa_atasco) + '</b> (' + (p.dias_registrado == null ? "?" : p.dias_registrado) + ' días)</div>' +
      '<div class="lr-row"><span>Score</span><b>' + p.score + '</b></div>' +
      '<div class="lr-row"><span>Canal / segmento</span><span>' + esc(p.canal) + ' · ' + esc(p.segmento) + ' · ' + esc(p.actividad) + '</span></div>' +
      '<div class="lr-why"><b>Por qué este score:</b> canal ' + esc(s.canal) + ' convierte ' + Math.round(s.canalConv * 100) +
        '%, segmento ' + esc(s.segmento) + ' ' + Math.round(s.segConv * 100) + '%, etapa ' + esc(s.etapa) +
        ' (peso ' + s.stageWeight + '), ' + s.dias + ' días de inactividad.</div>' +
      '<div class="lr-why"><b>Diagnóstico:</b> ' + esc(p.diagnostico) + '</div>' +
      '<div class="lr-msg"><b>Mensaje A:</b> ' + esc(p.mensaje) + '</div>' +
      '<div class="lr-msg"><b>Mensaje B:</b> ' + esc(p.variante_b) + '</div>' +
      '<div class="lr-row"><span>Canal de envío</span><b>' + esc(p.canal_envio) + '</b></div>' +
      '<div class="lr-row"><span>Ayuda / nota</span><span>' + esc(p.articulo || "—") + ' · ' + esc(p.nota || "—") + '</span></div>' +
      '</div>';
    box.innerHTML = html;
  }

  function addContact(event) {
    if (event) event.preventDefault();
    if (!state.engine) return false;
    var box = $("addResult");
    var nombre = $("addNombre").value.trim();
    if (!nombre) { box.innerHTML = '<div class="lr-err">El nombre es obligatorio.</div>'; return false; }
    var id = "N" + String(Date.now()).slice(-6);
    var etapa = $("addEtapa").value;
    var etapas = ["registro"];
    if (etapa === "configuro_empresa" || etapa === "creo_cliente") etapas.push("configuro_empresa");
    if (etapa === "creo_cliente") etapas.push("creo_cliente");

    var res = state.engine.addContact({
      id_contacto: id,
      nombre: nombre,
      canal: $("addCanal").value,
      segmento: $("addSegmento").value,
      actividad: $("addActividad").value.trim() || "—",
      fecha_registro: "2026-10-31",
      etapas: etapas,
    });
    if (res.error) { box.innerHTML = '<div class="lr-err">' + esc(res.error) + '</div>'; return false; }

    // recalcula TODO en el navegador
    state.flow = state.engine.compute();
    renderWarRoom();
    renderMensual();
    renderFlujo();
    renderExploreMetrics();
    whatIf();

    var r = state.flow.resumen;
    box.innerHTML = '<div class="lr-ok">✅ Añadido <b>' + esc(id) + '</b> (' + esc(nombre) + '). ' +
      'Conversión recalculada: <b>' + r.conv_factura + '%</b> (' + r.facturaron + ' de ' + r.total_registrados + ' facturan).</div>';
    $("addNombre").value = ""; $("addActividad").value = "";
    return false;
  }

  function whatIf() {
    if (!state.engine) return;
    var rate = parseInt($("whatifRate").value, 10);
    $("whatifPct").textContent = rate + "%";
    var s = state.engine.impactScenario(rate / 100);
    var r = state.flow.resumen;
    $("whatifResult").innerHTML =
      '<div class="lr-ok">Recuperando el <b>' + rate + '%</b> de los atascados → <b>+' +
      s.nuevos_facturadores + '</b> facturadores → conversión <b>' + s.conversion_final + '%</b>' +
      ' (hoy ' + r.conv_factura + '%).</div>';
  }

  // ---------- la IA en acción (se ve correr: detectar → redactar → revisar → enviar → contestar → aprender) ----------
  var IA_PERSONA = {
    nombre: "María Fernández", corto: "María",
    email: "maria@tallerluces.es",
    actividad: "instalación de iluminación",
    segmento: "autónomo orgánico",
    paso: "crear su primer cliente",
  };

  var IA_QUEUE = [
    { n: "María Fernández", seg: "Autónomo orgánico", paso: "Crear cliente", dia: "Día 3 · refuerzo", canal: "WhatsApp", enf: "Ayuda IVA", por: "Ganador en su segmento", envia: true },
    { n: "Jorge Ramos", seg: "Pyme referido", paso: "Emitir factura", dia: "Día 1", canal: "Correo", enf: "Paso a paso", por: "Ganador en su segmento", envia: true },
    { n: "Ana Beltrán", seg: "Autónomo contador", paso: "Configurar empresa", dia: "Día 7 · último", canal: "Contador", enf: "—", por: "Ya recibió 2 correos sin avanzar", envia: true },
    { n: "Luis Ortega", seg: "Pyme orgánica", paso: "Crear cliente", dia: "—", canal: "No se envía", enf: "—", por: "Recibió un correo hace 3 días (límite de 5)", envia: false },
  ];

  function iaGapCount(emailKey) {
    if (!state.flow || !state.flow.gaps) return null;
    var g = state.flow.gaps.filter(function (x) { return x.email === emailKey; })[0];
    return g ? g.atascados : null;
  }
  function iaAyudaIva() {
    var a = state.data && state.data.ayudas && state.data.ayudas.creo_cliente;
    return (a && a[0]) || "Configurar el IVA de tus productos";
  }

  function iaQueueTable(sent) {
    var rows = IA_QUEUE.map(function (q) {
      var estado;
      if (sent && q.envia) estado = '<td class="ia-q-why" style="color:#5be3b3;font-weight:700">✓ enviado</td>';
      else if (sent && !q.envia) estado = '<td class="ia-q-why">⏸ no (límite de 5 días)</td>';
      else estado = '<td class="ia-q-why">' + esc(q.por) + '</td>';
      var canalPill = q.canal === "No se envía"
        ? '<span class="ia-pill ia-pill-channel" style="opacity:.5">No se envía</span>'
        : q.canal === "WhatsApp"
          ? '<span class="ia-pill ia-pill-whatsapp">' + esc(q.canal) + '</span>'
          : '<span class="ia-pill ia-pill-channel">' + esc(q.canal) + '</span>';
      return '<tr' + (sent && q.envia ? ' class="ia-q-sent"' : '') + '>' +
        '<td class="ia-q-name">' + esc(q.n) + '</td>' +
        '<td>' + esc(q.seg) + '</td>' +
        '<td>' + esc(q.paso) + '</td>' +
        '<td><span class="ia-pill ia-pill-day">' + esc(q.dia) + '</span></td>' +
        '<td>' + canalPill + '</td>' +
        '<td>' + esc(q.enf) + '</td>' +
        estado +
        '</tr>';
    }).join("");
    return '<p class="ia-title">📋 Cola de envío · lote de hoy (12:50) <span class="tag tag-sim">simulado</span></p>' +
      '<table class="ia-queue"><thead><tr>' +
      '<th>Persona</th><th>Segmento</th><th>Paso</th><th>Calendario</th><th>Canal</th><th>Enfoque</th><th>Por qué</th>' +
      '</tr></thead><tbody>' + rows + '</tbody></table>' +
      '<p class="ia-note">Se ven las reglas aplicadas: calendario (días 1, 3 y 7), límite de 1 correo cada 5 días y enfoque por segmento. Quien no recibe nada también aparece, y por qué.</p>';
  }

  function iaEmailDraft() {
    return '<p class="ia-title">✍️ Borrador redactado por la IA para ' + esc(IA_PERSONA.nombre) + ' <span class="ia-pill ia-pill-channel">Enfoque · Ayuda IVA</span> <span class="tag tag-sim">redactado</span></p>' +
      '<div class="ia-email">' +
        '<div class="ia-email-head"><span class="ia-e-subject">María, el IVA de tu instalación, resuelto en 2 minutos</span></div>' +
        '<div class="ia-email-body">' +
          '<p>Hola ' + esc(IA_PERSONA.corto) + ',</p>' +
          '<p>Veo que dejaste tu empresa lista pero aún no has creado tu primer cliente. Te ayudo con lo que suele frenar a los autónomos de instalaciones como tú: <b>el IVA</b>.</p>' +
          '<p>Para una ' + esc(IA_PERSONA.actividad) + ' aplica el <b>IVA general del 21 %</b>. Al crear el cliente solo necesitas su nombre y su NIF; el IVA lo eliges al añadir el servicio y Cuadra calcula el total por ti.</p>' +
          '<span class="ia-email-cta">Crear mi primer cliente →</span>' +
          '<div class="ia-email-help">📚 <div><b>Del Centro de Ayuda · ' + esc(iaAyudaIva()) + '</b><br><span>Elige el tipo de IVA (21 %, 10 %, 4 % o exento) al crear el servicio. El total se calcula solo.</span></div></div>' +
        '</div>' +
      '</div>' +
      '<p class="ia-note">Mismo enfoque «Ayuda IVA», pero suena distinto para una academia que para un fontanero: la IA adapta el ejemplo a la actividad, no es la plantilla genérica.</p>';
  }

  function iaRules() {
    var reglas = (state.data && state.data.reglas_marca) || [
      "Tuteo, tono cercano y práctico.",
      "Sin lenguaje ERP ni tecnicismos.",
      "Sin urgencia falsa ni multas.",
      "Siempre un CTA concreto del siguiente paso.",
    ];
    var rows = reglas.map(function (r) {
      return '<div class="ia-rule"><span class="ia-rule-ok">✓</span><span>' + esc(r) + '</span></div>';
    }).join("");
    rows += '<div class="ia-rule"><span class="ia-rule-ok">✓</span><span>CTA al paso exacto (crear cliente) y artículo del Centro de Ayuda enlazado.</span></div>';
    rows += '<div class="ia-rule"><span class="ia-rule-ok">✓</span><span>Guardarraíles: ≤15 envíos/día · 1 cada 5 días · rebotes bloqueados.</span></div>';
    return '<p class="ia-title">🔎 Revisión automática (verify_output) <span class="tag tag-sim">reglas</span></p>' +
      '<div class="ia-rules">' + rows + '</div>' +
      '<p class="ia-note">La IA revisa su propio texto antes de enviarlo. Si un borrador falla dos veces seguidas, se escala a una persona. Las reglas las fija el equipo, no el modelo.</p>';
  }

  function iaConvo() {
    return '<p class="ia-title">💬 María contesta — y la IA responde y clasifica <span class="tag tag-sim">simulado</span></p>' +
      '<div class="ia-convo">' +
        '<div class="ia-bubble ia-bubble-user"><div class="ia-bubble-who">' + esc(IA_PERSONA.nombre) + ' · ' + esc(IA_PERSONA.email) + '</div>¿Tengo que ponerle IVA a mis clientes? No sé si a una instalación de iluminación le toca el 21&nbsp;%.</div>' +
        '<div class="ia-classify">La IA clasifica el «por qué» del atasco → <span class="ia-chip">🏷️ duda de IVA</span></div>' +
        '<div class="ia-bubble ia-bubble-ai"><div class="ia-bubble-who">🤖 Cuadra IA</div>¡Buena pregunta, ' + esc(IA_PERSONA.corto) + '! Sí, para una instalación de iluminación aplica el <b>IVA general del 21&nbsp;%</b>. Aquí te lo explico paso a paso → <b>Configurar el IVA de tus productos</b>. Y te dejo el enlace directo para crear tu cliente y continuar.</div>' +
      '</div>' +
      '<p class="ia-note">Si la IA no supiera resolverlo, pasaría la conversación a una persona. Si respondiera «no me interesa», dejaría de escribirle. Cada respuesta se guarda como dato.</p>';
  }

  function iaMatrix() {
    var cell = function (v, win) { return '<td' + (win ? ' class="ia-cell-win"' : '') + '>' + (win ? '<b>' + v + '</b>' : v) + '</td>'; };
    return '<p class="ia-title">🧠 La clasificación alimenta la matriz enfoque × segmento <span class="tag tag-sim">aprendizaje</span></p>' +
      '<table class="ia-matrix"><thead><tr><th>Segmento</th><th>Beneficio</th><th>Paso a paso</th><th>Ayuda IVA</th></tr></thead><tbody>' +
      '<tr><td class="ia-m-row">Autónomo orgánico</td>' + cell("22%") + cell("31%") + cell("58%", true) + '</tr>' +
      '<tr><td class="ia-m-row">Pyme orgánica</td>' + cell("41%") + cell("39%") + cell("26%") + '</tr>' +
      '<tr><td class="ia-m-row">Autónomo contador</td>' + cell("47%") + cell("28%") + cell("33%") + '</tr>' +
      '<tr><td class="ia-m-row">Pyme referido</td>' + cell("44%") + cell("52%", true) + cell("25%") + '</tr>' +
      '</tbody></table>' +
      '<p class="ia-note">% de avance de etapa por enfoque y segmento (simulado). El agente aprende qué enfoque funciona con quién y declara ganador por segmento, sin romper la medición.</p>';
  }

  var IA_STEPS = [
    { key: "detectar", emoji: "🔍", label: "Detectar",
      log: function () { return [
        { who: "ia", text: "Escaneo los eventos y reconstruyo la etapa máxima de cada usuario: registro → empresa → cliente → factura." },
        { who: "ia", text: "Hay " + (iaGapCount("primera") || 427) + " usuarios atascados en «crear cliente», la fuga mayor. Aplico el calendario (días 1, 3 y 7) y los límites." },
        { who: "ia", text: "Hoy toca un lote de 3 envíos a las 12:50. Luis queda fuera: recibió un correo hace 3 días." },
      ]; },
      artifact: function () { return iaQueueTable(false); } },

    { key: "redactar", emoji: "✍️", label: "Redactar",
      log: function () { return [
        { who: "ia", text: "Para " + IA_PERSONA.corto + " elijo el enfoque «Ayuda IVA»: es el ganador en su segmento (" + IA_PERSONA.segmento + ")." },
        { who: "ia", text: "Adapto el texto a su actividad (" + IA_PERSONA.actividad + "), no le mando la plantilla genérica: le hablo del IVA 21 % que aplica a sus servicios." },
        { who: "ia", text: "El CTA apunta al paso exacto: «Crear mi primer cliente»." },
      ]; },
      artifact: function () { return iaEmailDraft(); } },

    { key: "revisar", emoji: "🔎", label: "Revisar",
      log: function () { return [
        { who: "ia", text: "verify_output(): paso el borrador por las reglas de marca y los guardarraíles antes de enviar." },
        { who: "ia", text: "Pasa todo a la primera. Si fallara dos veces seguidas, escalaría a una persona." },
      ]; },
      artifact: function () { return iaRules(); } },

    { key: "enviar", emoji: "🚀", label: "Enviar",
      log: function () { return [
        { who: "ia", text: "La plataforma envía (yo no decido a quién: eso es la regla). El lote de las 12:50 sale." },
        { who: "sistema", text: "María ✓ · Jorge ✓ · Ana ✓ (aviso al contador) · Luis ⏸ (límite de 5 días)." },
      ]; },
      artifact: function () { return iaQueueTable(true); } },

    { key: "contestar", emoji: "💬", label: "Contestar",
      log: function () { return [
        { who: "user", text: "«¿Tengo que ponerle IVA a mis clientes? No sé si a una instalación le toca el 21 %.»" },
        { who: "ia", text: "Entiendo la duda y la clasifico: «duda de IVA»." },
        { who: "ia", text: "Respondo con el artículo del Centro de Ayuda y el enlace al paso exacto." },
      ]; },
      artifact: function () { return iaConvo(); } },

    { key: "aprender", emoji: "🧠", label: "Aprender",
      log: function () { return [
        { who: "ia", text: "Guardo la respuesta como el «por qué» de este atasco: ahora sé por qué " + IA_PERSONA.corto + " se quedó, no solo dónde." },
        { who: "ia", text: "Actualizo la matriz enfoque × segmento: «Ayuda IVA» refuerza su posición de ganador en autónomo orgánico." },
      ]; },
      artifact: function () { return iaMatrix(); } },
  ];

  function renderIA() {
    if (!$("iaStepper")) return;
    state.iaStep = Math.min(Math.max(state.iaStep || 0, 0), IA_STEPS.length - 1);

    // stepper
    var shtml = "";
    IA_STEPS.forEach(function (s, i) {
      var cls = i < state.iaStep ? "done" : (i === state.iaStep ? "current" : "future");
      shtml += '<div class="ia-step ' + cls + '" onclick="App.iaGo(' + i + ')">' +
        '<span class="ia-step-n">' + s.emoji + '</span>' + s.label + '</div>';
    });
    $("iaStepper").innerHTML = shtml;

    // log acumulado
    var lhtml = "";
    for (var i = 0; i <= state.iaStep; i++) {
      var step = IA_STEPS[i];
      step.log().forEach(function (line) {
        var who, ico;
        if (line.who === "user") { who = "María"; ico = "👩"; }
        else if (line.who === "sistema") { who = "Plataforma"; ico = "⚙️"; }
        else { who = "Cuadra IA"; ico = "🤖"; }
        var whoCls = line.who === "user" ? "ia-log-user" : "";
        lhtml += '<div class="ia-log-line"><span class="ia-log-ico">' + ico + '</span>' +
          '<span class="ia-log-who ' + whoCls + '">' + who + ':</span>' +
          '<span>' + line.text + '</span></div>';
      });
    }
    lhtml += '<div class="ia-log-line ia-log-caret"><span class="ia-log-ico">🤖</span><span class="ia-log-who">Cuadra IA:</span><span></span></div>';
    $("iaLog").innerHTML = lhtml;
    $("iaLog").scrollTop = $("iaLog").scrollHeight;

    // artifact del paso actual
    $("iaArtifact").innerHTML = IA_STEPS[state.iaStep].artifact();

    // barra
    $("iaProgress").textContent = "Paso " + (state.iaStep + 1) + " de " + IA_STEPS.length;
    $("iaNextBtn").textContent = state.iaStep >= IA_STEPS.length - 1 ? "✓ Completado" : "▶ Siguiente";
  }

  function iaNext() {
    if (state.iaStep >= IA_STEPS.length - 1) return;
    state.iaStep++;
    renderIA();
  }
  function iaGo(n) { state.iaStep = n; renderIA(); }
  function iaReset() { state.iaStep = 0; renderIA(); }

  // ---------- Lucía (asistente de la landing) ----------
  var LUCIA_SCRIPT = {
    hola: { text: "¡Hola, soy Lucía! 👋 Tu asistente de Cuadra. ¿Te ayudo a facturar tu primera factura en 3 pasos?", opts: [
      { label: "Sí, llévame 🚀", next: "go" },
      { label: "¿Qué necesito?", next: "que" },
      { label: "¿Es gratis?", next: "gratis" },
    ] },
    que: { text: "Solo 3 cosas: los datos de tu empresa (NIF + dirección), un cliente y un producto o servicio. El IVA lo calculamos nosotras.", opts: [
      { label: "Vale, empecemos →", next: "go" },
      { label: "¿Es gratis?", next: "gratis" },
    ] },
    gratis: { text: "Sí, gratis para siempre y sin tarjeta. Crea tu cuenta y factura en minutos. 😊", opts: [
      { label: "Crear cuenta →", next: "go" },
      { label: "¿Qué necesito?", next: "que" },
    ] },
  };

  function luciaBubble(text) {
    var box = $("luciaBody");
    var div = document.createElement("div");
    div.className = "lucia-msg";
    div.textContent = text;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }
  function luciaOpts(opts) {
    var wrap = $("luciaOpts");
    wrap.innerHTML = "";
    opts.forEach(function (o) {
      var b = document.createElement("button");
      b.className = "lucia-quick";
      b.textContent = o.label;
      b.onclick = function () { luciaPick(o.next); };
      wrap.appendChild(b);
    });
  }
  function luciaPick(next) {
    if (next === "go") {
      luciaBubble("¡Vamos! Te llevo al registro. 🚀");
      luciaOpts([]);
      setTimeout(function () { go("registro"); }, 600);
      return;
    }
    var s = LUCIA_SCRIPT[next];
    luciaBubble(s.text);
    luciaOpts(s.opts);
  }
  function toggleLucia() {
    var panel = $("luciaPanel");
    var willOpen = panel.classList.contains("hidden");
    show("luciaPanel", willOpen);
    if (willOpen && $("luciaBody").children.length === 0) {
      luciaBubble(LUCIA_SCRIPT.hola.text);
      luciaOpts(LUCIA_SCRIPT.hola.opts);
    }
  }
  function luciaClose() { show("luciaPanel", false); }
  function luciaOpen() { show("luciaPanel", true); }

  function renderLucia() {
    var onLanding = state.current === "landing" || state.current === "registro";
    var userView = state.view === "user";
    show("luciaLauncher", onLanding && userView);
    if (!onLanding) show("luciaPanel", false);
  }

  function scrollHelp() {
    var el = $("help-center");
    if (el) el.scrollIntoView({ behavior: "smooth" });
  }

  // ---------- tour del producto ----------
  var TOUR_STEPS = [
    { n: 1, t: "Configura tu empresa", d: "Completa tu NIF y dirección fiscal. Es el requisito para poder emitir facturas." },
    { n: 2, t: "Crea tu primer cliente", d: "Añade el nombre y los datos fiscales de tu cliente." },
    { n: 3, t: "Emite tu primera factura", d: "Añade tu producto o servicio con su IVA y pulsa Guardar y emitir. En minutos." },
  ];

  function openTour() {
    state.tourStep = 0;
    show("tourOverlay", true);
    renderTour();
  }
  function closeTour() {
    show("tourOverlay", false);
  }
  function tourNext() {
    if (state.tourStep >= TOUR_STEPS.length - 1) {
      closeTour();
      go("registro");
      return;
    }
    state.tourStep++;
    renderTour();
  }
  function renderTour() {
    var s = TOUR_STEPS[state.tourStep];
    $("tourStep").innerHTML = '<span class="tour-num">' + s.n + '</span><div><b>' + s.t + '</b><span>' + s.d + '</span></div>';
    var dots = "";
    TOUR_STEPS.forEach(function (_, i) {
      dots += '<span class="' + (i === state.tourStep ? "on" : "") + '"></span>';
    });
    $("tourDots").innerHTML = dots;
    $("tourNextBtn").textContent = (state.tourStep >= TOUR_STEPS.length - 1) ? "Empieza ahora" : "Siguiente";
  }

  // ---------- recorrido guiado (historia: problema → a quién le duele → agente → usuario → medición) ----------
  function openDashboard() {
    window.location.href = "dashboard.html";
  }
  var TOUR = [
    // 1 · El problema (el equipo ve el funnel y la NSM)
    { beat: "1 · El problema", t: 900, fn: function () { go("warroom"); } },
    // 2 · A quién le duele (la fuga mayor y la persona atascada)
    { beat: "2 · A quién le duele", t: 4600, fn: function () { go("chat"); } },
    // 3 · Qué hace el agente (La IA en acción)
    { beat: "3 · Qué hace el agente", t: 4200, fn: function () { go("ia"); } },
    { t: 2200, fn: iaNext },
    { t: 2200, fn: iaNext },
    // 4 · Qué vive el usuario (el recorrido real)
    { beat: "4 · Qué vive el usuario", t: 2400, fn: function () { go("google"); } },
    { t: 1700, fn: googleSearch },
    { t: 1800, fn: function () { go("landing"); } },
    { t: 3200, fn: openTour },
    { t: 2200, fn: tourNext },
    { t: 1800, fn: tourNext },
    { t: 1800, fn: tourNext },   // cierra el tour y va a registro
    { t: 2400, fn: signup },
    { t: 1600, fn: function () { completeStep(1); } },
    { t: 2400, fn: function () { go("inbox"); } },
    { t: 1800, fn: openEmail },
    { t: 2600, fn: finishFromEmail }, // el CTA del correo funciona: emite la factura
    { t: 2400, fn: function () { go("app"); } }, // se ve el banner de éxito
    // 5 · Cómo sabemos que funcionó (A/B + explorador + flujo + dashboard)
    { beat: "5 · Cómo sabemos que funcionó", t: 2600, fn: function () { go("warroom"); } },
    { t: 4200, fn: function () { go("explorar"); } },
    { t: 3200, fn: function () { go("flujo"); } },
    { beat: "El veredicto (dashboard)", t: 3000, fn: openDashboard },
  ];

  function startTour() {
    stopTour();
    $("tourBtn").textContent = "⏸ Detener recorrido";
    state.tour = { i: 0, running: true };
    stepTour();
  }

  function stepTour() {
    if (!state.tour || !state.tour.running) return;
    var i = state.tour.i;
    if (i >= TOUR.length) { stopTour(); return; }
    var item = TOUR[i];
    state.tour.i = i + 1;
    if (item.beat) {
      $("tourCaption").textContent = item.beat;
      show("tourCaption", true);
    }
    state.tour.timer = setTimeout(function () {
      item.fn();
      stepTour();
    }, item.t);
  }

  function stopTour() {
    if (state.tour && state.tour.timer) clearTimeout(state.tour.timer);
    state.tour = null;
    $("tourBtn").textContent = "▶ Recorrido guiado";
    show("tourCaption", false);
  }

  function toggleTour() {
    if (state.tour) stopTour(); else startTour();
  }

  function reset() {
    stopTour();
    window.location.reload();
  }

  // ---------- API pública ----------
  window.App = {
    go: go,
    home: home,
    setView: setView,
    googleSearch: googleSearch,
    signup: signup,
    completeStep: completeStep,
    openStep: openStep,
    closeStep: closeStep,
    saveStep: saveStep,
    updateTotal: updateTotal,
    finishFromEmail: finishFromEmail,
    ctaFromEmail: ctaFromEmail,
    openEmail: openEmail,
    openTour: openTour,
    tourNext: tourNext,
    closeTour: closeTour,
    toggleTour: toggleTour,
    toggleLucia: toggleLucia,
    luciaClose: luciaClose,
    luciaOpen: luciaOpen,
    scrollHelp: scrollHelp,
    lookup: lookup,
    addContact: addContact,
    whatIf: whatIf,
    iaNext: iaNext,
    iaGo: iaGo,
    iaReset: iaReset,
    retryLoad: retryLoad,
    reset: reset,
  };

  // arranque
  renderViewSwitch();
  renderDots();
  loadData();
  go("google");
})();
