"""Genera GUION.md (hoja de grabación) y CREATIVOS.md desde guion.json.

guion.json es la fuente única: la usa también el pipeline de edición.
Uso: python3 build_docs.py
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
WPS = 3.0  # palabras por segundo tras quitar silencios (jump cuts)

TITLES = {
    "hook_tofu": "HOOKS · FRÍO (no nos conoce)",
    "hook_mofu": "HOOKS · CONSIDERACIÓN (ya nos ha visto)",
    "hook_bofu": "HOOKS · DECISIÓN (casi listo para la demo)",
    "hook_partner": "HOOKS · PARTNERS (agencias y desarrolladores web; campaña aparte)",
    "sector": "SECTORES (ejemplos de búsquedas reales)",
    "problema": "PROBLEMA",
    "relanzar": "RELANZAR LA ATENCIÓN (a mitad de vídeo)",
    "agencia": "NO SOMOS UNA AGENCIA",
    "equipo": "EL EQUIPO DE UNA AGENCIA, EN AGENTES",
    "mecanismo": "CÓMO FUNCIONA",
    "imagina": "IMAGINA TU WEB EN 3 MESES",
    "expectativas": "EXPECTATIVAS HONESTAS",
    "fundador": "POR QUÉ EXISTE AUTOAD",
    "partners": "PROGRAMA DE PARTNERS",
    "oferta": "OFERTA",
    "objeciones": "OBJECIONES",
    "prueba": "PRUEBA",
    "demo": "LA DEMO",
    "cta": "LLAMADAS A LA ACCIÓN (CTT frío · CTM consideración · CTB decisión · CTP partners)",
}
SESIONES = {1: "SESIÓN 1 · Lo necesario para lanzar", 2: "SESIÓN 2 · Ampliación (cuando la campaña pida hooks nuevos)"}


def secs(lines, ids):
    return sum(len(lines[i]["texto"].split()) for i in ids) / WPS


def load():
    data = json.loads((HERE / "guion.json").read_text(encoding="utf-8"))
    return data, {l["id"]: l for l in data["lineas"]}


def combos(data):
    """Combinaciones hook-cuerpo que enlazan bien (cada hook declara sus cuerpos)."""
    return sum(len(l.get("cuerpos", [])) for l in data["lineas"])


def secuencia(data, ad):
    return [ad["hook"]] + [i for i in data["cuerpos"][ad["cuerpo"]]["lineas"] if i not in ad.get("omitir", [])]


def por_sesion(data):
    """[(sesion, [(bloque, [lineas])])] en orden de grabación."""
    res = []
    for s in (1, 2):
        grupos = []
        for b in TITLES:
            ls = [l for l in data["lineas"] if l["sesion"] == s and l["bloque"] == b]
            if ls:
                grupos.append((b, ls))
        vis = [v for v in data["hooks_visuales"] if v["sesion"] == s]
        res.append((s, grupos, vis))
    return res


def main() -> None:
    data, lines = load()
    n1 = sum(1 for l in data["lineas"] if l["sesion"] == 1)
    out = ["# Hoja de grabación · AutoAd SEO", "",
           f"{len(lines)} frases cortas en dos sesiones. La sesión 1 ({n1} frases) basta para lanzar la campaña.",
           "Mismo sitio, misma luz, misma ropa. Un clip por frase, en este orden. Los hooks, dos tomas (seria y con energía).",
           "Las frases marcadas [CONFIRMAR], [ADAPTA] o [SOLO con datos reales] no se graban hasta resolverlas.", ""]
    for s, grupos, vis in por_sesion(data):
        out += ["", f"# {SESIONES[s]}"]
        for b, ls in grupos:
            out += ["", f"## {TITLES[b]}", ""]
            for l in ls:
                tipo = f" _({l['tipo']})_" if l.get("tipo") else ""
                out.append(f"**{l['id']}**{tipo} · {l['texto']}  ")
                out.append(f"_Cómo decirlo:_ {l['nota']}  ")
                out.append(f"_Gráfico (lo pongo yo en edición):_ {l['grafico']}")
                out.append("")
        if vis:
            out += ["", "## HOOKS VISUALES (1-2 s, sin hablar; abren el vídeo)", ""]
            for v in vis:
                out.append(f"**{v['id']}** · {v['accion']}  ")
                out.append(f"_Atrezo:_ {v['atrezzo']} · _Edición:_ {v['edicion']}")
                out.append("")
    (HERE / "GUION.md").write_text("\n".join(out), encoding="utf-8")

    c = ["# Matriz de creativos · AutoAd SEO", "",
         "Cada creativo = hook visual (1-2 s) + hook hablado + cuerpo. Cada hook declara con qué cuerpos enlaza bien:",
         f"{combos(data)} combinaciones hook-cuerpo, y cada una puede abrir con cualquiera de los {len(data['hooks_visuales'])} hooks visuales.", "",
         "## Cuerpos", ""]
    for key, b in data["cuerpos"].items():
        c.append(f"- **{key} · {b['etapa'].upper()} · {b['nombre']}** (~{secs(lines, b['lineas']):.0f} s): {' → '.join(b['lineas'])}")
    c += ["", "## Creativos", "", "AD01-AD31 son de lanzamiento. AD32-AD34 son para la campaña de partners, que va aparte.", "",
          "| Creativo | Etapa | Conjunto | Visual | Hook | Cuerpo | Duración |", "|---|---|---|---|---|---|---|"]
    for ad in data["creativos"]:
        h = lines[ad["hook"]]
        c.append(f"| {ad['id']} | {ad['etapa'].upper()} | {ad['conjunto']} | {ad['visual']} | {ad['hook']} ({h['tipo']}): {h['texto']} "
                 f"| {ad['cuerpo']} | {secs(lines, secuencia(data, ad)):.0f} s |")
    c += ["", "## Guion completo de cada creativo", ""]
    for ad in data["creativos"]:
        c.append(f"**{ad['id']}** · {ad['visual']} + " + " ".join(lines[i]["texto"] for i in secuencia(data, ad)))
        c.append("")
    c += ["## Hooks de reserva (sustituyen a los que no funcionen, sin volver a grabar)", ""]
    for etapa, ids in data["hooks_reserva"].items():
        c.append(f"- **{etapa.upper()}:** " + " · ".join(
            f"{i} ({lines[i]['tipo']} → {', '.join(lines[i]['cuerpos'])}): {lines[i]['texto']}" for i in ids))
    (HERE / "CREATIVOS.md").write_text("\n".join(c) + "\n", encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
