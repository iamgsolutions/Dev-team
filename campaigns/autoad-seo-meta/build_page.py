"""Genera page.html (inversión + hoja de grabación + creativos + campaña) desde guion.json y finanzas.py."""
import html
from pathlib import Path

from build_docs import TITLES, SESIONES, combos, load, por_sesion, secs, secuencia
from agentes import MAPA, PRIORIDADES, socio
from finanzas import ESTRATEGIAS, Supuestos, eur, simular

HERE = Path(__file__).parent
e = html.escape
data, L = load()
S, R = Supuestos(), ESTRATEGIAS["Equilibrada"]
sim, _ = simular(S, 300, R)
mx = S.cac_maximos()


def tag(t):
    return f'<i class="t">{e(t)}</i>' if t else ""


# ---------- hero: clientes activos por mes (equilibrada, CAC 300) ----------
top = max(f["activos"] for f in sim)
hero_bars = "".join(
    f'<div class="hb"><span>Mes {f["mes"]}</span><div class="bar"><i style="width:{f["activos"] / top * 100:.1f}%"></i></div>'
    f'<span class="n">{f["activos"]:.0f}</span><span class="d">{"21 €/día" if f["mes"] == 1 else str(round(f["gasto_dia"])) + " €/día"}</span></div>'
    for f in sim)

# ---------- hoja de grabación ----------
rec = []
for s, grupos, vis in por_sesion(data):
    n = sum(len(ls) for _, ls in grupos) + len(vis)
    rec.append(f'<h3 class="ses">{e(SESIONES[s].capitalize())} · {n} tomas</h3>')
    for b, ls in grupos:
        extra = " · dos tomas: seria y con energía" if b.startswith("hook_") else ""
        rec.append(f'<h4>{e(TITLES[b].capitalize())}{extra}</h4>')
        for l in ls:
            hold = ' class="hold"' if "[" in l["nota"] else ""
            rec.append(f'<label{hold}><input type="checkbox" id="c-{l["id"]}" data-id="{l["id"]}"><b>{l["id"]}</b>'
                       f'<span>{tag(l.get("tipo"))}<q>{e(l["texto"])}</q><small>{e(l["nota"])}</small>'
                       f'<small class="g">Gráfico: {e(l["grafico"])}</small></span></label>')
    if vis:
        rec.append('<h4>Hooks visuales · 1-2 s sin hablar, abren el vídeo</h4>')
        for v in vis:
            rec.append(f'<label><input type="checkbox" id="c-{v["id"]}" data-id="{v["id"]}"><b>{v["id"]}</b><span><q>{e(v["accion"])}</q>'
                       f'<small>Atrezo: {e(v["atrezzo"])}</small><small class="g">Edición: {e(v["edicion"])}</small></span></label>')

# ---------- creativos ----------
rows, scripts = [], []
for ad in data["creativos"]:
    h = L[ad["hook"]]
    seq = secuencia(data, ad)
    rows.append(f'<tr><td>{ad["id"]}</td><td>{e(ad["conjunto"])}</td><td>{ad["visual"]}</td>'
                f'<td><b>{ad["hook"]}</b> {tag(h["tipo"])} {e(h["texto"])}</td><td>{e(ad["cuerpo"])}</td><td>{secs(L, seq):.0f} s</td></tr>')
    scripts.append(f'<details><summary><b>{ad["id"]}</b> · {e(ad["conjunto"])} · {secs(L, seq):.0f} s</summary>'
                   f'<p><b>{ad["visual"]}</b> → ' + " ".join(e(L[i]["texto"]) for i in seq) + '</p></details>')
bodies = "".join(f'<li><b>{e(k)}</b> · {b["etapa"].upper()} · {e(b["nombre"])} (~{secs(L, b["lineas"]):.0f} s)</li>'
                 for k, b in data["cuerpos"].items())
n_hooks = sum(1 for l in data["lineas"] if l["bloque"].startswith("hook_"))
n_tipos = len({l["tipo"] for l in data["lineas"] if l.get("tipo")})
n1 = sum(1 for l in data["lineas"] if l["sesion"] == 1) + sum(1 for v in data["hooks_visuales"] if v["sesion"] == 1)

# ---------- agentes ----------
ESTADO = {"Hoy": "hoy", "Hoy (opcional)": "hoy", "Idea": "idea", "Mejora": "idea"}
_, directo, margen_socio, partner, equiv = socio()
agentes = (
    '<h2>Agentes de IA frente al trabajo de una agencia SEO</h2>'
    '<p class="rule">Una agencia SEO es una cadena de tareas que hacen personas por horas. Un agente hace cada una, cada día: más barato, más rápido y con más constancia.</p>'
    f'<p>AutoAd ya hace {sum(1 for m in MAPA if m[4].startswith("Hoy"))} de estas {len(MAPA)} tareas, según la guía de instalación. '
    'En los anuncios solo sale lo marcado como <b>Hoy</b>; lo demás son ideas de producto.</p>'
    '<div class="scroll"><table class="stack"><thead><tr><th>Tarea</th><th>Una agencia</th><th>Con agentes</th><th>Qué ganamos</th><th>AutoAd</th></tr></thead><tbody>'
    + "".join(f'<tr><td><b>{e(t)}</b></td><td>{e(a)}</td><td>{e(g)}</td><td>{e(q)}</td><td><i class="t {ESTADO[s]}">{e(s)}</i></td></tr>'
              for t, a, g, q, s in MAPA)
    + '</tbody></table></div>'
    '<h3>Qué construiría primero</h3><ol>'
    + "".join(f'<li><b>{e(i)}</b> · mueve: {e(m)}. {e(w)}</li>' for i, m, w in PRIORIDADES)
    + '</ol>'
    '<h3>Un riesgo a vigilar</h3><p>Google trata como spam el contenido generado a escala sobre todo para posicionar, lo escriba una IA o una persona. '
    'Con 3 artículos al día y un buen perfil de marca el riesgo es bajo; con el plan de 100 al día, sin control de calidad, es real. '
    'Por eso los anuncios hablan de artículos que responden a búsquedas reales, nunca de volumen a secas.</p>'
    '<h3>Partners: agencias y desarrolladores web</h3>'
    f'<p>La agencia se queda los {eur(S.setup)} de instalación y un 15 % de la cuota cada mes. Para nosotros, un cliente así (plan de 99 €) frente a uno de Meta a 300 € de CAC:</p>'
    '<div class="cols">'
    f'<div class="k"><b>{eur(directo)}</b><span>valor neto de un cliente de Meta en su vida media, ya restado el CAC</span></div>'
    f'<div class="k hot"><b>{eur(partner)}</b><span>valor neto de un cliente de partner, sin adelantar caja ni hacer la venta</span></div>'
    f'<div class="k"><b>{eur(equiv)}</b><span>lo que nos cuesta en total, a plazos y solo mientras el cliente siga</span></div></div>'
    '<p>Merece la pena empujar los dos canales. Los anuncios «no somos una agencia» y los de partners no deben verlos las mismas personas: van en campañas separadas, '
    'y el hook del informe de la agencia (T21) no se usa en la de partners. Guiones: hooks AG01-AG05, cuerpo PA, creativos AD32-AD34 (sesión 2).</p>'
)

CALC = [  # id, etiqueta, valor, paso, sufijo
    ("cac", "CAC objetivo", 300, 10, "€"), ("obj", "Clientes nuevos que quieres al mes", 5, 1, ""),
    ("conv", "Leads que acaban en cliente", round(S.conv_lead_cliente * 100), 1, "%"),
    ("setup", "Puesta en marcha", S.setup, 1, "€"), ("cuota", "Cuota mensual", S.cuota, 1, "€"),
    ("serv", "Coste de servicio por cliente", S.coste_servicio, 1, "€/mes"), ("churn", "Bajas al mes", round(S.churn * 100), 1, "%"),
    ("base", "Regla: base diaria", R.base_dia, 1, "€/día"), ("pnew", "Regla: por cliente nuevo", R.por_cliente_nuevo_dia, 1, "€/día"),
    ("pact", "Regla: por cliente activo", R.por_cliente_activo_dia, 0.5, "€/día"),
    ("tope", "Capacidad: clientes nuevos al mes", R.tope_clientes_mes, 1, ""), ("techo", "Techo de CAC", R.cac_techo, 10, "€"),
]
calc_inputs = "".join(
    f'<label class="in" for="k-{i}"><span>{e(t)}</span><span class="f"><input id="k-{i}" type="number" inputmode="decimal" '
    f'step="{st}" value="{v:g}"><em>{e(suf)}</em></span></label>' for i, t, v, st, suf in CALC)

TPL = (HERE / "page_tpl.html").read_text(encoding="utf-8")
rep = {
    "%%HERO_BARS%%": hero_bars, "%%REC%%": "".join(rec), "%%ROWS%%": "".join(rows), "%%SCRIPTS%%": "".join(scripts),
    "%%BODIES%%": bodies, "%%CALC%%": calc_inputs, "%%NLINES%%": str(len(L)), "%%N1%%": str(n1), "%%NHOOKS%%": str(n_hooks),
    "%%NTIPOS%%": str(n_tipos), "%%NVIS%%": str(len(data["hooks_visuales"])), "%%COMBOS%%": str(combos(data)),
    "%%NLAUNCH%%": str(sum(1 for a in data["creativos"] if a["fase"] == "lanzamiento")), "%%NPART%%": str(sum(1 for a in data["creativos"] if a["fase"] == "partners")), "%%AGENTES%%": agentes, "%%AUTOF%%": eur(mx["autofinanciado"]), "%%M12%%": f'{sim[-1]["activos"]:.0f}',
    "%%MRR12%%": eur(sim[-1]["mrr"]), "%%ELAST%%": str(S.elasticidad),
}
for k, v in rep.items():
    TPL = TPL.replace(k, v)
assert "%%" not in TPL, TPL[TPL.index("%%"):TPL.index("%%") + 30]
(HERE / "page.html").write_text(TPL, encoding="utf-8")
print("ok", len(TPL))
