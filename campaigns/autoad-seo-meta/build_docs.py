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
    "problema": "PROBLEMA",
    "agencia": "NO SOMOS UNA AGENCIA",
    "mecanismo": "CÓMO FUNCIONA",
    "oferta": "OFERTA",
    "objeciones": "OBJECIONES",
    "prueba": "PRUEBA",
    "cta": "LLAMADAS A LA ACCIÓN (CTT frío · CTM consideración · CTB decisión)",
}


def secs(lines, ids):
    return sum(len(lines[i]["texto"].split()) for i in ids) / WPS


def load():
    data = json.loads((HERE / "guion.json").read_text(encoding="utf-8"))
    return data, {l["id"]: l for l in data["lineas"]}


def combos(data):
    hooks = {}
    for l in data["lineas"]:
        if l["bloque"].startswith("hook_"):
            hooks.setdefault(l["bloque"][5:], 0)
            hooks[l["bloque"][5:]] += 1
    bodies = {}
    for b in data["cuerpos"].values():
        bodies[b["etapa"]] = bodies.get(b["etapa"], 0) + 1
    return sum(hooks[e] * bodies.get(e, 0) for e in hooks)


def main() -> None:
    data, lines = load()
    out = ["# Hoja de grabación · AutoAd SEO", "",
           f"{len(lines)} frases cortas. Mismo sitio, misma luz, misma ropa. Un clip por frase, en este orden.",
           "Los hooks, dos tomas cada uno (seria y con energía).",
           "Las frases marcadas [CONFIRMAR] o [SOLO con datos reales] no se graban hasta confirmarlas.", ""]
    current = None
    for l in data["lineas"]:
        if l["bloque"] != current:
            current = l["bloque"]
            out += ["", f"## {TITLES[current]}", ""]
        tipo = f" _({l['tipo']})_" if l.get("tipo") else ""
        out.append(f"**{l['id']}**{tipo} · {l['texto']}  ")
        out.append(f"_Cómo decirlo:_ {l['nota']}  ")
        out.append(f"_Gráfico (lo pongo yo en edición):_ {l['grafico']}")
        out.append("")
    out += ["", "## HOOKS VISUALES (1-2 s, sin hablar; abren el vídeo antes o debajo del hook hablado)", ""]
    for v in data["hooks_visuales"]:
        out.append(f"**{v['id']}** · {v['accion']}  ")
        out.append(f"_Atrezo:_ {v['atrezzo']} · _Edición:_ {v['edicion']}")
        out.append("")
    (HERE / "GUION.md").write_text("\n".join(out), encoding="utf-8")

    c = ["# Matriz de creativos · AutoAd SEO", "",
         "Cada creativo = 1 hook + 1 cuerpo de la misma etapa del embudo. Cualquier hook de una etapa",
         f"encaja con cualquier cuerpo de esa etapa: hay {combos(data)} combinaciones posibles (el doble con las dos tomas de cada hook).", "",
         "## Cuerpos", ""]
    for key, b in data["cuerpos"].items():
        c.append(f"- **{key} · {b['etapa'].upper()} · {b['nombre']}** (~{secs(lines, b['lineas']):.0f} s): {' → '.join(b['lineas'])}")
    c += ["", "## Creativos de la campaña", "",
          "| Creativo | Etapa | Conjunto | Visual | Hook | Cuerpo | Duración aprox. |", "|---|---|---|---|---|---|---|"]
    for ad in data["creativos"]:
        ids = [ad["hook"]] + [i for i in data["cuerpos"][ad["cuerpo"]]["lineas"] if i not in ad.get("omitir", [])]
        c.append(f"| {ad['id']} | {ad['etapa'].upper()} | {ad['conjunto']} | {ad.get('visual', '')} | {ad['hook']} ({lines[ad['hook']]['tipo']}): {lines[ad['hook']]['texto']} "
                 f"| {ad['cuerpo']} | {secs(lines, ids):.0f} s |")
    c += ["", "## Hooks de reserva (para sustituir a los que no funcionen)", ""]
    for etapa, ids in data["hooks_reserva"].items():
        c.append(f"- **{etapa.upper()}:** " + " · ".join(f"{i} ({lines[i]['tipo']}: {lines[i]['texto']})" for i in ids))
    c += ["", f"Además, cualquier creativo puede abrir con cualquiera de los {len(data['hooks_visuales'])} hooks visuales (o con ninguno): "
          "mismo hook hablado, otra apertura, creativo nuevo para Meta."]
    (HERE / "CREATIVOS.md").write_text("\n".join(c) + "\n", encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
