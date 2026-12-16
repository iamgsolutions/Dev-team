"""Genera page.html (hoja de grabación + plan, para leer en el móvil) desde guion.json."""
import html
import json
from pathlib import Path

HERE = Path(__file__).parent
WPS = 3.0
e = html.escape

data = json.loads((HERE / "guion.json").read_text(encoding="utf-8"))
L = {l["id"]: l for l in data["lineas"]}
from build_docs import TITLES, combos
names = {k: v.capitalize() for k, v in TITLES.items()}
N_COMBOS = combos(data)

blocks, cur = [], None
for l in data["lineas"]:
    if l["bloque"] != cur:
        cur = l["bloque"]
        extra = " · dos tomas: seria y con energía" if cur.startswith("hook_") else ""
        blocks.append(f'<h3>{names[cur]}{extra}</h3>')
    flag = ' class="hold"' if "[" in l["nota"] else ""
    blocks.append(
        f'<label{flag}><input type="checkbox" id="c-{l["id"]}" data-id="{l["id"]}">'
        f'<b>{l["id"]}</b><span>{"<i class=t>" + e(l["tipo"]) + "</i>" if l.get("tipo") else ""}<q>{e(l["texto"])}</q>'
        f'<small>{e(l["nota"])}</small><small class="g">Gráfico: {e(l["grafico"])}</small></span></label>')

blocks.append('<h3>Hooks visuales · 1-2 s sin hablar, abren el vídeo</h3>')
for v in data["hooks_visuales"]:
    blocks.append(f'<label><input type="checkbox" id="c-{v["id"]}" data-id="{v["id"]}"><b>{v["id"]}</b><span><q>{e(v["accion"])}</q>'
                  f'<small>Atrezo: {e(v["atrezzo"])}</small><small class="g">Edición: {e(v["edicion"])}</small></span></label>')

rows = []
for ad in data["creativos"]:
    ids = [ad["hook"]] + [i for i in data["cuerpos"][ad["cuerpo"]]["lineas"] if i not in ad.get("omitir", [])]
    dur = round(sum(len(L[i]["texto"].split()) for i in ids) / WPS)
    rows.append(f'<tr><td>{ad["id"]}</td><td>{e(ad["conjunto"])}</td><td>{ad.get("visual", "")}</td>'
                f'<td><b>{ad["hook"]}</b> <i class=t>{e(L[ad["hook"]]["tipo"])}</i> {e(L[ad["hook"]]["texto"])}</td><td>{ad["cuerpo"]}</td><td>{dur} s</td></tr>')
bodies = "".join(f'<li><b>{k} · {b["etapa"].upper()} · {e(b["nombre"])}</b> (~{round(sum(len(L[i]["texto"].split()) for i in b["lineas"]) / WPS)} s): {" → ".join(b["lineas"])}</li>'
                 for k, b in data["cuerpos"].items())

funnel = [("Leads", 30, 50), ("Cualificados", 15, 25), ("Demos", 8, 12),
          ("Asisten", 5, 9), ("Clientes", 2, 5)]
fun = "".join(f'<div class="fr"><span>{n}</span><div class="bar"><i style="width:{a/50*100}%"></i>'
              f'<em style="width:{(b-a)/50*100}%"></em></div><span class="n">{a} → {b}</span></div>'
              for n, a, b in funnel)

page = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Guion AutoAd SEO</title>
<meta name="claude:search" content="Hoja de grabación para anuncios en vídeo de un servicio de SEO con IA, con frases numeradas que se marcan al grabarlas. Incluye hooks por etapa del embudo, la matriz de 25 creativos (hook más cuerpo), el embudo estimado y el plan de una campaña de Meta Ads de 300 euros. Parecido a un guion de teleprompter con checklist.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;800&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#16191c);--ink:light-dark(#111,#eef1f3);--panel:light-dark(#d5dbe0,#23282d);--mut:light-dark(#4a535b,#a9b2ba);--red:#e8251a;--line:light-dark(#c3cad0,#343b42)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}}
h1,h2,h3{{font-family:"Inter Tight",Inter,sans-serif;line-height:1.05;margin:0 0 .5em}}
h1{{font-size:clamp(34px,6vw,52px);font-weight:800}}h2{{font-size:clamp(26px,4vw,36px)}}h3{{font-size:19px;margin-top:1.6em}}
.band{{padding:clamp(28px,4vw,64px) max(5vw,16px)}}.w{{max-width:1240px;margin:auto}}
.top{{background:var(--panel)}}
.hero{{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:clamp(20px,4vw,48px);align-items:center}}
.big{{background:#111;color:#fff;padding:clamp(20px,3vw,32px)}}
.big strong{{display:block;font:800 clamp(56px,10vw,104px)/1 "Inter Tight",sans-serif;color:var(--red)}}
.big p{{margin:.6em 0 0;color:#d5dbe0}}
.fr{{display:grid;grid-template-columns:8.5em minmax(0,1fr) 4.5em;gap:10px;align-items:center;margin:8px 0;font-size:15px}}
.bar{{display:flex;height:22px;background:var(--bg)}}.bar i{{background:var(--ink)}}.bar em{{background:var(--red)}}
.n{{text-align:right;font-weight:600}}.key{{font-size:14px;color:var(--mut)}}
nav{{display:flex;gap:18px;flex-wrap:wrap;padding:14px max(5vw,16px);border-bottom:1px solid var(--line);font-weight:600}}
nav a{{color:var(--ink)}}
label{{display:grid;grid-template-columns:28px 3.2em minmax(0,1fr);gap:8px;padding:14px 0;border-top:1px solid var(--line);cursor:pointer}}
label input{{width:22px;height:22px;margin-top:3px;accent-color:var(--red)}}
label q{{display:block;font-size:19px;line-height:1.35;quotes:none;font-weight:600}}
label small{{display:block;color:var(--mut);font-size:14px;margin-top:4px}}label .g{{color:var(--ink)}}
.t{{display:inline-block;font-style:normal;font-size:13px;font-weight:600;background:var(--ink);color:var(--bg);padding:1px 7px;margin:0 6px 4px 0}}
label.hold q{{color:var(--mut)}}label:has(input:checked) q{{text-decoration:line-through;opacity:.5}}
#prog{{font-weight:600}}
table{{width:100%;border-collapse:collapse;font-size:15px}}th,td{{text-align:left;padding:8px 6px;border-top:1px solid var(--line);vertical-align:top}}
.cols{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:clamp(20px,3vw,40px)}}
.ph{{background:var(--panel);padding:20px}}.ph b{{color:var(--red)}}
blockquote{{margin:0 0 14px;padding:12px 16px;border-left:4px solid var(--ink);background:var(--panel)}}
@media(max-width:720px){{.hero{{grid-template-columns:1fr}}}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>

<section class="band top"><div class="w hero">
<div><h1>Un cliente paga la campaña entera</h1>
<p>300 € en Meta para AutoAd SEO, con vídeos tuyos a cámara. Graba las {len(L)} frases cortas de abajo en una sesión. Hay hooks de {len({l["tipo"] for l in data["lineas"] if l.get("tipo")})} tipos distintos, más {len(data["hooks_visuales"])} hooks visuales para abrir el vídeo. Cualquier hook encaja con cualquier cuerpo de su etapa: {N_COMBOS} combinaciones, y cada una puede abrir con otro visual. Para lanzar monto 25: 15 en frío, 6 de consideración y 4 de decisión.</p>
<div class="big"><strong>298 €</strong><p>Lo que deja un cliente el primer mes: 199 € de puesta en marcha + 99 € del plan (sin IVA).</p></div></div>
<div><h2>Embudo con 300 €</h2>{fun}
<p class="key">Negro: escenario realista (CPL 10 €, 2 clientes). Rojo: lo que falta para el objetivo de 5 (CPL 6 € y cierre del 55-60 %). Son estimaciones; las ajustamos con los primeros días reales.</p></div>
</div></section>

<nav class="scroll"><a href="#grabar">Grabar</a><a href="#creativos">Creativos</a><a href="#campana">Campaña</a><a href="#necesito">Lo que necesito</a></nav>

<section class="band" id="grabar"><div class="w">
<h2>Hoja de grabación</h2>
<p>Móvil vertical a la altura de los ojos, luz de ventana de frente, mismo sitio y misma ropa. Un clip por frase y en este orden, con un segundo quieto antes y después. Las frases en gris no se graban hasta confirmarlas. Marca cada una cuando la tengas: <span id="prog"></span></p>
{"".join(blocks)}
</div></section>

<section class="band top" id="creativos"><div class="w">
<h2>25 creativos con un solo rodaje, y {N_COMBOS} posibles</h2>
<p>Frío (TOFU): no nos conoce. Consideración (MOFU): ya vio un vídeo. Decisión (BOFU): casi listo para la demo.</p>
<ul>{bodies}</ul>
<div class="scroll"><table class="stack"><thead><tr><th>Creativo</th><th>Conjunto</th><th>Visual</th><th>Hook</th><th>Cuerpo</th><th>Duración</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
</div></section>

<section class="band" id="campana"><div class="w">
<h2>Campaña: 7 días de test y 7 de escalar</h2>
<div class="cols">
<div class="ph"><h3>Frío · días 1-7 · 126 €</h3><p>Formulario instantáneo de mayor intención. España, 27-60, Advantage+. Tres conjuntos a <b>6 €/día</b>: Dolor (AD01-05), No somos agencia (AD06-10) y Precio (AD11-15).</p></div>
<div class="ph"><h3>Frío · días 8-14 · 119 €</h3><p>Los 3-5 mejores por coste por lead cualificado, a <b>17 €/día</b>. Los hooks que fallen se cambian por otros de la misma etapa.</p></div>
<div class="ph"><h3>Retargeting · días 5-14 · 50 €</h3><p><b>5 €/día</b> a quien vio el 50 % de un vídeo o interactuó en 30 días. Consideración (AD16-21) y decisión (AD22-25) rotando.</p></div>
<div class="ph"><h3>Reglas diarias</h3><p>Apago un anuncio con hook rate &lt; 20 % tras 8 €, CTR &lt; 0,5 % tras 10 € o 0 leads tras 20 €. No toco nada las primeras 48 h. Subo como mucho un 20-30 % cada 48 h.</p></div>
</div>
<h3>Formulario: el precio se enseña dentro</h3>
<p>Intro: «Planes desde 99 €/mes + 199 € de puesta en marcha (IVA no incluido)». Preguntas: ¿tienes web? (WordPress / otra / no, que se descarta) · URL · sector · ¿te encaja invertir desde 99 €/mes? (sí / quiero ver la demo / ahora no). Al final, el botón para agendar la demo.</p>
<p class="key">Por qué: un lead reciente con demo tenía 200 € en total y se cayó al saber lo de la puesta en marcha. Y su confirmación de reserva entró en spam: hay que revisar ese flujo antes de lanzar.</p>
<h3>Textos del anuncio</h3>
<blockquote>No somos una agencia de marketing. No te cobramos horas de personas ni te mandamos informes que nadie entiende: AutoAd son agentes de IA que publican artículos SEO en tu web cada día, y los ves el mismo día. Desde 99 €/mes (3 artículos al día). Demo de 15 minutos con tu web.</blockquote>
<blockquote>Tu web lleva meses parada y Google lo nota. AutoAd pone a trabajar agentes de IA en tu SEO: investigan lo que busca tu cliente, escriben artículos optimizados y los publican en tu web. Todos los días. Tú no escribes nada. Desde 99 €/mes. Pide una demo de 15 minutos con tu web.</blockquote>
<blockquote>¿Cuánto te cuesta un artículo SEO? Con AutoAd, por 99 €/mes tu web publica unos 90 al mes. Investigación de palabras clave, redacción y publicación automática con IA. Puesta en marcha 199 € (pago único). IVA no incluido.</blockquote>
<blockquote>3 artículos SEO al día en tu web. Sin escribir ni una línea. Desde 99 €/mes. Demo de 15 min.</blockquote>
<h3>Tras el lead, aquí se decide el CAC</h3>
<p>Llamada en menos de 5 minutos; si no lo coge, WhatsApp. Antes de la demo sacamos 5-10 búsquedas reales de su sector y ciudad. Seguimiento los días 1, 3 y 7. Cada lead se apunta con el creativo que lo trajo, para saber qué hook da clientes y no solo leads.</p>
</div></section>

<section class="band top" id="necesito"><div class="w">
<h2>Lo que necesito de ti</h2>
<ul>
<li>Los clips, en una carpeta de Google Drive.</li>
<li>Atrezo para los hooks visuales: hoja impresa con una web, papelera, móvil, portátil, folio «FACTURA AGENCIA», moneda de 1 €, pósits y rotulador, americana o corbata, calendario o libreta y bolígrafo.</li>
<li>Grabaciones de pantalla reales de AutoAd: el panel, las palabras clave, un artículo escribiéndose y uno publicado (30-60 s cada una).</li>
<li>Datos reales de un cliente con su permiso (Search Console), si los hay. Sin ellos no hay PRU02.</li>
<li>Logo y colores de AutoAd.</li>
<li>Confirmar si hay permanencia, con qué plataformas web funciona y qué se configura en la puesta en marcha (OFE08, OBJ07 y OBJ05).</li>
<li>Acceso a la cuenta publicitaria de Meta, la página, el píxel y el formulario.</li>
</ul></div></section>

<script>{{
const K='autoad-grabadas';let s={{}};
try{{s=JSON.parse(localStorage.getItem(K)||'{{}}')}}catch(x){{}}
const h=window.claude?.hot;if(h?.data?.s)s=h.data.s;
const box=[...document.querySelectorAll('input[data-id]')],p=document.getElementById('prog');
const show=()=>{{p.textContent=box.filter(b=>b.checked).length+' de '+box.length+' grabadas'}};
box.forEach(b=>{{b.checked=!!s[b.dataset.id];b.addEventListener('change',()=>{{s[b.dataset.id]=b.checked;try{{localStorage.setItem(K,JSON.stringify(s))}}catch(x){{}}show()}})}});
h?.snapshot?.(()=>({{s}}));show();
}}</script>
</body></html>"""
(HERE / "page.html").write_text(page, encoding="utf-8")
print("ok", len(page))
