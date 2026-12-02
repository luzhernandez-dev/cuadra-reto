"""Genera el reporte HTML autocontenido del flujo (reporte_flujo.html).

Sin dependencias: produce un único archivo .html con CSS inline que se abre en
cualquier navegador. No es una "app web", es la salida visual del propio flujo.
"""
import html as _html


def _esc(s):
    return _html.escape("" if s is None else str(s))


_CSS = """
:root {
  --bg: #0f172a; --card: #1e293b; --card2: #273449; --border: #334155;
  --text: #e2e8f0; --muted: #94a3b8; --accent: #818cf8; --green: #34d399;
  --red: #f87171; --amber: #fbbf24; --blue: #60a5fa;
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  line-height: 1.55; padding-bottom: 60px;
}
header {
  padding: 28px 32px 20px; border-bottom: 1px solid var(--border);
  background: linear-gradient(180deg, #111c33, #0f172a);
}
h1 { margin: 0; font-size: 26px; letter-spacing: -0.02em; }
h1 .logo {
  background: linear-gradient(90deg, var(--accent), var(--blue));
  -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
}
.sub { color: var(--muted); font-size: 14px; margin: 6px 0 0; }
main { max-width: 1080px; margin: 0 auto; padding: 26px 32px; }
section { margin-bottom: 34px; }
h2 { font-size: 19px; margin: 0 0 14px; letter-spacing: -0.01em; }
h2 .num { color: var(--accent); margin-right: 8px; }
.kpis { display: flex; gap: 26px; flex-wrap: wrap; margin-top: 18px; }
.kpi .v { font-size: 26px; font-weight: 800; color: var(--accent); }
.kpi.neg .v { color: var(--red); }
.kpi .l { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }

.card {
  background: var(--card); border: 1px solid var(--border);
  border-radius: 12px; padding: 18px 20px; margin-bottom: 12px;
}
.muted { color: var(--muted); }
.small { font-size: 13px; }
.badge {
  display: inline-block; padding: 2px 9px; border-radius: 999px;
  font-size: 12px; font-weight: 600;
}
.badge.red { background: rgba(248,113,113,.15); color: var(--red); }
.badge.amber { background: rgba(251,191,36,.15); color: var(--amber); }
.badge.green { background: rgba(52,211,153,.15); color: var(--green); }
.badge.blue { background: rgba(96,165,250,.15); color: var(--blue); }
.badge.indigo { background: rgba(129,140,248,.18); color: var(--accent); }

/* funnel */
.frow { display: grid; grid-template-columns: 170px 1fr 90px; align-items: center; gap: 12px; margin-bottom: 4px; }
.frow .flabel { font-size: 13px; color: var(--muted); text-align: right; }
.fbar-wrap { height: 30px; background: var(--card2); border-radius: 7px; overflow: hidden; }
.fbar { height: 100%; border-radius: 7px; display: flex; align-items: center; padding-left: 10px; font-size: 12px; color: #0f172a; font-weight: 700; white-space: nowrap; }
.frow .fnum { font-size: 14px; font-weight: 700; }
.fleak { grid-column: 2 / 4; font-size: 12px; color: var(--red); margin: 0 0 8px; padding-left: 10px; }

/* gaps */
.gap { border-left: 3px solid var(--red); }
.gap.big { background: rgba(248,113,113,.06); }
.gaphead { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.gap .porque { color: var(--muted); font-size: 14px; margin-top: 8px; }

/* intervenciones */
.int { margin-bottom: 12px; }
.int .head { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.int .head b { font-size: 15px; }
.int .meta { color: var(--muted); font-size: 12px; }
.int .diag { font-style: italic; color: var(--muted); font-size: 13px; margin: 8px 0; }
.msg { background: var(--card2); border-radius: 8px; padding: 9px 12px; font-size: 13px; margin: 6px 0; }
.msg .tag { color: var(--accent); font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: .04em; margin-right: 6px; }

/* impacto */
.sc { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; padding: 10px 0; border-bottom: 1px solid var(--border); }
.sc:last-child { border-bottom: 0; }
.sc .rate { font-weight: 800; color: var(--accent); min-width: 90px; }
.sc .big { font-size: 17px; font-weight: 700; }

/* medicion */
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }
th { color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .03em; }
ul { margin: 6px 0; padding-left: 18px; color: var(--muted); font-size: 14px; }
footer { max-width: 1080px; margin: 0 auto; padding: 0 32px; color: var(--muted); font-size: 12px; }
"""


def _kpis(r):
    res = r["resumen"]
    return f"""
    <div class="kpis">
      <div class="kpi"><div class="v">{res['conv_factura']}%</div><div class="l">llegan a facturar</div></div>
      <div class="kpi neg"><div class="v">{res['no_facturaron']}</div><div class="l">atascados</div></div>
      <div class="kpi"><div class="v">{res['mrr']:,.0f} €</div><div class="l">MRR</div></div>
      <div class="kpi"><div class="v">{res['pagadores_que_facturaron_pct']}%</div><div class="l">de pagadores facturó</div></div>
    </div>"""


def _funnel(r):
    colors = ["#34d399", "#fbbf24", "#818cf8", "#60a5fa", "#a78bfa"]
    max_n = max((f["n"] for f in r["funnel"]), default=1)
    rows = []
    for i, f in enumerate(r["funnel"]):
        pct = f["n"] / max_n * 100
        rows.append(f"""
        <div class="frow">
          <div class="flabel">{_esc(f['etapa'])}</div>
          <div class="fbar-wrap">
            <div class="fbar" style="width:{pct:.1f}%;background:{colors[i]}">{f['n']}</div>
          </div>
          <div class="fnum">{f['pct_total']:.1f}%</div>
        </div>""")
        if f["fuga"] > 0:
            rows.append(f"""<div class="fleak">↳ fuga: −{f['fuga']} personas ({f['fuga_pct']:.1f}% de la etapa anterior)</div>""")
    return "\n".join(rows)


def _gaps(r):
    cards = []
    max_atascados = max((g["atascados"] for g in r["gaps"]), default=1)
    for g in r["gaps"]:
        big = g["atascados"] == max_atascados
        cls = "gap big" if big else "gap"
        badge = "red" if big else "amber"
        cards.append(f"""
        <div class="card {cls}">
          <div class="gaphead">
            <span class="badge {badge}">{g['atascados']} atascados</span>
            <b>{_esc(g['label'])}</b>
          </div>
          <div class="porque">{_esc(g['porque'])}</div>
        </div>""")
    return "\n".join(cards)


def _score_badge(score):
    if score >= 80:
        return "red"
    if score >= 60:
        return "amber"
    return "blue"


def _intervenciones(r):
    cards = []
    for p in r["intervenciones"]:
        cards.append(f"""
        <div class="card int">
          <div class="head">
            <span class="badge {_score_badge(p['score'])}">{p['score']:.1f}</span>
            <b>{_esc(p['nombre'])}</b>
            <span class="meta">{_esc(p['segmento'])} · {_esc(p['actividad'])} · {_esc(p['canal'])}</span>
          </div>
          <div class="meta">atascado en <b>{_esc(p['etapa_atasco'])}</b> · {p['dias_registrado']} días · enviar por {_esc(p['canal_envio'])}</div>
          <div class="diag">{_esc(p['diagnostico'])}</div>
          <div class="msg"><span class="tag">A</span>{_esc(p['mensaje'])}</div>
          <div class="msg"><span class="tag">B</span>{_esc(p['variante_b'])}</div>
          <div class="meta">📄 {_esc(p['articulo'])}</div>
        </div>""")
    return "\n".join(cards)


def _impacto(r):
    imp = r["impacto"]
    rows = []
    for sc in imp["escenarios"]:
        rate = int(sc["tasa_recuperacion"] * 100)
        rows.append(f"""
        <div class="sc">
          <span class="rate">+{rate}%</span>
          <span>→ +{sc['nuevos_facturadores']:.1f} facturadores</span>
          <span class="big">{sc['conversion_final']:.1f}%</span>
          <span class="muted">(+{sc['delta_pp']:.1f}pp, +{sc['delta_relativo']:.0f}% relativo)</span>
        </div>""")
    t = imp["tasas_transicion"]
    return f"""
    <div class="card">
      <div class="muted small" style="margin-bottom:8px">Tasas de transición observadas:
        <b>{', '.join(f'{k} {v}%' for k, v in t.items())}</b></div>
      {''.join(rows)}
    </div>"""


def _medicion(r):
    m = r["medicion"]
    rows = []
    for s in m["muestras"]:
        rows.append(f"""<tr><td>+{s['lift_pct']}% relativo</td><td>{s['p1']}% → {s['p2']}%</td><td><b>{s['n']}</b> por grupo</td><td>{s['n'] * 2} en total</td></tr>""")
    return f"""
    <div class="card">
      <p style="margin-top:0">Conversión actual registro → factura:
        <b>{m['media']}%</b> <span class="muted">(IC 95% bootstrap: [{m['ci_low']}%, {m['ci_high']}%])</span></p>
      <table>
        <thead><tr><th>Lift detectable</th><th>Conversión</th><th>Muestra</th><th>Total</th></tr></thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </div>
    <div class="card">
      <b>Métrica norte:</b> {_esc(m['metrica_norte'])}<br/>
      <b>Diseño:</b> {_esc(m['diseno'])}<br/>
      <b>Leading indicators:</b> {_esc(m['leading'])}
    </div>"""


def render(report):
    r = report
    page = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Cuadra · Reporte del flujo de IA</title>
<style>{_CSS}</style>
</head>
<body>
<header>
  <h1><span class="logo">Cuadra</span> · De registrarse a facturar</h1>
  <div class="sub">Flujo de IA end-to-end · datos julio–octubre 2026 · generado por <code>python3 run.py</code></div>
  {_kpis(r)}
</header>
<main>
  <section>
    <h2><span class="num">1</span>Funnel: de registrarse a facturar</h2>
    <div class="card">{_funnel(r)}</div>
  </section>

  <section>
    <h2><span class="num">2</span>El camino dañado · dónde y por qué se pierden</h2>
    {_gaps(r)}
  </section>

  <section>
    <h2><span class="num">3</span>Intervenciones priorizadas</h2>
    <p class="muted small">Top {len(r['intervenciones'])} de {r['resumen']['no_facturaron']} atascados · priorizadas por score (riesgo + etapa + días).</p>
    {_intervenciones(r)}
  </section>

  <section>
    <h2><span class="num">4</span>Impacto esperado</h2>
    {_impacto(r)}
  </section>

  <section>
    <h2><span class="num">5</span>Medición · cómo sabríamos que funcionó</h2>
    {_medicion(r)}
  </section>
</main>
<footer>Reto Growth IA · datos ficticios. Reporte autocontenido, sin dependencias.</footer>
</body>
</html>"""
    return page
